"""Tests of research/e3_gate_run.py, the H3a E3 gate runner (PREREG-H3A 10.2.7; CENSUS.md section 7).

Development k only. Every draw here is a census k of dev-avmin (13104, 13112), made through the test switch
(``main(argv, _test=...)``), which opens no k outside 13000-13499 and no root under D:/worldparts-data. The refusal
tests use synthetic k lists over the E3 block and call ``check`` (which imports and draws nothing) or ``main`` with
``load_census_x`` replaced by a function that fails the test, so a refusal that did not happen cannot draw. The saved
development gate runs under D:/worldparts-data/avmin/gate are only read (a checkpoint is copied before any use).

Fast: the constants against h3a/build_jobs.py; the test switch (the only way to a cap other than 16 CPU-hours or to
regrade-only); every refusal, malformed k-list and subsample files included; the k rule against
``build_jobs.accepts`` on the same command lines (build_jobs.py imported from its path; skipped if absent); a hash
mismatch exits 3, and import_version's identity check is a mismatch; replay_state's reading of the NeedsFit frames,
and the seqval names it reads, in both exports.
Slow (``-m slow``; one subprocess at a time, about 8 CPU-minutes in all, almost all of it the two screens): the screen
on k13104 at HEAD reproduces the saved screen of tol-20261010-k13104 (labels and Delta chi2); the same draw's screen
at 0bc65c2 runs to the end; the nested regrade of the saved frozen run full-20261011-k13062 reproduces
regrade_ra_nested.out.jsonl (R-a 25/25, undecided at n = 25) with no fit made, and its continuation stops at a tiny
cap; the whole full gate through main() on that saved run (as built, regrade, continue or regrade-only); a full gate
with a tiny cap stops with exit 0 and "no verdict (cap)", and started again it does not redo its as-built part; the
refusals and mismatches found after the code is imported; exit 0 on a forced no clean draw, exit 1 on a forced crash.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. $PY -P -m pytest tests/test_e3_gate_run.py -q -p no:cacheprovider \
        -m "not slow"   # seconds
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. $PY -P -m pytest tests/test_e3_gate_run.py -q -p no:cacheprovider \
        -m slow         # about 8 CPU-minutes
    # E3_GATE_SRC_6613304, E3_GATE_SRC_0BC65C2: copies of the census exports to draw from (default: the exports
    # themselves, which the runner only reads); E3_GATE_DEV: the development gate runs (default
    # D:/worldparts-data/avmin/gate, only read); H3A_SCRIPTS: the folder of build_jobs.py and klists.py
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH = os.path.join(ROOT, "research")
RUNNER = os.path.join(RESEARCH, "e3_gate_run.py")
SRC = {v: os.environ.get(f"E3_GATE_SRC_{v.upper()}", f"D:/worldparts-data/census/src-{v}")
       for v in ("6613304", "0bc65c2")}
DEV = os.environ.get("E3_GATE_DEV", "D:/worldparts-data/avmin/gate")
H3A = os.environ.get("H3A_SCRIPTS", "C:/Users/raimo/world-model/reports/opsbench/paper/h3a")
DEV_K = (13104, 13108, 13112)  # dev-avmin: k13104 the measured single-fault station; 13108 an ambiguous slot

spec = importlib.util.spec_from_file_location("e3_gate_run_under_test", RUNNER)
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def posix(p) -> str:
    return str(p).replace("\\", "/")


@pytest.fixture
def no_draw(monkeypatch):
    """Refusal tests: census_x must never be loaded, so nothing can be imported or drawn even if a refusal failed."""

    def fail():
        raise AssertionError("census_x loaded: a refusal did not happen")

    monkeypatch.setattr(G.CR, "load_census_x", fail)


@pytest.fixture(scope="module")
def h3a():
    """h3a/build_jobs.py (and klists.py beside it), imported from their path; nothing else of the process changes."""
    path = os.path.join(H3A, "build_jobs.py")
    if not os.path.isfile(path):
        pytest.skip(f"{path} absent")
    saved, dwb = list(sys.path), sys.dont_write_bytecode
    try:
        s = importlib.util.spec_from_file_location("h3a_build_jobs_gate", path)
        bj = importlib.util.module_from_spec(s)
        s.loader.exec_module(bj)
    finally:
        sys.path[:], sys.dont_write_bytecode = saved, dwb
    return bj, bj.KL


@pytest.fixture
def needs_src():
    if not os.path.isfile(os.path.join(SRC["6613304"], ".census-commit")):
        pytest.skip(f"no census export at {SRC['6613304']}")


# ------------------------------------------------------------------------------------------- constants


def test_constants_match_the_h3a_scripts(h3a):
    bj, KL = h3a
    assert bj.CFG["gate"] == "research/e3_gate_run.py"
    assert G.SCREEN_ROOT + "/" == bj.CFG["sealed"] + "/screen/" and G.SEALED == bj.CFG["sealed"]
    assert G.FULL_AFTER_H3B == bj.FULL_AFTER_H3B
    assert G.FULL_ROOT + "/" == (bj.CFG["full_out"] if bj.FULL_AFTER_H3B else bj.CFG["sealed"]) + "/full/"
    assert G.SCREEN_STAGE == bj.SCREEN_STAGE and G.FULL_CAP_H == bj.FULL_CAP_H and G.RA_CORRECTED == bj.RA_CORRECTED
    assert set(G.RA_MODES) == {"continue", "regrade-only"} and G.RA_CORRECTED in G.RA_MODES
    assert G.BLOCKS["E3"] == KL.E3_BLOCK and "/".join(G.CELL) == KL.SUB_CELL
    assert sorted(G.CODE_HASH) == sorted(KL.VERSIONS) == sorted(G.CR.VERSIONS)
    assert all(G.TEST_BLOCK[0] <= k <= G.TEST_BLOCK[1] for k in DEV_K)


def test_head_code_hash_is_the_development_gate_runs():
    """CODE_HASH[6613304] is the content hash the development gate runs recorded (their code, bc70aa3, has HEAD's
    gate sources)."""
    p = os.path.join(DEV, "tol-20261010-k13104", "run.json")
    if not os.path.isfile(p):
        pytest.skip(f"{p} absent")
    with open(p, encoding="utf-8") as fh:
        assert json.load(fh)["provenance"]["seqval_code_hash_full"] == G.CODE_HASH["6613304"]


def test_the_test_switch_opens_development_k_only(tmp_path):
    roots = dict(screen_root=posix(tmp_path / "screen"), full_root=posix(tmp_path / "full"))
    assert G.settings(dict(block=[13104, 13112], **roots))["block"] == (13104, 13112)
    for block in ([1000, 2999], [0, 50], [11000, 11007], [13490, 13500], [13500, 13999], [13112, 13104]):
        with pytest.raises(ValueError):
            G.settings(dict(block=block, **roots))
    for bad in ("D:/worldparts-data/census/sealed-h3a/screen", "D:/worldparts-data/avmin/gate/x"):
        with pytest.raises(ValueError):
            G.settings(dict(block=[13104, 13104], screen_root=bad, full_root=roots["full_root"]))
    with pytest.raises(ValueError):
        G.main(["--stage", "screen"], _test=dict(block=[1000, 1001], **roots))
    s = G.settings()
    assert s["block"] == (1000, 2999) and s["screen_root"] == G.SCREEN_ROOT and s["full_root"] == G.FULL_ROOT
    assert not s["test"] and s["seed_wait_s"] == 24 * 3600


@pytest.mark.parametrize("which", ["census_x.py", "census_registry.json"])
def test_hash_mismatch_exits_3(tmp_path, which):
    """A copy of the runner beside a census_x.py or registry with one byte added refuses to start (exit 3)."""
    d = tmp_path / "research"
    d.mkdir()
    for f in ("e3_gate_run.py", "census_reported.py", "census_x.py", "census_registry.json"):
        shutil.copyfile(os.path.join(RESEARCH, f), d / f)
    with open(d / which, "ab") as fh:
        fh.write(b"\n")
    s = importlib.util.spec_from_file_location("e3_gate_run_copy", d / "e3_gate_run.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    m.CR.load_census_x = lambda: pytest.fail("census_x loaded after a hash mismatch")
    assert m.main(["--stage", "screen"]) == 3


# ----------------------------------------------------------------------------------------------- refusals


@pytest.fixture
def e3(tmp_path):
    """Synthetic k lists and subsample over the E3 block (never drawn): three k per template, an E3-sub order of the
    frame's first 50 k, a subsample of its first 8, a full-gate list of the subsample's first 3."""
    cell_n = G.CR.CELL_N
    e3_x = {f"{c}|j{j}": [k for k in range(1000, 1100) if k % n == j][:3] for c, n in cell_n.items()
            for j in range(n)}
    order = [k for k in range(1000, 1200) if k % 8 in (0, 2, 3, 6)][:50]
    kl = (json.dumps(dict(e3_x=e3_x, e3_sub_order=order), indent=1) + "\n").encode()
    sub = (json.dumps(dict(sub=order[:8], full_gate_k=order[:3]), indent=1) + "\n").encode()
    nofull = (json.dumps(dict(sub=order[:8]), indent=1) + "\n").encode()
    for name, b in (("KLISTS.json", kl), ("SUBSAMPLE.json", sub), ("SUBSAMPLE-nofull.json", nofull)):
        (tmp_path / name).write_bytes(b)
    return dict(kl=posix(tmp_path / "KLISTS.json"), kl_sha=sha(kl), sub=posix(tmp_path / "SUBSAMPLE.json"),
                sub_sha=sha(sub), nofull=posix(tmp_path / "SUBSAMPLE-nofull.json"), nofull_sha=sha(nofull),
                e3_x=e3_x, order=order, subk=order[:8], fullk=order[:3], tmp=tmp_path)


def full_extra(k, version="6613304", cap="16.0", mode="continue", seed=None):
    return ("--seed-from", seed or f"{G.SCREEN_ROOT}/{version}/k{k:05d}", "--cpu-cap-h", cap, "--ra-corrected", mode)


def argv(e, stage="screen", k=None, out=None, extra=None, src=None, kl_sha=None, sub=None, sub_sha=None,
         version="6613304", kk=None):
    k = e["fullk"][0] if k is None else k
    if out is None:
        out = f"{G.SCREEN_ROOT if stage != 'full' else G.FULL_ROOT}/{version}/k{k:05d}"
    if extra is None:
        extra = full_extra(k, version) if stage == "full" else ()
    return ["--stage", stage, "--block", "E3", "--version-src", src or SRC[version], "--klists", e["kl"],
            "--klists-sha256", kl_sha or e["kl_sha"], "--subsample", sub or e["sub"],
            "--subsample-sha256", sub_sha or e["sub_sha"], *extra, "--out", out, "--k", kk or str(k)]


def errors(args):
    a, ctx, errs = G.check(args)
    return errs


def test_well_formed_jobs_pass_every_check(e3, needs_src):
    """The baselines the refusal tests change one thing in (check only: nothing is imported or drawn)."""
    e = e3
    for k in e["subk"]:
        assert errors(argv(e, k=k)) == [], k
        assert errors(argv(e, k=k, version="0bc65c2")) == [], k
    for k in e["fullk"]:
        assert errors(argv(e, "full", k=k)) == [], k
        assert errors(argv(e, "full", k=k, extra=full_extra(k, cap="16"))) == [], k


def test_the_test_switch_takes_any_cap_and_both_readings(tmp_path, needs_src):
    """Outside the test switch a full gate takes only the frozen cap and reading (REFUSALS below); the tests need
    tiny caps and regrade-only. Still, no cap at 0, above 16 or not a number (check only: nothing is drawn)."""
    d = Dev(tmp_path)
    for cap, mode in (("0.0001", "continue"), ("0.5", "regrade-only"), ("16", "continue")):
        assert G.check(d.argv("full", 13104, extra=d.full_extra(13104, cap=cap, mode=mode)), d.test)[2] == []
    for cap in ("0", "16.5", "nan"):
        errs = G.check(d.argv("full", 13104, extra=d.full_extra(13104, cap=cap)), d.test)[2]
        assert any("--cpu-cap-h" in x for x in errs), (cap, errs)


def _xk(e):
    """A k of F1/G-ind's X list, in no subsample."""
    return next(k for k in e["e3_x"]["F1/G-ind|j0"] if k not in e["subk"])


