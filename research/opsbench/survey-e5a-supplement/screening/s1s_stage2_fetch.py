"""Stage-2 fetches for screener S1s (ADDENDUM.md sections 6 and 13). Reading, not searching: no record is added.

For every group S1s included or marked unsure at stage 1 (screening/stage1-S1s.csv), this script fetches
the public material S1s reads at stage 2:
- the paper's full text: arXiv HTML (arxiv.org/html/<id>), or the arXiv PDF when there is no HTML;
  for groups with only a DOI or a Semantic Scholar id, the Semantic Scholar API record first (to find an
  arXiv id or an open-access PDF), then that text;
- for each code repository the records or the paper's text point to (at most three per group): the
  README from raw.githubusercontent.com and the repository's front page on github.com (for the file list);
  READMEs already fetched at step 2 (readmes/) are reused;
- for GitHub-only groups whose README links an arXiv paper, that paper (rule (k)).

Requests are unauthenticated, use urllib's default User-Agent, carry no identifying detail, and wait at
least 3 seconds between calls to the same host. Anonymous GitHub pages are not fetched (they serve a bot
check); their links are only recorded. Raw files go to D:/worldparts-data/survey-e5a-supplement/stage2/S1s/
<group>/, with one line per call in stage2/S1s/fetch-log.tsv. Re-running skips groups already done.
Only stdlib. Run: uv run --no-project --python 3.12 python s1s_stage2_fetch.py
"""
import collections
import csv
import sys
import datetime as dt
import json
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
OUT = DATA / "stage2" / "S1s"
LOG = OUT / "fetch-log.tsv"
READMES = DATA / "readmes"
README_NAMES = ["README.md", "readme.md", "Readme.md", "README.rst", "README"]
GH_RE = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.I)
ARXIV_RE = re.compile(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", re.I)
ANON_RE = re.compile(r"https?://anonymous\.4open\.science/[^\s\"'<>)\]]+", re.I)
GH_SKIP_OWNERS = {"features", "orgs", "topics", "sponsors", "marketplace", "about", "login", "collections",
                  "settings", "site", "apps", "pricing", "enterprise", "github"}
GH_SKIP_REPOS = {("arxiv", "html_feedback"), ("brucemiller", "latexml")}  # arXiv HTML page furniture
# Papers of list or web records that carry no arXiv id or DOI, named by S1s from the entry and checked
# against the fetched title.
MANUAL_ARXIV = {"E4434": "2401.08743", "E4725": "2305.13062", "E5984": "2502.14678", "E5996": "2412.08972"}
_last = collections.defaultdict(float)


def log(group, url, status, nbytes, note=""):
    t = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"{t}\t{group}\t{url}\t{status}\t{nbytes}\t{note}\n")


def get(group, url, max_retries=4):
    host = urllib.parse.urlsplit(url).hostname or ""
    retries, notes = 0, []
    while True:
        gap = time.monotonic() - _last[host]
        if gap < 3.0:
            time.sleep(3.0 - gap)
        _last[host] = time.monotonic()
        try:
            with urllib.request.urlopen(urllib.request.Request(url), timeout=90) as r:
                body = r.read()
                log(group, url, r.status, len(body), "; ".join(notes))
                return r.status, body, r.geturl()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or retries >= max_retries:
                log(group, url, e.code, 0, "; ".join(notes))
                return e.code, b"", url
            err = f"HTTP {e.code}"
        except Exception as e:  # noqa: BLE001
            if retries >= max_retries:
                log(group, url, "unreachable", 0, (repr(e)[:80] + " " + "; ".join(notes)).strip())
                return "unreachable", b"", url
            err = repr(e)[:60]
        wait = min(10 * 2 ** retries, 120)
        notes.append(f"retry {retries + 1} after {err}, waited {wait}s")
        retries += 1
        time.sleep(wait)


