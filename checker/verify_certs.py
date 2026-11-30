"""Layer 2 of the standalone checker: re-run water-plant certificates with the frozen labeller's own verify().

    python -B -I -X utf8 checker/verify_certs.py --list checker/water-certificates.txt \\
        [--data-root data] [--expect LIST | --no-expect] [--exports my-exports] [--report report.json]

Each certificate records which labeller package wrote it (the SHA-256 of its labeller.py) and which source tree of
the simulator, generators and grader it used. For each certificate this program:

1. hashes the certificate file and compares the hash with a list: by default ``certificates.sha256`` beside this
   file (the 638 released certificates, by their path under the data root), or the list given with ``--expect``;
   ``--no-expect`` skips this, and the output then says that an edited certificate could pass;
2. maps the certificate's absolute paths, and the file name in its ``twin_of`` field, to files with exact letter
   case (``pathmap.py``), and refuses a link or junction on those paths, in the bundle folder and in the source
   tree's three code folders;
3. refuses the certificate if it lacks any of the four input hashes (bundle files, historian, source pins, rule
   file of the families), or if it is a sub-minimum certificate without its role fields, unless its own hash
   matched the list; refuses a role name that the frozen code does not know (``KNOWN_ROLES``);
4. compares each package rule file whose hash the certificate records with that hash, and the source tree's
   ``.census-commit`` with the commit the certificate records;
5. hashes the whole-world pickle and refuses to go on unless the hash equals the certificate's;
6. loads the frozen ``labeller.py`` of that package from bytes whose SHA-256 equals the certificate's record;
7. calls that file's own ``verify()``, which re-simulates the certificate's world and the whole world, recomputes
   the agreement number (KL), the membership tests and the grades, and compares them with the certificate;
8. compares more recomputed numbers with the recorded ones than ``verify()`` does;
9. prints the recomputed numbers next to the recorded ones, and PASS or FAIL with the reasons;
10. with ``--exports``, writes both worlds' exports for the certificate (``exports.py``).

Certificates are grouped by package and source tree. Each group runs in its own Python process, one after the
other, because a process can import only one version of the simulator.

What the program changes in the frozen labeller and in Python, in the checking process only (no file is edited):

* ``check_existing_census_k`` is replaced. The frozen guard refuses every whole world whose census number k is below
  10000: during the study, the labeller was not allowed to read the census that the results report. The replacement
  accepts a k below 10000 only if all three hold: (a) the certificate's own draw id and frozen pickle path name
  exactly one census k, and it is this k; (b) the pickle hash that the labeller passes, if any, is the certificate's;
  (c) this program has already hashed the mapped pickle file and found that hash. Every other k below 10000 is
  refused. For k of 10000 and above, the replacement calls the frozen guard unchanged.
* ``precheck_pickle`` (in the packages that have it) is wrapped. ``verify()`` calls it with the mapped pickle path.
  The wrapper accepts only that path, only after this program has hashed the file, and runs the frozen function on
  the path as the certificate records it. So the folder names above the data root play no part in the census
  numbers it reads.
* ``_verify_inputs`` is wrapped: before the frozen function runs, the certificate's three paths (pickle, bundle,
  source tree) and its ``twin_of`` name are replaced in memory by their exact-case versions. The frozen function
  then does all of its own checks. The wrapper also checks that the certificate ``verify()`` read is the one this
  program hashed.
* ``git_status`` is replaced by a function that runs nothing and returns None (what the frozen function returns
  when git fails). Its result is information only. An audit hook refuses every attempt to start another program
  in the checking process.
* ``Evaluator.report``, ``cross_grade`` and ``member_flags`` are wrapped to record what they return, for the report
  and the exports. They return exactly what the frozen functions return.
* ``pickle.load`` and ``pickle.loads`` are replaced by versions that unpickle only bytes whose SHA-256 is the
  certificate's whole-world hash, after this program has checked that hash. Python's unpickler classes are replaced
  by versions whose ``load()`` refuses a subclass, an unpickler given its own ``find_class`` or
  ``persistent_load``, and a class whose ``find_class`` or ``persistent_load`` was replaced. An audit hook refuses
  every other unpickling that looks up a class or function through Python's own unpicklers (the audit event
  ``pickle.find_class``), a second import of ``pickle`` or ``_pickle``, and the opening of any file whose name ends
  in .pkl, .pickle, .pck or .pcl, in any letter case, or of an 8.3 short name ending in .pic, other than the hashed
  one.
* The source tree is not put on the import path. A finder placed first on ``sys.meta_path`` serves the packages
  ``generators``, ``validation`` and ``opsim`` of the source tree, from their .py files only. Nothing else in the
  source tree can be imported, and no compiled file in it is ever run.
* Python's bytecode cache points at a new, empty temporary folder (``-X pycache_prefix``), and nothing is written
  there (``-B``). So every module that has a .py file is compiled from that file.

Exit status: 0 if every certificate passes, 1 if any fails, 2 for an error in the command line.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ[_v] = "1"

import sys  # noqa: E402

sys.dont_write_bytecode = True  # never write __pycache__ beside a frozen package or source tree

import _pickle  # noqa: E402
import argparse  # noqa: E402
import collections  # noqa: E402
import csv  # noqa: E402
import hashlib  # noqa: E402
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402
import inspect  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import pickle  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_own(name):
    """One of the checker's own modules (``pathmap``, ``exports``), compiled from the bytes of its .py file beside
    this one. It is never looked up on the import path, and no compiled file (``__pycache__``) is ever read for it,
    so no module of that name elsewhere can stand in for it."""
    path = os.path.join(HERE, name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    with open(path, "rb") as fh:
        raw = fh.read()
    exec(compile(raw, path, "exec"), mod.__dict__)  # noqa: S102 - the checker's own file, never its bytecode
    return mod


pathmap = _load_own("pathmap")

SCHEMA_CERT = "labeller-cert/1"
SCHEMA_REPORT = "worldparts-layer2-report/4"
DEFAULT_EXPECT = os.path.join(HERE, "certificates.sha256")  # the released certificates, by their release path
NO_EXPECT_WARNING = ("certificate hashes are not checked (--no-expect): a certificate whose role list or hash fields "
                     "were edited could pass")
# The role names the frozen labeller writes and reads, and what verify_submin checks for each (README, "Roles").
# The four tuples are the frozen module's own constants; the checker compares them with the package's.
ROLE_CONSTANTS = dict(CLASS_ROLES=("best-disjoint", "best-tol-dependent", "w-hat", "best-overlapping"),
                      INTERIOR_ROLES=("interior-hi", "interior-lo"),
                      TWIN_WORLD_ROLES=("threshold-world", "interior-twin-world"),
                      TWIN_ROLES=("threshold-twin", "interior-twin"))
KNOWN_ROLES = frozenset(sum(ROLE_CONSTANTS.values(), ()) + (
    "reading-best-disjoint", "reading-best-tol-dependent", "reading-best-overlapping", "gold-near-candidate"))
KL_KEYS = ("kl", "kl_pilot", "kl_unprofiled")
REL_TOL = 1e-9  # the frozen verify()'s own tolerance on KL
PICKLE_SUFFIXES = (".pkl", ".pickle", ".pck", ".pcl")  # compared in lower case
INPUT_HASHES = (("w_star", "bundle_sha256"), ("w_star", "historian_sha256"), ("hashes", "source_pins_digest"),
                ("hashes", "families_sha256"))
# the package rule files whose hash a certificate may record: (where the certificate records it, the frozen module's
# constant that names the file)
RULE_FILES = ((("hashes", "allowlist_sha256"), "ALLOWLIST_PATH"), (("hashes", "families_sha256"), "FAMILIES_PATH"),
              (("hashes", "documented_sha256"), "DOCUMENTED_PATH"), (("hashes", "cited_sha256"), "CITED_PATH"),
              (("submin_sha256",), "SUBMIN_PATH"))
TREE_PACKAGES = ("generators", "validation", "opsim")  # the only packages a source tree provides
COMPILED_SUFFIXES = tuple(sorted({".pyc", ".pyo", *(s.lower() for s in importlib.machinery.EXTENSION_SUFFIXES)}))
INDEX_FIELDS = ("certificate_path", "certificate_sha256", "export_file", "export_sha256", "export_bytes", "layer2")
EXPORT_NAME = re.compile(r"[0-9a-f]{16}\.json\.gz")


# ===================================================================================================== utilities


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def norm(p):
    """An absolute path for comparisons that follow the operating system (letter case ignored on Windows)."""
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/")


def exact_abs(p):
    """An absolute path with forward slashes, letter case as given: for comparisons that must be exact everywhere."""
    return os.path.abspath(p).replace("\\", "/")


def idle_priority():
    """The lowest scheduling priority, so the check never slows a machine that is in use."""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            k32.SetPriorityClass(k32.GetCurrentProcess(), 0x40)  # IDLE_PRIORITY_CLASS
        else:
            os.nice(19 - os.nice(0))
    except Exception:  # noqa: BLE001 - priority is a courtesy, not a check
        pass


def census_ks(text):
    """The census k that a path or draw id names: a ``k<digits>`` part, or ``ops-fN-c<k>`` (the frozen labeller's
    ``census_ks_named``, without a --slot)."""
    ks = []
    for part in re.split(r"[\\/]", str(text)):
        m = re.fullmatch(r"k(\d+)(?:\.\w+)?", part)
        if m:
            ks.append(int(m.group(1)))
        ks += [int(x) for x in re.findall(r"(?<![0-9A-Za-z])ops-f\d-c(\d+)(?!\d)", part)]
    return ks


def rel_diff(a, b):
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return None
    if a == b:
        return 0.0
    if not (math.isfinite(a) and math.isfinite(b)):
        return float("inf")
    return abs(a - b) / max(abs(a), 1e-300)


def fmt(v):
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)


def walk_no_links(top):
    """(files, links): every file below folder ``top``, and every link or junction below it, which is listed but
    never entered. So a junction loop cannot make the walk run on, and no file is reached through a link."""
    files, links, stack = [], [], [top]
    while stack:
        d = stack.pop()
        with os.scandir(d) as it:
            entries = sorted(it, key=lambda e: e.name)
        for e in entries:
            p = os.path.join(d, e.name)
            if pathmap.is_link(p):
                links.append(p.replace("\\", "/"))
            elif e.is_dir(follow_symlinks=False):
                stack.append(p)
            else:
                files.append(p)
    return sorted(files), sorted(links)


def read_expect(path, data_root=None):
    """{absolute path: sha256} from a sha256sum-style list. Paths are relative to the list's folder; with
    ``data_root`` (the checker's own certificates.sha256), each path is a release path, ``data/...``, read under the
    data root. Paths keep their letter case and are compared exactly. Raises ValueError on a line that is not in
    that format, and on a list that gives one path two different hashes."""
    out, line_of_path = {}, {}
    base = os.path.dirname(os.path.abspath(path))
    with open(path, encoding="utf-8") as fh:
        for i, ln in enumerate(fh, 1):
            ln = ln.rstrip("\n")
            if not ln.strip() or ln.startswith("#"):
                continue
            m = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", ln)
            if not m:
                raise ValueError(f"line {i} is not a sha256sum line: {ln[:80]!r}")
            h, p = m.group(1), m.group(2)
            if data_root is not None:
                if not p.startswith("data/") or ".." in p.split("/"):
                    raise ValueError(f"line {i} names {p!r}, which is not a release path data/...")
                key = exact_abs(os.path.join(data_root, p[5:]))
            else:
                key = exact_abs(p if os.path.isabs(p) else os.path.join(base, p))
            if key in out and out[key] != h:
                raise ValueError(f"line {i} gives {p!r} the hash {h}, but line {line_of_path[key]} gives it "
                                 f"{out[key]}: the list contradicts itself")
            out.setdefault(key, h)
            line_of_path.setdefault(key, i)
    return out


def release_path(path, data_root):
    """The certificate's path in the release layout (data/...) when it lies under the data root."""
    a, r = norm(path), norm(data_root)
    if a.startswith(r + "/"):
        return "data/" + os.path.relpath(os.path.abspath(path), os.path.abspath(data_root)).replace("\\", "/")
    return os.path.abspath(path).replace("\\", "/")


# ======================================================================================================== driver


def under_data_root(p, data_root):
    """The path of ``p`` relative to the data root when ``p`` lies below it (letter case as given), else None."""
    a, r = norm(p), norm(data_root)
    if not a.startswith(r + "/"):
        return None
    return os.path.relpath(os.path.abspath(p), os.path.abspath(data_root)).replace("\\", "/")


def collect(args):
    """[(certificate path, error or None)]. Paths in a --list, and certificate files and folders named on the command
    line that lie below the data root, are resolved under the data root with exact case. A folder is searched for
    *.json files without entering links or junctions."""
    out = []
    for p in args.certs:
        rel = under_data_root(p, args.data_root)
        if rel is not None:
            try:
                p = pathmap.exact_case_join(args.data_root, rel)
            except pathmap.PathMapError as e:
                out.append((os.path.join(args.data_root, rel), f"path map: {e}"))
                continue
        if os.path.isdir(p):
            files, _ = walk_no_links(p)
            out += [(f, None) for f in files if f.endswith(".json")]
        else:
            out.append((p, None))
    for lst in args.list or []:
        with open(lst, encoding="utf-8") as fh:
            for ln in fh:
                ln = ln.strip()
                if not ln or ln.startswith("#"):
                    continue
                rel = ln[5:] if ln.startswith("data/") else ln
                if os.path.isabs(rel):
                    out.append((rel, None))
                    continue
                try:
                    out.append((pathmap.exact_case_join(args.data_root, rel), None))
                except pathmap.PathMapError as e:
                    out.append((os.path.join(args.data_root, rel), f"path map: {e}"))
    # one entry per certificate: below the data root the paths now have their exact case, so two spellings are two
    # entries (the wrong one fails); outside it, spellings that the operating system takes as one file are one entry
    seen, res = set(), []
    for p, err in out:
        k = (exact_abs(p) if err or under_data_root(p, args.data_root) is not None else norm(p), err is not None)
        if k not in seen:
            seen.add(k)
            res.append((os.path.abspath(p), err))
    return res[: args.limit] if args.limit else res


def move_hits(cert, pm, hits):
    """Count, in ``hits``, the --move folders that this certificate's three paths lie in."""
    ws = cert.get("w_star") if isinstance(cert.get("w_star"), dict) else {}
    loc = ws.get("locator") if isinstance(ws.get("locator"), dict) else {}
    for val in (loc.get("path"), ws.get("bundle_dir"), ws.get("source_root")):
        if isinstance(val, str) and val:
            try:
                folder = pm.move_for(pm.relative(val)[0])
            except pathmap.PathMapError:
                folder = None
            if folder is not None:
                hits[folder] += 1


def plan_groups(paths, args, pm, expect):
    """Read each certificate once; group the readable ones by (package hash, mapped source tree).
    Returns (groups, early failures, {--move folder: paths of the certificates that lie in it})."""
    groups = collections.OrderedDict()
    early = []  # certificates that fail before any frozen code runs
    hits = collections.Counter()
    expect_lower = {k.lower(): k for k in expect} if expect is not None else {}
    for item in paths:
        p, err = item if isinstance(item, tuple) else (item, None)
        rec = dict(cert=p.replace("\\", "/"), release_path=release_path(p, args.data_root))
        if err:
            early.append(dict(rec, ok=False, failures=[f"cannot read the certificate: {err}"]))
            continue
        try:
            rec["sha256"] = sha256_file(p)
            with open(p, encoding="utf-8") as fh:
                cert = json.load(fh)
        except (OSError, ValueError) as e:
            early.append(dict(rec, ok=False, failures=[f"cannot read the certificate: {e}"]))
            continue
        if isinstance(cert, dict):
            move_hits(cert, pm, hits)
        if expect is not None:
            key = exact_abs(p)
            want = expect.get(key)
            rec["expected_sha256"] = want
            if want is None:
                near = expect_lower.get(key.lower())
                hint = f" (the list names {near!r}, which differs in letter case)" if near else ""
                if args.expect_mode == "default":
                    msg = ("the certificate is not in checker/certificates.sha256, the list of the released "
                           "certificates by their path under the data folder" + hint + "; for another file, give "
                           "your own list with --expect, or use --no-expect")
                else:
                    msg = "the certificate is not in the --expect list" + hint
                early.append(dict(rec, ok=False, failures=[msg]))
                continue
            if want != rec["sha256"]:
                early.append(dict(rec, ok=False, failures=[f"certificate SHA-256 {rec['sha256']} is not the "
                                                            f"expected {want}"]))
                continue
        if not isinstance(cert, dict) or cert.get("schema") != SCHEMA_CERT:
            schema = cert.get("schema") if isinstance(cert, dict) else None
            early.append(dict(rec, ok=False, failures=[f"schema {schema!r} is not {SCHEMA_CERT!r}"]))
            continue
        lab_sha = (cert.get("hashes") or {}).get("labeller_sha256") or ""
        src = (cert.get("w_star") or {}).get("source_root")
        if not re.fullmatch(r"[0-9a-f]{64}", lab_sha) or not src:
            early.append(dict(rec, ok=False, failures=["the certificate names no labeller hash or no source tree"]))
            continue
        try:
            src_path = pm.resolve(src, "w_star.source_root")
        except pathmap.PathMapError as e:
            early.append(dict(rec, ok=False, failures=[f"source tree: {e}"]))
            continue
        groups.setdefault((lab_sha, src_path), []).append(rec)
    return groups, early, hits


def make_job(args, lab_sha, src_path, recs, expect_given, pycache_prefix):
    """The job file a worker process reads."""
    return dict(lab_sha=lab_sha, src=src_path, pkg_root=args.pkg_root, data_root=args.data_root,
                locators=args.locators, moves=dict(args.move or []), exports=args.exports,
                certs=[r["cert"] for r in recs], expect={r["cert"]: r.get("expected_sha256") for r in recs},
                planned={r["cert"]: r.get("sha256") for r in recs}, expect_given=expect_given,
                pycache_prefix=pycache_prefix)


def worker_flags(pycache_prefix):
    """The interpreter flags of a worker: no bytecode written (-B), no bytecode read from beside any source file
    (an empty bytecode cache folder), isolated mode (-I), UTF-8 mode."""
    return ["-B", "-I", "-X", "utf8", "-X", f"pycache_prefix={pycache_prefix}"]


def run_group(args, lab_sha, src_path, recs, expect_given):
    with tempfile.TemporaryDirectory(prefix="layer2-") as tmp:
        pyc = os.path.join(tmp, "pycache")
        os.makedirs(pyc)
        job = make_job(args, lab_sha, src_path, recs, expect_given, pyc)
        jf, of = os.path.join(tmp, "job.json"), os.path.join(tmp, "out.jsonl")
        with open(jf, "w", encoding="utf-8") as fh:
            json.dump(job, fh)
        # git: the worker starts no program (git_status is replaced, and an audit hook refuses any start); should git
        # still run, it finds an empty repository folder and empty configuration files, never a tree's own .git
        empty_dir, empty_cfg = os.path.join(tmp, "git-empty"), os.path.join(tmp, "git-empty-config")
        os.makedirs(empty_dir)
        open(empty_cfg, "w").close()
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                   PYTHONDONTWRITEBYTECODE="1", GIT_DIR=empty_dir, GIT_CONFIG_GLOBAL=empty_cfg,
                   GIT_CONFIG_SYSTEM=empty_cfg, GIT_CONFIG_NOSYSTEM="1")
        cmd = [sys.executable, *worker_flags(pyc), os.path.abspath(__file__), "--worker", jf, of]
        t0 = time.perf_counter()
        errf = os.path.join(tmp, "stderr.txt")
        results, pos, end_info = [], 0, None
        with open(errf, "w", encoding="utf-8") as err:
            proc = subprocess.Popen(cmd, env=env, cwd=tmp, stdout=subprocess.DEVNULL, stderr=err)
            while True:  # print each result as the worker writes it
                done = proc.poll() is not None
                if os.path.exists(of):
                    with open(of, "rb") as fh:
                        fh.seek(pos)
                        chunk = fh.read()
                    end = chunk.rfind(b"\n") + 1  # complete lines only
                    for ln in chunk[:end].decode("utf-8").splitlines():
                        if not ln.strip():
                            continue
                        obj = json.loads(ln)
                        if "worker_end" in obj:
                            end_info = obj["worker_end"]
                            continue
                        results.append(obj)
                        print(line_of(results[-1]), flush=True)
                    pos += end
                if done:
                    break
                time.sleep(0.5)
        wall = time.perf_counter() - t0
        with open(errf, encoding="utf-8", errors="replace") as fh:
            stderr = fh.read()
        pyc_files = sum(len(fs) for _, _, fs in os.walk(pyc))
    seen = {r["cert"] for r in results}
    for r in recs:
        if r["cert"] not in seen:
            tail = stderr.strip().splitlines()[-6:]
            results.append(dict(r, ok=False, failures=[f"the worker process ended (exit {proc.returncode}) before "
                                                       f"this certificate: {' | '.join(tail)}"]))
            print(line_of(results[-1]), flush=True)
    return results, dict(package=lab_sha[:12], source_tree=src_path, certificates=len(recs), wall_s=wall,
                         worker_exit=proc.returncode, worker_stderr_tail=stderr[-2000:],
                         bytecode_cache=dict(folder="a new empty temporary folder, deleted after the group",
                                             files_after=pyc_files, worker_end=end_info))


