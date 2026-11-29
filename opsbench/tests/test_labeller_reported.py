"""Tests of research/labeller_reported.py (H3B-WORKPLAN L9) and its hashed E4 extractor research/avmin_hypothesis.py.

Development k only: fake k lists of dev-e2 k (14000-14999) in a temporary folder, read through the test switch
(``main(argv, _test=...)``, a function argument), which writes nowhere under D:/worldparts-data. The draws are fake
files that are never unpickled: the labeller is never run. Where a test needs the frozen labeller module itself (to
show that the wrapper loads exactly the pinned bytes and replaces only its k guard and output root), the module is
loaded from the frozen package and only its guard functions, ``check_out_dir``, ``precheck_pickle``, ``slot_for``
on a stand-in task and ``resolve_forced`` are called; ``call_labeller`` is replaced by a stub. Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_labeller_reported.py \\
        -q -p no:cacheprovider
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRAPPER = os.path.join(ROOT, "research", "labeller_reported.py")

spec = importlib.util.spec_from_file_location("labeller_reported_under_test", WRAPPER)
LR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LR)
RK = LR.RK
PKG = LR.PKG_DIR
needs_pkg = pytest.mark.skipif(not os.path.isdir(PKG), reason=f"{PKG} absent")

E4_KS = [14003, 14011, 14000]
M1_KS = [14002, 14010]
SUB_KS = [14016, 14003]
LAB = ["--setting", "documented", "--sub-minimum", "on", "--doc-override", "dol_band=0.05", "--doc-override",
       "slip=print", "--budget", "15"]


def sha(path) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


@pytest.fixture(scope="module", autouse=True)
def _frozen_module_cleanup():
    """The frozen labeller installs its import guard when loaded; take it out of this test process afterwards."""
    yield
    lab = sys.modules.get("labeller")
    if lab is not None and hasattr(lab, "uninstall_guard"):
        lab.uninstall_guard()
    for name in ("labeller", "labeller_fresh", "avmin_hypothesis"):
        sys.modules.pop(name, None)


def make_draw(base, k, r1=True):
    d = base / "src" / "F3_G-ind" / f"k{k:05d}" / "a000"
    d.mkdir(parents=True)
    (d / "task.pkl").write_bytes(b"a fake task.pkl: never unpickled in these tests\n")
    if r1:
        (d / "r1" / "data").mkdir(parents=True)
        (d / "r1" / "data" / "historian.csv").write_bytes(b"t,PT-101\n0,1.0\n")
        (d / "r1" / "plant.md").write_bytes(b"# a plant\n")
    return d


def decision(env_base, k, bundle, reasons=("R3",), competitor="wrong_impeller_or_trim@P1",
             comp_cls=("wrong_impeller_or_trim",), best="worn_pump@P1", best_cls=("worn_pump",), name=None):
    """A stand-in AV-min decision.json (schema avmin-decision/1, the fields the extractor reads, and the bundle)."""
    files = {} if bundle is None else {
        os.path.relpath(os.path.join(r, n), bundle).replace(os.sep, "/"): sha(os.path.join(r, n))
        for r, _, ns in os.walk(bundle) for n in ns}
    rec = dict(schema="avmin-decision/1", decision="REJECT" if reasons else "ACCEPT",
               bundle=None if bundle is None else str(bundle), bundle_sha256=files,
               reasons=[dict(rule=r, detail="stand-in") for r in reasons],
               primary=dict(setting="documented", reading="documented/ticket", rules="stand-in"),
               readings={"documented/ticket": dict(best=dict(id=best, cls=list(best_cls)))},
               margin=dict(verdict="R3", competitor=None if competitor is None else dict(id=competitor,
                                                                                         cls=list(comp_cls))),
               gold=dict(label="stand-in"))
    d = env_base / "avmin" / (name or f"k{k:05d}")
    d.mkdir(parents=True, exist_ok=True)
    (d / "decision.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return str(d / "decision.json")


@pytest.fixture
def env(tmp_path):
    h3b = tmp_path / "KLISTS-H3B.json"
    h3b.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E4": E4_KS, "E2-M1": M1_KS}))
    sub = tmp_path / "SUBSAMPLE-H3A.json"
    sub.write_bytes(RK.fake_klists_bytes("subsample-h3a", {"E3-sub": SUB_KS}))
    src = tmp_path / "src-fake"
    src.mkdir()
    draw = make_draw(tmp_path, 14003)
    e = types.SimpleNamespace(base=tmp_path, h3b=str(h3b), sub=str(sub), h3b_sha=sha(h3b), sub_sha=sha(sub),
                              src=str(src), draw=str(draw), data=str(tmp_path / "data"))
    e.dec = decision(tmp_path, 14003, draw / "r1")
    e.test = dict(block=[14000, 14999], data_root=e.data)
    e.root = f"{RK.settings(e.test)['data_root']}/labeller/reported/e4-test"
    return e


def argv(e, block="E4", k=14003, draw=None, klists=None, digest=None, dec="default", extra=(), lab=LAB,
         run="e4-test"):
    out = ["--block", block, "--klists", klists or e.h3b, "--klists-sha256", digest or e.h3b_sha, "--k", str(k),
           "--draw", draw or e.draw, "--version-src", e.src, "--run", run]
    if dec == "default":
        dec = e.dec if block == "E4" else None
    if dec is not None:
        out += ["--avmin-decision", dec]
    return out + list(extra) + ["--"] + list(lab)


def written(e) -> list:
    return sorted(os.path.relpath(os.path.join(r, n), e.data).replace(os.sep, "/")
                  for r, ds, ns in os.walk(e.data) for n in ns + ds) if os.path.isdir(e.data) else []


@pytest.fixture
def no_labeller(monkeypatch):
    """Refusal tests: the labeller must never be loaded or called."""

    def fail(*a, **k):
        raise AssertionError("the labeller was loaded: a refusal did not happen")

    monkeypatch.setattr(LR, "prepare_labeller", fail)
    monkeypatch.setattr(LR, "call_labeller", fail)


def records_line(out, bundle):
    """The part of a labeller record the wrapper reads after the run (draw.bundle_sha256), written by a stub."""
    files = {} if bundle is None else {
        os.path.relpath(os.path.join(r, n), bundle).replace(os.sep, "/"): sha(os.path.join(r, n))
        for r, _, ns in os.walk(bundle) for n in ns}
    with open(os.path.join(out, "records.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(schema="stub", draw=dict(bundle_sha256=files))) + "\n")


def fresh_frozen_module():
    """The pinned labeller.py bytes executed again into a module of their own (for the comparison)."""
    try:
        return RK.load_verified_module(os.path.join(PKG, "labeller.py"), "labeller_fresh",
                                       LR.PKG_SHA256["labeller.py"])
    finally:
        sys.modules.pop("labeller_fresh", None)


def same(x, y) -> bool:
    """Two module globals are the same definition: one object; functions of equal code; classes of one name; equal
    plain values; instances of one class name with equal attributes (each module defines its own classes)."""
    if x is y:
        return True
    if isinstance(x, types.FunctionType) and isinstance(y, types.FunctionType):
        return x.__code__ == y.__code__
    if isinstance(x, type) and isinstance(y, type):
        return x.__qualname__ == y.__qualname__
    if isinstance(x, (str, int, float, bool, tuple, list, dict, frozenset, set, type(None))):
        return x == y
    return type(x).__qualname__ == type(y).__qualname__ and getattr(x, "__dict__", None) == getattr(y, "__dict__",
                                                                                                     None)


# ------------------------------------------------------------------------------------------- pins and options


@needs_pkg
def test_the_pins_are_the_frozen_package():
    """paper/h3b/LABELLER-H3B-FROZEN.md's table, written here, and the package on disk has them."""
    assert LR.PKG_SHA256 == {
        "labeller.py": "d014493748e7419e8d9d841882897dfac945d182b3b981545a4ee9a1d4db7d98",
        "labeller_families.json": "5c0666fce37fc3319cf0cdc89812047fed94f8c5f4c087fb85b0238202ee0839",
        "labeller_submin.json": "1337f3465a80bce42a755108fefa6beae26ca89c45b391769dfd3efa9f7aa1f3",
        "labeller_documented.json": "16c2f49f6ec0419ac41737c9fa1f7c773469f5016f937db8c111db5aa0896bab",
        "labeller_allowlist.json": "8b000e4881318b82587d7a4a702e2a3d24d45999d7812c519d73ddf0b08663e6",
        "COMMIT": "3ebda5ef710cb9db7b0d7b2428a4245f7acc881b778c1c447de25a55cf1ca8d9"}
    assert PKG.endswith("/" + LR.PKG_SHA256["labeller.py"][:12])
    assert RK.pinned_errors(PKG, LR.PKG_SHA256) == []
    assert LR.EXTRACTOR_SHA256 == sha(LR.EXTRACTOR)
    assert set(LR.BLOCKS) <= set(RK.REPORTED_BLOCKS) and "E2-M8" not in LR.BLOCKS


