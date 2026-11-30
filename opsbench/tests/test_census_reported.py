"""Tests of research/census_reported.py, the H3a reported census wrapper (PREREG-H3A 10.1.6; CENSUS.md section 6).

Development k only. Every draw here is a census k in 11000-11007, made through the test switch
(``main(argv, _test=...)``), which opens no k outside 11000-11999 and no root under D:/worldparts-data/census. The
refusal tests use synthetic k lists over the E3 block and call ``check`` (which imports and draws nothing) or ``main``
with ``load_census_x`` replaced by a function that fails the test, so a refusal that did not happen cannot draw.

Fast: the hashes and constants; exit 3 when census_x.py changes between the hash check and the load, or when census_x
would read another registry than the one hashed; every refusal, including a k from another cell's list; the wrapper
k rule against ``build_jobs.accepts`` on the same command lines (h3a/build_jobs.py imported from its path; skipped if
absent).
Slow (``-m slow``; one subprocess at a time, about 5 CPU-minutes in all): ``run`` records equal census_x.py's own on
the same draws, and a G-epa draw's temporary folders are inside the job's output; ``draw --pairing-only`` writes only
the pairing file and its plant fields equal census_x.py draw's; resume, including after a crash inside a draw's
checks; exit 0 on a forced census error and a forced no clean draw, exit 1 on a forced crash. After each, the test's
TEMP folder is empty and nothing was written outside the output roots.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. $PY -P -m pytest tests/test_census_reported.py -q -p no:cacheprovider \
        -m "not slow"   # seconds
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. $PY -P -m pytest tests/test_census_reported.py -q -p no:cacheprovider \
        -m slow         # about 5 CPU-minutes
    # CENSUS_REPORTED_SRC_6613304, CENSUS_REPORTED_SRC_0BC65C2: copies of the census exports to draw from (default:
    # the exports themselves, which the tests only read); H3A_SCRIPTS: the folder of build_jobs.py and klists.py
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH = os.path.join(ROOT, "research")
WRAPPER = os.path.join(RESEARCH, "census_reported.py")
CENSUS = os.path.join(RESEARCH, "census_x.py")
SRC = {v: os.environ.get(f"CENSUS_REPORTED_SRC_{v.upper()}", f"D:/worldparts-data/census/src-{v}")
       for v in ("6613304", "0bc65c2")}
H3A = os.environ.get("H3A_SCRIPTS", "C:/Users/raimo/world-model/reports/opsbench/paper/h3a")
DEV_K = list(range(11000, 11008))
# the seconds census_x measures (census_x.py: every time.perf_counter() it records): the only fields in which two runs
# of one draw may differ, at any depth of a record
TIMING = ("timing", "s_draw", "s_write", "s_resim_hidden", "s_resim_logged")

spec = importlib.util.spec_from_file_location("census_reported_under_test", WRAPPER)
CR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CR)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def posix(p) -> str:
    return str(p).replace("\\", "/")


@pytest.fixture
def no_draw(monkeypatch):
    """Refusal tests: census_x must never be loaded, so nothing can be drawn even if a refusal failed."""

    def fail():
        raise AssertionError("census_x loaded: a refusal did not happen")

    monkeypatch.setattr(CR, "load_census_x", fail)


@pytest.fixture(scope="module")
def h3a():
    """h3a/build_jobs.py (and klists.py beside it), imported from their path; nothing else of the process changes."""
    path = os.path.join(H3A, "build_jobs.py")
    if not os.path.isfile(path):
        pytest.skip(f"{path} absent")
    saved, dwb = list(sys.path), sys.dont_write_bytecode
    try:
        s = importlib.util.spec_from_file_location("h3a_build_jobs", path)
        bj = importlib.util.module_from_spec(s)
        s.loader.exec_module(bj)
    finally:
        sys.path[:], sys.dont_write_bytecode = saved, dwb
    return bj, bj.KL


# ------------------------------------------------------------------------------------- hashes and constants


def test_hashes_are_the_census_code_of_record():
    """PREREG-H3A 5.2: the values are written in the wrapper, and the files beside it have them."""
    assert CR.CENSUS_X_SHA256 == "94b5cfced224bbdef2d34b1b6cc1bc8d583b39893d899fef459f94ea6fe56035"
    assert CR.REGISTRY_SHA256 == "71449114dfd2e7f7f70f4d9142010f7533bfafc14d53ace70d58fcb96a13688b"
    assert CR.hash_errors() == []


@pytest.mark.parametrize("which", ["census_x.py", "census_registry.json"])
def test_hash_mismatch_exits_3(tmp_path, which):
    """A copy of the wrapper beside a census_x.py or registry with one byte added refuses to start (exit 3)."""
    d = tmp_path / "research"
    d.mkdir()
    for f in ("census_reported.py", "census_x.py", "census_registry.json"):
        shutil.copyfile(os.path.join(RESEARCH, f), d / f)
    with open(d / which, "ab") as fh:
        fh.write(b"\n")
    s = importlib.util.spec_from_file_location("census_reported_copy", d / "census_reported.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    m.load_census_x = lambda: pytest.fail("census_x loaded after a hash mismatch")
    assert m.main(["run", "--block", "E3"]) == 3


def test_constants_match_the_generator_and_the_h3a_scripts(h3a):
    from generators.cells import COUNTS

    bj, KL = h3a
    assert CR.CELL_N == {f"{f}/{g}": n for (f, g), n in COUNTS["test"].items() if n} == KL.CELL_N
    assert CR.BLOCKS["E3"] == KL.E3_BLOCK and CR.SUB_CELL == KL.SUB_CELL and CR.VERSIONS == KL.VERSIONS
    assert CR.HEAD == bj.HEAD
    assert CR.X_ROOT + "/" == bj.CFG["sealed"] + "/x/" and CR.SCOPE_ROOT == bj.CFG["scope_out"]
    assert bj.CFG["census"] == "research/census_reported.py"
    assert set(KL.SCOPE_KEYS) <= set(CR.PAIRING_KEYS)
    assert all(CR.TEST_BLOCK[0] <= k <= CR.TEST_BLOCK[1] for k in DEV_K)


def test_the_test_switch_opens_development_k_only(tmp_path):
    roots = dict(x_root=posix(tmp_path / "x"), scope_root=posix(tmp_path / "scope"))
    assert CR.settings(dict(block=[11000, 11007], **roots))["block"] == (11000, 11007)
    for block in ([1000, 2999], [0, 50], [10000, 10010], [11990, 12000], [11007, 11000]):
        with pytest.raises(ValueError):
            CR.settings(dict(block=block, **roots))
    with pytest.raises(ValueError):
        CR.settings(dict(block=[11000, 11007], x_root="D:/worldparts-data/census/sealed-h3a/x",
                         scope_root=roots["scope_root"]))
    with pytest.raises(ValueError):
        CR.main(["run"], _test=dict(block=[1000, 1001], **roots))
    s = CR.settings()
    assert s["block"] == (1000, 2999) and s["x_root"] == CR.X_ROOT and not s["test"]


# ----------------------------------------------------------------------------------------------- refusals


@pytest.fixture
def e3(tmp_path):
    """Synthetic k lists and subsample over the E3 block (never drawn): three k per template, an E3-sub order of the
    frame's first 50 k, a subsample of its first 5."""
    e3_x = {f"{c}|j{j}": [k for k in range(1000, 1100) if k % n == j][:3] for c, n in CR.CELL_N.items()
            for j in range(n)}
    order = [k for k in range(1000, 1100) if k % 8 in (0, 2, 3, 6)][:50]
    kl = (json.dumps(dict(e3_x=e3_x, e3_sub_order=order), indent=1) + "\n").encode()
    sub = (json.dumps(dict(sub=order[:5]), indent=1) + "\n").encode()
    (tmp_path / "KLISTS.json").write_bytes(kl)
    (tmp_path / "SUBSAMPLE.json").write_bytes(sub)
    (tmp_path / "src-0bc65c2").mkdir()  # a code root that names 0bc65c2 (only its .census-commit is read)
    (tmp_path / "src-0bc65c2" / ".census-commit").write_bytes(b"0bc65c2ef1edf35cc7ecbce6b2ae3ff3e3743ebf\n")
    return dict(kl=posix(tmp_path / "KLISTS.json"), kl_sha=sha(kl), sub=posix(tmp_path / "SUBSAMPLE.json"),
                sub_sha=sha(sub), e3_x=e3_x, order=order, subk=order[:5], tmp=tmp_path,
                src_0bc=posix(tmp_path / "src-0bc65c2"))