def _seeded(e, seed):
    """A full gate on the first full-gate k, seeded from ``seed``."""
    return argv(e, "full", extra=full_extra(e["fullk"][0], seed=seed))


REFUSALS = {
    # name: (argv from the e3 fixture, a phrase of the refusal)
    "k below the block": (lambda e: argv(e, k=999), "k outside 1000-2999"),
    "k above the block": (lambda e: argv(e, k=3000), "k outside 1000-2999"),
    "development k on a reported run": (lambda e: argv(e, k=13104), "k outside 1000-2999"),
    "a screen k of the E3-sub order not in the subsample": (lambda e: argv(e, k=e["order"][20]),
                                                            "screen: k in the subsample"),
    "a screen k from another cell's list": (lambda e: argv(e, k=_xk(e)), "screen: k in the subsample"),
    "a full-gate k of the subsample not in the full-gate list": (lambda e: argv(e, "full", k=e["subk"][5]),
                                                                 "full gate: k in the full-gate list"),
    "a full gate with no full-gate list": (lambda e: argv(e, "full", sub=e["nofull"], sub_sha=e["nofull_sha"]),
                                           "full gate: k in the full-gate list"),
    "k-list digest": (lambda e: argv(e, kl_sha="0" * 64), "k-list digest"),
    "subsample digest": (lambda e: argv(e, sub_sha="f" * 64), "subsample digest"),
    "screen output under sealed-h3a/x/": (lambda e: argv(e, out=f"{G.SEALED}/x/6613304/k{e['fullk'][0]:05d}"),
                                          "screen: k in the subsample, output under"),
    "screen output under the full gate's root": (
        lambda e: argv(e, out=f"{G.FULL_ROOT}/6613304/k{e['fullk'][0]:05d}"), "screen: k in the subsample, output"),
    "full output under sealed-h3a/screen/": (
        lambda e: argv(e, "full", out=f"{G.SCREEN_ROOT}/6613304/k{e['fullk'][0]:05d}"), "full gate: k in the"),
    "full output under sealed-h3a/full/ (the O5b alternative)": (
        lambda e: argv(e, "full", out=f"{G.SEALED}/full/6613304/k{e['fullk'][0]:05d}"), "full gate: k in the"),
    "output that leaves its root by ..": (
        lambda e: argv(e, out=f"{G.SCREEN_ROOT}/../x/6613304/k{e['fullk'][0]:05d}"), "once normalised"),
    "output of another version": (lambda e: argv(e, out=f"{G.SCREEN_ROOT}/0bc65c2/k{e['fullk'][0]:05d}"),
                                  "--out must be"),
    "output of another k": (lambda e: argv(e, out=f"{G.SCREEN_ROOT}/6613304/k{e['fullk'][1]:05d}"),
                            "--out must be"),
    "two k": (lambda e: argv(e, kk=f"{e['fullk'][0]},{e['fullk'][1]}"), "--k: one census k"),
    "a range in --k": (lambda e: argv(e, kk=f"{e['fullk'][0]}-{e['fullk'][1]}"), "--k: one census k"),
    "a code root that is no census export": (lambda e: argv(e, src=posix(e["tmp"])), "--version-src"),
    "full gate without --seed-from": (lambda e: argv(e, "full", extra=full_extra(e["fullk"][0])[2:]),
                                      "needs --seed-from"),
    "full gate without --cpu-cap-h": (
        lambda e: argv(e, "full", extra=full_extra(e["fullk"][0])[:2] + full_extra(e["fullk"][0])[4:]),
        "needs --seed-from"),
    "full gate without --ra-corrected": (lambda e: argv(e, "full", extra=full_extra(e["fullk"][0])[:4]),
                                         "needs --seed-from"),
    "--seed-from of another version": (lambda e: _seeded(e, f"{G.SCREEN_ROOT}/0bc65c2/k{e['fullk'][0]:05d}"),
                                       "--seed-from must be"),
    "--seed-from of another k": (lambda e: _seeded(e, f"{G.SCREEN_ROOT}/6613304/k{e['fullk'][1]:05d}"),
                                 "--seed-from must be"),
    "--seed-from outside the screen root": (lambda e: _seeded(e, "D:/worldparts-data/avmin/gate/tol-20261010-k13104"),
                                            "--seed-from must be"),
    "--cpu-cap-h above the cap of O5": (lambda e: argv(e, "full", extra=full_extra(e["fullk"][0], cap="16.5")),
                                        "--cpu-cap-h"),
    "--cpu-cap-h below the cap of O5": (lambda e: argv(e, "full", extra=full_extra(e["fullk"][0], cap="8")),
                                        "--cpu-cap-h: 16.0, the cap of owner choice O5"),
    "--ra-corrected regrade-only (O15's alternative)": (
        lambda e: argv(e, "full", extra=full_extra(e["fullk"][0], mode="regrade-only")),
        "--ra-corrected: continue, owner choice O15"),
    "--cpu-cap-h 0": (lambda e: argv(e, "full", extra=full_extra(e["fullk"][0], cap="0")), "--cpu-cap-h"),
    "--cpu-cap-h nan": (lambda e: argv(e, "full", extra=full_extra(e["fullk"][0], cap="nan")), "--cpu-cap-h"),
    "a screen with --seed-from": (lambda e: argv(e, extra=full_extra(e["fullk"][0])[:2]), "the screen takes no"),
    "a screen with --cpu-cap-h": (lambda e: argv(e, extra=full_extra(e["fullk"][0])[2:4]), "the screen takes no"),
    "a screen with --ra-corrected": (lambda e: argv(e, extra=full_extra(e["fullk"][0])[4:]), "the screen takes no"),
}


