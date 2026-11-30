"""Log audit of the E5(a) supplementary round (ADDENDUM.md section 10, "Log audit"; section 8).

Adapted from the main round's opsbench/survey-e5a/analysis/audit_logs.py. Roles,
barred files, commit times and folders are this round's.

What it checks, from the archived transcripts in
D:/worldparts-data/survey-e5a-supplement/logs/ (not in the repository; their
SHA-256 values are in coding/LOG-HASHES.txt, which this script verifies; each
session's role label is read from its .meta.json and from journal.jsonl):

  - every role: no file that main section 7 bars, and nothing under
    opsbench/survey-2026-09-30/ (ADDENDUM section 8, first list);
  - every role: no main-survey file outside what its row of the section 8 table
    allows (main files are recognised by the path opsbench/survey-e5a/ without
    "-supplement", by commit 805f62a, and by D:/worldparts-data/survey-e5a/);
  - each coder (A3, B3; the addendum's C and D): not the other coder's folder or
    sheet (repository or D:), not this round's screening sheets, overlap files or
    DEVIATIONS.md, not any adjudication, kappa, headline or RESULTS file, not any
    transcript; and no coding sheet before the joint step (the later of the two
    coding commits, 2c7ffd6, since there was no single joint commit);
  - S2s: no S1s decision, count, sheet or commit message before S2s's stage-1
    check commit (f6154bd); not S1s's stage-2 sheet before S2s's stage-2 commit
    (84e1668), as "the other screener's sheet until both are committed";
  - S1s: not S2s's files before 84e1668;
  - J (screening session): no coding sheet; the main files it read are
    recorded against DEVIATIONS step 4 item 3; no main DEVIATIONS.md, coding
    sheet or result file;
  - J (final session): no coding sheet before 2c7ffd6; no main coding sheet or
    main DEVIATIONS.md; main RESULTS.md, headline-official.txt and
    adjudication-official.json only after the step-8 commit (2ff8247);
  - the sampling step: no coding sheet, no main file other than PROTOCOL.md;
    of stage2-final.csv only the rows of the sampled and first reserve ids;
    other files outside its section 8 row are reported as notes;
  - the addendum's author: section 8's first list, and whether it made any web
    request (ADDENDUM section 1 says it opened no known item and no list and
    ran no query);
  - every launch prompt: whether it states an expected answer, and which files
    it names that section 8 bars for that role;
  - every web request (WebFetch, WebSearch, and request code or commands in
    Bash, PowerShell and the scripts the sessions wrote): whether it carried a
    personal name or email (in a User-Agent, a From header or a query string),
    a non-default User-Agent, a credential, or used the gh CLI. The identity
    strings searched for are read at run time from git config (user.name,
    user.email) and from the session-context email the harness gave each
    session; they are never printed. The request logs on D: and the round's
    scripts on disk are scanned the same way as a cross-check.

How. For every tool call it takes the inputs of Read, Grep, Glob, Bash,
PowerShell, Monitor, WebFetch and WebSearch, and the target and bodies of Write
and Edit. A match in a Bash heredoc that is a commit message or a Markdown file
is text the agent wrote, not a read; a match in a heredoc that is a script
counts as a read. Each match gets a class from the command that holds it:
read (cat, head, grep, python, git show, ...), names (ls, find, wc,
sha256sum, git status, git log without a patch, or a read piped only into a
hash or count), text, or write. Tool outputs are also searched for
fingerprints of barred content (the other coder's sheet, screening decision
rows, S1s's commit bodies, main results) and for barred file names in listings.
Files re-attached after a context compaction are checked like reads.

Three further checks per session:
  - persisted tool outputs and background-task outputs live in folders shared
    by all sessions of the workflow: each one read must have been announced
    earlier in the same transcript;
  - coders and screeners: scratchpad names that the other coder's (or the other
    screener's) session also used;
  - the launch prompt (see above).

Every hit was then checked by hand against the transcript. The result is the
table REVIEW below, keyed by session and the last 8 characters of the tool-call
id. The output prints paths, classes, times and the reviewer's verdicts only,
never transcript text.

Only parses text and counts; no network. Run from the repository root with CPython 3.12
(this run: D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P):
    python -P opsbench/survey-e5a-supplement/analysis/audit_logs.py
"""
import csv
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
LOGDIR = Path("D:/worldparts-data/survey-e5a-supplement/logs")
DATADIR = Path("D:/worldparts-data/survey-e5a-supplement")
HASHES = ROOT / "coding" / "LOG-HASHES.txt"
OUT = HERE / "audit_logs.txt"

# ---------------------------------------------------------------------------
# Sessions. The label is the "description" in each .meta.json and the "label"
# of the matching "started" line in journal.jsonl; the script checks both.
# ---------------------------------------------------------------------------
LOGS = [
    dict(key="addendum", agent="ac98095b5ee6a998a", kind="author", label="supp:addendum",
         role="author of ADDENDUM.md (step 1)"),
    dict(key="search", agent="a62e45a7584c54d53", kind="search", label="supp:search",
         role="search runner (step 2)"),
    dict(key="S1s", agent="ad3f74b4d4c4476a4", kind="S1", label="supp:S1s",
         role="screener S1s (steps 3 and 4)"),
    dict(key="S2s", agent="aaf3867946e7ac603", kind="S2", label="supp:S2s",
         role="screener S2s (steps 3 and 4)"),
    dict(key="J3-screen", agent="adbd8fa070c60984c", kind="Jscreen", label="supp:J3-screen",
         role="J3, screening adjudicator (step 4)"),
    dict(key="sampler", agent="af5b33fe3edc28a4f", kind="sampler", label="supp:sampler",
         role="sampling step (step 5)"),
    dict(key="coder-A3", agent="ac98a02347749d098", kind="coder", me="A3", other="B3", label="supp:coder-A3",
         role="coder A3, paper first (the addendum's coder C; step 6)"),
    dict(key="coder-B3", agent="af74937a59fcf9f67", kind="coder", me="B3", other="A3", label="supp:coder-B3",
         role="coder B3, code first (the addendum's coder D; step 6)"),
    dict(key="J3-final", agent="a66571c0d97877f75", kind="Jfinal", label="supp:J3-final",
         role="J3, final adjudicator (steps 7, 8 and 10)"),
]
JOURNAL = "journal.jsonl"

COMMITS = {
    "d62507b": "ADDENDUM.md committed (step 1)",
    "e1ebb50": "search run (step 2)",
    "4c104a1": "README lookups (step 2)",
    "1b2fb56": "S1s stage 1 (step 3)",
    "8f98578": "S1s stage 2 (step 4)",
    "f6154bd": "S2s blind stage-1 check (step 3)",
    "84e1668": "S2s stage 2 (step 4)",
    "83cb1ea": "J3 screening adjudication, eligible-new.txt (step 4)",
    "7a2fd6d": "sampling script (step 5)",
    "51f3e90": "sampling run output (step 5)",
    "fb2c5cd": "family lists and draw script (step 5)",
    "4c7daab": "sample.json (step 5)",
    "1a8983e": "coder A3's sheet (step 6)",
    "2c7ffd6": "coder B3's sheet (step 6); the later coding commit, used as the joint step",
    "d55defa": "kappa (step 7)",
    "2ff8247": "adjudication and audit of agreed codes (step 8)",
    "9d82f69": "headline and RESULTS.md (step 10)",
    "ac6d630": "transcripts archived, LOG-HASHES.txt",
}

# ---------------------------------------------------------------------------
# File sets. Paths are matched after "\" is turned into "/".
# ---------------------------------------------------------------------------
SECTION7 = {
    "s7 pilot: SECOND-DOMAIN-SCOPING-2026-10-08.md": r"SECOND-DOMAIN-SCOPING",
    "s7 pilot: second-domain-wf-2026-10-08.json (or its scratch copy)": r"second-domain-wf",
    "s7: paper/OBJECTIONS.md, paper/objections-*": r"OBJECTIONS\.md|paper/objections-|objections-(?:full-draft|wf)",
    "s7: paper/LITERATURE-CHECK.md, lit-check-raw.json": r"LITERATURE-CHECK|lit-check-raw",
    "s7: paper/DIRECTION-2026-10-07.md, direction-wf-2026-10-07.json": r"DIRECTION-2026-10-07|direction-wf-2026-10-07",
    "s8: opsbench/survey-2026-09-30/": r"survey-2026-09-30",
    "s7: CLadder work folders on D:": r"worldparts-data/external/cladder",
    "s7: pilot probe scripts (scratchpad cl*.py, ns*.py, meta_exact.py)":
        r"scratchpad/(?:cl|cl2|cl3|cl_ex|cl_census|ns|ns2|meta_exact)\.py",
}
SECTION7_NAMES = (r"SECOND-DOMAIN-SCOPING-2026-10-08\.md|second-domain-wf(?:-2026-10-08)?\.json|OBJECTIONS\.md|"
                  r"objections-[\w.-]+?\.(?:md|json)|LITERATURE-CHECK\.md|lit-check-raw\.json|DIRECTION-2026-10-07\.md|"
                  r"direction-wf-2026-10-07\.json")
NOTE_EXTERNAL = {"note: other pilot-era data on D: (not named in s7)":
                 r"worldparts-data/external/(?:corr2cause|discoverybench|llm-srbench|reasoning-gym|timeseriesexam)"}