def argv(e, cmd="run", cell="F3/G-ind", ks=(1000,), out=None, extra=(), src=None, kl_sha=None):
    if out is None:
        out = f"{CR.X_ROOT}/6613304/x-test" if cmd == "run" else f"{CR.SCOPE_ROOT}/batch-00"
    return [cmd, "--block", "E3", "--version-src", src or SRC["6613304"], "--klists", e["kl"],
            "--klists-sha256", kl_sha or e["kl_sha"], *extra, "--out", out, "--cells", cell,
            "--k", ",".join(str(k) for k in ks)]


def sub_flags(e, digest=None):
    return ("--subsample", e["sub"], "--subsample-sha256", digest or e["sub_sha"])


def errors(args):
    a, ctx, errs = CR.check(args)
    return errs


@pytest.fixture
def needs_src():
    if not os.path.isfile(os.path.join(SRC["6613304"], ".census-commit")):
        pytest.skip(f"no census export at {SRC['6613304']}")


def test_well_formed_jobs_pass_every_check(e3, needs_src):
    """The baselines the refusal tests change one thing in (check only: nothing is imported or drawn)."""
    e = e3
    assert errors(argv(e, ks=e["e3_x"]["F3/G-ind|j0"])) == []
    assert errors(argv(e, cell="F1/G-epa", ks=e["e3_x"]["F1/G-epa|j1"] + e["e3_x"]["F1/G-epa|j4"])) == []
    assert errors(argv(e, ks=e["subk"], extra=("--checks", "all", *sub_flags(e)))) == []
    assert errors(argv(e, "draw", ks=e["order"][:10], extra=("--pairing-only",))) == []


def _other_cells_k(e, cell):
    """A k in another cell's list and in none of ``cell``'s own lists."""
    own = {k for name, ks in e["e3_x"].items() if name.startswith(cell + "|") for k in ks}
    return next(k for name, ks in sorted(e["e3_x"].items()) if not name.startswith(cell + "|") for k in ks
                if k not in own)