@pytest.mark.parametrize("name", sorted(REFUSALS))
def test_each_refusal(e3, needs_src, no_draw, name):
    make, phrase = REFUSALS[name]
    args = make(e3)
    errs = errors(args)
    assert any(phrase in x for x in errs), (name, errs)
    assert G.main(args) == 2


@pytest.mark.parametrize("which,phrase", [("kl", "k-list digest"), ("sub", "subsample digest")])
def test_a_file_changed_after_its_digest_is_refused(e3, needs_src, no_draw, which, phrase):
    args = argv(e3)
    assert errors(args) == []
    with open(e3[which], "ab") as fh:
        fh.write(b" ")
    assert any(phrase in x for x in errors(args))
    assert G.main(args) == 2


@pytest.mark.parametrize("bad", ["repeated", "equals", "unknown", "block", "tol", "no subsample"])
def test_command_line_refusals_exit_2(e3, needs_src, no_draw, bad):
    args = argv(e3)
    if bad == "repeated":  # build_jobs.accepts reads the first --k, argparse would take the last
        args += ["--k", str(e3["fullk"][1])]
    elif bad == "equals":
        args = [("--k=" + args[-1] if t == "--k" else t) for t in args[:-1]]
    elif bad == "unknown":
        args += ["--n-max", "25"]
    elif bad == "block":
        args[3] = "E4"
    elif bad == "tol":  # owner choice O16's alternative is not built
        args[1] = "tol"
    else:
        i = args.index("--subsample")
        args = args[:i] + args[i + 4:]
    assert G.main(args) == 2


@pytest.mark.parametrize("which,content,phrase", [
    ("klists", None, "--klists unreadable"),
    ("klists", b"not json\n", "--klists unreadable"),
    ("klists", b"[1000]\n", "--klists unreadable"),
    ("klists", b"{}\n", "--klists holds no e3_x and e3_sub_order"),
    ("subsample", None, "--subsample unreadable"),
    ("subsample", b"[1000]\n", "--subsample unreadable"),
    ("subsample", b'{"full_gate_k": []}\n', "--subsample holds no sub list"),
])
def test_malformed_inputs_are_refused(e3, needs_src, no_draw, which, content, phrase):
    """A k-list or subsample file that is missing, not JSON, or without its lists (its digest right): exit 2."""
    path = e3["tmp"] / f"bad-{which}.json"
    if content is not None:
        path.write_bytes(content)
    args = argv(e3)
    args[args.index(f"--{which}") + 1] = posix(path)
    args[args.index(f"--{which}-sha256") + 1] = sha(content or b"")
    assert any(phrase in x for x in errors(args)), errors(args)
    assert G.main(args) == 2