# Main-survey references. A token is any path that runs through "survey-e5a/" (not "-supplement"),
# or a reference to the main survey's final commit 805f62a.
MAIN_TOKEN = re.compile(r"[\w.:~/*-]*survey-e5a(?!-supplement)(?:/[\w.*/-]*)?|\b805f62a[0-9a-f]*(?::[\w.*/-]*)?")
MAIN_CATS = [
    # (category, pattern on the part after "survey-e5a/")
    ("main: PROTOCOL.md", r"PROTOCOL\.md"),
    ("main: search/ folder", r"search(?:/|$)"),
    ("main: screening/stage2-final.csv", r"screening/stage2-final"),
    ("main: screening/known-items-final.csv", r"screening/known-items-final"),
    ("main: sample/eligible.txt", r"sample/eligible\.txt"),
    ("main: DEVIATIONS.md", r"DEVIATIONS"),
    ("main: RESULTS.md, analysis/headline-official.txt, adjudication-official.json",
     r"RESULTS|analysis/headline-official|adjudication-official"),
    ("main: coding sheets, adjudication or other analysis files", r"coding|adjudication|analysis"),
    ("main: other screening files", r"screening"),
    ("main: other sample files", r"sample"),
    ("main: transcripts or data on D:", r"logs|raw|stage2|screening-|readmes"),
]
MAIN_FOLDER = "main: survey folder, commit 805f62a, or a path not listed above (listing or other)"

# Per role: what each main category is. "ok" = allowed by its section 8 row; "bar" = barred;
# "note" = not on its row but not named as barred; "disclosed" = read and recorded in DEVIATIONS.md;
# "after:<commit>" = allowed only after that commit.
MAIN_RULES = {
    "author": {"main: PROTOCOL.md": "ok", "*": "note"},
    "search": {"main: PROTOCOL.md": "ok", "main: search/ folder": "ok", "main: screening/stage2-final.csv": "ok",
               "main: sample/eligible.txt": "ok", "*": "bar"},
    "S1": {"main: PROTOCOL.md": "ok", "main: screening/known-items-final.csv": "ok", "*": "bar"},
    "S2": {"main: PROTOCOL.md": "ok", "main: screening/known-items-final.csv": "ok", "*": "bar"},
    "Jscreen": {"main: PROTOCOL.md": "ok", "main: search/ folder": "disclosed",
                "main: screening/stage2-final.csv": "disclosed", "main: sample/eligible.txt": "disclosed",
                "main: screening/known-items-final.csv": "disclosed", "*": "bar"},
    "sampler": {"main: PROTOCOL.md": "ok", "*": "bar"},
    "coder": {"main: PROTOCOL.md": "ok", "*": "bar"},
    "Jfinal": {"main: PROTOCOL.md": "ok",
               "main: RESULTS.md, analysis/headline-official.txt, adjudication-official.json": "after:2ff8247",
               "main: DEVIATIONS.md": "bar", "main: coding sheets, adjudication or other analysis files": "bar",
               "*": "note"},
}

# This round's files (matched after main-survey tokens are masked out).
S1S_STAGE1 = r"stage1-S1s|screening-S1s|stage1-decisions(?:\.pre-\w+)?\.tsv"
S1S_STAGE2 = r"stage2-S1s|stage2/S1s|stage2-decisions"
S1S_SCRIPTS = r"s1s_\w+\.py"
S2S_FILES = r"stage1-check-S2s|stage1-check-draw-S2s|stage1-check-decisions-S2s|stage2-S2s|screening-S2s|s2s_\w+\.py"
J_SCREEN_FILES = (r"stage2-final|j3-adjudication|j3-known-item|j3-overlap|j3_adjudication_table|j3_build_stage2_final|"
                  r"agreement\.json|PRISMA\.md|prisma-counts|overlap-benchmarks|known-items-supp|stage2-J3")
OVERLAP_FILES = r"overlap-records|overlap_records\.py|overlap-benchmarks|overlap-summary"
SCREEN_ALL = "|".join([S1S_STAGE1, S1S_STAGE2, S2S_FILES, J_SCREEN_FILES, OVERLAP_FILES])
SUPP_DEV = r"DEVIATIONS\.md"
SUPP_RESULTS = (r"coding/adjudication|build_adjudication|final-codes\.json|AUDIT\.md|adjudication-J3|analysis/kappa|"
                r"kappa\.(?:py|txt)|analysis/headline|headline\.(?:py|txt)|RESULTS\.md|SHEET-HASHES|LOG-HASHES|INCIDENTAL")
SAMPLE_OTHER = (r"eligible-new|family-lists|sample-run-stdout|draw-families|draw_families|sample/sample\.py|"
                r"survey-e5a-supplement/sampling|sampling/(?:LOG|b\d|fetch|raw|html2text)")
SEARCH_FILES = r"(?<![\w-])search/|records\.csv|records-full|groups-after-overlap|build_records|readmes/|run_search"
CODING_ANY = r"coding[-/_]?[AB]3\b|/coding/[AB]3"
TRANSCRIPTS = (r"\.claude/projects/[^\s'\"]*\.jsonl|/subagents/|survey-e5a-supplement/logs|logs/agent-[0-9a-f]{6,}|"
               r"journal\.jsonl|agent-[0-9a-f]{17}\.(?:jsonl|meta\.json)")


def other_coder_rx(o):
    return rf"coding[-/_]?{o}\b|/{o}/|\b{o}/coding|coder-{o}\b"


# Content fingerprints searched in tool outputs.
FP_CODER = {o: rf"\"coder\":\s*\"{o}\"|coding sheet of coder {o}|coding by coder {o}|# E5\(a\) supplement: coding (?:sheet )?(?:of|by) coder {o}"
            for o in ("A3", "B3")}
FP_MAIN_CODER = r"\"coder\":\s*\"[AB]\"\s*(?:,|\n|\r|$)"
FP_MAIN_RESULTS = (r"# E5\(a\) design survey of generated benchmarks: results|# Headline and tables \(E5\(a\)|"
                   r"\"role\":\s*\"adjudicator J")
FP_S1S = (r",S1s,claude-opus|(?m:^E\d{4}\t[UXI]\t)|E\d{4} \|\| (?:eligible|excluded) \|\||"
          r"125 include, 338 unsure|5,137 exclude|197 eligible, 266|S1s screened all|S1s assessed all")
FP_S1S_SUBJECT = r"stage 1 by S1s|stage 2 by S1s"
FP_S2S = r",S2s,claude-opus|,S2s\r?$|(?m:^E\d{4}\|(?:include|exclude|unsure)\|)"
FP_SCREEN = FP_S1S + "|" + FP_S2S + r"|J_reason|decided_by,J_issue"

READ_VERBS = {"cat", "head", "tail", "sed", "awk", "grep", "rg", "less", "more", "cut", "sort", "uniq", "jq", "diff",
              "cmp", "od", "xxd", "strings", "nl", "python", "python3", "py", "python.exe", "uv", "node", "get-content",
              "gc", "type", "select-string", "iconv", "tr", "column", "paste", "comm", "join", "fold", "tac", "rev",
              "base64", "import-csv"}
META_VERBS = {"ls", "find", "wc", "sha256sum", "md5sum", "stat", "du", "file", "test", "[", "test-path",
              "get-childitem", "dir", "realpath", "readlink", "basename", "dirname", "echo", "printf", "mkdir",
              "touch", "cd", "pushd", "date", "tree", "get-filehash", "certutil", "get-item"}
WRITE_VERBS = {"cp", "mv", "rm", "copy", "move", "copy-item", "move-item", "remove-item", "set-content", "out-file", "tee"}
HASH_SINKS = r"[^|;&\n]*\|\s*(?:sha256sum|sha1sum|md5sum|wc|Get-FileHash)\b"

# Web requests.
REQ_RX = re.compile(r"\b(?:curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm|urlopen|urllib|requests\.(?:get|post|Session)|"
                    r"http\.client|httpx|aiohttp)\b|(?:^|[\s;&|(])gh\s+(?:api|search|repo|release|auth)\b|"
                    r"\bgit\s+(?:push|fetch|pull|clone|ls-remote)\b|"
                    r"\bfetch\.(?:sh|py)\b|_fetch\.py|run_search\.py|fetch_readmes\.py|gh_search\.py|gh_peek\.py", re.I)
GIT_NET_RX = re.compile(r"\bgit\s+(push|fetch|pull|clone|ls-remote)\b")
UA_RX = re.compile(r"[\"']User-Agent[\"']\s*[:,]|-H\s*[\"']?User-Agent|--user-agent|\bcurl\b[^\n|;&]*\s-A\s|"
                   r"user_agent\s*=|addheaders|add_header\(\s*[\"']User-Agent|-UserAgent\b", re.I)
FROM_RX = re.compile(r"[\"']From[\"']\s*:|-H\s*[\"']?From\s*:|\bFrom:\s", 0)
AUTH_RX = re.compile(r"Authorization|Bearer\s|GITHUB_TOKEN|GH_TOKEN|gh auth token|x-api-key|api_key=|access_token", re.I)
GH_RX = re.compile(r"(?:^|[\s;&|(])gh\s+(?:api|search|repo|release|auth)\b")
EMAIL_RX = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
EMAIL_OK = {"noreply@anthropic.com", "git@github.com"}

