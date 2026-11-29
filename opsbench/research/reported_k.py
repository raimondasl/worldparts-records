"""H3b reported runs: the shared reported-k module (H3B-WORKPLAN 2026-10-16, the speed-up under the totals).

One module for what every H3b reported-run wrapper does before it opens a draw: the labeller's (L9,
research/labeller_reported.py), AV-min's reported-k runner (A14) and the E2 runner (E2c). One set of refusal tests
covers it (tests/test_reported_k.py). Standard library only; it imports nothing of the project and draws nothing.

**k lists** (``expected_digest``, ``load_klist``, ``check_k``, ``k_guard``). A reported run names a block and a k-list
file. The file's SHA-256 must equal the expected digest, given either on the command line or in a hashed config (a
JSON file ``{"schema": "h3b-reported-config/1", "klists": {"<block>": "<sha256>"}}`` whose own SHA-256 is given on
the command line). The file must also have its block's layout, and its internal digest must hold where the layout has
one. The list is then the block's list in that file, and every k a run takes must be in it:

    block    census block   file (layout)                           the list in the file
    E3-sub   E3 1000-2999   SUBSAMPLE-H3A.json (h3a/klists.py)      "sub", the paired subsample (an extension file of
                                                                    the same layout is named by its own digest)
    E4       E4 3000-3999   KLISTS-H3B.json (worldparts-h3b-...-v1)  lists.E4["F3/G-ind"], the E4 order (500 k)
    E2-M1    E2 4000-4999   KLISTS-H3B.json                         lists.E2.M1 (250 k)
    E2-M8    E2 4000-4999   KLISTS-H3B.json                         lists.E2.M8, or M1's list when m8_frame is "M1"

``check_k`` refuses a k that is outside its census block or not in the verified list. ``k_guard`` builds a k guard
for a wrapped tool that accepts exactly the run's own k (each already checked against the list), and, where the tool
passes a pickle's SHA-256, only the pickle hashed at the start; it refuses everything else by construction.

**Output root** (``area_root``, ``run_root``, ``job_dir``, ``check_under``). A reported run writes only under
D:/worldparts-data/<area>/reported/<run>, area labeller, avmin or mutation, run one folder name. A job is one folder
under the run root. A path that leaves its root once ``..`` is resolved, or that passes through a link or junction
below the area's reported folder, is refused.

**Provenance** (``git_state``, ``wrapper_identity_errors``, ``RunRecord``, ``inputs_sha256``, ``pinned_errors``,
``load_verified_module``). The git commit and dirty state of the opsbench checkout, the hashes checked, each input
file's SHA-256, the Python version, start and end times, appended to a JSON-lines run record (never overwritten).

**Test switch** (``settings(test=...)``, a function argument, never on a command line): every census block becomes
one development range inside dev-e2 (14000-14999), and the data root a folder outside D:/worldparts-data.
``fake_klists_bytes`` writes fake k-list files of every layout, from k in that range only.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import os
import platform
import re
import subprocess
import sys

DATA_ROOT = "D:/worldparts-data"
REPORTED = "reported"  # D:/worldparts-data/<area>/reported/<run>
AREAS = ("labeller", "avmin", "mutation")
# the reported census blocks (h3a/klists.py BLOCKS; PREREG-H3A 3.1): E3's lists come from H3a's round, E4's and E2's
# from H3b's
CENSUS_BLOCKS = {"E3": (1000, 2999), "E4": (3000, 3999), "E2": (4000, 4999)}
TEST_BLOCK = (14000, 14999)  # dev-e2: the only k the test switch opens
LAYOUT_H3B = "worldparts-h3b-klists-v1"  # klists_h3b.py LAYOUT
DERIVATION_H3A = "worldparts-h3a-klists-v2"  # h3a/klists.py DERIVATION (KLISTS-H3B.json carries it too)
H3A_KLISTS_SHA256 = "7ca044a68494c11eb1ea990a75eac2900fccaf0cb723067e242d699198cdc7fc"  # klists_h3b.py's pin
CONFIG_SCHEMA = "h3b-reported-config/1"
REPORTED_BLOCKS = {
    "E3-sub": dict(census="E3", cell="F3/G-ind", layout="subsample-h3a", path=("sub",)),
    "E4": dict(census="E4", cell="F3/G-ind", layout="klists-h3b", path=("lists", "E4", "F3/G-ind")),
    "E2-M1": dict(census="E2", cell="F3/G-ind", layout="klists-h3b", path=("lists", "E2", "M1")),
    "E2-M8": dict(census="E2", cell="F3/G-ind", layout="klists-h3b", path=("lists", "E2", "M8")),
}
HEX64 = re.compile(r"[0-9a-f]{64}")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")  # a run or job folder name
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"{p}{i}" for p in ("COM", "LPT") for i in range(1, 10)}
EXIT_OK, EXIT_CRASH, EXIT_REFUSED, EXIT_HASH = 0, 1, 2, 3


class Refused(Exception):
    """A reported run that must not start (exit 2)."""


class HashMismatch(Exception):
    """A file that is not the one pinned or named (exit 3)."""


# --------------------------------------------------------------------------------------------------- basics


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def canonical(obj) -> bytes:
    """h3a/klists.py canonical: the bytes an internal ``digest`` is the SHA-256 of."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def norm(p) -> str:
    return os.path.normcase(os.path.abspath(str(p))).replace("\\", "/").rstrip("/")


