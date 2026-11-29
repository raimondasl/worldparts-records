"""Tests of research/reported_k.py, the shared module of the H3b reported-run wrappers (H3B-WORKPLAN L9, A14, E2c).

The one set of refusal tests for the k lists, their digests, the output root and the provenance. Development k only:
every k list here is a fake file of dev-e2 k (14000-14999) in a temporary folder, read through the test switch
(``settings(test=...)``), or read without it to show that the real blocks refuse it. Nothing is drawn, no draw is
opened, and nothing is written under D:/worldparts-data. Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_reported_k.py -q \\
        -p no:cacheprovider
    # H3B_SCRIPTS: the folder of klists_h3b.py (default the research checkout's paper/h3b; skipped if absent)
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H3B = os.environ.get("H3B_SCRIPTS", "C:/Users/raimo/world-model/reports/opsbench/paper/h3b")

spec = importlib.util.spec_from_file_location("reported_k_under_test", os.path.join(ROOT, "research", "reported_k.py"))
RK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RK)

E4_KS = [14003, 14011, 14000, 14019, 14008]  # a fake E4 order
M1_KS = [14010, 14002, 14018]
SUB_KS = [14016, 14003]


def sha(path) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


@pytest.fixture
def st(tmp_path):
    return RK.settings(dict(block=[14000, 14999], data_root=str(tmp_path / "data")))


@pytest.fixture
def files(tmp_path):
    h3b = tmp_path / "KLISTS-H3B.json"
    h3b.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E4": E4_KS, "E2-M1": M1_KS}))
    sub = tmp_path / "SUBSAMPLE-H3A.json"
    sub.write_bytes(RK.fake_klists_bytes("subsample-h3a", {"E3-sub": SUB_KS}))
    return dict(h3b=str(h3b), sub=str(sub), h3b_sha=sha(h3b), sub_sha=sha(sub))


# ------------------------------------------------------------------------------------ constants and switch


@pytest.fixture(scope="module")
def h3b_scripts():
    """klists_h3b.py, which loads the frozen h3a/klists.py by its pinned hash (standard library only)."""
    path = os.path.join(H3B, "klists_h3b.py")
    if not os.path.isfile(path):
        pytest.skip(f"{path} absent")
    saved, dwb = list(sys.path), sys.dont_write_bytecode
    try:
        s = importlib.util.spec_from_file_location("klists_h3b_under_test", path)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
    finally:
        sys.path[:], sys.dont_write_bytecode = saved, dwb
    return m


def test_constants_match_the_k_list_scripts(h3b_scripts):
    K = h3b_scripts.K  # h3a/klists.py
    blocks = {b["name"]: (b["lo"], b["hi"]) for b in K.BLOCKS}
    assert RK.CENSUS_BLOCKS == {n: blocks[n] for n in ("E3", "E4", "E2")}
    assert RK.TEST_BLOCK == blocks["dev-e2"]
    assert RK.LAYOUT_H3B == h3b_scripts.LAYOUT and RK.DERIVATION_H3A == K.DERIVATION
    assert RK.H3A_KLISTS_SHA256 == h3b_scripts.H3A_KLISTS_SHA256
    assert RK.REPORTED_BLOCKS["E4"]["path"] == ("lists", "E4", *h3b_scripts.E4_STRATA)
    assert {RK.REPORTED_BLOCKS[b]["path"][2] for b in ("E2-M1", "E2-M8")} == set(h3b_scripts.E2_STRATA)
    assert RK.REPORTED_BLOCKS["E3-sub"]["cell"] == K.SUB_CELL
    assert all(s["cell"] == "F3/G-ind" for s in RK.REPORTED_BLOCKS.values())


def test_the_test_switch_opens_dev_e2_only(tmp_path):
    root = str(tmp_path / "data")
    s = RK.settings(dict(block=[14000, 14999], data_root=root))
    assert s["test"] and set(s["census"].values()) == {(14000, 14999)}
    for block in ([13999, 14010], [14990, 15000], [14010, 14000], [10000, 10010]):
        with pytest.raises(ValueError):
            RK.settings(dict(block=block, data_root=root))
    for bad in ("D:/worldparts-data", "D:/worldparts-data/labeller/x", "d:\\WORLDPARTS-DATA\\avmin"):
        with pytest.raises(ValueError):
            RK.settings(dict(block=[14000, 14999], data_root=bad))
    real = RK.settings()
    assert not real["test"] and real["census"] == RK.CENSUS_BLOCKS and real["data_root"] == "D:/worldparts-data"


def test_fake_lists_hold_dev_e2_k_only():
    for ks in ([15000], [13999], [14000, True]):
        with pytest.raises(ValueError):
            RK.fake_klists_bytes("klists-h3b", {"E4": ks})
    with pytest.raises(ValueError):
        RK.fake_klists_bytes("subsample-h3a", {"E4": [14000]})  # E4 is not a subsample block


# ---------------------------------------------------------------------------------------------------- k lists


def test_lists_load_and_verify(st, files, tmp_path):
    e4 = RK.load_klist(files["h3b"], "E4", files["h3b_sha"], st)
    assert e4["ks"] == tuple(E4_KS) and e4["sha256"] == files["h3b_sha"] and e4["census_range"] == (14000, 14999)
    assert RK.load_klist(files["h3b"], "E2-M1", files["h3b_sha"], st)["ks"] == tuple(M1_KS)
    assert RK.load_klist(files["sub"], "E3-sub", files["sub_sha"], st)["ks"] == tuple(SUB_KS)
    with pytest.raises(RK.Refused):  # m8_frame "off": no M8 list in the file
        RK.load_klist(files["h3b"], "E2-M8", files["h3b_sha"], st)
    alias = tmp_path / "KLISTS-H3B-m8.json"
    alias.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E4": E4_KS, "E2-M1": M1_KS}, m8_frame="M1"))
    assert RK.load_klist(str(alias), "E2-M8", sha(alias), st)["ks"] == tuple(M1_KS)  # M8 takes M1's list
    for k in E4_KS:
        assert RK.check_k(k, e4) == k


def test_a_k_not_in_the_list_is_refused(st, files):
    e4 = RK.load_klist(files["h3b"], "E4", files["h3b_sha"], st)
    for k in (14001, 14002, 14998):  # inside the block, not in the list (14002 is M1's, not E4's)
        with pytest.raises(RK.Refused, match="not in the verified E4 list"):
            RK.check_k(k, e4)
    for k in (15000, 13999):
        with pytest.raises(RK.Refused, match="outside census block"):
            RK.check_k(k, e4)
    for k in (True, "14003", 14003.0):
        with pytest.raises(RK.Refused):
            RK.check_k(k, e4)
    with pytest.raises(RK.Refused):
        RK.parse_k("14003,14011")
    with pytest.raises(RK.Refused):
        RK.parse_k("-1")
    assert RK.parse_k("14003") == 14003


def test_the_real_blocks_refuse_a_development_list(files):
    """Without the test switch the blocks are E3, E4 and E2: a list of dev-e2 k is refused as a whole."""
    for block, path, digest in (("E4", files["h3b"], files["h3b_sha"]), ("E2-M1", files["h3b"], files["h3b_sha"]),
                                ("E3-sub", files["sub"], files["sub_sha"])):
        with pytest.raises(RK.Refused, match="outside census block"):
            RK.load_klist(path, block, digest, RK.settings())


def test_a_list_whose_digest_differs_is_refused(st, files, tmp_path):
    with pytest.raises(RK.Refused, match="k-list digest"):
        RK.load_klist(files["h3b"], "E4", "0" * 64, st)
    with pytest.raises(RK.Refused, match="k-list digest"):  # the subsample's digest given for KLISTS-H3B
        RK.load_klist(files["h3b"], "E4", files["sub_sha"], st)
    with pytest.raises(RK.Refused):
        RK.load_klist(str(tmp_path / "absent.json"), "E4", files["h3b_sha"], st)
    with pytest.raises(RK.Refused):
        RK.load_klist(files["h3b"], "E5", files["h3b_sha"], st)


def test_a_file_of_another_layout_or_edited_is_refused(st, files, tmp_path):
    with pytest.raises(RK.Refused, match="not a klists-h3b file"):  # a subsample file named as E4's
        RK.load_klist(files["sub"], "E4", files["sub_sha"], st)
    with pytest.raises(RK.Refused, match="not a subsample-h3a file"):
        RK.load_klist(files["h3b"], "E3-sub", files["h3b_sha"], st)
    t = json.loads(open(files["h3b"], encoding="ascii").read())
    t["lists"]["E4"]["F3/G-ind"][:2] = t["lists"]["E4"]["F3/G-ind"][1::-1]  # reordered after derivation
    edited = tmp_path / "edited.json"
    edited.write_text(json.dumps(t, indent=1) + "\n", encoding="ascii")
    with pytest.raises(RK.Refused, match="internal digest"):  # the expected digest is the edited file's own
        RK.load_klist(str(edited), "E4", sha(edited), st)
    t2 = json.loads(open(files["h3b"], encoding="ascii").read())
    t2["h3a_klists_sha256"] = "1" * 64
    t2["digest"] = RK.sha_bytes(RK.canonical({k: v for k, v in t2.items() if k != "digest"}))
    other = tmp_path / "other-h3a.json"
    other.write_text(json.dumps(t2), encoding="ascii")
    with pytest.raises(RK.Refused, match="not derived by the H3a klists.py"):
        RK.load_klist(str(other), "E4", sha(other), st)
    for sub in ([14016, 14016], [], [14016, "14003"], [14016, 14003.5]):
        bad = tmp_path / "bad-sub.json"
        bad.write_text(json.dumps(dict(status="ok", sub=sub, klists_sha256="0" * 64)), encoding="ascii")
        with pytest.raises(RK.Refused):
            RK.load_klist(str(bad), "E3-sub", sha(bad), st)
    inc = tmp_path / "incomplete-sub.json"
    inc.write_text(json.dumps(dict(status="incomplete", sub=SUB_KS, klists_sha256="0" * 64)), encoding="ascii")
    with pytest.raises(RK.Refused, match="not a subsample-h3a file"):
        RK.load_klist(str(inc), "E3-sub", sha(inc), st)


def test_the_expected_digest_comes_from_the_command_line_or_a_hashed_config(files, tmp_path):
    assert RK.expected_digest("E4", files["h3b_sha"]) == (files["h3b_sha"], dict(source="command line"))
    cfg = tmp_path / "reported-config.json"
    cfg.write_text(json.dumps(dict(schema=RK.CONFIG_SCHEMA, klists={"E4": files["h3b_sha"],
                                                                    "E3-sub": files["sub_sha"]})), encoding="ascii")
    got, src = RK.expected_digest("E4", config=str(cfg), config_sha256=sha(cfg))
    assert got == files["h3b_sha"] and src["source"] == "config" and src["config_sha256"] == sha(cfg)
    assert RK.expected_digest("E3-sub", config=str(cfg), config_sha256=sha(cfg))[0] == files["sub_sha"]
    refusals = [
        dict(),  # no source
        dict(sha256=files["h3b_sha"], config=str(cfg), config_sha256=sha(cfg)),  # two sources
        dict(sha256=files["h3b_sha"].upper()),
        dict(sha256=files["h3b_sha"][:63]),
        dict(config=str(cfg)),  # the config's own digest not given
        dict(config=str(cfg), config_sha256="0" * 64),  # the config's digest differs
        dict(config=str(tmp_path / "absent.json"), config_sha256="0" * 64),
    ]
    for kw in refusals:
        with pytest.raises(RK.Refused):
            RK.expected_digest("E4", **kw)
    with pytest.raises(RK.Refused, match="no h3b-reported-config/1 digest for block E2-M1"):
        RK.expected_digest("E2-M1", config=str(cfg), config_sha256=sha(cfg))
    other = tmp_path / "other-schema.json"
    other.write_text(json.dumps(dict(schema="other/1", klists={"E4": files["h3b_sha"]})), encoding="ascii")
    with pytest.raises(RK.Refused):
        RK.expected_digest("E4", config=str(other), config_sha256=sha(other))


def test_the_k_guard_accepts_the_run_k_only(st, files):
    e4 = RK.load_klist(files["h3b"], "E4", files["h3b_sha"], st)
    calls = []
    g = RK.k_guard(e4, [14003], task_sha256="a" * 64, calls=calls)
    assert "E4" in g(14003) and "E4" in g("14003", "a" * 64)
    for bad in ((14011,), (14011, "a" * 64), (14001,), (14003, "b" * 64), ("x",)):
        with pytest.raises(SystemExit):
            g(*bad)
    assert [c["ok"] for c in calls] == [True, True, False, False, False, False, False]
    assert calls[0] == dict(k=14003, sha256_given=False, ok=True)
    with pytest.raises(RK.Refused):  # a guard is built only for listed k
        RK.k_guard(e4, [14001])


def test_the_census_k_a_path_names():
    named = RK.ks_named_by_path
    assert named("D:/x/F3_G-ind/k14003/a000/task.pkl") == [14003]
    assert named("D:/x/mut/k14003.pkl") == [14003]
    assert named("D:\\x\\certs\\ops-f3-c14011\\cert.json") == [14011]
    assert named("D:/x/e2-m1-2hz/F3_G-ind/k14003/a000/mut") == [14003]
    assert named("D:/x/run-k2x/kx/a000/task.pkl") == []
    assert named("D:/x/k14003/ops-f3-c14011") == [14003, 14011]


# ------------------------------------------------------------------------------------------------ output root


def test_the_output_root(st, tmp_path):
    data = st["data_root"]
    root, out = RK.job_dir("labeller", "e4-head-c01", "k14003", st)
    assert root == f"{data}/labeller/reported/e4-head-c01" and out == f"{root}/k14003"
    real_root, real_out = RK.job_dir("avmin", "e4-head-c01", "Job_1.a", RK.settings())
    assert real_root == "D:/worldparts-data/avmin/reported/e4-head-c01" and real_out.endswith("/Job_1.a")
    for run in ("..", ".", "a/b", "a\\b", "", "-x", "con", "nul.txt", "x.", "a b", "C:", "k" * 101):
        with pytest.raises(RK.Refused):
            RK.job_dir("labeller", run, "job", st)
        with pytest.raises(RK.Refused):
            RK.job_dir("labeller", "run", run, st)
    with pytest.raises(RK.Refused):
        RK.job_dir("census", "run", "job", st)  # not a reported area
    for bad in (f"{root}/../elsewhere", f"{root}/a/b", root, str(tmp_path / "elsewhere"), f"{root}x/job",
                "D:/worldparts-data/labeller/runs/x"):
        with pytest.raises(RK.Refused):
            RK.check_under(bad, root, depth=1)
    assert RK.check_under(f"{root}/x/../job", root, depth=1) == RK.norm(f"{root}/job")


def test_a_junction_under_the_area_root_is_refused(st, tmp_path):
    winapi = pytest.importorskip("_winapi")
    if not hasattr(winapi, "CreateJunction"):
        pytest.skip("no junctions here")
    target = tmp_path / "elsewhere"
    target.mkdir()
    root = RK.run_root("labeller", "linked", st)
    os.makedirs(os.path.dirname(root))
    winapi.CreateJunction(str(target), root.replace("/", "\\"))
    try:
        with pytest.raises(RK.Refused, match="link or junction"):
            RK.job_dir("labeller", "linked", "job", st)
    finally:
        os.rmdir(root)  # removes the junction only


# ------------------------------------------------------------------------------------------------- provenance


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@invalid",
                           "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, check=True)


def test_git_state_and_the_wrappers_identity(tmp_path):
    g = RK.git_state(ROOT)
    assert re.fullmatch(r"[0-9a-f]{40}", g["commit"]) and isinstance(g["dirty"], bool) and g["repo"] == RK.norm(ROOT)
    none = RK.git_state(tmp_path)
    assert none["commit"] is None and none["dirty"] is None
    assert RK.wrapper_identity_errors(tmp_path, ["w.py"])  # no commit readable
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "w.py").write_text("x = 1\n", encoding="ascii")
    (repo / "other.py").write_text("y = 1\n", encoding="ascii")
    _git(repo, "add", "w.py", "other.py")
    _git(repo, "commit", "-q", "-m", "c")
    assert RK.wrapper_identity_errors(repo, ["w.py"]) == []
    (repo / "other.py").write_text("y = 2\n", encoding="ascii")  # another file's change is recorded, not refused
    assert RK.wrapper_identity_errors(repo, ["w.py"]) == [] and RK.git_state(repo)["dirty"] is True
    (repo / "w.py").write_text("x = 2\n", encoding="ascii")
    assert RK.wrapper_identity_errors(repo, ["w.py"])
    _git(repo, "checkout", "-q", "--", "w.py")
    (repo / "new.py").write_text("z = 1\n", encoding="ascii")
    assert RK.wrapper_identity_errors(repo, ["new.py"])  # untracked
    assert RK.git_state(repo)["untracked"] == ["new.py"]


def test_the_run_record(tmp_path):
    inp = tmp_path / "task.pkl"
    inp.write_bytes(b"not a pickle")
    rr = RK.RunRecord(tmp_path / "run.jsonl")
    s = rr.start(argv=["--k", "14003"], inputs=RK.inputs_sha256([inp]))
    e = rr.end(exit=0)
    lines = rr.lines()
    assert [x["event"] for x in lines] == ["start", "end"] and lines[0] == json.loads(json.dumps(s, default=str))
    assert lines[0]["python"]["version"] == sys.version.split()[0] and lines[0]["python"]["full"] == sys.version
    assert lines[0]["inputs"] == {RK.norm(inp): sha(inp)}
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", s["time_utc"]) and s["time_utc"] <= e["time_utc"]
    with open(rr.path, "ab") as fh:  # a line cut short by a crash
        fh.write(b'{"event": "st')
    rr.start(argv=[])
    assert [x and x["event"] for x in rr.lines()] == ["start", "end", None, "start"]


def test_pinned_files_and_the_verified_module(tmp_path):
    p = tmp_path / "mod.py"
    p.write_bytes(b"VALUE = 41 + 1\n")
    good = sha(p)
    assert RK.pinned_errors(tmp_path, {"mod.py": good}) == []
    assert RK.pinned_errors(tmp_path, {"mod.py": "0" * 64})
    assert RK.pinned_errors(tmp_path, {"absent.py": good})
    try:
        m = RK.load_verified_module(str(p), "reported_k_test_mod", good)
        assert m.VALUE == 42 and RK.norm(m.__file__) == RK.norm(p)
    finally:
        sys.modules.pop("reported_k_test_mod", None)
    with pytest.raises(RK.HashMismatch):
        RK.load_verified_module(str(p), "reported_k_test_mod2", "0" * 64)
    assert "reported_k_test_mod2" not in sys.modules
