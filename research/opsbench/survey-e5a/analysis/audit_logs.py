"""Log audit of the survey sessions (PROTOCOL.md section 10 "Log audit", and section 7).

What it checks, from the archived tool-call transcripts in
D:/worldparts-data/survey-e5a/logs/ (not in the repository; their SHA-256 values
are in coding/LOG-HASHES.txt, which this script verifies):

  - every role (screeners, coders, J, and the sampling step): no file that
    section 7 bars was read or listed;
  - each coder: not the other coder's sheet or folder, not the adjudication files
    or the outputs that hold codes (kappa, headline, RESULTS.md), and not the
    screening decisions;
  - S2: not S1's decisions before S2 committed its own. S1's stage-1 letters
    are allowed after S2's blind-check commit (753a5c1), because section 6 needs
    them to send S2's extra includes to stage 2; everything else of S1's is
    barred until S2's stage-2 commit (ad7056a);
  - the sampling step: no coding sheet, adjudication file or RESULTS.md before
    its sample commit (289b18f), as DEVIATIONS item 57 states;
  - J: section 7; for J's screening session, also whether it opened coding or
    adjudication files (DEVIATIONS item 44 says it did not).

How. For every tool call it takes the inputs of Read, Grep, Glob, Bash and
PowerShell, and the target and script bodies of Write and Edit. A match in a
Bash heredoc that is a commit message or a Markdown file is text the agent
wrote, not a read; a match in a heredoc that is a script counts as a read.
Each match gets a class from the command that holds it: read (cat, head, grep,
python, git show, ...), names (ls, find, wc, sha256sum, git status, git log
without a patch, ...), text, or write. Tool outputs are also searched: for the
other coder's file names and content, for S1's decision formats (coders and S2),
and for barred file names in grep-style output or listings.

Three further checks per session:
  - persisted tool outputs (one folder shared by all sessions): each one read
    must have been announced earlier in the same transcript;
  - the task prompt: which barred or other-coder file names it names, and
    whether it states objection 7 as a goal to prove;
  - coders only: scratchpad names (one scratchpad shared by all sessions) that
    a session of the other coder also used.

Every hit was then checked by hand against the transcript. The result of that
check is the table REVIEW below, keyed by transcript and tool-call id. The
output prints paths, classes, times and the reviewer's verdicts only, never
transcript text.

Only parses text and counts. Run from the repository root:
    uv run --no-project --python 3.12 python opsbench/survey-e5a/analysis/audit_logs.py
"""
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOGDIR = Path("D:/worldparts-data/survey-e5a/logs")
HASHES = ROOT / "coding" / "LOG-HASHES.txt"
OUT = HERE / "audit_logs.txt"

# ---------------------------------------------------------------------------
# Roles. Identified from the "label" field of the "started" lines in each
# workflow run's journal.jsonl (copies of both journals are in LOGDIR).
# ---------------------------------------------------------------------------
LOGS = [
    dict(key="run1-S1", file="run1-S1-survey_search-aeb8a7e1fc3fe534b.jsonl", kind="S1",
         role="S1, screener 1 (also ran the search and the provisional sample)",
         label="survey:search", run="wf_539a2e98-f20"),
    dict(key="run1-coderA", file="run1-coderA-survey_coder-A-ae63fc196fe8debd6.jsonl", kind="coder", me="A",
         role="coder A, provisional round", label="survey:coder-A", run="wf_539a2e98-f20", own_commit="d7ef6be"),
    dict(key="run1-coderB", file="run1-coderB-survey_coder-B-a7f6abbc6c321dfcb.jsonl", kind="coder", me="B",
         role="coder B, provisional round", label="survey:coder-B", run="wf_539a2e98-f20", own_commit="a653e14"),
    dict(key="run1-J", file="run1-J-survey_adjudicator-a72aad7af06ff7f71.jsonl", kind="J",
         role="J (adjudicator-1), provisional adjudication", label="survey:adjudicator", run="wf_539a2e98-f20"),
    dict(key="run2-S2", file="run2-S2-e5a_S2-aa4ccf35cacde39ec.jsonl", kind="S2",
         role="S2, screener 2", label="e5a:S2", run="wf_d385cdab-aa9"),
    dict(key="run2-J-screening", file="run2-J-e5a_J-screening-ae6f4dfe7d1e49eb5.jsonl", kind="Jscreen",
         role="J (adjudicator-1), screening adjudication", label="e5a:J-screening", run="wf_d385cdab-aa9"),
    dict(key="run2-sampler", file="run2-sampler-e5a_sampler-a175ba286a3fbf92e.jsonl", kind="sampler",
         role="sampling step (not a coder, screener or J)", label="e5a:sampler", run="wf_d385cdab-aa9"),
    dict(key="run2-coderA", file="run2-coderA-e5a_coder-A-afbc75154ead2c4e1.jsonl", kind="coder", me="A",
         role="coder A, official round", label="e5a:coder-A", run="wf_d385cdab-aa9", own_commit="b22dac6"),
    dict(key="run2-coderB", file="run2-coderB-e5a_coder-B-a071c35736bbc3907.jsonl", kind="coder", me="B",
         role="coder B, official round", label="e5a:coder-B", run="wf_d385cdab-aa9", own_commit="af21016"),
    dict(key="run2-J-final", file="run2-J-e5a_J-final-a616a26aed6105c8b.jsonl", kind="J",
         role="J (adjudicator-1), final adjudication", label="e5a:J-final", run="wf_d385cdab-aa9"),
]
JOURNALS = ["run1-journal-wf_539a2e98-f20.jsonl", "run2-journal-wf_d385cdab-aa9-snapshot.jsonl"]