@needs_pkg
def test_every_labeller_option_is_passed_or_refused():
    """Each option of the frozen labeller's parser is classified, and only the run options are passed on."""
    with open(os.path.join(PKG, "labeller.py"), encoding="utf-8") as fh:
        opts = set(re.findall(r'add_argument\("(--[a-z0-9-]+)"', fh.read()))
    assert opts == set(LR.LABELLER_PASSED) | set(LR.LABELLER_REFUSED)
    assert not set(LR.LABELLER_PASSED) & set(LR.LABELLER_REFUSED)


@needs_pkg
def test_a_changed_package_file_exits_3(env, no_labeller, tmp_path):
    for name in LR.PKG_SHA256:
        copy = tmp_path / f"pkg-{name.replace('.', '_')}"
        shutil.copytree(PKG, copy)
        with open(copy / name, "ab") as fh:
            fh.write(b"\n")
        assert LR.main(argv(env), _test=dict(env.test, pkg=str(copy))) == 3
    assert LR.main(argv(env), _test=dict(env.test, pkg=str(tmp_path / "no-package"))) == 3
    assert written(env) == []


@needs_pkg
def test_a_changed_extractor_exits_3(env, no_labeller, monkeypatch):
    monkeypatch.setattr(LR, "EXTRACTOR_SHA256", "0" * 64)
    assert LR.main(argv(env), _test=env.test) == 3
    assert written(env) == []