def real(p) -> str:
    return os.path.normcase(os.path.realpath(str(p))).replace("\\", "/").rstrip("/")


def utc() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_link(p) -> bool:
    isj = getattr(os.path, "isjunction", None)
    return os.path.islink(p) or bool(isj and isj(p))


def settings(test=None) -> dict:
    """The census blocks and the data root: the reported blocks and D:/worldparts-data, or (tests only) one
    development range inside dev-e2 for every block and a data root outside D:/worldparts-data."""
    if test is None:
        return dict(test=False, census=dict(CENSUS_BLOCKS), data_root=DATA_ROOT)
    lo, hi = (int(x) for x in test["block"])
    if not TEST_BLOCK[0] <= lo <= hi <= TEST_BLOCK[1]:
        raise ValueError(f"the test switch opens development k {TEST_BLOCK[0]}-{TEST_BLOCK[1]} only, not {lo}-{hi}")
    root = os.path.abspath(str(test["data_root"])).replace("\\", "/").rstrip("/")
    if norm(root) == norm(DATA_ROOT) or norm(root).startswith(norm(DATA_ROOT) + "/"):
        raise ValueError(f"the test switch writes nowhere under {DATA_ROOT}")
    return dict(test=True, census={n: (lo, hi) for n in CENSUS_BLOCKS}, data_root=root)


# ---------------------------------------------------------------------------------------------------- k lists


def parse_k(text) -> int:
    """One census k, digits only."""
    s = str(text)
    if not re.fullmatch(r"[0-9]{1,6}", s):
        raise Refused(f"--k: one census k in digits, not {s!r}")
    return int(s)


