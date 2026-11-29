"""H3b analysis 1 (PREREG-H3B 7.3; AMENDMENTS-H3B.md, amendment 3): a view of H3a's whole census X sample in the
layout xweights.py reads, and the sample's pairing lines for census_x.py pair (PREREG-H3A 5.9.3).

Standard library only. It copies files and checks what it copies. It computes nothing, and it never parses a
census.json. The owner's session runs ``build`` once (amendment 3).

    build --jobs JOBS-H3A.json --jobs-sha256 HEX --klists KLISTS-H3A.json --klists-sha256 HEX
          --manifest MANIFEST-H3A-20261021T172755Z.sha256 --manifest-sha256 HEX --runner-out DIR --out-dir DIR
    check (the same options, without --out-dir)   every check below that needs no census.json; writes nothing
    selftest [--tmp DIR]     fake folders with development k; the view is read back with xweights.load

THE SAMPLE (PREREG-H3A 6.2-6.3): each k of each template's e3_x list in KLISTS-H3A.json, at both versions. Its draws
are in H3a's template census X jobs, named x-<version>-<F>_<G>-j<j>-c<NN> in JOBS-H3A.json. The other census X jobs
of JOBS-H3A.json, x-<version>-F3_G-ind-sub-c01, hold no listed k, and this script checks it. The replacements' census
X jobs are in JOBS-H3A-REPL.json, which this script does not read; that they hold no listed k rests on H3a amendment
2, item 2.8 (PREREG-H3A 6.5.9).

CHECKS ON THE FILES ALONE, before any job or runner folder is read:
  - each option once and in full; --out-dir is an existing folder that holds no output of this script;
  - the SHA-256 of the jobs file, the k-list file and the final manifest equal the values passed;
  - every e3_x list names a template and holds distinct k of the E3 block and of that template;
  - each template job is a ``census_reported.py run`` job with --cells its name's cell, --version-src .../src-<its
    version>, --klists-sha256 the value passed, no --subsample, and --out <sealed root>/x/<version>/<name>, where the
    sealed root is the folder above --runner-out; each k of its --k is in its template's list, once;
  - every listed (version, cell, k) is held by exactly one template job, and no other census X job of the jobs file
    holds a listed k.

CHECKS ON THE FOLDERS:
  - each template job's runner DONE.json gives the job's name and command, ok true and return code 0 (only these four
    keys are used);
  - its pairing.jsonl and timing.jsonl hash to their lines in the final manifest. Every pairing line is parsed (a
    pairing line holds the draw's plant, fault and driver fingerprints, never a census result): status ok, the job's
    cell, a k of its --k, an integer attempt, a version that starts with the job's; a draw's repeated line must be
    identical and is kept once. Of timing.jsonl, whose other lines carry each draw's census summary, only the lines
    that hold "no clean draw" are parsed;
  - the job's folder holds one cell folder, its own. Its k folders are exactly the k of --k without a "no clean draw"
    line. Each holds one entry, an attempt folder a<NNN>, whose census.json hashes to its line in the final manifest;
    the k has a pairing line with that attempt. A k without a folder has a "no clean draw" line and no pairing line.

WRITES in --out-dir, first under .tmp names and then renamed, never over a file; on a failure it removes what it wrote:
    x-view/<version>/<F>_<G>/k<k5>/a<NNN>/census.json   byte copies, each hashed back against its manifest value
    x-view/<version>/timing.jsonl                        the "no clean draw" lines, byte for byte (if there are any)
    PAIRING-X-<version>.jsonl                            each draw's pairing line, byte for byte, in (cell, k) order

NEVER READ: census_x-output.txt, census_reported.jsonl, run.json, tmp/, anything in an attempt folder but census.json,
the runner's stdout.txt, stderr.txt and attempts.jsonl, and anything of a job that is not a template job.

PRINTS one line. Exit 0: what it wrote, with counts of files and lines, which show no census result. Exit 2: a
refusal with its check, which says "before reading any job or runner folder" when it comes from the checks on the
files alone (it may name a job or a k, never anything read from a census.json); a bad command line; a stop; or an
unexpected error (its type only).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = "x_view"
VERSIONS = ("0bc65c2", "6613304")  # h3a/klists.py VERSIONS (PREREG-H3A 5.1)
CELL_N = {"F1/G-ind": 5, "F1/G-epa": 5, "F2/G-ind": 8, "F3/G-ind": 8, "F3/G-epa": 8, "F4/G-ind": 4,
          "F4/G-epa": 4}  # h3a/klists.py CELL_N: the 42 templates
E3_BLOCK = (1000, 2999)  # h3a/klists.py E3_BLOCK
NO_CLEAN = "no clean draw"  # census_x.py cmd_run: the timing.jsonl status of a k with no clean draw
TEMPLATE_JOB = re.compile(r"^x-(0bc65c2|6613304)-(F\d)_(G-(?:ind|epa))-j(\d)-c(\d\d)$")  # h3a/build_jobs.py's names
LIST_NAME = re.compile(r"^(F\d/G-(?:ind|epa))\|j(\d)$")  # h3a/klists.py stratum_name
CELL_DIR = re.compile(r"^(F\d)_(G-\w+)$")  # xweights.py CELL_DIR
A_DIR = re.compile(r"^a\d{3}$")  # census_x.py: a<attempt, three digits>
OUTPUTS = ("x-view", "x-view.tmp") + tuple(f"PAIRING-X-{v}.jsonl{t}" for v in VERSIONS for t in ("", ".tmp"))
COMMAND_LINE = f"{TOOL}: refused (the command line; nothing was read)"
LEFT = "; a file this run wrote may be left in --out-dir"
BEFORE = "before reading any job or runner folder"
RETRY = (50, 0.1)  # tries and seconds between them, as analysis_inputs.py: a scanner may hold a new file open (Windows)


class Refused(Exception):
    """A failed check, in fixed words. It may name a job or a k, never anything read from a census.json."""


class Left(Exception):
    """A failure after which this run's own files could not all be removed; args[0] is the failure."""


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def retried(fn, *args):
    """fn(*args), tried again for a while on PermissionError: on Windows a rename or a remove fails while another
    process (a virus scanner, the indexer) has the file open."""
    for i in range(RETRY[0]):
        try:
            return fn(*args)
        except PermissionError:
            if i == RETRY[0] - 1:
                raise
            time.sleep(RETRY[1])