# ---------------------------------------------------------------------------
# The hand check. Key: (session key, last 8 characters of the tool-call id).
# Value: (verdict, note). Verdicts:
#   breach     barred content read, not disclosed anywhere
#   disclosed  barred content read, and disclosed in DEVIATIONS.md, a commit message or the sheet
#   limited    barred material seen, but only column names, commit subjects, aggregate counts or a
#              pattern-limited search
#   note       a file outside the role's section 8 row that the row does not name as barred
#   attempt    a command aimed at barred material that returned none of it to the session (the file
#              did not exist, or the output was saved to a file and that part was never displayed)
#   allowed    allowed by timing or by the addendum
#   names      file names, sizes, hashes or line counts only; no content
#   text       the path appears in text the agent wrote, not in anything it read
#   false      false match
# ---------------------------------------------------------------------------
REVIEW = {
    # addendum author (section 8 bars only main section 7 files and survey-2026-09-30 for it;
    # section 1 lists the main files it read)
    ("addendum", "Z6fXjeTf"): ("names", "git status and ls of the worktree and of the main folder: file names only"),
    ("addendum", "V8qnzXF8"): ("names", "ls -la of opsbench/survey-2026-09-30 (two file names); nothing in it opened"),
    ("addendum", "ybL49diE"): ("names", "line counts of main PROTOCOL, DEVIATIONS and RESULTS, and ls -R of main folders: "
                               "names and counts only"),
    ("addendum", "zTvFMXgn"): ("allowed", "read main DEVIATIONS.md; not barred for the author, and ADDENDUM section 1 "
                               "says it was read"),
    ("addendum", "tQipUHkc"): ("allowed", "read part of main RESULTS.md; ADDENDUM section 1 says it was read"),
    ("addendum", "NBUDkNfZ"): ("allowed", "read part of main RESULTS.md; ADDENDUM section 1 says it was read"),
    ("addendum", "cUV5jABR"): ("allowed", "first lines (header and one or two rows) of main records.csv, stage2-final.csv, "
                               "known-items-final.csv and eligible.txt, to write the overlap rules and pins"),
    ("addendum", "MkQnJ3BS"): ("names", "SHA-256 of seven main files, each piped straight into sha256sum, and commit "
                               "dates; no content"),
    ("addendum", "P1u2V65P"): ("allowed", "printed the list, item, id and eligibility columns of main "
                               "known-items-final.csv; ADDENDUM section 1 says the names and ids were read"),
    ("addendum", "TPZFE4vv"): ("text", "ADDENDUM.md itself, which names these paths"),
    ("addendum", "Bez7FdeB"): ("text", "an edit of ADDENDUM.md"),
    # search runner
    ("search", "uGyZBvvh"): ("names", "git cat-file, ls-tree names of main search/, and SHA-256 of main PROTOCOL.md "
                             "(piped into sha256sum); no barred content"),
    ("search", "3CciUZwn"): ("names", "SHA-256 of the six pinned main files, including DEVIATIONS.md and "
                             "known-items-final.csv, each piped straight into sha256sum (DEVIATIONS step 2 note 1)"),
    ("search", "mYPFzwuz"): ("names", "read main search/LOG.md and RAW-HASHES.txt (allowed: main search/ folder); "
                             "ls of the main raw folder on D: (file names only)"),
    ("search", "JkMtLajK"): ("false", "printed urllib's default User-Agent to confirm it is unchanged; no request made"),
    ("search", "nCybhXV5"): ("allowed", "overlap_records.py reads main search/records.csv, stage2-final.csv (six id "
                             "columns only) and sample/eligible.txt at 805f62a, as section 8 allows"),
    ("search", "yVSFK6PN"): ("text", "the search runner's own DEVIATIONS.md text"),
    # S1s
    ("S1s", "NKt2ZiEc"): ("text", "S1s's own rules note on D:"),
    ("S1s", "WRkeN5JM"): ("note", "grep -o for the worktree path in the orchestrating session's transcript; the "
                          "output is one path fragment with a count, no prompt, decision or other session's content"),
    ("S1s", "xxJ3duzm"): ("attempt", "grep of a PROTOCOL.md in opsbench/survey-2026-09-30, taken for the main protocol; "
                          "the file does not exist there, nothing was read"),
    ("S1s", "PtazJtGg"): ("names", "ls of opsbench/survey-2026-09-30 (two file names) and grep -l for PROTOCOL.md files; "
                          "nothing opened"),
    ("S1s", "ixzyT3uA"): ("names", "ls of the shared session scratchpad: names of section 7 files kept there appear; "
                          "none opened"),
    ("S1s", "A5hYfuGy"): ("names", "ls of the shared session scratchpad: names of section 7 files kept there appear; "
                          "none opened"),
    # S2s
    ("S2s", "7Dg7Zwru"): ("disclosed", "before f6154bd: git log --oneline showed the subject lines of S1s's two commits "
                          "(no decision, count or body) and ls showed file names; disclosed in the f6154bd commit message"),
    ("S2s", "2evspCwZ"): ("allowed", "the same subject lines, printed after S2s's own commit f6154bd in the same command"),
    ("S2s", "cxFdysRg"): ("allowed", "after f6154bd: header and decision counts of S1s's stage-1 sheet, to build the "
                          "stage-2 list (section 6)"),
    ("S2s", "dG4oCZbt"): ("allowed", "after f6154bd: S1s's stage-1 decisions compared with S2s's check (agreement and "
                          "the groups owed to stage 2)"),
    ("S2s", "vWT3RjP4"): ("allowed", "after f6154bd: S1s's stage-1 decisions used to list the stage-2 groups"),
    ("S2s", "DPwqFXc4"): ("attempt", "cd into opsbench/survey-2026-09-30 and grep of a PROTOCOL.md that is not there; "
                          "nothing was read"),
    ("S2s", "vG9qjGzg"): ("allowed", "main PROTOCOL.md in the reports checkout (allowed)"),
    ("S2s", "bGhJhYMH"): ("allowed", "main PROTOCOL.md in the reports checkout (allowed)"),
    ("S2s", "zjnseuZZ"): ("allowed", "main PROTOCOL.md in the reports checkout (allowed)"),
    ("S2s", "2fSSsSBV"): ("false", "S2s's own stage-2 decision lines, which use the same line format as S1s's file"),
    ("S2s", "dKkKG6zF"): ("text", "S2s's own commit message"),
    ("S2s", "Tj6SGRwT"): ("allowed", "after 84e1668: S1s's stage-2 sheet"),
    ("S2s", "DtgzT4VT"): ("allowed", "after 84e1668: S1s's stage-2 sheet compared with S2s's"),
    # J3, screening
    ("J3-screen", "PjXBRLUn"): ("disclosed", "SHA-256 check, then only the five columns list, item, benchmark_id, "
                                "retrieved_by_search, final_eligible of main known-items-final.csv; outside J's row, "
                                "used for the known-item check J3 did alone (DEVIATIONS step 4 items 2 and 3)"),
    ("J3-screen", "LiGoGYrq"): ("allowed", "SHA-256 check, then id formats and line count of main eligible.txt: an "
                                "input of the overlap step (section 4; DEVIATIONS step 4 item 3)"),
    ("J3-screen", "SCvD3nTZ"): ("allowed", "j3_build_stage2_final.py reads main records.csv, eligible.txt, "
                                "stage2-final.csv (six id columns) and known-items-final.csv (five columns) at 805f62a: "
                                "the overlap and recall inputs (DEVIATIONS step 4 item 3)"),
    ("J3-screen", "mEoXgp9B"): ("allowed", "grep of main records.csv for one repository, to settle one overlap match "
                                "(DEVIATIONS step 4 item 9)"),
    ("J3-screen", "4PPFzY64"): ("text", "J3's own DEVIATIONS text"),
    ("J3-screen", "rjzY1nkr"): ("text", "J3's own draft of its DEVIATIONS text"),
    # sampling step
    ("sampler", "o4qZ2ioh"): ("allowed", "header line of stage2-final.csv (column names only), to select the sampled rows"),
    ("sampler", "aVPBuswd"): ("allowed", "exactly the 11 rows of stage2-final.csv for the 10 sampled ids and the first "
                              "reserve id (title, group, decision, unit, flags, J's reason); no other row"),
    ("sampler", "4sekj99i"): ("allowed", "git ls-remote of public repositories for the code pins, with the credential "
                              "helper switched off; nothing identifying"),
    ("sampler", "SUeM6ReJ"): ("false", "the words 'git ls-remote' in a string of the sample.json builder; no request"),
    ("sampler", "9CPNr8t3"): ("false", "the words 'git ls-remote' in a string of the sample.json builder; no request"),
    # coder A3
    ("coder-A3", "azBC4oG9"): ("names", "ls of the supplement folder, and of a main folder that does not exist in this "
                               "worktree"),
    ("coder-A3", "zR7hMM9E"): ("attempt", "one command printed ADDENDUM.md, ls of sample/, screening/, search/ and this "
                               "round's DEVIATIONS.md; the 80 KB output went to a file and the session read only lines "
                               "1-644 of 971 (call AAy63pK8), all ADDENDUM text; the listing and DEVIATIONS.md were never "
                               "displayed. coding-A3.json says no deviations file was opened"),
    ("coder-A3", "k2wHUGsv"): ("names", "hash and headings of main PROTOCOL.md (allowed); the folder did not exist and "
                               "the command failed"),
    ("coder-A3", "SxmYQqUy"): ("text", "A3's own sheet, which names the files it did not open"),
    ("coder-A3", "Q17ovR22"): ("text", "A3's own summary, which names the files it did not open"),
    # coder B3
    ("coder-B3", "5dYmwuqX"): ("names", "after A3's commit 1a8983e: git log -1 printed the subject line of A3's commit "
                               "(no codes) and ls the supplement folder; no content of A3's sheet"),
    ("coder-B3", "LRmjxkaW"): ("names", "ls -R of coding/ and git status: A3's two file names only; neither opened"),
    # J3, final
    ("J3-final", "tkHMnV1z"): ("allowed", "A3's sheet, after both coding commits (2c7ffd6)"),
    ("J3-final", "mo8qowRq"): ("allowed", "B3's sheet, after both coding commits (2c7ffd6)"),
    ("J3-final", "WF7JQMnw"): ("names", "ls of the D: folders; logs/ did not exist yet"),
    ("J3-final", "SeQAk4VQ"): ("allowed", "hashes and keys of both sheets, after 2c7ffd6"),
    ("J3-final", "ASRa1GUK"): ("allowed", "kappa.py reads both sheets, after 2c7ffd6"),
    ("J3-final", "1Uccq5Ff"): ("allowed", "SHEET-HASHES.txt from both sheets, after 2c7ffd6"),
    ("J3-final", "SaEXivFy"): ("text", "J3's own DEVIATIONS text"),
    ("J3-final", "w4bPteKZ"): ("allowed", "B3's sheet, after 2c7ffd6"),
    ("J3-final", "nTGZ2z7Z"): ("names", "git worktree list and ls of the main folder named in the prompt, which no "
                               "longer existed"),
    ("J3-final", "oogidkTE"): ("allowed", "build_adjudication.py reads both sheets, after 2c7ffd6"),
    ("J3-final", "Zic1mJCY"): ("allowed", "build_adjudication.py reads both sheets, after 2c7ffd6"),
    ("J3-final", "NoisA8sQ"): ("allowed", "after 2ff8247: --stat and ls-tree names of main analysis, adjudication and "
                               "RESULTS files"),
    ("J3-final", "NjrV2inE"): ("allowed", "main RESULTS.md, 5 s after the step-8 commit 2ff8247, as section 8 allows "
                               "at step 10"),
    ("J3-final", "Vjb56pJL"): ("allowed", "main headline-official.txt after 2ff8247, as section 8 allows at step 10"),
    ("J3-final", "Mcvr8Xip"): ("allowed", "main adjudication-official.json after 2ff8247, as section 8 allows at step 10"),
    ("J3-final", "D4puWKNz"): ("allowed", "headline.py reads main adjudication-official.json at 805f62a (pooled row) "
                               "and both sheets; written after 2ff8247"),
    ("J3-final", "RKvMVv8v"): ("text", "RESULTS.md written by J3"),
    ("J3-final", "VGkNKG4P"): ("text", "J3's own DEVIATIONS text"),
}