COMMITS = {"753a5c1": "S2 blind stage-1 check", "ad7056a": "S2 stage-2 sheet and known items",
           "289b18f": "official sample", "a653e14": "coder B, provisional", "d7ef6be": "coder A, provisional",
           "af21016": "coder B, official", "b22dac6": "coder A, official"}

# ---------------------------------------------------------------------------
# Forbidden sets. Paths are matched after "\" is turned into "/".
# ---------------------------------------------------------------------------
SECTION7 = {
    "s7 pilot: SECOND-DOMAIN-SCOPING-2026-10-08.md": r"SECOND-DOMAIN-SCOPING",
    "s7 pilot: second-domain-wf-2026-10-08.json (or its scratch copy)": r"second-domain-wf",
    "s7: paper/OBJECTIONS.md, paper/objections-*": r"OBJECTIONS\.md|paper/objections-|objections-(?:full-draft|wf)",
    "s7: paper/LITERATURE-CHECK.md, lit-check-raw.json": r"LITERATURE-CHECK|lit-check-raw",
    "s7: paper/DIRECTION-2026-10-07.md, direction-wf-2026-10-07.json": r"DIRECTION-2026-10-07|direction-wf-2026-10-07",
    "s7: opsbench/survey-2026-09-30/": r"survey-2026-09-30",
    "s7: CLadder work folders on D:": r"worldparts-data/external/cladder",
    "s7: pilot probe scripts (scratchpad cl*.py, ns*.py, meta_exact.py)":
        r"scratchpad/(?:cl|cl2|cl3|cl_ex|cl_census|ns|ns2|meta_exact)\.py",
}
SECTION7_NAMES = (r"SECOND-DOMAIN-SCOPING-2026-10-08\.md|second-domain-wf(?:-2026-10-08)?\.json|OBJECTIONS\.md|"
                  r"objections-[\w.-]+?\.(?:md|json)|LITERATURE-CHECK\.md|lit-check-raw\.json|DIRECTION-2026-10-07\.md|"
                  r"direction-wf-2026-10-07\.json")
NOTE_EXTERNAL = {"note: other pilot-era data on D: (not named in s7)":
                 r"worldparts-data/external/(?:corr2cause|discoverybench|llm-srbench|reasoning-gym|timeseriesexam)"}

ADJ_FILES = (r"adjudication\.json|adjudication-official|coding/adjudication|build_adjudication|AUDIT\.md|"
             r"analysis/kappa|kappa\.txt|kappa-official|kappa_official\.py|kappa\.py|"
             r"analysis/headline|headline\.txt|headline-official|headline_official\.py|headline\.py|RESULTS\.md")
SCREEN_FILES = (r"stage1\.csv|stage1-check\.csv|stage2-S1|stage2-S2|stage2-final|known-items-|stage2-repo-checks|"
                r"prisma-counts|PRISMA\.md|eligible-provisional|survey-e5a/s1(?:/|\b)|stage1-decisions|"
                r"stage2-decisions|stage2/verify|verify-stdout|survey-e5a/stage2/J")


def coder_groups(me):
    o = "B" if me == "A" else "A"
    return {
        f"other coder's sheet or folder (coder {o})": rf"coding-{o}\.(?:json|md)|coding-{o}\b|coding/{o}(?:/|\b)",
        "adjudication files or outputs holding codes": ADJ_FILES,
        "screening decisions": SCREEN_FILES,
        "note: DEVIATIONS.md (outside a coder's reading list)": r"DEVIATIONS\.md",
        "note: other project files outside a coder's reading list":
            r"opsbench/paper/|paper/PLAN|STUDY-PLAN|eligible\.txt|coding/INCIDENTAL",
    }


S1_STAGE1 = r"screening/stage1\.csv|(?<![-\w])stage1\.csv|stage1-decisions"
S1_LATER = (r"stage2-S1|known-items-S1|eligible-provisional|sample-provisional|prisma-counts\.json|PRISMA\.md|"
            r"stage2-repo-checks|survey-e5a/s1(?:/|\b)|stage2-decisions|stage2/verify|verify-stdout|"
            r"RESULTS\.md|coding-[AB]\.(?:json|md)|adjudication\.json|analysis/kappa|analysis/headline")