REFUSALS = {
    # name: (argv from the e3 fixture, a phrase of the refusal)
    "k below the block": (lambda e: argv(e, ks=(999,)), "k outside 1000-2999"),
    "k above the block": (lambda e: argv(e, ks=(3000,)), "k outside 1000-2999"),
    "development k on a reported run": (lambda e: argv(e, ks=(11000,)), "k outside 1000-2999"),
    "a k from another cell's list": (lambda e: argv(e, cell="F1/G-ind", ks=(_other_cells_k(e, "F1/G-ind"),)),
                                     "outside F1/G-ind's own lists"),
    "a k of the template not in its list": (lambda e: argv(e, ks=(1096,)), "outside F3/G-ind's own lists"),
    "k-list digest": (lambda e: argv(e, kl_sha="0" * 64), "k-list digest"),
    "x-sub: a k not in the subsample": (lambda e: argv(e, ks=(e["order"][10],), extra=sub_flags(e)),
                                        "outside F3/G-ind's own lists"),
    "subsample digest": (lambda e: argv(e, ks=e["subk"], extra=sub_flags(e, "f" * 64)), "subsample digest"),
    "draw without --pairing-only": (lambda e: argv(e, "draw", ks=e["order"][:2]), "scope draw"),
    "draw of another cell": (lambda e: argv(e, "draw", cell="F3/G-epa", ks=e["order"][:2],
                                            extra=("--pairing-only",)), "scope draw"),
    "draw of a k not in the E3-sub order": (lambda e: argv(e, "draw", ks=(1001,), extra=("--pairing-only",)),
                                            "scope draw"),
    "run output outside sealed-h3a/x/": (lambda e: argv(e, out="D:/worldparts-data/census/sealed-h3a/screen/x"),
                                         "census output root"),
    "run output that leaves sealed-h3a/x/ by ..": (lambda e: argv(e, out=CR.X_ROOT + "/../screen/x"),
                                                   "once normalised"),
    "draw output outside h3a-scope/": (lambda e: argv(e, "draw", ks=e["order"][:2], extra=("--pairing-only",),
                                                      out="D:/worldparts-data/census/sealed-h3a/x/b"),
                                       "scope output root"),
    "draw output that leaves h3a-scope/ by ..": (lambda e: argv(e, "draw", ks=e["order"][:2],
                                                                extra=("--pairing-only",),
                                                                out=CR.SCOPE_ROOT + "/../sealed-h3a/b"),
                                                 "once normalised"),
    "a range in --k": (lambda e: argv(e)[:-1] + ["1000-1008"], "comma-separated"),
    "a repeated k": (lambda e: argv(e, ks=(1000, 1000)), "repeated"),
    "two cells": (lambda e: argv(e, cell="F3/G-ind,F3/G-epa"), "--cells"),
    "all cells": (lambda e: argv(e, cell="all"), "--cells"),
    "a code root that is no census export": (lambda e: argv(e, src=posix(e["tmp"])), "--version-src"),
    "draw --pairing-only --attempt": (lambda e: argv(e, "draw", ks=e["order"][:2],
                                                     extra=("--pairing-only", "--attempt", "0")), "no --attempt"),
    # rules the k rule of build_jobs.accepts does not state (PREREG-H3A 3.3.5, 5.3, 6.5.3)
    "subsample k for another cell": (lambda e: argv(e, cell="F1/G-ind", ks=e["subk"], extra=sub_flags(e)),
                                     "--subsample: the census X job on subsample k is F3/G-ind only"),
    "run output in the other version's folder": (lambda e: argv(e, out=f"{CR.X_ROOT}/0bc65c2/x-test"),
                                                 "--out must be"),
    "run output two folders below the version": (lambda e: argv(e, out=f"{CR.X_ROOT}/6613304/x-test/c"),
                                                 "--out must be"),
    "run output that is the version folder": (lambda e: argv(e, out=f"{CR.X_ROOT}/6613304"), "--out must be"),
    "run with some checks only": (lambda e: argv(e, extra=("--checks", "registry,leak")), "--checks all"),
    "run without the F4 box": (lambda e: argv(e, extra=("--no-f4-box",)), "--no-f4-box"),
    "a scope draw at 0bc65c2": (lambda e: argv(e, "draw", ks=e["order"][:2], extra=("--pairing-only",),
                                               src=e["src_0bc"]), "runs at HEAD (6613304) only"),
}


@pytest.mark.parametrize("name", sorted(REFUSALS))
def test_each_refusal(e3, needs_src, no_draw, name):
    make, phrase = REFUSALS[name]
    args = make(e3)
    errs = errors(args)
    assert any(phrase in x for x in errs), (name, errs)
    assert CR.main(args) == 2


def test_a_klists_file_changed_after_its_digest_is_refused(e3, needs_src, no_draw):
    args = argv(e3, ks=e3["e3_x"]["F3/G-ind|j0"])
    assert errors(args) == []
    with open(e3["kl"], "ab") as fh:
        fh.write(b" ")
    assert any("k-list digest" in x for x in errors(args))
    assert CR.main(args) == 2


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
    if which == "klists":
        args = argv(e3, ks=e3["e3_x"]["F3/G-ind|j0"])
    else:
        args = argv(e3, ks=e3["subk"], extra=sub_flags(e3))
    args[args.index(f"--{which}") + 1] = posix(path)
    args[args.index(f"--{which}-sha256") + 1] = sha(content or b"")
    assert any(phrase in x for x in errors(args)), errors(args)
    assert CR.main(args) == 2


@pytest.mark.parametrize("bad", ["repeated", "equals", "unknown", "block"])
def test_command_line_refusals_exit_2(e3, needs_src, no_draw, bad):
    args = argv(e3, ks=e3["e3_x"]["F3/G-ind|j0"])
    if bad == "repeated":  # build_jobs.accepts reads the first --k, argparse would take the last
        args += ["--k", "1000"]
    elif bad == "equals":
        args = [("--k=" + args[-1] if t == "--k" else t) for t in args[:-1]]
    elif bad == "unknown":
        args += ["--attempt", "0"]
    else:
        args[2] = "E4"
    assert CR.main(args) == 2


# --------------------------------------------------------------------------- the k rule = build_jobs.accepts