def checked_file(path: str, want: str, what: str) -> bytes:
    try:
        raw = read_bytes(path)
    except OSError:
        raise Refused(f"the {what} cannot be read") from None
    if sha256(raw) != want.lower():
        raise Refused(f"the {what}'s SHA-256 is not the value passed")
    return raw


def same_path(a: str, b: str) -> bool:
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def opt(cmd: list, flag: str, name: str) -> str:
    if cmd.count(flag) != 1 or cmd.index(flag) + 1 >= len(cmd):
        raise Refused(f"job {name}: its command does not give {flag} once")
    return cmd[cmd.index(flag) + 1]


def read_manifest(raw: bytes) -> dict:
    """{path under the sealed root: SHA-256}, from seal.py's '<sha256>  <path>' lines."""
    man = {}
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused("the final manifest is not UTF-8") from None
    for ln in text.split("\n"):
        if not ln:
            continue
        h, sep, p = ln.partition("  ")
        if not sep or not re.fullmatch(r"[0-9a-f]{64}", h) or p in man:
            raise Refused("the final manifest has a line that is not '<sha256>  <path>', or a path twice")
        man[p] = h
    return man


def read_lists(raw: bytes, block=E3_BLOCK) -> dict:
    """{template: [k]}: the k-list file's e3_x lists, each checked."""
    try:
        lists = json.loads(raw).get("e3_x")
    except (ValueError, AttributeError):
        lists = None
    if not isinstance(lists, dict) or not lists:
        raise Refused("the k-list file has no e3_x lists")
    for name, ks in lists.items():
        m = LIST_NAME.match(name)
        if not m or m.group(1) not in CELL_N or int(m.group(2)) >= CELL_N[m.group(1)]:
            raise Refused("an e3_x list does not name a template")
        n, j = CELL_N[m.group(1)], int(m.group(2))
        if not isinstance(ks, list) or len(set(ks)) != len(ks) or any(
                type(k) is not int or not block[0] <= k <= block[1] or k % n != j for k in ks):
            raise Refused(f"e3_x {name}: a k outside the E3 block, of another template, or listed twice")
    return lists


def plan(jobs, lists: dict, klists_sha256: str, sealed: str) -> dict:
    """{template job name: {version, cell, ks, cmd, folder}}, from the jobs and k-list files alone."""
    if not isinstance(jobs, list):
        raise Refused("the jobs file is not a list of jobs")
    listed = {(name.split("|")[0], k) for name, ks in lists.items() for k in ks}
    held, used, names = {}, {}, set()
    for job in jobs:
        name = job.get("name") if isinstance(job, dict) else None
        if not isinstance(name, str) or name in names:
            raise Refused("a job without a name, or a job name twice")
        names.add(name)
        if not name.startswith("x-"):
            continue  # not a census X job
        cmd = job.get("cmd")
        if not isinstance(cmd, list) or not all(isinstance(t, str) for t in cmd):
            raise Refused(f"job {name}: its command is not a list of strings")
        cell = opt(cmd, "--cells", name)
        try:
            ks = [int(t) for t in opt(cmd, "--k", name).split(",")]
        except ValueError:
            raise Refused(f"job {name}: its --k is not a list of integers") from None
        if len(set(ks)) != len(ks):
            raise Refused(f"job {name}: a k twice in its --k")
        m = TEMPLATE_JOB.match(name)
        if m is None:
            if any((cell, k) in listed for k in ks):
                raise Refused(f"job {name}: a census X job that is not a template job holds a listed k")
            continue
        v, j = m.group(1), int(m.group(4))
        if (cell != f"{m.group(2)}/{m.group(3)}" or "run" not in cmd or "--subsample" in cmd
                or not any(t.replace("\\", "/").endswith("/census_reported.py") for t in cmd)):
            raise Refused(f"job {name}: not a census_reported.py run job of its name's cell without --subsample")
        if opt(cmd, "--klists-sha256", name).lower() != klists_sha256.lower():
            raise Refused(f"job {name}: its --klists-sha256 is not the value passed")
        if not opt(cmd, "--version-src", name).replace("\\", "/").rstrip("/").endswith(f"/src-{v}"):
            raise Refused(f"job {name}: its --version-src is not its version's export")
        folder = os.path.join(sealed, "x", v, name)
        if not same_path(opt(cmd, "--out", name), folder):
            raise Refused(f"job {name}: its --out is not <sealed root>/x/<version>/<name>")
        in_list = set(lists.get(f"{cell}|j{j}", ()))
        for k in ks:
            if k not in in_list:
                raise Refused(f"job {name}: k {k} is not in its template's e3_x list")
            if (v, cell, k) in held:
                raise Refused(f"k {k} at {v}: held by two template jobs")
            held[(v, cell, k)] = name
        used[name] = dict(version=v, cell=cell, ks=ks, cmd=cmd, folder=folder)
    want = {(v, name.split("|")[0], k) for v in VERSIONS for name, ks in lists.items() for k in ks}
    if set(held) != want:
        raise Refused("the template jobs do not hold every listed draw at both versions")
    return used


