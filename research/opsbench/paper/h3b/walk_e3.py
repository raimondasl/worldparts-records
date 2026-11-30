"""H3b E3: the walk of H3a amendment 2 (items 2.1-2.7; PREREG-H3B 3.7 and 7.5): the replacement of each dropped
subsample k, from the plant fields that the H3a run operator hands over. Plant fields only: no census result.

Standard library only. No network, no process. H3a's ``../h3a/klists.py`` is loaded by path after its SHA-256 equals
the pin (as in klists_h3b.py), and the E3 manifest writer (opsbench ``research/e3_manifest.py`` at 1bb1760, with the
five files it loads) is imported by path from its detached checkout, after the SHA-256 of each of the six files
equals its pin (amendment 2, item 1.1). The walk reimplements none of their rules: ``subsample_record``,
``file_bytes`` and ``supported`` are klists.py's; ``plant_type``, ``TYPES`` and ``KEPT`` are e4_scope.py's;
``ext_bytes``, ``read_digest``, ``load_scope``, ``scope_type``, ``load_replacements``, ``load_klist`` and
``check_k`` are the writer's.

Subcommands:

    run        --kept TYPE --kept TYPE --out DIR [--handoff DIR] [--writer DIR]
               [--order NAME --order-sha256 HEX] [--scope0 NAME --scope0-sha256 HEX]
               [--subsample NAME --subsample-sha256 HEX] [--scope-latest NAME --scope-latest-sha256 HEX]
               [--klists-sha256 HEX --klists-digest HEX --round R]
               2.1-2.6 and the pre-checks of 2.7; writes REPLACEMENTS-E3.json, SUBSAMPLE-EXT.json (not when n = 0),
               WALK-E3.json and WALK-E3.md into --out, a new folder
    preflight  the same inputs, no --out: the hashes, the input files' structure, 2.1, 2.2 and the drops of 2.3 (n
               and the drops by type); nothing written. With --walk (the owner decides whether to use it before
               TODO-8) also 2.4 and the 2.7 pre-checks in memory: counts only (taken of n, skips by reason, the
               positions walked), the same stops as run
    selftest   --tmp DIR
               synthetic fixtures only (made here with H3a's own derivation, scope-extract and subsample_record from
               a fake beacon), run through main(); one PASS or FAIL line a check, and a total

Every input is a file NAME in --handoff (default: the hand-over folder), checked against its SHA-256 (default: the
pinned value below) before it is parsed. A different latest scope file (a later batch, or a -b file; amendment 2,
2.5 and 2.8) is given by --scope-latest and --scope-latest-sha256. --kept has no default: the kept types as the
precondition's final check (TODO-8) leaves them; they must equal ``KEPT`` of e4_scope.py at 1bb1760, or the walk stops
(2.1). KLISTS-H3A.json is not available to H3b: only its SHA-256, digest and round (PREREG-H3B 3.1), which the order
file's ``klists_digest`` and ``round`` must equal. The default SHA-256 of SCOPE-H3A-REPL-b02.jsonl is the hand-over's
value; neither PREREG-H3B nor amendment 2 gives it, and the addendum (2.9) fixes it, so the owner's real-file preflight
confirms it against the hand-over. The walk reads only the latest scope file: the SHA-256 of the earlier
SCOPE-H3A-REPL-b<II>.jsonl that 2.9 lists come from the hand-over, not from this script.

--handoff, --writer and --out are absolute paths that start with a drive letter and ":/" (no device prefix such as
//?/ or //./, and no UNC form), with no "~" in a component (no 8.3 short name) and no component that ends in a space
or a dot, and no component of them that exists may be a reparse point (junction or symbolic link; os.lstat, which
does not follow it). Under D:/worldparts-data, --handoff may only be the hand-over folder; --writer and --out may not
lie there.

The rules, in the order run applies them:
* 2.1  the four inputs' SHA-256; the six writer files' SHA-256, then the import, then the six SHA-256 again (a file
  swapped and swapped back between the two checks would not be seen; the checkout is a dedicated detached worktree);
  a research/__pycache__ in the writer checkout is refused (exit 3) before the import and after it, since the loader
  would run a stale .pyc whose stored mtime and size match instead of the hashed source; the kept types equal KEPT.
  The writer is identified by the six files' SHA-256, pinned for 1bb1760; the script starts no process, so the
  checkout's HEAD and clean status are checked outside it, before and after the run (git -C <writer> rev-parse HEAD;
  git -C <writer> status --porcelain --ignored prints nothing).
* the input files' structure: the order is 1,000 distinct k, a permutation of H3a's E3-sub frame, with the handed-over
  digest and round; each scope file is scope-extract lines (keys exactly klists.SCOPE_KEYS, sorted by k), every line in
  cell F3/G-ind; SCOPE-H3A.jsonl holds the order's first 60 k; the latest scope file holds the order's first 60 x
  (its batches) k, as its name says, and every line of SCOPE-H3A.jsonl verbatim.
  Checks beyond amendment 2 (scope-extract's output always passes them; the owner's real-file preflight confirms the
  real files do): every line of both scope files, not only the lines the walk reads, is in cell F3/G-ind and has a
  string status and an integer k; the order's round is a JSON integer (a string "33231412" stops); the keys of the
  order file are exactly its five.
* 2.2  klists.subsample_record on the order and SCOPE-H3A.jsonl with the handed-over SHA-256, digest and round; its
  file_bytes must hash to --subsample-sha256 (and so equal SUBSAMPLE-H3A.json). It gives the 23 subsample k and the
  position of the last of them.
* 2.3  a subsample k whose type (plant_type on its SCOPE-H3A.jsonl plant fields) is not kept is a drop; drop 1..n in
  subsample order.
* 2.4  from the position after the last subsample k, one k at a time, with the latest scope file's plant fields:
  status "no clean draw", unsupported (klists.supported false, or plant_type gives none of the five types) or a type
  not kept: skipped and listed with the reason; status ok and a kept type: taken, the i-th replacing drop i; any other
  status: stop. Stop when n are taken. If the latest scope file ends first, stop: the walk never ends with fewer than
  n (more scope batches are needed). Two stops the writer forces, beyond 2.4: a k that would be taken (status ok,
  supported, a kept type) whose drive is not one true/false per unit (the writer's scope_type would refuse it); and
  plant fields that H3a's supported() or e4_scope's plant_type cannot read at all (they raise). A skipped k is
  skipped whatever form its drive has.
* 2.6  REPLACEMENTS-E3.json (klists.file_bytes of {"replacements": [{"k": K, "replaces": K0}, ...]}, in the order
  taken) and SUBSAMPLE-EXT.json (the writer's ext_bytes); then the writer's own checks on them, as its second run's
  plan makes them: load_klist on SUBSAMPLE-H3A.json (block E3-sub) and on SUBSAMPLE-EXT.json, check_k for each
  replacement k, and load_scope, scope_type and load_replacements on the latest scope file. None may refuse.
* 2.7  the run operator's k checks, made here first: each replacement k is in the order after the last subsample k,
  not in the subsample, of k mod 8 in {0, 2, 3, 6}; the "replaces" values are distinct, subsample k, in subsample
  order; each replacement has status ok in the latest scope file and klists.supported true; SUBSAMPLE-EXT.json's
  "sub" is the replacement k in order. Which replacement k are outside the X sample is not computed: that needs the
  e3_x lists of KLISTS-H3A.json, which H3b does not have (the run operator's check 5).
* n = 0: no files of 2.6; WALK-E3.json and WALK-E3.md hold the table and the kept types only; the 2.7 pre-checks are
  recorded as not applicable.

Output. All files are written as ``<name>.partial`` in --out and renamed only when every check has passed; on a stop
the files written and --out itself are removed. WALK-E3.json (the full table, machine-readable: inputs and their
SHA-256, kept types, n, the subsample with types, every k walked with its outcome, the SHA-256 of each other output)
and WALK-E3.md (the same table for the addendum, 2.9) name files by name only, never a local path, and hold no time:
two runs on the same inputs give the same bytes. The census k are in the files only. The console gets counts, positions
in the order, SHA-256 values, type names and "no k printed"; a stop message may also name plant fields (a status, a
cell, an archetype, a control, a drive), which are not k and not outcomes. In every stop or crash message, each
64-hex token is kept and then every remaining run of digits (bounded by non-digits, whatever letter is next to it)
whose value is 1000-4999, or that has five digits, is replaced by <k>. Output is written with backslashreplace, so a
non-ASCII value in a stop message cannot crash the cp1252 console.

Exit 0, done; 2, a stop by rule (the reason is printed); 3, a hash mismatch (an input, a writer file, a writer
__pycache__, the handed-over klists digest or round); 1, a crash. An audit hook, armed for run and preflight, is an
allowlist: it lets an open, listing or file operation through only under --handoff, the six writer files (and the
loader's lookups in their research/__pycache__), klists.py, this file, Python's own prefixes and the venv, and --out;
it refuses everything else, and always under D:/worldparts-data outside the hand-over folder and the venv, under the
two H3a worktrees, in a codex-home or secrets folder, under .claude/projects, and any RUN-OPERATOR-H3A.md or
H3A-RUNLOG* file; it refuses any process, socket, ctypes, _winapi or sqlite3 event. Its counts are printed. A stat
raises no audit event and cannot be refused; the script makes none under D:/worldparts-data outside the hand-over
folder (the lstat of the path checks reaches --handoff's own components only).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import stat
import sys
import tempfile
import types

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))

# ============================================================================================ pins (amendment 2)
# H3a's klists.py, as klists_h3b.py pins it (FREEZE-H3A.sha256, freeze commit 57c1547)
H3A_KLISTS = os.path.normpath(os.path.join(HERE, os.pardir, "h3a", "klists.py"))
H3A_KLISTS_SHA256 = "7ca044a68494c11eb1ea990a75eac2900fccaf0cb723067e242d699198cdc7fc"

DATA_ROOT = "D:/worldparts-data"
HANDOFF = "D:/worldparts-data/h3b-handoff/from-operator"  # PREREG-H3B 3.1 (OWNER-32)
VENV = "D:/worldparts-data/mutation/venv-branch"
# the hand-over files (amendment 2, 2.1 and 2.5; PREREG-H3B 3.1 and 3.7): option -> (default name, its SHA-256)
INPUTS = {
    "order": ("E3-SUB-ORDER-H3A.json", "55b0ef08798cf11cc141487e8c0cef28649e10d3b4ba6bfff3cbaed2aeff3378"),
    "scope0": ("SCOPE-H3A.jsonl", "8a0daa75b06114ac0b92361312239112c64ffcdaf92144703856ddbb47e2e826"),
    "subsample": ("SUBSAMPLE-H3A.json", "ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549"),
    "scope_latest": ("SCOPE-H3A-REPL-b02.jsonl", "59c7bea9a583538f0d30b59250c6f77eb049e958d34ef521468c895cc26dc382"),
}
# KLISTS-H3A.json, not available to H3b: its SHA-256, digest and round as handed over (PREREG-H3B 3.1)
KLISTS_SHA256 = "d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9"
KLISTS_DIGEST = "83adf7f2ac0e3b16bb11f81906bb6ed553343ec427e62f70a67d8d71d1eee702"
ROUND = 33231412
# the E3 manifest writer (amendment 2, 1.1): a detached opsbench worktree at this commit, and its six files
WRITER = "C:/Users/raimo/world-model/_work/opsbench-e3w"
WRITER_COMMIT = "1bb176001bf9e60e5f2db71d75df3e01bd68b77b"
WRITER_FILES = {
    "research/e3_manifest.py": "73623c048b5dc4523b94a468d64ffb053da9119dd80df4a6650562bf2b5bd85f",
    "research/h3b_stage1.py": "a3c10f22a3161d9e97b8318437ec1ea9aa066e9a302d6edb395ce88eb8a0771f",
    "research/e4_scope.py": "ce67a5d5cf7209b58691492e0e95eecebb3a597fbe33351a51fd5e2ab4d2160c",
    "research/reported_k.py": "5cce062b3368f482ee2078be82312054b744e054544bc2fb6d8b557526bd0ba2",
    "research/e2_census.py": "ed00c8283c2416006b63bddb5a1d483ed09f220256dba9e7021e791b16376b75",
    "research/e2_reported.py": "47fce11451995ba424b6a677ab825debb77bbf4e6eb25be443221b188d82c8de",
}
# OD29's kept types (amendment 2, 2.1; PREREG-H3B 6.6), fixed in the writer as KEPT of e4_scope.py
KEPT_2_1 = ("station, every pump on a drive", "DOL train, valve_flow")
ORDER_KEYS = ("e3_sub_order", "frame", "klists_digest", "round", "source")
ORDER_N = 1000
SCOPE0_NAME = re.compile(r"SCOPE-H3A\.jsonl")
LATEST_NAME = re.compile(r"SCOPE-H3A-REPL-b(\d{2})(?:-b)?\.jsonl")  # batches 00 to II (2.5), or its -b file (2.8)
OUT_NAMES = dict(rep="REPLACEMENTS-E3.json", ext="SUBSAMPLE-EXT.json", json="WALK-E3.json", md="WALK-E3.md")
SKIP_REASONS = ("no clean draw", "unsupported", "type not kept")
SCHEMA = "h3b-walk-e3/1"
# never opened by this script (the audit hook refuses them as it refuses D:/worldparts-data outside the hand-over)
FORBIDDEN = ("C:/Users/raimo/world-model/_work/h3a-run", "C:/Users/raimo/world-model/_work/opsbench-h3a")
EXIT_OK, EXIT_CRASH, EXIT_STOP, EXIT_HASH = 0, 1, 2, 3


class Stop(ValueError):
    """A stop by rule (exit 2): the owner is told."""


class HashMismatch(ValueError):
    """A file or digest that is not the one pinned or given (exit 3)."""


class AuditRefused(RuntimeError):
    """The audit hook refused an operation (exit 2)."""


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_h3a(path: str = H3A_KLISTS, want: str = H3A_KLISTS_SHA256) -> types.ModuleType:
    """klists.py as a module, from the very bytes whose SHA-256 was checked (klists_h3b.py's load_h3a)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    got = hashlib.sha256(raw).hexdigest()
    if got != want:
        raise ValueError(f"{path}: SHA-256 {got} is not the pinned H3a value {want}; nothing is derived")
    mod = types.ModuleType("h3a_klists")
    mod.__file__ = path
    exec(compile(raw, path, "exec"), mod.__dict__)
    return mod


K = load_h3a()


def norm(p) -> str:
    return os.path.normcase(os.path.abspath(os.fsdecode(p))).replace("\\", "/").rstrip("/")


def under(p: str, root: str) -> bool:
    """Whether the normalised path p is root or lies below it."""
    r = norm(root)
    return p == r or p.startswith(r + "/")


HEX64 = re.compile(r"(?<![0-9a-fA-F])([0-9a-fA-F]{64})(?![0-9a-fA-F])")  # a SHA-256, kept as it is
NUM = re.compile(r"(?<![0-9])[0-9]+(?![0-9])")  # a run of digits, whatever is next to it


def _k_like(s: str) -> bool:
    """Whether a run of digits could be a census k: its value 1000-4999 (leading zeros too), or five digits."""
    return len(s) == 5 or (len(s) <= 12 and 1000 <= int(s) <= 4999)


def digit_runs(text: str) -> list:
    """The runs of digits of a text outside its 64-hex tokens."""
    parts = HEX64.split(str(text))
    return [m for i, p in enumerate(parts) if i % 2 == 0 for m in NUM.findall(p)]


def redact(msg) -> str:
    """A message with each 64-hex token kept and then every run of digits that could be a census k replaced by <k>."""
    parts = HEX64.split(str(msg))
    return "".join(p if i % 2 else NUM.sub(lambda m: "<k>" if _k_like(m.group()) else m.group(), p)
                   for i, p in enumerate(parts))


# ================================================================================================== the paths


def path_form(p, what: str) -> str:
    """An absolute path with a drive letter and ':/' (forward slashes, no trailing slash); refused otherwise: a device
    prefix (//?/, //./), a UNC path, a relative path, a '~' in a component (an 8.3 short name), or a component that
    ends in a space or a dot (Windows drops them, so the text would not be the folder opened)."""
    s = os.fsdecode(p).replace("\\", "/")
    if not re.match(r"[A-Za-z]:/", s):
        raise Stop(f"{what}: an absolute path that starts with a drive letter and ':/' (no //?/, //./ or UNC form)")
    parts = s[3:].rstrip("/").split("/") if s[3:].rstrip("/") else []
    for c in parts:
        if not c or "~" in c or c.endswith((" ", ".")):
            raise Stop(f"{what}: a path component that is empty, holds '~' (an 8.3 short name), or ends in a space or "
                       "a dot")
    return os.path.abspath(s).replace("\\", "/").rstrip("/")


def no_reparse(p: str, what: str):
    """No component of p that exists is a reparse point (a junction or a symbolic link): os.lstat does not follow it."""
    parts = p.split("/")
    cur = parts[0]
    for c in parts[1:]:
        cur = cur + "/" + c
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            return
        except OSError as e:
            raise Stop(f"{what}: a component cannot be checked ({e.__class__.__name__})") from None
        if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise Stop(f"{what}: a component is a junction or a symbolic link")


def check_paths(a):
    """--handoff, --writer and --out: their form, the D:/worldparts-data rules, then no reparse point (2.1's inputs
    are read only from where the text says)."""
    a.handoff = path_form(a.handoff, "--handoff")
    a.writer = path_form(a.writer, "--writer")
    if under(norm(a.handoff), DATA_ROOT) and norm(a.handoff) != norm(HANDOFF):
        raise Stop("--handoff: under D:/worldparts-data only the hand-over folder")
    if under(norm(a.writer), DATA_ROOT):
        raise Stop("--writer: a checkout outside D:/worldparts-data")
    roots = [("--handoff", a.handoff), ("--writer", a.writer)]
    if getattr(a, "out", None) is not None:
        a.out = path_form(a.out, "--out")
        if under(norm(a.out), DATA_ROOT):
            raise Stop("--out: a folder outside D:/worldparts-data")
        roots.append(("--out", a.out))
    for what, p in roots:
        no_reparse(p, what)


# ================================================================================================ the audit hook
_PROC_EVENTS = {"subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.forkpty",
                "os.startfile", "os.kill", "urllib.Request", "http.client.connect", "ftplib.connect",
                "smtplib.connect", "webbrowser.open"}
_PROC_PREFIXES = ("socket.", "ctypes.", "_winapi.", "sqlite3.")
_PATH_EVENTS = {"open": 1, "os.listdir": 1, "os.scandir": 1, "os.mkdir": 1, "os.rmdir": 1, "os.remove": 1,
                "os.rename": 2, "os.chmod": 1, "os.truncate": 1, "os.symlink": 2, "os.link": 2, "os.utime": 1,
                "os.chdir": 1, "shutil.rmtree": 1, "shutil.copyfile": 2, "glob.glob": 1, "os.walk": 1}
_DENY_NAME = re.compile(r"(?:^|/)(?:run-operator-h3a\.md|h3a-runlog[^/]*)$", re.IGNORECASE)
_DENY_PART = ("codex-home", "secrets")
_AUDIT = dict(armed=False, allow_d=(), roots=(), files=(), opened=[], events={}, refused=0, hooked=False)


def _under_n(q: str, r: str) -> bool:
    return q == r or q.startswith(r + "/")


def denied(q: str) -> bool:
    """Never opened, whatever the allowlist says: the two H3a worktrees, transcripts, codex-home and secrets folders,
    the H3a operator brief and run logs."""
    return (any(_under_n(q, norm(x)) for x in FORBIDDEN) or "/.claude/projects/" in q + "/"
            or any(c in _DENY_PART for c in q.split("/")) or _DENY_NAME.search(q) is not None)


def allowed(q: str) -> bool:
    s = _AUDIT
    if under(q, DATA_ROOT) and not any(_under_n(q, x) for x in s["allow_d"]):
        return False
    return q in s["files"] or any(_under_n(q, r) for r in s["roots"])


def _hook(event, args):
    s = _AUDIT
    if not s["armed"]:
        return
    if event in _PROC_EVENTS or event.startswith(_PROC_PREFIXES):
        s["events"][event] = s["events"].get(event, 0) + 1
        s["refused"] += 1
        raise AuditRefused(f"audit hook: {event} refused (no process, network, ctypes, _winapi or sqlite3 in the walk)")
    n = _PATH_EVENTS.get(event)
    if not n:
        return
    for p in args[:n]:
        if p is None or isinstance(p, int):
            continue
        try:
            q = norm(p)
        except (TypeError, ValueError):
            continue
        if denied(q) or not allowed(q):
            s["refused"] += 1
            raise AuditRefused(f"audit hook: {event} refused on a path outside the walk's allowlist (--handoff, the "
                               "writer's six files, klists.py, Python's own prefixes and the venv, --out)")
        if event == "open":
            s["opened"].append(q)


def arm(handoff: str, writer: str, out=None):
    """Arm the hook (installed once a process; hooks cannot be removed) with the walk's allowlist. D:/worldparts-data
    is open only in the pinned hand-over folder, when --handoff is that folder, and the venv."""
    if not _AUDIT["hooked"]:
        sys.addaudithook(_hook)
        _AUDIT["hooked"] = True
    allow_d = [VENV] + ([HANDOFF] if norm(handoff) == norm(HANDOFF) else [])
    roots = {sys.base_prefix, sys.prefix, sys.exec_prefix, sys.base_exec_prefix, VENV, handoff,
             os.path.join(writer, "research", "__pycache__")} | ({out} if out else set())
    files = [os.path.join(writer, *rel.split("/")) for rel in WRITER_FILES] + [H3A_KLISTS, os.path.abspath(__file__)]
    _AUDIT.update(armed=True, allow_d=tuple(norm(x) for x in allow_d), roots=tuple(sorted(norm(r) for r in roots)),
                  files=frozenset(norm(f) for f in files), opened=[], events={}, refused=0)


def disarm() -> dict:
    _AUDIT["armed"] = False
    return dict(opened=list(_AUDIT["opened"]), events=dict(_AUDIT["events"]), refused=_AUDIT["refused"])


def audit_line(counts, a) -> str:
    op = counts["opened"]
    hd = sorted({p.rsplit("/", 1)[1] for p in op if under(p, a.handoff)})
    nh = sum(1 for p in op if under(p, a.handoff))
    wr = sum(1 for p in op if under(p, a.writer))
    out = sum(1 for p in op if getattr(a, "out", None) and under(p, a.out))
    py = sum(1 for p in op if any(under(p, r) for r in (sys.base_prefix, sys.prefix, VENV)))
    own = sum(1 for p in op if p in (norm(H3A_KLISTS), norm(os.path.abspath(__file__))))
    outside = sum(1 for p in op if not (under(p, a.handoff) or under(p, a.writer)
                                        or (getattr(a, "out", None) and under(p, a.out))
                                        or any(under(p, r) for r in (sys.base_prefix, sys.prefix, sys.exec_prefix,
                                                                     sys.base_exec_prefix, VENV))
                                        or p in (norm(H3A_KLISTS), norm(os.path.abspath(__file__)))))
    return (f"audit: opened {len(op)} files: {nh} in --handoff ({', '.join(hd)}), {wr} in the writer checkout, "
            f"{out} in --out, {py} in Python's own prefixes and the venv, {own} of klists.py and this file; "
            f"{outside} outside the allowed roots; refused {counts['refused']}; processes and network events "
            f"{sum(counts['events'].values())}")


# ================================================================================================== the writer


_WRITER_CACHE = {}


def writer_hashes(wdir: str) -> dict:
    out = {}
    for rel in WRITER_FILES:
        try:
            out[rel] = sha_bytes(read_bytes(os.path.join(wdir, *rel.split("/"))))
        except OSError as e:
            out[rel] = f"unreadable ({e.__class__.__name__})"
    return out


def no_writer_pycache(wdir: str):
    """The source loader runs research/__pycache__/*.pyc when its stored mtime and size match the source (-B only
    stops writing them), so a __pycache__ there would let other bytes run than those hashed: refused."""
    if os.path.lexists(os.path.join(wdir, "research", "__pycache__")):
        raise HashMismatch("the writer checkout has a research/__pycache__: a stale .pyc could run instead of the "
                           "hashed source; remove it (the checkout must be clean) and run again")


def load_writer(wdir: str):
    """research/e3_manifest.py, imported by its file path (its five siblings load by path, as its -P invocation
    does): the six files' SHA-256 equal the pins and there is no research/__pycache__; then the import; then both
    checks again. A file swapped and swapped back between the two hash checks would not be seen."""
    bad = {r: g for r, g in writer_hashes(wdir).items() if g != WRITER_FILES[r]}
    if bad:
        raise HashMismatch("writer files not as pinned (amendment 2, 1.1): " + "; ".join(
            f"{r} SHA-256 {g}, pinned {WRITER_FILES[r]}" for r, g in sorted(bad.items())))
    no_writer_pycache(wdir)
    key = norm(wdir)
    if key not in _WRITER_CACHE:
        import importlib.util
        path = os.path.join(wdir, "research", "e3_manifest.py")
        spec = importlib.util.spec_from_file_location("e3_manifest", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["e3_manifest"] = mod
        spec.loader.exec_module(mod)
        if writer_hashes(wdir) != WRITER_FILES:
            raise HashMismatch("a writer file changed during its import")
        no_writer_pycache(wdir)
        _WRITER_CACHE[key] = mod
    return _WRITER_CACHE[key]


def writer_call(fn, *args):
    """A writer function; its refusal (reported_k.Refused) is a stop, its HashMismatch a hash mismatch."""
    M = _WRITER_CACHE[next(iter(_WRITER_CACHE))] if _WRITER_CACHE else None
    try:
        return fn(*args)
    except BaseException as e:
        if M is not None and isinstance(e, M.RK.HashMismatch):
            raise HashMismatch(f"the writer's {fn.__name__}: {redact(e)}") from None
        if M is not None and isinstance(e, M.RK.Refused):
            raise Stop(f"the writer's {fn.__name__} refused: {redact(e)}") from None
        raise


# ================================================================================================ the inputs


def input_path(handoff: str, name: str, what: str) -> str:
    if not name or os.path.basename(name) != name or name in (".", ".."):
        raise Stop(f"--{what}: a file name in --handoff, not a path")
    return os.path.join(handoff, name)


def read_pinned(path: str, want: str, what: str) -> bytes:
    """The file's bytes, after its SHA-256 equals ``want`` (exit 3 otherwise); nothing is parsed before."""
    if not re.fullmatch(r"[0-9a-f]{64}", want or ""):
        raise Stop(f"--{what}-sha256: 64 lowercase hex digits")
    try:
        raw = read_bytes(path)
    except OSError as e:
        raise Stop(f"--{what} {os.path.basename(path)}: unreadable ({e.__class__.__name__})") from None
    got = sha_bytes(raw)
    if got != want:
        raise HashMismatch(f"--{what} {os.path.basename(path)}: SHA-256 {got}, not the given {want}")
    return raw


def parse_order(raw: bytes, digest: str, rnd: int) -> list:
    """E3-SUB-ORDER-H3A.json: the E3-sub order (2.1), with the handed-over digest and round of KLISTS-H3A.json."""
    try:
        obj = json.loads(raw)
    except ValueError:
        raise Stop("the order file is not JSON") from None
    if not isinstance(obj, dict) or sorted(obj) != sorted(ORDER_KEYS):
        raise Stop(f"the order file's keys are not exactly {list(ORDER_KEYS)}")
    order = obj["e3_sub_order"]
    if not isinstance(order, list) or not all(isinstance(k, int) and not isinstance(k, bool) for k in order):
        raise Stop("the order file's e3_sub_order is not a list of integers")
    if len(order) != ORDER_N or len(set(order)) != ORDER_N:
        raise Stop(f"the order holds {len(order)} k ({len(set(order))} distinct), not {ORDER_N} distinct k")
    if sorted(order) != K.sub_frame(*K.E3_BLOCK):
        raise Stop("the order is not a permutation of H3a's E3-sub frame (klists.sub_frame of the E3 block)")
    if obj["klists_digest"] != digest:
        raise HashMismatch(f"the order file's klists_digest {obj['klists_digest']!r} is not the handed-over {digest}")
    if not isinstance(obj["round"], int) or isinstance(obj["round"], bool) or obj["round"] != rnd:
        raise HashMismatch(f"the order file's round {obj['round']!r} is not the handed-over round {rnd} (a JSON "
                           "integer)")
    return order


def parse_scope(raw: bytes, what: str) -> tuple:
    """A scope-extract file: ([(line text, record)], {k: record}); keys exactly klists.SCOPE_KEYS, sorted by k with
    no k twice, a final newline and no empty line."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Stop(f"{what}: not UTF-8 text") from None
    if not text.endswith("\n"):
        raise Stop(f"{what}: no final newline")
    lines, recs, prev = [], {}, None
    for i, ln in enumerate(text[:-1].split("\n")):
        try:
            r = json.loads(ln)
        except ValueError:
            raise Stop(f"{what} line {i + 1}: not JSON") from None
        if not isinstance(r, dict) or sorted(r) != sorted(K.SCOPE_KEYS):
            raise Stop(f"{what} line {i + 1}: its keys are not exactly {sorted(K.SCOPE_KEYS)}")
        k = r["k"]
        if not isinstance(k, int) or isinstance(k, bool) or not isinstance(r["status"], str):
            raise Stop(f"{what} line {i + 1}: k is not an integer, or status not a string")
        if prev is not None and k <= prev:
            raise Stop(f"{what} line {i + 1}: not sorted by k, or a k twice")
        prev = k
        lines.append((ln, r))
        recs[k] = r
    return lines, recs


def latest_batches(name: str) -> int:
    """How many scope batches the latest scope file holds, by its name (2.5): SCOPE-H3A.jsonl 1, -b<II> II + 1."""
    if SCOPE0_NAME.fullmatch(name):
        return 1
    m = LATEST_NAME.fullmatch(name)
    if not m or int(m.group(1)) < 1:
        raise Stop(f"--scope-latest {name}: not SCOPE-H3A.jsonl or SCOPE-H3A-REPL-b<II>[-b].jsonl (II from 01)")
    return int(m.group(1)) + 1


def check_scopes(order: list, s0_lines: list, lt_lines: list, lt_name: str) -> int:
    """The two scope files against the order and each other; the latest file's number of batches."""
    b = K.SCOPE_BATCH_N
    for what, lines in (("SCOPE-H3A.jsonl", s0_lines), ("the latest scope file", lt_lines)):
        for i, (_, r) in enumerate(lines):
            if r["cell"] != K.SUB_CELL:
                raise Stop(f"{what} line {i + 1} is in cell {r['cell']!r}, not {K.SUB_CELL}")
    if len(s0_lines) != b or {r["k"] for _, r in s0_lines} != set(order[:b]):
        raise Stop(f"SCOPE-H3A.jsonl does not hold exactly the order's first {b} k (batch 0)")
    nb = latest_batches(lt_name)
    if len(lt_lines) != b * nb:
        raise Stop(f"the latest scope file has {len(lt_lines)} lines, not {b * nb} ({nb} batches, as its name says)")
    if {r["k"] for _, r in lt_lines} != set(order[:b * nb]):
        raise Stop(f"the latest scope file's k are not the order's first {b * nb} k (not a prefix of the order, "
                   f"{b} a batch)")
    have = {t for t, _ in lt_lines}
    for i, (t, _) in enumerate(s0_lines):
        if t not in have:
            raise Stop(f"line {i + 1} of SCOPE-H3A.jsonl is not in the latest scope file verbatim")
    return nb


def check_kept(kept: list, ES) -> tuple:
    """2.1: the kept types given equal KEPT of e4_scope.py at 1bb1760 (the writer's), or the walk stops."""
    if len(set(kept)) != len(kept):
        raise Stop("--kept: a type given twice")
    unknown = [i + 1 for i, t in enumerate(kept) if t not in ES.TYPES]
    if unknown:
        raise Stop(f"--kept: value(s) {unknown} are none of e4_scope.py's five TYPES")
    if tuple(ES.KEPT) != KEPT_2_1:
        raise Stop("the writer's KEPT is not amendment 2's two types")
    if set(kept) != set(ES.KEPT):
        raise Stop(f"the kept types given ({len(kept)}) are not KEPT of research/e4_scope.py at 1bb1760: the writer's "
                   "second run would refuse; the walk stops and the owner is told (amendment 2, 2.1)")
    return tuple(ES.KEPT)


def rederive_subsample(order, scope0_raw, a) -> tuple:
    """2.2: H3a's subsample_record on the order and SCOPE-H3A.jsonl, with KLISTS-H3A.json's SHA-256, digest and round as
    handed over; its file_bytes must hash to the subsample's SHA-256. (record, last position)."""
    kl = dict(e3_sub_order=order, digest=a.klists_digest, round=a.round)
    try:
        res = K.subsample_record(kl, a.klists_sha256, scope0_raw)
    except (ValueError, KeyError, TypeError) as e:
        raise Stop(f"H3a's subsample_record refused: {redact(e)}") from None
    if res.get("status") != "ok":
        raise Stop(f"the subsample does not re-derive: subsample_record gives status {res.get('status')!r} with "
                   f"{len(res.get('sub') or [])} k")
    got = sha_bytes(K.file_bytes(res))
    if got != a.subsample_sha256:
        raise Stop(f"the subsample does not re-derive: subsample_record's bytes have SHA-256 {got}, not that of "
                   f"SUBSAMPLE-H3A.json {a.subsample_sha256} (amendment 2, 2.2)")
    last = order.index(res["sub"][-1])
    if last != res["scoped_through_index"] or len(res["sub"]) != K.SUB_N:
        raise Stop("the subsample's last k is not where subsample_record stopped reading")
    return res, last


def drops_of(sub, order, scope0, kept, ES) -> tuple:
    """2.3: each subsample k with its type; the drops in subsample order."""
    rows, drops = [], []
    for i, k in enumerate(sub):
        t = ES.plant_type(dict(scope0[k]))
        d = None
        if t not in kept:
            drops.append(k)
            d = len(drops)
        rows.append(dict(i=i + 1, position=order.index(k), k=k, type=t, kept=d is None, drop=d))
    return rows, drops


def walk(order, start, latest, drops, kept, ES) -> tuple:
    """2.4: (the pairs (k, replaces) in the order taken, the rows of every k walked)."""
    n = len(drops)
    pairs, rows = [], []
    pos = start
    while len(pairs) < n:
        if pos >= len(order) or order[pos] not in latest:
            sk = {r: sum(1 for x in rows if x["reason"] == r) for r in SKIP_REASONS}
            raise Stop(f"the latest scope file ends at position {pos - 1} with {len(pairs)} of n = {n} k taken "
                       f"(skipped: {sk}): more scope batches are needed (amendment 2, 2.5); the walk never ends "
                       "with fewer than n")
        k = order[pos]
        rec = latest[k]
        st = rec["status"]
        row = dict(position=pos, k=k, status=st, type=None, outcome="skipped", reason=None, detail=None,
                   replaces=None, drop=None)
        if st == "no clean draw":
            row.update(reason="no clean draw")
        elif st != "ok":
            raise Stop(f"the scope line at position {pos} has status {st!r}, neither ok nor 'no clean draw': the "
                       "walk stops and the owner is told (amendment 2, 2.4; H3a 6.5.4)")
        else:
            try:
                sup = K.supported(rec)
                t = ES.plant_type(dict(rec)) if sup else None
            except (TypeError, ValueError) as e:
                raise Stop(f"the scope line at position {pos}: status ok, but H3a's supported() or e4_scope's "
                           f"plant_type cannot read its plant fields ({e.__class__.__name__}): the walk stops and "
                           "the owner is told (a stop the rule cannot avoid)") from None
            row["type"] = t
            if not sup:
                row.update(reason="unsupported", detail=f"{rec['archetype']}, control {rec['control']}, drive "
                                                         f"{rec['drive']} (klists.supported false)")
            elif t is None:
                row.update(reason="unsupported", detail=f"{rec['archetype']}, control {rec['control']}: none of "
                                                         "the five types")
            elif t not in kept:
                row.update(reason="type not kept")
            elif not isinstance(rec["drive"], list) or not all(isinstance(x, bool) for x in rec["drive"]):
                raise Stop(f"the scope line at position {pos}: status ok and a kept type, but drive is not one "
                           "true/false per unit: the writer's scope_type would refuse this k (a stop the writer "
                           "forces, beyond 2.4)")
            else:
                k0 = drops[len(pairs)]
                pairs.append((k, k0))
                row.update(outcome="taken", replaces=k0, drop=len(pairs))
        rows.append(row)
        pos += 1
    return pairs, rows


def prechecks_27(pairs, order, last, sub, latest, ext_obj) -> dict:
    """The run operator's checks of 2.7 that need no H3b content, made here first."""
    where = {k: i for i, k in enumerate(order)}
    ks, k0s = [k for k, _ in pairs], [k0 for _, k0 in pairs]
    idx = [sub.index(k0) for k0 in k0s if k0 in sub]
    out = dict(in_order_after_last_subsample_k=all(where.get(k, -1) > last for k in ks),
               not_in_subsample=not set(ks) & set(sub),
               k_mod_8_in_0_2_3_6=all(k % K.CELL_N[K.SUB_CELL] in K.SUB_FRAME_J for k in ks),
               replaces_distinct=len(set(k0s)) == len(k0s),
               replaces_in_subsample=all(k0 in sub for k0 in k0s),
               replaces_in_subsample_order=idx == sorted(idx) and len(idx) == len(k0s),
               status_ok_in_latest_scope=all(latest.get(k, {}).get("status") == "ok" for k in ks),
               supported=all(K.supported(latest.get(k, {})) for k in ks),
               ext_sub_is_replacements_in_order=ext_obj is None or ext_obj.get("sub") == ks)
    bad = [x for x, v in out.items() if not v]
    if bad:
        raise Stop(f"the 2.7 pre-checks fail: {bad}")
    return out


def writer_checks(M, st, sub_path, a, lt_path, rep_path, rep_sha, ext_path, ext_raw, sub, pairs) -> list:
    """2.6: the writer's own functions on the real files, as its second run's plan (and write_run) calls them."""
    done = []
    kl_sub = writer_call(M.RK.load_klist, sub_path, "E3-sub", a.subsample_sha256, st)
    if list(kl_sub["ks"]) != list(sub):
        raise Stop("the writer's load_klist reads another subsample than subsample_record gives")
    done.append("load_klist(SUBSAMPLE-H3A.json, E3-sub, its SHA-256)")
    sub_obj = json.loads(writer_call(M.read_digest, sub_path, a.subsample_sha256, "--subsample"))
    scope_raw = writer_call(M.read_digest, lt_path, a.scope_latest_sha256, "--scope")
    scope = writer_call(M.load_scope, scope_raw)
    done.append("read_digest and load_scope(the latest scope file)")
    tps = {k: writer_call(M.scope_type, scope, k, "subsample") for k in sub}
    done.append(f"scope_type for the {len(sub)} subsample k")
    rep_raw = writer_call(M.read_digest, rep_path, rep_sha, "--replacements")
    reps = writer_call(M.load_replacements, rep_raw, set(sub), scope, tps, st)
    if reps != list(pairs):
        raise Stop("the writer's load_replacements reads other pairs than the walk took")
    done.append("load_replacements(REPLACEMENTS-E3.json, on the latest scope file)")
    again = M.ext_bytes(sub_obj, kl_sub["sha256"], sha_bytes(rep_raw), reps)
    if again != ext_raw:
        raise Stop("SUBSAMPLE-EXT.json is not the writer's ext_bytes")
    kl_ext = writer_call(M.RK.load_klist, ext_path, "E3-sub", sha_bytes(ext_raw), st)
    done.append("load_klist(SUBSAMPLE-EXT.json, E3-sub, its own SHA-256)")
    for k, _ in pairs:
        writer_call(M.RK.check_k, k, kl_ext)
    done.append(f"check_k for the {len(pairs)} replacement k")
    return done


# ================================================================================================== the tables


NO_TYPE = "none of the five types"


def drops_by_type(ctx) -> dict:
    """The drops counted by type, in TYPES order, a supported plant of none of the five types last; they add up to n."""
    keys = list(ctx["ES"].TYPES) + [NO_TYPE]
    got = {}
    for r in ctx["sub_rows"]:
        if not r["kept"]:
            t = r["type"] if r["type"] is not None else NO_TYPE
            got[t] = got.get(t, 0) + 1
    return {t: got[t] for t in keys if t in got}


def walk_record(ctx) -> dict:
    sk = {r: sum(1 for x in ctx["rows"] if x["reason"] == r) for r in SKIP_REASONS}
    return dict(
        schema=SCHEMA, rule="H3a amendment 2, items 2.1-2.7 (research main 2ff4dc1); PREREG-H3B 3.7 and 7.5",
        inputs={x: dict(name=getattr(ctx["a"], x), sha256=getattr(ctx["a"], x + "_sha256")) for x in INPUTS},
        klists_h3a=dict(sha256=ctx["a"].klists_sha256, digest=ctx["a"].klists_digest, round=ctx["a"].round,
                        note="not available to H3b; as handed over (PREREG-H3B 3.1)"),
        h3a_klists_py_sha256=H3A_KLISTS_SHA256,
        writer=dict(identity="the six files at the SHA-256 pinned for opsbench 1bb1760 (amendment 2, 1.1); the "
                             "checkout's HEAD and clean status are checked outside this script",
                    commit_pinned=WRITER_COMMIT, files=dict(WRITER_FILES)),
        kept_types=list(ctx["kept"]), kept_equal_KEPT_of_e4_scope_at_1bb1760=True,
        subsample=dict(n=len(ctx["sub"]), last_position=ctx["last"], rows=ctx["sub_rows"]),
        drops_by_type=drops_by_type(ctx),
        n=len(ctx["drops"]),
        latest_scope=dict(name=ctx["a"].scope_latest, batches=ctx["nb"],
                          positions=[0, ctx["nb"] * K.SCOPE_BATCH_N - 1],
                          note="the latest scope file is the one the walk read; the SHA-256 of the earlier "
                               "SCOPE-H3A-REPL-b<II>.jsonl (2.9) come from the hand-over; the default SHA-256 of "
                               "SCOPE-H3A-REPL-b02.jsonl is the hand-over's value, fixed by the addendum"),
        walk=dict(start_position=ctx["last"] + 1,
                  last_position=ctx["rows"][-1]["position"] if ctx["rows"] else None,
                  walked=len(ctx["rows"]), taken=len(ctx["pairs"]), skipped=sk, rows=ctx["rows"]),
        replacements=[dict(k=k, replaces=k0) for k, k0 in ctx["pairs"]],
        prechecks_2_7=ctx["pre"] if ctx["pre"] is not None else "not applicable (n = 0)",
        x_sample="not computed: which replacement k are outside H3a's X sample needs the e3_x lists of "
                 "KLISTS-H3A.json, which H3b does not have (the run operator's check 5 of amendment 2, 2.7)",
        writer_checks=ctx["wchecks"], outputs=ctx["out_sha"])


def walk_md(ctx) -> bytes:
    a, rec = ctx["a"], walk_record(ctx)
    L = ["# The walk of H3a amendment 2 (WALK-E3)", "",
         ("Written by `opsbench/paper/h3b/walk_e3.py run` (H3a amendment 2, items 2.1-2.7; PREREG-H3B 3.7 and 7.5). "
          "Positions are 0-based positions in the E3-sub order."), "", "## Inputs", "", "| File | SHA-256 |",
         "|---|---|"]
    L += [f"| `{getattr(a, x)}` | `{getattr(a, x + '_sha256')}` |" for x in INPUTS]
    L += ["", (f"`KLISTS-H3A.json` (not available to H3b): SHA-256 `{a.klists_sha256}`, digest `{a.klists_digest}`, "
               f"round {a.round}, as handed over. H3a's `klists.py` SHA-256 `{H3A_KLISTS_SHA256}`. The writer: "
               f"its six files at the SHA-256 pinned for opsbench {WRITER_COMMIT} (amendment 2, 1.1); the checkout's "
               "HEAD and clean status are checked outside the script."), "",
          ("The latest scope file is the one the walk read. The SHA-256 of the earlier `SCOPE-H3A-REPL-b<II>.jsonl` "
           "(2.9) come from the hand-over, not from the walk. The default SHA-256 of `SCOPE-H3A-REPL-b02.jsonl` is "
           "the hand-over's value: neither PREREG-H3B nor amendment 2 gives it, and the addendum fixes it."), "",
          ("Checks beyond amendment 2, made on the input files' structure: every line of both scope files (not only "
           "the lines the walk reads) is in cell F3/G-ind, with an integer k and a string status, sorted by k; the "
           "order file has exactly its five keys and an integer round. A k that would be taken with a drive that is "
           "not one true/false per unit stops the walk, since the writer's `scope_type` would refuse it."), "",
          "## Kept types (2.1)", "",
          " and ".join(f'"{t}"' for t in ctx["kept"]) + (", as given; equal to `KEPT` of `research/e4_scope.py` at "
                                                         "1bb1760."), "", "## The subsample (2.2, 2.3)", "",
          (f"Re-derived with H3a's `subsample_record`: its bytes have the SHA-256 of `SUBSAMPLE-H3A.json`. The last "
           f"subsample k is at position {ctx['last']}."), "", "| # | Position | k | Type | Kept or dropped |",
          "|---|---|---|---|---|"]
    for r in ctx["sub_rows"]:
        L.append(f"| {r['i']} | {r['position']} | {r['k']} | {r['type'] if r['type'] is not None else NO_TYPE} | "
                 f"{'kept' if r['kept'] else 'dropped (drop ' + str(r['drop']) + ')'} |")
    L += ["", f"n = {rec['n']}" + ("" if rec["n"] else ": no walk, no files of 2.6 and no second run of the writer."),
          ""]
    if rec["n"]:
        w = rec["walk"]
        L += ["## The walk (2.4)", "",
              f"Latest scope file `{a.scope_latest}`: {ctx['nb']} batches, positions "
              f"0-{ctx['nb'] * K.SCOPE_BATCH_N - 1}. "
              f"Walked positions {w['start_position']}-{w['last_position']} ({w['walked']} k): {w['taken']} taken; "
              f"skipped: " + ", ".join(f"{c} {r}" for r, c in w["skipped"].items()) + ".", "",
              "| Position | k | Status | Type | Outcome |", "|---|---|---|---|---|"]
        for r in ctx["rows"]:
            if r["outcome"] == "taken":
                out = f"taken, replaces {r['replaces']} (drop {r['drop']})"
            else:
                out = f"skipped: {r['reason']}" + (f" ({r['detail']})" if r["detail"] else "")
            L.append(f"| {r['position']} | {r['k']} | {r['status']} | {r['type'] or '-'} | {out} |")
        L += ["", "## The two files (2.6)", "",
              f"- `{OUT_NAMES['rep']}`: SHA-256 `{ctx['out_sha'][OUT_NAMES['rep']]}`",
              f"- `{OUT_NAMES['ext']}`: SHA-256 `{ctx['out_sha'][OUT_NAMES['ext']]}` (the writer's `ext_bytes`)", "",
              "## Checks", "",
              "- The writer's own checks, none refused: " + "; ".join(ctx["wchecks"]) + ".",
              "- The run operator's k checks of 2.7, made first, all hold: " + ", ".join(ctx["pre"]) + ".",
              "- " + rec["x_sample"][0].upper() + rec["x_sample"][1:] + "."]
    return ("\n".join(L) + "\n").encode("utf-8")


# ================================================================================================ the commands


def prepare(a) -> dict:
    """Everything up to and including 2.3, shared by run and preflight."""
    if not a.kept:
        raise Stop("--kept: give the kept types (TODO-8), each once")
    raw, paths = {}, {}
    for x in INPUTS:  # every input's SHA-256 before it is parsed
        paths[x] = input_path(a.handoff, getattr(a, x), x.replace("_", "-"))
        raw[x] = read_pinned(paths[x], getattr(a, x + "_sha256"), x.replace("_", "-"))
    for x in ("klists_sha256", "klists_digest"):
        if not re.fullmatch(r"[0-9a-f]{64}", getattr(a, x)):
            raise Stop(f"--{x.replace('_', '-')}: 64 lowercase hex digits")
    if SCOPE0_NAME.fullmatch(a.scope0) is None:
        raise Stop("--scope0: the name is SCOPE-H3A.jsonl")
    M = load_writer(a.writer)  # the six files' SHA-256 before the import
    ES = M.ES
    kept = check_kept(a.kept, ES)
    order = parse_order(raw["order"], a.klists_digest, a.round)
    s0_lines, scope0 = parse_scope(raw["scope0"], "SCOPE-H3A.jsonl")
    lt_lines, latest = parse_scope(raw["scope_latest"], "the latest scope file")
    nb = check_scopes(order, s0_lines, lt_lines, a.scope_latest)
    res, last = rederive_subsample(order, raw["scope0"], a)
    sub = list(res["sub"])
    sub_rows, drops = drops_of(sub, order, scope0, kept, ES)
    return dict(a=a, M=M, ES=ES, st=M.RK.settings(None), kept=kept, raw=raw, paths=paths, order=order,
                scope0=scope0, latest=latest, nb=nb, res=res, last=last, sub=sub, sub_rows=sub_rows, drops=drops)


def print_head(ctx):
    a = ctx["a"]
    print(f"inputs: 4 files, each SHA-256 as given; writer: 6 files at the pinned SHA-256; klists.py pin "
          f"{H3A_KLISTS_SHA256[:12]}")
    print(f"order: {len(ctx['order']):,} k; SCOPE-H3A.jsonl: {len(ctx['scope0'])} lines; latest scope file "
          f"{a.scope_latest}: {ctx['nb']} batches, {len(ctx['latest'])} lines (prefix of the order, batch 0 verbatim, "
          f"all F3/G-ind)")
    print(f"subsample: re-derived byte for byte by H3a's subsample_record ({len(ctx['sub'])} k); last subsample k at "
          f"position {ctx['last']}; positions {ctx['last'] + 1}-{len(ctx['latest']) - 1} can be walked "
          f"({len(ctx['latest']) - ctx['last'] - 1} k)")
    by = {}
    for r in ctx["sub_rows"]:
        by.setdefault((r["type"], r["kept"]), 0)
        by[(r["type"], r["kept"])] += 1
    print(f"kept types: equal to KEPT of e4_scope.py ({len(ctx['kept'])})")
    print("subsample by type: " + "; ".join(f"{t} {c} ({'kept' if kp else 'dropped'})"
                                            for (t, kp), c in sorted(by.items(), key=lambda x: str(x[0]))))
    print(f"n = {len(ctx['drops'])} (drops)")


def walk_in_memory(ctx) -> dict:
    """2.4, the bytes of the two files of 2.6 and the 2.7 pre-checks, in memory (shared by run and preflight
    --walk). At n = 0 there are no files and the pre-checks are not applicable (None)."""
    a = ctx["a"]
    pairs, rows = walk(ctx["order"], ctx["last"] + 1, ctx["latest"], ctx["drops"], ctx["kept"], ctx["ES"])
    ctx.update(pairs=pairs, rows=rows)
    files = {}
    ext_obj = None
    if pairs:
        files[OUT_NAMES["rep"]] = K.file_bytes(dict(replacements=[dict(k=k, replaces=k0) for k, k0 in pairs]))
        sub_obj = json.loads(ctx["raw"]["subsample"])
        files[OUT_NAMES["ext"]] = ctx["M"].ext_bytes(sub_obj, a.subsample_sha256, sha_bytes(files[OUT_NAMES["rep"]]),
                                                     pairs)
        ext_obj = json.loads(files[OUT_NAMES["ext"]])
        ctx["pre"] = prechecks_27(pairs, ctx["order"], ctx["last"], ctx["sub"], ctx["latest"], ext_obj)
    else:
        ctx["pre"] = None
    return files


def walk_counts(ctx) -> str:
    rows = ctx["rows"]
    sk = {r: sum(1 for x in rows if x["reason"] == r) for r in SKIP_REASONS}
    return (f"walk: positions {rows[0]['position']}-{rows[-1]['position']} walked ({len(rows)} k); taken "
            f"{len(ctx['pairs'])} of n = {len(ctx['drops'])}; skipped: " + ", ".join(f"{c} {r}" for r, c in sk.items()))


def cmd_preflight(a) -> int:
    ctx = prepare(a)
    print_head(ctx)
    if getattr(a, "walk", False):
        walk_in_memory(ctx)
        if ctx["rows"]:
            print(walk_counts(ctx))
            print(f"2.7 pre-checks: all {len(ctx['pre'])} hold (in memory)")
        else:
            print("walk: n = 0, nothing walked")
        print("preflight --walk: the walk in memory, nothing written; no k printed")
    else:
        print("preflight: no walk, nothing written; no k printed")
    return EXIT_OK


def cmd_run(a) -> int:
    out = a.out
    if os.path.lexists(out):
        raise Stop("--out exists: nothing is overwritten (give a new folder)")
    if not os.path.isdir(os.path.dirname(out)):
        raise Stop("--out: its parent folder does not exist")
    ctx = prepare(a)
    print_head(ctx)
    files = walk_in_memory(ctx)
    pairs, rows = ctx["pairs"], ctx["rows"]
    os.mkdir(out)
    written, final = [], []
    try:
        part = {}
        for name, data in files.items():
            part[name] = os.path.join(out, name + ".partial")
            with open(part[name], "xb") as fh:
                fh.write(data)
            written.append(part[name])
        ctx["wchecks"] = []
        if pairs:
            ctx["wchecks"] = writer_checks(ctx["M"], ctx["st"], ctx["paths"]["subsample"], a,
                                           ctx["paths"]["scope_latest"], part[OUT_NAMES["rep"]],
                                           sha_bytes(files[OUT_NAMES["rep"]]), part[OUT_NAMES["ext"]],
                                           files[OUT_NAMES["ext"]], ctx["sub"], pairs)
        ctx["out_sha"] = {x: sha_bytes(b) for x, b in files.items()}
        md = walk_md(ctx)
        ctx["out_sha"][OUT_NAMES["md"]] = sha_bytes(md)
        js = K.file_bytes(walk_record(ctx))
        for name, data in ((OUT_NAMES["md"], md), (OUT_NAMES["json"], js)):
            files[name] = data
            part[name] = os.path.join(out, name + ".partial")
            with open(part[name], "xb") as fh:
                fh.write(data)
            written.append(part[name])
        for name in files:
            dst = os.path.join(out, name)
            os.rename(part[name], dst)
            written.remove(part[name])
            final.append(dst)
    except BaseException:
        for p in written + final:
            with contextlib.suppress(OSError):
                os.remove(p)
        with contextlib.suppress(OSError):
            os.rmdir(out)
        print("stopped in the write phase: the files written and --out removed")
        raise
    if rows:
        print(walk_counts(ctx))
        print("writer checks, none refused: " + "; ".join(ctx["wchecks"]))
        print(f"2.7 pre-checks: all {len(ctx['pre'])} hold; X sample: not computed (KLISTS-H3A.json is not available "
              "to H3b)")
    else:
        print("walk: n = 0, nothing walked; no files of 2.6")
    for name, data in files.items():
        print(f"{name} SHA-256 {sha_bytes(data)}")
    print("no k printed")
    return EXIT_OK


# ===================================================================================================== selftest


def _plant(k, i, c, cell=None):
    """A fake pairing line of census X's scope pass (with fields that scope-extract drops) for class c."""
    base = dict(cell=cell or K.SUB_CELL, k=k, attempt=i % 3, version="selftest", n_redraws=0, faults="not-plant")
    if c == "nocd":
        return dict(base, status="no clean draw")
    if k % 8 in (0, 3):  # j0 single station, j3 double station
        drive = [True, True, True] if c == "kept" else ([True, False, True] if i % 2 else [False, False, False])
        return dict(base, status="ok", archetype="station", control=None, drive=drive)
    if c == "kept":
        return dict(base, status="ok", archetype="train", control="valve_flow", drive=[False, False])
    if c == "notkept":
        return dict(base, status="ok", archetype="train", control="fixed", drive=[False, False])
    return dict(base, status="ok", archetype="train", control="vfd_flow" if i % 2 else "fixed",
                drive=[False, False] if i % 2 else [True, False])  # unsupported


def _classes(order, drop_every, early=False):
    """Position -> class (kept, notkept, unsupported, nocd) for 180 positions, and the last subsample position. The
    subsample area: a no-clean-draw first, some unsupported trains, supported k dropped every drop_every-th (none if
    0). After it: no kept k in batch 0, then kept at positions 60, 70, ...; skips of each reason in between. With
    early, the kept k after the subsample are at the positions divisible by 3, from batch 0 on."""
    cls, n_sup, last = {}, 0, None
    for i, k in enumerate(order[:180]):
        train = k % 8 in (2, 6)
        if last is None:
            if i == 0:
                c = "nocd"
            elif train and i % 7 == 3:
                c = "unsupported"
            else:
                c = "notkept" if drop_every and n_sup % drop_every == 1 else "kept"
                n_sup += 1
                if n_sup == K.SUB_N:
                    last = i
        elif (i % 3 == 0) if early else (i >= 60 and i % 10 == 0):
            c = "kept"
        elif i % 5 == 0:
            c = "nocd"
        elif train and i % 5 in (1, 2):
            c = "unsupported"
        else:
            c = "notkept"
        cls[i] = c
    return cls, last


def _write(path, data: bytes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


def _pairing_files(base, tag, order, cls, edit=None):
    """Three batch pairing files (with one line of another cell each); edit(i, rec) may change a record."""
    out = []
    for b in range(3):
        lines = []
        for i in range(b * 60, b * 60 + 60):
            r = _plant(order[i], i, cls[i])
            if edit:
                r = edit(i, r)
            lines.append(json.dumps(r) + "\n")
        lines.append(json.dumps(_plant(order[b * 60], b, "kept", cell="F3/G-epa")) + "\n")
        p = os.path.join(base, "pairing", tag, f"batch-{b:02d}-pairing.jsonl")
        _write(p, "".join(lines).encode("utf-8"))
        out.append(p)
    return out


def _recell(data: bytes, k: int) -> bytes:
    """A scope file with the line of k moved to another cell (its keys and order unchanged)."""
    out = []
    for ln in data.decode("utf-8").split("\n"):
        if ln and json.loads(ln)["k"] == k:
            ln = ln.replace('"cell": "F3/G-ind"', '"cell": "F3/G-epa"')
        out.append(ln)
    return "\n".join(out).encode("utf-8")


def selftest(tmp) -> int:
    results = []

    def check(name, cond):
        """cond: a value, or a callable evaluated here (an exception in it is a FAIL, not a crash)."""
        if callable(cond):
            try:
                cond = cond()
            except Exception:  # noqa: BLE001 - a check that cannot be evaluated fails
                cond = False
        results.append((name, bool(cond)))
        print(f"{'PASS' if cond else 'FAIL'}  {name}")

    os.makedirs(tmp, exist_ok=True)
    base = tempfile.mkdtemp(prefix="st-", dir=tmp)
    kept = list(KEPT_2_1)  # the writer is first imported by the first preflight, under the armed audit hook

    # fixtures: a fake KLISTS (H3a's derive on a fake beacon), its order, scope files by H3a's scope-extract
    kl = K.derive(K._fake_beacon(1, 1234), 1234)
    order, digest, rnd = kl["e3_sub_order"], kl["digest"], kl["round"]
    kl_sha = sha_bytes(K.file_bytes(kl))
    all_k = set(order)

    def order_file(o=None, **extra):
        obj = dict(e3_sub_order=order if o is None else o, frame="selftest: klists.sub_frame of the E3 block",
                   klists_digest=digest, round=rnd, source="selftest: klists.derive, fake beacon")
        obj.update(extra)
        return K.file_bytes(obj)

    order_raw = order_file()
    lo, hi = K.E3_BLOCK
    check("fixture order: 1,000 k of the E3 block, H3a's E3-sub frame",
          len(order) == ORDER_N and all(lo <= k <= hi for k in order))

    def fixture(tag, drop_every, edit=None, early=False):
        cls, last = _classes(order, drop_every, early)
        b = _pairing_files(base, tag, order, cls, edit)
        s0 = K.scope_extract(b[:1])
        res = K.subsample_record(dict(e3_sub_order=order, digest=digest, round=rnd), kl_sha, s0)
        return dict(cls=cls, last=last, s0=s0, b01=K.scope_extract(b[:2]), b02=K.scope_extract(b),
                    b00b02=K.scope_extract([b[0], b[2]]), sub=K.file_bytes(res), res=res)

    F = fixture("main", 3)
    F0 = fixture("n0", 0)
    check("fixture: 23 supported k before position 59, 8 drops; n = 0 fixture has no drop",
          F["res"]["status"] == "ok" and F["last"] < 59 and sum(1 for i in range(F["last"] + 1)
                                                                 if F["cls"][i] == "notkept") == 8
          and F0["res"]["status"] == "ok" and not any(F0["cls"][i] == "notkept" for i in range(F0["last"] + 1)))

    def handoff(tag, latest_name, latest, s0=None, sub=None, order_bytes=None):
        hd = os.path.join(base, "handoff", tag)
        files = {"order": order_bytes or order_raw, "scope0": s0 or F["s0"], "subsample": sub or F["sub"],
                 "scope_latest": latest}
        names = {"order": INPUTS["order"][0], "scope0": INPUTS["scope0"][0], "subsample": INPUTS["subsample"][0],
                 "scope_latest": latest_name}
        for x, data in files.items():
            _write(os.path.join(hd, names[x]), data)
        return hd, names, {x: sha_bytes(d) for x, d in files.items()}

    def argv(cmd, hd, names, shas, out=None, kept_=None, writer=WRITER, extra=()):
        v = [cmd, "--handoff", hd, "--writer", writer, "--klists-sha256", kl_sha, "--klists-digest", digest,
             "--round", str(rnd)]
        for x in INPUTS:
            v += [f"--{x.replace('_', '-')}", names[x], f"--{x.replace('_', '-')}-sha256", shas[x]]
        for t in (kept if kept_ is None else kept_):
            v += ["--kept", t]
        if out:
            v += ["--out", out]
        return v + list(extra)

    outs = []

    def call(v):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                rc = main(v)
            except SystemExit as e:
                rc = e.code
        outs.append(buf.getvalue())
        return rc, buf.getvalue()

    def newout(tag):
        return os.path.join(base, "out", tag)

    def no_k_in(txt, ks) -> bool:
        runs = set(digit_runs(txt))
        return not any(str(k) in runs for k in ks)

    os.makedirs(os.path.join(base, "out"), exist_ok=True)
    LT = "SCOPE-H3A-REPL-b02.jsonl"
    hd, nm, sh = handoff("main", LT, F["b02"])

    # 0. the redaction (k from the fixture; only booleans are printed)
    k1, h1 = order[0], sha_bytes(b"selftest")
    check("redact: a k next to a hex letter, another letter, a digit-free mark or a space is <k>; a SHA-256 kept",
          redact(f"task ops-f3-c{k1}") == "task ops-f3-c<k>" and redact(f"{k1}e") == "<k>e"
          and redact(f"a{k1}") == "a<k>" and redact(f"E{k1}f") == "E<k>f" and redact(f"census k {k1}") == "census k <k>"
          and redact(f"k{k1}:") == "k<k>:" and redact(f"0{k1}") == "<k>" and redact(f"[{k1}, {k1}]") == "[<k>, <k>]"
          and redact(f"SHA-256 {h1}") == f"SHA-256 {h1}" and redact("round 33231412, position 59") ==
          "round 33231412, position 59")

    # 1. preflight (the first import of the writer, under the armed audit hook)
    rc, txt = call(argv("preflight", hd, nm, sh))
    check("preflight: exit 0, n = 8, nothing written in --handoff",
          rc == 0 and "n = 8 (drops)" in txt and sorted(os.listdir(hd)) == sorted(nm.values()))
    check("preflight: the writer imported under the audit hook (its files opened in the writer checkout)",
          re.search(r"[1-9]\d* in the writer checkout", txt) is not None and len(_WRITER_CACHE) == 1)
    M = load_writer(WRITER)
    st = M.RK.settings(None)
    check("the writer's KEPT is amendment 2's two types", tuple(M.ES.KEPT) == KEPT_2_1)
    rc, txt = call(argv("preflight", hd, nm, sh, extra=["--walk"]))
    check("preflight --walk: exit 0, taken 8 of n = 8 and the 2.7 pre-checks in memory, nothing written",
          rc == 0 and "taken 8 of n = 8" in txt and "2.7 pre-checks: all 9 hold" in txt
          and sorted(os.listdir(hd)) == sorted(nm.values()) and not os.listdir(os.path.join(base, "out")))

    # 2. a normal walk
    o1 = newout("normal-1")
    rc, txt = call(argv("run", hd, nm, sh, out=o1))
    check("run: exit 0", rc == 0)
    got = sorted(os.listdir(o1)) if os.path.isdir(o1) else []
    check("run: the four files, no .partial left", got == sorted(OUT_NAMES.values()))
    cls, last = F["cls"], F["last"]
    sub = list(F["res"]["sub"])
    exp_drops = [k for k in sub if cls[order.index(k)] == "notkept"]
    exp_taken = [order[i] for i in range(last + 1, 180) if cls[i] == "kept"][:len(exp_drops)]
    exp_pairs = list(zip(exp_taken, exp_drops))
    rep = read_bytes(os.path.join(o1, OUT_NAMES["rep"])) if got else b""
    check("REPLACEMENTS-E3.json: the expected pairs in the order taken, i-th replaces drop i",
          lambda: json.loads(rep) == dict(replacements=[dict(k=k, replaces=k0) for k, k0 in exp_pairs]))
    check("REPLACEMENTS-E3.json: klists.file_bytes (indent 1, ASCII, final newline; k before replaces)",
          rep == K.file_bytes(dict(replacements=[dict(k=k, replaces=k0) for k, k0 in exp_pairs]))
          and rep.endswith(b"}\n") and b'\n "replacements": [\n  {\n   "k": ' in rep)
    ext = read_bytes(os.path.join(o1, OUT_NAMES["ext"])) if got else b""
    check("SUBSAMPLE-EXT.json equals the writer's ext_bytes",
          ext == M.ext_bytes(json.loads(F["sub"]), sh["subsample"], sha_bytes(rep), exp_pairs))
    ok_w = True
    try:
        kx = M.RK.load_klist(os.path.join(o1, OUT_NAMES["ext"]), "E3-sub", sha_bytes(ext), st)
        for k, _ in exp_pairs:
            M.RK.check_k(k, kx)
        sc = M.load_scope(F["b02"])
        tp = {k: M.scope_type(sc, k, "subsample") for k in sub}
        ok_w = M.load_replacements(rep, set(sub), sc, tp, st) == exp_pairs and list(kx["ks"]) == exp_taken
    except Exception:  # noqa: BLE001 - any refusal of the writer fails this check
        ok_w = False
    check("the writer's checks pass on the outputs (load_klist, check_k, load_scope, scope_type, load_replacements)",
          ok_w)
    wj = json.loads(read_bytes(os.path.join(o1, OUT_NAMES["json"]))) if got else {}
    ww, ws = wj.get("walk") or {}, wj.get("subsample") or {}
    rows = ww.get("rows") or []
    want_reason = dict(nocd="no clean draw", unsupported="unsupported", notkept="type not kept")
    check("WALK-E3.json: every k walked has the outcome of its class, from the position after the last subsample k",
          lambda: rows and rows[0]["position"] == last + 1 and all(
              (r["outcome"] == "taken") == (cls[r["position"]] == "kept")
              and (r["outcome"] == "taken" or r["reason"] == want_reason[cls[r["position"]]]) for r in rows)
          and rows[-1]["k"] == exp_taken[-1])
    check("WALK-E3.json: skips of each reason (no clean draw, unsupported, type not kept), walk into batch 2",
          lambda: all(v > 0 for v in ww["skipped"].values()) and ww["last_position"] >= 120
          and wj["n"] == 8 and ww["taken"] == 8)
    check("WALK-E3.json: an unsupported k (supported() false) has the 'klists.supported false' detail",
          lambda: any(r["reason"] == "unsupported" and "klists.supported false" in r["detail"] for r in rows))
    check("WALK-E3.json: the subsample table (23 k, types, drops 1..n in subsample order); drops by type add up to n",
          lambda: [r["k"] for r in ws["rows"]] == sub
          and [r["k"] for r in ws["rows"] if not r["kept"]] == exp_drops
          and [r["drop"] for r in ws["rows"] if not r["kept"]] == list(range(1, 9))
          and sum(wj["drops_by_type"].values()) == 8)
    check("WALK-E3.json: the SHA-256 of the other outputs; the 2.7 pre-checks recorded",
          lambda: wj["outputs"] == {OUT_NAMES["rep"]: sha_bytes(rep), OUT_NAMES["ext"]: sha_bytes(ext),
                                    OUT_NAMES["md"]: sha_bytes(read_bytes(os.path.join(o1, OUT_NAMES["md"])))}
          and all(wj["prechecks_2_7"].values()) and len(wj["prechecks_2_7"]) == 9)
    check("WALK-E3.json: the writer recorded as the six files pinned for 1bb1760 (HEAD checked outside)",
          lambda: wj["writer"]["commit_pinned"] == WRITER_COMMIT and "outside" in wj["writer"]["identity"])
    blob = b"".join(read_bytes(os.path.join(o1, x)) for x in got)
    check("no local path in any output", not re.search(rb"[A-Za-z]:[/\\]", blob) and base.encode() not in blob)
    md = read_bytes(os.path.join(o1, OUT_NAMES["md"])).decode("utf-8") if got else ""
    check("WALK-E3.md: the subsample and walk tables, n, the files' SHA-256, the notes on hand-over values",
          "| # | Position | k | Type | Kept or dropped |" in md and "| Position | k | Status | Type | Outcome |" in md
          and "n = 8" in md and sha_bytes(ext) in md and md.count("| taken, replaces ") == 8
          and "Checks beyond amendment 2" in md and "come from the hand-over" in md)

    # 2b. the 2.7 pre-checks, one failing case each (called directly on pairs built from the fixture)
    latest_recs = parse_scope(F["b02"], "selftest")[1]
    good = list(exp_pairs)

    def pc(pairs, ext_=None):
        try:
            prechecks_27(pairs, order, last, sub, latest_recs,
                         dict(sub=[k for k, _ in pairs]) if ext_ is None else ext_)
            return ""
        except Stop as e:
            return str(e)

    p_out = next(i for i in range(last + 1) if order[i] not in sub)  # a k before the last subsample k, not in sub
    p_nocd = next(i for i in range(last + 1, 180) if cls[i] == "nocd")
    p_uns = next(i for i in range(last + 1, 180) if cls[i] == "unsupported")
    k_odd = next(x for x in range(lo, hi + 1) if x % 8 == 1)
    check("2.7 pre-checks: the walk's own pairs pass", pc(good) == "")
    for name, bad, ext_ in (
            ("in_order_after_last_subsample_k", [(order[p_out], good[0][1])] + good[1:], None),
            ("not_in_subsample", [(sub[0], good[0][1])] + good[1:], None),
            ("k_mod_8_in_0_2_3_6", [(k_odd, good[0][1])] + good[1:], None),
            ("replaces_distinct", [good[0], (good[1][0], good[0][1])] + good[2:], None),
            ("replaces_in_subsample", [(good[0][0], order[p_out])] + good[1:], None),
            ("replaces_in_subsample_order", [(good[0][0], good[1][1]), (good[1][0], good[0][1])] + good[2:], None),
            ("status_ok_in_latest_scope", [(order[p_nocd], good[0][1])] + good[1:], None),
            ("supported", [(order[p_uns], good[0][1])] + good[1:], None),
            ("ext_sub_is_replacements_in_order", good, dict(sub=[k for k, _ in reversed(good)]))):
        msg = pc(bad, ext_)
        check(f"2.7 pre-check {name}: a pair that breaks it stops (Stop names it)", msg and f"'{name}'" in msg)
    o = newout("bad-walk")
    orig_walk = globals()["walk"]

    def bad_walk(*args):
        pairs, rws = orig_walk(*args)
        return [(sub[0], pairs[0][1])] + pairs[1:], rws  # a subsample k given as a replacement

    globals()["walk"] = bad_walk
    try:
        rc, txt = call(argv("run", hd, nm, sh, out=o))
    finally:
        globals()["walk"] = orig_walk
    check("a walk that gives a bad pair: the 2.7 pre-checks stop the run (exit 2), --out never made",
          rc == 2 and "2.7 pre-checks fail" in txt and not os.path.exists(o))

    # 3. determinism
    o2 = newout("normal-2")
    rc2, _ = call(argv("run", hd, nm, sh, out=o2))
    check("determinism: a second run gives the same bytes",
          lambda: rc2 == 0 and all(read_bytes(os.path.join(o1, x)) == read_bytes(os.path.join(o2, x)) for x in got))

    # 3b. a refusal in the write phase (the writer's check_k, patched to refuse with the k in its message)
    o = newout("write-phase")
    orig = M.RK.check_k
    seen = []

    def refuse_k(k, kl_):
        seen.append(k)
        raise M.RK.Refused(f"census k {k} is not in the verified list (task ops-f3-c{k}, {k}e)")

    refuse_k.__name__ = "check_k"
    M.RK.check_k = refuse_k
    try:
        rc, txt = call(argv("run", hd, nm, sh, out=o))
    finally:
        M.RK.check_k = orig
    check("a refusal in the write phase: exit 2, the files written and --out removed",
          rc == 2 and "write phase" in txt and "check_k refused" in txt and not os.path.exists(o))
    check("the writer's message with the k (after a space, a hex letter, before a hex letter): each one <k>",
          seen and txt.count("<k>") >= 3 and no_k_in(txt, seen))

    # 4. an existing --out
    before = {x: sha_bytes(read_bytes(os.path.join(o1, x))) for x in got}
    rc, txt = call(argv("run", hd, nm, sh, out=o1))
    check("an existing --out: exit 2, its files untouched",
          rc == 2 and "--out exists" in txt and {x: sha_bytes(read_bytes(os.path.join(o1, x))) for x in got} == before)
    rc, txt = call(argv("run", hd, nm, sh, out=DATA_ROOT + "/__walk_selftest_out__"))
    check("--out under D:/worldparts-data: exit 2", rc == 2 and "outside D:/worldparts-data" in txt)

    # 4b. path forms that Windows resolves elsewhere: refused as text, before any file operation
    for tag, opt, val, why in (
            ("a //?/ device path as --out", "--out", "\\\\?\\D:\\worldparts-data\\zz-walk-probe", "drive letter"),
            ("a //./ device path as --writer", "--writer", "//./C:/zz-walk-probe", "drive letter"),
            ("a UNC --handoff", "--handoff", "\\\\localhost\\D$\\worldparts-data\\h3b-handoff\\from-operator",
             "drive letter"),
            ("a relative --out", "--out", "zz-walk-probe", "drive letter"),
            ("an 8.3 short name in --out", "--out", os.path.join(base, "out", "WORLDP~1"), "8.3"),
            ("a component ending in a dot in --writer", "--writer", WRITER + "/research/.", "ends in a space"),
            ("a component ending in a space in --handoff", "--handoff", hd + " /x", "ends in a space")):
        v = argv("run", hd, nm, sh, out=newout("form"))
        v[v.index(opt) + 1] = val
        rc, txt = call(v)
        check(f"path form: {tag}: exit 2", rc == 2 and why in txt and not os.path.exists(newout("form")))

    # 5. the latest scope file ends before n are taken (b01: 6 kept k in batch 1, n = 8)
    h, n_, s_ = handoff("short", "SCOPE-H3A-REPL-b01.jsonl", F["b01"])
    o = newout("short")
    rc, txt = call(argv("run", h, n_, s_, out=o))
    check("the latest scope file ends before n: exit 2, 6 of 8 taken, no outputs",
          rc == 2 and "with 6 of n = 8 k taken" in txt and "more scope batches" in txt and not os.path.exists(o))
    rc, txt = call(argv("preflight", h, n_, s_, extra=["--walk"]))
    check("preflight --walk: the same stop when the latest scope file ends before n", rc == 2
          and "more scope batches" in txt)

    # 5b. the latest scope file as a -b file, and as SCOPE-H3A.jsonl itself (all n taken in batch 0)
    h, n_, s_ = handoff("latest-b", "SCOPE-H3A-REPL-b02-b.jsonl", F["b02"])
    o = newout("latest-b")
    rc, txt = call(argv("run", h, n_, s_, out=o))
    check("a -b latest scope file (SCOPE-H3A-REPL-b02-b.jsonl): exit 0, the same REPLACEMENTS-E3.json",
          lambda: rc == 0 and read_bytes(os.path.join(o, OUT_NAMES["rep"])) == rep)
    Fb = fixture("early", 3, early=True)
    drops_b = [k for k in Fb["res"]["sub"] if Fb["cls"][order.index(k)] == "notkept"]
    taken_b = [order[i] for i in range(Fb["last"] + 1, 60) if Fb["cls"][i] == "kept"][:len(drops_b)]
    check("fixture: all n kept k of the walk in batch 0", len(drops_b) == 8 and len(taken_b) == 8)
    rep_b = K.file_bytes(dict(replacements=[dict(k=k, replaces=k0) for k, k0 in zip(taken_b, drops_b)]))
    for tag, name, data in (("SCOPE-H3A.jsonl", "SCOPE-H3A.jsonl", Fb["s0"]), ("b02", LT, Fb["b02"])):
        h, n_, s_ = handoff("early-" + tag, name, data, s0=Fb["s0"], sub=Fb["sub"])
        o = newout("early-" + tag)
        rc, txt = call(argv("run", h, n_, s_, out=o))
        w = json.loads(read_bytes(os.path.join(o, OUT_NAMES["json"]))) if rc == 0 else {}
        check(f"all n taken in batch 0, latest scope file {tag}: exit 0, the expected pairs, walk ends before 60",
              lambda rc=rc, o=o, w=w, tag=tag: rc == 0 and read_bytes(os.path.join(o, OUT_NAMES["rep"])) == rep_b
              and w["walk"]["last_position"] < 60
              and w["latest_scope"]["batches"] == (1 if tag == "SCOPE-H3A.jsonl" else 3))

    # 6. a status other than ok or no clean draw (at position 60, in batch 1; non-ASCII, for the cp1252 console)
    Fs = fixture("status", 3, edit=lambda i, r: dict(r, status="redraw failed \u0394") if i == 60 else r)
    h, n_, s_ = handoff("status", LT, Fs["b02"])
    o = newout("status")
    rc, txt = call(argv("run", h, n_, s_, out=o))
    check("a scope status other than ok and no clean draw: exit 2, no outputs",
          rc == 2 and "neither ok nor 'no clean draw'" in txt and not os.path.exists(o))
    bio = io.BytesIO()
    tw = io.TextIOWrapper(bio, encoding="cp1252", errors="strict")
    with contextlib.redirect_stdout(tw), contextlib.redirect_stderr(tw):
        try:
            rc = main(argv("run", h, n_, s_, out=o))
        except UnicodeEncodeError:
            rc = "UnicodeEncodeError"
    tw.flush()
    txt = bio.getvalue().decode("cp1252")
    outs.append(txt)
    check("a non-ASCII value in a stop message on a strict cp1252 console: exit 2, written as \\u escape",
          rc == 2 and "\\u0394" in txt and "STOP (exit 2)" in txt)

    # 6b. odd plant fields: skipped k follow 2.4 whatever their drive; a taken one with a non-boolean drive stops
    def first(cond):
        return next(i for i in range(last + 1, 180) if cond(i))

    def is_train(i):
        return order[i] % 8 in (2, 6)

    p_st = first(lambda i: not is_train(i) and cls[i] != "kept")
    p_tr = first(lambda i: is_train(i) and cls[i] != "kept")
    p_pr = first(lambda i: is_train(i) and cls[i] != "kept" and i != p_tr)
    p_sub = next(i for i in range(last + 1) if is_train(i) and cls[i] == "kept")

    def odd(i, r):
        if i == p_st:
            return dict(r, status="ok", archetype="station", control=None, drive=None)
        if i == p_tr:
            return dict(r, status="ok", archetype="train", control="valve_flow", drive=[1, 0])
        if i in (p_pr, p_sub):
            return dict(r, status="ok", archetype="train", control="pressure", drive=[False, False])
        return r

    Fo = fixture("odd", 3, edit=odd)
    h, n_, s_ = handoff("odd", LT, Fo["b02"], s0=Fo["s0"], sub=Fo["sub"])
    o = newout("odd")
    rc, txt = call(argv("run", h, n_, s_, out=o))
    w = json.loads(read_bytes(os.path.join(o, OUT_NAMES["json"]))) if rc == 0 else {}
    wr = {r["position"]: r for r in ((w.get("walk") or {}).get("rows") or [])}
    check("odd plant fields, all skipped or dropped: exit 0, n = 9 taken", lambda: rc == 0 and w["n"] == 9
          and w["walk"]["taken"] == 9)
    check("a station with drive null (supported, every pump DOL): skipped as type not kept, no stop",
          lambda: wr[p_st]["reason"] == "type not kept" and wr[p_st]["type"] == "station, every pump DOL")
    check("a train with drive [1, 0] (supported() false): skipped as unsupported (klists.supported false), no stop",
          lambda: wr[p_tr]["reason"] == "unsupported" and "klists.supported false" in wr[p_tr]["detail"])
    check("a supported train of none of the five types (control pressure): skipped as unsupported, that detail",
          lambda: wr[p_pr]["reason"] == "unsupported" and "none of the five types" in wr[p_pr]["detail"]
          and wr[p_pr]["type"] is None)
    check("a subsample k of none of the five types: dropped; drops_by_type counts it and adds up to n",
          lambda: w["drops_by_type"].get(NO_TYPE) == 1 and sum(w["drops_by_type"].values()) == w["n"]
          and any(r["type"] is None and not r["kept"] for r in w["subsample"]["rows"]))
    p_take = first(lambda i: is_train(i) and cls[i] == "kept")
    p_bad = first(lambda i: is_train(i) and cls[i] == "notkept")
    for tag, edit, why in (
            ("take-drive", lambda i, r: dict(r, drive=[0, 0]) if i == p_take else r, "drive is not one true/false"),
            ("unreadable", lambda i, r: dict(r, status="ok", archetype="train", control="fixed", drive=5)
             if i == p_bad else r, "cannot read its plant fields")):
        Fx = fixture(tag, 3, edit=edit)
        h, n_, s_ = handoff(tag, LT, Fx["b02"], s0=Fx["s0"], sub=Fx["sub"])
        o = newout(tag)
        rc, txt = call(argv("run", h, n_, s_, out=o))
        check(f"a k that would be taken with drive [0, 0], or plant fields supported() cannot read ({tag}): exit 2",
              rc == 2 and why in txt and not os.path.exists(o))

    # 7. n = 0
    h, n_, s_ = handoff("n0", LT, F0["b02"], s0=F0["s0"], sub=F0["sub"])
    o = newout("n0")
    rc, txt = call(argv("run", h, n_, s_, out=o))
    w0 = json.loads(read_bytes(os.path.join(o, OUT_NAMES["json"]))) if rc == 0 else {}
    check("n = 0: exit 0, only WALK-E3.json and WALK-E3.md, the table and kept types; 2.7 not applicable",
          lambda: rc == 0 and sorted(os.listdir(o)) == sorted([OUT_NAMES["json"], OUT_NAMES["md"]]) and w0["n"] == 0
          and not w0["walk"]["rows"] and w0["replacements"] == [] and len(w0["subsample"]["rows"]) == 23
          and w0["kept_types"] == kept and w0["prechecks_2_7"] == "not applicable (n = 0)"
          and w0["drops_by_type"] == {})
    rc, txt = call(argv("preflight", h, n_, s_))
    check("n = 0: preflight exit 0", rc == 0 and "n = 0 (drops)" in txt)

    # 8. kept types other than KEPT
    for tag, kt in (("another", ["station, mixed", kept[1]]), ("one", kept[:1]), ("twice", kept + kept[:1]),
                    ("unknown", kept[:1] + ["a pump"])):
        o = newout("kept-" + tag)
        rc, txt = call(argv("run", hd, nm, sh, out=o, kept_=kt))
        check(f"kept types not KEPT ({tag}): exit 2, no outputs", rc == 2 and not os.path.exists(o))
    rc, txt = call(argv("preflight", hd, nm, sh, kept_=[]))
    check("no --kept: refused", rc == 2)

    # 9. a hash mismatch on each input, the klists digest and round, a writer file, a writer __pycache__
    for x in INPUTS:
        o = newout("hash-" + x)
        rc, txt = call(argv("run", hd, nm, dict(sh, **{x: sha_bytes(b"other bytes")}), out=o))
        check(f"hash mismatch, {x}: exit 3, no outputs", rc == 3 and "SHA-256" in txt and not os.path.exists(o))
    o = newout("hash-digest")
    v = argv("run", hd, nm, sh, out=o)
    v[v.index("--klists-digest") + 1] = "0" * 64
    rc, txt = call(v)
    check("the order's klists_digest is not the handed-over one: exit 3", rc == 3 and "klists_digest" in txt)
    o = newout("round")
    v = argv("run", hd, nm, sh, out=o)
    v[v.index("--round") + 1] = str(rnd + 1)
    rc, txt = call(v)
    check("the order's round is not the handed-over one: exit 3, as the digest", rc == 3 and "round" in txt)
    wbad = os.path.join(base, "writer-bad")
    wpyc = os.path.join(base, "writer-pyc")
    for rel in WRITER_FILES:
        data = read_bytes(os.path.join(WRITER, *rel.split("/")))
        _write(os.path.join(wbad, *rel.split("/")), data + (b"\n" if rel.endswith("e2_census.py") else b""))
        _write(os.path.join(wpyc, *rel.split("/")), data)
    os.makedirs(os.path.join(wpyc, "research", "__pycache__"), exist_ok=True)
    o = newout("hash-writer")
    rc, txt = call(argv("run", hd, nm, sh, out=o, writer=wbad))
    check("a writer file not as pinned: exit 3 before the import", rc == 3 and "e2_census.py" in txt)
    rc, txt = call(argv("preflight", hd, nm, sh, writer=wpyc))
    check("a writer checkout with research/__pycache__: exit 3 before the import",
          rc == 3 and "__pycache__" in txt and norm(wpyc) not in _WRITER_CACHE)

    # 10. a subsample that does not re-derive (made with another KLISTS SHA-256)
    other = K.file_bytes(K.subsample_record(dict(e3_sub_order=order, digest=digest, round=rnd), "e" * 64, F["s0"]))
    h, n_, s_ = handoff("subsample", LT, F["b02"], sub=other)
    rc, txt = call(argv("preflight", h, n_, s_))
    check("a subsample that does not re-derive: exit 2", rc == 2 and "does not re-derive" in txt)

    # 10b. the order file's structure: an extra key, a k twice, a k off the E3-sub frame
    dup = list(order)
    dup[1] = dup[0]
    off = list(order)
    off[-1] = k_odd
    for tag, ob, why in (("an extra key", order_file(extra="selftest"), "keys are not exactly"),
                         ("a k twice", order_file(dup), "distinct"),
                         ("a k off the frame", order_file(off), "not a permutation")):
        h, n_, s_ = handoff("order-" + tag.replace(" ", "-"), LT, F["b02"], order_bytes=ob)
        o = newout("order-" + tag.replace(" ", "-"))
        rc, txt = call(argv("run", h, n_, s_, out=o))
        check(f"the order file: {tag}: exit 2, no outputs", rc == 2 and why in txt and not os.path.exists(o))

    # 11. the latest scope file: a batch-0 line changed, not a prefix of the order, a line outside F3/G-ind, its
    # name, b00, unsorted
    Fe = fixture("edit0", 3, edit=lambda i, r: dict(r, attempt=7) if i == last + 2 else r)
    sw = F["b02"].decode("utf-8").split("\n")
    sw[70], sw[71] = sw[71], sw[70]
    for tag, name, data, why in (
            ("batch0", LT, Fe["b02"], "not in the latest scope file verbatim"),
            ("prefix", "SCOPE-H3A-REPL-b01.jsonl", F["b00b02"], "not a prefix of the order"),
            ("cell", LT, _recell(F["b02"], order[61]), "not F3/G-ind"),
            ("name", "SCOPE-H3A-LATEST.jsonl", F["b02"], "not SCOPE-H3A.jsonl or"),
            ("b00", "SCOPE-H3A-REPL-b00.jsonl", F["s0"], "II from 01"),
            ("unsorted", LT, "\n".join(sw).encode("utf-8"), "not sorted by k")):
        h, n_, s_ = handoff("latest-" + tag, name, data)
        o = newout("latest-" + tag)
        rc, txt = call(argv("run", h, n_, s_, out=o))
        check(f"the latest scope file: {tag}: exit 2, no outputs", rc == 2 and why in txt and not os.path.exists(o))

    # 12. the audit hook (an allowlist) and the console
    arm(hd, WRITER)
    refused = []
    for p in (DATA_ROOT + "/__walk_selftest_refused__/none.txt", os.path.join(base, "not-allowed.txt")):
        try:  # real opens: the hook raises before the OS call
            open(p, "rb").close()
            refused.append(False)
        except AuditRefused:
            refused.append(True)
        except OSError:
            refused.append(False)

    def hook_refuses(p, event="open"):
        try:
            _hook(event, (p, "rb", 0) if event == "open" else (p,))
            return False
        except AuditRefused:
            return True

    probes = ["\\\\?\\D:\\worldparts-data\\zz-walk-probe\\x.txt", "\\\\.\\D:\\worldparts-data\\zz-walk-probe\\x.txt",
              "//?/D:/worldparts-data/zz-walk-probe/x.txt", "\\\\localhost\\D$\\worldparts-data\\zz-walk-probe\\x.txt",
              "D:/WORLDP~1/zz-walk-probe/x.txt", hd + "/RUN-OPERATOR-H3A.md", hd + "/H3A-RUNLOG-selftest.txt",
              hd + "/.claude/projects/x/y.jsonl", hd + "/codex-home/x.txt", hd + "/secrets/x.txt",
              os.path.join(WRITER, "README.md")]
    by_hook = [hook_refuses(p) for p in probes] + [hook_refuses(base, "os.listdir"),
                                                   hook_refuses(DATA_ROOT, "os.scandir")]
    passes = [not hook_refuses(os.path.join(hd, INPUTS["order"][0])),
              not hook_refuses(os.path.join(WRITER, "research", "e3_manifest.py")),
              not hook_refuses(os.path.join(sys.base_prefix, "Lib", "json", "__init__.py"))]
    def ev_refused(e):
        try:
            _hook(e, ("selftest",))
            return False
        except AuditRefused:
            return True

    events = [ev_refused(e) for e in ("subprocess.Popen", "socket.connect", "ctypes.dlopen", "_winapi.CreateFile",
                                      "sqlite3.connect")]
    disarm()
    arm(FORBIDDEN[0], WRITER)  # an H3a worktree as --handoff: the deny list wins over the allowlist
    forb = hook_refuses(FORBIDDEN[0] + "/__walk_selftest_refused__.txt")
    disarm()
    check("the audit hook refuses real opens under D:/worldparts-data and outside the allowlist", all(refused))
    check("the audit hook refuses //?/, //./, UNC and 8.3 forms, the operator brief, run logs, transcripts, "
          "codex-home, secrets, other writer files, listings", all(by_hook))
    check("the audit hook lets --handoff, the six writer files and Python's own modules through", all(passes))
    check("the audit hook refuses process, socket, ctypes, _winapi and sqlite3 events", all(events))
    check("the audit hook refuses an H3a worktree even when it is --handoff", forb)
    audited = [t for t in outs if "audit:" in t]
    check("every run and preflight printed its audit counts: nothing refused, nothing outside the allowed roots, "
          "no process or network event",
          len(audited) == len(outs) - 1 and all("refused 0; processes and network events 0" in t
                                                and "; 0 outside the allowed roots" in t for t in audited))
    leaked = [t for t in outs if any(len(m) <= 12 and int(m) in all_k for m in digit_runs(t))]
    check("no census k in any console output (all runs, stops included; any digit run outside a 64-hex token)",
          not leaked)
    check("no __pycache__ written beside this file, klists.py or the writer",
          not any(os.path.exists(os.path.join(d, "__pycache__")) for d in (HERE, os.path.dirname(H3A_KLISTS),
                                                                             os.path.join(WRITER, "research"))))

    n_fail = sum(1 for _, c in results if not c)
    print(f"walk_e3 selftest: {len(results) - n_fail} PASS, {n_fail} FAIL ({len(results)} checks; no k printed)")
    return 0 if not n_fail else 1


# ========================================================================================================== CLI


def parser():
    ap = argparse.ArgumentParser(prog="walk_e3.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("run", "preflight"):
        a = sp.add_parser(cmd, allow_abbrev=False)
        a.add_argument("--handoff", default=HANDOFF, help="the hand-over folder (default: the pinned one)")
        for x, (name, sha) in INPUTS.items():
            o = x.replace("_", "-")
            a.add_argument(f"--{o}", dest=x, default=name, help=f"file name in --handoff (default {name})")
            a.add_argument(f"--{o}-sha256", dest=x + "_sha256", default=sha, help="its SHA-256 (default pinned)")
        a.add_argument("--klists-sha256", default=KLISTS_SHA256, help="KLISTS-H3A.json's SHA-256 (handed over)")
        a.add_argument("--klists-digest", default=KLISTS_DIGEST, help="KLISTS-H3A.json's digest (handed over)")
        a.add_argument("--round", type=int, default=ROUND, help="KLISTS-H3A.json's round (handed over)")
        a.add_argument("--kept", action="append", required=True, help="a kept type (repeatable; required)")
        a.add_argument("--writer", default=WRITER, help="the writer's detached opsbench checkout at 1bb1760")
        if cmd == "run":
            a.add_argument("--out", required=True, help="a new folder (refused if it exists)")
        else:
            a.add_argument("--walk", action="store_true",
                           help="also 2.4 and the 2.7 pre-checks in memory, counts only (the owner decides when)")
    a = sp.add_parser("selftest")
    a.add_argument("--tmp", required=True, help="a scratch folder for the fixtures (kept; no k is printed)")
    return ap


def _safe_streams():
    """backslashreplace on the console streams: a non-ASCII value in a message cannot raise UnicodeEncodeError on the
    cp1252 console (-I ignores PYTHONIOENCODING and PYTHONUTF8)."""
    for s in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError, io.UnsupportedOperation):
            s.reconfigure(errors="backslashreplace")


def main(argv=None) -> int:
    _safe_streams()
    a = parser().parse_args(argv)
    if a.cmd == "selftest":
        try:
            return selftest(a.tmp)
        except Exception as e:  # noqa: BLE001 - no traceback: a message may hold a (synthetic) k
            print(f"walk_e3 selftest: CRASH: {type(e).__name__}: {redact(e)}")
            return EXIT_CRASH
    rc = EXIT_CRASH
    _AUDIT.update(opened=[], events={}, refused=0)
    try:
        check_paths(a)  # before the hook is armed with these roots
        arm(a.handoff, a.writer, getattr(a, "out", None))
        rc = cmd_preflight(a) if a.cmd == "preflight" else cmd_run(a)
    except HashMismatch as e:
        print(f"walk_e3 {a.cmd}: HASH MISMATCH (exit 3): {redact(e)}")
        rc = EXIT_HASH
    except (Stop, AuditRefused) as e:
        print(f"walk_e3 {a.cmd}: STOP (exit 2): {redact(e)}; the owner is told")
        rc = EXIT_STOP
    except Exception as e:  # noqa: BLE001 - a crash: no traceback, since a message may hold a k
        print(f"walk_e3 {a.cmd}: CRASH (exit 1): {type(e).__name__}: {redact(e)}")
        rc = EXIT_CRASH
    finally:
        counts = disarm()
        print(audit_line(counts, a))
    return rc


if __name__ == "__main__":
    sys.exit(main())