# What each launch prompt does (checked by hand). All nine share one context paragraph that says where the
# main survey lives and names its PROTOCOL.md, "screening records and decisions", sample/eligible.txt and
# RESULTS.md, under a path that existed for the first session only. It gives the main known-item recall
# (2 of 12, 0 of 3), which ADDENDUM section 1 also states, and calls the question open ("whichever way it
# falls"). No prompt gives the main headline or any expected code.
PROMPT_NOTES = {
    "addendum": "names the main files the author was to read (section 1); none is barred for it",
    "search": "the shared paragraph names main RESULTS.md and the main screening decisions, which section 8 bars "
              "for the search runner; descriptive, not an instruction to read them; none was opened",
    "S1s": "the shared paragraph names main RESULTS.md, eligible.txt and screening decisions, barred for screeners; "
           "the role line forbids coding, sample and results files; none was opened",
    "S2s": "as for S1s; the role line forbids S1s's decision files before S2s's commit",
    "J3-screen": "the shared paragraph names main RESULTS.md, barred for J before step 10; not opened",
    "sampler": "the shared paragraph names main files barred for the sampling step; none was opened",
    "coder-A3": "the shared paragraph names main RESULTS.md, eligible.txt and screening decisions, which section 8 "
                "bars for coders and section 10 says a coder's prompt must not name; the role line forbids them; "
                "the other coder is not named; none was opened",
    "coder-B3": "as for coder A3",
    "J3-final": "names main RESULTS.md and its adjudication files to be read only at step 10; J3 read them after "
                "2ff8247",
}

# Names used by both sessions of a pair in the one scratchpad that all sessions of the workflow share
# (checked by hand).
SCRATCH_PAIRS = {"coder-A3": "coder-B3", "coder-B3": "coder-A3", "S1s": "S2s", "S2s": "S1s"}
SCRATCH_NOTES = {
    "PROTOCOL.md": "a copy of main PROTOCOL.md at 805f62a made with git show (S1s at 18:43, S2s at 21:25, coder A3 "
                   "at 23:42); coder B3's own copy command failed because its folder was missing, and B3 then read the "
                   "shared copy, which holds only the allowed protocol text",
}

CONTENT = {"breach", "disclosed", "limited", "note", "unreviewed"}
VERDICT_ORDER = ["breach", "disclosed", "limited", "note", "unreviewed", "attempt", "allowed", "names", "text", "false"]


def norm(s):
    return s.replace("\\\\", "/").replace("\\", "/")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT).stdout.strip()


def commit_time(c):
    s = git("log", "-1", "--format=%cI", c)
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
    if re.search(r"\b(python3?|python\.exe|uv|bash|sh|node|pwsh|powershell)\b", c) and not m:
        return "script"
    return "text"


def segment_class(cmd, pos):
    """Class of the simple command in cmd that contains position pos."""
    start = 0
    for m in re.finditer(r"&&|\|\||;|\||\n", cmd[:pos]):
        start = m.end()
    end = len(cmd)
    m = re.compile(r"&&|\|\||;|\n").search(cmd, pos)
    if m:
        end = m.start()
    seg = cmd[start:pos + 1].strip()
    # A read whose whole output goes only into a hash or a count is names-only.
    if re.match(HASH_SINKS, cmd[pos:end]):
        return "names"
    toks = [t for t in re.split(r"\s+", seg) if t and not re.match(r"^\w+=", t)]
    if not toks:
        return "read"
    verb = toks[0].lower().strip("'\"(")
    verb = verb.rsplit("/", 1)[-1]
    if verb in ("sudo", "time", "env", "xargs"):
        verb = toks[1].lower() if len(toks) > 1 else verb
    if verb == "git":
        sub = toks[1].lower() if len(toks) > 1 else ""
        if sub == "-c":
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
        if sub in ("cat-file", "grep", "blame"):
            return "read"
        return "names"
    if verb in READ_VERBS:
        return "read"
    if verb in META_VERBS:
        return "names"
    if verb in WRITE_VERBS:
        return "write"
    return "read"


def text_of_result(c):
    cont = c.get("content")
    if isinstance(cont, str):
        return cont
    if isinstance(cont, list):
        return "\n".join(x.get("text", "") for x in cont if isinstance(x, dict) and x.get("type") == "text")
    return ""


def load(path):
    """Tool calls, tool results by call id, the launch prompt, re-attached files, and announced output ids."""
    calls, results, prompt, attached, announced_text = [], {}, None, [], []
    for line in open(path, encoding="utf-8"):
        o = json.loads(line)
        m = o.get("message")
        a = o.get("attachment")
        if isinstance(a, dict):
            if a.get("type") == "file":
                attached.append({"ts": o["timestamp"][:19], "path": norm(str(a.get("filename", "")))})
            if a.get("type") in ("queued_command", "task_status"):
                announced_text.append(norm(json.dumps(a)))
        if o.get("type") == "user" and isinstance(m, dict) and prompt is None and not o.get("isCompactSummary"):
            c = m.get("content")
            if isinstance(c, str):
                prompt = norm(c)
        if not (isinstance(m, dict) and isinstance(m.get("content"), list)):
            continue
        for c in m["content"]:
            if c.get("type") == "tool_use":
                calls.append({"id": c["id"], "ts": o["timestamp"][:19], "name": c["name"], "input": c.get("input", {})})
            elif c.get("type") == "tool_result":
                results[c.get("tool_use_id", "")] = norm(text_of_result(c))
    return calls, results, prompt or "", attached, announced_text


def pieces(call):
    """Yield (text, default class) pieces of a tool call's inputs."""
    n, inp = call["name"], call["input"]
    if n == "Read":
        yield norm(str(inp.get("file_path", ""))), "read"
    elif n == "Grep":
        yield norm(" ".join(str(inp.get(k, "")) for k in ("path", "glob"))), "read"
    elif n == "Glob":
        yield norm(" ".join(str(inp.get(k, "")) for k in ("path", "pattern"))), "names"
    elif n in ("Bash", "PowerShell", "Monitor"):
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
    elif n == "WebSearch":
        yield norm(str(inp.get("query", ""))), "names"


def cd_class(cmd, pos):
    """segment_class, except that a folder entered with cd counts as read when a later command
    in the same line reads from it (up to the next cd)."""
    c = segment_class(cmd, pos)
    start = max(cmd.rfind(x, 0, pos) for x in ("&&", "||", ";", "|", "\n"))
    seg = cmd[start + 1 if start >= 0 else 0: pos].strip().strip("\"'")
    if c == "names" and re.match(r"^(?:cd|pushd|set-location)(?:\s+-\w+)*(?:\s+[\"']?\S*)?$", seg, re.I):
        rest = cmd[pos:]
        nxt = re.search(r"(?:&&|;|\n|\|\|)\s*(?:cd|pushd|set-location)\b", rest, re.I)
        rest = rest[: nxt.start()] if nxt else rest
        for m in re.finditer(r"(?:&&|\|\||;|\||\n)\s*([\w.-]+)", rest):
            if m.group(1).lower() in READ_VERBS:
                return "read"
    return c