def read_job(name: str, u: dict, runner_out: str, man: dict) -> dict:
    """One template job's checks on its runner record and folder: its draws, 'no clean draw' lines and pairing lines."""
    rel = f"x/{u['version']}/{name}"
    try:
        done = json.loads(read_bytes(os.path.join(runner_out, name, "DONE.json")))
    except (OSError, ValueError):
        raise Refused(f"job {name}: its runner DONE.json cannot be read") from None
    if not (isinstance(done, dict) and done.get("name") == name and done.get("cmd") == u["cmd"]
            and done.get("ok") is True and type(done.get("returncode")) is int and done["returncode"] == 0):
        raise Refused(f"job {name}: its runner DONE.json does not give its name and command, ok and return code 0")
    logs = {}
    for f in ("pairing.jsonl", "timing.jsonl"):
        try:
            raw = read_bytes(os.path.join(u["folder"], f))
        except OSError:
            raise Refused(f"job {name}: its {f} cannot be read") from None
        if man.get(f"{rel}/{f}") != sha256(raw):
            raise Refused(f"job {name}: its {f} is not the final manifest's")
        logs[f] = raw
    ks = set(u["ks"])
    nc, pl = {}, {}
    try:
        for ln in logs["timing.jsonl"].decode("utf-8").split("\n"):
            if NO_CLEAN not in ln:
                continue  # a drawn k's line: it carries the draw's census summary, and is never parsed
            r = json.loads(ln)
            if not isinstance(r, dict) or r.get("status") != NO_CLEAN:
                continue
            k = r.get("k")
            if r.get("cell") != u["cell"] or type(k) is not int or k not in ks or k in nc:
                raise Refused(f"job {name}: a 'no clean draw' line of another cell or k, or one twice")
            nc[k] = ln
        for ln in logs["pairing.jsonl"].decode("utf-8").split("\n"):
            if not ln.strip():
                continue
            r = json.loads(ln)
            k = r.get("k") if isinstance(r, dict) else None
            if (type(k) is not int or k not in ks or r.get("cell") != u["cell"] or r.get("status") != "ok"
                    or type(r.get("attempt")) is not int or not str(r.get("version", "")).startswith(u["version"])):
                raise Refused(f"job {name}: a pairing line that is not an ok line of its cell, version and k")
            if k in pl and pl[k][0] != ln:
                raise Refused(f"job {name}: two different pairing lines for k {k}")
            pl[k] = (ln, r["attempt"])
    except ValueError:  # not UTF-8, or a line that is not JSON
        raise Refused(f"job {name}: its pairing.jsonl or timing.jsonl is not UTF-8 JSON lines") from None
    fg = u["cell"].replace("/", "_")
    try:
        cells = sorted(d for d in os.listdir(u["folder"]) if CELL_DIR.match(d))
        kdirs = set(os.listdir(os.path.join(u["folder"], fg))) if cells == [fg] else None
    except OSError:
        raise Refused(f"job {name}: its folder cannot be listed") from None
    if cells != [fg]:
        raise Refused(f"job {name}: its folder does not hold exactly one cell folder, its own")
    drawn = [k for k in u["ks"] if k not in nc]
    if kdirs != {f"k{k:05d}" for k in drawn}:
        raise Refused(f"job {name}: its k folders are not the k of its --k that have no 'no clean draw' line")
    if set(pl) != set(drawn):
        raise Refused(f"job {name}: its pairing lines are not one for each k with a draw")
    draws = []
    for k in drawn:
        kd = os.path.join(u["folder"], fg, f"k{k:05d}")
        try:
            ents = os.listdir(kd)
        except OSError:
            raise Refused(f"job {name}: k {k}: its folder cannot be listed") from None
        if len(ents) != 1 or not A_DIR.match(ents[0]) or not os.path.isdir(os.path.join(kd, ents[0])):
            raise Refused(f"job {name}: k {k}: its folder does not hold exactly one attempt folder")
        att = ents[0]
        if int(att[1:]) != pl[k][1]:
            raise Refused(f"job {name}: k {k}: its pairing line's attempt is not its folder's")
        path = f"{rel}/{fg}/k{k:05d}/{att}/census.json"
        if path not in man:
            raise Refused(f"job {name}: k {k}: its census.json is not in the final manifest")
        draws.append(dict(k=k, fg=fg, att=att, src=os.path.join(kd, att, "census.json"), sha=man[path]))
    return dict(draws=draws, no_clean=[nc[k] for k in u["ks"] if k in nc], pairing={k: pl[k][0] for k in drawn})


