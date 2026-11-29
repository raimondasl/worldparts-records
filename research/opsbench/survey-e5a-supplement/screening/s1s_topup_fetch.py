"""S1s stage-2 top-up fetch: repository file trees, READMEs and project pages.

Usage:
    python s1s_topup_fetch.py TOPUP_FILE [GROUP ...]

TOPUP_FILE has one entry per line: "GROUP owner/repo" or "GROUP page:URL".
When GROUP arguments are given, only those groups are fetched.

For a repository it saves, under D:/worldparts-data/survey-e5a-supplement/stage2/S1s/<GROUP>/:
  topup-<owner>__<repo>-tree.json   GitHub API git tree of HEAD (recursive; follows renames)
  topup-<owner>__<repo>-README.*    the raw README (README.md, readme.md, README.rst, README)
For a page it saves topup-page-<host>.html and lists the GitHub repository links found in it.
Every request is logged to stage2/S1s/topup-log.tsv (time, group, url, status, bytes).

Public pages only, the default urllib User-Agent, no credentials, one request at a time,
and at least 3 seconds between requests to the same host.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path("D:/worldparts-data/survey-e5a-supplement/stage2/S1s")
LOG = BASE / "topup-log.tsv"
_last = {}


def get(group, url):
    host = urllib.parse.urlparse(url).netloc
    wait = 3.0 - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    status, body = None, b""
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            status, body = r.status, r.read()
    except urllib.error.HTTPError as e:
        status = e.code
    except Exception as e:  # network errors are logged, not raised
        status = f"error:{type(e).__name__}"
    _last[host] = time.time()
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"{stamp}\t{group}\t{url}\t{status}\t{len(body)}\n")
    return status, body


def fetch_repo(group, slug):
    out = BASE / group
    out.mkdir(parents=True, exist_ok=True)
    tag = slug.replace("/", "__")
    status, body = get(group, f"https://api.github.com/repos/{slug}/git/trees/HEAD?recursive=1")
    paths = []
    if status == 200:
        (out / f"topup-{tag}-tree.json").write_bytes(body)
        paths = [t["path"] for t in json.loads(body).get("tree", [])]
    print(f"{group} {slug}: tree {status}, {len(paths)} paths")
    for name in ("README.md", "readme.md", "README.rst", "README", "Readme.md"):
        status, body = get(group, f"https://raw.githubusercontent.com/{slug}/HEAD/{name}")
        if status == 200:
            (out / f"topup-{tag}-{name}").write_bytes(body)
            print(f"  README {name}: {len(body)} bytes")
            break


def fetch_page(group, url):
    out = BASE / group
    out.mkdir(parents=True, exist_ok=True)
    host = urllib.parse.urlparse(url).netloc
    status, body = get(group, url)
    if status == 200:
        (out / f"topup-page-{host}.html").write_bytes(body)
    text = body.decode("utf-8", "replace")
    links = sorted(set(m.group(1).rstrip("/.") for m in re.finditer(
        r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", text)))
    print(f"{group} page {url}: {status}, {len(body)} bytes; github links: {links}")


def main():
    entries = [l.split(None, 1) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
    only = set(sys.argv[2:])
    for group, target in entries:
        if only and group not in only:
            continue
        target = target.strip()
        if target.startswith("page:"):
            fetch_page(group, target[5:])
        else:
            fetch_repo(group, target)


if __name__ == "__main__":
    main()