# ------------------------------------------------------------------------------------------------ refusals


def refusal_cases(e):
    d14011 = str(make_draw(e.base / "other", 14011))
    nok = e.base / "nok" / "a000"
    nok.mkdir(parents=True)
    (nok / "task.pkl").write_bytes(b"x")
    two = e.base / "k14003" / "ops-f3-c14011"
    two.mkdir(parents=True)
    (two / "task.pkl").write_bytes(b"x")
    other_dec = decision(e.base, 14011, None, name="k14011")
    cfg = e.base / "cfg.json"
    cfg.write_text(json.dumps(dict(schema=RK.CONFIG_SCHEMA, klists={"E4": e.h3b_sha})), encoding="ascii")
    return {
        "k not in the list": argv(e, k=14001),
        "k of another block's list": argv(e, k=14002),
        "k outside the block": argv(e, k=15000),
        "two k": argv(e, extra=["--k", "14011"]),
        "list digest differs": argv(e, digest="0" * 64),
        "list digest of another file": argv(e, digest=e.sub_sha),
        "digest twice (command line and config)": argv(e, extra=["--config", str(cfg), "--config-sha256",
                                                                 sha(cfg)]),
        "E2-M1, a k of E4's": argv(e, block="E2-M1", k=14003),
        "E2-M8 (its own labeller package)": argv(e, block="E2-M8", k=14002),
        "E3-sub, a k of E4's": argv(e, block="E3-sub", klists=e.sub, digest=e.sub_sha, k=14011, draw=d14011),
        "run root elsewhere": argv(e, run="../elsewhere"),
        "run name a path": argv(e, run="a/b"),
        "job elsewhere": argv(e, extra=["--job", ".."]),
        "job a path": argv(e, extra=["--job", "x/y"]),
        "draw of another k": argv(e, draw=d14011),
        "draw naming no k": argv(e, draw=str(nok)),
        "draw naming two k": argv(e, draw=str(two)),
        "no task.pkl": argv(e, draw=str(e.base / "src" / "F3_G-ind" / "k14003")),
        "no version src": ["--block", "E4", "--klists", e.h3b, "--klists-sha256", e.h3b_sha, "--k", "14003",
                           "--draw", e.draw, "--version-src", str(e.base / "absent"), "--run", "r",
                           "--avmin-decision", e.dec, "--"] + LAB,
        "--import-certs": argv(e, lab=LAB + ["--import-certs", "c.json"]),
        "--census": argv(e, lab=LAB + ["--census", "F3/G-ind:14003"]),
        "--dev": argv(e, lab=LAB + ["--dev", "ops-f3-002:0"]),
        "--slot": argv(e, lab=LAB + ["--slot", "census:F3/G-ind:14003"]),
        "--out": argv(e, lab=LAB + ["--out", str(e.base / "x")]),
        "--bundle": argv(e, lab=LAB + ["--bundle", str(e.base / "x")]),
        "--stage1-also by hand": argv(e, lab=LAB + ["--stage1-also", "pipe_scaling"]),
        "--verify": argv(e, lab=["--verify", "c.json"]),
        "--recheck": argv(e, lab=LAB + ["--recheck", "c.json"]),
        "open_rows (A(a) only)": argv(e, lab=LAB + ["--doc-override", "open_rows=widest"]),
        "an abbreviation": argv(e, lab=LAB + ["--imp", "c.json"]),
        "an option as --opt=value": argv(e, lab=["--setting=documented"]),
        "a labeller option twice": argv(e, lab=LAB + ["--budget", "20"]),
        "a labeller option without a value": argv(e, lab=LAB + ["--label"]),
        "a setting the labeller has not": argv(e, lab=["--setting", "bogus", "--sub-minimum", "on"]),
        "a budget that is no number": argv(e, lab=["--budget", "x"]),
        "a short option": argv(e, lab=LAB + ["-h"]),
        "a wrapper option twice": argv(e, extra=["--run", "again"]),
        "a wrapper option as --opt=value": argv(e, extra=["--job=x"]),
        "an unknown wrapper option": argv(e, extra=["--draw-id", "x"]),
        "E4 without --avmin-decision": argv(e, dec=None),
        "--avmin-decision outside E4": argv(e, block="E2-M1", k=14002, dec=e.dec,
                                            draw=str(make_draw(e.base / "m1", 14002))),
        "a decision naming another k": argv(e, dec=other_dec),
        "a decision that is no AV-min record": argv(e, dec=e.h3b),
        "E4 labels without --sub-minimum on": argv(e, lab=["--setting", "wide", "--sub-minimum", "off"]),
        "task sha256 not hex": argv(e, extra=["--task-sha256", "XYZ"]),
    }