def either_bar_only(iso):
    """{"recomputed": [pumps], "recorded": [pumps]}: the pumps of a certificate's ISO 9906 grade 2B rows that pass on
    the either-bar reading but not on the both-bars reading, as recomputed and as recorded. A reading the
    certificate does not record (None) counts as neither."""
    out = dict(recomputed=[], recorded=[])
    for u, v in sorted((iso or {}).items()):
        for k in ("recomputed", "recorded"):
            if (v.get("either_bar") or {}).get(k) is True and (v.get("both_bars") or {}).get(k) is False:
                out[k].append(u)
    return out


def line_of(r):
    head = "PASS" if r["ok"] else "FAIL"
    parts = [f"{head}  {r['release_path']}"]
    cmp_ = r.get("compare") or {}
    if "kl" in cmp_:
        c = cmp_["kl"]
        parts.append(f"KL {fmt(c['recomputed'])} (recorded {fmt(c['recorded'])})")
    if "power" in cmp_:
        c = cmp_["power"]
        parts.append(f"power {fmt(c['recomputed'])} (recorded {fmt(c['recorded'])})")
    g = r.get("grades_same")
    if g is not None:
        parts.append("grades " + ("as recorded" if g else "DIFFER"))
    if r.get("member") is not None:
        parts.append("member " + ("yes" if r["member"] else "NO"))
    only = either_bar_only(r.get("iso9906_2B"))
    if only["recomputed"] or only["recorded"]:
        parts.append(f"ISO 9906 2B passes on the either-bar reading only, not on both bars: "
                     f"{', '.join(only['recomputed']) or 'none'} as recomputed, "
                     f"{', '.join(only['recorded']) or 'none'} as recorded")
    s = "; ".join(parts)
    if not r["ok"]:
        s += "\n      reason: " + " | ".join(r.get("failures") or ["unknown"])
    return s