def expected_digest(block, sha256=None, config=None, config_sha256=None):
    """(the k-list file's expected SHA-256, where it came from). Exactly one source: ``sha256`` (the command line), or
    ``config`` whose own SHA-256 must equal ``config_sha256`` and whose ``klists[block]`` is the digest."""
    if (sha256 is None) == (config is None):
        raise Refused("give the k list's digest once: --klists-sha256, or --config with --config-sha256")
    if sha256 is not None:
        if not HEX64.fullmatch(str(sha256)):
            raise Refused("--klists-sha256: 64 lowercase hex digits")
        return str(sha256), dict(source="command line")
    if config_sha256 is None or not HEX64.fullmatch(str(config_sha256)):
        raise Refused("--config-sha256: 64 lowercase hex digits")
    try:
        raw = read_bytes(config)
    except OSError as e:
        raise Refused(f"--config unreadable ({e.__class__.__name__})") from None
    got = sha_bytes(raw)
    if got != config_sha256:
        raise Refused(f"config digest: {config} has SHA-256 {got}, not --config-sha256 {config_sha256}")
    try:
        cfg = json.loads(raw)
        want = cfg["klists"][block] if cfg.get("schema") == CONFIG_SCHEMA else None
    except (ValueError, KeyError, TypeError, AttributeError):
        want = None
    if not isinstance(want, str) or not HEX64.fullmatch(want):
        raise Refused(f"config {config}: no {CONFIG_SCHEMA} digest for block {block}")
    return want, dict(source="config", config=norm(config), config_sha256=got)


def _layout_errors(obj, layout) -> list:
    if not isinstance(obj, dict):
        return ["not a JSON object"]
    errs = []
    if layout == "subsample-h3a":
        if obj.get("status") != "ok" or not isinstance(obj.get("sub"), list) or "klists_sha256" not in obj:
            errs.append("not a finished H3a subsample file (status ok, sub, klists_sha256)")
    elif layout == "klists-h3b":
        if obj.get("layout") != LAYOUT_H3B or obj.get("derivation") != DERIVATION_H3A:
            errs.append(f"layout {obj.get('layout')!r} / derivation {obj.get('derivation')!r} is not {LAYOUT_H3B} "
                        f"/ {DERIVATION_H3A}")
        if obj.get("h3a_klists_sha256") != H3A_KLISTS_SHA256:
            errs.append("not derived by the H3a klists.py pinned in klists_h3b.py")
        body = {k: v for k, v in obj.items() if k != "digest"}
        if obj.get("digest") != sha_bytes(canonical(body)):
            errs.append("its internal digest does not hold (edited after derivation)")
    else:
        errs.append(f"unknown layout {layout}")
    return errs


def _walk(obj, block, spec):
    node = obj
    for key in spec["path"]:
        node = node.get(key) if isinstance(node, dict) else None
    if node is None and block == "E2-M8":  # klists_h3b M8_FRAME "M1": M8 takes M1's list (frames records it)
        fr = ((obj.get("frames") or {}).get("E2") or {}).get("M8")
        if fr == {"same_list_as": "M1"}:
            node = obj["lists"]["E2"].get("M1")
    return node


def load_klist(path, block, expected, st) -> dict:
    """The verified k list of ``block`` in the file ``path``: its SHA-256 equals ``expected``, it has the block's
    layout (and internal digest), and the list is distinct integers inside the block's census range."""
    spec = REPORTED_BLOCKS.get(block)
    if spec is None:
        raise Refused(f"block {block!r} is none of {sorted(REPORTED_BLOCKS)}")
    try:
        raw = read_bytes(path)
    except OSError as e:
        raise Refused(f"k list {path} unreadable ({e.__class__.__name__})") from None
    got = sha_bytes(raw)
    if got != expected:
        raise Refused(f"k-list digest: {path} has SHA-256 {got}, not the expected {expected}")
    try:
        obj = json.loads(raw)
    except ValueError:
        raise Refused(f"k list {path}: not JSON") from None
    errs = _layout_errors(obj, spec["layout"])
    if errs:
        raise Refused(f"k list {path} is not a {spec['layout']} file: " + "; ".join(errs))
    ks = _walk(obj, block, spec)
    if not isinstance(ks, list) or not ks:
        raise Refused(f"k list {path} holds no list for block {block}")
    if not all(isinstance(k, int) and not isinstance(k, bool) for k in ks) or len(set(ks)) != len(ks):
        raise Refused(f"k list {path}, block {block}: not distinct integer k")
    lo, hi = st["census"][spec["census"]]
    if not all(lo <= k <= hi for k in ks):
        raise Refused(f"k list {path}, block {block}: a k outside census block {spec['census']} ({lo}-{hi})")
    return dict(block=block, path=norm(path), sha256=got, layout=spec["layout"], cell=spec["cell"],
                census=spec["census"], census_range=(lo, hi), ks=tuple(ks), set=frozenset(ks), n=len(ks),
                digest=obj.get("digest"))