def save(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return str(path)


def fetch_arxiv(group, aid, gdir, man, tag="paper"):
    st, body, _ = get(group, f"https://arxiv.org/html/{aid}")
    if st == 200 and b"ltx_document" in body:
        man[tag] = {"arxiv": aid, "kind": "html", "url": f"https://arxiv.org/html/{aid}",
                    "file": save(gdir / f"{tag}-{aid}.html", body)}
        return
    st2, body2, _ = get(group, f"https://arxiv.org/pdf/{aid}")
    if st2 == 200 and body2[:5] == b"%PDF-":
        man[tag] = {"arxiv": aid, "kind": "pdf", "url": f"https://arxiv.org/pdf/{aid}",
                    "file": save(gdir / f"{tag}-{aid}.pdf", body2), "html_status": st}
    else:
        man[tag] = {"arxiv": aid, "kind": "none", "html_status": st, "pdf_status": st2}


def gh_key(owner, repo):
    repo = re.sub(r"\.git$", "", repo, flags=re.I).rstrip(".")
    return owner, repo


def repo_candidates(texts):
    """Ordered unique (owner, repo) pairs from a list of texts."""
    out = []
    for t in texts:
        for m in GH_RE.finditer(t or ""):
            o, r = gh_key(m.group(1), m.group(2))
            if o.lower() in GH_SKIP_OWNERS or not r or (o.lower(), r.lower()) in GH_SKIP_REPOS:
                continue
            k = (o, r)
            if k[0].lower() + "/" + k[1].lower() not in {a.lower() + "/" + b.lower() for a, b in out}:
                out.append(k)
    return out


def paper_text_for_links(man):
    p = man.get("paper")
    if not p or p.get("kind") != "html":
        return ""
    raw = pathlib.Path(p["file"]).read_text(encoding="utf-8", errors="replace")
    return re.sub(r"<[^>]+>", " ", raw)


def pick_paper_repos(text, abstract):
    """First-party code links: those in the abstract, or near a code-availability phrase, else the first."""
    cands = repo_candidates([abstract]) if abstract else []
    for m in GH_RE.finditer(text):
        ctx = text[max(0, m.start() - 250): m.end() + 50].lower()
        if any(w in ctx for w in ("code", "available", "release", "github", "open-source", "open source",
                                  "data and", "benchmark", "dataset", "repository", "project page")):
            for k in repo_candidates([m.group(0)]):
                if k[0].lower() + "/" + k[1].lower() not in {a.lower() + "/" + b.lower() for a, b in cands}:
                    cands.append(k)
        if len(cands) >= 3:
            break
    if not cands:
        cands = repo_candidates([text])[:1]
    return cands[:3]


def fetch_repo(group, owner, repo, gdir, man):
    key = f"{owner}/{repo}"
    entry = {"repo": key}
    local = [p for p in READMES.glob(f"{owner}__{repo}.*") if not p.name.endswith(".none.txt")]
    if local:
        entry["readme"] = str(local[0])
        entry["readme_source"] = "step-2 lookup"
    else:
        for name in README_NAMES:
            st, body, _ = get(group, f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{name}")
            if st == 200 and body:
                entry["readme"] = save(gdir / f"repo-{owner}__{repo}-{name}", body)
                entry["readme_source"] = f"raw HEAD {name}"
                break
            if st == 404:
                continue
            entry["readme_status"] = st
            break
    st, body, final = get(group, f"https://github.com/{owner}/{repo}")
    entry["page_status"] = st
    if st == 200:
        entry["page"] = save(gdir / f"repo-{owner}__{repo}-page.html", body)
        entry["page_final_url"] = final
    man.setdefault("repos", []).append(entry)
    return entry


def s2_lookup(group, ident, gdir, man):
    fields = "title,externalIds,openAccessPdf,publicationDate,url,abstract,year,venue"
    st, body, _ = get(group, f"https://api.semanticscholar.org/graph/v1/paper/{urllib.parse.quote(ident, safe=':/')}?fields={fields}")
    man["s2_status"] = st
    if st == 200:
        save(gdir / "s2.json", body)
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            return None
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(HERE / "stage1-S1s.csv", encoding="utf-8")))
    groups = [r["dedup_group"] for r in rows if r["decision"] in ("include", "unsure")]
    if len(sys.argv) > 1:  # optional: only these groups
        groups = [g for g in groups if g in set(sys.argv[1:])]
    recs = collections.defaultdict(list)
    for line in (DATA / "records-full.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        recs[r["dedup_group"]].append(r)
    for i, g in enumerate(groups):
        gdir = OUT / g
        mpath = gdir / "manifest.json"
        if mpath.exists():
            continue
        gdir.mkdir(parents=True, exist_ok=True)
        rs = recs[g]
        man = {"group": g, "started": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        aids = sorted({r["arxiv_id"] for r in rs if r.get("arxiv_id")})
        dois = sorted({r["doi"] for r in rs if r.get("doi") and not r["doi"].lower().startswith("10.48550/")})
        texts = [r.get("repo_url") or "" for r in rs] + [r.get("url") or "" for r in rs]
        texts += [json.dumps(r.get("other_links") or "") for r in rs] + [r.get("entry_text") or "" for r in rs]
        abstract = " ".join(r.get("abstract") or "" for r in rs)
        man["anonymous_links"] = sorted(set(ANON_RE.findall(" ".join(texts) + " " + abstract)))
        if not aids and g in MANUAL_ARXIV:
            aids = [MANUAL_ARXIV[g]]
            man["arxiv_from"] = "S1s, from the entry (checked against the fetched title)"
        if not aids and (dois or any(r["source"] == "semanticscholar" for r in rs)):
            ident = f"DOI:{dois[0]}" if dois else None
            if not ident:
                m = re.search(r"semanticscholar\.org/paper/([0-9a-f]{40})", " ".join(r.get("url") or "" for r in rs))
                ident = m.group(1) if m else None
            data = s2_lookup(g, ident, gdir, man) if ident else None
            if data and not (data.get("externalIds") or {}).get("ArXiv") and data.get("title"):
                # the same paper's arXiv version, if Semantic Scholar holds it as a separate entry
                q = urllib.parse.quote(data["title"])
                st, body, _ = get(g, f"https://api.semanticscholar.org/graph/v1/paper/search/match?query={q}&fields=title,externalIds")
                if st == 200:
                    save(gdir / "s2-match.json", body)
                    try:
                        hit = (json.loads(body).get("data") or [None])[0]
                    except json.JSONDecodeError:
                        hit = None
                    norm = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())
                    if hit and norm(hit.get("title")) == norm(data["title"]) and (hit.get("externalIds") or {}).get("ArXiv"):
                        data["externalIds"]["ArXiv"] = hit["externalIds"]["ArXiv"]
                        man["arxiv_from_match"] = True
            if data and not (data.get("externalIds") or {}).get("ArXiv") and data.get("title"):
                # last resort: the arXiv API, by exact title phrase; accepted only on an exact title match
                words = re.sub(r"[^A-Za-z0-9 ]", " ", data["title"]).split()
                q = urllib.parse.quote('ti:"' + " ".join(words) + '"')
                st, body, _ = get(g, f"http://export.arxiv.org/api/query?search_query={q}&max_results=5")
                if st == 200:
                    save(gdir / "arxiv-title.xml", body)
                    norm = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())
                    txt = body.decode("utf-8", errors="replace")
                    for ent in re.findall(r"<entry>(.*?)</entry>", txt, re.S):
                        tt = re.search(r"<title>(.*?)</title>", ent, re.S)
                        ii = re.search(r"<id>https?://arxiv\.org/abs/(\d{4}\.\d{4,5})", ent)
                        if tt and ii and norm(tt.group(1)) == norm(data["title"]):
                            data.setdefault("externalIds", {})["ArXiv"] = ii.group(1)
                            man["arxiv_from_title_api"] = True
                            break
            if data:
                ax = (data.get("externalIds") or {}).get("ArXiv")
                if ax:
                    aids = [ax]
                    man["arxiv_from"] = ("arXiv API title match" if man.get("arxiv_from_title_api") else
                                         "Semantic Scholar externalIds" + (" (title match)" if man.get("arxiv_from_match") else ""))
                elif (data.get("openAccessPdf") or {}).get("url"):
                    u = data["openAccessPdf"]["url"]
                    st, body, _ = get(g, u)
                    if st == 200 and body[:5] == b"%PDF-":
                        man["paper"] = {"kind": "pdf", "url": u, "file": save(gdir / "paper-oa.pdf", body)}
                    elif st == 200:
                        man["paper"] = {"kind": "html-oa", "url": u, "file": save(gdir / "paper-oa.html", body)}
                    else:
                        man["paper"] = {"kind": "none", "url": u, "status": st}
        if aids:
            fetch_arxiv(g, aids[0], gdir, man)
            man["arxiv_all"] = aids
        # repositories: from the records first, then from the paper text
        repos = repo_candidates(texts)
        if man.get("paper", {}).get("kind") == "html":
            for k in pick_paper_repos(paper_text_for_links(man), abstract):
                if k[0].lower() + "/" + k[1].lower() not in {a.lower() + "/" + b.lower() for a, b in repos}:
                    repos.append(k)
        man["repo_candidates"] = [f"{o}/{r}" for o, r in repos]
        for o, r in repos[:3]:
            fetch_repo(g, o, r, gdir, man)
        # rule (k): a GitHub-only group whose README links its arXiv paper
        if not man.get("paper") and man.get("repos"):
            rd = man["repos"][0].get("readme")
            if rd:
                txt = pathlib.Path(rd).read_text(encoding="utf-8", errors="replace")
                m = ARXIV_RE.search(txt)
                if m:
                    man["readme_arxiv"] = m.group(1)
                    fetch_arxiv(g, m.group(1), gdir, man)
        man["finished"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        mpath.write_text(json.dumps(man, indent=1), encoding="utf-8")
        print(f"{i + 1}/{len(groups)} {g} paper={man.get('paper', {}).get('kind')} repos={len(man.get('repos', []))}",
              flush=True)


if __name__ == "__main__":
    main()
