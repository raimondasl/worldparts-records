"""H3b E3: the manifest writer (PREREG-H3B 7.1 items 4-6): the E3 draws manifest that the jobs builder
(research/h3b_stage1.py, steps S1.1, S1.2 and S1.5) reads, made from H3a's census X draws after the unsealing.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 $PY -B -P <opsbench checkout>/research/e3_manifest.py \\
        --subsample SUBSAMPLE-H3A.json --subsample-sha256 <digest> --scope SCOPE-H3A.jsonl --scope-sha256 <digest> \\
        --census-run head=D:/worldparts-data/census/sealed-h3a/x/6613304/x-6613304-F3_G-ind-sub-c01 \\
        --census-run 0bc65c2=D:/worldparts-data/census/sealed-h3a/x/0bc65c2/x-0bc65c2-F3_G-ind-sub-c01 \\
        [--replacements R.json --replacements-sha256 <digest> --census-run head=<the replacements' census X run>] \\
        --run e3-draws-s1

Standard library only. It unpickles nothing, draws nothing and runs nothing.

**Who runs it, and when.** The H3a run operator, after the unsealing of H3a 7.7, and never before: it reads H3a's
census X runs, which are sealed until then. The H3b session never runs it. Run it once for the 23 subsample k; once
the O21 replacements' census X runs have finished, run it again into a new ``--run`` with ``--replacements``. The
newer manifest holds every draw and replaces the older one in the stage-1 config; jobs that have finished are not
rebuilt (the builder lists no finished job again).

**What it reads.**
* SUBSAMPLE-H3A.json and SCOPE-H3A.jsonl, each with the SHA-256 given on the command line (the H3a record's). The
  subsample is reported_k's block E3-sub (layout and census range checked). The scope file gives the plant fields
  (archetype, control, drive) that H3a 6.5.8 reads for drops; every subsample and replacement k needs a status-ok
  scope line of a supported type.
* R.json (optional, with its SHA-256): ``{"replacements": [{"k": K, "replaces": K0}, ...]}``, the named O21
  replacements (PREREG-H3B 7.5; the form ``paper/h3b/e3_analyses.py --replacements`` reads). Each k is outside the
  subsample, in the E3 census block, given once, and of a type OD29 keeps; each K0 is a subsample k of a type OD29
  does not keep, replaced once.
* Each ``--census-run V=<folder>``: one finished H3a census X run (research/census_reported.py ``run``) at version V
  (``head`` (6613304) or ``0bc65c2``). From it: ``census_reported.jsonl`` (its last start line has an end line after
  it, and names the version's commit); ``pairing.jsonl``, every line parsed and only the lines of the k this tool
  wants kept (census_x writes a k's pairing line before the draw's checks: attempt, task id, plant fields,
  fingerprints and version, no census result); and, only when a wanted k has no draw folder, ``timing.jsonl``. That
  file holds census_x's "no clean draw" lines, but also one line for each checked draw with its census result (X,
  X_inputs, declared, errors). The tool reads its text and parses only the lines that contain the JSON string
  "no clean draw" (census_x writes that status as those words, never escaped, so the outcome is the same as parsing
  every line); every other line, each draw's result among them, is passed over unparsed. For each wanted k it builds
  the path ``<run>/F3_G-ind/k<k, five digits>`` itself (no listing of the cell folder, so no other k folder is
  touched), lists that one folder for its single attempt folder ``aNNN``, and there reads SHA256SUMS (census_x's own
  list, written when it drew the task), task.pkl and r1/. It checks that census.json exists (the draw's checks
  finished) without opening it. It never opens census.json, draw.json, datasheet.json, run.json or
  census_x-output.txt.

Wanted: every subsample k at both versions (S1.1, E3 Y), and every replacement k at the versions of the builder's
``REPLACEMENT_Y`` (HEAD: S1.2 and S1.5).

**The checks (PREREG-H3B 7.1 item 5, the task.pkl against the census X copy).** Before anything is written: each
draw's task.pkl and every r1/ file hash to the lines of its SHA256SUMS, and r1/ holds exactly the files those lines
list; the k's pairing line (one, or identical lines after a resume) names the folder's attempt, the slot's task id
(ops-f3-c<k>), the version's commit and the scope line's archetype. A HEAD draw whose attempt or plant fields differ
from its scope line is written and marked ``plant_as_scope: false`` (analysis 8, the pairing check, reports it); so
is a 0bc65c2 draw whose control or drive differ. A wanted k with no draw folder in the runs of its version, but a "no
clean draw" line there, goes to the manifest's ``missing`` list (that pair has an unknown side); with neither, the
run refuses.

**What it writes** (only under D:/worldparts-data/avmin/reported/<run>, a new folder; reported_k's output rules):
* one folder a draw, ``k<k>.<version>`` (k five digits; version head or 0bc65c2), with a copy of task.pkl and r1/,
  the SHA256SUMS lines of those files, and ``e3_draw.json`` (k, version, list, role, the source folder, the attempt,
  the hashes, the plant fields). The copy is hashed again before its folder gets its final name;
* ``SUBSAMPLE-EXT.json`` with ``--replacements``: the replacement k as a file of the subsample's layout (status ok,
  ``sub`` the replacement k in R.json's order, the subsample's ``klists_sha256``), so that the wrappers' k rule takes
  them (block E3-sub, an extension file named by its own digest; PREREG-H3B 7.1 item 2). Its bytes follow from the
  subsample and R.json alone;
* ``e3-draws-manifest.json``, schema ``h3b-e3-draws/1``: one entry a draw (k, version, list ``sub`` or ``ext``, role
  ``sub`` or ``replacement``, the draw folder, task.pkl's SHA-256, the SCOPE-H3A plant fields, and beside them pos,
  replaces, attempt, the draw's own plant fields and the source folder), the missing pairs, and every input's
  SHA-256. It is read back with the jobs builder's own reader (``h3b_stage1.Ctx._manifest``) before the run ends;
* ``e3_manifest.jsonl``, the run record: a start line (provenance: the checkout's commit, every input's SHA-256, the
  census runs, Python) and an end line (exit, counts, the manifest's and the extension file's SHA-256).
It prints the two values of the stage-1 config: ``e3_draws`` (the manifest's path) and ``subsample_ext`` (path and
SHA-256, or null). It prints counts of draws only, never a finding, and it parses none: it never opens census.json,
and in timing.jsonl, the one file it reads that holds census results, it parses only the "no clean draw" lines (the
result lines are read as text and passed over).

**Refusals (exit 2), before anything is written:** a digest that is not its file's; a subsample that is not of its
layout; a scope line missing, twice, not status ok or of no supported type; an R.json entry as above; a version with
no ``--census-run``, a census run named twice, one that has not finished or names another version's commit; a
wanted k in two runs of one version; a wanted k with neither a draw folder nor a "no clean draw" line; a ``--run``
that is not one folder name, names a census k or already exists; the command line itself (every option but
``--census-run`` once, as its own token). **Exit 3:** a draw whose bytes are not its SHA256SUMS, whose folder holds
another number of attempt folders than one, no census.json, or a link; a pairing line that names another attempt,
task id, version or archetype; a copy that does not hash back; in a real run, this tool's own files not a commit of
the opsbench checkout. **Exit 1:** a crash (the run record gets an end line if it was started).

**Tests** (tests/test_e3_manifest.py): ``main(argv, _test=...)``, a function argument never on a command line, with
reported_k's test switch: fake subsample and scope files of dev-e2 k (14000-14999) and fake census X runs, all in a
temporary folder, and a data root outside D:/worldparts-data. No census folder is opened. On Windows they need a
short temporary folder: a fake draw's deepest file lies about 90 characters below the test's own folder, so under a
long temporary path the 260-character limit fails them with FileNotFoundError. Give pytest
``--basetemp=<a short new folder outside D:/worldparts-data>`` (the test switch refuses a data root under it); the
command is in the tests' docstring.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load_h3b_stage1():
    spec = importlib.util.spec_from_file_location("h3b_stage1", os.path.join(HERE, "h3b_stage1.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["h3b_stage1"] = mod
    spec.loader.exec_module(mod)
    return mod


H = _load_h3b_stage1()  # the jobs builder: the manifest's schema, versions and reader
ES = H.ES  # the plant types (e4_scope.plant_type, KEPT)
RK = H.RK  # k lists, output root, run records (one module object with the builder's)

AREA = "avmin"  # the draws' area, as E4's (AV-min's audit hook refuses every path under the labeller's)
CELL = "F3/G-ind"
CELL_DIR = "F3_G-ind"
CENSUS_VERSION = {"head": "6613304", "0bc65c2": "0bc65c2"}  # the builder's version names -> the census exports'
VERSION_ALIAS = {"head": "head", "6613304": "head", "0bc65c2": "0bc65c2"}
REPLACEMENT_VERSIONS = H.REPLACEMENT_Y
A_DIR = re.compile(r"a(\d{3})")
SUMS_LINE = re.compile(r"([0-9a-f]{64})  (\S.*)")
MANIFEST_NAME = "e3-draws-manifest.json"
EXT_NAME = "SUBSAMPLE-EXT.json"
RECORD_NAME = "e3_manifest.jsonl"
DRAW_NAME = "e3_draw.json"
NO_CLEAN_TEXT = '"no clean draw"'  # the text of census_x's status in a timing.jsonl line (no_clean_draw)
OWN_FILES = ("research/e3_manifest.py", "research/h3b_stage1.py") + tuple(ES.OWN_FILES)
assert tuple(CENSUS_VERSION) == H.VERSIONS


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def refuse(msg):
    raise RK.Refused(msg)


def mismatch(msg):
    raise RK.HashMismatch(msg)


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(prog="e3_manifest.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--subsample", required=True)
    ap.add_argument("--subsample-sha256", required=True)
    ap.add_argument("--scope", required=True)
    ap.add_argument("--scope-sha256", required=True)
    ap.add_argument("--replacements", default=None)
    ap.add_argument("--replacements-sha256", default=None)
    ap.add_argument("--census-run", action="append", default=[], help="V=<folder>, V head or 0bc65c2; repeatable")
    ap.add_argument("--run", required=True, help="the new run folder under D:/worldparts-data/avmin/reported/")
    return ap


def parse(argv):
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if t != "--census-run" and opts.count(t) > 1})
    if bad:
        refuse(f"options must be given as separate tokens, and each but --census-run once: {bad}")
    a = parser().parse_args(argv)
    if (a.replacements is None) != (a.replacements_sha256 is None):
        refuse("--replacements and --replacements-sha256 go together")
    for name in ("subsample_sha256", "scope_sha256", "replacements_sha256"):
        v = getattr(a, name)
        if v is not None and not RK.HEX64.fullmatch(v):
            refuse(f"--{name.replace('_', '-')}: 64 lowercase hex digits")
    runs, seen = [], set()
    for tok in a.census_run:
        v, sep, path = tok.partition("=")
        if not sep or v not in VERSION_ALIAS or not path:
            refuse(f"--census-run {tok!r}: V=<folder>, V one of {sorted(VERSION_ALIAS)}")
        if not os.path.isdir(path):
            refuse(f"--census-run {tok}: no such folder")
        if RK.norm(path) in seen:
            refuse(f"--census-run: {path} given twice")
        seen.add(RK.norm(path))
        runs.append((VERSION_ALIAS[v], path))
    for v in H.VERSIONS:
        if not any(x == v for x, _ in runs):
            refuse(f"no --census-run for version {v}: every subsample k is wanted at both versions")
    RK.check_name(a.run, "run")
    if re.search(r"k\d", a.run):
        refuse(f"--run {a.run}: it names a census k (k<digits>); only a draw's own folder names its k")
    a.runs = runs
    return a


# ------------------------------------------------------------------------------------------------- the inputs


def read_digest(path, want, what) -> bytes:
    try:
        raw = RK.read_bytes(path)
    except OSError as e:
        refuse(f"{what} {path} unreadable ({e.__class__.__name__})")
    got = RK.sha_bytes(raw)
    if got != want:
        refuse(f"{what} digest: {path} has SHA-256 {got}, not the expected {want}")
    return raw


def load_scope(raw) -> dict:
    """{k: the plant fields} of the F3/G-ind lines of SCOPE-H3A.jsonl (klists.py scope-extract); a k twice refuses."""
    out = {}
    for i, ln in enumerate(raw.decode("utf-8").splitlines()):
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
            k = int(r["k"])
        except (ValueError, KeyError, TypeError):
            refuse(f"scope line {i + 1}: not a scope record")
        if r.get("cell") != CELL:
            continue
        if k in out:
            refuse(f"scope: census k {k} appears twice")
        out[k] = {x: r.get(x) for x in ("status", "attempt", "archetype", "control", "drive")}
    return out


def supported(rec) -> bool:
    """H3a's rule for the paired subsample (h3a/klists.py ``supported``): a station, or a train with no unit on a
    drive and no vfd_flow control."""
    if rec.get("archetype") == "station":
        return True
    return rec.get("archetype") == "train" and not any(rec.get("drive") or []) and rec.get("control") != "vfd_flow"


def scope_type(scope, k, what):
    """The plant type of a wanted k from its scope line (e4_scope.plant_type; None for a supported plant of none of
    the five types). A k with no scope line, another status than ok or an unsupported plant is refused."""
    rec = scope.get(k)
    if rec is None:
        refuse(f"{what} census k {k} has no scope line")
    if rec["status"] != "ok":
        refuse(f"{what} census k {k}: scope status {rec['status']!r}, not ok")
    if not isinstance(rec["drive"], list) or not all(isinstance(x, bool) for x in rec["drive"]):
        refuse(f"{what} census k {k}: the scope line's drive is not one true/false per unit")
    if rec["archetype"] not in ("station", "train") or not supported(rec):
        refuse(f"{what} census k {k}: not a supported plant ({rec['archetype']}, control {rec['control']}, drive "
               f"{rec['drive']})")
    return ES.plant_type(dict(rec, k=k))


def load_replacements(raw, sub, scope, types, st) -> list:
    """R.json's entries [(k, replaces)] in order, checked as the module's docstring says."""
    try:
        obj = json.loads(raw)
        ents = obj["replacements"]
    except (ValueError, KeyError, TypeError):
        refuse('--replacements: not {"replacements": [{"k": K, "replaces": K0}, ...]}')
    if not isinstance(ents, list):
        refuse("--replacements: replacements is not a list")
    lo, hi = st["census"]["E3"]
    out, ks, k0s = [], set(), set()
    for i, e in enumerate(ents):
        k, k0 = (e.get("k"), e.get("replaces")) if isinstance(e, dict) else (None, None)
        if not all(isinstance(x, int) and not isinstance(x, bool) for x in (k, k0)):
            refuse(f"--replacements entry {i + 1}: k and replaces, integers")
        if not lo <= k <= hi:
            refuse(f"--replacements: census k {k} is outside census block E3 ({lo}-{hi})")
        if k in sub or k in ks:
            refuse(f"--replacements: census k {k} is a subsample k or given twice")
        if k0 not in sub or k0 in k0s:
            refuse(f"--replacements: census k {k} replaces {k0}, not a subsample k replaced once")
        t = scope_type(scope, k, "replacement")
        if t not in ES.KEPT:
            refuse(f"--replacements: census k {k} is of a type OD29 does not keep ({t}); O21 takes kept types only")
        if types[k0] in ES.KEPT:
            refuse(f"--replacements: census k {k} replaces {k0}, of a type OD29 keeps ({types[k0]})")
        ks.add(k)
        k0s.add(k0)
        types[k] = t
        out.append((k, k0))
    return out


def ext_bytes(sub_obj, sub_sha, rep_sha, reps) -> bytes:
    """SUBSAMPLE-EXT.json: the replacement k in the subsample's layout (reported_k: status ok, sub, klists_sha256).
    Its bytes follow from the subsample and R.json alone."""
    obj = dict(status="ok", sub=[k for k, _ in reps], sub_n=len(reps), klists_sha256=sub_obj.get("klists_sha256"),
               klists_digest=sub_obj.get("klists_digest"), scope_sha256=sub_obj.get("scope_sha256"),
               extends=dict(subsample_sha256=sub_sha, replacements_sha256=rep_sha),
               replaces={str(k): k0 for k, k0 in reps},
               note="O21 replacements (PREREG-H3B 7.5), written by research/e3_manifest.py from R.json")
    return (json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")


def json_lines(path, only=None) -> list:
    """The lines of a JSON-lines file, parsed (None for a line that is not JSON; no file, no lines). With ``only``, a
    line whose text does not contain ``only`` is passed over unparsed."""
    out = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            for ln in fh:
                if ln.strip() and (only is None or only in ln):
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        out.append(None)
    return out


def read_census_run(version, path, want) -> dict:
    """One census X run: finished, at ``version``; its pairing lines of the wanted k ({k: line}); its record."""
    rec_path = os.path.join(path, "census_reported.jsonl")
    lines = [x for x in json_lines(rec_path) if isinstance(x, dict)]
    starts = [i for i, x in enumerate(lines) if x.get("event") == "start"]
    if not starts or not any(x.get("event") == "end" for x in lines[starts[-1] + 1:]):
        refuse(f"--census-run {path}: not a finished census run (census_reported.jsonl has no end line after its "
               "last start)")
    start = lines[starts[-1]]
    commit = str(start.get("version_commit") or "")
    if not commit.startswith(CENSUS_VERSION[version]):
        refuse(f"--census-run {version}={path}: the run names commit {commit or None}, not {CENSUS_VERSION[version]}")
    pairing = {}
    for ln in json_lines(os.path.join(path, "pairing.jsonl")):
        if not isinstance(ln, dict) or ln.get("cell") != CELL or ln.get("k") not in want:
            continue
        k = ln["k"]
        if k in pairing and pairing[k] != ln:
            mismatch(f"{path}: two different pairing lines of census k {k}")
        pairing[k] = ln
    return dict(version=version, path=RK.norm(path), given=path, commit=commit, pairing=pairing,
                record_sha256=RK.sha256_file(rec_path), census_x_sha256=start.get("census_x_sha256"))


def no_clean_draw(run, k) -> bool:
    """Whether the run's timing.jsonl records census k as having no clean draw (census_x run's own line). Only the
    lines whose text contains the JSON string "no clean draw" are parsed: a checked draw's line, which holds its
    census result, is passed over unparsed. census_x writes the status as those words (json.dumps escapes none of
    them), so the outcome is that of parsing every line."""
    for ln in json_lines(os.path.join(run["given"], "timing.jsonl"), only=NO_CLEAN_TEXT):
        if isinstance(ln, dict) and ln.get("cell") == CELL and ln.get("k") == k and ln.get("status") == "no clean draw":
            return True
    return False


def read_sums(path) -> dict:
    out = {}
    with open(path, encoding="ascii") as fh:
        for ln in fh:
            if not ln.strip():
                continue
            m = SUMS_LINE.fullmatch(ln.rstrip("\n"))
            if not m or m.group(2) in out:
                mismatch(f"{path}: not a SHA256SUMS file (line {ln.strip()[:80]!r})")
            out[m.group(2)] = m.group(1)
    return out


def files_under(folder, rel) -> list:
    """The files under ``folder`` as paths relative to its parent (``rel``/...), forward slashes; a link refuses."""
    out = []
    for root, dirs, names in os.walk(folder):
        for n in dirs + names:
            if RK.is_link(os.path.join(root, n)):
                mismatch(f"{os.path.join(root, n)} is a link or junction")
        for n in names:
            out.append(rel + "/" + os.path.relpath(os.path.join(root, n), folder).replace(os.sep, "/"))
    return sorted(out)


def check_draw(run, k) -> dict:
    """The census draw of k in one run: its folder, attempt, hashes (against its SHA256SUMS) and pairing line."""
    kd = os.path.join(run["given"], CELL_DIR, f"k{k:05d}")
    ads = [x for x in sorted(os.listdir(kd)) if A_DIR.fullmatch(x)]
    if len(ads) != 1:
        mismatch(f"{RK.norm(kd)}: {len(ads)} attempt folders (one first clean attempt expected)")
    att = int(A_DIR.fullmatch(ads[0]).group(1))
    d = os.path.join(kd, ads[0])
    for x in (kd, d, os.path.join(d, "task.pkl"), os.path.join(d, "r1")):
        if RK.is_link(x):
            mismatch(f"{RK.norm(x)} is a link or junction")
    if not os.path.isfile(os.path.join(d, "census.json")):
        mismatch(f"{RK.norm(d)}: no census.json (the draw's checks did not finish)")
    if not all(os.path.isfile(os.path.join(d, x)) for x in ("task.pkl", "SHA256SUMS")) or not os.path.isdir(
            os.path.join(d, "r1")):
        mismatch(f"{RK.norm(d)}: no task.pkl, SHA256SUMS or r1/")
    sums = read_sums(os.path.join(d, "SHA256SUMS"))
    r1 = files_under(os.path.join(d, "r1"), "r1")
    listed = sorted(x for x in sums if x.startswith("r1/"))
    if "task.pkl" not in sums or r1 != listed:
        mismatch(f"{RK.norm(d)}: its files are not the ones its SHA256SUMS lists (task.pkl and r1/)")
    files = ["task.pkl"] + r1
    for rel in files:
        got = RK.sha256_file(os.path.join(d, *rel.split("/")))
        if got != sums[rel]:
            mismatch(f"{RK.norm(d)}/{rel}: SHA-256 {got}, its SHA256SUMS says {sums[rel]}")
    p = run["pairing"].get(k)
    if p is None:
        mismatch(f"{run['path']}: no pairing line of census k {k}")
    want = dict(status="ok", attempt=att, task_id=ES.task_id(k))
    got = {x: p.get(x) for x in want}
    if got != want or not str(p.get("version") or "").startswith(CENSUS_VERSION[run["version"]]):
        mismatch(f"{run['path']}: the pairing line of census k {k} names {got} at {p.get('version')}, not the "
                 f"folder's {want} at {CENSUS_VERSION[run['version']]}")
    r1_sums = "".join(f"{sums[x]}  {x}\n" for x in r1)
    return dict(folder=d, attempt=att, sums={x: sums[x] for x in files}, task_sha256=sums["task.pkl"],
                r1_sha256=RK.sha_bytes(r1_sums.encode("ascii")), n_r1=len(r1),
                plant={x: p.get(x) for x in ("archetype", "control", "drive")})


# --------------------------------------------------------------------------------------------------- the plan


def plan_run(a, st) -> dict:
    """Every refusal and every check of a source draw, before anything is written."""
    sub_raw = read_digest(a.subsample, a.subsample_sha256, "--subsample")
    kl_sub = RK.load_klist(a.subsample, "E3-sub", a.subsample_sha256, st)
    sub_obj = json.loads(sub_raw)
    sub = list(kl_sub["ks"])
    scope_raw = read_digest(a.scope, a.scope_sha256, "--scope")
    scope = load_scope(scope_raw)
    types = {k: scope_type(scope, k, "subsample") for k in sub}
    reps, rep_raw = [], None
    if a.replacements:
        rep_raw = read_digest(a.replacements, a.replacements_sha256, "--replacements")
        reps = load_replacements(rep_raw, set(sub), scope, types, st)
    wanted = [dict(k=k, version=v, list="sub", role="sub", pos=i + 1, replaces=None)
              for i, k in enumerate(sub) for v in H.VERSIONS]
    wanted += [dict(k=k, version=v, list="ext", role="replacement", pos=None, replaces=k0)
               for k, k0 in reps for v in REPLACEMENT_VERSIONS]
    runs = []
    for v, path in a.runs:
        runs.append(read_census_run(v, path, {w["k"] for w in wanted if w["version"] == v}))
    root = RK.run_root(AREA, a.run, st)
    RK.check_under(root, RK.area_root(AREA, st), depth=1)
    if os.path.lexists(root):
        refuse(f"--run {a.run}: {root} exists; a manifest run is written once (give a new --run)")
    draws, missing = [], []
    for w in wanted:
        k, v = w["k"], w["version"]
        holders = [r for r in runs if r["version"] == v and os.path.isdir(os.path.join(r["given"], CELL_DIR,
                                                                                       f"k{k:05d}"))]
        if len(holders) > 1:
            refuse(f"census k {k} at {v} is in {len(holders)} of the census runs given: give each draw in one run")
        if not holders:
            if any(no_clean_draw(r, k) for r in runs if r["version"] == v):
                missing.append(dict(w, why="no clean draw (the census run's timing.jsonl)"))
                continue
            refuse(f"census k {k} at {v}: no draw folder and no 'no clean draw' line in the census runs given (a "
                   "run missing, or not finished?)")
        run = holders[0]
        src = check_draw(run, k)
        sp = scope[k]
        if src["plant"]["archetype"] != sp["archetype"]:
            mismatch(f"census k {k} at {v}: the draw is a {src['plant']['archetype']}, its scope line a "
                     f"{sp['archetype']} (the archetype is the template's)")
        same = src["plant"] == {x: sp[x] for x in ("archetype", "control", "drive")} and (
            v != "head" or src["attempt"] == sp["attempt"])
        _, out = RK.job_dir(AREA, a.run, f"k{k:05d}.{v}", st)
        draws.append(dict(w, src=src, run=run, out=out, type=types[k], plant_as_scope=same))
    ext = ext_bytes(sub_obj, kl_sub["sha256"], RK.sha_bytes(rep_raw), reps) if reps else None
    return dict(root=root, sub=sub, kl_sub=kl_sub, scope=scope, scope_sha256=RK.sha_bytes(scope_raw),
                scope_is_subsample_scope=RK.sha_bytes(scope_raw) == sub_obj.get("scope_sha256"), reps=reps,
                rep_sha256=RK.sha_bytes(rep_raw) if rep_raw is not None else None, runs=runs, draws=draws,
                missing=missing, ext=ext)


# -------------------------------------------------------------------------------------------------- the write


def copy_draw(d) -> None:
    """task.pkl and r1/ into the draw's folder (written as ``<folder>.partial``, hashed again, then renamed)."""
    src, out = d["src"], d["out"]
    tmp = out + ".partial"
    os.makedirs(tmp)
    shutil.copyfile(os.path.join(src["folder"], "task.pkl"), os.path.join(tmp, "task.pkl"))
    shutil.copytree(os.path.join(src["folder"], "r1"), os.path.join(tmp, "r1"), copy_function=shutil.copyfile)
    for rel, want in src["sums"].items():
        got = RK.sha256_file(os.path.join(tmp, *rel.split("/")))
        if got != want:
            mismatch(f"the copy {RK.norm(tmp)}/{rel} has SHA-256 {got}, not {want}")
    if files_under(os.path.join(tmp, "r1"), "r1") != sorted(x for x in src["sums"] if x != "task.pkl"):
        mismatch(f"the copy {RK.norm(tmp)}/r1 holds other files than its source")
    with open(os.path.join(tmp, "SHA256SUMS"), "w", encoding="ascii", newline="\n") as fh:
        fh.write("".join(f"{src['sums'][x]}  {x}\n" for x in sorted(src["sums"])))
    with open(os.path.join(tmp, DRAW_NAME), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(dict(k=d["k"], version=d["version"], list=d["list"], role=d["role"], pos=d["pos"],
                       replaces=d["replaces"], source=RK.norm(src["folder"]), census_run=d["run"]["path"],
                       attempt=src["attempt"], task_id=ES.task_id(d["k"]), task_sha256=src["task_sha256"],
                       r1_sha256=src["r1_sha256"], draw_plant=src["plant"], type=d["type"],
                       plant_as_scope=d["plant_as_scope"], written_by="research/e3_manifest.py"), fh, indent=1)
    os.rename(tmp, out)


def entry(d, scope) -> dict:
    sp = scope[d["k"]]
    return dict(k=d["k"], version=d["version"], list=d["list"], role=d["role"], draw=d["out"],
                task_sha256=d["src"]["task_sha256"], archetype=sp["archetype"], control=sp["control"],
                drive=sp["drive"], type=d["type"], pos=d["pos"], replaces=d["replaces"], attempt=d["src"]["attempt"],
                scope_attempt=sp["attempt"], draw_plant=d["src"]["plant"], plant_as_scope=d["plant_as_scope"],
                r1_sha256=d["src"]["r1_sha256"], source=RK.norm(d["src"]["folder"]))


class _Reader:
    """The jobs builder's own manifest reader (h3b_stage1.Ctx._manifest) on the lists this run verified."""

    exports = {v: v for v in H.VERSIONS}
    _manifest = H.Ctx._manifest

    def __init__(self, klists):
        self.klists, self.inputs = klists, {}


def write_run(plan, a, argv, st) -> int:
    root = plan["root"]
    errs = RK.wrapper_identity_errors(REPO, OWN_FILES) if not st["test"] else []
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return RK.EXIT_HASH
    os.makedirs(root)
    rr = RK.RunRecord(os.path.join(root, RECORD_NAME))
    inputs = [a.subsample, a.scope] + ([a.replacements] if a.replacements else [])
    rr.start(tool="e3_manifest", argv=list(argv), test=st["test"], census_e3=list(st["census"]["E3"]), run_root=root,
             subsample=dict(path=plan["kl_sub"]["path"], sha256=plan["kl_sub"]["sha256"], n=plan["kl_sub"]["n"]),
             scope=dict(sha256=plan["scope_sha256"], is_subsample_scope=plan["scope_is_subsample_scope"]),
             replacements=None if not plan["reps"] else dict(sha256=plan["rep_sha256"], n=len(plan["reps"])),
             census_runs=[{x: r[x] for x in ("version", "path", "commit", "record_sha256", "census_x_sha256")}
                          for r in plan["runs"]],
             inputs=RK.inputs_sha256(inputs), wanted=len(plan["draws"]) + len(plan["missing"]),
             tool_files={f: RK.sha256_file(os.path.join(REPO, f)) for f in OWN_FILES}, git=RK.git_state(REPO))
    end = {}
    try:
        klists = {"sub": plan["kl_sub"]}
        ext_ref = None
        if plan["ext"] is not None:
            ext_path = os.path.join(root, EXT_NAME)
            with open(ext_path, "xb") as fh:
                fh.write(plan["ext"])
            RK.check_under(ext_path, root, depth=1)
            ext_ref = dict(path=ext_path.replace("\\", "/"), sha256=RK.sha_bytes(plan["ext"]))
            klists["ext"] = RK.load_klist(ext_path, "E3-sub", ext_ref["sha256"], st)
            for k, _ in plan["reps"]:
                RK.check_k(k, klists["ext"])
            end["subsample_ext"] = ext_ref
        for d in plan["draws"]:
            copy_draw(d)
            end["copied"] = end.get("copied", 0) + 1
        man = dict(schema=H.MANIFEST_SCHEMA, written_by="research/e3_manifest.py", time_utc=RK.utc(), run_root=root,
                   subsample=dict(path=plan["kl_sub"]["path"], sha256=plan["kl_sub"]["sha256"]),
                   subsample_ext=ext_ref,
                   scope=dict(path=RK.norm(a.scope), sha256=plan["scope_sha256"],
                              is_subsample_scope=plan["scope_is_subsample_scope"]),
                   replacements=None if not plan["reps"] else dict(path=RK.norm(a.replacements),
                                                                   sha256=plan["rep_sha256"]),
                   census_runs=[{x: r[x] for x in ("version", "path", "commit", "record_sha256", "census_x_sha256")}
                                for r in plan["runs"]],
                   draws=[entry(d, plan["scope"]) for d in plan["draws"]],
                   missing=[{x: m[x] for x in ("k", "version", "list", "role", "pos", "replaces", "why")}
                            for m in plan["missing"]])
        mpath = os.path.join(root, MANIFEST_NAME)
        raw = (json.dumps(man, indent=1, ensure_ascii=True) + "\n").encode("ascii")
        with open(mpath, "xb") as fh:
            fh.write(raw)
        back = _Reader(klists)._manifest(mpath)
        if [(e["k"], e["version"]) for e in back] != [(d["k"], d["version"]) for d in plan["draws"]]:
            mismatch("the jobs builder reads another list of draws from the manifest")
        end.update(manifest=dict(path=mpath.replace("\\", "/"), sha256=RK.sha_bytes(raw)), draws=len(back),
                   missing=len(plan["missing"]))
    except RK.HashMismatch as e:
        rr.end(exit=RK.EXIT_HASH, outcome=f"hash mismatch: {e}", **end)
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    except RK.Refused as e:
        rr.end(exit=RK.EXIT_REFUSED, outcome=f"refused: {e}", **end)
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except BaseException as e:
        rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}: {e}", **end)
        raise
    rr.end(exit=RK.EXIT_OK, outcome="manifest written", **end)
    n = {(r, v): sum(1 for d in plan["draws"] if d["role"] == r and d["version"] == v)
         for r in ("sub", "replacement") for v in H.VERSIONS}
    print(f"e3_manifest: {len(plan['draws'])} draws copied and listed (subsample: {n[('sub', 'head')]} at HEAD, "
          f"{n[('sub', '0bc65c2')]} at 0bc65c2; replacements: {n[('replacement', 'head')]} at HEAD); "
          f"{len(plan['missing'])} pairs with no clean draw", flush=True)
    print(f"manifest {end['manifest']['path']} SHA-256 {end['manifest']['sha256']}", flush=True)
    print("stage-1 config: " + json.dumps({"e3_draws": mpath.replace("\\", "/"), "subsample_ext": end.get(
        "subsample_ext")}), flush=True)
    return RK.EXIT_OK


def main(argv=None, _test=None) -> int:
    """``_test`` (tests only; never on a command line): reported_k's test switch, dict(block=[lo, hi] inside
    14000-14999, data_root=<a folder outside D:/worldparts-data>)."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    st = RK.settings(_test)  # a test switch outside its limits raises here, before anything else
    try:
        a = parse(argv)
        plan = plan_run(a, st)
    except SystemExit as e:  # argparse: a refusal (2), or --help (0)
        return RK.EXIT_REFUSED if e.code else 0
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    return write_run(plan, a, argv, st)


if __name__ == "__main__":
    sys.exit(main())