def check_k(k, kl) -> int:
    """``k`` if it is in the verified list ``kl`` (and so inside its census block); refused otherwise."""
    if not isinstance(k, int) or isinstance(k, bool):
        raise Refused(f"census k {k!r} is not an integer")
    lo, hi = kl["census_range"]
    if not lo <= k <= hi:
        raise Refused(f"census k {k} is outside census block {kl['census']} ({lo}-{hi})")
    if k not in kl["set"]:
        raise Refused(f"census k {k} is not in the verified {kl['block']} list ({kl['sha256'][:12]})")
    return k


def k_guard(kl, ks, task_sha256=None, tag=None, calls=None):
    """A k guard for a wrapped tool: ``guard(k, sha256=None)`` returns ``tag`` for a k in ``ks`` (each checked
    against ``kl`` here) and, when the tool passes a SHA-256 and ``task_sha256`` is set, only for that hash; otherwise
    it raises SystemExit (the tool's own refusal path). ``calls``, a list, receives one entry per call."""
    allowed = frozenset(check_k(int(k), kl) for k in ks)
    tag = tag or f"H3b reported block {kl['block']} (k list sha256 {kl['sha256'][:12]})"

    def guard(k, sha256=None):
        ent = dict(k=None, sha256_given=sha256 is not None, ok=False)
        if calls is not None:
            calls.append(ent)
        try:
            k = int(k)
        except (TypeError, ValueError):
            raise SystemExit(f"reported run: census k {k!r} is not an integer") from None
        ent["k"] = k
        if k not in allowed:
            raise SystemExit(f"reported run: census k {k} is not this run's k (block {kl['block']}, "
                             f"list {kl['sha256'][:12]})")
        if sha256 is not None and task_sha256 is not None and sha256 != task_sha256:
            raise SystemExit(f"reported run: the pickle of census k {k} has SHA-256 {sha256}, not the "
                             f"{task_sha256} hashed at the start")
        ent["ok"] = True
        return tag

    return guard


def ks_named_by_path(path) -> list:
    """The census k a path names: a ``k<digits>`` folder or file, an ``ops-fN-c<k>`` name (the frozen labeller's
    ``census_ks_named`` without --slot). Nothing is opened."""
    ks = []
    for part in re.split(r"[\\/]", str(path)):
        m = re.fullmatch(r"k(\d+)(?:\.\w+)?", part)
        if m:
            ks.append(int(m.group(1)))
        ks += [int(x) for x in re.findall(r"(?<![0-9A-Za-z])ops-f\d-c(\d+)(?!\d)", part)]
    return ks


# ------------------------------------------------------------------------------------------------ output root


def check_name(name, what) -> str:
    s = str(name)
    if not NAME.fullmatch(s) or s.endswith(".") or s.split(".")[0].upper() in WINDOWS_RESERVED:
        raise Refused(f"--{what}: one folder name of letters, digits, '.', '_' and '-', not {s!r}")
    return s


def area_root(area, st) -> str:
    if area not in AREAS:
        raise Refused(f"area {area!r} is none of {AREAS}")
    return f"{st['data_root']}/{area}/{REPORTED}"


def run_root(area, run, st) -> str:
    """D:/worldparts-data/<area>/reported/<run> (in tests, the test's data root)."""
    return f"{area_root(area, st)}/{check_name(run, 'run')}"