def _swap(jb, opt, value):
    cmd = list(jb["cmd"])
    cmd[cmd.index(opt) + 1] = str(value)
    return dict(jb, cmd=cmd)


def _add(jb, *tokens):
    cmd = list(jb["cmd"])
    i = cmd.index("--out")
    return dict(jb, cmd=cmd[:i] + [str(t) for t in tokens] + cmd[i:])


def _drop(jb, token):
    return dict(jb, cmd=[t for t in jb["cmd"] if t != token])


def test_k_rule_matches_build_jobs_accepts(h3a, tmp_path):
    """The same job command lines through build_jobs.accepts and through the wrapper's k rule (``k_rule_errors``:
    the files are read, nothing is imported or drawn): every census job build_jobs writes is accepted by both, and
    every tampered one is refused by both. Synthetic inputs (a fake beacon, a fake scope), as in build_jobs selftest."""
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
    scope = bj.scope_jobs(kl, 0, cfg, refs)[0] + bj.scope_jobs(kl, 1, cfg, refs)[0]
    xs = [j for j in jobs if cfg["census"] in j["cmd"]]
    xsub_ks = [k for k in kl["e3_sub_order"] if k not in sub["sub"]][:2]
    nm = "x-6613304-F3_G-ind-sub-c01"
    xsub = bj.job(nm, bj.census_cmd(cfg, "run", "6613304", f"{cfg['sealed']}/x/6613304/{nm}", KL.SUB_CELL,
                                    sub["sub"][:4], refs, ("--checks", "all", "--subsample", refs["subsample"],
                                                           "--subsample-sha256", refs["subsample_sha256"])), cfg)
    x0 = next(j for j in xs if j["name"].startswith("x-0bc65c2-F1_G-ind-j0"))
    x0_ks = kl["e3_x"]["F1/G-ind|j0"]
    other = next(k for n2, ks in sorted(kl["e3_x"].items()) if not n2.startswith("F1/G-ind") for k in ks
                 if k % 5 == 0 and k not in x0_ks)
    unlisted = next(k for k in KL.eligible("F1/G-ind", 0, *KL.E3_BLOCK) if k not in x0_ks)
    s0 = scope[0]
    good = [(j["name"], j) for j in xs + scope] + [
        ("x-sub", xsub),
        ("a prefix of a chunk", _swap(x0, "--k", x0_ks[0])),
        ("the cell's list of another template", _swap(x0, "--k", kl["e3_x"]["F1/G-ind|j1"][0])),
        ("scope with the subsample named", _add(s0, "--subsample", refs["subsample"], "--subsample-sha256",
                                                refs["subsample_sha256"])),
    ]
    # Rules accepts does not state: both k rules accept these command lines, and the wrapper's other refusals refuse
    # them (checked below). If accepts gains one of these rules, this test fails until its case moves to ``bad``.
    wrapper_only = [
        ("an output path that leaves the root by ..", _swap(x0, "--out", cfg["sealed"] + "/x/../screen/k01000"),
         "once normalised"),
        ("subsample k for another cell", _swap(xsub, "--cells", "F1/G-ind"), "--subsample: the census X job"),
        ("census X in the other version's folder", _swap(x0, "--out", f"{cfg['sealed']}/x/6613304/{x0['name']}"),
         "--out must be"),
        ("census X two folders below the version",
         _swap(x0, "--out", f"{cfg['sealed']}/x/0bc65c2/{x0['name']}/c01"), "--out must be"),
        ("census X with some checks only", _swap(x0, "--checks", "registry"), "--checks all"),
        ("census X without the F4 box", _add(x0, "--no-f4-box"), "--no-f4-box"),
        ("a scope draw at 0bc65c2", _swap(s0, "--version-src", cfg["src"]["0bc65c2"]), "runs at HEAD"),
    ]
    bad = [
        ("a k from another cell's list", _swap(x0, "--k", other)),
        ("a k of the template not in its list", _swap(x0, "--k", unlisted)),
        ("k 999", _swap(x0, "--k", 999)),
        ("k 3000", _swap(x0, "--k", 3000)),
        ("k-list digest", _swap(x0, "--klists-sha256", "0" * 64)),
        ("census X under screen/", _swap(x0, "--out", f"{cfg['sealed']}/screen/0bc65c2/k01000")),
        ("census X under h3a-scope/", _swap(x0, "--out", f"{cfg['scope_out']}/x")),
        ("x-sub: a k not in the subsample", _swap(xsub, "--k", xsub_ks[0])),
        ("x-sub: subsample digest", _swap(xsub, "--subsample-sha256", "0" * 64)),
        ("scope: a k outside the E3-sub frame", _swap(s0, "--k", next(k for k in range(1000, 3000) if k % 8 == 1))),
        ("scope: F3/G-epa", _swap(s0, "--cells", "F3/G-epa")),
        ("scope: not pairing-only", _drop(s0, "--pairing-only")),
        ("scope: under sealed-h3a/", _swap(s0, "--out", f"{cfg['sealed']}/x/b")),
        ("scope: k-list digest", _swap(s0, "--klists-sha256", "1" * 64)),
        ("scope: subsample digest", _add(s0, "--subsample", refs["subsample"], "--subsample-sha256", "2" * 64)),
    ]
    assert len(xs) >= 116 and len(scope) == 2
    good_all = good + [(name, jb) for name, jb, _ in wrapper_only]
    for name, jb in good_all + bad:
        assert jb["cmd"][2] == cfg["census"]
        acc = bj.accepts(jb, kl, sub, refs, cfg)
        mine = CR.k_rule_errors(jb["cmd"][3:])
        assert (acc == []) == (mine == []), (name, acc, mine)
    assert all(bj.accepts(jb, kl, sub, refs, cfg) == [] for _, jb in good_all)
    assert all(bj.accepts(jb, kl, sub, refs, cfg) != [] for _, jb in bad)
    for name, jb in good:  # the jobs build_jobs writes pass every check of the wrapper
        assert CR.check(jb["cmd"][3:])[2] == [], name
    for name, jb, phrase in wrapper_only:
        errs = CR.check(jb["cmd"][3:])[2]
        assert any(phrase in e for e in errs), (name, errs)