def test_import_version_identity_check_is_a_mismatch():
    """census_x.import_version's own SystemExit (generators not from the code root named) is an identity mismatch,
    exit 3 in run(), raised before validation or opsim is imported."""

    class Cx:
        @staticmethod
        def import_version(src):
            raise SystemExit(f"generators imported from C:/elsewhere/generators, not from {src}")

    with pytest.raises(G.Mismatch, match="generators imported from"):
        G.import_export(Cx, "D:/nowhere/src-6613304", "6613304")


def test_replay_state_reads_where_the_replay_stopped(monkeypatch):
    """replay_state reads the frames of the NeedsFit traceback by the names seqval uses: inside _r2_first_three with
    the draw accepted, the corrected verdict is decided (R2 on r1-r3 changes no decision, and the result says it was
    not run); inside _r2_first_three with the draw not accepted, or outside the loop, it is not; inside _sequential,
    the rule state at the last batch."""
    monkeypatch.setattr(G, "_report", lambda task, rep: dict(report="stub"))

    def _r2_first_three(rt, ck, task, rep):  # seqval's name and argument
        raise G.NeedsFit("job_f3_real[R2]")

    def _sequential(plan, n):  # seqval's name and locals
        raise G.NeedsFit("job_f3_real[R-a+R-b+naive+oracle]")

    def stop(fn, *args):
        try:
            fn(*args)
        except G.NeedsFit as e:
            return G.replay_state(e, None)
        raise AssertionError("no NeedsFit")

    st = stop(_r2_first_three, None, None, None, SimpleNamespace(accepted=True, rejections=[]))
    assert st["decided"] is True and st["result"]["verdict"] == "accept" and st["result"]["accepted"] is True
    assert st["result"]["report"] == "stub" and "R2 on the bundle's r1-r3 was not run" in st["result"]["note"]
    st = stop(_r2_first_three, None, None, None, SimpleNamespace(accepted=False, rejections=[]))
    assert st == dict(decided=False, at="outside the sequential loop")
    plan = SimpleNamespace(history=[dict(n=25)], rules=lambda: {"reference_pass": None},
                           rates={"R-a": SimpleNamespace(summary=lambda: dict(x=25, n=25))})
    st = stop(_sequential, plan, 50)
    assert st == dict(decided=False, at="the sequential realisations", decided_upto_n=25, next_batch_n=50,
                      rules={"reference_pass": None}, rates={"R-a": dict(x=25, n=25)})