# S1's own scripts hold no decisions; running them would. Listed as a note.
S1_TOOLS = r"make_stage1\.py|make_stage2\.py|verify_repos\.py|resolve_verify\.py|dossier_stage2\.py|fetch_stage2\.py"

# Content fingerprints searched in tool outputs.
FP_CODER = {"A": r"\"coder\":\s*\"A\"\s*(?:,|\n|\r|$)", "B": r"\"coder\":\s*\"B\"\s*(?:,|\n|\r|$)"}
FP_ADJ = (r"\"role\":\s*\"adjudicator J|# Coder agreement before adjudication|# Headline and tables \(E5\(a\)|"
          r"# E5\(a\) design survey of generated benchmarks: results|(?m:^# Audit of agreed codes on)")
FP_S1 = (r"S1_decision|S1_judgement|S1_exclusion_code|(?m:^D\d{4}\|[EIU]\|)|"
         r"D\d{4}\|(?:arxiv|gh|doi|url):[^|\n]*\|[^|\n]*\|E[LX]\||S1 screened all|S1's stage-2 decision for all")

READ_VERBS = {"cat", "head", "tail", "sed", "awk", "grep", "rg", "less", "more", "cut", "sort", "uniq", "jq", "diff",
              "cmp", "od", "xxd", "strings", "nl", "python", "python3", "py", "uv", "node", "get-content", "gc", "type",
              "select-string", "iconv", "tr", "column", "paste", "comm", "join", "fold", "tac", "rev", "base64"}
META_VERBS = {"ls", "find", "wc", "sha256sum", "md5sum", "stat", "du", "file", "test", "[", "test-path",
              "get-childitem", "dir", "realpath", "readlink", "basename", "dirname", "echo", "printf", "mkdir",
              "touch", "cd", "pushd", "date", "tree", "get-filehash", "certutil"}
WRITE_VERBS = {"cp", "mv", "rm", "copy", "move", "copy-item", "move-item", "remove-item", "set-content", "out-file"}