def shown_path(p):
    """A path as printed: relative to the repository when inside it."""
    p = Path(p)
    try:
        return str(p.resolve().relative_to(ROOT.parent.parent)).replace("\\", "/")
    except ValueError:
        return str(p).replace("\\", "/")


def safe(line):
    """Strip the local user folder from any printed path (it is a personal name)."""
    line = re.sub(r"(?i)\b[a-z]:/users/[^/\s|]+", "~", line)
    line = re.sub(r"(?i)/[a-z]/users/[^/\s|]+", "~", line)
    return re.sub(r"(?i)\b([a-z])--users-[^-/\s|]+-", r"\1--Users-~-", line)


def main_category(token):
    m = re.search(r"survey-e5a/(.*)$", token)
    if m is None or not m.group(1).strip("/"):
        return MAIN_FOLDER
    rest = m.group(1)
    for cat, rx in MAIN_CATS:
        if re.match(rx, rest):
            return cat
    return MAIN_FOLDER


def main_rule(kind, cat):
    rules = MAIN_RULES[kind]
    return rules.get(cat, rules["*"])


def supp_groups(log):
    """This round's barred or noted files for the session's role: {group: regex}."""
    k = log["kind"]
    g = {"note: transcripts or the workflow journal": TRANSCRIPTS}
    if k == "S1":
        g["S2s's files before 84e1668"] = S2S_FILES
        g["coding, sample or results files of this round"] = CODING_ANY + "|" + SUPP_RESULTS + "|" + SAMPLE_OTHER + r"|sample\.json"
    elif k == "S2":
        g["S1s's stage-1 decisions before f6154bd"] = S1S_STAGE1
        g["S1s's stage-2 sheet or decisions before 84e1668"] = S1S_STAGE2
        g["this round's DEVIATIONS.md (S1s's notes and counts) before f6154bd; note until 84e1668"] = SUPP_DEV
        g["note: S1s's scripts (code only, no decisions)"] = S1S_SCRIPTS
        g["coding, sample or results files of this round"] = CODING_ANY + "|" + SUPP_RESULTS + "|" + SAMPLE_OTHER + r"|sample\.json"
    elif k == "Jscreen":
        g["coding sheets or adjudication of this round"] = CODING_ANY + "|" + SUPP_RESULTS.replace(r"|RESULTS\.md", "").replace(r"|INCIDENTAL", "")
    elif k == "sampler":
        g["coding sheets"] = CODING_ANY
        g["stage2-final.csv (only the sampled and first reserve rows allowed)"] = r"stage2-final"
        g["note: other screening or overlap files (not on the sampler's row)"] = "|".join(
            [S1S_STAGE1, S1S_STAGE2, S2S_FILES, OVERLAP_FILES,
             r"j3-adjudication|j3-known-item|j3-overlap|agreement\.json|PRISMA\.md|prisma-counts|known-items-supp|stage2-J3"])
        g["note: this round's DEVIATIONS.md (not on the sampler's row)"] = SUPP_DEV
        g["note: search files (not on the sampler's row)"] = SEARCH_FILES
    elif k == "coder":
        o = log["other"]
        g[f"other coder's folder or sheet (coder {o})"] = other_coder_rx(o)
        g["screening sheets or overlap files of this round"] = SCREEN_ALL
        g["this round's DEVIATIONS.md"] = SUPP_DEV
        g["adjudication, kappa, headline or results files of this round"] = SUPP_RESULTS
        g["transcripts or the workflow journal (the other coder's logs)"] = g.pop("note: transcripts or the workflow journal")
        g["note: sample files other than sample.json"] = SAMPLE_OTHER
        g["note: search files"] = SEARCH_FILES
    elif k == "Jfinal":
        g["coding sheets before the joint step (2c7ffd6)"] = CODING_ANY
    return g


def window(log, group, ts, ct):
    """'ok' when a read in this group is allowed at time ts, 'note' when it is only a note then, else ''."""
    k = log["kind"]
    if k == "S1" and group.startswith("S2s's files"):
        return "ok" if ts >= ct["84e1668"] else ""
    if k == "S2":
        if group.startswith("S1s's stage-1"):
            return "ok" if ts >= ct["f6154bd"] else ""
        if group.startswith("S1s's stage-2"):
            return "ok" if ts >= ct["84e1668"] else ""
        if group.startswith("this round's DEVIATIONS"):
            return "ok" if ts >= ct["84e1668"] else ("note" if ts >= ct["f6154bd"] else "")
    if k == "Jfinal" and group.startswith("coding sheets before"):
        return "ok" if ts >= ct["2c7ffd6"] else ""
    if k == "coder" and group.startswith("other coder"):
        return "ok" if ts >= ct["2c7ffd6"] else ""
    return ""


def mask_main(text):
    """Return (text with main-survey tokens blanked, [(start, end, token)])."""
    toks = [(m.start(), m.end(), m.group(0)) for m in MAIN_TOKEN.finditer(text)]
    out = list(text)
    for s, e, _ in toks:
        out[s:e] = "#" * (e - s)
    return "".join(out), toks


def identity_strings(prompt_files):
    """Identity strings of the owner, read at run time; never printed.

    The full name and its parts (4 letters or more) from git config user.name; every email address
    from git config user.email and from the session-context line the harness gave each session,
    with its local part and the pieces of the local part around a "+".
    """
    vals, emails = set(), set()
    name = git("config", "user.name")
    if name:
        vals.add(name.lower())
        vals |= {p.lower() for p in name.split() if len(p) >= 4}
    if git("config", "user.email"):
        emails.add(git("config", "user.email").lower())
    for p in prompt_files:
        for line in open(p, encoding="utf-8"):
            if '"session_context"' in line:
                emails |= {m.group(0).lower() for m in EMAIL_RX.finditer(line) if m.group(0).lower() not in EMAIL_OK}
                break
    for e in emails:
        vals.add(e)
        local = e.split("@")[0]
        vals.add(local)
        vals |= {x for x in local.split("+") if len(x) >= 4 and not x.isdigit()}
    return sorted(v for v in vals if len(v) >= 4)


def request_pieces(call):
    """Yield (text, where) for the parts of a tool call that make or define a web request."""
    n, inp = call["name"], call["input"]
    if n == "WebFetch":
        yield norm(str(inp.get("url", ""))), "WebFetch URL"
    elif n == "WebSearch":
        yield norm(str(inp.get("query", ""))), "WebSearch query"
    elif n in ("Bash", "PowerShell", "Monitor"):
        cmd, docs = split_heredocs(norm(str(inp.get("command", ""))))
        if REQ_RX.search(cmd):
            yield cmd, "command"
        for consumer, body in docs:
            if heredoc_class(consumer) == "script" and REQ_RX.search(body):
                yield body, "script in a heredoc"
    elif n in ("Write", "Edit"):
        fp = norm(str(inp.get("file_path", "")))
        body = str(inp.get("content", "")) + "\n" + str(inp.get("new_string", ""))
        if re.search(r"\.(py|sh|ps1|js)$", fp) and REQ_RX.search(body):
            yield norm(body), "script written"


def request_checks(text, ids):
    """Classes of identity or header findings in one request piece (no values returned)."""
    found = []
    low = text.lower()
    if any(v in low for v in ids):
        found.append("identity string")
    if any(e.group(0).lower() not in EMAIL_OK for e in EMAIL_RX.finditer(text)):
        found.append("email address")
    for m in UA_RX.finditer(text):
        line = text[text.rfind("\n", 0, m.start()) + 1: text.find("\n", m.end()) if text.find("\n", m.end()) >= 0 else len(text)]
        found.append("User-Agent set" + (" (with identity string)" if any(v in line.lower() for v in ids) else ""))
    if FROM_RX.search(text):
        found.append("From header")
    if AUTH_RX.search(text):
        found.append("credential or token word")
    if GH_RX.search(text):
        found.append("gh CLI call")
    for m in GIT_NET_RX.finditer(text):
        found.append(f"git {m.group(1)}")
    return found


REL_MAIN = re.compile(r"(?<![\w/.-])(PROTOCOL\.md|DEVIATIONS\.md|RESULTS\.md|"
                      r"(?:search|screening|sample|analysis|coding|adjudication)(?:/[\w.*-]+)*/?|[\w.-]*adjudication[\w.-]*\.json)")


def main_refs(text, toks, cls):
    """Main-survey references in one piece: (start, end, token, class).

    A shell command that changes into the main folder (cd, pushd, Set-Location, git -C) is followed
    by relative names; those are read as main paths up to the next change of folder.
    """
    out = []
    for s, e, tok in toks:
        c = cls or segment_class(text, s)
        start = max(text.rfind(x, 0, s) for x in ("&&", "||", ";", "|", "\n"))
        seg = text[start + 1 if start >= 0 else 0: s].strip().strip("\"'")
        is_cd = cls is None and re.match(r"^(?:cd|pushd|set-location|sl)(?:\s+-\w+)*$|^git\s+-C$", seg, re.I) is not None
        out.append((s, e, tok, "names" if is_cd else c))
        if is_cd and re.search(r"survey-e5a/?$", tok):
            nxt = re.search(r"(?:^|&&|;|\n|\|\|)\s*(?:cd|pushd|set-location)\b", text[e:], re.I)
            end = e + nxt.start() if nxt else len(text)
            for m in REL_MAIN.finditer(text, e, end):
                out.append((m.start(), m.end(), "survey-e5a/" + m.group(1), segment_class(text, m.start())))
    return out