def check_under(path, root, depth=None, links_below=None) -> str:
    """``path`` (normalised) if it lies strictly under ``root``, both as written with ``..`` resolved and with every
    link resolved, ``depth`` folders down when given; no existing component from ``links_below`` (default ``root``)
    down to ``path`` may be a link or junction. Refused otherwise."""
    n, r = norm(path), norm(root)
    if not n.startswith(r + "/"):
        raise Refused(f"{path} is not under {root}")
    if not real(path).startswith(real(root) + "/"):
        raise Refused(f"{path} leaves {root} once links are resolved")
    if depth is not None and len(n[len(r) + 1:].split("/")) != depth:
        raise Refused(f"{path} must be {depth} folder(s) under {root}")
    base = norm(links_below) if links_below else r
    if not (r == base or r.startswith(base + "/")):
        raise ValueError(f"links_below {links_below} is not {root} or above it")
    cur = base
    for part in n[len(base) + 1:].split("/"):  # n lies strictly under r, so strictly under base
        cur = f"{cur}/{part}"
        if os.path.lexists(cur) and is_link(cur):
            raise Refused(f"{cur} is a link or junction: a reported run writes through none")
    return n


def job_dir(area, run, job, st) -> tuple:
    """(run root, job folder), as written (case kept): the job is one folder under
    D:/worldparts-data/<area>/reported/<run>."""
    root = run_root(area, run, st)
    out = f"{root}/{check_name(job, 'job')}"
    check_under(out, root, depth=1, links_below=area_root(area, st))
    return root, out


# ------------------------------------------------------------------------------------------------- provenance


def _git(repo, *args):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")  # a read-only look: git status takes no index lock
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=60, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def git_state(repo, paths=()) -> dict:
    """The checkout's commit, whether a tracked file differs from it (``dirty``), the untracked files, and the
    porcelain status lines (all of the checkout, or of ``paths`` only)."""
    head = _git(repo, "rev-parse", "HEAD")
    st = _git(repo, "status", "--porcelain=v1", "--untracked-files=all", *(["--", *paths] if paths else []))
    lines = None if st is None else [ln for ln in st.splitlines() if ln.strip()]
    return dict(repo=norm(repo), commit=head.strip() if head else None,
                dirty=None if lines is None else any(not ln.startswith("??") for ln in lines),
                untracked=None if lines is None else [ln[3:] for ln in lines if ln.startswith("??")][:200],
                status=None if lines is None else lines[:200])


def wrapper_identity_errors(repo, files) -> list:
    """A reported run's code is a commit: the checkout's commit must be readable and none of ``files`` (paths
    relative to the checkout) may differ from it or be untracked."""
    g = git_state(repo, files)
    if g["commit"] is None or g["status"] is None:
        return [f"{repo}: no git commit readable (a reported run's code must be a commit)"]
    if g["status"]:
        return [f"{repo}: uncommitted changes to the wrapper's own files: {g['status']}"]
    return []


def pinned_errors(folder, pins) -> list:
    """Each file of ``pins`` ({name: sha256}) in ``folder`` against its pinned SHA-256."""
    errs = []
    for name, want in pins.items():
        p = os.path.join(folder, name)
        try:
            got = sha256_file(p)
        except OSError as e:
            got = f"unreadable ({e.__class__.__name__})"
        if got != want:
            errs.append(f"{norm(p)}: SHA-256 {got}, pinned {want}")
    return errs


def load_verified_module(path, name, sha256):
    """The module ``name`` from the very bytes whose SHA-256 is checked here (no second read), with __file__ the
    path; registered in sys.modules first (dataclasses look their module up there). HashMismatch otherwise."""
    raw = read_bytes(path)
    got = sha_bytes(raw)
    if got != sha256:
        raise HashMismatch(f"{norm(path)}: SHA-256 {got}, pinned {sha256}")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    exec(compile(raw, path, "exec"), mod.__dict__)
    return mod