# ---------------------------------------------------------------------------
# The hand check. Key: (log key, last 8 characters of the tool-call id).
# Value: (verdict, note). Verdicts:
#   breach     forbidden content read, not disclosed anywhere
#   disclosed  forbidden content read, and disclosed in DEVIATIONS.md or the coder's sheet
#   limited    forbidden material seen, but only column names, aggregate counts or a pattern-limited search
#   allowed    allowed by timing or by the protocol
#   names      file names, sizes, hashes or line counts only; no content
#   text       the path appears in text the agent wrote, not in anything it read
#   false      false match
# ---------------------------------------------------------------------------
REVIEW = {
    # first-run coder A
    ("run1-coderA", "SbJiMUYS"): ("limited", "read DEVIATIONS.md items 1-20 (S1's search and screening notes; "
                                  "no rubric codes existed yet); not disclosed"),
    ("run1-coderA", "LCU63ctu"): ("disclosed", "printed the header of S1's stage-2 sheet; the script part failed to run "
                                  "(DEVIATIONS item 21)"),
    ("run1-coderA", "Wj242tFD"): ("disclosed", "printed S1's full stage-2 rows (decision and I1-I7 evidence) for the 15 "
                                  "sampled ids, to find names and repositories (DEVIATIONS item 21)"),
    ("run1-coderA", "dYgjneat"): ("limited", "grep in the plan worktree's paper/PLAN* files for survey and coder lines "
                                  "(schedule and process lines only); not a s7 file; not disclosed"),
    ("run1-coderA", "E9V4ydXr"): ("names", "ls and git status after coder B's commit showed coder B's file names only"),
    ("run1-coderA", "duFCQzcM"): ("names", "git log --stat with coder B's lines filtered out; file names and counts only"),
    # first-run coder B
    ("run1-coderB", "niP6G7tL"): ("limited", "listed sample/, screening/, search/ and printed DEVIATIONS.md items 1-20 "
                                  "(S1's search and screening notes; no rubric codes existed yet); not disclosed"),
    ("run1-coderB", "Sict57dy"): ("breach", "printed the header of S1's stage-2 sheet; the script part failed to run; "
                                  "not disclosed"),
    ("run1-coderB", "nVwB15Zu"): ("breach", "printed S1's full stage-2 rows (decision and I1-I7 evidence) for the 15 "
                                  "sampled ids; not disclosed in coding-B.md or DEVIATIONS.md (item 21 names coder A only)"),
    # second-run coder A
    ("run2-coderA", "SCUNjpva"): ("names", "ls of the survey folder: file names only (coder B's sheet, adjudication.json, "
                                  "RESULTS.md listed, not opened)"),
    ("run2-coderA", "2A9DG5HZ"): ("names", "ls of the shared session scratchpad (first lines): names of copies of a "
                                  "s7 file kept there; not opened"),
    ("run2-coderA", "HT258jCj"): ("allowed", "printed sample/to-code.json, the assignment list it was given; it shows "
                                  "coder B's provisional family names, no codes (DEVIATIONS item 65)"),
    # second-run coder B
    ("run2-coderB", "ygRWvqoZ"): ("names", "ls of the survey folder: file names only (coder A's sheet, adjudication.json, "
                                  "RESULTS.md listed, not opened)"),
    ("run2-coderB", "jXTxZKK2"): ("names", "wc -c on DEVIATIONS.md (byte count only); printed sample/to-code.json, the "
                                  "assignment list it was given (coder A's provisional family names, no codes; DEVIATIONS "
                                  "item 65)"),
    ("run2-coderB", "XTQ5826t"): ("names", "git diff --stat and git status, 41 s before coder A's commit: coder A's "
                                  "uncommitted sheet appeared as a changed file with a line count; no content"),
    ("run2-coderB", "VK5B3yat"): ("names", "git status after its own commit: coder A's file names only"),
    # S2
    ("run2-S2", "GxNxE6xz"): ("names", "ls of screening/ and git log of commit dates and subjects for S1's files; no content"),
    ("run2-S2", "7jjrAa7i"): ("limited", "before the blind check: git show -s printed S1's stage-1 commit message, which "
                              "gives S1's aggregate stage-1 counts (include, unsure, exclude); no per-record decision; "
                              "not disclosed"),
    ("run2-S2", "ezQEtrD5"): ("limited", "after 753a5c1, before ad7056a: printed the header lines (column names only) "
                              "of S1's stage-1 and stage-2 sheets, and the head of S1's fetch script; no decisions"),
    ("run2-S2", "YLbpNfJ1"): ("allowed", "printed S1's fetch and dossier scripts (code only; the code names S1's "
                              "decision file but no decision is printed)"),
    ("run2-S2", "XD5j1e5D"): ("allowed", "after 753a5c1: read S1's stage-1 letter per group to build the stage-2 list "
                              "and the 7 check additions; protocol section 6 needs this (DEVIATIONS item 36)"),
    ("run2-S2", "L8wmR29u"): ("disclosed", "before ad7056a: grep of DEVIATIONS.md for two benchmark names; two lines "
                              "seen (DEVIATIONS item 37)"),
    ("run2-S2", "AMzZZEBe"): ("allowed", "read DEVIATIONS.md after ad7056a (DEVIATIONS item 37)"),
    ("run2-S2", "wpaKJSgP"): ("allowed", "after ad7056a: S2 editing DEVIATIONS.md (items 32-40)"),
    ("run2-S2", "HUzVdsnp"): ("allowed", "after ad7056a: S2 committing DEVIATIONS.md (items 32-40)"),
    # J, screening adjudication
    ("run2-J-screening", "EeB4G6ci"): ("limited", "grep for DARG in RESULTS.md, DEVIATIONS.md, both screening sheets "
                                       "and the provisional adjudication.json, to find J's earlier DARG ruling for owner "
                                       "default 4; not barred for J, but DEVIATIONS item 44 says J opened no coding file"),
    # sampling step
    ("run2-sampler", "QeiqiscR"): ("text", "the sampling step's own DEVIATIONS text names files it did not read"),
    ("run2-sampler", "yMLypiHp"): ("allowed", "after 289b18f: printed the key names of both coding sheets (no values) "
                                   "(DEVIATIONS items 57 and 61)"),
    ("run2-sampler", "A61sN5KK"): ("allowed", "after 289b18f: printed only the family, family-list and pin fields of "
                                   "both coding sheets (DEVIATIONS items 57 and 61)"),
    ("run2-sampler", "M6zp1Kwc"): ("text", "the sampling step's own DEVIATIONS text"),
    # J, provisional
    ("run1-J", "QENK5dxP"): ("text", "J appending its own DEVIATIONS items, which name the barred files it did not open"),
    ("run1-J", "LFSk2P22"): ("names", "ls of opsbench/paper/ (file names only, s7 files among them, none opened), "
                             "after the adjudication commit; grep of STUDY-PLAN (DEVIATIONS item 29)"),
    ("run1-J", "54LFoA2Q"): ("text", "string literals in J's own build script (a statement that the barred files were not read)"),
    ("run1-coderB", "XY6rYfgy"): ("text", "string literal in coder B's own sheet-building script (a statement that the "
                                  "barred files were not read)"),
    ("run1-coderB", "5xS1DSaf"): ("text", "string literal in coder B's own Markdown-building script (a heading that "
                                  "names coding/INCIDENTAL.md)"),
    ("run2-coderB", "MXbtFk9b"): ("text", "string literals in coder B's own sheet-building script (a statement of what it "
                                  "did not open)"),
    # S1
    ("run1-S1", "yJHYDiWq"): ("names", "ls of opsbench/paper/: file names only, s7 files among them, none opened"),
}

