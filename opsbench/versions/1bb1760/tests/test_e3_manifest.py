"""Tests of research/e3_manifest.py (PREREG-H3B 7.1 items 4-6): the E3 draws manifest, written from H3a's census X
runs after the unsealing, and read back by the jobs builder (research/h3b_stage1.py).

Development k only, through the test switch (``main(argv, _test=...)``, a function argument): a fake subsample and
scope file of dev-e2 k (14000-14999), fake census X runs laid out as census_x.py ``run`` writes them (the pickles are
plain bytes; nothing is unpickled or drawn), and a data root, all in a temporary folder outside D:/worldparts-data.
Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_e3_manifest.py -q -p no:cacheprovider \\
        --basetemp=D:/pytest-tmp/e3m

**On Windows, give a short --basetemp.** A fake draw's deepest file lies about 90 characters below the test's own
temporary folder, so under a long temporary path (a long TEMP, or a session's scratch folder) Windows' 260-character
path limit fails almost every test here with FileNotFoundError. Any short folder will do (pytest empties it first,
and its parent must exist), but not one under D:/worldparts-data: the test switch refuses a data root there.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("e3_manifest_under_test", os.path.join(ROOT, "research",
                                                                                      "e3_manifest.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
RK, H = M.RK, M.H

SUB = [14040, 14041, 14043]
REP, REPLACED = 14048, 14041
DECOY = 14042  # a k in the census run that the writer never wants: its folder must never be touched
STATION_ALL = ("station", None, [True, True])  # kept (OD29)
TRAIN_FIXED = ("train", "fixed", [False])  # not kept
STATION_MIXED = ("station", None, [True, False])  # not kept
TRAIN_VALVE = ("train", "valve_flow", [False])  # kept
NOT_KEPT = 14046  # scoped, supported, of a type OD29 does not keep, drawn in no run
PLANT = {14040: STATION_ALL, 14041: TRAIN_FIXED, 14043: STATION_MIXED, REP: TRAIN_VALVE, DECOY: TRAIN_VALVE,
         NOT_KEPT: TRAIN_FIXED}
HEAD_C, OLD_C = "6613304" + "a" * 33, "0bc65c2" + "b" * 33
_SEEN = dict(armed=False, paths=[])


def _hook(event, args):
    if _SEEN["armed"] and event in ("open", "os.listdir", "os.scandir") and args and isinstance(
            args[0], (str, bytes, os.PathLike)):
        _SEEN["paths"].append(RK.norm(os.fsdecode(args[0])))


sys.addaudithook(_hook)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def write(path, data: bytes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


def append(path, obj):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj) + "\n")


def make_run(path, commit, finished=True):
    """A census X run folder as research/census_reported.py ``run`` leaves it (its record; draws added later)."""
    os.makedirs(path, exist_ok=True)
    append(os.path.join(path, "census_reported.jsonl"), dict(event="start", time_utc="2026-10-30T00:00:00Z",
                                                             version_commit=commit, census_x_sha256="9" * 64))
    if finished:
        append(os.path.join(path, "census_reported.jsonl"), dict(event="end", time_utc="2026-10-30T01:00:00Z", ran=1))
    return str(path)


def make_draw(run, k, commit, att=0, plant=None, pair=None):
    """One draw folder as census_x ``run`` writes it (task.pkl, draw.json, datasheet.json, r1/, SHA256SUMS, then
    census.json) and its pairing line."""
    a, c, d = plant or PLANT[k]
    folder = os.path.join(run, "F3_G-ind", f"k{k:05d}", f"a{att:03d}")
    files = {"task.pkl": f"task {k} {commit[:7]}".encode(), "draw.json": b'{"faults": ["the truth"]}',
             "datasheet.json": b"{}", "r1/data/historian.csv": f"t,v\n0,{k}\n".encode(), "r1/ticket.md": b"ticket"}
    for rel, b in files.items():
        write(os.path.join(folder, *rel.split("/")), b)
    write(os.path.join(folder, "SHA256SUMS"), "".join(f"{sha(files[r])}  {r}\n" for r in sorted(files)).encode())
    write(os.path.join(folder, "census.json"), b'{"X": "a finding"}')
    line = dict(cell="F3/G-ind", k=k, attempt=att, redraws=[], task_id=f"ops-f3-c{k:04d}", plant="fp",
                archetype=a, control=c, drive=d, status="ok", version=commit)
    append(os.path.join(run, "pairing.jsonl"), dict(line, **(pair or {})))
    return folder


@pytest.fixture
def e(tmp_path):
    x = types.SimpleNamespace(base=tmp_path)
    sub = tmp_path / "SUBSAMPLE-H3A.json"
    sub.write_bytes(RK.fake_klists_bytes("subsample-h3a", {"E3-sub": SUB}))
    x.sub, x.sub_sha = str(sub), sha(sub.read_bytes())
    scope = tmp_path / "SCOPE-H3A.jsonl"
    rows = [dict(cell="F3/G-ind", k=k, attempt=0, status="ok", archetype=PLANT[k][0], control=PLANT[k][1],
                 drive=PLANT[k][2]) for k in sorted(PLANT)]
    rows.append(dict(cell="F3/G-ind", k=14044, attempt=None, status="no clean draw", archetype=None, control=None,
                     drive=None))
    scope.write_bytes("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode())
    x.scope, x.scope_sha = str(scope), sha(scope.read_bytes())
    reps = tmp_path / "R.json"
    reps.write_bytes(json.dumps({"replacements": [{"k": REP, "replaces": REPLACED}]}).encode())
    x.reps, x.reps_sha = str(reps), sha(reps.read_bytes())
    x.head = make_run(tmp_path / "census" / "x" / "6613304" / "x-6613304-F3_G-ind-sub-c01", HEAD_C)
    x.old = make_run(tmp_path / "census" / "x" / "0bc65c2" / "x-0bc65c2-F3_G-ind-sub-c01", OLD_C)
    x.repl = make_run(tmp_path / "census" / "x" / "6613304" / "x-6613304-F3_G-ind-repl-c01", HEAD_C)
    for k in SUB + [DECOY]:
        make_draw(x.head, k, HEAD_C)
    for k in SUB:
        make_draw(x.old, k, OLD_C)
    make_draw(x.repl, REP, HEAD_C)
    x.test = dict(block=[14000, 14999], data_root=str(tmp_path / "data"))
    x.data = RK.settings(x.test)["data_root"]
    return x


def argv(e, run="e3-draws-t1", reps=False, runs=None):
    out = ["--subsample", e.sub, "--subsample-sha256", e.sub_sha, "--scope", e.scope, "--scope-sha256", e.scope_sha]
    if reps:
        out += ["--replacements", e.reps, "--replacements-sha256", e.reps_sha]
    for r in runs if runs is not None else [f"head={e.head}", f"0bc65c2={e.old}"] + ([f"head={e.repl}"] if reps
                                                                                         else []):
        out += ["--census-run", r]
    return out + ["--run", run]


def run_root(e, run="e3-draws-t1"):
    return f"{e.data}/avmin/reported/{run}"


def manifest_of(e, run="e3-draws-t1"):
    with open(f"{run_root(e, run)}/{M.MANIFEST_NAME}", encoding="utf-8") as fh:
        return json.load(fh)


def config_line(capsys):
    out = capsys.readouterr().out
    return json.loads(next(ln for ln in out.splitlines() if ln.startswith("stage-1 config: "))[16:])


def builder_ctx(e, conf):
    """The jobs builder's own context, from a stage-1 config that names the manifest and the lists."""
    c = dict(schema=H.CONFIG_SCHEMA, campaign="t1", python="PY", checkout=ROOT, klists_h3b=None,
             subsample=dict(path=e.sub, sha256=e.sub_sha), subsample_ext=conf["subsample_ext"],
             exports={"head": "HEAD-SRC", "0bc65c2": "OLD-SRC"}, e3_draws=conf["e3_draws"], e2_screens=None,
             e2_admission="screen", regrade={})
    p = os.path.join(e.base, "stage1.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(c, fh)
    return H.Ctx(H.load_config(p), RK.settings(e.test))


def arg(cmd, name):
    return cmd[cmd.index(name) + 1]


def jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


# ---------------------------------------------------------------------------------------- what it writes


def test_the_subsample_manifest_and_the_builder_reads_it(e, capsys):
    _SEEN.update(armed=True, paths=[])
    try:
        assert M.main(argv(e), _test=e.test) == RK.EXIT_OK
    finally:
        _SEEN["armed"] = False
    conf = config_line(capsys)
    man = manifest_of(e)
    assert man["schema"] == H.MANIFEST_SCHEMA and man["missing"] == [] and conf["subsample_ext"] is None
    assert [(d["k"], d["version"], d["list"], d["role"], d["pos"]) for d in man["draws"]] == [
        (k, v, "sub", "sub", i + 1) for i, k in enumerate(SUB) for v in ("head", "0bc65c2")]
    for d in man["draws"]:
        assert d["draw"] == f"{run_root(e)}/k{d['k']:05d}.{d['version']}"
        assert RK.ks_named_by_path(d["draw"]) == [d["k"]]
        with open(os.path.join(d["draw"], "task.pkl"), "rb") as fh:
            assert sha(fh.read()) == d["task_sha256"]
        c = e.head if d["version"] == "head" else e.old
        with open(os.path.join(c, "F3_G-ind", f"k{d['k']:05d}", "a000", "task.pkl"), "rb") as fh:
            assert sha(fh.read()) == d["task_sha256"]  # the census X copy's bytes (7.1 item 5)
        assert sorted(os.listdir(d["draw"])) == ["SHA256SUMS", "e3_draw.json", "r1", "task.pkl"]  # no census.json
        assert (d["archetype"], d["control"], d["drive"]) == PLANT[d["k"]] and d["plant_as_scope"]
        assert "0bc65c2" not in d["draw"] or d["version"] == "0bc65c2"  # AV-min refuses a HEAD path naming it
    # the k guard: no folder or file of another k, and no census.json, draw.json, datasheet.json or run.json, opened
    census = RK.norm(os.path.join(e.base, "census"))
    seen = [p for p in _SEEN["paths"] if p.startswith(census + "/")]
    assert seen and not [p for p in seen if f"/k{DECOY:05d}" in p]
    assert not [p for p in seen if os.path.basename(p) in ("census.json", "draw.json", "datasheet.json", "run.json",
                                                              "census_x-output.txt")]
    assert not [p for p in seen if p.endswith("/f3_g-ind")]  # the cell folder is never listed
    # the builder: S1.1's labeller jobs on every draw, S1.5's AV-min on the kept types at HEAD
    ctx = builder_ctx(e, conf)
    y = H.e3_steps(ctx, "y")
    assert sorted(j["name"] for j in y["jobs"]) == sorted(f"e3y-{v}-k{k:05d}" for k in SUB for v in ("head", "0bc65c2"))
    j = next(j for j in y["jobs"] if j["name"] == "e3y-0bc65c2-k14041")
    assert arg(j["cmd"], "--draw") == f"{run_root(e)}/k14041.0bc65c2" and arg(j["cmd"], "--version-src") == "OLD-SRC"
    assert arg(j["cmd"], "--budget") == "15"  # a train (OD25)
    w = H.e3_steps(ctx, "w")
    assert [(i["k"], i["kept"]) for i in w["items"]] == [(14040, True), (14041, False), (14043, False)]
    assert [j["name"] for j in w["jobs"]] == ["e3w-head-k14040"]
    assert H.e3_steps(ctx, "repl")["jobs"] == []
    # the run record
    rec = jsonl(f"{run_root(e)}/{M.RECORD_NAME}")
    assert [r["event"] for r in rec] == ["start", "end"] and rec[1]["exit"] == 0 and rec[1]["draws"] == 6


def test_the_replacements_and_their_extension_file(e, capsys):
    assert M.main(argv(e, reps=True), _test=e.test) == RK.EXIT_OK
    conf = config_line(capsys)
    ext = conf["subsample_ext"]
    with open(ext["path"], "rb") as fh:
        raw = fh.read()
    assert sha(raw) == ext["sha256"]
    with open(e.sub, "rb") as fh:
        sub_obj = json.loads(fh.read())
    assert raw == M.ext_bytes(sub_obj, e.sub_sha, e.reps_sha, [(REP, REPLACED)])  # its bytes follow from the inputs
    kl = RK.load_klist(ext["path"], "E3-sub", ext["sha256"], RK.settings(e.test))
    assert kl["ks"] == (REP,)
    man = manifest_of(e)
    rep = [d for d in man["draws"] if d["role"] == "replacement"]
    assert [(d["k"], d["version"], d["list"], d["replaces"], d["pos"]) for d in rep] == [
        (REP, "head", "ext", REPLACED, None)]  # HEAD only (the builder's REPLACEMENT_Y)
    ctx = builder_ctx(e, conf)
    j = H.e3_steps(ctx, "repl")["jobs"]
    assert [x["name"] for x in j] == ["e3y-head-k14048"] and arg(j[0]["cmd"], "--klists-sha256") == ext["sha256"]
    w = H.e3_steps(ctx, "w")
    assert [x["name"] for x in w["jobs"]] == ["e3w-head-k14040", "e3w-head-k14048"]


def test_a_pair_with_no_clean_draw_is_listed_missing(e, capsys):
    folder = os.path.join(e.old, "F3_G-ind", "k14043")
    os.rename(folder, os.path.join(e.base, "away"))
    assert M.main(argv(e), _test=e.test) == RK.EXIT_REFUSED  # neither a folder nor a 'no clean draw' line
    assert not os.path.exists(run_root(e))
    append(os.path.join(e.old, "timing.jsonl"), dict(cell="F3/G-ind", k=14041, attempt=0, X=True))  # another k
    append(os.path.join(e.old, "timing.jsonl"), dict(cell="F3/G-ind", k=14043, status="no clean draw", redraws=[]))
    assert M.main(argv(e), _test=e.test) == RK.EXIT_OK
    man = manifest_of(e)
    assert [(m["k"], m["version"], m["why"][:13]) for m in man["missing"]] == [(14043, "0bc65c2", "no clean draw")]
    assert (14043, "0bc65c2") not in {(d["k"], d["version"]) for d in man["draws"]} and len(man["draws"]) == 5


def test_timing_jsonl_parses_only_its_no_clean_draw_lines(e, monkeypatch):
    """timing.jsonl also holds a line for each checked draw, with its census result (X): only the lines that contain
    "no clean draw" are parsed, and the outcome is the one of parsing every line and reading the status."""
    t = os.path.join(e.old, "timing.jsonl")
    append(t, dict(cell="F3/G-ind", k=14043, attempt=0, X=True, X_inputs=["a finding"], errors=[]))  # a result line
    append(t, dict(cell="F3/G-ind", k=14041, status="no clean draw", redraws=[]))  # another k
    append(t, dict(cell="F3/G-ind", k=14040, status="ok", note="a draw with no clean draw before it"))  # not a status
    append(t, dict(cell="F3/G-dep", k=14044, status="no clean draw", redraws=[]))  # another cell: parsed, not taken
    with open(t, "a", encoding="utf-8", newline="\n") as fh:
        fh.write('{"cell": "F3/G-ind", "k": 14043, "status": "no clean draw", "redraws": [\n')  # cut short: not JSON
    parsed, real = [], M.json.loads

    def loads(s, *x, **kw):  # every text the module parses, as text
        parsed.append(s.decode("utf-8", "replace") if isinstance(s, (bytes, bytearray)) else s)
        return real(s, *x, **kw)

    monkeypatch.setattr(M.json, "loads", loads)

    def every_line(k):  # the rule before the filter: every line parsed, the status read
        return any(isinstance(r, dict) and r.get("cell") == M.CELL and r.get("k") == k
                   and r.get("status") == "no clean draw" for r in M.json_lines(t))

    run = dict(given=e.old)
    for k in (14040, 14041, 14043, 14044):
        parsed.clear()
        assert M.no_clean_draw(run, k) == every_line(k) == (k == 14041), k
    parsed.clear()
    assert not M.no_clean_draw(run, 14043)
    assert parsed and all('"no clean draw' in s for s in parsed) and not [s for s in parsed if '"X"' in s]
    # the whole run: the 0bc65c2 draw of 14043 gone, its result line not a 'no clean draw' line, so a refusal
    os.rename(os.path.join(e.old, "F3_G-ind", "k14043"), os.path.join(e.base, "away"))
    parsed.clear()
    assert M.main(argv(e), _test=e.test) == RK.EXIT_REFUSED
    assert not [s for s in parsed if '"X"' in s] and not os.path.exists(run_root(e))
    append(t, dict(cell="F3/G-ind", k=14043, status="no clean draw", redraws=[]))
    parsed.clear()
    assert M.main(argv(e), _test=e.test) == RK.EXIT_OK
    assert not [s for s in parsed if '"X"' in s]
    assert [(m["k"], m["version"]) for m in manifest_of(e)["missing"]] == [(14043, "0bc65c2")]


def test_a_plant_that_differs_from_the_scope_line_is_marked(e):
    old = os.path.join(e.old, "F3_G-ind", "k14041")
    os.rename(old, os.path.join(e.base, "away"))
    with open(os.path.join(e.old, "pairing.jsonl"), encoding="utf-8") as fh:
        keep = [ln for ln in fh if json.loads(ln)["k"] != 14041]
    with open(os.path.join(e.old, "pairing.jsonl"), "w", encoding="utf-8") as fh:
        fh.writelines(keep)
    make_draw(e.old, 14041, OLD_C, att=2, plant=("train", "valve_flow", [False]))  # 0bc65c2 drew another control
    assert M.main(argv(e), _test=e.test) == RK.EXIT_OK
    d = next(d for d in manifest_of(e)["draws"] if (d["k"], d["version"]) == (14041, "0bc65c2"))
    assert not d["plant_as_scope"] and d["attempt"] == 2 and d["control"] == "fixed"  # the scope fields decide
    assert d["draw_plant"]["control"] == "valve_flow"
    assert all(x["plant_as_scope"] for x in manifest_of(e)["draws"] if (x["k"], x["version"]) != (14041, "0bc65c2"))


# ------------------------------------------------------------------------------------- identity (exit 3)


@pytest.mark.parametrize("how", ["r1 byte", "extra r1 file", "pickle", "pairing attempt", "pairing task id",
                                 "archetype", "no census.json", "two attempts"])
def test_a_draw_that_is_not_its_census_record_writes_nothing(e, how):
    d = os.path.join(e.head, "F3_G-ind", "k14040", "a000")
    if how == "r1 byte":
        write(os.path.join(d, "r1", "ticket.md"), b"tickeT")
    elif how == "extra r1 file":
        write(os.path.join(d, "r1", "extra.txt"), b"x")
    elif how == "pickle":
        write(os.path.join(d, "task.pkl"), b"another task")
    elif how == "no census.json":
        os.remove(os.path.join(d, "census.json"))
    elif how == "two attempts":
        os.makedirs(os.path.join(e.head, "F3_G-ind", "k14040", "a001"))
    else:
        pair = {"pairing attempt": dict(attempt=1), "pairing task id": dict(task_id="ops-f3-c14041"),
                "archetype": dict(archetype="train")}[how]
        with open(os.path.join(e.head, "pairing.jsonl"), encoding="utf-8") as fh:
            lines = [json.loads(ln) for ln in fh]
        with open(os.path.join(e.head, "pairing.jsonl"), "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(dict(ln, **pair) if ln["k"] == 14040 else ln) + "\n" for ln in lines)
    assert M.main(argv(e), _test=e.test) == RK.EXIT_HASH
    assert not os.path.exists(run_root(e))  # every source draw is checked before anything is written


# ------------------------------------------------------------------------------------------ refusals (exit 2)


def _refusals(e):
    other = make_run(e.base / "census" / "x" / "6613304" / "other", HEAD_C)
    make_draw(other, 14040, HEAD_C)
    unfinished = make_run(e.base / "census" / "x" / "0bc65c2" / "unfinished", OLD_C, finished=False)
    bad_reps = e.base / "bad-R.json"

    def reps(obj):
        bad_reps.write_bytes(json.dumps({"replacements": obj}).encode())
        return ["--replacements", str(bad_reps), "--replacements-sha256", sha(bad_reps.read_bytes())]

    base = argv(e)
    no_reps = [x for x in base if x != "--run" and x != "e3-draws-t1"]
    return {
        "subsample digest": [x if x != e.sub_sha else "0" * 64 for x in base],
        "scope digest": [x if x != e.scope_sha else "f" * 64 for x in base],
        "no 0bc65c2 run": argv(e, runs=[f"head={e.head}"]),
        "a version that is not one": argv(e, runs=[f"head={e.head}", f"old={e.old}"]),
        "unfinished run": argv(e, runs=[f"head={e.head}", f"0bc65c2={unfinished}"]),
        "another version's commit": argv(e, runs=[f"head={e.head}", f"0bc65c2={e.repl}"]),
        "a run twice": argv(e, runs=[f"head={e.head}", f"head={e.head}", f"0bc65c2={e.old}"]),
        "a k in two runs": argv(e, runs=[f"head={e.head}", f"head={other}", f"0bc65c2={e.old}"]),
        "a run naming a census k": argv(e, run="draws-k14040"),
        "a run of two folders": argv(e, run="a/b"),
        "an option twice": base + ["--run", "again"],
        "an option with =": [x if x != "--run" else "--run=e3-draws-t1" for x in base][:-1],
        "replacement in the subsample": no_reps + reps([{"k": 14040, "replaces": 14041}]) + ["--run", "r1"],
        "replacement not kept": no_reps + reps([{"k": NOT_KEPT, "replaces": 14041}]) + ["--run", "r2"],
        "replacing a kept k": no_reps + reps([{"k": REP, "replaces": 14040}]) + ["--run", "r3"],
        "replacing twice": no_reps + reps([{"k": REP, "replaces": 14041}, {"k": DECOY, "replaces": 14041}])
        + ["--run", "r4"],
        "replacement with no scope line": no_reps + reps([{"k": 14049, "replaces": 14041}]) + ["--run", "r5"],
        "replacement with no clean draw": no_reps + reps([{"k": 14044, "replaces": 14041}]) + ["--run", "r6"],
        "replacement not in a run": no_reps + reps([{"k": REP, "replaces": 14043}]) + ["--run", "r7"],
        "replacements without a digest": no_reps + ["--replacements", e.reps, "--run", "r8"],
    }


def test_refusals_write_nothing(e, capsys):
    for name, args in _refusals(e).items():
        assert M.main(args, _test=e.test) == RK.EXIT_REFUSED, name
        reported = os.path.join(e.data, "avmin", "reported")
        assert not os.path.isdir(reported) or os.listdir(reported) == [], name
    assert M.main(argv(e), _test=e.test) == RK.EXIT_OK
    assert M.main(argv(e), _test=e.test) == RK.EXIT_REFUSED  # a run is written once
    assert "exists" in capsys.readouterr().err


def test_a_scope_line_missing_or_unsupported(e):
    rows = jsonl(e.scope)
    for name, keep in (("missing", [r for r in rows if r["k"] != 14043]),
                       ("unsupported", [dict(r, control="vfd_flow") if r["k"] == 14041 else r for r in rows]),
                       ("twice", rows + rows[:1])):
        p = e.base / f"SCOPE-{name}.jsonl"
        p.write_bytes("".join(json.dumps(r, sort_keys=True) + "\n" for r in keep).encode())
        args = [x if x not in (e.scope, e.scope_sha) else (str(p) if x == e.scope else sha(p.read_bytes()))
                for x in argv(e)]
        assert M.main(args, _test=e.test) == RK.EXIT_REFUSED, name


def test_the_test_switch_stays_in_dev_e2(e):
    with pytest.raises(ValueError):
        M.main(argv(e), _test=dict(e.test, block=[13999, 14999]))
    with pytest.raises(ValueError):
        M.main(argv(e), _test=dict(e.test, data_root=RK.DATA_ROOT + "/x"))
