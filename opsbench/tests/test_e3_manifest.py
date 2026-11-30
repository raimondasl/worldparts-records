"""Tests of research/e3_manifest.py (PREREG-H3B 7.1 items 4-6): the E3 draws manifest, written from H3a's census X
runs after the unsealing, and read back by the jobs builder (research/h3b_stage1.py).

Development k only, through the test switch (``main(argv, _test=...)``, a function argument): a fake subsample and
scope file of dev-e2 k (14000-14999), fake census X runs laid out as census_x.py ``run`` writes them (the pickles are
plain bytes; nothing is unpickled or drawn), and a data root, all in a temporary folder outside D:/worldparts-data.
Two fixtures: ``e`` (three subsample k, one census run a version) and ``e23`` (H3a's layout: 23 subsample k in five
census runs a version, 16, 1, 2, 1 and 3; the replacement in its own run, named as in H3a amendment 2). One test
starts the real command line in a new process (``<python> -B -P research/e3_manifest.py --help``), one more Python
start. Seconds of CPU.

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
import subprocess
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

# H3a's real layout of the census X runs (the e23 fixture): at each version the F3/G-ind sub run holds 16 of the 23
# subsample k, and four of the X sample's F3/G-ind chunk runs hold the other 7 (1, 2, 1 and 3), each beside draws of
# k the writer never wants. The fake chunk runs' names are neutral. The subsample order mixes the runs: its second k
# is in a chunk run, so the two sub runs alone fail at that k.
SUB23 = [14201, 14210, 14203, 14204, 14206, 14205, 14207, 14208, 14209, 14211, 14214, 14212, 14213, 14215, 14219,
         14217, 14220, 14221, 14226, 14223, 14225, 14238, 14229]
CHUNKS = {"chunk-b": [14208], "chunk-c": [14210, 14226], "chunk-d": [14219], "chunk-e": [14206, 14214, 14238]}
LAYOUT = {"F3_G-ind-sub-c01": [k for k in SUB23 if not any(k in ks for ks in CHUNKS.values())], **CHUNKS}
CHUNK_DECOYS = {"chunk-b": 14216, "chunk-c": 14218, "chunk-d": 14227, "chunk-e": 14222}  # X sample k, never wanted
REP23, REPLACED23 = 14240, 14210  # a valve_flow train (kept) for a fixed DOL train (not kept)
PLANT23 = {k: (STATION_ALL, TRAIN_FIXED, STATION_MIXED, TRAIN_VALVE)[i % 4] for i, k in enumerate(SUB23)}
PLANT23.update({k: TRAIN_VALVE for k in [REP23, *CHUNK_DECOYS.values()]})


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


def redraw(e, run, k, commit, **kw):
    """Draw k again in ``run``: its old folder moved away (out of the census tree), its pairing line dropped."""
    os.rename(os.path.join(run, "F3_G-ind", f"k{k:05d}"), os.path.join(e.base, "away"))
    with open(os.path.join(run, "pairing.jsonl"), encoding="utf-8") as fh:
        keep = [ln for ln in fh if json.loads(ln)["k"] != k]
    with open(os.path.join(run, "pairing.jsonl"), "w", encoding="utf-8") as fh:
        fh.writelines(keep)
    return make_draw(run, k, commit, **kw)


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
    # the replacements' census X run, named as in H3a amendment 2 ("-rep-c01")
    x.repl = make_run(tmp_path / "census" / "x" / "6613304" / "x-6613304-F3_G-ind-rep-c01", HEAD_C)
    for k in SUB + [DECOY]:
        make_draw(x.head, k, HEAD_C)
    for k in SUB:
        make_draw(x.old, k, OLD_C)
    make_draw(x.repl, REP, HEAD_C)
    x.test = dict(block=[14000, 14999], data_root=str(tmp_path / "data"))
    x.data = RK.settings(x.test)["data_root"]
    return x


@pytest.fixture
def e23(tmp_path):
    """H3a's layout: 23 subsample k in five census runs at each version (LAYOUT), and the replacement's own run."""
    x = types.SimpleNamespace(base=tmp_path)
    sub = tmp_path / "SUBSAMPLE-H3A.json"
    sub.write_bytes(RK.fake_klists_bytes("subsample-h3a", {"E3-sub": SUB23}))
    x.sub, x.sub_sha = str(sub), sha(sub.read_bytes())
    scope = tmp_path / "SCOPE-H3A.jsonl"
    scope.write_bytes("".join(json.dumps(dict(cell="F3/G-ind", k=k, attempt=0, status="ok", archetype=a, control=c,
                                              drive=d), sort_keys=True) + "\n"
                              for k, (a, c, d) in sorted(PLANT23.items())).encode())
    x.scope, x.scope_sha = str(scope), sha(scope.read_bytes())
    reps = tmp_path / "R.json"
    reps.write_bytes(json.dumps({"replacements": [{"k": REP23, "replaces": REPLACED23}]}).encode())
    x.reps, x.reps_sha = str(reps), sha(reps.read_bytes())
    x.runs = {}  # {version: {name: folder}}, in LAYOUT's order
    for v, c in (("head", HEAD_C), ("0bc65c2", OLD_C)):
        x.runs[v] = {}
        for name, ks in LAYOUT.items():
            run = make_run(tmp_path / "census" / "x" / c[:7] / f"x-{c[:7]}-{name}", c)
            for k in ks + ([CHUNK_DECOYS[name]] if name in CHUNK_DECOYS else []):
                make_draw(run, k, c, plant=PLANT23[k])
            x.runs[v][name] = run
    x.repl = make_run(tmp_path / "census" / "x" / "6613304" / "x-6613304-F3_G-ind-rep-c01", HEAD_C)
    make_draw(x.repl, REP23, HEAD_C, plant=PLANT23[REP23])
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
    # the kept types the replacements are checked against are fixed in the code (e4_scope's KEPT; no option)
    assert M.ES.KEPT == ("station, every pump on a drive", "DOL train, valve_flow")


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
    redraw(e, e.old, 14041, OLD_C, att=2, plant=("train", "valve_flow", [False]))  # 0bc65c2 drew another control
    assert M.main(argv(e), _test=e.test) == RK.EXIT_OK
    d = next(d for d in manifest_of(e)["draws"] if (d["k"], d["version"]) == (14041, "0bc65c2"))
    assert not d["plant_as_scope"] and d["attempt"] == 2 and d["control"] == "fixed"  # the scope fields decide
    assert d["draw_plant"]["control"] == "valve_flow"
    assert all(x["plant_as_scope"] for x in manifest_of(e)["draws"] if (x["k"], x["version"]) != (14041, "0bc65c2"))


def test_a_0bc65c2_draw_of_another_archetype_stops_the_run(e, capsys):
    """A 0bc65c2 draw whose archetype is not its scope line's (HEAD's) is not marked but stops the writer (exit 3),
    before anything is written. H3a 5.9.3 counts it as a pairing difference to report, so the stop goes to the owner
    as a known 5.9.3 case (H3a amendment 2, item 1.5)."""
    redraw(e, e.old, 14040, OLD_C, plant=TRAIN_FIXED)  # the scope line (HEAD) has a station
    assert M.main(argv(e), _test=e.test) == RK.EXIT_HASH
    assert "census k 14040 at 0bc65c2: the draw is a train, its scope line a station" in capsys.readouterr().err
    assert not os.path.exists(run_root(e))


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


def test_a_stop_in_the_write_phase_leaves_the_run_folder(e, monkeypatch, capsys):
    """The plan's checks come before anything is written, but a stop in the write phase (here a copy that does not
    hash back, exit 3) comes after the run folder and its record exist: the record ends with the exit, the copies so
    far stay, and the same --run is then refused as existing, so a re-run needs a new --run."""
    real = M.shutil.copyfile

    def copyfile(src, dst, *x, **kw):  # the copy of HEAD's k14041 r1/ticket.md gets another byte
        out = real(src, dst, *x, **kw)
        if "/k14041.head.partial/" in RK.norm(dst) and RK.norm(dst).endswith("/ticket.md"):
            write(dst, b"tickeT")
        return out

    monkeypatch.setattr(M.shutil, "copyfile", copyfile)
    assert M.main(argv(e), _test=e.test) == RK.EXIT_HASH
    monkeypatch.undo()
    assert "hash mismatch: the copy" in capsys.readouterr().err
    assert sorted(os.listdir(run_root(e))) == [M.RECORD_NAME, "k14040.0bc65c2", "k14040.head", "k14041.head.partial"]
    rec = jsonl(f"{run_root(e)}/{M.RECORD_NAME}")
    assert [r["event"] for r in rec] == ["start", "end"] and rec[1]["exit"] == RK.EXIT_HASH and rec[1]["copied"] == 2
    assert M.main(argv(e), _test=e.test) == RK.EXIT_REFUSED and "exists" in capsys.readouterr().err
    assert M.main(argv(e, run="e3-draws-t1b"), _test=e.test) == RK.EXIT_OK
    assert len(manifest_of(e, "e3-draws-t1b")["draws"]) == 6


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


# ------------------------------------------------------------------------- H3a's layout: five runs a version


def test_the_subsample_in_five_census_runs_at_each_version(e23, capsys):
    """The 23 subsample k lie in five census runs at each version (16, 1, 2, 1 and 3). The two sub runs alone are
    refused at the first k they do not hold, with nothing written; the ten runs give all 46 draws, each copied from
    the run that holds it, and no draw of another k in those runs is touched; the second run adds the replacement
    from its own run (eleven runs); a run that holds no wanted k is read and listed, not refused."""
    x = e23
    assert [len(ks) for ks in LAYOUT.values()] == [16, 1, 2, 1, 3] and sorted(sum(LAYOUT.values(), [])) == sorted(SUB23)
    sub_runs = [f"{v}={x.runs[v]['F3_G-ind-sub-c01']}" for v in ("head", "0bc65c2")]
    assert M.main(argv(x, run="e3-draws-s1", runs=sub_runs), _test=x.test) == RK.EXIT_REFUSED
    assert f"census k {SUB23[1]} at head: no draw folder" in capsys.readouterr().err
    assert not os.path.exists(run_root(x, "e3-draws-s1"))
    ten = [f"{v}={p}" for v in ("0bc65c2", "head") for p in reversed(list(x.runs[v].values()))]  # in any order
    _SEEN.update(armed=True, paths=[])
    try:
        assert M.main(argv(x, run="e3-draws-s1", runs=ten), _test=x.test) == RK.EXIT_OK
    finally:
        _SEEN["armed"] = False
    out = capsys.readouterr().out
    assert ("e3_manifest: 46 draws copied and listed (subsample: 23 at HEAD, 23 at 0bc65c2; replacements: 0 at HEAD); "
            "0 pairs with no clean draw") in out
    conf = json.loads(next(ln for ln in out.splitlines() if ln.startswith("stage-1 config: "))[16:])
    man = manifest_of(x, "e3-draws-s1")
    assert man["missing"] == [] and [(d["k"], d["version"], d["pos"]) for d in man["draws"]] == [
        (k, v, i + 1) for i, k in enumerate(SUB23) for v in ("head", "0bc65c2")]
    holder = {k: name for name, ks in LAYOUT.items() for k in ks}
    for d in man["draws"]:
        src = os.path.join(x.runs[d["version"]][holder[d["k"]]], "F3_G-ind", f"k{d['k']:05d}", "a000")
        assert d["source"] == RK.norm(src) and d["plant_as_scope"]
        assert d["type"] == M.ES.plant_type(dict(zip(("archetype", "control", "drive"), PLANT23[d["k"]], strict=True)))
        with open(os.path.join(src, "task.pkl"), "rb") as fh:
            assert sha(fh.read()) == d["task_sha256"]
    assert sorted(r["path"] for r in man["census_runs"]) == sorted(RK.norm(p) for v in x.runs
                                                                   for p in x.runs[v].values())
    census = RK.norm(os.path.join(x.base, "census"))
    seen = [p for p in _SEEN["paths"] if p.startswith(census + "/")]
    assert seen and not [p for p in seen if any(f"/k{k:05d}" in p for k in CHUNK_DECOYS.values())]
    assert not [p for p in seen if p.endswith("/f3_g-ind") or os.path.basename(p) in (
        "census.json", "draw.json", "datasheet.json", "run.json", "census_x-output.txt")]
    ctx = builder_ctx(x, conf)
    assert sorted(j["name"] for j in H.e3_steps(ctx, "y")["jobs"]) == sorted(
        f"e3y-{v}-k{k:05d}" for k in SUB23 for v in ("head", "0bc65c2"))
    # the second run: the replacements, with their census run at HEAD (eleven runs)
    rep_runs = ten + [f"head={x.repl}"]
    assert M.main(argv(x, run="e3-draws-s1-rep", reps=True, runs=rep_runs), _test=x.test) == RK.EXIT_OK
    conf = config_line(capsys)
    man = manifest_of(x, "e3-draws-s1-rep")
    assert len(man["draws"]) == 47 and len(man["census_runs"]) == 11
    assert [(d["k"], d["version"], d["list"], d["replaces"], d["source"]) for d in man["draws"]
            if d["role"] == "replacement"] == [
        (REP23, "head", "ext", REPLACED23, RK.norm(os.path.join(x.repl, "F3_G-ind", f"k{REP23:05d}", "a000")))]
    assert [j["name"] for j in H.e3_steps(builder_ctx(x, conf), "repl")["jobs"]] == [f"e3y-head-k{REP23:05d}"]
    # a run that holds no wanted k: read and listed, not refused (so the operator gives exactly the runs listed)
    extra = make_run(x.base / "census" / "x" / "0bc65c2" / "x-0bc65c2-unneeded", OLD_C)
    make_draw(extra, CHUNK_DECOYS["chunk-b"], OLD_C, plant=TRAIN_VALVE)
    assert M.main(argv(x, run="e3-draws-s1x", runs=ten + [f"0bc65c2={extra}"]), _test=x.test) == RK.EXIT_OK
    assert RK.norm(extra) in [r["path"] for r in manifest_of(x, "e3-draws-s1x")["census_runs"]]
    assert len(manifest_of(x, "e3-draws-s1x")["draws"]) == 46


# ---------------------------------------------------------------------------------------- the command line


def test_the_real_command_line_loads_the_import_chain(tmp_path):
    """The operator's invocation, ``<python> -B -P <checkout>/research/e3_manifest.py --help``, in a new process: no
    PYTHONPATH, a working folder with no Python file, and safe paths (-P), so the module must load its five other
    files by path from its own folder. --help reads no input and starts no git; nothing is written."""
    env = {n: v for n, v in os.environ.items() if n not in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cache = os.path.join(ROOT, "research", "__pycache__")
    had_cache = os.path.exists(cache)
    work = tmp_path / "work"
    work.mkdir()
    r = subprocess.run([sys.executable, "-B", "-P", os.path.join(ROOT, "research", "e3_manifest.py"), "--help"],
                       cwd=work, env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("usage: e3_manifest.py") and "--census-run" in r.stdout and r.stderr == ""
    assert M.__doc__.splitlines()[0] in r.stdout  # the module's own docstring, as the description
    assert os.listdir(work) == [] and os.path.exists(cache) == had_cache