def test_refusals_exit_2_and_write_nothing(env, no_labeller, capsys):
    for why, a in refusal_cases(env).items():
        assert LR.main(a, _test=env.test) == 2, why
        assert written(env) == [], why
    err = capsys.readouterr().err
    assert "not in the verified E4 list" in err and "no --import-certs" in err and "A(a) only" in err


def test_a_finished_job_is_refused(env, no_labeller):
    out = f"{env.root}/k14003"
    os.makedirs(out)
    records_line(out, None)
    before = written(env)
    assert LR.main(argv(env), _test=env.test) == 2
    assert written(env) == before


@needs_pkg
def test_the_real_blocks_refuse_development_lists(env, no_labeller):
    """Without the test switch the blocks are E3, E4 and E2: the fake dev-e2 list is refused before anything is
    written (and nothing under D:/worldparts-data is touched: the refusal comes before the output root)."""
    assert LR.main(argv(env)) == 2


def test_input_hash_mismatches_exit_3(env, no_labeller, tmp_path):
    assert LR.main(argv(env, extra=["--task-sha256", "0" * 64]), _test=env.test) == 3
    (tmp_path / "src" / "F3_G-ind" / "k14003" / "a000" / "r1" / "plant.md").write_bytes(b"# another plant\n")
    assert LR.main(argv(env), _test=env.test) == 3  # r1/ is not the bundle AV-min read
    assert written(env) == []


def test_the_test_switch_opens_dev_e2_only(env):
    for block in ([13999, 14010], [14000, 15000]):
        with pytest.raises(ValueError):
            LR.main(argv(env), _test=dict(env.test, block=block))
    with pytest.raises(ValueError):
        LR.main(argv(env), _test=dict(env.test, data_root="D:/worldparts-data/labeller"))
    s = LR.settings()
    assert s["pkg"] == PKG and s["identity"] and not s["test"]


# ------------------------------------------------------------------------------------------- the frozen call


