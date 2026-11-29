"""README lookup for stage 1 (ADDENDUM.md sections 3.8 and 6). Lookups, not searches: they add no record.

For every deduplication group left after the record-level overlap step (groups-after-overlap.json)
that is GitHub-only (no arXiv id, no DOI, no arXiv or Semantic Scholar record, but a repository),
the README is fetched from raw.githubusercontent.com at HEAD, unauthenticated, with urllib's default
User-Agent and at least 3 seconds between calls. File names tried, in order:
README.md, readme.md, Readme.md, README.rst, README. The full file is saved to
D:/worldparts-data/survey-e5a-supplement/readmes/<owner>__<repo>.<ext>; a repository with none of
these files gets <owner>__<repo>.none.txt holding the last status. One line per call goes to LOG.md.
The stage-1 view (first 100 lines, badges, images and HTML tags removed) is made from these files
at screening. Descriptions of list-only repositories are not fetched here (the REST API allows 60
unauthenticated calls an hour); the screener has the list entry's text instead, and GitHub search
records carry their description in records-full.jsonl.
Only stdlib.
"""
import collections
import datetime as dt
import json
import pathlib
import re
import time
import urllib.error
import urllib.request

DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
OUT = DATA / "readmes"
HERE = pathlib.Path(__file__).resolve().parent
LOG = HERE / "LOG.md"
NAMES = ["README.md", "readme.md", "Readme.md", "README.rst", "README"]
GH_REPO_RE = re.compile(r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.I)
_last = [0.0]


def log(sent, status, n, note):
    t = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"| github README (lookup, not a search) | lookup | `{sent}` | {t} | {status} | {n} | {note} |\n")


def get(url):
    gap = time.monotonic() - _last[0]
    if gap < 3.0:
        time.sleep(3.0 - gap)
    retries, notes = 0, []
    while True:
        _last[0] = time.monotonic()
        try:
            with urllib.request.urlopen(urllib.request.Request(url), timeout=60) as r:
                return r.status, r.read(), notes
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or retries >= 10:
                return e.code, b"", notes
            err = f"HTTP {e.code}"
        except Exception as e:  # noqa
            if retries >= 10:
                return f"unreachable: {repr(e)[:80]}", b"", notes
            err = repr(e)[:80]
        wait = min(5 * 2 ** retries, 120)
        notes.append(f"retry {retries + 1} after {err}, backoff {wait}s")
        retries += 1
        time.sleep(wait)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    left = set(json.loads((DATA / "groups-after-overlap.json").read_text(encoding="utf-8")))
    recs = [json.loads(l) for l in (DATA / "records-full.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = collections.defaultdict(list)
    for r in recs:
        if r["dedup_group"] in left:
            groups[r["dedup_group"]].append(r)
    repos = {}
    for g, rs in sorted(groups.items()):
        if any(r["arxiv_id"] or r["doi"] or r["source"] in ("arxiv", "semanticscholar") for r in rs):
            continue
        for r in sorted(rs, key=lambda r: r["record_id"]):
            m = GH_REPO_RE.match(r.get("repo_url") or "")
            if m:
                repos.setdefault(f"{m.group(1)}/{re.sub(r'[.]git$', '', m.group(2), flags=re.I)}".lower(),
                                 (m.group(1), re.sub(r"[.]git$", "", m.group(2), flags=re.I), g))
                break
    print("GitHub-only groups with a repository:", len(repos))
    found = 0
    for key, (owner, repo, g) in sorted(repos.items()):
        stem = f"{owner}__{repo}".lower()
        if list(OUT.glob(stem + ".*")):
            continue  # already fetched (re-run after an interruption)
        last = None
        for name in NAMES:
            url = f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{name}"
            status, body, notes = get(url)
            last = status
            if status == 200:
                ext = "rst" if name.lower().endswith(".rst") else ("md" if name.lower().endswith(".md") else "txt")
                fn = OUT / f"{stem}.{ext}"
                fn.write_bytes(body)
                log(url, status, len(body.decode("utf-8", "replace").splitlines()),
                    f"group {g}; README lines; {'; '.join(notes) or 'retries=0'}; saved=readmes/{fn.name}")
                found += 1
                break
            log(url, status, 0, f"group {g}; {'; '.join(notes) or 'retries=0'}")
        else:
            (OUT / f"{stem}.none.txt").write_text(f"(no README found under {', '.join(NAMES)}; last status {last})\n",
                                                  encoding="utf-8")
    print("READMEs found:", found)


if __name__ == "__main__":
    main()