@pytest.mark.parametrize("version", ["6613304", "0bc65c2"])
def test_seqval_has_the_frames_replay_state_reads(version):
    """replay_state finds seqval's frames by name: _r2_first_three (its argument rep) and _sequential (its locals plan
    and n). A rename in an export would silently turn a decided regrade into a continuation."""
    p = os.path.join(SRC[version], "validation", "seqval.py")
    if not os.path.isfile(p):
        pytest.skip(f"{p} absent")
    with open(p, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    fns = {f.name: f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)}
    assert "rep" in [x.arg for x in fns["_r2_first_three"].args.args]
    stored = {n.id for n in ast.walk(fns["_sequential"]) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    assert {"plan", "n"} <= stored


# --------------------------------------------------------------------------- the k rule = build_jobs.accepts


def _swap(jb, opt, value):
    cmd = list(jb["cmd"])
    cmd[cmd.index(opt) + 1] = str(value)
    return dict(jb, cmd=cmd)


def test_k_rule_matches_build_jobs_accepts(h3a, tmp_path):
    """The same job command lines through build_jobs.accepts and through the runner's k rule (``k_rule_errors``: the
    files are read, nothing is imported or drawn): every gate job build_jobs writes (46 screens, 10 full gates) is
    accepted by both, and every tampered one is refused by both. Synthetic inputs (a fake beacon, a fake scope), as in
    build_jobs selftest."""
    bj, KL = h3a
    b = KL._fake_beacon(7, 4321)
    raws = [KL.file_bytes(b), KL.file_bytes(dict(b))]
    srcs = [dict(url=u, fetched_utc="2026-10-20T12:00:10Z", sha256=sha(r))
            for u, r in zip(KL._fake_urls(4321), raws, strict=True)]
    kl = KL.derive(b, 4321, sources=srcs)
    kl_bytes = KL.file_bytes(kl)
    (tmp_path / "KLISTS-H3A.json").write_bytes(kl_bytes)
    lines = []
    for i, k in enumerate(kl["e3_sub_order"][:60]):
        tp = bj.plant_type(k)
        lines.append(json.dumps(dict(cell=KL.SUB_CELL, k=k, attempt=0, status="ok",
                                     archetype="train" if "train" in tp else "station",
                                     control="fixed" if i % 3 else "vfd_flow", drive=[i % 3 == 0]), sort_keys=True))
    (tmp_path / "batch-00-pairing.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    scope_bytes = KL.scope_extract([str(tmp_path / "batch-00-pairing.jsonl")])
    sub = KL.subsample_record(kl, sha(kl_bytes), scope_bytes)
    assert sub["status"] == "ok"
    sub_bytes = KL.file_bytes(sub)
    (tmp_path / "SUBSAMPLE-H3A.json").write_bytes(sub_bytes)
    cfg = dict(bj.CFG)
    refs = dict(klists=posix(tmp_path / "KLISTS-H3A.json"), klists_sha256=sha(kl_bytes),
                subsample=posix(tmp_path / "SUBSAMPLE-H3A.json"), subsample_sha256=sha(sub_bytes))
    jobs, fjobs, _, _ = bj.sealed_jobs(kl, sub, cfg, refs)
    screens = [j for j in jobs if cfg["gate"] in j["cmd"]]
    assert len(screens) == 46 and len(fjobs) == 10 and all(cfg["gate"] in j["cmd"] for j in fjobs)
    s0, f0 = screens[0], fjobs[0]
    k_s, k_f = int(bj._arg(s0["cmd"], "--k")), int(bj._arg(f0["cmd"], "--k"))
    not_sub = next(k for k in kl["e3_sub_order"] if k not in sub["sub"])
    sub_not_full = next(k for k in sub["sub"] if k not in sub["full_gate_k"])
    x_only = next(k for k in kl["e3_x"]["F1/G-ind|j0"] if k not in sub["sub"])
    sealed, full_out = cfg["sealed"], cfg["full_out"]
    good = [(j["name"], j) for j in screens + fjobs] + [
        ("a full-gate k's own screen", _swap(_swap(s0, "--k", k_f), "--out", f"{sealed}/screen/6613304/k{k_f:05d}")),
        # one census k is the runner's rule, not accepts': both k rules accept two subsample k; check() refuses them
        ("two subsample k", _swap(s0, "--k", f"{sub['sub'][0]},{sub['sub'][1]}")),
        # a string prefix in both rules; the runner's command-line checks refuse it (below)
        ("an output path that leaves the root by ..", _swap(s0, "--out", f"{sealed}/screen/../x/6613304/k01000")),
    ]
    bad = [
        ("k-list digest", _swap(s0, "--klists-sha256", "0" * 64)),
        ("subsample digest", _swap(s0, "--subsample-sha256", "0" * 64)),
        ("full gate: k-list digest", _swap(f0, "--klists-sha256", "1" * 64)),
        ("full gate: subsample digest", _swap(f0, "--subsample-sha256", "1" * 64)),
        ("k 999", _swap(s0, "--k", 999)),
        ("k 3000", _swap(s0, "--k", 3000)),
        ("k 13104", _swap(s0, "--k", 13104)),
        ("a screen k of the E3-sub order not in the subsample", _swap(s0, "--k", not_sub)),
        ("a screen k from another cell's list", _swap(s0, "--k", x_only)),
        ("a full-gate k not in the full-gate list", _swap(f0, "--k", sub_not_full)),
        ("a full-gate k not in the subsample", _swap(f0, "--k", not_sub)),
        ("screen output under x/", _swap(s0, "--out", f"{sealed}/x/6613304/k{k_s:05d}")),
        ("screen output under the full gate's root", _swap(s0, "--out", f"{full_out}/full/6613304/k{k_s:05d}")),
        ("screen output under h3a-scope/", _swap(s0, "--out", f"{cfg['scope_out']}/k{k_s:05d}")),
        ("full output under screen/", _swap(f0, "--out", f"{sealed}/screen/6613304/k{k_f:05d}")),
        ("full output under sealed-h3a/full/", _swap(f0, "--out", f"{sealed}/full/6613304/k{k_f:05d}")),
        ("full output under h3a-full/ but not full/", _swap(f0, "--out", f"{full_out}/6613304/k{k_f:05d}")),
    ]
    for name, jb in good + bad:
        assert jb["cmd"][2] == cfg["gate"]
        acc = bj.accepts(jb, kl, sub, refs, cfg)
        mine = G.k_rule_errors(jb["cmd"][3:])
        assert (acc == []) == (mine == []), (name, acc, mine)
    assert all(bj.accepts(jb, kl, sub, refs, cfg) == [] for _, jb in good)
    assert all(bj.accepts(jb, kl, sub, refs, cfg) != [] for _, jb in bad)
    assert any("--k: one census k" in x for x in G.check(good[-2][1]["cmd"][3:])[2])
    assert any("once normalised" in x for x in G.check(good[-1][1]["cmd"][3:])[2])
    for j in screens + fjobs:  # the jobs build_jobs writes pass every check of the runner
        assert G.check(j["cmd"][3:])[2] == [], j["name"]
    # the frozen cap and corrected-R-a reading (10.8.3): accepts does not read them, the runner refuses any other
    for opt, value, phrase in (("--cpu-cap-h", "8.0", "--cpu-cap-h: 16.0"),
                               ("--ra-corrected", "regrade-only", "--ra-corrected: continue")):
        jb = _swap(f0, opt, value)
        assert bj.accepts(jb, kl, sub, refs, cfg) == [] and G.k_rule_errors(jb["cmd"][3:]) == []
        assert any(phrase in x for x in G.check(jb["cmd"][3:])[2]), opt
    # the screen stage O16's alternative names: accepts takes it as a screen, the runner does not build it
    tol = _swap(s0, "--stage", "tol")
    assert bj.accepts(tol, kl, sub, refs, cfg) == []
    with pytest.raises(SystemExit):
        G.k_rule_errors(tol["cmd"][3:])


# ------------------------------------------------------------------------- development draws (subprocesses)

# Each job runs in a fresh process, as the courtesy runner starts it: the runner's main with the test switch, optionally
# with one census_x function or one constant replaced to force an outcome; or (``regrade``) the regrade and the
# corrected verdict on a copy of a saved development gate run.
DRIVER = r'''
import importlib.util, json, pickle, sys
cfg = json.loads(sys.argv[1])
spec = importlib.util.spec_from_file_location("e3_gate_run", cfg["path"])
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)

def boom(*a, **k):
    raise RuntimeError("forced")

force = cfg.get("force")
if force == "code hash":
    G.CODE_HASH = dict(G.CODE_HASH, **{"6613304": "0" * 64})
elif force:
    _load = G.CR.load_census_x
    def forced():
        cx = _load()
        if force == "no clean draw":
            cx.first_clean = lambda slot, seed, stream, max_attempts=10, attempt=None: (None, None, ["a0: forced"])
        elif force == "crash":
            cx.first_clean = boom
        return cx
    G.CR.load_census_x = forced
if cfg["tool"] == "main":
    sys.exit(G.main(cfg["argv"], _test=cfg["test"]))
# the regrade of a saved development gate run (its checkpoint copied to <out>/checkpoint)
out, saved = cfg["out"], cfg["summary"]
info = G.import_export(G.CR.load_census_x(), cfg["src"], "6613304")
log = G.Log(out + "/gate.log")
G.redirect_writes(out, info["src"], log)
with open(saved, encoding="utf-8") as fh:
    res = json.load(fh)["result"]
with open(out + "/checkpoint/task.pkl", "rb") as fh:
    task = pickle.load(fh)
rg = G.regrade_ra(out + "/checkpoint", res["report"]["truth"], res["screen"]["pairs_fitted"])
acct = G.Account(out + "/status.json", {})
ab = dict(verdict="accept" if res["accepted"] else "reject", stage_reached=res["stage_reached"], report=res["report"],
          screen=res["screen"])
c1 = G.corrected(out, task, "test", ab, "regrade-only", acct, 16 * 3600.0, log)
c2 = G.corrected(out, task, "test", ab, "continue", acct, 0.001, log)  # this process has used more CPU already
with open(out + "/result.json", "w", encoding="utf-8") as fh:
    json.dump(G._plain(dict(regrade=rg, regrade_only=c1, cont=c2, parts=acct.parts)), fh)
'''


def _env(tmp):
    os.makedirs(os.path.join(tmp, "temp"), exist_ok=True)
    return dict(os.environ, PYTHONPATH=ROOT, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
                OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1",
                TMP=os.path.join(tmp, "temp"), TEMP=os.path.join(tmp, "temp"))


def _call(cfg, tmp):
    return subprocess.run([sys.executable, "-B", "-P", "-c", DRIVER, json.dumps(cfg)], cwd=ROOT, env=_env(tmp),
                          capture_output=True, text=True, encoding="utf-8", timeout=3600)


def _need_exports():
    for v in SRC.values():
        if not os.path.isfile(os.path.join(v, ".census-commit")):
            pytest.skip(f"no census export at {v}")


class Dev:
    """Development k lists (KLISTS with every template's k of ``ks``, the E3-sub order = ``ks``), a subsample and a
    full-gate list of ``ks``, the test switch over its own roots, and a runner for one subprocess."""

    def __init__(self, tmp, ks=DEV_K):
        self.t = posix(tmp)
        ks = list(ks)
        e3_x = {}
        for c, n in G.CR.CELL_N.items():
            for k in ks:
                e3_x.setdefault(f"{c}|j{k % n}", []).append(k)
        self.kl = (json.dumps(dict(e3_x=e3_x, e3_sub_order=ks), indent=1) + "\n").encode()
        self.sub = (json.dumps(dict(sub=ks, full_gate_k=ks), indent=1) + "\n").encode()
        os.makedirs(self.t, exist_ok=True)
        with open(self.t + "/KLISTS-dev.json", "wb") as fh:
            fh.write(self.kl)
        with open(self.t + "/SUBSAMPLE-dev.json", "wb") as fh:
            fh.write(self.sub)
        self.test = dict(block=[min(ks), max(ks)], screen_root=self.t + "/screen", full_root=self.t + "/full",
                         seed_wait_s=0)

    def out(self, stage, k, version="6613304"):
        return f"{self.test['screen_root' if stage == 'screen' else 'full_root']}/{version}/k{k:05d}"

    def argv(self, stage, k, version="6613304", extra=()):
        return ["--stage", stage, "--block", "E3", "--version-src", SRC[version],
                "--klists", self.t + "/KLISTS-dev.json", "--klists-sha256", sha(self.kl),
                "--subsample", self.t + "/SUBSAMPLE-dev.json",
                "--subsample-sha256", sha(self.sub), *extra, "--out", self.out(stage, k, version), "--k", str(k)]

    def full_extra(self, k, cap="16.0", mode="continue", version="6613304"):
        return ("--seed-from", self.out("screen", k, version), "--cpu-cap-h", cap, "--ra-corrected", mode)

    def main(self, stage, k, version="6613304", extra=(), force=None):
        return _call(dict(tool="main", path=RUNNER, argv=self.argv(stage, k, version, extra), test=self.test,
                          force=force), self.t)


def _json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _lines(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def _tree(d):
    """{relative path: SHA-256} of every file under d."""
    out = {}
    for root, _, names in os.walk(d):
        for n in names:
            p = os.path.join(root, n)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, d).replace(os.sep, "/")] = sha(fh.read())
    return out


VERDICT_WORDS = ("accept", "reject", "identified", "no_fault", "ambiguous", "dchi2", "label", "cap", "undecided",
                 "wrong_impeller", "worn_pump", "magnitude")


def _quiet(p, stage, k, version="6613304"):
    """Standard output is the one line every outcome prints; standard error is empty; no verdict word anywhere."""
    assert p.stdout.strip().splitlines() == [f"e3_gate_run --stage {stage} k{k} ({version}): finished"], p.stdout
    assert p.stderr == "", p.stderr[-3000:]
    assert not any(w in p.stdout.replace("finished", "").lower() for w in VERDICT_WORDS)


def _events_hold_no_verdict(out):
    for r in _lines(out + "/e3_gate_run.jsonl"):
        txt = json.dumps({k: v for k, v in r.items() if k != "argv"}).lower()
        assert not any(w in txt for w in ("verdict", "accept", "reject", "identified", "dchi2")), r


@pytest.fixture(scope="module")
def head_screen(tmp_path_factory):
    """The screen of k13104 at HEAD (about 3 CPU-minutes), shared by the tests that read it or seed from it."""
    _need_exports()
    d = Dev(tmp_path_factory.mktemp("gate-head"))
    p = d.main("screen", 13104)
    return d, p


@pytest.mark.slow
def test_head_screen_reproduces_the_saved_screen(head_screen):
    """PREREG-H3A 10.2.7: the screen of development k13104 at HEAD reproduces the saved screen of
    tol-20261010-k13104 (gate_run.py at bc70aa3, HEAD's gate code): labels, consistent set, Delta chi2, hypotheses,
    profiles; the same draw (pickle SHA-256). Then a second start does nothing (DONE.json)."""
    d, p = head_screen
    assert p.returncode == 0, p.stderr[-3000:]
    _quiet(p, "screen", 13104)
    out = d.out("screen", 13104)
    s = _json(out + "/summary.json")
    saved_p = os.path.join(DEV, "tol-20261010-k13104", "summary.json")
    if not os.path.isfile(saved_p):
        pytest.skip(f"{saved_p} absent")
    saved = _json(saved_p)
    mine, theirs = dict(s["result"]["screen"]), dict(saved["result"]["screen"])
    assert mine.pop("seconds") > 0 and theirs.pop("seconds") > 0
    assert mine == theirs
    assert mine["label"] == "identified" and mine["dchi2"]["wrong_impeller_or_trim@P1"] == 0.0
    assert s["result"]["screen_rejections"] == saved["result"]["screen_rejections"] == []
    assert s["result"]["verdict"] == "accept" and s["result"]["stage"] == "screen"
    assert s["draw"]["pickle_sha256"] == saved["draw"]["pickle_sha256"]
    assert s["draw"]["attempt"] == saved["draw"]["attempt"] and s["draw"]["task_id"] == "ops-f3-c13104"
    assert s["provenance"]["seqval_code_hash_full"] == G.CODE_HASH["6613304"] == \
        saved["provenance"]["seqval_code_hash_full"]
    assert s["code_hash_checkpoint"] == G.CODE_HASH["6613304"][:16]
    assert os.path.isfile(out + "/DONE.json") and not os.path.exists(out + "/FAILED.json")
    assert _json(out + "/checks.json")["ok"] is True
    _events_hold_no_verdict(out)
    with open(out + "/gate.log", encoding="utf-8") as fh:
        assert "Asimov: label identified" in fh.read()  # the gate's own log goes to the output folder
    before = _tree(out)
    q = d.main("screen", 13104)
    assert q.returncode == 0, q.stderr[-3000:]
    _quiet(q, "screen", 13104)
    after = _tree(out)
    assert after.pop("e3_gate_run.jsonl") != before.pop("e3_gate_run.jsonl") and after == before
    assert [r["event"] for r in _lines(out + "/e3_gate_run.jsonl")] == ["start", "end"] * 2


@pytest.mark.slow
def test_0bc65c2_screen_runs_to_the_end(tmp_path):
    """PREREG-H3A 10.2.7: the same draw's screen at 0bc65c2, from its own export, runs to the end (exit 0)."""
    _need_exports()
    d = Dev(tmp_path)
    p = d.main("screen", 13104, "0bc65c2")
    assert p.returncode == 0, p.stderr[-3000:]
    _quiet(p, "screen", 13104, "0bc65c2")
    out = d.out("screen", 13104, "0bc65c2")
    s = _json(out + "/summary.json")
    assert os.path.isfile(out + "/DONE.json")
    assert s["version"] == "0bc65c2" and s["provenance"]["commit"].startswith("0bc65c2")
    assert s["provenance"]["seqval_code_hash_full"] == G.CODE_HASH["0bc65c2"]
    assert s["result"]["stage"] == "screen" and s["result"]["verdict"] in ("accept", "reject")
    assert s["result"]["screen"] is not None and s["draw"]["status"] == "ok"
    _events_hold_no_verdict(out)


@pytest.mark.slow
def test_full_gate_with_a_tiny_cap(head_screen, tmp_path):
    """PREREG-H3A 6.6.4, 10.2.7: a full gate seeded from the screen's checkpoint, with a tiny cap, stops with exit 0
    and "no verdict (cap)" (as built and corrected); the screen's folder is unchanged."""
    d0, p0 = head_screen
    assert p0.returncode == 0
    d = Dev(tmp_path)
    shutil.copytree(d0.out("screen", 13104), d.out("screen", 13104))
    screen = _tree(d.out("screen", 13104))
    p = d.main("full", 13104, extra=d.full_extra(13104, cap="0.0001"))
    assert p.returncode == 0, p.stderr[-3000:]
    _quiet(p, "full", 13104)
    out = d.out("full", 13104)
    s = _json(out + "/summary.json")
    r = s["result"]
    assert r["verdicts"] == {"as_built": G.CAP, "corrected": G.CAP}
    assert r["corrected"]["source"] == "the as-built run reached the cap" and r["cap_h"] == 0.0001
    assert r["as_built_jobs"] == {} and "before job_f3_ref_truth[R-a]" in r["cap"]  # the screen replayed, no job ran
    seeded = s["checks"]["seeded"]
    assert seeded["source"] == G.CR._norm(d.out("screen", 13104) + "/checkpoint")
    assert "f3_fits.pkl" in seeded["files"] and seeded["rows"] == 0
    assert os.path.isfile(out + "/as_built.json") and os.path.isfile(out + "/DONE.json")
    assert _tree(d.out("screen", 13104)) == screen
    _events_hold_no_verdict(out)


@pytest.mark.slow
def test_nested_regrade_of_the_saved_k13062_run(tmp_path):
    """PREREG-H3A 6.6.2, 10.2.7: the regrade of the saved frozen run full-20261011-k13062 reproduces
    regrade_ra_nested.out.jsonl (R-a 0/25 as built, 25/25 nested, undecided at n = 25), with no fit made; the gate's
    own driver replayed under the nested rule stops at n = 25 for want of realisation 26, so regrade-only reports
    "undecided"; the continuation then stops at its first job under a tiny cap ("no verdict (cap)")."""
    _need_exports()
    run = os.path.join(DEV, "full-20261011-k13062")
    ref = os.path.join(DEV, "regrade_ra_nested.out.jsonl")
    if not (os.path.isdir(run) and os.path.isfile(ref)):
        pytest.skip(f"{run} or {ref} absent")
    out = posix(tmp_path / "k13062")
    shutil.copytree(os.path.join(run, "checkpoint"), out + "/checkpoint")
    rows_before = _tree(out + "/checkpoint")
    p = _call(dict(tool="regrade", path=RUNNER, out=out, src=SRC["6613304"], summary=os.path.join(run, "summary.json")),
              posix(tmp_path))
    assert p.returncode == 0, p.stderr[-3000:]
    res = _json(out + "/result.json")
    want = next(r for r in _lines(ref) if r["run"] == "full-20261011-k13062")
    want.pop("run")
    assert res["regrade"] == want
    assert res["regrade"]["R-a"]["nested"]["sequential"] == [{"n": 25, "pass": 25, "decision": "open"}]
    c1, c2 = res["regrade_only"], res["cont"]
    assert c1 == {"verdict": "undecided", "source": "regrade-only: the saved realisations do not decide every rule"}
    rg = _json(out + "/regrade.json")
    assert rg["decided"] is False and rg["jobs"] == {} and rg["decided_upto_n"] == 25 and rg["next_batch_n"] == 50
    assert rg["needs"].startswith("job_f3_real[") and rg["summary"] == want
    ra = rg["rates"]["R-a"]
    assert (ra["x"], ra["n"], ra["decision"]) == (25, 25, None)
    assert rg["rules"]["reference_pass"] is None and rg["rules"]["naive_fail"] == "pass"
    assert c2["verdict"] == G.CAP and c2["source"] == "continuation" and c2["jobs"] == {}
    assert set(res["parts"]) == {"regrade", "continuation"}
    assert _tree(out + "/checkpoint") == rows_before  # the as-built checkpoint is only read
    assert len(_lines(out + "/checkpoint-corrected/realisations.jsonl")) == 100  # 25 x 4 estimators, none added
    with open(out + "/gate.log", encoding="utf-8") as fh:
        assert fh.read().count("regrade: not every rule decided") == 1  # the second call read regrade.json


@pytest.mark.slow
def test_full_gate_through_main_on_the_saved_k13062_run(tmp_path):
    """PREREG-H3A 6.6.2, 10.2.5: the whole full gate through main(), past its as-built part: the as-built run from
    the runner's own validate(), as_built.json read back, the regrade, the replay under the nested rule, then the
    continuation (continue) or the regrade's answer (regrade-only). The screen it is seeded from is a copy of the saved
    frozen run full-20261011-k13062 (its draw, checkpoint and DONE.json): its 25 saved realisations decide the
    as-built gate with no job (reference_pass fails: reject); the regrade reproduces regrade_ra_nested.out.jsonl and
    leaves R-a open at n = 25; so continue stops at its first job under a tiny cap ("no verdict (cap)") and
    regrade-only reports "undecided". No job runs; the seed folder is only read."""
    _need_exports()
    run = os.path.join(DEV, "full-20261011-k13062")
    ref = os.path.join(DEV, "regrade_ra_nested.out.jsonl")
    if not (os.path.isdir(run) and os.path.isfile(ref)):
        pytest.skip(f"{run} or {ref} absent")
    want = next(r for r in _lines(ref) if r["run"] == "full-20261011-k13062")
    want.pop("run")
    saved = _json(os.path.join(run, "summary.json"))["result"]
    for mode, corrected in (("continue", G.CAP), ("regrade-only", "undecided")):
        d = Dev(tmp_path / mode, ks=(13062,))
        seed = d.out("screen", 13062)
        for part in ("draw", "checkpoint"):
            shutil.copytree(os.path.join(run, part), f"{seed}/{part}")
        shutil.copyfile(os.path.join(run, "DONE.json"), seed + "/DONE.json")
        seed_before = _tree(seed)
        p = d.main("full", 13062, extra=d.full_extra(13062, cap="0.0001", mode=mode))
        assert p.returncode == 0, p.stderr[-3000:]
        _quiet(p, "full", 13062)
        out = d.out("full", 13062)
        s = _json(out + "/summary.json")
        r = s["result"]
        assert r["verdicts"] == {"as_built": "reject", "corrected": corrected}, (mode, r["verdicts"])
        assert r["as_built_jobs"] == {} and r["stage_reached"] == "validation" and r["n_real"] == 25
        assert r["rejections"] == saved["rejections"] and r["ra_corrected"] == mode
        assert _json(out + "/as_built.json")["verdict"] == "reject"
        rg = _json(out + "/regrade.json")
        assert rg["summary"] == want and r["regrade"] == rg
        assert rg["decided"] is False and rg["decided_upto_n"] == 25 and rg["jobs"] == {}
        assert rg["needs"].startswith("job_f3_real[")
        cor = r["corrected"]
        if mode == "continue":
            assert cor["source"] == "continuation" and cor["jobs"] == {} and "before job_f3_real[" in cor["cap"]
            assert {"as_built", "regrade", "continuation"} <= set(r["cpu_parts_s"])
        else:
            assert cor == {"verdict": "undecided",
                           "source": "regrade-only: the saved realisations do not decide every rule"}
        assert s["checks"]["seeded"]["rows"] == 100 and _json(out + "/seed.json") == s["checks"]["seeded"]
        for ck in ("checkpoint", "checkpoint-corrected"):  # 25 x 4 estimators, none added
            assert len(_lines(f"{out}/{ck}/realisations.jsonl")) == 100
        assert _tree(seed) == seed_before
        _events_hold_no_verdict(out)


@pytest.mark.slow
def test_full_gate_resumes(tmp_path):
    """PREREG-H3A 9.5, 10.2.6: a full gate that stopped before its DONE.json starts again from its record: the
    as-built part (as_built.json) is not redone, and the cap counts the CPU of every start. Seeded from a copy of the
    saved development screen of the same draw and code (tol-20261010-k13104: its draw, checkpoint and DONE.json)."""
    _need_exports()
    saved = os.path.join(DEV, "tol-20261010-k13104")
    if not os.path.isdir(saved):
        pytest.skip(f"{saved} absent")
    d = Dev(tmp_path)
    seed = d.out("screen", 13104)
    for part in ("draw", "checkpoint"):
        shutil.copytree(os.path.join(saved, part), f"{seed}/{part}")
    shutil.copyfile(os.path.join(saved, "DONE.json"), seed + "/DONE.json")
    p = d.main("full", 13104, extra=d.full_extra(13104, cap="0.0001"))
    assert p.returncode == 0, p.stderr[-3000:]
    out = d.out("full", 13104)
    first = _json(out + "/status.json")["cpu_total_s"]
    ab = _json(out + "/as_built.json")
    assert ab["verdict"] == G.CAP and _json(out + "/checks.json")["seeded"]["rows"] == 50
    os.replace(out + "/DONE.json", out + "/DONE-first.json")  # as if the job had stopped before writing it
    p = d.main("full", 13104, extra=d.full_extra(13104, cap="0.0001"))
    assert p.returncode == 0, p.stderr[-3000:]
    _quiet(p, "full", 13104)
    assert _json(out + "/as_built.json") == ab and os.path.isfile(out + "/DONE.json")
    assert _json(out + "/checks.json")["seeded"]["rows"] == 50  # the first start's seeding record, kept
    assert _json(out + "/summary.json")["checks"]["seeded"] == _json(out + "/seed.json")
    starts = [r for r in _lines(out + "/e3_gate_run.jsonl") if r["event"] == "start"]
    assert [r["resume"]["as_built"] for r in starts] == [False, True]
    assert starts[1]["resume"]["cpu_before_s"] == first
    assert _json(out + "/status.json")["cpu_total_s"] > first and _json(out + "/summary.json")["cpu_s"] > first
    with open(out + "/gate.log", encoding="utf-8") as fh:
        assert fh.read().count("cap reached in the as-built run") == 1


@pytest.mark.slow
def test_refusals_and_mismatches_after_the_import(head_screen, tmp_path):
    """Exit 2 for a slot outside the gate's frame and exit 3 for an export whose content hash is not the recorded
    one, both before anything is written; exit 3 for a seed that is the screen of another draw, for a saved draw
    pickle that is not this draw, and for a seed whose checkpoint was computed under other code; an earlier
    FAILED.json is kept aside."""
    d0, p0 = head_screen
    assert p0.returncode == 0
    d = Dev(tmp_path)
    p = d.main("screen", 13108)  # template j4: ambiguous
    assert p.returncode == 2 and "out of the gate's frame" in p.stderr and p.stdout == ""
    assert not os.path.exists(d.out("screen", 13108))
    p = d.main("screen", 13112, force="code hash")
    assert p.returncode == 3 and "content hash" in p.stderr and not os.path.exists(d.out("screen", 13112))
    shutil.copytree(d0.out("screen", 13104), d.out("screen", 13112))  # k13104's screen where k13112's should be
    p = d.main("full", 13112, extra=d.full_extra(13112))
    assert p.returncode == 3 and "screen of another draw" in p.stderr and p.stdout == ""
    out = d.out("full", 13112)
    assert "screen of another draw" in _json(out + "/FAILED.json")["reason"]
    assert not os.path.exists(out + "/checkpoint") and os.path.isfile(out + "/draw/k13112.pkl")
    with open(out + "/draw/k13112.pkl", "ab") as fh:
        fh.write(b"x")
    p = d.main("full", 13112, extra=d.full_extra(13112))
    assert p.returncode == 3 and "is not this draw" in p.stderr
    assert "k13112.pkl" in _json(out + "/FAILED.json")["reason"]
    assert "screen of another draw" in _json(out + "/superseded/FAILED.json")["reason"]
    # k13104's own screen, its checkpoint stamped with other code (meta.json edited): exit 3 once it is copied
    seed = d.out("screen", 13104)
    shutil.copytree(d0.out("screen", 13104), seed)
    meta = _json(seed + "/checkpoint/meta.json")
    meta["code"] = "0" * 16
    with open(seed + "/checkpoint/meta.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh)
    p = d.main("full", 13104, extra=d.full_extra(13104, cap="0.0001"))
    assert p.returncode == 3 and "was computed under code 0000000000000000" in p.stderr and p.stdout == ""
    out = d.out("full", 13104)
    assert "computed under code" in _json(out + "/FAILED.json")["reason"]
    assert not os.path.exists(out + "/as_built.json") and not os.path.exists(out + "/summary.json")


@pytest.mark.slow
def test_forced_outcomes(tmp_path):
    """PREREG-H3A 10.2.4: exit 0 on a forced no clean draw (recorded as such); a forced crash is exit 1 with its
    traceback on stderr, nothing on stdout, and FAILED.json in the output folder."""
    _need_exports()
    d = Dev(tmp_path)
    p = d.main("screen", 13112, force="no clean draw")
    assert p.returncode == 0, p.stderr[-3000:]
    _quiet(p, "screen", 13112)
    s = _json(d.out("screen", 13112) + "/summary.json")
    assert s["result"]["verdict"] == "no clean draw" and s["draw"]["status"] == "no clean draw"
    assert not os.path.exists(d.out("screen", 13112) + "/checkpoint")
    p = d.main("screen", 13104, force="crash")
    assert p.returncode == 1
    tail = [ln for ln in p.stderr.splitlines() if ln.strip()]
    assert "Traceback (most recent call last)" in p.stderr and tail[-1].startswith("RuntimeError")
    assert p.stdout.strip() == ""
    f = _json(d.out("screen", 13104) + "/FAILED.json")
    assert f["exit"] == 1 and "RuntimeError" in f["error"]