@pytest.fixture
def stub(monkeypatch):
    """call_labeller replaced: the stub gets the module the wrapper prepared and the argv it built, records both,
    runs ``body`` (default: a records.jsonl line with the draw folder's r1 hashes) and returns 0."""
    seen = types.SimpleNamespace(calls=[], body=None)

    def fake(mod, a):
        seen.calls.append((mod, list(a)))
        print("stub labeller: this line goes to labeller-output.txt")
        if seen.body is not None:
            return seen.body(mod, a)
        out = a[a.index("--out") + 1]
        draw = a[a.index("--draw") + 1]
        records_line(out, os.path.join(draw, "r1") if os.path.isdir(os.path.join(draw, "r1")) else None)
        return 0

    monkeypatch.setattr(LR, "call_labeller", fake)
    return seen


@needs_pkg
def test_e4_runs_the_frozen_labeller_with_only_its_guard_and_root_replaced(env, stub, capsys):
    tmp_before, env_before = tempfile.tempdir, {v: os.environ.get(v) for v in ("TMP", "TEMP", "TMPDIR")}
    task_sha = sha(os.path.join(env.draw, "task.pkl"))
    checks = {}

    def body(mod, a):
        fresh = fresh_frozen_module()
        diff = sorted(n for n in set(vars(fresh)) | set(vars(mod)) if not n.startswith("__") and (
            n not in vars(mod) or n not in vars(fresh) or not same(vars(mod)[n], vars(fresh)[n])))
        checks["diff"] = diff
        checks["file"] = RK.norm(mod.__file__)
        checks["scratch"] = mod.SCRATCH
        out = a[a.index("--out") + 1]
        mod.check_out_dir(out)  # the labeller's own check, on the replaced root
        mod.precheck_pickle(a[a.index("--draw") + 1])  # the labeller's own pre-check, through the replaced guard
        checks["tag"] = mod.check_existing_census_k(14003, task_sha)
        checks["tmp"] = tempfile.gettempdir()
        records_line(out, os.path.join(env.draw, "r1"))
        return 0

    stub.body = body
    assert LR.main(argv(env), _test=env.test) == 0
    mod, got = stub.calls[0]
    out = f"{env.root}/k14003"
    assert checks["diff"] == sorted(LR.REPLACED)  # the frozen module, but for its k guard and output root
    assert checks["file"] == RK.norm(os.path.join(PKG, "labeller.py")) and checks["scratch"] == env.root
    assert "H3b reported block E4" in checks["tag"]
    assert RK.norm(checks["tmp"]) == RK.norm(f"{out}/tmp")
    assert mod.main.__code__ == fresh_frozen_module().main.__code__  # the labeller's own main is the one called
    labels = "wrong_impeller_or_trim@P1"
    head = ["--draw", os.path.abspath(env.draw), "--version-src", os.path.abspath(env.src), "--out", out]
    assert got[:len(head) + len(LAB)] == head + LAB
    assert got[len(head) + len(LAB):len(head) + len(LAB) + 3] == ["--stage1-also", labels, "--stage1-also-source"]
    assert got[-1].startswith(f"AV-min decision.json sha256 {sha(env.dec)} via research/avmin_hypothesis.py "
                              f"sha256 {LR.EXTRACTOR_SHA256}: margin competitor wrong_impeller_or_trim@P1")
    # the run record
    start, end = RK.RunRecord(os.path.join(out, LR.RECORD_NAME)).lines()
    assert start["event"] == "start" and end["event"] == "end" and start["time_utc"] <= end["time_utc"]
    assert start["python"]["version"] == sys.version.split()[0]
    assert re.fullmatch(r"[0-9a-f]{40}", start["git"]["commit"]) and isinstance(start["git"]["dirty"], bool)
    assert start["package"]["sha256_checked"] == LR.PKG_SHA256 and start["labeller"]["replaced"] == list(LR.REPLACED)
    assert start["labeller"]["argv"] == got and start["labeller"]["scratch"] == env.root
    assert start["k"] == 14003 and start["block"] == "E4" and start["klist"]["sha256"] == env.h3b_sha
    assert start["klist"]["expected_from"] == dict(source="command line")
    assert start["draw"]["task_sha256"] == task_sha
    assert start["inputs"] == {RK.norm(os.path.join(env.draw, "task.pkl")): task_sha, RK.norm(env.h3b): env.h3b_sha,
                               RK.norm(env.dec): sha(env.dec)}
    assert start["avmin"]["extractor_sha256"] == LR.EXTRACTOR_SHA256 and start["avmin"]["labels"] == labels
    assert start["avmin"]["bundle_check_r1"]["match"]
    assert set(start["wrapper_files"]) == set(LR.OWN_FILES)
    assert end["exit"] == 0 and end["records_written"] and end["package_unchanged"] and end["task_unchanged"]
    assert end["avmin_bundle_check"]["match"]
    assert [(c["k"], c["ok"]) for c in end["guard_calls"]] == [(14003, True), (14003, True)]
    # console: one summary line; the labeller's output went to its file; temp settings restored
    console = capsys.readouterr().out
    assert "stub labeller" not in console and "exit 0" in console
    with open(os.path.join(out, LR.OUTPUT_NAME), encoding="utf-8") as fh:
        assert "stub labeller" in fh.read()
    assert not os.path.exists(os.path.join(out, "tmp"))
    assert tempfile.tempdir == tmp_before and {v: os.environ.get(v) for v in env_before} == env_before
    assert all(p in ("labeller", "labeller/reported", "labeller/reported/e4-test")
               or p.startswith("labeller/reported/e4-test/k14003") for p in written(env))
    # a second start of the finished job is refused
    assert LR.main(argv(env), _test=env.test) == 2