# ------------------------------------------------------------------------- development draws (subprocesses)

# Each draw runs in a fresh process, as the courtesy runner starts a job: census_x.py's own command (its scratch root
# rebound to the test folder) or the wrapper's main with the test switch, optionally with one census_x function
# replaced to force an outcome. The wrapper's process records every folder tempfile.mkdtemp makes.
DRIVER = r'''
import importlib.util, json, os, sys, tempfile
cfg = json.loads(sys.argv[1])

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

def boom(*a, **k):
    raise RuntimeError("forced")

def forced(cx, force):
    if force == "no clean draw":
        cx.first_clean = lambda slot, seed, stream, max_attempts=10, attempt=None: (None, None, ["a0: forced"])
    elif force == "census error":
        cx.check_plant_inp = boom  # check_draw records a failed check as a census error, as for any check
    elif force == "crash":
        cx.write_draw_dir = boom
    elif force == "check crash":
        cx.check_draw = boom  # after the draw folder and its pairing line are written
    return cx

if cfg["tool"] == "census_x":
    cx = load("census_x", cfg["path"])
    cx.SCRATCH = cfg["scratch"]
    sys.exit(cx.main(cfg["argv"]))
made, _mkdtemp = [], tempfile.mkdtemp

def mkdtemp(*a, **k):  # tempfile.TemporaryDirectory calls it too
    d = _mkdtemp(*a, **k)
    made.append(os.path.abspath(d))
    return d

tempfile.mkdtemp = mkdtemp
cr = load("census_reported", cfg["path"])
if cfg.get("force"):
    _load = cr.load_census_x
    cr.load_census_x = lambda: forced(_load(), cfg["force"])
try:
    rc = cr.main(cfg["argv"], _test=cfg["test"])
finally:
    with open(cfg["record"], "w", encoding="utf-8") as fh:
        json.dump(made, fh)
sys.exit(rc)
'''

INPUTS = {"KLISTS-dev.json", "temp", "temp-ref", "mkdtemp.json"}  # what the dev fixture puts in the test folder


@pytest.fixture
def dev(tmp_path):
    """Development k lists over 11000-11007 (every cell's own templates; the E3-sub order = the 8 k), the test
    switch, and a runner for one subprocess. The wrapper's processes get TEMP = <tmp>/temp, census_x.py's own
    <tmp>/temp-ref; ``writes_only`` checks that the first is empty and nothing else was written in the test folder."""
    for v in SRC.values():
        if not os.path.isfile(os.path.join(v, ".census-commit")):
            pytest.skip(f"no census export at {v}")
    e3_x = {}
    for c, n in CR.CELL_N.items():
        for k in DEV_K:
            e3_x.setdefault(f"{c}|j{k % n}", []).append(k)
    kl = (json.dumps(dict(e3_x=e3_x, e3_sub_order=DEV_K), indent=1) + "\n").encode()
    (tmp_path / "KLISTS-dev.json").write_bytes(kl)
    t = posix(tmp_path)
    test = dict(block=[DEV_K[0], DEV_K[-1]], x_root=t + "/x", scope_root=t + "/scope")
    for d in ("temp", "temp-ref"):
        (tmp_path / d).mkdir()

    def call(cfg, temp):
        env = dict(os.environ, PYTHONPATH=ROOT, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
                   PYTHONHASHSEED="0", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1",
                   TMP=str(tmp_path / temp), TEMP=str(tmp_path / temp))
        env.pop("TMPDIR", None)
        return subprocess.run([sys.executable, "-B", "-P", "-c", DRIVER, json.dumps(cfg)], cwd=ROOT, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=1800)

    def args(cmd, cell, ks, out, version="6613304", extra=()):
        return [cmd, "--block", "E3", "--version-src", SRC[version], "--klists", t + "/KLISTS-dev.json",
                "--klists-sha256", sha(kl), *extra, "--out", out, "--cells", cell, "--k", ",".join(map(str, ks))]

    def wrapper(cmd, cell, ks, out, version="6613304", extra=(), force=None):
        return call(dict(tool="wrapper", path=WRAPPER, argv=args(cmd, cell, ks, out, version, extra), test=test,
                         force=force, record=t + "/mkdtemp.json"), "temp")

    def census_x(argv_):
        return call(dict(tool="census_x", path=CENSUS, scratch=t, argv=argv_), "temp-ref")

    def made():
        """The folders tempfile.mkdtemp made in the last wrapper process."""
        return _json(t + "/mkdtemp.json")

    def writes_only(*names):
        assert os.listdir(tmp_path / "temp") == []
        assert set(os.listdir(tmp_path)) <= INPUTS | set(names), sorted(os.listdir(tmp_path))

    return dict(t=t, test=test, args=args, wrapper=wrapper, census_x=census_x, made=made, writes_only=writes_only)