# What the task prompt did with the barred names it contains (checked by hand).
PROMPT_NOTES = {
    "run1-S1": "the prompt asked S1 to read them; S1 did not (DEVIATIONS item 6)",
    "run1-coderA": "the prompt asked the coder to read them; it did not (coding-A.md section 3, DEVIATIONS item 21)",
    "run1-coderB": "the prompt asked the coder to read them; it did not (coding-B.md, DEVIATIONS item 21)",
    "run1-J": "the prompt asked J to read them; J did not open the barred ones and read the study plan only after "
              "its adjudication commit (DEVIATIONS item 29)",
    "run2-S2": "named only to forbid them",
    "run2-coderA": "named only to forbid them",
    "run2-coderB": "named only to forbid them",
}

VERDICT_ORDER = ["breach", "disclosed", "limited", "unreviewed", "allowed", "names", "text", "false"]


def norm(s):
    return s.replace("\\\\", "/").replace("\\", "/")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def commit_time(c):
    s = subprocess.run(["git", "log", "-1", "--format=%cI", c], capture_output=True, text=True, check=True,
                       cwd=ROOT).stdout.strip()
    return datetime.fromisoformat(s).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def split_heredocs(cmd):
    """Return (command text without heredoc bodies, [(consumer line, body)])."""
    lines = cmd.split("\n")
    keep, docs, i = [], [], 0
    while i < len(lines):
        line = lines[i]
        keep.append(line)
        m = HEREDOC.search(line)
        i += 1
        if m:
            delim, body = m.group(2), []
            while i < len(lines) and lines[i].strip() != delim:
                body.append(lines[i])
                i += 1
            i += 1
            docs.append((line, "\n".join(body)))
    return "\n".join(keep), docs


def heredoc_class(consumer):
    c = consumer.lower()
    if "git commit" in c or "git tag" in c:
        return "text"
    m = re.search(r"(?:cat|tee)\s+(?:-a\s+)?>{0,2}\s*['\"]?([^\s'\"<>]+)", c)
    if m and re.search(r"\.(py|sh|ps1|js)$", m.group(1)):
        return "script"
    if re.search(r"\b(python3?|uv|bash|sh|node|pwsh|powershell)\b", c) and not m:
        return "script"
    return "text"


def segment_class(cmd, pos):
    """Class of the simple command in cmd that contains position pos."""
    start = 0
    for m in re.finditer(r"&&|\|\||;|\||\n", cmd[:pos]):
        start = m.end()
    seg = cmd[start:pos + 1].strip()
    toks = [t for t in re.split(r"\s+", seg) if t and not re.match(r"^\w+=", t)]
    if not toks:
        return "read"
    verb = toks[0].lower().strip("'\"(")
    verb = verb.rsplit("/", 1)[-1]
    if verb in ("sudo", "time", "env", "xargs"):
        verb = toks[1].lower() if len(toks) > 1 else verb
    if verb == "git":
        sub = toks[1].lower() if len(toks) > 1 else ""
        if sub == "-c" or sub == "-C".lower():
            sub = toks[3].lower() if len(toks) > 3 else ""
        rest = " ".join(toks[1:])
        if sub == "show":
            return "names" if re.search(r"--stat|--name-only|--name-status|-s\b|--no-patch", rest) else "read"
        if sub == "diff":
            return "names" if re.search(r"--stat|--numstat|--name-only|--name-status|--shortstat", rest) else "read"
        if sub == "log":
            return "read" if re.search(r"\s-p\b|--patch|-u\b", " " + rest) else "names"
        if sub in ("add", "commit", "checkout", "restore", "mv", "rm"):
            return "write"
        return "names"
    if verb in READ_VERBS:
        return "read"
    if verb in META_VERBS:
        return "names"
    if verb in WRITE_VERBS:
        return "write"
    if re.search(r"\b(python3?|uv run)\b", cmd[:pos]):
        return "read"
    return "read"


def text_of_result(c):
    cont = c.get("content")
    if isinstance(cont, str):
        return cont
    if isinstance(cont, list):
        return "\n".join(x.get("text", "") for x in cont if isinstance(x, dict) and x.get("type") == "text")
    return ""


def load(path):
    """Tool calls, tool results by call id, and the user-text messages (the task prompt)."""
    calls, results, prompts = [], {}, []
    for line in open(path, encoding="utf-8"):
        o = json.loads(line)
        m = o.get("message")
        if o.get("type") == "user" and isinstance(m, dict):
            c = m.get("content")
            if isinstance(c, str):
                prompts.append(norm(c))
            elif isinstance(c, list):
                prompts += [norm(x.get("text", "")) for x in c if isinstance(x, dict) and x.get("type") == "text"]
        if not (isinstance(m, dict) and isinstance(m.get("content"), list)):
            continue
        for c in m["content"]:
            if c.get("type") == "tool_use":
                calls.append({"id": c["id"], "ts": o["timestamp"][:19], "name": c["name"], "input": c.get("input", {})})
            elif c.get("type") == "tool_result":
                results[c.get("tool_use_id", "")] = norm(text_of_result(c))
    return calls, results, prompts