def read_index(path):
    """{certificate path: row} of an INDEX.csv that this program wrote (CSV with quoted fields where needed).
    Raises ValueError if the file is not in that format."""
    rows = {}
    with open(path, encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        header = next(rd, None)
        if header is None:
            return rows
        if header != list(INDEX_FIELDS):
            raise ValueError("its first line is not the header this checker writes")
        for row in rd:
            if not row:
                continue
            if len(row) != len(INDEX_FIELDS):
                raise ValueError(f"line {rd.line_num} has {len(row)} fields, not {len(INDEX_FIELDS)}")
            if row[2] and not (EXPORT_NAME.fullmatch(row[2]) and re.fullmatch(r"[0-9a-f]{64}", row[3])):
                raise ValueError(f"line {rd.line_num} names {row[2]!r} with hash {row[3]!r}, which is not an export "
                                 "file this checker writes")
            if row[0] in rows:
                raise ValueError(f"line {rd.line_num} repeats the certificate {row[0]!r}")
            rows[row[0]] = row
    return rows


def write_index(args, results):
    """INDEX.csv and SHA256SUMS of the exports folder, sorted by certificate path.

    INDEX.csv is written with the csv module, so a field that holds a comma or a quote is quoted. Every certificate
    checked in this run gets a new row. If the run wrote its export, the row names that file and says PASS or FAIL.
    If the run wrote no export for it (it failed before its export), the row's export columns are empty, and an
    older export file of that certificate is deleted unless another row names it. Rows of certificates not checked
    in this run are kept, so a run on a few certificates updates the index instead of shrinking it. SHA256SUMS lists
    every export file that INDEX.csv names, as ``<hash>  <file name>``; export file names hold only hex digits and
    ``.json.gz``. Each file is hashed again for SHA256SUMS, also those of rows from earlier runs, so SHA256SUMS
    always gives the files as they are now. A file that no longer has the hash its INDEX.csv row records, or that
    is missing, is reported (and a missing file gets no SHA256SUMS line). Returns (rows, export files deleted,
    [(file, what changed)])."""
    path = os.path.join(args.exports, "INDEX.csv")
    rows = read_index(path) if os.path.exists(path) else {}
    stale = []
    for r in results:
        key = r["release_path"]
        verdict = "PASS" if r["ok"] else "FAIL"
        if r.get("export"):
            e = r["export"]
            rows[key] = [key, r["sha256"], e["file"], e["sha256"], str(e["bytes"]), verdict]
        else:
            old = rows.get(key)
            if old and old[2]:
                stale.append(old[2])
            rows[key] = [key, r.get("sha256") or "", "", "", "", verdict]
    named = {row[2] for row in rows.values() if row[2]}
    deleted = []
    for name in sorted(set(stale) - named):
        p = os.path.join(args.exports, name)
        if EXPORT_NAME.fullmatch(name) and os.path.isfile(p):
            os.remove(p)
            deleted.append(name)
    os.makedirs(args.exports, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(INDEX_FIELDS)
        for k in sorted(rows):
            w.writerow(rows[k])
    sums, changed = [], []
    for name, digest in sorted({(row[2], row[3]) for row in rows.values() if row[2]}):
        p = os.path.join(args.exports, name)
        if not os.path.isfile(p):
            changed.append((name, "missing: INDEX.csv names it, but the exports folder has no such file"))
            continue
        now = sha256_file(p)
        if now != digest:
            changed.append((name, f"SHA-256 {now}, not the {digest} that INDEX.csv records"))
        sums.append((name, now))
    with open(os.path.join(args.exports, "SHA256SUMS"), "w", encoding="utf-8", newline="\n") as fh:
        for name, digest in sums:
            fh.write(f"{digest}  {name}\n")
    return len(rows), deleted, changed


def compare_released(args, results):
    """Each export this run wrote, against the line of the same file name in the released SHA256SUMS (information
    only: on another platform, or with other library versions, some bytes may differ). None if there is no list."""
    p = os.path.join(args.released_exports, "SHA256SUMS")
    if not os.path.isfile(p) or norm(args.released_exports) == norm(args.exports):
        return None
    released = {}
    with open(p, encoding="utf-8") as fh:
        for ln in fh:
            m = re.fullmatch(r"([0-9a-f]{64}) [ *](\S+)\n?", ln)
            if m:
                released[m.group(2)] = m.group(1)
    out = dict(list=p.replace("\\", "/"), equal=0, differ=[], not_listed=[])
    for r in results:
        e = r.get("export")
        if not e:
            continue
        want = released.get(e["file"])
        if want is None:
            out["not_listed"].append(e["file"])
        elif want == e["sha256"]:
            out["equal"] += 1
        else:
            out["differ"].append(e["file"])
    return out


def _move_arg(s):
    rel, sep, d = s.partition("=")
    rel = rel.strip().replace("\\", "/").strip("/")
    if not sep or not rel or not d.strip():
        raise argparse.ArgumentTypeError(f"{s!r} is not REL=DIR (a data-root folder, '=', a folder)")
    return rel, d


def _positive(s):
    try:
        n = int(s)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{s!r} is not a whole number") from None
    if n < 1:
        raise argparse.ArgumentTypeError(f"{s!r} is not at least 1")
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description="Layer 2 of the standalone checker (see the module text).")
    ap.add_argument("certs", nargs="*", help="certificate files, or folders searched for *.json")
    ap.add_argument("--list", action="append", help="a file of certificate paths, one per line (relative to the "
                                                    "data root, a leading data/ allowed)")
    ap.add_argument("--data-root", default=os.path.join(os.path.dirname(HERE), "data"),
                    help="the folder that holds the paths the certificates name (default: data/ beside checker/)")
    ap.add_argument("--pkg-root", default=None, help="the frozen labeller packages (default: <data root>/labeller/pkg)")
    ap.add_argument("--move", action="append", type=_move_arg, metavar="REL=DIR",
                    help="look up the data-root folder REL in DIR instead (e.g. census/src-6613304=<tree>)")
    ap.add_argument("--locators", default=pathmap.LOCATORS_PATH)
    ap.add_argument("--expect", default=None, help="sha256sum-style list; a certificate must be in it with its hash "
                                                   "(default: checker/certificates.sha256, read under the data root)")
    ap.add_argument("--no-expect", action="store_true", help="check no certificate hash (an edited certificate "
                                                             "could then pass)")
    ap.add_argument("--exports", default=None, help="write both worlds' exports here (one .json.gz each)")
    ap.add_argument("--released-exports", default=None, help="the released exports, whose SHA256SUMS the new "
                                                             "exports are compared with (default: <data root>/exports)")
    ap.add_argument("--report", default=None, help="write the full report here (JSON)")
    ap.add_argument("--limit", type=_positive, default=None)
    ap.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.worker:
        return worker(*a.worker)
    idle_priority()
    a.data_root = os.path.abspath(a.data_root)
    if not os.path.isdir(a.data_root):
        ap.error(f"--data-root {a.data_root}: no such folder")
    a.pkg_root = os.path.abspath(a.pkg_root or os.path.join(a.data_root, "labeller", "pkg"))
    if not os.path.isdir(a.pkg_root):
        ap.error(f"--pkg-root {a.pkg_root}: no such folder")
    a.locators = os.path.abspath(a.locators)
    try:
        table, names = pathmap.load_table(a.locators), pathmap.load_names(a.locators)
    except (OSError, ValueError, KeyError, pathmap.PathMapError) as e:
        ap.error(f"--locators {a.locators}: {e}")
    moves = []
    for rel, d in a.move or []:
        if not os.path.isdir(d):
            ap.error(f"--move {rel}={d}: no such folder")
        if any(rel == r for r, _ in moves):
            ap.error(f"--move {rel}=...: this folder is given twice")
        moves.append((rel, os.path.abspath(d)))  # absolute, because the worker runs in another folder
    a.move = moves
    if a.exports:
        a.exports = os.path.abspath(a.exports)
        if os.path.exists(a.exports) and not os.path.isdir(a.exports):
            ap.error(f"--exports {a.exports}: not a folder")
        idx = os.path.join(a.exports, "INDEX.csv")
        if os.path.exists(idx):
            try:
                read_index(idx)
            except (OSError, ValueError, csv.Error) as e:
                ap.error(f"--exports {a.exports}: INDEX.csv: {e}; use a new folder")
    if a.report:
        if os.path.isdir(a.report):
            ap.error(f"--report {a.report}: this is a folder; name a file")
        if not os.path.isdir(os.path.dirname(os.path.abspath(a.report))):
            ap.error(f"--report {a.report}: its folder does not exist")
    for p in a.certs:
        if not os.path.exists(p):
            ap.error(f"{p}: no such file or folder")
    for lst in a.list or []:
        if not os.path.isfile(lst):
            ap.error(f"--list {lst}: no such file")
    a.released_exports = os.path.abspath(a.released_exports or os.path.join(a.data_root, "exports"))
    expect = None
    if a.expect and a.no_expect:
        ap.error("--expect and --no-expect: give one of them, or neither (the default list)")
    if a.no_expect:
        a.expect_mode = "none"
    elif a.expect and not (os.path.isfile(a.expect) and os.path.isfile(DEFAULT_EXPECT)
                           and os.path.samefile(a.expect, DEFAULT_EXPECT)):
        a.expect_mode = "given"
    else:  # the checker's own list, also when --expect names it
        a.expect_mode, a.expect = "default", DEFAULT_EXPECT
        if not os.path.isfile(DEFAULT_EXPECT):
            ap.error(f"{DEFAULT_EXPECT}: the checker's list of certificate hashes is missing; give --expect, or "
                     "--no-expect")
    if a.expect_mode != "none":
        try:
            expect = read_expect(a.expect, a.data_root if a.expect_mode == "default" else None)
        except (OSError, ValueError) as e:
            ap.error(f"--expect {a.expect}: {e}")
    expect_info = dict(mode=a.expect_mode, list=None if expect is None else os.path.abspath(a.expect).replace(
        "\\", "/"), lines=None if expect is None else len(expect),
        read_under=a.data_root.replace("\\", "/") if a.expect_mode == "default" else None,
        warning=NO_EXPECT_WARNING if expect is None else None)
    paths = collect(a)
    if not paths:
        ap.error("no certificate given")
    pm = pathmap.PathMap(a.data_root, table, dict(a.move), names)
    t0 = time.perf_counter()
    groups, results, hits = plan_groups(paths, a, pm, expect)
    for rel, d in a.move:
        if not hits.get(rel):
            ap.error(f"--move {rel}={d}: no path of the given certificates lies in the data-root folder {rel!r} "
                     "(its name must match with exact letter case)")
    if expect is None:
        print(f"WARNING: {NO_EXPECT_WARNING}", flush=True)
    else:
        print(f"-- certificate hashes: each certificate must be in {expect_info['list']} ({len(expect)} lines"
              + (", read under the data root)" if a.expect_mode == "default" else ")"), flush=True)
    if results:
        print(f"-- {len(results)} certificate(s) failed before any frozen code ran", flush=True)
        for r in results:
            print(line_of(r), flush=True)
    runs = []
    for (lab_sha, src), recs in groups.items():
        print(f"-- package {lab_sha[:12]}, source tree {src}: {len(recs)} certificate(s)", flush=True)
        res, info = run_group(a, lab_sha, src, recs, expect is not None)
        runs.append(info)
        results += res
    wall = time.perf_counter() - t0
    n_ok = sum(1 for r in results if r["ok"])
    n_idx, deleted, changed = write_index(a, results) if a.exports else (0, [], [])
    for name, what in changed:
        print(f"WARNING: export {name}, kept from an earlier run: {what}", flush=True)
    released = compare_released(a, results) if a.exports else None
    if released is not None:
        print(f"-- exports compared with {released['list']}: {released['equal']} the same, "
              f"{len(released['differ'])} different, {len(released['not_listed'])} not listed (information only)",
              flush=True)
    iso_only = {k: [r["release_path"] for r in results if either_bar_only(r.get("iso9906_2B"))[k]]
                for k in ("recomputed", "recorded")}
    summary = (f"checked {len(results)} certificate(s): {n_ok} pass, {len(results) - n_ok} fail; "
               f"{len(runs)} group(s); {wall:.1f} s" + (f"; {n_idx} export(s) indexed" if a.exports else "")
               + (f"; WARNING: {NO_EXPECT_WARNING}" if expect is None else ""))
    print(summary)
    if a.report:
        rep = dict(schema=SCHEMA_REPORT, summary=summary, passed=n_ok, failed=len(results) - n_ok,
                   wall_s=wall, data_root=a.data_root.replace("\\", "/"), pkg_root=a.pkg_root.replace("\\", "/"),
                   python=sys.version.split()[0], platform=platform.platform(), expect=expect_info, groups=runs,
                   moves={rel: dict(folder=d.replace("\\", "/"), certificate_paths=hits.get(rel, 0))
                          for rel, d in a.move},
                   iso9906_either_bar_only=dict(
                       note="certificates in which a pump passes ISO 9906 grade 2B on the either-bar reading but not "
                            "on the both-bars reading; a reading the certificate does not record counts as neither",
                       recomputed=iso_only["recomputed"], recorded=iso_only["recorded"],
                       counts={k: len(v) for k, v in iso_only.items()}),
                   exports_deleted_as_stale=deleted, exports_changed_since_their_run=[dict(file=n, what=w)
                                                                                      for n, w in changed],
                   exports_vs_released=released, source_tree_resolutions=pm.log, results=results)
        with open(a.report, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rep, fh, indent=1, ensure_ascii=False, default=str)
    return 0 if n_ok == len(results) else 1


# ======================================================================================================== worker


CUR = {}  # the certificate being checked: its census k, hashes and mapped paths (read by the replaced guard)
CAP = {}  # what the wrapped functions returned during the current certificate
GUARD_CALLS = []
PRECHECK_CALLS = []
OPENED = []
ALLOWED_PICKLES = set()
PICKLE_LOG = collections.Counter()  # the pickle guard's counts for the current certificate
PICKLE_REFUSED = []
_TL = threading.local()
_REAL_LOADS = pickle.loads
_REAL_C_UNPICKLER = _pickle.Unpickler
_REAL_PY_UNPICKLER = pickle._Unpickler
# CPython 3.12: the C unpickler's persistent_load is a slot that exists only once code sets it on an instance
_C_PERSISTENT_LOAD_IS_SLOT = type(getattr(_REAL_C_UNPICKLER, "persistent_load", None)).__name__ == "getset_descriptor"
SOURCE_FINDER = []  # the worker's SourceTreeFinder (one per process)


PROCESS_EVENTS = frozenset(("subprocess.Popen", "_winapi.CreateProcess", "os.system", "os.exec", "os.spawn",
                            "os.posix_spawn", "os.startfile", "os.startfile/2", "os.fork", "os.forkpty"))
PROCESS_REFUSED = []  # programs the worker refused to start, for the current certificate
GIT_STATUS_CALLS = []  # calls of the replaced git_status, for the current certificate
GUARDED_MODULES = ("pickle", "_pickle")  # a second copy of these would bring unguarded unpicklers


def _is_pickle_name(p):
    """Does the last name of path ``p`` end in a pickle suffix? A Windows stream suffix (``z.pkl::$DATA``) and
    trailing dots or spaces are removed first, since Windows opens the same file with them. A Windows 8.3 short
    name (one with a ``~``) of a ``.pickle`` file ends in ``.PIC``, so such a name counts too."""
    name = re.split(r"[\\/]", p)[-1].split(":", 1)[0].rstrip(" .").lower()
    return name.endswith(PICKLE_SUFFIXES) or ("~" in name and name.endswith(".pic"))


def _audit(event, args):
    """Refuse an unpickling or a pickle file this program has not hash-checked, and the start of any program; record
    the data files opened."""
    if event in PROCESS_EVENTS:
        what = f"{event} {str(args[:2])[:300]}"
        PROCESS_REFUSED.append(what)
        raise RuntimeError(f"blocked: the checking process starts no program ({what})")
    if event == "pickle.find_class":
        if getattr(_TL, "checked_load", False):
            PICKLE_LOG["find_class_in_checked_load"] += 1
            return
        PICKLE_LOG["find_class_refused"] += 1
        what = ".".join(str(x) for x in args[:2])
        PICKLE_REFUSED.append(f"find_class {what}")
        raise RuntimeError(f"blocked: an unpickling that was not of the hash-checked whole world looked up {what}")
    if event != "open" or not args:
        return
    p = args[0]
    if isinstance(p, bytes):
        p = os.fsdecode(p)
    if not isinstance(p, str):
        return
    n = norm(p)
    if (_is_pickle_name(n) or _is_pickle_name(p)) and n not in ALLOWED_PICKLES:
        PICKLE_REFUSED.append(f"open {p}")
        raise RuntimeError(f"blocked: open of a pickle file whose hash was not checked first: {p}")
    if CUR.get("watch") and n.startswith(CUR["watch"]):
        OPENED.append(n)


def _checked_loads(data, /, **kw):
    """pickle.loads, for the certificate's whole world only: the bytes must have the SHA-256 that this program
    checked against the certificate before ``verify()`` ran."""
    raw = bytes(data)
    h = hashlib.sha256(raw).hexdigest()
    if not (CUR.get("pickle_hash_checked") and h == CUR.get("sha256")):
        PICKLE_LOG["loads_refused"] += 1
        PICKLE_REFUSED.append(f"loads {h}")
        raise RuntimeError(f"blocked: unpickling bytes with SHA-256 {h}, which is not the certificate's checked "
                           "whole world")
    PICKLE_LOG["loads_of_checked_whole_world"] += 1
    _TL.checked_load = True
    try:
        return _REAL_LOADS(raw, **kw)
    finally:
        _TL.checked_load = False


def _checked_load(file, /, **kw):
    """pickle.load through ``_checked_loads`` (it reads the rest of the file)."""
    return _checked_loads(file.read(), **kw)


def _unpickler_refusal(obj, c_type):
    """Why an unpickler's load() is refused outside the checked load, or None. A subclass, or an instance given its
    own find_class or persistent_load, can look up classes without the audit event that the hook watches."""
    if getattr(_TL, "checked_load", False):
        return None
    cls = type(obj)
    if cls not in (_GuardedUnpickler, _GuardedPyUnpickler):
        return f"a subclass of Python's unpickler ({cls.__module__}.{cls.__qualname__})"
    replaced = sorted(k for k, v in _CLASS_ATTRS[cls].items() if inspect.getattr_static(cls, k, None) is not v)
    if replaced:  # set on the guarded class or on the pure-Python base it inherits from
        return f"an unpickler class whose {', '.join(replaced)} was replaced"
    own = sorted(k for k in ("find_class", "persistent_load", "load") if k in (getattr(obj, "__dict__", None) or {}))
    if c_type and _C_PERSISTENT_LOAD_IS_SLOT:
        try:
            obj.persistent_load  # noqa: B018 - in CPython 3.12 set only when code gave this unpickler its own
            own = sorted(set(own) | {"persistent_load"})
        except AttributeError:
            pass
    return f"an unpickler with its own {', '.join(own)}" if own else None


def _refuse_unpickler(why):
    PICKLE_LOG["unpickler_refused"] += 1
    PICKLE_REFUSED.append(f"Unpickler.load: {why}")
    raise RuntimeError(f"blocked: an unpickling outside the hash-checked whole world through {why}")


class _GuardedUnpickler(_REAL_C_UNPICKLER):
    """pickle.Unpickler and _pickle.Unpickler in the checking process (see ``_unpickler_refusal``)."""

    def load(self):
        why = _unpickler_refusal(self, True)
        if why:
            _refuse_unpickler(why)
        return super().load()


class _GuardedPyUnpickler(_REAL_PY_UNPICKLER):
    """pickle._Unpickler (the pure-Python unpickler) in the checking process (see ``_unpickler_refusal``)."""

    def load(self):
        why = _unpickler_refusal(self, False)
        if why:
            _refuse_unpickler(why)
        return super().load()


# the class attributes through which an unpickler looks up classes, as they are now; load() refuses a class whose
# attribute was replaced since (an attribute set on the guarded class, or on the pure-Python base class)
_CLASS_ATTRS = {c: {k: inspect.getattr_static(c, k, None) for k in ("find_class", "persistent_load", "load")}
                for c in (_GuardedUnpickler, _GuardedPyUnpickler)}


class _NoSecondPickleFinder:
    """First on ``sys.meta_path`` from the guard on: refuses to find ``pickle`` or ``_pickle`` again. They are imported
    before the guard, so Python asks a finder for them only for a second copy (after their entry in sys.modules was
    removed) or for ``importlib.reload``, which would bring back unguarded unpicklers."""

    def find_spec(self, name, path=None, target=None):
        if name in GUARDED_MODULES:
            PICKLE_REFUSED.append(f"import {name} (a second copy, or a reload)")
            raise RuntimeError(f"blocked: a second copy of {name}, which would bring unguarded unpicklers")
        return None


def guard_pickles():
    pickle.loads = _checked_loads
    pickle.load = _checked_load
    pickle.Unpickler = _GuardedUnpickler
    pickle._Unpickler = _GuardedPyUnpickler
    _pickle.Unpickler = _GuardedUnpickler
    sys.meta_path.insert(0, _NoSecondPickleFinder())
    sys.addaudithook(_audit)


def bytecode_state(job):
    """Is Python's bytecode cache the job's new, empty folder, with nothing written? (None if so, else a reason.)"""
    want, got = job.get("pycache_prefix"), sys.pycache_prefix
    info = dict(pycache_prefix=None if got is None else got.replace("\\", "/"),
                dont_write_bytecode=bool(sys.flags.dont_write_bytecode))
    if not want or got is None or norm(got) != norm(want):
        return info, f"the bytecode cache folder is {got!r}, not the job's {want!r}"
    if not sys.flags.dont_write_bytecode:
        return info, "the worker was not started with -B"
    files = sum(len(fs) for _, _, fs in os.walk(got))
    info["files_in_cache"] = files
    if files:
        return info, f"the bytecode cache folder {got} is not empty ({files} files)"
    return info, None


def compiled_files(src):
    """(compiled files, links): the compiled files (.pyc, .pyo, extension modules) outside __pycache__ in the source
    tree's three code folders, and every link or junction in them. The checker's finder never loads a compiled
    file; their presence still refuses the tree. A link or junction refuses it too: the frozen walk of these
    folders would follow it (and a junction loop would make that walk run on). The walk here enters no link."""
    out, links = [], []
    for top in TREE_PACKAGES:
        files, lk = walk_no_links(os.path.join(src, top))
        links += lk
        for f in files:
            parts = os.path.relpath(f, src).replace("\\", "/").split("/")
            if "__pycache__" not in parts[:-1] and parts[-1].lower().endswith(COMPILED_SUFFIXES):
                out.append(f.replace("\\", "/"))
    return sorted(out), sorted(links)


class SourceTreeFinder:
    """The only way into a source tree: a ``sys.meta_path`` finder for the packages generators, validation and
    opsim of one tree, and for nothing else. It serves .py files only, through Python's source loader, whose
    bytecode cache is the empty ``-X pycache_prefix`` folder. A name of these packages that has no .py file in the
    tree's folder raises ModuleNotFoundError here, so no later finder can load a compiled file for it."""

    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.tops = {t: norm(os.path.join(self.root, t)) for t in TREE_PACKAGES}
        self.served = 0
        self.refused = []

    def _inside(self, path, top):
        n = norm(path)
        return n == self.tops[top] or n.startswith(self.tops[top] + "/")

    def find_spec(self, name, path=None, target=None):
        top = name.partition(".")[0]
        if top not in self.tops:
            return None
        if "." in name:
            dirs = [d for d in (path or []) if isinstance(d, str) and self._inside(d, top)]
        else:
            dirs = [self.root]
        for d in dirs:
            ff = importlib.machinery.FileFinder(d, (importlib.machinery.SourceFileLoader, [".py"]))
            spec = ff.find_spec(name, target)
            if spec is None:
                continue
            origin_ok = spec.origin is None or (spec.origin.endswith(".py") and self._inside(spec.origin, top))
            locs_ok = all(self._inside(x, top) for x in (spec.submodule_search_locations or []))
            if origin_ok and locs_ok:
                self.served += 1
                return spec
        self.refused.append(name)
        raise ModuleNotFoundError(f"no module named {name!r} among the source tree's .py files", name=name)


def tree_commit(src, entries):
    """(the commit in the tree's .census-commit, None) or (None, the problem)."""
    if ".census-commit" not in entries:
        return None, "the source tree has no file .census-commit (exact name)"
    p = os.path.join(src, ".census-commit")
    if pathmap.is_link(p) or not os.path.isfile(p):
        return None, ".census-commit is not a regular file"
    try:
        with open(p, "rb") as fh:
            raw = fh.read(200)
    except OSError as e:
        return None, f"cannot read .census-commit: {type(e).__name__}: {e}"
    txt = raw.decode("ascii", "replace").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", txt):
        return None, ".census-commit does not hold one 40-digit commit hash"
    return txt, None


def setup_source_tree(src):
    """Check the source tree and install its finder. Returns (info, reason to refuse the tree or None)."""
    info = dict(import_route="a finder for generators, validation and opsim only, from their .py files; the tree is "
                             "not on sys.path")
    pre = sorted(n for n in sys.modules if n.partition(".")[0] in TREE_PACKAGES)
    if pre:
        return info, f"modules of the source tree's packages were imported before the tree was set up: {pre[:5]}"
    try:
        entries = sorted(os.listdir(src))
    except OSError as e:
        return info, f"cannot list the source tree {src}: {e}"
    missing = [t for t in TREE_PACKAGES if t not in entries or not os.path.isdir(os.path.join(src, t))]
    if missing:
        near = sorted(e for e in entries if e.lower() in missing)
        return info, (f"the source tree has no folder {missing} with this exact name"
                      + (f"; the same name in another case: {near}" if near else ""))
    info["root_entries_never_imported"] = [e for e in entries if e not in TREE_PACKAGES]
    top_links = [f"{src}/{t}".replace("\\", "/") for t in TREE_PACKAGES if pathmap.is_link(os.path.join(src, t))]
    if top_links:
        return info, f"a code folder of the source tree is a link or junction: {top_links}"
    try:
        compiled, links = compiled_files(src)
    except OSError as e:
        return info, f"cannot list the source tree's code folders: {type(e).__name__}: {e}"
    if links:
        return info, f"the source tree's code folders hold links or junctions, which the checker never follows: " \
                     f"{links[:5]}"
    if compiled:
        return info, f"the source tree holds compiled files outside __pycache__: {compiled[:5]}"
    info["census_commit"], info["census_commit_problem"] = tree_commit(src, entries)
    finder = SourceTreeFinder(src)
    sys.meta_path.insert(0, finder)
    SOURCE_FINDER[:] = [finder]
    info["meta_path"] = [f"{c.__module__}.{c.__qualname__}" for c in (f if isinstance(f, type) else type(f)
                                                                       for f in sys.meta_path)]
    return info, None


def source_modules(src, pinned):
    """Modules imported from the source tree: (count, those not compiled by the source loader from one of the pinned
    .py files). ``pinned``: the relative paths of the pinned files, or None to accept any .py file of the three
    folders. The frozen labeller wraps the loader of some modules in its own import guard; the wrapped loader is
    checked. Counts are cumulative within a worker (sys.modules persists across a group)."""
    src_n = norm(src) + "/"
    src_x = exact_abs(src) + "/"
    n, bad = 0, []
    for name, mod in list(sys.modules.items()):
        spec = getattr(mod, "__spec__", None)
        f = getattr(mod, "__file__", None)
        if not f:
            locs = list(getattr(spec, "submodule_search_locations", None) or [])
            if any((norm(x) + "/").startswith(src_n) for x in locs):
                n += 1
                bad.append(dict(module=name, file=None, loader=type(getattr(spec, "loader", None)).__name__,
                                cached=None, why="a namespace package (no __init__.py)"))
            continue
        if not norm(f).startswith(src_n):
            continue
        n += 1
        ld = getattr(spec, "loader", None)
        while hasattr(ld, "_inner"):  # the frozen labeller's _GuardLoader
            ld = ld._inner
        loader = type(ld).__name__
        cached = getattr(mod, "__cached__", None)  # the only place the source loader looks for bytecode
        in_prefix = bool(cached and sys.pycache_prefix and norm(cached).startswith(norm(sys.pycache_prefix) + "/"))
        fx = exact_abs(f)
        rel = fx[len(src_x):] if fx.startswith(src_x) else None
        why = []
        if not f.endswith(".py") or loader != "SourceFileLoader" or not in_prefix:
            why.append("not compiled from its .py file by the source loader")
        if rel is None or rel.split("/")[0] not in TREE_PACKAGES or (pinned is not None and rel not in pinned):
            why.append("not one of the pinned .py files")
        if why:
            bad.append(dict(module=name, file=f.replace("\\", "/"), loader=loader, cached=cached, why="; ".join(why)))
    return n, bad


def clean_sys_path():
    """Keep only the interpreter's own folders on sys.path (a .pth file may add a working copy of the benchmark,
    which must never stand in for the frozen source tree)."""
    keep, drop = [], []
    roots = {norm(sys.prefix), norm(sys.base_prefix), norm(sys.exec_prefix)}
    for p in sys.path:
        if not p:
            drop.append(p)
            continue
        n = norm(p)
        (keep if any(n == r or n.startswith(r + "/") for r in roots) else drop).append(p)
    sys.path[:] = keep
    return drop


def load_frozen(pkg_dir, lab_sha):
    """The frozen labeller.py, executed from the very bytes whose SHA-256 was checked, as module ``labeller`` with
    its own path (so it reads its rule files from its own package folder). Each rule file that the module names
    (its ``*_PATH`` constants) and that exists must exist with exactly that name."""
    path = os.path.join(pkg_dir, "labeller.py")
    with open(path, "rb") as fh:
        raw = fh.read()
    got = hashlib.sha256(raw).hexdigest()
    if got != lab_sha:
        raise SystemExit(f"{path}: SHA-256 {got} is not the certificate's labeller hash {lab_sha}")
    spec = importlib.util.spec_from_file_location("labeller", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["labeller"] = mod
    exec(compile(raw, path, "exec"), mod.__dict__)  # noqa: S102 - the hash-checked frozen file
    named = {}
    pkg_n = norm(pkg_dir)
    for k in sorted(vars(mod)):
        v = getattr(mod, k)
        if k.endswith("_PATH") and isinstance(v, str) and norm(os.path.dirname(v)) == pkg_n and os.path.exists(v):
            d, b = os.path.split(v)
            if b not in os.listdir(d):
                raise SystemExit(f"{v}: the frozen labeller names this file, but it exists only in another letter "
                                 "case")
            named[k] = b
    return mod, named


def rule_file_hashes(lab):
    """{constant: {file, sha256} or None} for the package rule files a certificate may record a hash of."""
    out = {}
    for _, const in RULE_FILES:
        p = getattr(lab, const, None)
        out[const] = dict(file=os.path.basename(p), sha256=sha256_file(p)) if isinstance(p, str) and \
            os.path.isfile(p) else None
    return out


def check_rule_files(cert, hashes):
    """Each package rule file whose hash the certificate records must have that hash. Returns (rows, failures)."""
    rows, bad = {}, []
    for keys, const in RULE_FILES:
        want = cert
        for k in keys:
            want = want.get(k) if isinstance(want, dict) else None
        if not want:
            continue
        name = ".".join(keys)
        have = hashes.get(const)
        if have is None:
            rows[name] = dict(recorded=want, file=None, same=False)
            bad.append(f"rule file: the certificate records {name}, but the package has no such file")
            continue
        rows[name] = dict(file=have["file"], same=have["sha256"] == want)
        if have["sha256"] != want:
            bad.append(f"rule file {have['file']}: SHA-256 {have['sha256']} is not the certificate's {name} {want}")
    return rows, bad


def check_commit(ws, tree):
    """The tree's .census-commit against the commit the certificate records (w_star.version). Returns (row,
    failure or None). The four certificates of the early working copy record its commit; ``pathmap`` names the
    tree that stands in for it."""
    version = ws.get("version")
    commit, problem = tree.get("census_commit"), tree.get("census_commit_problem")
    row = dict(certificate=version, tree=commit)
    if problem:
        return row, f"source tree: {problem}"
    if not isinstance(version, str) or not re.fullmatch(r"[0-9a-f]{7,40}", version):
        return row, f"the certificate records no commit of its source tree (w_star.version {version!r})"
    stand = pathmap.commit_stand_in(ws.get("source_root"))
    if stand:
        row["stands_in"] = dict(certificate_commit=stand[0], tree_commit=stand[1])
        if version != stand[0] or not commit.startswith(stand[1]):
            return row, (f"the source tree's .census-commit names commit {commit[:7]} and the certificate "
                         f"{version}; for this early tree they must be {stand[1]} and {stand[0]}")
        return row, None
    if not commit.startswith(version):
        return row, f"the source tree's .census-commit names commit {commit[:7]}, but the certificate names {version}"
    return row, None


def has_role_fields(cert):
    roles, role = cert.get("roles"), cert.get("role")
    if isinstance(roles, list) and roles and all(isinstance(x, str) and x for x in roles):
        return True
    return isinstance(role, str) and bool(role)


def role_problems(cert):
    """Why the certificate's role fields are refused, or []: a role name that the frozen code does not know (its
    role checks would silently skip it), or a ``role`` that is not among its ``roles``."""
    roles, role = cert.get("roles"), cert.get("role")
    names = list(roles) if isinstance(roles, list) else []
    if role is not None:
        names.append(role)
    bad = []
    unknown = sorted({str(x) for x in names if not isinstance(x, str) or x not in KNOWN_ROLES})
    if unknown:
        bad.append(f"role names that the frozen code does not know: {unknown}")
    if isinstance(roles, list) and roles and role is not None and role not in roles:
        bad.append(f"its role {role!r} is not among its roles {roles}")
    if roles is not None and not isinstance(roles, list):
        bad.append(f"its roles field is not a list: {roles!r}")
    return bad


def patch(lab):
    """Replace the census guard; wrap precheck_pickle (recorded path), _verify_inputs (path map) and three functions
    (records only)."""
    orig_guard = lab.check_existing_census_k
    takes_sha = "sha256" in inspect.signature(orig_guard).parameters

    def check_existing_census_k(k, sha256=None):
        k = int(k)
        ent = dict(k=k, sha256_given=sha256 is not None)
        GUARD_CALLS.append(ent)
        if k >= 10000:
            ent["by"] = "frozen guard"
            return orig_guard(k, sha256) if takes_sha else orig_guard(k)
        named = CUR.get("named_ks") or []
        if len(set(named)) != 1 or k != named[0]:
            ent["by"] = "refused"
            raise SystemExit(f"census k {k} is below 10000 and is not the one k this certificate names ({named})")
        if sha256 is not None and sha256 != CUR.get("sha256"):
            ent["by"] = "refused"
            raise SystemExit(f"census k {k}: pickle hash {sha256} is not the certificate's {CUR.get('sha256')}")
        if not CUR.get("pickle_hash_checked"):
            ent["by"] = "refused"
            raise SystemExit(f"census k {k}: the pickle was not hashed before this call")
        ent["by"] = "replacement"
        return f"census k {k}, read only to verify this certificate (whole-world SHA-256 {CUR['sha256'][:12]})"

    wrapped = []
    orig_pre = getattr(lab, "precheck_pickle", None)
    if orig_pre is not None:
        def precheck_pickle(path, override=None, sha256=None):
            ent = dict(override=override, sha256_given=sha256 is not None)
            PRECHECK_CALLS.append(ent)
            mapped = (CUR.get("mapped") or {}).get("w_star.locator.path")
            if not CUR.get("pickle_hash_checked") or not mapped or not isinstance(path, str) \
                    or norm(path) != norm(mapped):
                ent["path"] = "refused: not the certificate's hashed whole world"
                raise SystemExit(f"precheck_pickle was called with {path!r}, which is not this certificate's "
                                 "hash-checked whole world")
            ent["path"] = "the path as the certificate records it"
            return orig_pre(CUR["recorded_locator"], override, sha256)

        lab.precheck_pickle = precheck_pickle
        wrapped.append("precheck_pickle (called with the mapped path; runs on the path as recorded)")

    orig_inputs = lab._verify_inputs

    def _verify_inputs(cert, *a, **kw):
        CUR["inputs_calls"] = CUR.get("inputs_calls", 0) + 1
        if json.dumps(cert, sort_keys=True) != CUR.get("cert_dump"):
            raise SystemExit("the certificate that verify() read is not the one this program hashed (the file "
                             "changed during the check)")
        ws = cert["w_star"]
        ws["locator"]["path"] = CUR["mapped"]["w_star.locator.path"]
        ws["bundle_dir"] = CUR["mapped"]["w_star.bundle_dir"]
        if ws.get("source_root"):
            ws["source_root"] = CUR["mapped"]["w_star.source_root"]
        if "twin_of" in CUR["mapped"]:
            cert["twin_of"] = CUR["mapped"]["twin_of"]  # verify_submin opens it beside the certificate
        return orig_inputs(cert, *a, **kw)

    orig_report = lab.Evaluator.report

    def report(self, *a, **kw):
        r = orig_report(self, *a, **kw)
        CAP.setdefault("report", []).append(dict(ev=self, args=a, kw=kw, rep=r[0], world=r[1]))
        return r

    orig_cg = lab.cross_grade

    def cross_grade(*a, **kw):
        r = orig_cg(*a, **kw)
        CAP.setdefault("cross_grade", []).append(dict(args=a, out=r))
        return r

    orig_mem = lab.member_flags

    def member_flags(*a, **kw):
        r = orig_mem(*a, **kw)
        CAP.setdefault("member_flags", []).append(r)
        return r

    replaced = ["check_existing_census_k"]
    if hasattr(lab, "git_status"):
        def git_status(root):
            """Runs nothing: the frozen function ran 'git status' in the source tree, for information only, and git
            can run commands that a tree's own .git/config names. None is what the frozen function returns when git
            fails."""
            GIT_STATUS_CALLS.append(str(root))
            return None

        lab.git_status = git_status
        replaced.append("git_status (runs nothing, returns None)")
    lab.check_existing_census_k = check_existing_census_k
    lab._verify_inputs = _verify_inputs
    lab.Evaluator.report = report
    lab.cross_grade = cross_grade
    lab.member_flags = member_flags
    return dict(replaced=replaced,
                wrapped=wrapped + ["_verify_inputs (paths and the twin_of name mapped first)",
                                   "Evaluator.report (recorded)", "cross_grade (recorded)",
                                   "member_flags (recorded)"],
                python=["pickle.loads and pickle.load (the checked whole world only)",
                        "pickle.Unpickler, pickle._Unpickler and _pickle.Unpickler (no subclass, no own find_class "
                        "or persistent_load, outside the checked load)",
                        "audit hook (pickle.find_class outside the checked load, pickle files not hashed, a second "
                        "import of pickle or _pickle, the start of any program)",
                        "sys.meta_path: the source tree's finder first; the tree is not on sys.path"])


def same_answer(want, got, tol=REL_TOL):
    """Is a recorded right answer the recomputed one (label, faults, targets; magnitudes within ``tol``)?"""
    if want.get("label") != got.get("label") or list(want.get("faults") or []) != list(got.get("faults") or []):
        return False
    if (want.get("targets") or {}) != (got.get("targets") or {}):
        return False
    wm, gm = want.get("magnitudes") or {}, got.get("magnitudes") or {}
    if set(wm) != set(gm):
        return False
    for n in wm:
        a, b = list(wm[n]), list(gm[n])
        if len(a) != len(b) or any((rel_diff(x, y) or 0.0) > tol for x, y in zip(a, b)):
            return False
    return True


def compare(lab, cert, rep, cg, mem):
    """Recorded against recomputed: the KL numbers, power, every grade entry, membership and ISO 9906 2B.
    Returns (rows, failures, grades the same?, ISO 9906 rows, recorded fields that were absent and so not compared)."""
    rows, bad, skipped = {}, [], []
    met = cert.get("metric") or {}
    for k in KL_KEYS + ("kl_strict", "power"):
        if rep is not None and k in rep:
            if k not in met:
                skipped.append(f"metric.{k}")
                continue
            d = rel_diff(met[k], rep[k])
            rows[k] = dict(recorded=met[k], recomputed=rep[k], rel_diff=d)
            if d is None or d > REL_TOL:
                bad.append(f"{k}: recorded {met[k]}, recomputed {rep[k]}")
    for k in ("kl_symmetric", "kl_3real"):  # shown, not checked: the frozen verify() does not compare them
        if k in met and rep is not None and k in rep:
            rows[k] = dict(recorded=met[k], recomputed=rep[k], rel_diff=rel_diff(met[k], rep[k]), checked=False)
    pb_rec, pb_new = cert.get("profiled_bias") or {}, (rep or {}).get("profiled") or {}
    if pb_rec or pb_new:
        worst = 0.0
        for tag in set(pb_rec) | set(pb_new):
            for n in set(pb_rec.get(tag) or {}) | set(pb_new.get(tag) or {}):
                a, b = (pb_rec.get(tag) or {}).get(n), (pb_new.get(tag) or {}).get(n)
                if a is None or b is None:
                    worst = float("inf")
                else:
                    worst = max(worst, abs(float(a) - float(b)))
        rows["profiled_bias"] = dict(recorded_entries=sum(len(v) for v in pb_rec.values()),
                                     recomputed_entries=sum(len(v) for v in pb_new.values()),
                                     max_abs_diff=worst if math.isfinite(worst) else "an entry is missing on one side",
                                     checked=False)
    for k in ("exact_hard_rows", "n_intervals"):
        if rep is not None and k in rep:
            if k not in met:
                skipped.append(f"metric.{k}")
                continue
            rows[k] = dict(recorded=met[k], recomputed=rep[k])
            if met[k] != rep[k]:
                bad.append(f"{k}: recorded {met[k]}, recomputed {rep[k]}")
    grades_same = None
    if cg is not None and cert.get("grades"):
        got = lab.jsonable(cg)  # the frozen module's own JSON conversion
        want = cert["grades"]
        diffs = []
        for br in ("lo", "hi"):
            for k in ("gold_star_in_w_prime", "gold_prime_in_w_star", "analytic_disjoint", "grader_disjoint"):
                if (want.get(br) or {}).get(k) != got[br][k]:
                    diffs.append(f"{br}.{k}")
            wb, gb = (want.get(br) or {}).get("bridge") or {}, got[br]["bridge"]
            for k in ("in_w_star", "in_w_prime"):
                if wb.get(k) != gb[k]:
                    diffs.append(f"{br}.bridge.{k}")
        for k in ("robust", "tol_dependent", "consistent"):
            if want.get(k) != got[k]:
                diffs.append(k)
        rows["grades"] = dict(recorded={b: {k: want.get(b, {}).get(k) for k in ("gold_star_in_w_prime",
                                                                                 "gold_prime_in_w_star")}
                                        for b in ("lo", "hi")} | {k: want.get(k) for k in ("robust",
                                                                                            "tol_dependent")},
                              recomputed={b: {k: got[b][k] for k in ("gold_star_in_w_prime", "gold_prime_in_w_star")}
                                          for b in ("lo", "hi")} | {k: got[k] for k in ("robust", "tol_dependent")},
                              differ=diffs)
        grades_same = not diffs
        if diffs:
            bad.append("grades differ: " + ", ".join(diffs))
    elif cg is not None:
        skipped.append("grades")
    iso = {}
    if mem is not None:
        rec_ab = ((cert.get("membership") or {}).get("asbuilt")) or {}
        for u, v in (mem.get("asbuilt") or {}).items():
            r = rec_ab.get(u) or {}
            iso[u] = dict(either_bar=dict(recorded=r.get("iso9906_2B"), recomputed=v.get("iso9906_2B")),
                          both_bars=dict(recorded=r.get("iso9906_2B_both"), recomputed=v.get("iso9906_2B_both")))
            for k in ("iso9906_2B", "iso9906_2B_both"):
                if r.get(k) is None:
                    skipped.append(f"membership.asbuilt.{u}.{k}")
                elif r.get(k) != v.get(k):
                    bad.append(f"membership {u}.{k}: recorded {r.get(k)}, recomputed {v.get(k)}")
        rows["membership_ok"] = dict(recorded=(cert.get("membership") or {}).get("ok"), recomputed=mem.get("ok"))
    return rows, bad, grades_same, iso, skipped


def check_one(lab, job, pm, cert_path, exports_mod, np):
    t0, c0 = time.perf_counter(), time.process_time()
    rec = dict(cert=cert_path, release_path=release_path(cert_path, job["data_root"]), ok=False, failures=[])
    CUR.clear()
    CAP.clear()
    del GUARD_CALLS[:]
    del PRECHECK_CALLS[:]
    del OPENED[:]
    ALLOWED_PICKLES.clear()
    PICKLE_LOG.clear()
    del PICKLE_REFUSED[:]
    del PROCESS_REFUSED[:]
    del GIT_STATUS_CALLS[:]
    finder = SOURCE_FINDER[0] if SOURCE_FINDER else None
    n_refused = len(finder.refused) if finder else 0
    stage = ["reading the certificate"]
    try:
        _check(lab, job, pm, cert_path, exports_mod, np, rec, stage)
    except pathmap.PathMapError as e:
        rec["failures"].append(f"path map: {e}")
    except SystemExit as e:
        rec["failures"].append(f"the frozen labeller refused: {e}")
    except Exception as e:  # noqa: BLE001 - any error fails this certificate only
        rec["failures"].append(f"error: {type(e).__name__}: {e} (while {stage[0]})")
        rec["traceback"] = traceback.format_exc()[-3000:]
    rec["pickle_guard"] = dict(PICKLE_LOG, refused=list(PICKLE_REFUSED))
    rec["git_status_calls_replaced"] = len(GIT_STATUS_CALLS)
    if PROCESS_REFUSED:
        rec["programs_refused"] = list(PROCESS_REFUSED)
        rec["failures"].append(f"the checking process tried to start a program, which was refused: "
                               f"{PROCESS_REFUSED[:3]}")
    if finder is not None and len(finder.refused) > n_refused:
        # names with no .py file in the tree: the import raised ModuleNotFoundError in the code that asked for it
        rec["source_imports_refused"] = finder.refused[n_refused:]
    CUR.clear()  # no state of this certificate is left for the next one
    return _finish(rec, t0, c0)


def _check(lab, job, pm, cert_path, exports_mod, np, rec, stage):
    with open(cert_path, "rb") as fh:
        raw = fh.read()  # read once: the hash, the checks below and verify() all see these bytes
    rec["sha256"] = hashlib.sha256(raw).hexdigest()
    want = job["expect"].get(cert_path)
    if job.get("expect_given") and want != rec["sha256"]:
        rec["failures"].append(f"certificate SHA-256 {rec['sha256']} is not the expected {want}")
        return
    planned = (job.get("planned") or {}).get(cert_path)
    if planned is not None and planned != rec["sha256"]:
        rec["failures"].append(f"the certificate changed after the checker first read it: SHA-256 {rec['sha256']}, "
                               f"not {planned}")
        return
    cert = json.loads(raw.decode("utf-8"))
    CUR["cert_dump"] = json.dumps(cert, sort_keys=True)  # verify() must read exactly this certificate
    ws = cert["w_star"]
    rec["package"] = cert["hashes"]["labeller_sha256"][:12]
    rec["role"] = cert.get("role")
    rec["setting"] = cert.get("setting")
    if cert["hashes"]["labeller_sha256"] != job["lab_sha"]:
        rec["failures"].append(f"the certificate names labeller package {cert['hashes']['labeller_sha256'][:12]}, "
                               f"but this worker runs package {job['lab_sha'][:12]}")
        return
    missing = [".".join(k) for k in INPUT_HASHES if not (cert.get(k[0]) or {}).get(k[1])]
    rec["input_hashes_missing"] = missing
    if missing:
        if not job.get("expect_given"):
            rec["failures"].append("the certificate lacks " + ", ".join(missing) + "; without a list of certificate "
                                   "hashes, a PASS needs the bundle, historian, source-pin and families hashes")
            return
        rec["input_hashes_missing_accepted"] = "the certificate's own SHA-256 matched the list"
    submin = getattr(lab, "verify_submin", None) is not None and cert.get("w_d") == "sub_minimum"
    if submin and not has_role_fields(cert):
        if not job.get("expect_given"):
            rec["failures"].append("a sub-minimum certificate without role or roles: verify() would run none of its "
                                   "role checks; without a list of certificate hashes, a PASS needs them")
            return
        rec["role_fields_missing_accepted"] = "the certificate's own SHA-256 matched the list"
    bad_roles = role_problems(cert)
    if bad_roles:
        rec["failures"] += [f"roles: {b}" for b in bad_roles]
        return
    rec["rule_files"], bad_rules = check_rule_files(cert, job["_rule_hashes"])
    rec["failures"] += bad_rules
    rec["source_commit"], bad_commit = check_commit(ws, job["_tree"])
    if bad_commit:
        rec["failures"].append(bad_commit)
        if job["_tree"].get("census_commit_problem"):
            return  # the tree has no usable .census-commit: no frozen code runs
    stage[0] = "mapping the paths"
    mapped = {}
    n0 = len(pm.log)
    for field, val in (("w_star.locator.path", ws["locator"]["path"]), ("w_star.bundle_dir", ws["bundle_dir"]),
                       ("w_star.source_root", ws.get("source_root"))):
        if val:
            mapped[field] = pm.resolve(val, field)
    tw = cert.get("twin_of")
    if tw is not None:
        if not isinstance(tw, str) or not tw:
            rec["failures"].append(f"twin_of {tw!r} is not a file name")
            return
        _, mapped["twin_of"] = pm.resolve_name(os.path.dirname(cert_path), tw, "twin_of", rec["sha256"])
    rec["paths"] = pm.log[n0:]
    if mapped.get("w_star.source_root") != job["src"]:
        rec["failures"].append("the certificate's source tree is not this worker's")
        return
    _, links = walk_no_links(mapped["w_star.bundle_dir"])
    if links:  # the frozen walk of the bundle would follow them (and run on through a junction loop)
        rec["failures"].append(f"the bundle folder holds links or junctions, which the checker never follows: "
                               f"{links[:5]}")
        return
    stage[0] = "hashing the whole world"
    pk = mapped["w_star.locator.path"]
    ALLOWED_PICKLES.add(norm(pk))  # opened here to be hashed; unpickled only by verify(), after the match
    got = sha256_file(pk)
    rec["pickle_sha256"] = got
    if got != ws["sha256"] or got != ws["locator"].get("sha256", got):
        ALLOWED_PICKLES.discard(norm(pk))
        rec["failures"].append(f"whole-world pickle SHA-256 {got} is not the certificate's {ws['sha256']}; "
                               "the pickle was not loaded")
        return
    named = sorted(set(census_ks(ws["locator"]["path"]) + census_ks(ws.get("draw_id", ""))))
    CUR.update(named_ks=named, sha256=ws["sha256"], pickle_hash_checked=True, mapped=mapped,
               recorded_locator=ws["locator"]["path"], watch=norm(job["data_root"]))
    stage[0] = "the frozen verify()"
    out = lab.verify(cert_path)
    stage[0] = "the comparison after verify()"
    if CUR.get("inputs_calls") != 1:
        rec["failures"].append(f"verify() read its inputs through the checker's path map {CUR.get('inputs_calls', 0)} "
                               "times, not once")
    rec["verify_ok"] = bool(out.get("ok"))
    rec["verify_diffs"] = lab.jsonable(out.get("diffs") or {})
    rec["member"] = out.get("member")
    rec["verify_kl"] = out.get("kl")
    for k in ("source_pin_set", "labeller_changed_since", "source_root_override", "flip"):
        if k in out:
            rec[k] = lab.jsonable(out[k])
    if not out.get("ok"):
        rec["failures"].append("the frozen verify() failed: " + json.dumps(rec["verify_diffs"], default=str)[:600])
    reps = CAP.get("report") or []
    cgs = CAP.get("cross_grade") or []
    mems = CAP.get("member_flags") or []
    rep = reps[0]["rep"] if reps else None
    rows, bad, gsame, iso, skipped = compare(lab, cert, lab.jsonable(rep) if rep is not None else None,
                                             cgs[0]["out"] if cgs else None, mems[0] if mems else None)
    rec["compare"] = rows
    rec["compare_skipped_not_recorded"] = skipped
    rec["grades_same"] = gsame
    rec["w_d"] = cert.get("w_d")
    if cgs:
        g_star, g_w = (lab.jsonable(x) for x in cgs[0]["args"][:2])
        rec["answers"] = dict(whole_world=g_star, certificate_world=g_w)
        for key, got_a in (("gold_star", g_star), ("gold_prime", g_w)):
            want_a = cert.get(key)
            if want_a is None:
                rec.setdefault("recorded_empty", []).append(key)
            elif not same_answer(want_a, got_a):
                bad.append(f"{key}: recorded {json.dumps(want_a)[:200]}, recomputed {json.dumps(got_a)[:200]}")
    for key in ("membership", "profiled_bias", "iso_both_bars"):
        if cert.get(key) is None:
            rec.setdefault("recorded_empty", []).append(key)
    if rec.get("recorded_empty"):
        rec["recomputed_where_recorded_is_empty"] = dict(
            profiled_bias=(lab.jsonable(rep) or {}).get("profiled") if rep is not None else None,
            membership_ok=(mems[0] or {}).get("ok") if mems else None,
            iso9906_2B=iso)
    rec["iso9906_2B"] = iso
    rec["wrapper_checks_failed"] = bad
    rec["failures"] += [f"wrapper check: {b}" for b in bad]
    rec["census_guard_calls"] = list(GUARD_CALLS)
    rec["precheck_calls"] = list(PRECHECK_CALLS)
    src_n = norm(job["src"]) + "/"
    py = tuple(norm(p) + "/" for p in {sys.prefix, sys.base_prefix, sys.exec_prefix})
    opened = sorted(f for f in set(OPENED) if os.path.isfile(f) and not f.startswith(py))  # imports try many names
    rec["data_files_opened"] = [f for f in opened if not f.startswith(src_n)]
    src_opened = [f[len(src_n):] for f in opened if f.startswith(src_n)]
    rec["source_files_opened"] = len(src_opened)
    rec["source_files_opened_not_py"] = [f for f in src_opened if not f.endswith(".py")]
    pins = (cert.get("hashes") or {}).get("source_pins")
    pinned = None
    if isinstance(pins, dict) and hashlib.sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest() == \
            (cert.get("hashes") or {}).get("source_pins_digest"):
        pinned = set(pins)
    rec["source_modules_checked_against"] = ("the certificate's source_pins" if pinned is not None
                                             else "any .py file of the three folders")
    n_mod, not_py = source_modules(job["src"], pinned)
    rec["source_modules"] = n_mod
    if not_py:
        rec["failures"].append(f"source-tree modules not compiled from a pinned .py file: {not_py[:5]}")
    if PICKLE_REFUSED:
        rec["failures"].append(f"the pickle guard refused: {PICKLE_REFUSED[:5]}")
    if job.get("exports") and reps:
        stage[0] = "writing the export"
        r0 = reps[0]
        sensor = r0["kw"].get("sensor", r0["args"][1] if len(r0["args"]) > 1 else None)
        try:
            doc = exports_mod.build(np, r0["ev"].full, r0["world"], sensor, cert, rec["sha256"], rec["release_path"],
                                    rec["package"], lab.jsonable(rep))
            rec["export"] = exports_mod.write(doc, job["exports"], f"{rec['sha256'][:16]}.json.gz")
            rec["export"]["kl_from_this_file"] = doc["kl_from_this_file"]
            rec["export"]["non_finite_values"] = doc["non_finite_values"]
        except Exception as e:  # noqa: BLE001
            rec["failures"].append(f"export: {type(e).__name__}: {e}")
            rec["traceback"] = traceback.format_exc()[-3000:]


def _finish(rec, t0, c0):
    rec["seconds"] = round(time.perf_counter() - t0, 3)
    rec["cpu_seconds"] = round(time.process_time() - c0, 3)
    rec["ok"] = not rec["failures"]
    return rec


def worker(job_path, out_path):
    idle_priority()
    with open(job_path, encoding="utf-8") as fh:
        job = json.load(fh)
    bc_info, bc_bad = bytecode_state(job)
    dropped = clean_sys_path()
    # git is never started here (git_status is replaced, and the audit hook refuses any program); should it be,
    # it must not search parent folders either
    os.environ["GIT_CEILING_DIRECTORIES"] = os.path.dirname(os.path.abspath(job["src"]))
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    guard_pickles()  # before numpy, scipy or the frozen code is imported
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        def fail_all(reason, **extra):
            for c in job["certs"]:
                r = dict(cert=c, release_path=release_path(c, job["data_root"]), ok=False, failures=[reason],
                         worker=dict(bytecode=bc_info, **extra))
                fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n")

        if bc_bad:
            fail_all(f"refused before any frozen code ran: {bc_bad}")
            return 0
        # numpy and the checker's own modules first, while nothing of the source tree can be imported
        import numpy as np

        exports_mod = _load_own("exports")
        tree, tree_bad = setup_source_tree(job["src"])
        if tree_bad:
            fail_all(f"refused before any frozen code ran: {tree_bad}", source_tree=tree)
            return 0
        job["_tree"] = tree
        pm = pathmap.PathMap(job["data_root"], pathmap.load_table(job["locators"]), job.get("moves"),
                             pathmap.load_names(job["locators"]))
        t0 = time.perf_counter()
        pkg_dir = None
        try:
            pkg_dir = pathmap.exact_case_join(job["pkg_root"], job["lab_sha"][:12])
            lab, named_files = load_frozen(pkg_dir, job["lab_sha"])
            role_consts = {k: list(getattr(lab, k)) for k in ROLE_CONSTANTS if hasattr(lab, k)}
            if (hasattr(lab, "verify_submin") and set(role_consts) != set(ROLE_CONSTANTS)) or any(
                    tuple(v) != ROLE_CONSTANTS[k] for k, v in role_consts.items()):
                raise SystemExit(f"the package's role constants {role_consts} are not the ones this checker knows "
                                 f"({ROLE_CONSTANTS})")
            info = patch(lab)
            info["role_constants"] = role_consts or "none (the package has no role checks)"
            job["_rule_hashes"] = rule_file_hashes(lab)
        except pathmap.PathMapError as e:
            fail_all(f"labeller package: path map: {e}", source_tree=tree, package_dir=pkg_dir)
            return 0
        except (SystemExit, OSError) as e:
            fail_all(f"labeller package: {e}", source_tree=tree, package_dir=pkg_dir)
            return 0
        except Exception as e:  # noqa: BLE001 - the package did not load: every certificate of the group fails
            fail_all(f"labeller package: {type(e).__name__}: {e} (while loading labeller.py)", source_tree=tree,
                     package_dir=pkg_dir, traceback=traceback.format_exc()[-3000:])
            return 0
        load_s = time.perf_counter() - t0
        for i, c in enumerate(job["certs"]):
            r = check_one(lab, job, pm, c, exports_mod, np)
            if i == 0:
                r["worker"] = dict(sys_path_dropped=dropped, sys_path=list(sys.path), package_dir=pkg_dir,
                                   load_s=round(load_s, 3), frozen_names=info, package_files_named=named_files,
                                   rule_files=job["_rule_hashes"], bytecode=bc_info, source_tree=tree,
                                   python=sys.version.split()[0], numpy=np.__version__,
                                   executable=sys.executable.replace("\\", "/"))
            fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n")
            fh.flush()
        bc_end, _ = bytecode_state(job)
        finder = SOURCE_FINDER[0] if SOURCE_FINDER else None
        fh.write(json.dumps(dict(worker_end=dict(bytecode=bc_end, source_finder=dict(
            served=finder.served if finder else None, refused=finder.refused if finder else None))),
            ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