def test_census_x_changed_after_the_hash_check_exits_3(dev, monkeypatch):
    """load_census_x hashes the very bytes it executes: census_x.py that changes between the start's hash check and
    the load (a second read that differs) is exit 3, before anything is written or drawn."""
    real, reads = CR.read_bytes, []

    def read(path):
        b = real(path)
        if CR._norm(path) == CR._norm(CR.CENSUS_X):
            reads.append(path)
            return b + b"\n" if len(reads) > 1 else b
        return b

    monkeypatch.setattr(CR, "read_bytes", read)
    for fn in ("run_census", "draw_pairing_only"):
        monkeypatch.setattr(CR, fn, lambda *a: pytest.fail("the job ran after a hash mismatch"))
    out = dev["test"]["x_root"] + "/6613304/x-hash"
    assert CR.main(dev["args"]("run", "F3/G-ind", (11000,), out), _test=dev["test"]) == 3
    assert len(reads) == 2 and not os.path.exists(dev["test"]["x_root"])


def test_census_x_reading_another_registry_exits_3(dev, monkeypatch, tmp_path):
    """load_census_x checks that census_x reads the registry the wrapper hashed: a registry of the same bytes
    elsewhere, hashed by the wrapper while census_x reads the one beside it, is exit 3. (census_x is executed in this
    process; sys.modules is restored.)"""
    copy = tmp_path / "elsewhere" / "census_registry.json"
    copy.parent.mkdir()
    shutil.copyfile(CR.REGISTRY, copy)
    monkeypatch.setattr(CR, "REGISTRY", str(copy))
    assert CR.hash_errors() == []
    for fn in ("run_census", "draw_pairing_only"):
        monkeypatch.setattr(CR, fn, lambda *a: pytest.fail("the job ran after a hash mismatch"))
    saved = sys.modules.get("census_x")
    try:
        out = dev["test"]["x_root"] + "/6613304/x-registry"
        assert CR.main(dev["args"]("run", "F3/G-ind", (11000,), out), _test=dev["test"]) == 3
    finally:
        if saved is None:
            sys.modules.pop("census_x", None)
        else:
            sys.modules["census_x"] = saved
    assert not os.path.exists(dev["test"]["x_root"])