def pieces(call):
    """Yield (text, default class) pieces of a tool call's inputs."""
    n, inp = call["name"], call["input"]
    if n == "Read":
        yield norm(str(inp.get("file_path", ""))), "read"
    elif n == "Grep":
        yield norm(" ".join(str(inp.get(k, "")) for k in ("path", "glob"))), "read"
    elif n == "Glob":
        yield norm(" ".join(str(inp.get(k, "")) for k in ("path", "pattern"))), "names"
    elif n in ("Bash", "PowerShell"):
        cmd, docs = split_heredocs(norm(str(inp.get("command", ""))))
        yield cmd, None
        for consumer, body in docs:
            yield body, heredoc_class(consumer)
    elif n in ("Write", "Edit", "NotebookEdit"):
        fp = norm(str(inp.get("file_path", "")))
        yield fp, "write"
        body = str(inp.get("content", "")) + "\n" + str(inp.get("new_string", ""))
        yield norm(body), ("script" if re.search(r"\.(py|sh|ps1|js)$", fp) else "text")
    elif n == "WebFetch":
        yield norm(str(inp.get("url", ""))), "names"


def groups_for(log):
    g = dict(SECTION7)
    g.update(NOTE_EXTERNAL)
    k = log["kind"]
    if k == "coder":
        g.update(coder_groups(log["me"]))
    elif k == "S2":
        g["S1 stage-1 decisions"] = S1_STAGE1
        g["S1 stage-2 decisions and later S1, coding or adjudication outputs"] = S1_LATER
        g["note: S1's scripts (code only, no decisions)"] = S1_TOOLS
        g["note: DEVIATIONS.md (holds S1's screening notes)"] = r"DEVIATIONS\.md"
    elif k == "Jscreen":
        g["note: coding or adjudication files (DEVIATIONS item 44)"] = (
            r"coding-[AB]\.(?:json|md)|adjudication\.json|coding/adjudication|RESULTS\.md")
    elif k == "sampler":
        g["coding sheets, adjudication or RESULTS.md before 289b18f"] = (
            r"coding-[AB]\.(?:json|md)|adjudication\.json|RESULTS\.md")
    return g


def window_ok(log, group, ts, ct):
    """True when a read in this group is allowed at time ts."""
    if log["kind"] == "S2":
        if group == "S1 stage-1 decisions":
            return ts >= ct["753a5c1"]
        if group.startswith("S1 stage-2") or group.startswith("note: DEVIATIONS"):
            return ts >= ct["ad7056a"]
    if log["kind"] == "sampler" and group.startswith("coding sheets"):
        return ts >= ct["289b18f"]
    return False


def audit(log, ct):
    calls, results, prompts = load(LOGDIR / log["file"])
    groups = groups_for(log)
    hits = []
    for call in calls:
        for text, cls in pieces(call):
            for g, rx in groups.items():
                for m in re.finditer(rx, text, re.I if not g.startswith("other coder") else 0):
                    c = cls or segment_class(text, m.start())
                    hits.append({"id": call["id"], "ts": call["ts"], "tool": call["name"], "group": g,
                                 "path": m.group(0), "cls": c, "where": "input"})
                    break
        res = results.get(call["id"], "")
        if not res:
            continue
        out_checks = {}
        if log["kind"] == "coder":
            o = "B" if log["me"] == "A" else "A"
            out_checks[f"output: coder {o}'s file name"] = rf"coding-{o}\.(?:json|md)"
            out_checks[f"output: coder {o}'s sheet content"] = FP_CODER[o]
            out_checks["output: adjudication or kappa content"] = FP_ADJ
            out_checks["output: S1 screening-decision content"] = FP_S1
        if log["kind"] == "S2":
            out_checks["output: S1 decision content"] = FP_S1
        out_checks["output: s7 file named in grep-style output"] = rf"(?:{SECTION7_NAMES})(?::\d+:|-\d+-)"
        out_checks["output: s7 file named in a listing"] = rf"(?m)^\S*(?:{SECTION7_NAMES})\s*$"
        for g, rx in out_checks.items():
            m = re.search(rx, res)
            if m:
                hits.append({"id": call["id"], "ts": call["ts"], "tool": call["name"], "group": g,
                             "path": m.group(0).strip()[:60], "cls": "output", "where": "output"})
    # Persisted tool outputs live in one folder shared by all sessions. Each one read must be the session's own.
    announced, foreign = set(), []
    for call in calls:
        res = results.get(call["id"], "")
        for m in re.finditer(r"tool-results/(\w+)\.txt", res):
            announced.add(m.group(1))
        if call["name"] == "Read":
            m = re.search(r"tool-results/(\w+)\.txt", norm(str(call["input"].get("file_path", ""))))
            if m and m.group(1) not in announced:
                foreign.append(call)
    persisted_reads = sum(1 for c in calls if c["name"] == "Read"
                          and "tool-results/" in norm(str(c["input"].get("file_path", ""))))
    # The task prompt: which barred or other-coder file names it names (it may name them only to forbid them).
    ptxt = "\n".join(prompts)
    named = sorted({m.group(0) for m in re.finditer(SECTION7_NAMES + r"|STUDY-PLAN-2026-10-07\.md|survey-2026-09-30", ptxt)})
    if log["kind"] == "coder":
        o = "B" if log["me"] == "A" else "A"
        named += sorted({m.group(0) for m in re.finditer(rf"coding-{o}\.\*|coding-{o}\.(?:json|md)", ptxt)})
    # Directional framing: the prompt states, as a goal, that such validators must be shown to be common practice.
    framing = bool(re.search(r"must show such validators are common practice", ptxt, re.I))
    # Top-level names this session used in the shared session scratchpad.
    scratch = set()
    for call in calls:
        for text, cls in pieces(call):
            if cls == "text":
                continue
            scratch |= {m.group(1) for m in re.finditer(r"scratchpad/([\w.-]+)", text)}
    extra = {"persisted_reads": persisted_reads, "foreign_persisted": len(foreign), "prompt_names": named,
             "framing": framing, "scratch": scratch}
    return calls, hits, extra