@needs_pkg
def test_the_replaced_guards_inside_the_frozen_module(env, tmp_path):
    st = LR.settings(env.test)
    kl = RK.load_klist(env.h3b, "E4", env.h3b_sha, st)
    existing, new, calls = LR.make_guards(kl, 14003, "a" * 64)
    mod = LR.prepare_labeller(PKG, existing, new, env.root)
    assert mod.check_existing_census_k is existing and mod.check_new_census_k is new and mod.SCRATCH == env.root
    mod.check_out_dir(f"{env.root}/job")
    for out in (str(tmp_path / "elsewhere"), "D:/worldparts-data/labeller/runs/x", env.root):
        with pytest.raises(SystemExit):
            mod.check_out_dir(out)  # the labeller's own check: strings only, nothing is created
    mod.precheck_pickle(str(tmp_path / "k14003" / "a000" / "task.pkl"))
    for refused in (lambda: mod.precheck_pickle(str(tmp_path / "k14011" / "a000" / "task.pkl")),
                    lambda: mod.precheck_pickle(str(tmp_path / "x" / "ops-f3-c14000" / "task.pkl")),
                    lambda: mod.check_existing_census_k(14003, "b" * 64),
                    lambda: mod.check_existing_census_k(12000),
                    lambda: mod.check_new_census_k(12000),
                    lambda: mod.slot_for(types.SimpleNamespace(task_id="ops-f3-c14011", family="F3",
                                                               generator="G-ind"))):
        with pytest.raises(SystemExit, match="reported run"):
            refused()
    assert [c["ok"] for c in calls] == [True, False, False, False, False, False, False]


@needs_pkg
def test_a_guard_refusal_during_the_run_exits_2(env, stub):
    stub.body = lambda mod, a: mod.check_existing_census_k(14011)
    assert LR.main(argv(env), _test=env.test) == 2
    end = RK.RunRecord(f"{env.root}/k14003/{LR.RECORD_NAME}").lines()[-1]
    assert end["exit"] == 2 and end["outcome"].startswith("refused by the replaced k guard")
    assert end["guard_calls"][-1] == dict(k=14011, sha256_given=False, ok=False) and not end["records_written"]


@needs_pkg
def test_the_labeller_declining_exits_4_and_a_restart_keeps_the_first_folder(env, stub):
    def ram(mod, a):
        raise SystemExit("only 1.0 GB RAM available (< 4.0 GB): not starting")

    stub.body = ram
    assert LR.main(argv(env), _test=env.test) == 4
    assert RK.RunRecord(f"{env.root}/k14003/{LR.RECORD_NAME}").lines()[-1]["outcome"].startswith(
        "the labeller declined: only 1.0 GB RAM")
    stub.body = None
    assert LR.main(argv(env), _test=env.test) == 0
    sup = f"{env.root}/superseded/k14003"
    assert [x["event"] for x in RK.RunRecord(f"{sup}/{LR.RECORD_NAME}").lines()] == ["start", "end"]
    start = RK.RunRecord(f"{env.root}/k14003/{LR.RECORD_NAME}").lines()[0]
    assert start["superseded"] == RK.norm(sup)