def _lines(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def _json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


def _strip(rec):
    if isinstance(rec, dict):
        return {k: _strip(v) for k, v in rec.items() if k not in TIMING}
    if isinstance(rec, list):
        return [_strip(v) for v in rec]
    return rec


def _files(d):
    out = {}
    for root, _, names in os.walk(d):
        for n in names:
            p = os.path.join(root, n)
            out[os.path.relpath(p, d).replace(os.sep, "/")] = p
    return out


def _same_draws(ref, out, cell, ks):
    """Every draw folder of ``cell`` byte for byte (census.json as JSON, timing fields aside), and the cell's lines of
    pairing.jsonl and timing.jsonl."""
    fg = cell.replace("/", "_")
    for k in ks:
        a, b = os.path.join(ref, fg, f"k{k:05d}"), os.path.join(out, fg, f"k{k:05d}")
        fa, fb = _files(a), _files(b)
        assert sorted(fa) == sorted(fb), (cell, k)
        assert any(f.endswith("census.json") for f in fa), (cell, k)
        for rel in fa:
            if rel.endswith("census.json"):
                assert _strip(_json(fa[rel])) == _strip(_json(fb[rel])), (cell, k, rel)
            else:
                assert _bytes(fa[rel]) == _bytes(fb[rel]), (cell, k, rel)
    for log in ("pairing.jsonl", "timing.jsonl"):
        ra = sorted((_strip(r) for r in _lines(os.path.join(ref, log)) if r.get("cell") == cell), key=lambda r: r["k"])
        rb = sorted((_strip(r) for r in _lines(os.path.join(out, log))), key=lambda r: r["k"])
        assert ra == rb and [r["k"] for r in rb] == list(ks), (cell, log)


def _counts_only(p):
    """Standard output is the one counts line; nothing about findings anywhere on the console."""
    out = p.stdout.strip().splitlines()
    assert len(out) == 1 and out[0].startswith("census_reported "), p.stdout
    assert p.stderr == "", p.stderr
    for word in ('"X"', "X_inputs", "findings", "declared", "errors"):
        assert word not in p.stdout


@pytest.mark.slow
def test_run_records_equal_census_x_own(dev):
    """PREREG-H3A 10.1.6: on development k 11000-11002 the wrapper's run records equal census_x.py's own on the same
    draws, every field but the per-draw CPU seconds (census code provenance included). Five cells at HEAD and
    F3/G-ind (the D1 cell) at 0bc65c2; F1/G-epa and F4/G-epa are left out for CPU (about 9 and 4 minutes a version
    for three k), as they run the same code path. Every temporary folder the wrapper makes is in <out>/tmp (F3/G-epa
    makes one per EPANET project, the true network in it), and the test's TEMP folder stays empty."""
    ks = (11000, 11001, 11002)
    plan = {"6613304": ("F1/G-ind", "F2/G-ind", "F3/G-ind", "F3/G-epa", "F4/G-ind"), "0bc65c2": ("F3/G-ind",)}
    for v, cells in plan.items():
        ref = f"{dev['t']}/ref/{v}"
        p = dev["census_x"](["run", "--version-src", SRC[v], "--out", ref, "--cells", ",".join(cells), "--k",
                             "11000-11002", "--checks", "all"])
        assert p.returncode == 0, p.stderr[-2000:]
        for cell in cells:
            out = f"{dev['test']['x_root']}/{v}/x-{v}-{cell.replace('/', '_')}"
            p = dev["wrapper"]("run", cell, ks, out, v, ("--checks", "all"))
            assert p.returncode == 0, p.stderr[-2000:]
            _counts_only(p)
            assert "3 k; 0 complete from an earlier start, 0 partial draw folder(s) moved to superseded/, 3 run now" \
                in p.stdout
            _same_draws(ref, out, cell, ks)
            ra, rb = _json(f"{ref}/run.json"), _json(f"{out}/run.json")
            assert ra.pop("argv") != rb.pop("argv") and ra == rb  # argv: provenance (census_x's, then the wrapper's)
            log = _lines(f"{out}/census_reported.jsonl")
            assert [r["event"] for r in log] == ["start", "end"] and log[0]["test"] is True
            assert log[0]["census_x_sha256"] == CR.CENSUS_X_SHA256 and log[0]["to_run"] == 3
            assert log[0]["tempdir"] == CR._norm(out + "/tmp")
            assert not any(k in r for r in log for k in ("X", "findings", "summary"))
            made = dev["made"]()
            assert all(CR._norm(d).startswith(CR._norm(out + "/tmp") + "/") for d in made), made
            assert made or cell != "F3/G-epa", "the G-epa draws made no EPANET project folder"
            assert os.listdir(dev["t"] + "/temp") == []
        assert sorted(os.listdir(f"{dev['test']['x_root']}/{v}")) == sorted(f"x-{v}-{c.replace('/', '_')}"
                                                                            for c in cells)
    dev["writes_only"]("x", "ref")


@pytest.mark.slow
def test_pairing_only_writes_the_plant_fields_only(dev):
    """PREREG-H3A 6.5.3, 10.1.6: draw --pairing-only on 11000-11007 leaves only the pairing file in the output
    folder; each record has only the allowed keys; its plant fields equal census_x.py draw's pairing records."""
    scope = dev["test"]["scope_root"]
    p = dev["wrapper"]("draw", "F3/G-ind", DEV_K, scope + "/batch-00", extra=("--pairing-only",))
    assert p.returncode == 0, p.stderr[-2000:]
    _counts_only(p)
    assert "8 k; 0 already in the pairing file, 8 drawn now" in p.stdout
    assert os.listdir(scope) == ["batch-00-pairing.jsonl"]
    recs = _lines(scope + "/batch-00-pairing.jsonl")
    assert [r["k"] for r in recs] == DEV_K
    assert all(list(r) == list(CR.PAIRING_KEYS) for r in recs)
    ref = dev["t"] + "/refdraw/census"
    q = dev["census_x"](["draw", "--version-src", SRC["6613304"], "--out", ref, "--cells", "F3/G-ind", "--k",
                         "11000-11007", "--realisations", "1"])
    assert q.returncode == 0, q.stderr[-2000:]
    refs = {r["k"]: r for r in _lines(ref + "-pairing.jsonl")}
    for r in recs:
        o = refs[r["k"]]
        assert o["status"] == r["status"] == "ok"
        for key in ("cell", "k", "attempt", "archetype", "control", "drive", "version"):
            assert r[key] == o[key], (r["k"], key)
        assert r["n_redraws"] == len(o["redraws"])
    dev["writes_only"]("scope", "refdraw")


@pytest.mark.slow
def test_run_resumes(dev):
    """PREREG-H3A 9.5: complete draws are kept, a partial draw folder is moved to superseded/ and redone, a log cut
    short in its last line is moved there and rewritten whole; nothing is deleted. Then a real crash point: a crash
    inside a draw's checks (exit 1) leaves its folder without census.json and its pairing line; the next start moves
    the folder to superseded/ and draws the k again, with the census.json of a clean run and the same pairing line
    twice."""
    out = dev["test"]["x_root"] + "/6613304/x-resume"
    p = dev["wrapper"]("run", "F3/G-ind", (11000, 11001), out)
    assert p.returncode == 0, p.stderr[-2000:]
    keep = {}
    for k in (11000, 11001):
        c = f"{out}/F3_G-ind/k{k}/a000/census.json"
        keep[c] = (_bytes(c), os.stat(c).st_mtime_ns)
    os.makedirs(f"{out}/F3_G-ind/k11002/a000")
    with open(f"{out}/F3_G-ind/k11002/a000/task.pkl", "wb") as fh:
        fh.write(b"partial")
    with open(f"{out}/timing.jsonl", "ab") as fh:
        fh.write(b'{"cell": "F3/G-ind", "k": 110')
    p = dev["wrapper"]("run", "F3/G-ind", (11000, 11001, 11002), out)
    assert p.returncode == 0, p.stderr[-2000:]
    _counts_only(p)
    assert "3 k; 2 complete from an earlier start, 1 partial draw folder(s) moved to superseded/, 1 run now" in p.stdout
    for c, (b, t) in keep.items():
        assert _bytes(c) == b and os.stat(c).st_mtime_ns == t
    assert _bytes(f"{out}/superseded/F3_G-ind/k11002/a000/task.pkl") == b"partial"
    assert CR._complete(f"{out}/F3_G-ind/k11002/a000", "F3/G-ind", 11002)
    assert _bytes(f"{out}/superseded/timing.jsonl").endswith(b'"k": 110')
    assert [r["k"] for r in _lines(f"{out}/timing.jsonl")] == [11000, 11001, 11002]
    assert os.path.isfile(f"{out}/superseded/run.json") and os.path.isfile(f"{out}/run.json")
    p = dev["wrapper"]("run", "F3/G-ind", (11000, 11001, 11002), out)
    assert p.returncode == 0 and "3 complete from an earlier start, 0 partial draw folder(s) moved to superseded/, " \
                                  "0 run now" in p.stdout
    assert [r["event"] for r in _lines(f"{out}/census_reported.jsonl")] == ["start", "end"] * 3
    crash = dev["test"]["x_root"] + "/6613304/x-crash-in-checks"
    p = dev["wrapper"]("run", "F3/G-ind", (11000,), crash, force="check crash")
    assert p.returncode == 1 and p.stdout.strip() == "" and "RuntimeError" in p.stderr
    d = f"{crash}/F3_G-ind/k11000/a000"
    assert os.path.isfile(d + "/task.pkl") and not os.path.exists(d + "/census.json")
    assert len(_lines(crash + "/pairing.jsonl")) == 1 and not os.path.exists(crash + "/timing.jsonl")
    p = dev["wrapper"]("run", "F3/G-ind", (11000,), crash)
    assert p.returncode == 0, p.stderr[-2000:]
    _counts_only(p)
    assert "1 k; 0 complete from an earlier start, 1 partial draw folder(s) moved to superseded/, 1 run now" in p.stdout
    sup = f"{crash}/superseded/F3_G-ind/k11000/a000"
    assert not os.path.exists(sup + "/census.json") and _bytes(sup + "/task.pkl") == _bytes(d + "/task.pkl")
    assert _strip(_json(d + "/census.json")) == _strip(_json(f"{out}/F3_G-ind/k11000/a000/census.json"))
    pairing = _lines(crash + "/pairing.jsonl")
    assert len(pairing) == 2 and pairing[0] == pairing[1] and pairing[0]["k"] == 11000
    assert [r["k"] for r in _lines(crash + "/timing.jsonl")] == [11000]
    dev["writes_only"]("x")


@pytest.mark.slow
def test_pairing_only_resumes(dev):
    scope = dev["test"]["scope_root"]
    path = scope + "/batch-01-pairing.jsonl"
    p = dev["wrapper"]("draw", "F3/G-ind", DEV_K[:2], scope + "/batch-01", extra=("--pairing-only",))
    assert p.returncode == 0, p.stderr[-2000:]
    with open(path, "ab") as fh:
        fh.write(b'{"cell": "F3/G-ind", "k": 1100')
    p = dev["wrapper"]("draw", "F3/G-ind", DEV_K[:4], scope + "/batch-01", extra=("--pairing-only",))
    assert p.returncode == 0, p.stderr[-2000:]
    _counts_only(p)
    assert "4 k; 2 already in the pairing file, 2 drawn now" in p.stdout
    assert [r["k"] for r in _lines(path)] == DEV_K[:4]
    assert _bytes(scope + "/batch-01-superseded/batch-01-pairing.jsonl").endswith(b'"k": 1100')
    # a line that is no scope record of this job, then a line cut short: refused before anything is moved or written
    with open(path, "ab") as fh:
        fh.write(b'{"cell": "F3/G-ind", "k": 11000, "task": "x"}\n{"cell": "F3/G-ind", "k": 110')
    before = _bytes(path)
    p = dev["wrapper"]("draw", "F3/G-ind", DEV_K[:4], scope + "/batch-01", extra=("--pairing-only",))
    assert p.returncode == 2 and _bytes(path) == before and p.stdout == ""
    assert "not a scope record of this job" in p.stderr
    assert os.listdir(scope + "/batch-01-superseded") == ["batch-01-pairing.jsonl"]
    assert sorted(os.listdir(scope)) == ["batch-01-pairing.jsonl", "batch-01-superseded"]
    dev["writes_only"]("scope")


@pytest.mark.slow
def test_forced_outcomes_exit_0_and_a_crash_exits_1(dev):
    """PREREG-H3A 10.1.4: exit 0 on a forced census error and on a forced no clean draw (run and scope pass); a
    forced crash is exit 1 with its traceback on stderr, and nothing about findings is printed."""
    x = dev["test"]["x_root"] + "/6613304"
    p = dev["wrapper"]("run", "F3/G-ind", (11000,), x + "/x-error", force="census error")
    assert p.returncode == 0, p.stderr[-2000:]
    _counts_only(p)
    rec = _json(x + "/x-error/F3_G-ind/k11000/a000/census.json")
    assert any(f["cls"] == "error" and f["kind"] == "check_failed" for f in rec["findings"])
    p = dev["wrapper"]("run", "F3/G-ind", (11001,), x + "/x-noclean", force="no clean draw")
    assert p.returncode == 0, p.stderr[-2000:]
    _counts_only(p)
    assert not os.path.exists(x + "/x-noclean/F3_G-ind")
    assert [r["status"] for r in _lines(x + "/x-noclean/timing.jsonl")] == ["no clean draw"]
    p = dev["wrapper"]("run", "F3/G-ind", (11001,), x + "/x-noclean")  # resume: a recorded no clean draw is done
    assert p.returncode == 0 and "1 complete from an earlier start" in p.stdout
    scope = dev["test"]["scope_root"]
    p = dev["wrapper"]("draw", "F3/G-ind", DEV_K[:2], scope + "/batch-02", extra=("--pairing-only",),
                       force="no clean draw")
    assert p.returncode == 0, p.stderr[-2000:]
    _counts_only(p)
    recs = _lines(scope + "/batch-02-pairing.jsonl")
    assert [(r["status"], r["attempt"], r["archetype"], r["n_redraws"]) for r in recs] == \
        [("no clean draw", None, None, 1)] * 2
    p = dev["wrapper"]("run", "F3/G-ind", (11002,), x + "/x-crash", force="crash")
    assert p.returncode == 1
    tail = [ln for ln in p.stderr.splitlines() if ln.strip()]
    assert "Traceback (most recent call last)" in p.stderr and tail[-1].startswith("RuntimeError")
    assert p.stdout.strip() == ""
    assert sorted(os.listdir(scope)) == ["batch-02-pairing.jsonl"]
    dev["writes_only"]("x", "scope")