USED = set()


def verdict(log, h, ct):
    rv = REVIEW.get((log["key"], h["id"][-8:]))
    if rv:
        USED.add((log["key"], h["id"][-8:]))
        return rv
    g = h["group"]
    if h["cls"] == "text":
        return ("text", "in text the agent wrote")
    if h["cls"] == "write" and not g.startswith("other coder"):
        return ("text", "write or commit of the agent's own file")
    if window_ok(log, g, h["ts"], ct):
        return ("allowed", "after the commit that frees it")
    if h["cls"] == "names":
        return ("names", "file names, sizes or hashes only (automatic)")
    if g.startswith("output: s7 file named in a listing") or g.endswith("file name"):
        return ("names", "file names in a listing or status output (automatic)")
    return ("unreviewed", "")


def main():
    lines = []
    w = lines.append
    ct = {c: commit_time(c) for c in COMMITS}
    w("# Log audit of the E5(a) survey sessions (PROTOCOL.md section 7 and section 10, 'Log audit')")
    w("")
    w(f"Python {sys.version.split()[0]}")
    w("Transcripts: D:/worldparts-data/survey-e5a/logs/ (outside the repository); hashes in coding/LOG-HASHES.txt.")
    w("This file lists paths, classes, times (UTC) and verdicts only. No transcript text is copied.")
    w("")
    w("## Commit times used (UTC)")
    for c, what in COMMITS.items():
        w(f"- {c} {ct[c]}  {what}")
    w("")

    # hash check
    expected = {}
    if HASHES.exists():
        for line in HASHES.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^([0-9a-f]{64})\s+\*?(\S+)$", line.strip())
            if m:
                expected[m.group(2)] = m.group(1)
    w("## Transcripts and hashes")
    w("")
    w("| key | role | workflow label | run folder | sha256 (first 16) | matches LOG-HASHES.txt | first and last tool call (UTC) | tool calls |")
    w("|---|---|---|---|---|---|---|---|")
    results = {}
    for log in LOGS:
        p = LOGDIR / log["file"]
        h = sha256(p)
        ok = "yes" if expected.get(log["file"]) == h else ("MISMATCH" if log["file"] in expected else "not listed")
        calls, hits, extra = audit(log, ct)
        results[log["key"]] = (calls, hits, extra)
        names = Counter(c["name"] for c in calls)
        tc = ", ".join(f"{k} {v}" for k, v in sorted(names.items(), key=lambda kv: -kv[1]))
        span = f"{calls[0]['ts']} to {calls[-1]['ts']}" if calls else "-"
        w(f"| {log['key']} | {log['role']} | {log['label']} | {log['run']} | {h[:16]} | {ok} | {span} | {tc} |")
    for j in JOURNALS:
        p = LOGDIR / j
        h = sha256(p)
        ok = "yes" if expected.get(j) == h else ("MISMATCH" if j in expected else "not listed")
        w(f"| (journal) | role labels | - | {j} | {h[:16]} | {ok} | - | - |")
    w("")

    w("## Forbidden sets")
    w("")
    w("- All roles: the files section 7 bars (pilot files, OBJECTIONS, LITERATURE-CHECK, DIRECTION, the September "
      "survey, the CLadder work folders on D:, the pilot's probe scripts in the session scratchpad).")
    w("- Coders, in addition: the other coder's sheet and folder; adjudication files and outputs holding codes "
      "(kappa, headline, RESULTS.md); screening decisions. DEVIATIONS.md and other project files are reported as notes "
      "(section 10 lets coders see only PROTOCOL.md, the sample file and primary sources).")
    w("- S2, in addition: S1's stage-1 decisions before 753a5c1; S1's stage-2 decisions, known items, provisional "
      "sample, PRISMA counts, repository checks, and any coding or adjudication output before ad7056a.")
    w("- Sampling step: coding sheets, adjudication.json and RESULTS.md before 289b18f.")
    w("- J (screening): coding and adjudication files, reported as a note against DEVIATIONS item 44.")
    w("")

    w("## Findings per role")
    summary = []
    for log in LOGS:
        calls, hits, extra = results[log["key"]]
        w("")
        w(f"### {log['key']}: {log['role']}")
        rows = []
        seen = set()
        for h in hits:
            v, note = verdict(log, h, ct)
            k = (h["id"], h["group"], v)
            if k in seen:
                continue
            seen.add(k)
            rows.append((h, v, note))
        counts = Counter(v for _, v, _ in rows)
        shown = [r for r in rows if r[1] not in ("text", "false")]
        if counts["breach"]:
            vd = "FAIL: forbidden material read and not disclosed (see the table)"
        elif counts["unreviewed"]:
            vd = "UNREVIEWED hits remain"
        elif counts["disclosed"]:
            vd = "PASS WITH NOTES: forbidden material read only as disclosed, or in limited form (see the table)"
        elif counts["limited"]:
            vd = ("PASS WITH NOTES: limited exposure only (column names, aggregate counts, or a pattern-limited "
                  "search; see the table)")
        else:
            vd = "PASS: nothing forbidden read; at most file names seen"
        if log["kind"] == "coder" and not any(r[1] in ("breach", "disclosed", "limited", "unreviewed")
                                              and r[0]["group"].startswith(("other coder", "output: coder"))
                                              for r in rows):
            indep = "no content of the other coder's sheet or folder was seen"
        else:
            indep = ""
        w(f"Verdict: {vd}.")
        if indep:
            w(f"Independence: {indep}.")
        if log["kind"] == "S2":
            s1rows = [r for r in rows if (r[0]["group"].startswith(("S1 ", "output: S1"))) and r[0]["ts"] < ct["ad7056a"]]
            bad = {r[0]["id"] for r in s1rows if r[1] in ("breach", "unreviewed")}
            lim = {r[0]["id"] for r in s1rows if r[1] == "limited"}
            pre1 = {r[0]["id"] for r in s1rows if r[0]["ts"] < ct["753a5c1"] and r[1] not in ("names", "text", "false")}
            w(f"Independence: {len(bad)} tool call(s) with an unexplained read of S1 material before ad7056a; "
              f"{len(lim)} tool call(s) with limited exposure (column names or aggregate counts, no per-record "
              f"decision), of which {len(pre1)} before the blind stage-1 commit 753a5c1.")
        s7 = [r for r in rows if r[0]["group"].startswith(("s7", "output: s7")) and r[1] not in ("text", "false", "names")]
        w(f"Section 7: {'no barred file read' if not s7 else str(len(s7)) + ' hit(s), see below'}.")
        w(f"Persisted tool outputs read: {extra['persisted_reads']}, of which from another session: "
          f"{extra['foreign_persisted']}.")
        if log["kind"] == "coder":
            others = set()
            for o in LOGS:
                if o["kind"] == "coder" and o["me"] != log["me"]:
                    others |= results[o["key"]][2]["scratch"]
            shared = sorted(extra["scratch"] & others)
            w("Scratchpad names shared with a session of the other coder: " + (", ".join(shared) if shared else "none") + ".")
        pn = ", ".join(extra["prompt_names"]) if extra["prompt_names"] else "no barred or other-coder file"
        note = PROMPT_NOTES.get(log["key"])
        w(f"Task prompt names: {pn}" + (f" ({note})." if note else "."))
        w("Task prompt states objection 7 as a goal to prove (PROTOCOL.md states it as a question): "
          + ("yes" if extra["framing"] else "no") + ".")
        w(f"Hits by verdict: " + ", ".join(f"{v} {counts[v]}" for v in VERDICT_ORDER if counts[v]) if counts else
          "Hits by verdict: none")
        if shown:
            w("")
            w("| UTC | tool | call id (last 8) | group | matched path | class | verdict | reviewer's note |")
            w("|---|---|---|---|---|---|---|---|")
            for h, v, note in sorted(shown, key=lambda r: (r[0]["ts"], r[0]["id"])):
                path = h["path"].replace("|", "/")
                w(f"| {h['ts']} | {h['tool']} | {h['id'][-8:]} | {h['group']} | {path} | {h['cls']} | {v} | {note} |")
        summary.append((log["key"], log["role"], vd))
    w("")
    w("## Summary")
    w("")
    w("| key | role | verdict |")
    w("|---|---|---|")
    for k, r, vd in summary:
        w(f"| {k} | {r} | {vd} |")
    unused = sorted(set(REVIEW) - USED)
    w("")
    w("Hand-check entries that matched no hit: " + (", ".join(f"{a}/{b}" for a, b in unused) if unused else "none") + ".")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