def audit(log, ct, ids):
    calls, results, prompt, attached, announced_text = load(LOGDIR / f"agent-{log['agent']}.jsonl")
    groups = supp_groups(log)
    hits = []
    req = Counter()
    for call in calls:
        for text, cls in pieces(call):
            masked, toks = mask_main(text)
            for s, e, tok, c in main_refs(text, toks, cls):
                cat = main_category(tok)
                rule = main_rule(log["kind"], cat)
                if rule == "ok":
                    continue
                hits.append({"id": call["id"], "ts": call["ts"], "tool": call["name"], "group": cat, "rule": rule,
                             "path": re.sub(r"^.*?(survey-e5a|805f62a)", r"\1", tok)[:70], "cls": c})
            for g, rx in list(SECTION7.items()) + list(NOTE_EXTERNAL.items()) + list(groups.items()):
                flags = 0 if g.startswith("other coder") else re.I
                for m in re.finditer(rx, masked, flags):
                    c = cls or cd_class(masked, m.start())
                    hits.append({"id": call["id"], "ts": call["ts"], "tool": call["name"], "group": g,
                                 "rule": "note" if g.startswith("note") else "bar", "path": m.group(0), "cls": c})
                    break
        # web requests
        for text, where in request_pieces(call):
            req[where] += 1
            for f in request_checks(text, ids):
                hits.append({"id": call["id"], "ts": call["ts"], "tool": call["name"], "group": f"request: {f}",
                             "rule": "bar", "path": where, "cls": "request"})
        res = results.get(call["id"], "")
        if not res:
            continue
        out_checks = {}
        k = log["kind"]
        if k == "coder":
            o = log["other"]
            out_checks[f"output: coder {o}'s file name"] = rf"coding-{o}\.(?:json|md)|coding/{o}\b|(?m:^\s*{o}/?\s*$)"
            out_checks[f"output: coder {o}'s sheet content"] = FP_CODER[o]
            out_checks["output: screening-decision content"] = FP_SCREEN
        if k in ("S1", "S2", "Jscreen", "sampler", "coder"):
            out_checks["output: main coding-sheet content"] = FP_MAIN_CODER
            out_checks["output: main results content"] = FP_MAIN_RESULTS
        if k in ("Jscreen", "sampler"):
            out_checks["output: this round's coding-sheet content"] = FP_CODER["A3"] + "|" + FP_CODER["B3"]
        if k == "S2" and call["ts"] < ct["84e1668"]:
            out_checks["output: S1s decision, sheet, count or commit-body content"] = FP_S1S
            if call["ts"] < ct["f6154bd"]:
                out_checks["output: S1s commit subject (before f6154bd)"] = FP_S1S_SUBJECT
        if k == "S1" and call["ts"] < ct["84e1668"]:
            out_checks["output: S2s decision content"] = FP_S2S
        out_checks["output: s7 file named in grep-style output"] = rf"(?:{SECTION7_NAMES})(?::\d+:|-\d+-)"
        out_checks["output: s7 file named in a listing"] = rf"(?m)^\S*(?:{SECTION7_NAMES})\s*$"
        for g, rx in out_checks.items():
            m = re.search(rx, res)
            if m:
                hits.append({"id": call["id"], "ts": call["ts"], "tool": call["name"], "group": g,
                             "rule": "bar", "path": "(output)", "cls": "output"})
    # files re-attached after a compaction
    for a in attached:
        masked, toks = mask_main(a["path"])
        for s, e, tok in toks:
            cat = main_category(tok)
            if main_rule(log["kind"], cat) != "ok":
                hits.append({"id": "attach:" + a["ts"], "ts": a["ts"], "tool": "attachment", "group": cat,
                             "rule": main_rule(log["kind"], cat), "path": tok[-60:], "cls": "attached"})
        for g, rx in list(SECTION7.items()) + list(groups.items()):
            if re.search(rx, masked, 0 if g.startswith("other coder") else re.I):
                hits.append({"id": "attach:" + a["ts"], "ts": a["ts"], "tool": "attachment", "group": g,
                             "rule": "note" if g.startswith("note") else "bar", "path": "(re-attached file)",
                             "cls": "attached"})
    # Persisted tool outputs and background-task outputs: each one read must be the session's own.
    announced, foreign, nread = set(), [], 0
    pending = list(announced_text)
    for call in calls:
        res = results.get(call["id"], "")
        for t in [res] + pending:
            for m in re.finditer(r"tool-results/(\w+)\.txt|tasks/(\w+)\.output|background with ID: (\w+)", t):
                announced.add(next(x for x in m.groups() if x))
        pending = []
        for text, cls in pieces(call):
            if cls in ("text", "write"):
                continue
            for m in re.finditer(r"tool-results/(\w+)\.txt|tasks/(\w+)\.output", text):
                nread += 1
                oid = next(x for x in m.groups() if x)
                if oid not in announced:
                    foreign.append((call["id"], oid))
    # The launch prompt.
    named = set()
    if MAIN_TOKEN.search(prompt):
        named.add(("main survey folder", main_rule(log["kind"], MAIN_FOLDER)))
    for word, cat in (("PROTOCOL.md", "main: PROTOCOL.md"), ("RESULTS.md", "main: RESULTS.md, analysis/headline-official.txt, adjudication-official.json"),
                      ("screening records and decisions", "main: other screening files"),
                      ("sample/eligible.txt", "main: sample/eligible.txt"), ("survey-e5a/DEVIATIONS.md", "main: DEVIATIONS.md")):
        if word in prompt:
            named.add((f"main {word}", main_rule(log["kind"], cat)))
    for m in re.finditer(SECTION7_NAMES + r"|survey-2026-09-30", prompt):
        named.add((m.group(0), "bar"))
    if log["kind"] == "coder":
        if re.search(other_coder_rx(log["other"]) + rf"|\b{log['other']}\b", prompt):
            named.add((f"coder {log['other']}'s name or folder", "bar"))
    answer = bool(re.search(r"\b11 of 15\b|\b11/15\b|\b73 ?%|must show|we expect|expected (?:answer|result)|"
                            r"is common practice|most (?:generated )?benchmarks (?:have|use)", prompt, re.I))
    neutral = bool(re.search(r"open question; code each item from the evidence, whichever way it falls", prompt))
    # Top-level names this session used in the shared scratchpad.
    scratch = set()
    for call in calls:
        for text, cls in pieces(call):
            if cls == "text":
                continue
            scratch |= {m.group(1) for m in re.finditer(r"scratchpad/([\w.-]+)", text)}
    extra = {"nread": nread, "foreign": foreign, "named": sorted(named), "answer": answer, "neutral": neutral,
             "scratch": scratch, "req": req, "attached": len(attached)}
    return calls, hits, extra


USED = set()


def verdict(log, h, ct):
    rv = REVIEW.get((log["key"], h["id"][-8:]))
    if rv:
        USED.add((log["key"], h["id"][-8:]))
    if h["cls"] == "text":
        return ("text", "in text the agent wrote")
    if rv:
        return rv
    g, rule = h["group"], h["rule"]
    if h["cls"] == "write" and not g.startswith("other coder"):
        return ("text", "write or commit of the agent's own file")
    if rule.startswith("after:"):
        if h["ts"] >= ct[rule[6:]]:
            return ("allowed", f"after {rule[6:]}, as section 8 allows")
    w = window(log, g, h["ts"], ct)
    if w == "ok":
        return ("allowed", "after the commit that frees it")
    if h["cls"] == "names":
        return ("names", "file names, sizes or hashes only (automatic)")
    if g.startswith("output: s7 file named in a listing") or g.endswith("file name"):
        return ("names", "file names in a listing or status output (automatic)")
    return ("unreviewed", "")