def write(out_dir: str, used: dict, found: dict) -> str:
    """The view and the pairing files, under .tmp names first; on any failure, what this run made is removed."""
    made, counts, nc_lines, pairing = [], {v: 0 for v in VERSIONS}, {v: [] for v in VERSIONS}, {v: {} for v in VERSIONS}
    tmp = os.path.join(out_dir, "x-view.tmp")
    try:
        os.mkdir(tmp)
        made.append(tmp)
        for name in sorted(used):
            u, f = used[name], found[name]
            v = u["version"]
            for d in f["draws"]:
                raw = read_bytes(d["src"])
                if sha256(raw) != d["sha"]:
                    raise Refused(f"job {name}: k {d['k']}: its census.json is not the final manifest's")
                dst = os.path.join(tmp, v, d["fg"], f"k{d['k']:05d}", d["att"], "census.json")
                os.makedirs(os.path.dirname(dst))
                with open(dst, "xb") as fh:
                    fh.write(raw)
                if sha256(read_bytes(dst)) != d["sha"]:
                    raise Refused(f"job {name}: k {d['k']}: its copy does not hash back")
                counts[v] += 1
            nc_lines[v] += f["no_clean"]
            for k, ln in f["pairing"].items():
                pairing[v][(u["cell"], k)] = ln
        for v in VERSIONS:
            if nc_lines[v]:
                os.makedirs(os.path.join(tmp, v), exist_ok=True)
                with open(os.path.join(tmp, v, "timing.jsonl"), "xb") as fh:
                    fh.write("".join(ln + "\n" for ln in nc_lines[v]).encode("utf-8"))
            p = os.path.join(out_dir, f"PAIRING-X-{v}.jsonl.tmp")
            with open(p, "xb") as fh:
                made.append(p)
                fh.write("".join(pairing[v][key] + "\n" for key in sorted(pairing[v])).encode("utf-8"))
        final = os.path.join(out_dir, "x-view")
        retried(os.rename, tmp, final)
        made[0] = final
        for v in VERSIONS:
            p = os.path.join(out_dir, f"PAIRING-X-{v}.jsonl")
            retried(os.rename, p + ".tmp", p)
            made[made.index(p + ".tmp")] = p
    except BaseException as e:
        left = False
        for p in made:
            try:
                retried(shutil.rmtree if os.path.isdir(p) else os.remove, p)
            except OSError:
                left = left or os.path.lexists(p)
        if left:
            raise Left(e) from None
        raise
    old, head = VERSIONS
    return (f"{TOOL} build: wrote x-view (census.json: {counts[old]} at {old}, {counts[head]} at {head}; 'no clean "
            f"draw' lines: {len(nc_lines[old]) + len(nc_lines[head])}) and PAIRING-X-{old}.jsonl, "
            f"PAIRING-X-{head}.jsonl (lines: {len(pairing[old])}, {len(pairing[head])})")


def build(a, block=E3_BLOCK) -> str:
    """build, or with a.cmd == 'check' every check that needs no census.json (nothing is written)."""
    try:  # the checks on the files alone: a refusal here comes before any job or runner folder is read
        if a.cmd == "build" and not os.path.isdir(a.out_dir):
            raise Refused("--out-dir is not an existing folder")
        if a.cmd == "build" and any(os.path.lexists(os.path.join(a.out_dir, o)) for o in OUTPUTS):
            raise Refused("--out-dir holds an output of this script; nothing is overwritten")
        jobs_raw = checked_file(a.jobs, a.jobs_sha256, "jobs file")
        lists = read_lists(checked_file(a.klists, a.klists_sha256, "k-list file"), block)
        man = read_manifest(checked_file(a.manifest, a.manifest_sha256, "final manifest"))
        try:
            jobs = json.loads(jobs_raw)
        except ValueError:
            raise Refused("the jobs file is not JSON") from None
        used = plan(jobs, lists, a.klists_sha256, os.path.dirname(os.path.normpath(a.runner_out)))
    except Refused as e:
        raise Refused(f"{BEFORE}: {e}") from None
    found = {name: read_job(name, used[name], a.runner_out, man) for name in sorted(used)}
    if a.cmd == "check":
        old, head = VERSIONS
        n = {v: sum(len(found[x]["draws"]) for x in used if used[x]["version"] == v) for v in VERSIONS}
        return (f"{TOOL} check: pass (template jobs: {len(used)}; draws: {n[old]} at {old}, {n[head]} at {head}; "
                f"'no clean draw' lines: {sum(len(f['no_clean']) for f in found.values())}; no census.json was read)")
    return write(a.out_dir, used, found)


# ----------------------------------------------------------------------------------------------------- selftest