def inputs_sha256(paths) -> dict:
    """{normalised path: SHA-256} of each input file."""
    return {norm(p): sha256_file(p) for p in paths}


def python_info() -> dict:
    return dict(version=sys.version.split()[0], full=sys.version, executable=norm(sys.executable),
                implementation=platform.python_implementation(), platform=platform.platform(),
                dont_write_bytecode=bool(sys.dont_write_bytecode), safe_path=bool(getattr(sys.flags, "safe_path", 0)),
                blas_threads={v: os.environ.get(v) for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS",
                                                              "MKL_NUM_THREADS")})


class RunRecord:
    """A JSON-lines run record, appended (never overwritten): one ``start`` line with the provenance, one ``end``
    line with the outcome. A line cut short by a crash is followed by a complete line on the next append."""

    def __init__(self, path):
        self.path = str(path)

    def write(self, rec) -> dict:
        prefix = b""
        if os.path.isfile(self.path):
            data = read_bytes(self.path)
            prefix = b"\n" if data and not data.endswith(b"\n") else b""
        with open(self.path, "ab") as fh:
            fh.write(prefix + (json.dumps(rec, default=str, sort_keys=False) + "\n").encode("utf-8"))
        return rec

    def start(self, **fields) -> dict:
        return self.write(dict(event="start", time_utc=utc(), python=python_info(), **fields))

    def end(self, **fields) -> dict:
        return self.write(dict(event="end", time_utc=utc(), **fields))

    def lines(self) -> list:
        out = []
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as fh:
                for ln in fh:
                    if ln.strip():
                        try:
                            out.append(json.loads(ln))
                        except ValueError:
                            out.append(None)
        return out


# ------------------------------------------------------------------------------------------- tests: fake lists


def fake_klists_bytes(layout, lists, m8_frame="off") -> bytes:
    """Bytes of a fake k-list file in a real layout, for tests: ``lists`` {block: [k]}, every k in dev-e2
    (14000-14999) and nothing else (ValueError). KLISTS-H3B layout: the internal digest holds; M8 as ``m8_frame``
    says ("M1": no list of its own, recorded as M1's)."""
    for b, ks in lists.items():
        if b not in REPORTED_BLOCKS or REPORTED_BLOCKS[b]["layout"] != layout:
            raise ValueError(f"block {b} is not a {layout} block")
        if not all(isinstance(k, int) and TEST_BLOCK[0] <= k <= TEST_BLOCK[1] for k in ks):
            raise ValueError(f"fake lists hold dev-e2 k only ({TEST_BLOCK[0]}-{TEST_BLOCK[1]})")
    if layout == "subsample-h3a":
        obj = dict(status="ok", sub_n=len(lists.get("E3-sub", [])), sub=list(lists.get("E3-sub", [])),
                   klists_digest="0" * 64, klists_sha256="0" * 64, scope_sha256="0" * 64, note="test file")
    elif layout == "klists-h3b":
        tree = {}
        for b, ks in lists.items():
            _, purpose, stratum = REPORTED_BLOCKS[b]["path"]
            tree.setdefault(purpose, {})[stratum] = list(ks)
        frames = {p: {s: dict(cell="F3/G-ind", n=len(v)) for s, v in d.items()} for p, d in tree.items()}
        if m8_frame == "M1":
            frames.setdefault("E2", {})["M8"] = dict(same_list_as="M1")
        obj = dict(layout=LAYOUT_H3B, derivation=DERIVATION_H3A, h3a_klists_sha256=H3A_KLISTS_SHA256, chain="test",
                   round=0, m8_frame=m8_frame, frames=frames, lists=tree,
                   sizes={p: {s: len(v) for s, v in d.items()} for p, d in tree.items()})
        obj["digest"] = sha_bytes(canonical(obj))
    else:
        raise ValueError(f"unknown layout {layout}")
    return (json.dumps(obj, indent=1, ensure_ascii=True) + "\n").encode("ascii")