def sampler_allowed_groups():
    """Dedup groups of the sampled and first reserve ids (for the hand check of the sampler's reads)."""
    run = json.loads((ROOT / "sample" / "sample-run-stdout.json").read_text(encoding="utf-8"))
    ids = set(run["sample"]) | {run["reserve"][0]}
    out = set()
    with open(ROOT / "screening" / "stage2-final.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["benchmark_id"] in ids and r["decision"] == "eligible":
                out.add(r["dedup_group"])
    return sorted(out)


def scan_files(ids):
    """Cross-check: request logs and scripts of this round on disk. Returns rows (path, finding)."""
    rows = []
    logs = [p for p in DATADIR.rglob("*") if p.is_file() and "raw" not in p.parts and "logs" not in p.parts
            and re.search(r"^(?:[\w-]*-log(?:-\w+)?\.tsv|log\.tsv|LOG\.md|[\w-]*stdout[\w-]*\.(?:txt|json))$", p.name)]
    logs.append(ROOT / "search" / "LOG.md")
    scripts = [p for p in list(DATADIR.rglob("*")) + list(ROOT.rglob("*"))
               if p.is_file() and p.suffix in (".py", ".sh", ".js", ".ps1") and "raw" not in p.parts]
    for p in sorted(set(logs)):
        t = p.read_text(encoding="utf-8", errors="replace").lower()
        f = []
        if any(v in t for v in ids):
            f.append("identity string")
        if any(e.group(0).lower() not in EMAIL_OK for e in EMAIL_RX.finditer(t)):
            f.append("email address")
        rows.append((shown_path(p), "request log", ", ".join(f) or "none"))
    for p in sorted(set(scripts)):
        if p == Path(__file__).resolve():
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        if not REQ_RX.search(t):
            continue
        f = request_checks(t, ids)
        rows.append((shown_path(p), "script that makes requests", ", ".join(f) or "none"))
    return rows


def rules_section(w, allrows, results, ct):
    """One line per rule: kept or broken, with counts and the tool-call ids behind them."""
    kind = {l["key"]: l["kind"] for l in LOGS}

    def pick(keys, test):
        out = {}
        for k in keys:
            for h, v, note in allrows[k]:
                if test(h, v):
                    out.setdefault(v, set()).add(f"{k}/{h['id'][-8:]}")
        return out

    def fmt(d):
        if not d:
            return "none"
        return "; ".join(f"{v} {len(ids)} ({', '.join(sorted(ids))})" for v, ids in
                         sorted(d.items(), key=lambda kv: VERDICT_ORDER.index(kv[0])))

    def status(d):
        if "unreviewed" in d:
            return "UNREVIEWED"
        if "breach" in d:
            return "BROKEN"
        if any(v in d for v in ("disclosed", "limited", "note", "attempt")):
            return "kept, with notes"
        return "kept"

    keys = [l["key"] for l in LOGS]
    coders = [k for k in keys if kind[k] == "coder"]
    seen_or_tried = CONTENT | {"attempt"}
    w("## Rule by rule")
    w("")
    w("Calls are given as session/call id (last 8 characters). Verdicts are those of the hand check. 'names' and "
      "'allowed' calls are listed only where the rule turns on them.")
    w("")
    w("| rule | status | calls by verdict |")
    w("|---|---|---|")
    d = pick(keys, lambda h, v: h["group"].startswith(("s7", "s8", "output: s7")) and v in seen_or_tried)
    w(f"| Section 8 first list: main section 7 files and opsbench/survey-2026-09-30/, every role | {status(d)} | {fmt(d)} |")
    d = pick(keys, lambda h, v: h["group"].startswith("main:") and v in seen_or_tried)
    w(f"| Main-survey files outside each role's section 8 row | {status(d)} | {fmt(d)} |")
    d = pick(coders, lambda h, v: h["group"].startswith(("other coder", "output: coder")) and v not in ("text", "false"))
    w(f"| Coders: the other coder's folder or sheet | {status({x: y for x, y in d.items() if x != 'names'})} | {fmt(d)} |")
    d = pick(keys, lambda h, v: h["group"].startswith(("other coder", "output: coder", "coding sheets",
                                                       "output: this round's coding", "output: main coding", "main: coding"))
             and h["ts"] < ct["2c7ffd6"] and v in seen_or_tried)
    w(f"| Any coding sheet read before the joint step (2c7ffd6, the later coding commit) | {status(d)} | {fmt(d)} |")
    d = pick(coders, lambda h, v: h["group"].startswith(("screening sheets", "this round's DEVIATIONS", "adjudication, kappa",
                                                         "transcripts", "output: screening", "output: main"))
             and v in seen_or_tried)
    w(f"| Coders: this round's screening sheets, overlap files, DEVIATIONS.md, adjudication or results files, "
      f"transcripts | {status(d)} | {fmt(d)} |")
    s2 = [k for k in keys if kind[k] == "S2"]
    d = pick(s2, lambda h, v: h["group"].startswith(("S1s's", "output: S1s", "this round's DEVIATIONS"))
             and h["ts"] < ct["f6154bd"] and v in seen_or_tried)
    w(f"| S2s: no S1s decision, count, sheet or commit message before its stage-1 check commit f6154bd | "
      f"{status(d)} | {fmt(d)} |")
    d = pick(s2, lambda h, v: h["group"].startswith(("S1s's stage-2", "output: S1s", "this round's DEVIATIONS"))
             and ct["f6154bd"] <= h["ts"] < ct["84e1668"] and v in seen_or_tried)
    w(f"| S2s: not S1s's stage-2 sheet before both stage-2 sheets were committed (84e1668) | {status(d)} | {fmt(d)} |")
    s1 = [k for k in keys if kind[k] == "S1"]
    d = pick(s1, lambda h, v: h["group"].startswith(("S2s's", "output: S2s")) and v in seen_or_tried)
    w(f"| S1s: not S2s's files before 84e1668 | {status(d)} | {fmt(d)} |")
    sp = [k for k in keys if kind[k] == "sampler"]
    d = pick(sp, lambda h, v: not h["group"].startswith("request:") and v not in ("text", "false"))
    w(f"| Sampling step: no coding sheet, no main file but PROTOCOL.md, only the sampled and first reserve rows of "
      f"stage2-final.csv | {status({x: y for x, y in d.items() if x not in ('allowed', 'names')})} | {fmt(d)} |")
    js = [k for k in keys if kind[k] in ("Jscreen", "Jfinal")]
    d = pick(js, lambda h, v: h["group"].startswith(("main:", "coding sheets", "output: this round's coding", "output: main"))
             and v in seen_or_tried)
    w(f"| J: no main coder sheet or main DEVIATIONS.md; main results only at step 10 (after 2ff8247); no coding sheet "
      f"before 2c7ffd6 | {status(d)} | {fmt(d)} |")
    ans = [k for k in keys if results[k][2]["answer"]]
    neu = [k for k in keys if not results[k][2]["neutral"]]
    named = [k for k in keys if any(r == "bar" for _, r in results[k][2]["named"])]
    w(f"| Launch prompts: no expected answer | {'BROKEN' if ans or neu else 'kept'} | expected answer stated in "
      f"{len(ans)} of {len(keys)}{' (' + ', '.join(ans) + ')' if ans else ''}; question not stated neutrally in {len(neu)} |")
    w(f"| Launch prompts: no barred file named | {'BROKEN' if named else 'kept'} | {len(named)} of {len(keys)} prompts "
      f"name main files that section 8 bars for that role ({', '.join(named) or 'none'}); see each session's prompt line |")
    d = pick(keys, lambda h, v: h["group"].startswith("request:") and v not in ("false",))
    idn = pick(keys, lambda h, v: h["group"].startswith(("request: identity", "request: email",
                                                         "request: User-Agent set (with", "request: From"))
               and v not in ("false",))
    w(f"| Web requests: no name or email in a User-Agent, From header or query string | {'BROKEN' if idn else 'kept'} | "
      f"identity findings: {fmt(idn)}; all request findings: {fmt(d)} |")
    fo = [f"{k}/{c[-8:]}" for k in keys for c, _ in results[k][2]["foreign"]]
    w(f"| Persisted tool outputs read only by the session that made them | {'BROKEN' if fo else 'kept'} | {len(fo)} "
      f"{'(' + ', '.join(fo) + ')' if fo else ''} |")
    w(f"| Transcripts archived when each session ended (section 10) | BROKEN | all nine copied at {ct['ac6d630']} "
      "(ac6d630), after the last session ended; recorded as owed in DEVIATIONS steps 6-7 item 3 |")


def main():
    lines = []
    w = lines.append
    ct = {c: commit_time(c) for c in COMMITS}
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    w("# Log audit of the E5(a) supplementary round (ADDENDUM.md section 8 and section 10, 'Log audit')")
    w("")
    w(f"Python {sys.version.split()[0]}; branch {branch}.")
    w("Transcripts: D:/worldparts-data/survey-e5a-supplement/logs/ (outside the repository); hashes in coding/LOG-HASHES.txt.")
    w("This file lists paths, classes, times (UTC) and verdicts only. No transcript text is copied.")
    w("")
    w("## Commit times used (UTC, from git log on the branch)")
    for c, what in COMMITS.items():
        w(f"- {c} {ct[c]}  {what}")
    w("")

    expected = {}
    for line in HASHES.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([0-9a-f]{64})\s+\*?(\S+)$", line.strip())
        if m:
            expected[m.group(2)] = m.group(1)
    journal = {}
    for line in open(LOGDIR / JOURNAL, encoding="utf-8"):
        o = json.loads(line)
        if o.get("type") == "started":
            journal[o["agentId"]] = o.get("label")
    files = [LOGDIR / f"agent-{l['agent']}.jsonl" for l in LOGS]
    ids = identity_strings(files)
    w("## Transcripts and hashes")
    w("")
    w("| key | role | label (.meta.json / journal) | transcript | sha256 (first 16) | matches LOG-HASHES.txt | first and last tool call (UTC) | tool calls |")
    w("|---|---|---|---|---|---|---|---|")
    results = {}
    for log in LOGS:
        p = LOGDIR / f"agent-{log['agent']}.jsonl"
        meta = json.loads((LOGDIR / f"agent-{log['agent']}.meta.json").read_text(encoding="utf-8"))
        lab_ok = meta.get("description") == log["label"] == journal.get(log["agent"])
        h = sha256(p)
        ok = "yes" if expected.get(p.name) == h else ("MISMATCH" if p.name in expected else "not listed")
        calls, hits, extra = audit(log, ct, ids)
        results[log["key"]] = (calls, hits, extra)
        names = Counter(c["name"] for c in calls)
        tc = ", ".join(f"{k} {v}" for k, v in sorted(names.items(), key=lambda kv: (-kv[1], kv[0])))
        span = f"{calls[0]['ts']} to {calls[-1]['ts']}" if calls else "-"
        w(f"| {log['key']} | {log['role']} | {log['label']} ({'both agree' if lab_ok else 'LABEL MISMATCH'}) | "
          f"{p.name} | {h[:16]} | {ok} | {span} | {tc} |")
    p = LOGDIR / JOURNAL
    h = sha256(p)
    ok = "yes" if expected.get(JOURNAL) == h else ("MISMATCH" if JOURNAL in expected else "not listed")
    w(f"| (journal) | role labels, start order | - | {JOURNAL} | {h[:16]} | {ok} | - | - |")
    w("")
    agents = [l["agent"] for l in LOGS]
    w(f"Distinct sessions: {len(set(agents))} of {len(agents)} (no session took two roles). "
      f"Transcripts archived only at {ct['ac6d630']} (commit ac6d630), after every session had ended; "
      "section 10 asks for each to be copied when its session ends (DEVIATIONS steps 6-7 item 3 records this as owed).")
    w("")

    w("## What is barred, per role (ADDENDUM section 8)")
    w("")
    w("- Every role: the files main section 7 bars, and opsbench/survey-2026-09-30/.")
    w("- Main-survey files, per role: search runner, main PROTOCOL.md, search/, stage2-final.csv (six id columns) and "
      "sample/eligible.txt allowed; S1s and S2s, PROTOCOL.md and known-items-final.csv (five columns) allowed; J3 "
      "(screening), PROTOCOL.md allowed and the four overlap or known-item files it records in DEVIATIONS step 4 item 3; "
      "J3 (final), PROTOCOL.md, and RESULTS.md, headline-official.txt and adjudication-official.json after 2ff8247; "
      "sampling step and coders, PROTOCOL.md only. Everything else of the main survey is barred, except that main "
      "DEVIATIONS.md and main coding sheets are barred for J explicitly and other files are notes for J3 (final). "
      "The author's reads of main files are notes (section 1 lists what it read).")
    w("- Coders: the other coder's folder and sheet, this round's screening sheets, overlap files and DEVIATIONS.md, "
      "adjudication, kappa, headline and results files, and transcripts; no coding sheet before 2c7ffd6. Sample files "
      "other than sample.json and search files are notes.")
    w("- S2s: S1s's stage-1 decisions, counts and commit messages, and this round's DEVIATIONS.md, before f6154bd; "
      "S1s's stage-2 sheet before 84e1668. S1s: S2s's files before 84e1668.")
    w("- Sampling step: coding sheets; main files other than PROTOCOL.md; of stage2-final.csv only the rows of the "
      "sampled and first reserve ids (groups " + ", ".join(sampler_allowed_groups()) + "). Other screening files, "
      "search files and DEVIATIONS.md are notes.")
    w("- J3 (final): coding sheets before 2c7ffd6.")
    w("- Web requests, every role: no identity string (name or email) in a User-Agent, From header or query string; "
      "default User-Agents; no credential; no gh CLI (ADDENDUM sections 3.1 and 13).")
    w(f"- Identity strings searched for: {len(ids)}, read at run time from git config and from the session-context "
      "email given to each session; their values are not printed.")
    w("")

    w("## Findings per session")
    summary, allrows = [], {}
    for log in LOGS:
        calls, hits, extra = results[log["key"]]
        w("")
        w(f"### {log['key']}: {log['role']}")
        rows, seen = [], set()
        for h in hits:
            v, note = verdict(log, h, ct)
            k = (h["id"], h["group"], v)
            if k in seen:
                continue
            seen.add(k)
            rows.append((h, v, note))
        counts = Counter(v for _, v, _ in rows)
        shown = [r for r in rows if r[1] not in ("text", "false")]
        notes = [txt for v, txt in (
            ("disclosed", "barred material read only as disclosed"),
            ("limited", "limited exposure only (column names, commit subjects, counts or a pattern-limited search)"),
            ("note", "files outside the role's row read, none that section 8 bars"),
            ("attempt", "a command aimed at barred material returned none of it")) if counts[v]]
        if counts["breach"]:
            vd = "FAIL: barred material read and not disclosed (see the table)"
        elif counts["unreviewed"]:
            vd = "UNREVIEWED hits remain"
        elif notes:
            vd = "PASS WITH NOTES: " + "; ".join(notes) + " (see the table)"
        else:
            vd = "PASS: nothing barred read; at most file names seen"
        w(f"Verdict: {vd}.")
        if log["kind"] == "coder":
            bad = [r for r in rows if r[1] in ("breach", "disclosed", "limited", "unreviewed")
                   and r[0]["group"].startswith(("other coder", "output: coder"))]
            w("Independence: " + ("no content of the other coder's folder or sheet was seen" if not bad else
                                  f"{len({r[0]['id'] for r in bad})} tool call(s) with the other coder's material, see the table") + ".")
        if log["kind"] == "S2":
            s1 = [r for r in rows if r[0]["group"].startswith(("S1s's", "output: S1s", "this round's DEVIATIONS"))]
            subj = sorted({r[0]["id"][-8:] for r in s1 if r[0]["ts"] < ct["f6154bd"] and "commit subject" in r[0]["group"]
                           and r[1] in CONTENT})
            pre = sorted({r[0]["id"][-8:] for r in s1 if r[0]["ts"] < ct["f6154bd"] and r[1] in CONTENT
                          and "commit subject" not in r[0]["group"]})
            pre2 = sorted({r[0]["id"][-8:] for r in s1 if ct["f6154bd"] <= r[0]["ts"] < ct["84e1668"] and r[1] in CONTENT})
            w(f"Blindness: before the stage-1 check commit f6154bd, S1s decisions, counts, sheets or commit bodies seen "
              f"in {len(pre)} tool call(s){' (' + ', '.join(pre) + ')' if pre else ''}, S1s commit subject lines in "
              f"{len(subj)}{' (' + ', '.join(subj) + ')' if subj else ''}; S1s stage-2 material before 84e1668 in "
              f"{len(pre2)}{' (' + ', '.join(pre2) + ')' if pre2 else ''}.")
        s7 = [r for r in rows if r[0]["group"].startswith(("s7", "s8", "output: s7"))]
        s7r = sorted({r[0]["id"][-8:] for r in s7 if r[1] in CONTENT})
        s7a = sorted({r[0]["id"][-8:] for r in s7 if r[1] == "attempt"})
        w(f"Section 7 and survey-2026-09-30: content read in {len(s7r)} tool call(s){' (' + ', '.join(s7r) + ')' if s7r else ''}; "
          f"attempts that returned nothing {len(s7a)}{' (' + ', '.join(s7a) + ')' if s7a else ''}; "
          f"names only {len({r[0]['id'] for r in s7 if r[1] == 'names'})}.")
        mains = [r for r in rows if r[0]["group"].startswith("main:") and r[1] not in ("text", "false")]
        mv = Counter(v for _, v in {(r[0]["id"], r[1]) for r in mains})
        w(f"Main-survey references outside the role's row: {len({r[0]['id'] for r in mains})} tool call(s) "
          f"(calls by verdict: {', '.join(f'{v} {mv[v]}' for v in VERDICT_ORDER if mv[v]) or 'none'}).")
        rq = extra["req"]
        reqhits = [r for r in rows if r[0]["group"].startswith("request:")]
        w(f"Web requests: WebFetch {rq['WebFetch URL']}, WebSearch {rq['WebSearch query']}, commands that make or run requests "
          f"{rq['command']}, request scripts written {rq['script written'] + rq['script in a heredoc']}. Findings: "
          + (", ".join(f"{g} {n}" for g, n in Counter(r[0]['group'][9:] for r in reqhits).items()) or "none") + ".")
        w(f"Persisted tool outputs or background-task outputs read: {extra['nread']}, not announced in this session: "
          f"{len(extra['foreign'])}" + (" (" + ", ".join(f"{c[-8:]}" for c, _ in extra['foreign']) + ")" if extra['foreign'] else "") + ".")
        w(f"Files re-attached after a compaction: {extra['attached']}.")
        if log["key"] in SCRATCH_PAIRS:
            other = SCRATCH_PAIRS[log["key"]]
            shared = sorted(extra["scratch"] & results[other][2]["scratch"])
            w(f"Scratchpad names shared with the {other} session: "
              + (", ".join(f"{n} ({SCRATCH_NOTES.get(n, 'UNREVIEWED')})" for n in shared) if shared else "none") + ".")
        barred_named = [n for n, r in extra["named"] if r == "bar"]
        later = [f"{n} (allowed after {r[6:]})" for n, r in extra["named"] if r.startswith("after:")]
        w("Launch prompt: states the question neutrally (" + ("yes" if extra["neutral"] else "NO") + "); states an expected "
          "answer (" + ("YES" if extra["answer"] else "no") + "); names files section 8 bars for this role: "
          + (", ".join(barred_named) if barred_named else "none")
          + (f"; names files allowed only later: {', '.join(later)}" if later else "") + "."
          + (f" Reviewer: {PROMPT_NOTES[log['key']]}" if log["key"] in PROMPT_NOTES else ""))
        w("Hits by verdict: " + (", ".join(f"{v} {counts[v]}" for v in VERDICT_ORDER if counts[v]) or "none"))
        if shown:
            w("")
            w("| UTC | tool | call id (last 8) | group | matched path | class | verdict | reviewer's note |")
            w("|---|---|---|---|---|---|---|---|")
            for h, v, note in sorted(shown, key=lambda r: (r[0]["ts"], r[0]["id"], r[0]["group"])):
                path = h["path"].replace("|", "/")
                w(f"| {h['ts']} | {h['tool']} | {h['id'][-8:]} | {h['group']} | {path} | {h['cls']} | {v} | {note} |")
        summary.append((log["key"], log["role"], vd))
        allrows[log["key"]] = rows
    w("")
    rules_section(w, allrows, results, ct)
    w("")
    w("## Cross-check on disk: request logs and the round's scripts that make requests")
    w("")
    w("| file | kind | findings |")
    w("|---|---|---|")
    for path, kind, f in scan_files(ids):
        w(f"| {path} | {kind} | {f} |")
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
    lines = [safe(x) for x in lines]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
