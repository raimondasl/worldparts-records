"""H3a: the sealed folder of the E3 runs (PREREG-H3A section 7). Standard library only.

    counts   SEALED --jobs JOBS.json            per block: finished, failed, not finished; and whether the runner is
                                                alive. Opens only JOBS.json and DONE.json files (ok, returncode); the
                                                runner's state file is only stat()ed for its age. The full-gate block,
                                                if the jobs file has one, shows only "all finished: yes/no"
    manifest SEALED --jobs JOBS.json --out M    SHA-256 of every file, sorted; written outside the sealed folder (into
             [--final]                          the closed manifest folder). Prints only its SHA-256, the UTC time and
                                                pending counts per block; the pending job names go to M.pending.txt
                                                beside it. --final refuses while any job is unfinished
    verify   SEALED M [--since EARLIER --jobs JOBS.json] [--names]
                                                exact: no missing, changed or extra file. --since: the rule of 7.5.4
                                                (finished jobs unchanged; extras only under jobs pending then).
                                                Counts only, unless --names (after unsealing)
    chain    --jobs JOBS.json M1 M2 ... Mn [--names]   each manifest against the one before it, by the --since rule
    classify SEALED --jobs JOBS.json            each failed job's block and failure class (never its name, never
                                                its text): from DONE.json's returncode and the exception class on the
                                                last traceback line of its stderr.txt (7.4.2)
    scan     --mode sealed|embargo FILE ...     transcripts (sealed: closed paths, job names, reported census k in
                                                commands) or the public-entry texts (embargo: CLadder's name and
                                                arXiv id); prints file, line, kind and category, never the text
    filelist --out FREEZE.sha256 [--git-repo DIR --git-commit SHA] LABEL=PATH | LABEL=git:PATH ...
                                                the freeze manifest of named files (PREREG-H3A 2.2): one line per file,
                                                "<sha256>  <label>", in the order given; git: items are hashed from
                                                the bytes of `git show <commit>:<path>`
    selftest [--tmp DIR]

The manifest is in ``sha256sum`` format: ``<64 hex>  <path relative to SEALED, with forward slashes>``, one line per
file, sorted by path (byte order of the UTF-8 path), LF line ends. A symbolic link or junction anywhere in the sealed
folder stops manifest and verify (its files would fall outside both).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

DONE = "DONE.json"
BLOCKS = {"x": "census X", "s": "screen", "f": "full gate"}  # a job name starts with its block letter and "-"
# the runner's own files, rewritten while it runs (courtesy_run.py STATE_FILE, LOG_FILE, the pool lock; the console
# redirect of Appendix B); compared case-insensitively
VOLATILE = {"runner/courtesy_run.json", "runner/courtesy_run.log", "runner/console.txt", "runner/pool.lock",
            "runner/pool.json"}
STATE = os.path.join("runner", "COURTESY_RUN.json")


def volatile(r: str) -> bool:
    """A runner file (VOLATILE), or a temporary file the runner writes directly in runner/ and then replaces
    (courtesy_run's COURTESY_RUN.json.<pid>.tmp, POOL.json.<pid>.tmp)."""
    lo = r.lower()
    return lo in VOLATILE or (lo.startswith("runner/") and lo.count("/") == 1 and lo.endswith(".tmp"))
ALIVE_S = 120  # the runner rewrites its state file every 5 s while it runs
CLOSED_MANIFESTS = "D:/worldparts-data/census/sealed-h3a-manifests"


def block_of(name: str) -> str:
    b = name.split("-", 1)[0]
    return BLOCKS.get(b, "other")


def load_jobs(path: str) -> list:
    with open(path, encoding="utf-8") as fh:
        jobs = json.load(fh)
    names = [j["name"] for j in jobs]
    if len(set(n.lower() for n in names)) != len(names):
        raise SystemExit("job names repeat")
    return jobs


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------------------------------------------- counts


def counts(sealed: str, jobs_path: str, full_detail: bool = False) -> dict:
    """Per block: ok, failed, pending; plus 'alive'. Opens JOBS.json and each existing <runner>/<job>/DONE.json,
    nothing else. The full-gate block shows only whether every job finished, unless full_detail (after H3b)."""
    runner = os.path.join(sealed, "runner")
    out = {}
    for jb in load_jobs(jobs_path):
        name = jb["name"]
        c = out.setdefault(block_of(name), dict(ok=0, failed=0, pending=0))
        p = os.path.join(runner, name, DONE)
        if not os.path.isfile(p):
            c["pending"] += 1
            continue
        with open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
        if rec.get("ok") is True and rec.get("returncode") == 0:
            c["ok"] += 1
        else:
            c["failed"] += 1
    if "full gate" in out and not full_detail:
        out["full gate"] = dict(all_finished=out["full gate"]["pending"] == 0)
    st = os.path.join(sealed, STATE)
    out["alive"] = os.path.isfile(st) and time.time() - os.stat(st).st_mtime <= ALIVE_S
    return out


# ------------------------------------------------------------------------------------------------- the manifest


def sha_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_link(p: str) -> bool:
    return os.path.islink(p) or bool(getattr(os.path, "isjunction", lambda _: False)(p))


def links_in(root: str) -> list:
    found = []
    for dp, dns, fns in os.walk(root, followlinks=False):
        for n in list(dns) + list(fns):
            p = os.path.join(dp, n)
            if _is_link(p):
                found.append(os.path.relpath(p, root).replace("\\", "/"))
        dns[:] = [d for d in dns if not _is_link(os.path.join(dp, d))]
    return sorted(found)


def walk(sealed: str) -> list:
    bad = links_in(sealed)
    if bad:
        raise SystemExit(f"{len(bad)} symbolic links or junctions in the sealed folder (refused): {bad[:20]}")
    rel = []
    for dp, dns, fns in os.walk(sealed):
        dns.sort()
        for f in fns:
            rel.append(os.path.relpath(os.path.join(dp, f), sealed).replace("\\", "/"))
    return sorted(rel, key=lambda s: s.encode("utf-8"))


def state_of(sealed: str) -> dict:
    """{relative path: SHA-256}. A file that vanishes between the walk and its hash (a job's temporary file, 7.5.3)
    is left out of this manifest; nothing about it is printed."""
    out = {}
    for r in walk(sealed):
        try:
            out[r] = sha_file(os.path.join(sealed, r))
        except FileNotFoundError:
            continue
    return out


def _inside(path: str, folder: str) -> bool:
    a = os.path.normcase(os.path.abspath(path))
    b = os.path.normcase(os.path.abspath(folder))
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def manifest_bytes(state: dict) -> bytes:
    lines = [f"{state[r]}  {r}" for r in sorted(state, key=lambda s: s.encode("utf-8"))]
    return ("\n".join(lines) + "\n").encode("utf-8") if lines else b""


def write_manifest(sealed: str, out: str, jobs_path=None, final=False) -> tuple:
    """The finished set is read before the walk: a DONE.json that appears during the walk is left out, so that job
    counts as pending in this manifest (its files may still have been hashed while being written)."""
    if _inside(out, sealed):
        raise SystemExit("the manifest must be written outside the sealed folder")
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: nothing is overwritten")
    jobs = load_jobs(jobs_path) if jobs_path else []
    runner = os.path.join(sealed, "runner")
    done = {j["name"] for j in jobs if os.path.isfile(os.path.join(runner, j["name"], DONE))}
    pending = [j["name"] for j in jobs if j["name"] not in done]
    if pending and final:
        raise SystemExit(f"{len(pending)} jobs have not finished; the final manifest is made when the runs end")
    st = state_of(sealed)
    late = {f"runner/{j['name']}/{DONE}" for j in jobs if j["name"] not in done}
    st = {r: h for r, h in st.items() if r not in late}
    data = manifest_bytes(st)
    with open(out, "wb") as fh:
        fh.write(data)
    with open(out + ".pending.txt", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(n + "\n" for n in pending))
    pc = {}
    for n in pending:
        pc[block_of(n)] = pc.get(block_of(n), 0) + 1
    return len(st), hashlib.sha256(data).hexdigest(), pc


def read_manifest(path: str) -> dict:
    out = {}
    with open(path, "rb") as fh:
        for ln in fh.read().decode("utf-8").splitlines():
            if not ln:
                continue
            h, r = ln[:64], ln[66:]
            if len(h) != 64 or ln[64:66] != "  ":
                raise SystemExit(f"bad manifest line {len(out) + 1}")
            out[r] = h
    return out


# --------------------------------------------------------------------------------------------- verify and chain


def job_dirs(jobs: list, sealed: str) -> dict:
    """job name -> its folders relative to SEALED: runner/<name>/ and its --out folder (when inside SEALED)."""
    out = {}
    for j in jobs:
        ds = [f"runner/{j['name']}/"]
        cmd = j.get("cmd") or []
        if "--out" in cmd:
            o = cmd[cmd.index("--out") + 1]
            if _inside(o, sealed):
                ds.append(os.path.relpath(o, sealed).replace("\\", "/").rstrip("/") + "/")
        out[j["name"]] = ds
    return out


def since_check(earlier: dict, later: dict, jobs: list, sealed: str) -> dict:
    """PREREG-H3A 7.5.4. A job is finished at the earlier manifest when it lists runner/<job>/DONE.json. Every
    earlier file of a finished job, and every earlier file that belongs to no job, must be present and unchanged
    later. Files may differ, appear or disappear only under jobs pending at the earlier manifest, under jobs retried
    since (a new runner/<job>/DONE.failed-*.json: the runner's --retry-failed), and in the runner's own files."""
    dirs = job_dirs(jobs, sealed)
    owners = sorted(((d, n) for n, ds in dirs.items() for d in ds), key=lambda x: -len(x[0]))

    def owner(r):
        for d, n in owners:
            if r.startswith(d):
                return n
        return None

    done = {n for n in dirs if f"runner/{n}/{DONE}" in earlier}
    retried = {n for n in done if any(r.startswith(f"runner/{n}/DONE.failed-") and r not in earlier for r in later)}
    free = lambda r: volatile(r) or (owner(r) is not None and (owner(r) not in done or owner(r) in retried))
    missing = sorted(r for r in earlier if not free(r) and r not in later)
    changed = sorted(r for r in earlier if not free(r) and r in later and later[r] != earlier[r])
    extra = sorted(r for r in later if r not in earlier and not free(r))
    return dict(files=len(earlier), missing=missing, changed=changed, extra=extra, retried=len(retried),
                ok=not (missing or changed or extra))


def verify(sealed: str, manifest: str, since=None, jobs_path=None) -> dict:
    have = state_of(sealed)
    if since:
        return since_check(read_manifest(since), have, load_jobs(jobs_path), sealed)
    want = read_manifest(manifest)
    missing = sorted(set(want) - set(have))
    extra = sorted(set(have) - set(want))
    changed = sorted(r for r in set(want) & set(have) if have[r] != want[r])
    return dict(files=len(want), missing=missing, changed=changed, extra=extra, retried=0,
                ok=not (missing or changed or extra))


def chain(manifests: list, jobs_path: str, sealed: str) -> list:
    jobs = load_jobs(jobs_path)
    ms = [read_manifest(m) for m in manifests]
    return [since_check(a, b, jobs, sealed) for a, b in zip(ms, ms[1:])]


def _report(v: dict, names: bool, head: str) -> None:
    print(f"{head}: {v['files']} files listed; {len(v['missing'])} missing, {len(v['changed'])} changed, "
          f"{len(v['extra'])} extra; {v['retried']} retried jobs -> {'OK' if v['ok'] else 'DIFFERS'}")
    if names:
        for k in ("missing", "changed", "extra"):
            for r in v[k][:200]:
                print(f"  {k}: {r}")


# --------------------------------------------------------------------------------------------------- classify

ENV_IO = {"OSError", "IOError", "EnvironmentError", "FileNotFoundError", "FileExistsError", "PermissionError",
          "IsADirectoryError", "NotADirectoryError", "BlockingIOError", "BrokenPipeError", "ConnectionError",
          "ConnectionResetError", "ConnectionAbortedError", "ConnectionRefusedError", "InterruptedError",
          "ChildProcessError", "TimeoutError", "KeyboardInterrupt", "UnicodeDecodeError", "UnicodeEncodeError"}
EXC_LINE = re.compile(r"^([A-Za-z_][\w.]*?)(?::|$)")


def failure_class(returncode, stderr_text: str) -> str:
    """One of: refusal (exit 2 or 3: the wrappers' input and hash checks, 10.1-10.2), memory, environment/IO, code
    error, unknown. Only the exception class name on the last traceback line is looked at."""
    if returncode in (2, 3):
        return "refusal"
    lines = [ln.rstrip() for ln in stderr_text.splitlines() if ln.strip()]
    tb = max((i for i, ln in enumerate(lines) if ln.startswith("Traceback (most recent call last)")), default=None)
    if tb is None:
        return "unknown"
    for ln in reversed(lines[tb + 1:]):
        if ln.startswith((" ", "\t")):
            continue
        m = EXC_LINE.match(ln)
        if not m:
            continue
        name = m.group(1).split(".")[-1]
        if name == "MemoryError" or name.endswith("MemoryError"):
            return "memory"
        if name in ENV_IO:
            return "environment/IO"
        return "code error"
    return "unknown"


def classify(sealed: str, jobs_path: str) -> list:
    out = []
    for jb in load_jobs(jobs_path):
        d = os.path.join(sealed, "runner", jb["name"])
        p = os.path.join(d, DONE)
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
        if rec.get("ok") is True and rec.get("returncode") == 0:
            continue
        txt = ""
        if rec.get("returncode") not in (2, 3) and os.path.isfile(os.path.join(d, "stderr.txt")):
            with open(os.path.join(d, "stderr.txt"), encoding="utf-8", errors="replace") as fh:
                txt = fh.read()
        out.append((block_of(jb["name"]), failure_class(rec.get("returncode"), txt)))
    return out


# -------------------------------------------------------------------------------------------------------- scan

SEALED_PATTERNS = {
    "closed folder": re.compile(r"sealed-h3a|h3a-scope|MANIFEST-H3A", re.I),
    "runner state": re.compile(r"COURTESY_RUN|courtesy_run\.log|runner[\\/]+console\.txt", re.I),
    "job name": re.compile(r"\b[sfx]-(?:0bc65c2|6613304)-"),
}
REPORTED_K = re.compile(r"(?:--k|--census-k|census[_ :-]?k|\bk)\s*[=: ]?\s*\"?\[?(?:\d+\s*,\s*)*0?[1-4]\d{3}\b")
EMBARGO_PATTERNS = {"name": re.compile(r"cladder", re.I), "arXiv id": re.compile(r"2312\.04350")}
# reads of these files are allowed before H3b (7.3.2); a hit in what such a read returned is not counted
ALLOWED_READS = re.compile(r"(PREREG-H3A[^\\/]*\.md|KLISTS-H3A\.json|SUBSAMPLE-H3A\.json|JOBS-H3A[^\\/]*\.json|"
                           r"PLAN-H3A\.json|SCOPE-H3A\.jsonl|H3A-RUNLOG\.md|klists\.py|seal\.py|build_jobs\.py)$")


def _tool_parts(rec):
    """(kind, tool, text, path) for the tool calls and results of one transcript record (Claude Code JSONL)."""
    msg = rec.get("message") if isinstance(rec, dict) else None
    content = msg.get("content") if isinstance(msg, dict) else None
    if not isinstance(content, list):
        return []
    out = []
    for c in content:
        if not isinstance(c, dict):
            continue
        if c.get("type") == "tool_use":
            inp = c.get("input") or {}
            name = c.get("name", "")
            if name in ("Write", "Edit", "NotebookEdit", "MultiEdit"):
                text = json.dumps({k: inp.get(k) for k in ("file_path", "notebook_path")})  # where, not what
            else:
                text = json.dumps(inp)
            out.append(("command", name, text, c.get("id")))
        elif c.get("type") == "tool_result":
            out.append(("result", "", json.dumps(c.get("content")), c.get("tool_use_id")))
    return out


def scan(paths: list, mode: str) -> list:
    """[(file, line, kind, category)] with no text. sealed: Claude Code transcripts (tool inputs and tool results;
    results of reads of allowed files are skipped); embargo: plain text files, every line."""
    hits = []
    for p in paths:
        with open(p, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
        if mode == "embargo":
            for i, ln in enumerate(lines, 1):
                for cat, rx in EMBARGO_PATTERNS.items():
                    if rx.search(ln):
                        hits.append((p, i, "text", cat))
            continue
        allowed_ids = set()
        for i, ln in enumerate(lines, 1):
            try:
                rec = json.loads(ln)
            except ValueError:
                rec = None
            parts = _tool_parts(rec) if rec is not None else [("raw", "", ln, None)]
            for kind, tool, text, ref in parts:
                if kind == "command":
                    m = re.search(r'"(?:file_path|path|notebook_path)": "([^"]*)"', text)
                    if tool in ("Read", "Grep", "Glob") and m and ALLOWED_READS.search(m.group(1).replace("\\\\", "/")):
                        allowed_ids.add(ref)
                if kind == "result" and ref in allowed_ids:
                    continue
                for cat, rx in SEALED_PATTERNS.items():
                    if rx.search(text):
                        hits.append((p, i, kind, cat))
                if kind in ("command", "raw") and tool not in ("Read",) and REPORTED_K.search(text):
                    hits.append((p, i, kind, "reported census k"))
    return hits


# ---------------------------------------------------------------------------------------------------- filelist


def git_show(repo: str, commit: str, path: str) -> bytes:
    return subprocess.run(["git", "-C", repo, "-c", "core.autocrlf=false", "show", f"{commit}:{path}"],
                          capture_output=True, check=True).stdout


def filelist(out: str, items: list, git_repo=None, git_commit=None, show=None) -> tuple:
    """items: ["label=path" | "label=git:<path in the commit>", ...]. Labels are the names the record uses."""
    show = show or git_show
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: nothing is overwritten")
    lines, seen = [], set()
    for it in items:
        if "=" not in it:
            raise SystemExit(f"not LABEL=PATH: {it}")
        label, path = it.split("=", 1)
        if not label or any(c in label for c in "\r\n") or label in seen:
            raise SystemExit(f"bad or repeated label: {label!r}")
        seen.add(label)
        if path.startswith("git:"):
            if not (git_repo and git_commit and re.fullmatch(r"[0-9a-f]{40}", git_commit)):
                raise SystemExit("git: items need --git-repo and a full 40-hex --git-commit")
            h = hashlib.sha256(show(git_repo, git_commit, path[4:])).hexdigest()
        else:
            h = sha_file(path)
        lines.append(f"{h}  {label}")
    data = ("\n".join(lines) + "\n").encode("utf-8")
    with open(out, "wb") as fh:
        fh.write(data)
    return len(lines), hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------------------------------- selftest


def selftest(tmp=None) -> int:
    import builtins

    fails = []

    def ok(c, m):
        if not c:
            fails.append(m)

    def refuses(fn, why):
        try:
            fn()
            ok(False, f"must refuse: {why}")
        except SystemExit:
            pass

    base = tmp or tempfile.mkdtemp(prefix="seal-selftest-")
    os.makedirs(base, exist_ok=True)
    sealed = os.path.join(base, "sealed")
    if os.path.exists(sealed):
        raise SystemExit(f"{sealed} exists; pass an empty --tmp")
    S = sealed.replace("\\", "/")
    names = ("x-0bc65c2-F3_G-ind-j2-c01", "x-6613304-F3_G-ind-j2-c01", "s-0bc65c2-k01234", "s-6613304-k01234",
             "f-0bc65c2-k01234", "f-6613304-k01234")
    outs = {n: (f"{S}/x/{n.split('-')[1]}/{n}" if n.startswith("x-") else
                f"{S}/{'screen' if n[0] == 's' else 'full'}/{n.split('-')[1]}/k01234") for n in names}
    jobs = [dict(name=n, cmd=["python", "-c", "pass", "--out", outs[n]]) for n in names]
    os.makedirs(os.path.join(sealed, "runner"))
    jobs_path = os.path.join(base, "jobs.json")
    with open(jobs_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(jobs, fh)
    secret = "accepted: True; X: 3"

    def put(rel, text, mode="w"):
        p = os.path.join(sealed, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, mode, encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    for name, done in (("x-0bc65c2-F3_G-ind-j2-c01", 0), ("x-6613304-F3_G-ind-j2-c01", 1),
                       ("s-0bc65c2-k01234", 0), ("s-6613304-k01234", None), ("f-0bc65c2-k01234", None)):
        put(f"runner/{name}/stdout.txt", secret)
        if done is not None:
            put(f"runner/{name}/{DONE}", json.dumps(dict(name=name, ok=done == 0, returncode=done, cpu_s=1234.5,
                                                         wall_s=99.0)))
    put("runner/x-6613304-F3_G-ind-j2-c01/stderr.txt", "Traceback (most recent call last):\n  File \"x\", line 1\n"
        "    fit(1.234)\nnumpy.linalg.LinAlgError: Singular matrix at magnitude 9.515\n")
    put("x/0bc65c2/x-0bc65c2-F3_G-ind-j2-c01/timing.jsonl", json.dumps(dict(X=2)) + "\n")
    put("screen/0bc65c2/k01234/summary.json", "{}")
    put("screen/6613304/k01234/partial.pkl", "a")  # a running job's output
    put("runner/COURTESY_RUN.json", json.dumps(dict(running=["s-6613304-k01234"])))
    put("runner/courtesy_run.log", "s-0bc65c2-k01234: done (exit 0), CPU 240 s\n")

    # 1. counts opens only the jobs file and DONE.json files; the full gate shows only all-finished; alive
    opened = []
    real_open = builtins.open

    def spy(file, *a, **k):
        opened.append(str(file))
        return real_open(file, *a, **k)

    builtins.open = spy
    try:
        c = counts(sealed, jobs_path)
    finally:
        builtins.open = real_open
    ok(c == {"census X": dict(ok=1, failed=1, pending=0), "screen": dict(ok=1, failed=0, pending=1),
             "full gate": dict(all_finished=False), "alive": True}, f"counts {c}")
    ok(all(p == jobs_path or os.path.basename(p) == DONE for p in opened), f"counts opened {opened}")
    old = time.time() - 3 * ALIVE_S
    os.utime(os.path.join(sealed, STATE), (old, old))
    ok(counts(sealed, jobs_path)["alive"] is False, "a stale state file is not alive")

    # 2. manifest: outside the folder only; prints no names; pending names in the side file; --final refuses
    mdir = os.path.join(base, "manifests")
    os.makedirs(mdir)
    m1 = os.path.join(mdir, "M1.sha256")
    refuses(lambda: write_manifest(sealed, os.path.join(sealed, "M.sha256")), "a manifest inside the sealed folder")
    refuses(lambda: write_manifest(sealed, m1, jobs_path, final=True), "a final manifest with pending jobs")
    n, digest, pc = write_manifest(sealed, m1, jobs_path)
    ok(pc == {"screen": 1, "full gate": 2}, f"pending counts {pc}")
    ok(real_open(m1 + ".pending.txt").read().split() == ["s-6613304-k01234", "f-0bc65c2-k01234",
                                                          "f-6613304-k01234"], "pending names in the side file")
    raw = real_open(m1, "rb").read()
    ok(hashlib.sha256(raw).hexdigest() == digest and raw.endswith(b"\n") and b"\r" not in raw, "manifest bytes")
    lines = raw.decode().splitlines()
    ok(lines == sorted(lines, key=lambda s: s[66:].encode()) and all("\\" not in ln for ln in lines),
       "sorted, forward slashes")
    v = verify(sealed, m1)
    ok(v["ok"] and v["files"] == n, f"verify clean {v}")
    refuses(lambda: write_manifest(sealed, m1, jobs_path), "an existing manifest must not be overwritten")

    # 3. the runs go on: the pending screen finishes, the runner state changes, a full gate starts
    put("screen/6613304/k01234/partial.pkl", "ab")
    put("screen/6613304/k01234/summary.json", "{}")
    put("runner/s-6613304-k01234/" + DONE, json.dumps(dict(ok=True, returncode=0)))
    put("runner/COURTESY_RUN.json", json.dumps(dict(running=["f-0bc65c2-k01234"])))
    put("runner/courtesy_run.log", "more\n", "a")
    put("runner/console.txt", "f-0bc65c2-k01234 started\n")
    put("full/0bc65c2/k01234/checkpoint.pkl", "c")
    put("runner/COURTESY_RUN.json.4242.tmp", "{}")  # a runner temporary caught by a walk (m1)
    v = verify(sealed, m1, since=m1, jobs_path=jobs_path)
    ok(v["ok"], f"--since: pending jobs and runner files may change {v}")
    ok(volatile("runner/POOL.json.77.tmp") and volatile("Runner/COURTESY_RUN.json.1.TMP")
       and not volatile("runner/x-6613304-F3_G-ind-j2-c01/a.tmp") and not volatile("x/a.tmp"),
       "volatile: only the runner's own temporaries in runner/")
    os.remove(os.path.join(sealed, "runner", "COURTESY_RUN.json.4242.tmp"))
    ok(not verify(sealed, m1)["ok"], "exact verify sees the growth")
    m2 = os.path.join(mdir, "M2.sha256")
    write_manifest(sealed, m2, jobs_path)
    # tamper with a job finished at M1, add a stray file, remove a finished file
    put("x/0bc65c2/x-0bc65c2-F3_G-ind-j2-c01/timing.jsonl", "{}\n", "a")
    put("stray.txt", "x")
    os.remove(os.path.join(sealed, "runner", "s-0bc65c2-k01234", "stdout.txt"))
    v = verify(sealed, m1, since=m2, jobs_path=jobs_path)
    ok(not v["ok"] and v["changed"] == ["x/0bc65c2/x-0bc65c2-F3_G-ind-j2-c01/timing.jsonl"]
       and v["extra"] == ["stray.txt"] and v["missing"] == ["runner/s-0bc65c2-k01234/stdout.txt"],
       f"--since finds a changed, an added and a removed file {v}")
    m3 = os.path.join(mdir, "M3.sha256")
    write_manifest(sealed, m3, jobs_path)
    ch = chain([m1, m2, m3], jobs_path, sealed)
    ok(ch[0]["ok"] and not ch[1]["ok"] and len(ch[1]["changed"]) == 1, f"chain: M1->M2 ok, M2->M3 differs {ch}")
    # a failed job retried by the runner may change
    put("runner/x-6613304-F3_G-ind-j2-c01/DONE.failed-1.json", "{}")
    put("runner/x-6613304-F3_G-ind-j2-c01/stdout.txt", "again", "a")
    v = since_check(read_manifest(m3), state_of(sealed), jobs, sealed)
    ok(v["ok"] and v["retried"] == 1, f"a retried job may change {v}")
    # a DONE.json that appears during the walk is left out (the job counts as pending)
    m4 = os.path.join(mdir, "M4.sha256")
    real_state = globals()["state_of"]

    def racing(s):
        put("runner/f-0bc65c2-k01234/" + DONE, json.dumps(dict(ok=True, returncode=0)))
        return real_state(s)

    globals()["state_of"] = racing
    try:
        write_manifest(sealed, m4, jobs_path)
    finally:
        globals()["state_of"] = real_state
    ok("runner/f-0bc65c2-k01234/DONE.json" not in read_manifest(m4), "a DONE.json written during the walk is left out")

    # 4. links refused
    link_ok = None
    tgt = os.path.join(base, "outside")
    os.makedirs(tgt)
    with open(os.path.join(tgt, "hidden.txt"), "w") as fh:
        fh.write("h")
    lnk = os.path.join(sealed, "x", "lnk")
    try:
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(tgt, lnk)
        else:
            os.symlink(tgt, lnk)
        link_ok = True
    except (OSError, AttributeError, ImportError):
        link_ok = None
    if link_ok:
        ok(links_in(sealed) == ["x/lnk"], f"link found {links_in(sealed)}")
        refuses(lambda: write_manifest(sealed, os.path.join(mdir, "M5.sha256"), jobs_path), "a junction inside")
        refuses(lambda: verify(sealed, m1), "verify with a junction inside")
        os.rmdir(lnk) if os.name == "nt" else os.remove(lnk)

    # 5. format guard
    fixed = os.path.join(base, "fixed")
    os.makedirs(os.path.join(fixed, "a"))
    with open(os.path.join(fixed, "a", "b.txt"), "wb") as fh:
        fh.write(b"h3a\n")
    with open(os.path.join(fixed, "Z.txt"), "wb") as fh:
        fh.write(b"")
    ml = manifest_bytes(state_of(fixed)).decode().splitlines()
    ok(ml == [f"{hashlib.sha256(b'').hexdigest()}  Z.txt", f"{hashlib.sha256(b'h3a' + bytes([10])).hexdigest()}  a/b.txt"],
       f"byte-order sort and format {ml}")

    # a file that vanishes between the walk and its hash is left out (M5)
    _sha = sha_file
    gone = os.path.join(sealed, "screen", "6613304", "k01234", "vanish.tmp")
    put("screen/6613304/k01234/vanish.tmp", "t")

    def vanishing(path):
        if os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(gone)):
            os.remove(path)
        return _sha(path)

    globals()["sha_file"] = vanishing
    try:
        st = state_of(sealed)
    finally:
        globals()["sha_file"] = _sha
    ok("screen/6613304/k01234/vanish.tmp" not in st and not os.path.exists(gone), "a vanished file is left out")

    # 6. classify: block and class only
    cl = classify(sealed, jobs_path)
    ok(cl == [("census X", "code error")], f"classify {cl}")
    ok(failure_class(1, "Traceback (most recent call last):\n  x\nMemoryError\n") == "memory", "memory")
    ok(failure_class(1, "Traceback (most recent call last):\n  x\nPermissionError: [WinError 5] D:/x\n")
       == "environment/IO", "IO")
    ok(failure_class(2, "refused: k 10001 outside 1000-2999\n") == "refusal", "refusal by exit code")
    ok(failure_class(1, "warning: magnitude 9.5\n") == "unknown", "no traceback")

    # 7. scan: closed paths, job names, reported k in commands; allowed reads skipped; text never printed
    tr = os.path.join(base, "t.jsonl")
    recs = [
        dict(message=dict(content=[dict(type="tool_use", id="a", name="Read",
                                        input=dict(file_path="C:/r/opsbench/paper/PREREG-H3A.md"))])),
        dict(message=dict(content=[dict(type="tool_result", tool_use_id="a", content="... sealed-h3a ...")])),
        dict(message=dict(content=[dict(type="tool_use", id="b", name="Bash",
                                        input=dict(command="ls D:/worldparts-data/census"))])),
        dict(message=dict(content=[dict(type="tool_result", tool_use_id="b", content="sealed-h3a\nsrc-0bc65c2")])),
        dict(message=dict(content=[dict(type="tool_use", id="c", name="Bash",
                                        input=dict(command="python mutation_draw.py --k 1234"))])),
        dict(message=dict(content=[dict(type="tool_use", id="d", name="Write",
                                        input=dict(file_path="C:/r/PREREG-H3B.md", content="lists sealed-h3a"))])),
        dict(message=dict(content=[dict(type="tool_result", tool_use_id="e", content="f-6613304-k01234: done")])),
    ]
    with open(tr, "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in recs))
    hits = scan([tr], "sealed")
    ok(sorted(hits) == sorted([(tr, 4, "result", "closed folder"), (tr, 5, "command", "reported census k"),
                               (tr, 7, "result", "job name")]), f"scan sealed {hits}")
    em = os.path.join(base, "pr.txt")
    with open(em, "w", encoding="utf-8") as fh:
        fh.write("H3a hash abc, round 33231412\nexternal case-study protocol\nsee arXiv 2312.04350\nCLadder\n")
    ok(scan([em], "embargo") == [(em, 3, "text", "arXiv id"), (em, 4, "text", "name")], "scan embargo")

    # 8. filelist: labels in the order given, git items from `git show` bytes, refusals
    fl = os.path.join(base, "FREEZE.sha256")
    shown = []

    def fake_show(repo, commit, path):
        shown.append((repo, commit, path))
        return b"h3a\n"

    sha40 = "6b0ec50" + "0" * 33
    n, d = filelist(fl, [f"paper/a.txt={os.path.join(fixed, 'a', 'b.txt')}", "opsbench:research/x.py=git:research/x.py"],
                    "C:/repo", sha40, fake_show)
    raw = real_open(fl, "rb").read()
    hh = hashlib.sha256(b"h3a\n").hexdigest()
    ok(n == 2 and raw == f"{hh}  paper/a.txt\n{hh}  opsbench:research/x.py\n".encode()
       and d == hashlib.sha256(raw).hexdigest() and shown == [("C:/repo", sha40, "research/x.py")], "filelist format")
    for args, why in (([f"x={fl}", f"x={fl}"], "repeated label"), ([fl], "no label")):
        refuses(lambda args=args, why=why: filelist(os.path.join(base, f"F-{why}.sha256"), args), f"filelist: {why}")
    refuses(lambda: filelist(os.path.join(base, "F-git.sha256"), ["a=git:x.py"], "C:/repo", "6b0ec50", fake_show),
            "a git item with a short commit id")

    if fails:
        print(f"seal selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print("seal selftest: OK (counts read only DONE.json, full gate as all-finished, alive from the state file's age; "
          "manifest outside the folder, no names printed, a late DONE.json left out; exact verify and --since/chain "
          "find a changed, an added and a removed file and allow pending, retried and runner files; "
          f"links {'refused' if link_ok else 'NOT TESTED (no junction or symlink could be made)'}; "
          "classify gives block and class only; scan sealed and embargo; filelist with git bytes)")
    return 0


# --------------------------------------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("counts")
    a.add_argument("sealed")
    a.add_argument("--jobs", required=True)
    a.add_argument("--after-h3b", action="store_true", help="show the full-gate block in detail (after H3b)")
    a = sp.add_parser("manifest")
    a.add_argument("sealed")
    a.add_argument("--jobs", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--final", action="store_true")
    a = sp.add_parser("verify")
    a.add_argument("sealed")
    a.add_argument("manifest")
    a.add_argument("--since", action="store_true", help="apply the --since rule against MANIFEST (needs --jobs)")
    a.add_argument("--jobs", default=None)
    a.add_argument("--names", action="store_true", help="print the differing paths (only after unsealing)")
    a = sp.add_parser("chain")
    a.add_argument("--jobs", required=True)
    a.add_argument("--sealed", required=True)
    a.add_argument("manifests", nargs="+")
    a.add_argument("--names", action="store_true")
    a = sp.add_parser("classify")
    a.add_argument("sealed")
    a.add_argument("--jobs", required=True)
    a = sp.add_parser("scan")
    a.add_argument("--mode", choices=("sealed", "embargo"), required=True)
    a.add_argument("files", nargs="+")
    a = sp.add_parser("filelist")
    a.add_argument("--out", required=True)
    a.add_argument("--git-repo", default=None)
    a.add_argument("--git-commit", default=None)
    a.add_argument("items", nargs="+")
    a = sp.add_parser("selftest")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "filelist":
        n, digest = filelist(a.out, a.items, a.git_repo, a.git_commit)
        print(f"{n} files -> {a.out}\nmanifest SHA-256: {digest}")
        return 0
    if a.cmd == "counts":
        c = counts(a.sealed, a.jobs, a.after_h3b)
        for b in ("census X", "screen", "full gate", "other"):
            if b in c and "all_finished" in c[b]:
                print(f"{b}: all finished: {'yes' if c[b]['all_finished'] else 'no'}")
            elif b in c:
                print(f"{b}: {c[b]['ok']} finished, {c[b]['failed']} failed, {c[b]['pending']} not finished")
        print(f"runner alive: {'yes' if c['alive'] else 'no'}")
        return 0
    if a.cmd == "manifest":
        n, digest, pc = write_manifest(a.sealed, a.out, a.jobs, a.final)
        print(f"manifest SHA-256: {digest}\nUTC time: {_now()}")
        print("not finished: " + (", ".join(f"{b} {c}" for b, c in sorted(pc.items())) or "none"))
        return 0
    if a.cmd == "verify":
        if a.since and not a.jobs:
            raise SystemExit("--since needs --jobs")
        v = verify(a.sealed, a.manifest, a.manifest if a.since else None, a.jobs)
        _report(v, a.names, "verify" + (" --since" if a.since else ""))
        return 0 if v["ok"] else 1
    if a.cmd == "chain":
        res = chain(a.manifests, a.jobs, a.sealed)
        for (m0, m1), v in zip(zip(a.manifests, a.manifests[1:]), res):
            _report(v, a.names, f"{os.path.basename(m0)} -> {os.path.basename(m1)}")
        return 0 if all(v["ok"] for v in res) else 1
    if a.cmd == "classify":
        for b, c in classify(a.sealed, a.jobs):
            print(f"{b}: {c}")
        return 0
    if a.cmd == "scan":
        hits = scan(a.files, a.mode)
        for f, i, kind, cat in hits:
            print(f"{f}:{i}: {kind}: {cat}")
        print(f"{len(hits)} hits")
        return 0 if not hits else 1
    if a.cmd == "selftest":
        return selftest(a.tmp)
    return 2


if __name__ == "__main__":
    sys.exit(main())