def selftest(tmp=None) -> int:
    """Fake sealed folders with development k: the build, the view read back by xweights.load, and every refusal."""
    import tempfile

    base = os.path.abspath(tmp or tempfile.mkdtemp(prefix="x-view-selftest-"))
    os.makedirs(base, exist_ok=True)
    spec = importlib.util.spec_from_file_location("h3b_xweights", os.path.join(HERE, "xweights.py"))
    XW = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(XW)  # it checks ../h3a/klists.py against its pin
    K = XW.K
    old, head = VERSIONS
    fails, n = [], [0]

    def check(cond, what):
        n[0] += 1
        if not cond:
            fails.append(what)

    check(K.VERSIONS == VERSIONS and K.CELL_N == CELL_N and tuple(K.E3_BLOCK) == E3_BLOCK,
          "the constants equal h3a/klists.py's")
    dev = [b for b in K.BLOCKS if b["name"] == "dev-census"][0]
    block = (dev["lo"], dev["hi"])
    nc_key = (head, "F2/G-ind", 11011)  # a k with no clean draw, at HEAD only
    att1 = ("F1/G-ind", 11001)  # a draw at attempt 1, at both versions
    twice = ("F1/G-epa", 11002)  # a pairing line written twice, identically (a resumed draw)

    def wb(path, raw):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(raw)

    def sha(path):
        return sha256(read_bytes(path))

    def files(d):  # {path under d: SHA-256} of every file under d
        return {os.path.relpath(os.path.join(dp, f), d): sha(os.path.join(dp, f))
                for dp, _, fs in os.walk(d) for f in fs}

    traps = [True]

    def trap(path):  # a file the build must never open: a folder, which open() refuses
        if traps[0]:
            os.makedirs(path)

    def add_job(c, v, name, cell, ks, sub=False):
        fg = cell.replace("/", "_")
        jd = os.path.join(c["sealed"], "x", v, name)
        cmd = (["py", "-P", "research/census_reported.py", "run", "--block", "E3", "--version-src",
                f"D:/data/census/src-{v}", "--klists", c["klp"], "--klists-sha256", c["klsha"], "--checks", "all"]
               + (["--subsample", "S.json", "--subsample-sha256", "0" * 64] if sub else [])
               + ["--out", jd.replace("\\", "/"), "--cells", cell, "--k", ",".join(map(str, ks))])
        c["jobs"].append(dict(name=name, cmd=cmd, cwd="C:/opsbench", env={}))
        wb(os.path.join(c["runner"], name, "DONE.json"),
           json.dumps(dict(name=name, cmd=cmd, ok=True, returncode=0, cpu_s=1.5, wall_s=2.0)).encode())
        for f in ("stdout.txt", "stderr.txt", "attempts.jsonl"):
            trap(os.path.join(c["runner"], name, f))
        for f in ("census_x-output.txt", "run.json", "census_reported.jsonl", "tmp"):
            trap(os.path.join(jd, f))
        pairing, timing = [], []
        for k in ks:
            if sub:  # never read: with traps, its records are folders
                if traps[0]:
                    trap(os.path.join(jd, fg, f"k{k:05d}", "a000", "census.json"))
                else:
                    wb(os.path.join(jd, fg, f"k{k:05d}", "a000", "census.json"), b"{}")
                continue
            if (v, cell, k) == nc_key:
                timing.append(json.dumps(dict(cell=cell, k=k, status=NO_CLEAN, redraws=[3])))
                continue
            att = 1 if (cell, k) == att1 else 0
            rel = f"x/{v}/{name}/{fg}/k{k:05d}/a{att:03d}/census.json"
            rec = XW._rec(cell, k, v, [("gold_rule", "rule_unstated")] if k % 3 == 0 else [])
            rec["attempt"] = att
            wb(os.path.join(c["sealed"], rel), json.dumps(rec).encode())
            c["man"][rel] = sha(os.path.join(c["sealed"], rel))
            for f in ("task.pkl", "SHA256SUMS", "r1"):
                trap(os.path.join(c["sealed"], os.path.dirname(rel), f))
            pl = json.dumps(dict(cell=cell, k=k, attempt=att, redraws=[], task_id=f"t{k}", plant=f"p{k}", faults="f",
                                 archetype="station", control=None, drive=[False], status="ok", version=v + "0" * 33))
            pairing += [pl, pl] if (cell, k) == twice else [pl]
            timing.append(json.dumps(dict(cell=cell, k=k, attempt=att, archetype="station", X=1, X_inputs=0,
                                          declared=[], errors=[])))
        for f, lines in (("pairing.jsonl", pairing), ("timing.jsonl", timing)):
            wb(os.path.join(jd, f), "".join(x + "\n" for x in lines).encode())
            c["man"][f"x/{v}/{name}/{f}"] = sha(os.path.join(jd, f))

    def make(tag, with_traps=False, only=None):
        """A fake sealed folder: every template (only: those named), each with its jobs, runner records and logs."""
        traps[0] = with_traps
        root = os.path.join(base, tag)
        if os.path.exists(root):
            shutil.rmtree(root)
        c = dict(root=root, sealed=os.path.join(root, "sealed-h3a"), out=os.path.join(root, "out"), jobs=[], man={})
        c["runner"] = os.path.join(c["sealed"], "runner")
        os.makedirs(c["out"])
        c["lists"] = {f"{cell}|j{j}": [11000 + j + nn * i for i in range({("F4/G-epa", 2): 4, ("F2/G-ind", 3): 2}
                                                                            .get((cell, j), 1))]
                      for cell, nn in CELL_N.items() for j in range(nn) if only is None or f"{cell}|j{j}" in only}
        c["klp"] = os.path.join(root, "KLISTS.json")
        wb(c["klp"], json.dumps(dict(digest="x", e3_x=c["lists"])).encode())
        c["klsha"] = sha(c["klp"])
        for v in VERSIONS:
            for tname, ks in c["lists"].items():
                cell, jj = tname.split("|")
                parts = [ks[:2], ks[2:]] if tname == "F4/G-epa|j2" else [ks]  # a template in two chunks
                for ci, part in enumerate(parts, 1):
                    add_job(c, v, f"x-{v}-{cell.replace('/', '_')}-{jj}-c{ci:02d}", cell, part)
            add_job(c, v, f"x-{v}-F3_G-ind-sub-c01", "F3/G-ind", [11056, 11057], sub=True)  # k in no list
        c["jobs"].append(dict(name=f"s-{head}-k11000", cmd=["py", "research/e3_gate_run.py", "--stage", "screen"]))
        return c

    def finish(c):
        jp, mp = os.path.join(c["root"], "JOBS.json"), os.path.join(c["root"], "MANIFEST.sha256")
        wb(jp, json.dumps(c["jobs"]).encode())
        wb(mp, "".join(f"{h}  {p}\n" for p, h in sorted(c["man"].items())).encode())
        return ["build", "--jobs", jp, "--jobs-sha256", sha(jp), "--klists", c["klp"], "--klists-sha256", c["klsha"],
                "--manifest", mp, "--manifest-sha256", sha(mp), "--runner-out", c["runner"], "--out-dir", c["out"]]

    def run(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(argv, _block=block)
        return code, buf.getvalue().strip()

    def job(c, v, name):
        return [x for x in c["jobs"] if x["name"] == f"x-{v}-{name}"][0]

    def jd(c, v, name):
        return os.path.join(c["sealed"], "x", v, f"x-{v}-{name}")

    # 1. check, then the build, and the view read back by xweights.load
    c = make("ok", with_traps=True)
    argv = finish(c)
    chk = ["check"] + argv[1:argv.index("--out-dir")]
    code, line = run(chk)
    check(code == 0 and line == (f"{TOOL} check: pass (template jobs: 86; draws: 46 at {old}, 45 at {head}; 'no clean "
                                 f"draw' lines: 1; no census.json was read)") and os.listdir(c["out"]) == [],
          f"check passes and writes nothing: {code} {line}")
    code, line = run(argv)
    check(code == 0 and line == (f"{TOOL} build: wrote x-view (census.json: 46 at {old}, 45 at {head}; 'no clean draw' "
                                 f"lines: 1) and PAIRING-X-{old}.jsonl, PAIRING-X-{head}.jsonl (lines: 46, 45)"),
          f"the build and its line: {code} {line}")
    view = os.path.join(c["out"], "x-view")
    try:
        draws, nc, info = XW.load([view], c["klp"], c["klsha"], e3_block=block)
        res = XW.estimate(draws, nc)
        check(len(draws) == 91 and nc == [nc_key] and info["not_in_lists"] == 0 and info["missing_from_lists"] == [],
              "xweights reads the view: every listed draw, the k with no clean draw, nothing outside the lists")
        check(res["pairs"]["n_pairs"] == 45 and res["pairs"]["attempt_differs"] == []
              and res["per_version"][head]["no_clean_draw"] == [list(nc_key[1:])]
              and sum(d["attempt"] == 1 for d in draws) == 2, "pairs, attempts and the no-clean k, read by xweights")
    except Exception as e:  # noqa: BLE001
        check(False, f"xweights could not read the view: {type(e).__name__}: {e}")
    same = True
    for rel in c["man"]:
        if rel.endswith("/census.json"):
            v, name, rest = rel.split("/")[1], rel.split("/")[2], rel.split("/", 3)[3]
            same &= read_bytes(os.path.join(c["sealed"], rel)) == read_bytes(os.path.join(view, v, rest))
    check(same, "each copy is the source's bytes")
    with open(os.path.join(view, head, "timing.jsonl"), encoding="utf-8") as fh:
        check(fh.read() == json.dumps(dict(cell="F2/G-ind", k=11011, status=NO_CLEAN, redraws=[3])) + "\n",
              "the view's timing.jsonl holds the 'no clean draw' line only")
    check(not os.path.exists(os.path.join(view, old, "timing.jsonl")), "no timing.jsonl at a version without one")
    for v, nd in ((old, 46), (head, 45)):
        with open(os.path.join(c["out"], f"PAIRING-X-{v}.jsonl"), encoding="utf-8") as fh:
            got = fh.read().split("\n")[:-1]
        src = set()
        for x in c["jobs"]:
            if x["name"].startswith(f"x-{v}-") and "-sub-" not in x["name"]:
                with open(os.path.join(jd(c, v, x["name"][len(f"x-{v}-"):]), "pairing.jsonl"), encoding="utf-8") as fh:
                    src |= {ln for ln in fh.read().split("\n") if ln}
        keys = [(json.loads(x)["cell"], json.loads(x)["k"]) for x in got]
        check(len(got) == nd and set(got) == src and keys == sorted(set(keys)),
              f"PAIRING-X-{v}.jsonl: each draw's line once, byte for byte, in (cell, k) order")
    check(sorted(os.listdir(c["out"])) == ["PAIRING-X-0bc65c2.jsonl", "PAIRING-X-6613304.jsonl", "x-view"],
          "the outputs, and no .tmp name, in --out-dir")
    before = files(c["out"])
    code, line = run(argv)
    check(code == 2 and "nothing is overwritten" in line and len(before) == 91 + 1 + 2 and files(c["out"]) == before,
          "a second build is refused, and every file of the first build is left as it was")

    # 2. a census.json is never parsed: one that is not JSON is copied like any other
    c = make("notjson", with_traps=True)
    rel = f"x/{old}/x-{old}-F3_G-epa-j1-c01/F3_G-epa/k11001/a000/census.json"
    wb(os.path.join(c["sealed"], rel), b"{ not json")
    c["man"][rel] = sha(os.path.join(c["sealed"], rel))
    code, line = run(finish(c))
    check(code == 0 and read_bytes(os.path.join(c["out"], "x-view", old, "F3_G-epa", "k11001", "a000",
                                                "census.json")) == b"{ not json", "a census.json is never parsed")

    # 3. refusals: each leaves nothing in --out-dir
    small = {"F1/G-ind|j1", "F1/G-epa|j2", "F2/G-ind|j3", "F4/G-epa|j2", "F4/G-ind|j3"}  # att1, twice, nc, chunks
    pre_read = {"sha-jobs", "sha-klists", "sha-manifest", "no-out-dir", "out-exists", "list-bad", "job-out",
                "job-klsha", "job-cell", "job-subsample", "job-version", "job-k-unlisted", "k-unheld", "sub-listed"}

    def refuses(tag, want, edit=None, argv_edit=None, done_edit=None, also=()):
        """A refusal with 'want' in its line, marked as before or after reading folders, that writes nothing."""
        c = make(tag, only=small | set(also))
        if edit:
            edit(c)
        a = finish(c)
        if done_edit:
            done_edit(c)
        if argv_edit:
            a = argv_edit(c, a)
        before = sorted(os.listdir(c["out"]))
        code, line = run(a)
        pre = want == COMMAND_LINE or (BEFORE in line) == (tag in pre_read)
        check(code == 2 and want in line and pre and sorted(os.listdir(c["out"])) == before,
              f"{tag}: expected exit 2, '{want}', {'before' if tag in pre_read else 'after'} reading folders, and "
              f"nothing written: {code} {line}")

    def set_arg(flag, val):
        def f(c, a):
            a = list(a)
            a[a.index(flag) + 1] = val
            return a
        return f

    def set_cmd(v, name, flag, val, insert=False):
        def f(c):
            cmd = job(c, v, name)["cmd"]
            if insert:
                cmd[cmd.index("--out"):cmd.index("--out")] = [flag, val]
            else:
                cmd[cmd.index(flag) + 1] = val
            wb(os.path.join(c["runner"], f"x-{v}-{name}", "DONE.json"),
               json.dumps(dict(name=f"x-{v}-{name}", cmd=cmd, ok=True, returncode=0)).encode())
        return f

    def set_done(v, name, **kw):
        def f(c):
            p = os.path.join(c["runner"], f"x-{v}-{name}", "DONE.json")
            d = json.loads(read_bytes(p))
            d.update(kw)
            wb(p, json.dumps(d).encode())
        return f

    def set_lines(v, name, f, edit, rehash=True):
        def g(c):
            p = os.path.join(jd(c, v, name), f)
            with open(p, encoding="utf-8") as fh:
                lines = [x for x in fh.read().split("\n") if x]
            wb(p, "".join(x + "\n" for x in edit(lines)).encode())
            if rehash:
                c["man"][f"x/{v}/x-{v}-{name}/{f}"] = sha(p)
        return g

    def pl_edit(**kw):
        return lambda lines: [json.dumps(dict(json.loads(lines[0]), **kw))] + lines[1:]

    refuses("sha-jobs", "the jobs file's SHA-256 is not the value passed", argv_edit=set_arg("--jobs-sha256", "0" * 64))
    refuses("sha-klists", "the k-list file's SHA-256 is not the value passed",
            argv_edit=set_arg("--klists-sha256", "0" * 64))
    refuses("sha-manifest", "the final manifest's SHA-256 is not the value passed",
            argv_edit=set_arg("--manifest-sha256", "0" * 64))
    refuses("no-out-dir", "--out-dir is not an existing folder",
            argv_edit=lambda c, a: set_arg("--out-dir", os.path.join(c["root"], "absent"))(c, a))
    refuses("out-exists", "nothing is overwritten", edit=lambda c: os.makedirs(os.path.join(c["out"], "x-view.tmp")))
    refuses("option-twice", COMMAND_LINE, argv_edit=lambda c, a: a + ["--out-dir", c["out"]])
    refuses("option-short", COMMAND_LINE, argv_edit=lambda c, a: [t if t != "--runner-out" else "--runner" for t in a])
    refuses("list-bad", "e3_x F2/G-ind|j1: a k outside the E3 block",
            edit=lambda c: wb(c["klp"], json.dumps(dict(e3_x=dict(c["lists"], **{"F2/G-ind|j1": [11002]}))).encode()),
            argv_edit=lambda c, a: set_arg("--klists-sha256", sha(c["klp"]))(c, a))
    refuses("job-out", also=["F2/G-ind|j4"], want="its --out is not",
            edit=set_cmd(old, "F2_G-ind-j4-c01", "--out", "D:/elsewhere"))
    refuses("job-klsha", also=["F2/G-ind|j4"], want="its --klists-sha256 is not the value passed",
            edit=set_cmd(head, "F2_G-ind-j4-c01", "--klists-sha256", "1" * 64))
    refuses("job-cell", also=["F3/G-epa|j1"], want="not a census_reported.py run job",
            edit=set_cmd(old, "F3_G-epa-j1-c01", "--cells", "F3/G-ind"))
    refuses("job-subsample", also=["F3/G-ind|j0"], want="not a census_reported.py run job",
            edit=set_cmd(old, "F3_G-ind-j0-c01", "--subsample", "S.json", insert=True))
    refuses("job-version", also=["F1/G-ind|j0"], want="its --version-src is not",
            edit=set_cmd(head, "F1_G-ind-j0-c01", "--version-src", "D:/data/census/src-0bc65c2"))
    refuses("job-k-unlisted", also=["F3/G-ind|j0"], want="k 11008 is not in its template's e3_x list",
            edit=set_cmd(old, "F3_G-ind-j0-c01", "--k", "11000,11008"))
    refuses("k-unheld", "do not hold every listed draw", edit=set_cmd(old, "F4_G-epa-j2-c02", "--k", "11010"))
    refuses("sub-listed", also=["F3/G-ind|j0"], want="not a template job holds a listed k",
            edit=set_cmd(head, "F3_G-ind-sub-c01", "--k", "11056,11000"))
    refuses("done-not-ok", also=["F1/G-epa|j3"], want="its runner DONE.json does not give",
            done_edit=set_done(old, "F1_G-epa-j3-c01", ok=False))
    refuses("check-done-not-ok", also=["F1/G-epa|j3"], want="its runner DONE.json does not give",
            done_edit=set_done(old, "F1_G-epa-j3-c01", ok=False),
            argv_edit=lambda c, a: ["check"] + a[1:a.index("--out-dir")])
    refuses("done-rc", also=["F1/G-epa|j3"], want="its runner DONE.json does not give",
            done_edit=set_done(head, "F1_G-epa-j3-c01", returncode=1))
    refuses("done-cmd", also=["F4/G-ind|j1"], want="its runner DONE.json does not give",
            done_edit=set_done(head, "F4_G-ind-j1-c01", cmd=["py", "other"]))
    refuses("done-missing", also=["F2/G-ind|j6"], want="its runner DONE.json cannot be read",
            done_edit=lambda c: os.remove(os.path.join(c["runner"], f"x-{old}-F2_G-ind-j6-c01", "DONE.json")))
    refuses("census-changed", "its census.json is not the final manifest's",  # the last job copied: cleanup tested
            done_edit=lambda c: wb(os.path.join(jd(c, head, "F4_G-ind-j3-c01"), "F4_G-ind", "k11003", "a000",
                                                "census.json"), b"{}"))
    refuses("census-unlisted", also=["F2/G-ind|j2"], want="its census.json is not in the final manifest",
            edit=lambda c: c["man"].pop(f"x/{old}/x-{old}-F2_G-ind-j2-c01/F2_G-ind/k11002/a000/census.json"))
    refuses("two-attempts", also=["F2/G-ind|j2"], want="does not hold exactly one attempt folder",
            edit=lambda c: wb(os.path.join(jd(c, old, "F2_G-ind-j2-c01"), "F2_G-ind", "k11002", "a001",
                                           "census.json"), b"{}"))
    refuses("k-folder-missing", also=["F2/G-ind|j5"], want="its k folders are not",
            edit=lambda c: shutil.rmtree(os.path.join(jd(c, old, "F2_G-ind-j5-c01"), "F2_G-ind", "k11005")))
    refuses("k-folder-extra", also=["F2/G-ind|j5"], want="its k folders are not",
            edit=lambda c: os.makedirs(os.path.join(jd(c, old, "F2_G-ind-j5-c01"), "F2_G-ind", "k11013", "a000")))
    refuses("both", "its k folders are not",
            edit=set_lines(old, "F2_G-ind-j3-c01", "timing.jsonl",
                           lambda ls: ls + [json.dumps(dict(cell="F2/G-ind", k=11011, status=NO_CLEAN))]))
    refuses("cell-folder-extra", also=["F1/G-ind|j2"], want="exactly one cell folder",
            edit=lambda c: os.makedirs(os.path.join(jd(c, head, "F1_G-ind-j2-c01"), "F2_G-ind")))
    refuses("pairing-status", also=["F1/G-ind|j2"], want="a pairing line that is not an ok line",
            edit=set_lines(old, "F1_G-ind-j2-c01", "pairing.jsonl", pl_edit(status="redrawn")))
    refuses("pairing-version", also=["F1/G-ind|j2"], want="a pairing line that is not an ok line",
            edit=set_lines(old, "F1_G-ind-j2-c01", "pairing.jsonl", pl_edit(version=head + "0" * 33)))
    refuses("pairing-two", also=["F1/G-ind|j2"], want="two different pairing lines",
            edit=set_lines(old, "F1_G-ind-j2-c01", "pairing.jsonl",
                           lambda ls: ls + [json.dumps(dict(json.loads(ls[0]), task_id="other"))]))
    refuses("pairing-attempt", also=["F1/G-ind|j2"], want="its pairing line's attempt is not its folder's",
            edit=set_lines(head, "F1_G-ind-j2-c01", "pairing.jsonl", pl_edit(attempt=1)))
    refuses("pairing-missing", also=["F1/G-ind|j2"], want="its pairing lines are not one for each k",
            edit=set_lines(head, "F1_G-ind-j2-c01", "pairing.jsonl", lambda ls: ls[1:]))
    refuses("pairing-not-json", also=["F1/G-ind|j2"], want="is not UTF-8 JSON lines",
            edit=set_lines(head, "F1_G-ind-j2-c01", "pairing.jsonl", lambda ls: ls + ["{ not json"]))
    refuses("timing-changed", also=["F1/G-ind|j4"], want="its timing.jsonl is not the final manifest's",
            edit=set_lines(head, "F1_G-ind-j4-c01", "timing.jsonl", lambda ls: ls + ["{}"], rehash=False))
    refuses("no-clean-other", also=["F1/G-ind|j4"], want="a 'no clean draw' line of another cell or k",
            edit=set_lines(head, "F1_G-ind-j4-c01", "timing.jsonl",
                           lambda ls: ls + [json.dumps(dict(cell="F1/G-ind", k=11009, status=NO_CLEAN))]))

    if fails:
        print(f"{TOOL} selftest: FAIL ({len(fails)} of {n[0]} checks)")
        for f in fails:
            print("  -", f)
        return 1
    print(f"{TOOL} selftest: OK ({n[0]} checks; the view read back by xweights.py, klists.py pin "
          f"{XW.H3A_KLISTS_SHA256[:12]})")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None, _block=E3_BLOCK) -> int:
    """``_block`` (the selftest only; not on the command line): the k block the e3_x lists are checked against."""
    args = sys.argv[1:] if argv is None else list(argv)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("build", "check"):
        b = sp.add_parser(cmd, add_help=False, allow_abbrev=False)
        for flag in ("--jobs", "--jobs-sha256", "--klists", "--klists-sha256", "--manifest", "--manifest-sha256",
                     "--runner-out") + (("--out-dir",) if cmd == "build" else ()):
            b.add_argument(flag, required=True)
    s = sp.add_parser("selftest", allow_abbrev=False)
    s.add_argument("--tmp", default=None)
    flags = [t.split("=", 1)[0] for t in args if t.startswith("--")]
    try:
        if len(flags) != len(set(flags)):
            raise SystemExit(2)
        with contextlib.redirect_stderr(io.StringIO()):
            a = ap.parse_args(args)
    except SystemExit as e:
        if e.code in (0, None):
            raise  # the top-level -h
        print(COMMAND_LINE)
        return 2
    if a.cmd == "selftest":
        return selftest(a.tmp)
    try:
        print(build(a, _block))
    except Refused as e:
        print(f"{TOOL}: refused ({e})")
        return 2
    except Left as e:
        why = e.args[0]
        what = f"refused ({why})" if isinstance(why, Refused) else "stopped" if isinstance(
            why, KeyboardInterrupt) else f"failed (an unexpected {type(why).__name__})"
        print(f"{TOOL}: {what}{LEFT}")
        return 2
    except KeyboardInterrupt:
        print(f"{TOOL}: stopped")
        return 2
    except Exception as e:  # noqa: BLE001 - its type only: a message could quote a line of a log
        print(f"{TOOL}: failed (an unexpected {type(e).__name__}; nothing more is shown)")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