@needs_pkg
def test_a_crash_writes_the_end_line_and_raises(env, stub):
    def crash(mod, a):
        raise RuntimeError("stand-in crash")

    stub.body = crash
    with pytest.raises(RuntimeError):
        LR.main(argv(env), _test=env.test)
    end = RK.RunRecord(f"{env.root}/k14003/{LR.RECORD_NAME}").lines()[-1]
    assert end["exit"] == 1 and "stand-in crash" in end["outcome"]
    assert tempfile.tempdir is None or not tempfile.tempdir.replace("\\", "/").startswith(env.root)


@needs_pkg
def test_a_bundle_unlike_avmins_after_the_run_exits_3(env, stub):
    """--draw names task.pkl (no r1/ to compare before); the labeller's rendered bundle differs from AV-min's."""

    def other_bundle(mod, a):
        out = a[a.index("--out") + 1]
        with open(os.path.join(out, "records.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(draw=dict(bundle_sha256={"data/historian.csv": "0" * 64}))) + "\n")
        return 0

    stub.body = other_bundle
    assert LR.main(argv(env, draw=os.path.join(env.draw, "task.pkl")), _test=env.test) == 3
    end = RK.RunRecord(f"{env.root}/k14003/{LR.RECORD_NAME}").lines()[-1]
    assert end["records_written"] and not end["avmin_bundle_check"]["match"]


@needs_pkg
def test_a_pickle_changed_during_the_run_exits_3(env, stub):
    def change(mod, a):
        with open(os.path.join(env.draw, "task.pkl"), "ab") as fh:
            fh.write(b"\n")
        records_line(a[a.index("--out") + 1], os.path.join(env.draw, "r1"))
        return 0

    stub.body = change
    assert LR.main(argv(env), _test=env.test) == 3
    end = RK.RunRecord(f"{env.root}/k14003/{LR.RECORD_NAME}").lines()[-1]
    assert end["records_written"] and not end["task_unchanged"] and end["package_unchanged"]


def test_a_real_run_refuses_wrapper_files_that_are_not_a_commit(env, no_labeller, monkeypatch):
    """The identity check of a real run (settings without the test switch), wired here with the test's roots."""
    real = LR.settings

    def identity_on(test=None):
        return dict(real(test), identity=True)

    monkeypatch.setattr(LR, "settings", identity_on)
    monkeypatch.setattr(RK, "wrapper_identity_errors", lambda repo, files: ["stand-in: research/x.py changed"])
    assert LR.main(argv(env), _test=env.test) == 3
    assert written(env) == []


@needs_pkg
def test_the_e3_sub_and_e2_m1_blocks_and_the_config_route(env, stub):
    assert LR.main(argv(env, block="E3-sub", klists=env.sub, digest=env.sub_sha, run="e3y-test"), _test=env.test) == 0
    got = stub.calls[-1][1]
    assert "--stage1-also" not in got and got[got.index("--out") + 1].endswith("/e3y-test/k14003")
    d = str(make_draw(env.base / "m1", 14010))
    assert LR.main(argv(env, block="E2-M1", k=14010, draw=d, run="e2-test"), _test=env.test) == 0
    cfg = env.base / "reported-config.json"
    cfg.write_text(json.dumps(dict(schema=RK.CONFIG_SCHEMA, klists={"E2-M1": env.h3b_sha})), encoding="ascii")
    a = argv(env, block="E2-M1", k=14010, draw=d, run="e2-cfg")
    i = a.index("--klists-sha256")
    a[i:i + 2] = ["--config", str(cfg), "--config-sha256", sha(cfg)]
    assert LR.main(a, _test=env.test) == 0
    start = RK.RunRecord(f"{env.root.rsplit('/', 1)[0]}/e2-cfg/k14010/{LR.RECORD_NAME}").lines()[0]
    assert start["klist"]["expected_from"]["config_sha256"] == sha(cfg) and start["avmin"] is None


# ---------------------------------------------------------------------------------------------- the extractor


def ex():
    return RK.load_verified_module(LR.EXTRACTOR, "avmin_hypothesis", LR.EXTRACTOR_SHA256)


TRIM_P1 = ("wrong_impeller_or_trim@P1", ["wrong_impeller_or_trim"])


def rec(reasons=("R3",), best=("worn_pump@P1", ["worn_pump"]), comp=TRIM_P1):
    return dict(schema="avmin-decision/1", reasons=[dict(rule=r) for r in reasons],
                primary=dict(reading="documented/ticket"),
                readings={"documented/ticket": dict(best=dict(id=best[0], cls=best[1]))},
                margin=dict(competitor=None if comp is None else dict(id=comp[0], cls=comp[1])))


def test_the_extractor_reads_the_worlds_behind_the_decision():
    E = ex()
    r = E.extract(rec())  # R3: the margin competitor
    assert r["labels"] == "wrong_impeller_or_trim@P1" and [w["role"] for w in r["worlds"]] == ["margin competitor"]
    r = E.extract(rec(reasons=("R2a",), best=("pipe_scaling+worn_pump@TP1", ["pipe_scaling", "worn_pump"])))
    assert r["labels"] == "pipe_scaling+worn_pump@TP1;wrong_impeller_or_trim@P1"
    r = E.extract(rec(reasons=(), comp=("worn_pump@P1[twin-sub:worn_pump]", ["no_fault"])))  # an ACCEPT
    assert r["labels"] == "worn_pump@P1:sub"
    assert E.extract(rec(reasons=("R1",), comp=None))["labels"] is None
    r = E.extract(rec(reasons=("R2b",), best=("wrong_impeller_or_trim@P1", ["wrong_impeller_or_trim"])))
    assert r["labels"] == "wrong_impeller_or_trim@P1" and len(r["worlds"]) == 2  # one world given once
    r = E.extract(rec(comp=("pressure_sensor_fault@PT-101:offset@0.250", ["pressure_sensor_fault"])))
    assert r["labels"] is None and "sensor" in r["skipped"][0]["why"]
    r = E.extract(rec(comp=("throttled_valve@V1+uv_lamp_degraded[free]", ["throttled_valve"])))
    assert r["labels"] == "throttled_valve+uv_lamp_degraded:sub"  # targetless: no host; the UV fault not counted
    r = E.extract(rec(comp=("worn_pump@P1", ["low_suction_level", "worn_pump"])))
    assert r["labels"] == "low_suction_level+worn_pump@P1"  # a counted low level read from the logged level
    for bad in (dict(rec(), schema="other"), dict(rec(), primary=None), dict(rec(), readings={}), [], None):
        with pytest.raises(ValueError):
            E.extract(bad)


@needs_pkg
def test_the_extractors_labels_resolve_in_the_frozen_labeller(env):
    E = ex()
    st = LR.settings(env.test)
    kl = RK.load_klist(env.h3b, "E4", env.h3b_sha, st)
    L = LR.prepare_labeller(PKG, *LR.make_guards(kl, 14003, None)[:2], env.root)
    assert E.TARGETLESS == L.TARGETLESS and set(E.SENSOR) == set(L.SENSOR_FAULTS)
    TRIM = "wrong_impeller_or_trim"
    hyps = [L.Hyp("H02", (("pipe_scaling", None),), None, ((8.0, 50.0),)),
            L.Hyp("H04", ((TRIM, "P1"),), None, ((4.0, 15.0),)), L.Hyp("H05", ((TRIM, "P2"),), None, ((4.0, 15.0),)),
            L.Hyp("H06", (("pipe_scaling", None), ("worn_pump", "TP1")), None, ((8.0, 50.0), (5.0, 30.0)), "pair"),
            L.Hyp("B01", ((TRIM, "P1"),), None, ((0.0, 4.0),), "variant", "no", sides=("sub",))]

    def ids(text):
        return [(h.hid if h else None, why) for _, h, why in L.resolve_forced(text, hyps, lambda n: ["P1", "P2"])]

    assert ids(E.extract(rec())["labels"]) == [("H04", "")]
    r = E.extract(rec(reasons=("R2a",), best=("pipe_scaling+worn_pump@TP1", ["pipe_scaling", "worn_pump"])))
    assert ids(r["labels"]) == [("H06", ""), ("H04", "")]
    assert ids(E.extract(rec(reasons=(), comp=(f"{TRIM}@P1[twin-sub:{TRIM}]", ["no_fault"])))["labels"]) == \
        [("B01", "")]
