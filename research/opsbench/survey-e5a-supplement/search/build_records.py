"""Build search/records.csv from this round's raw responses (ADDENDUM.md sections 3.6 and 3.8).

Step 1: parse every raw response into per-source records:
        arXiv (QA*), Semantic Scholar (QS*), GitHub (QG*), web (QW*), and list entries (L1-L5).
        One record per item per source; query_ids lists every query of that source that
        returned it. One record per list entry (query_ids = L<n>#<entry number>).
Step 2: metadata lookup (arXiv API id_list, at most 100 ids per call) for arXiv ids met in
        Semantic Scholar, web or list records but not returned by the arXiv queries, to get
        the first-version date, first author and abstract. Lookups add no records and are
        logged in LOG.md as lookups.
Step 3: deduplicate within this round, in this order: arXiv id, DOI, normalised title
        (at least 20 characters), repository (only records with neither an arXiv id nor a DOI).

Outputs: search/records.csv, and D:/worldparts-data/survey-e5a-supplement/records-full.jsonl
(the same records with abstracts / descriptions / categories, for the screening sheets).

Readings of the addendum's wording that this script implements (recorded in LOG.md too):
  - arXiv ids are read from the arxiv_id field, from arXiv URLs (abs, pdf, html, including
    ar5iv), from arXiv DOIs, and, as in the main search's build_records.py, from arXiv-mirror
    URLs that carry the id (alphaxiv, papers.cool, huggingface.co/papers, emergentmind);
  - list entries: fenced code blocks are not entries; a continuation line is a non-blank line
    after an item that is not itself an item, heading, table row or fence; "headings" are
    ATX (#) headings and HTML <h1>-<h6> lines;
  - a list entry's arXiv id and DOI are read from its primary link only; its repo_url is its
    first github.com/<owner>/<repo> link (other than the list's own repository);
  - "entry text with the links removed" keeps the visible link text and drops URLs, images
    and HTML tags;
  - titles of GitHub search records (owner/repo) and web titles that are bare site names are
    not used as title keys (main search practice).
Only stdlib; parses text and counts.
"""
import csv
import datetime as dt
import glob
import html
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

RAW = pathlib.Path("D:/worldparts-data/survey-e5a-supplement/raw")
OUT_FULL = pathlib.Path("D:/worldparts-data/survey-e5a-supplement/records-full.jsonl")
HERE = pathlib.Path(__file__).resolve().parent
LOG = HERE / "LOG.md"
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom",
      "os": "http://a9.com/-/spec/opensearch/1.1/"}
WINDOW = ("2023-01-01", "2026-09-30")
NO_LOOKUP = False

ARX_RE = re.compile(r"(?:arxiv\.org/(?:abs|pdf|html|format)/|papers\.cool/arxiv/|huggingface\.co/papers/|"
                    r"emergentmind\.com/papers/|alphaxiv\.org/(?:overview|abs|pdf)/|"
                    r"arxiv-vanity\.com/papers/)(\d{4}\.\d{4,5})", re.I)
ARX_DOI_RE = re.compile(r"^10\.48550/arxiv\.(\d{4}\.\d{4,5})", re.I)
SITE_ONLY = re.compile(r"^(www\.)?[a-z0-9.-]+\.[a-z]{2,}$", re.I)
GH_REPO_RE = re.compile(r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.I)
GH_RESERVED = {"orgs", "topics", "search", "features", "marketplace", "sponsors", "settings", "about",
               "collections", "explore", "login", "join", "notifications", "pulls", "issues", "apps", "site"}

LISTS = {  # id -> repository as named in ADDENDUM 3.6 (renames are read from the raw repo JSON)
    "L1": "MLGroupJLU/LLM-eval-survey",
    "L2": "onejune2018/Awesome-LLM-Eval",
    "L3": "zhangxjohn/LLM-Agent-Benchmark-List",
    "L4": "TsinghuaC3I/Awesome-RL-for-LRMs",
    "L5": "lyy1994/awesome-data-contamination",
}
META_WORDS = ("contributor", "acknowledg", "citation", "cite", "license", "star history", "contents")
VENUE_HOSTS = ("openreview.net", "aclanthology.org", "proceedings.neurips.cc", "proceedings.mlr.press",
               "openaccess.thecvf.com", "dl.acm.org", "ieeexplore.ieee.org", "link.springer.com", "aaai.org")
IMG_HOSTS = ("img.shields.io", "badge.fury.io")
IMG_EXT = (".png", ".svg", ".jpg", ".jpeg", ".gif")


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def strip_v(aid):
    return re.sub(r"v\d+$", "", aid or "")


def arxiv_from_url(u):
    m = ARX_RE.search(u or "")
    return m.group(1) if m else ""


def doi_parts(doi):
    """Return (arxiv_id, doi) from a DOI string: an arXiv DOI gives an arXiv id (ADDENDUM 3.8)."""
    doi = (doi or "").strip().lower()
    m = ARX_DOI_RE.match(doi)
    return (m.group(1) if m else "", doi)


def gh_repo(u):
    m = GH_REPO_RE.match(u or "")
    if not m:
        return ""
    owner, repo = m.group(1), m.group(2)
    if owner.lower() in GH_RESERVED:
        return ""
    repo = re.sub(r"\.git$", "", repo, flags=re.I)
    if not repo:
        return ""
    return f"github.com/{owner.lower()}/{repo.lower()}"


def host_of(u):
    try:
        return (urllib.parse.urlsplit(u).hostname or "").lower()
    except ValueError:
        return ""


def host_is(h, base):
    return h == base or h.endswith("." + base)


def log(source, qid, sent, status, n, note=""):
    t = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sent = sent.replace("|", "\\|")
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"| {source} | {qid} | `{sent}` | {t} | {status} | {n} | {note} |\n")


def parse_arxiv_entry(e):
    aid = strip_v(e.find("a:id", NS).text.rsplit("/abs/", 1)[1])
    title = " ".join(e.find("a:title", NS).text.split())
    authors = e.findall("a:author/a:name", NS)
    doi = e.find("arxiv:doi", NS)
    comment = e.find("arxiv:comment", NS)
    cats = [c.get("term") for c in e.findall("a:category", NS)]
    return {"arxiv_id": aid, "title": title,
            "first_author": authors[0].text.strip() if authors else "",
            "first_version_date": e.find("a:published", NS).text[:10],
            "doi": (doi.text.strip().lower() if doi is not None else ""),
            "abstract": " ".join(e.find("a:summary", NS).text.split()),
            "comment": " ".join(comment.text.split()) if comment is not None else "",
            "categories": cats}


# ---------------------------------------------------------------- list parsing (ADDENDUM 3.6)
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
ATX_RE = re.compile(r"^\s{0,3}#{1,6}(?:\s+(.*?))?\s*#*\s*$")
HTML_H_RE = re.compile(r"<h[1-6][^>]*>(.*?)(?:</h[1-6]>|$)", re.I)
FENCE_RE = re.compile(r"^\s*(```|~~~)")
SEP_RE = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)*\|?\s*$")
MD_IMG_RE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
MD_LINK_RE = re.compile(r"(?<!!)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HREF_RE = re.compile(r"href\s*=\s*[\"']([^\"']+)[\"']", re.I)
IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.I)
BARE_RE = re.compile(r"(?<![\"'=])\bhttps?://[^\s)<>\]\"'|]+", re.I)
TAG_RE = re.compile(r"<[^>]+>")


def heading_text(line):
    m = ATX_RE.match(line)
    if m and line.lstrip().startswith("#"):
        return TAG_RE.sub("", m.group(1) or "")
    m = HTML_H_RE.search(line)
    if m:
        return TAG_RE.sub("", m.group(1))
    return None


def is_image_link(u):
    h = host_of(u)
    if any(host_is(h, x) for x in IMG_HOSTS):
        return True
    path = urllib.parse.urlsplit(u).path.lower() if u.startswith("http") else u.lower()
    return path.endswith(IMG_EXT)


def own_repo_link(u, own):
    """A link into the list's own repository (github.com/<own>/..., raw/user-content of it)."""
    own = own.lower()
    ul = u.lower()
    for pre in ("https://github.com/", "http://github.com/", "https://www.github.com/",
                "https://raw.githubusercontent.com/", "http://raw.githubusercontent.com/"):
        if ul.startswith(pre):
            rest = ul[len(pre):].split("#")[0].split("?")[0].rstrip("/")
            rest = re.sub(r"\.git$", "", rest)
            if rest == own or rest.startswith(own + "/"):
                return True
    return False


def entry_links(text, own):
    """Links of an entry, in order of appearance, as (url, link_text); images, badges,
    own-repository links and in-page anchors removed."""
    found = []  # (pos, url, text)
    masked = text
    # Markdown images: removed first (their URLs are never links of the entry)
    for m in MD_IMG_RE.finditer(text):
        masked = masked[:m.start()] + " " * (m.end() - m.start()) + masked[m.end():]
    # Markdown links (the text may hold an image, as in [![badge](img)](url))
    for m in MD_LINK_RE.finditer(text):
        found.append((m.start(), m.group(2), m.group(1)))
        masked = masked[:m.start()] + " " * (m.end() - m.start()) + masked[m.end():]
    # <img> tags: masked
    for m in IMG_TAG_RE.finditer(masked):
        masked = masked[:m.start()] + " " * (m.end() - m.start()) + masked[m.end():]
    # HTML href
    for m in HREF_RE.finditer(masked):
        # link text: up to the closing </a>
        after = masked[m.end():]
        close = re.search(r">(.*?)</a>", after, re.S | re.I)
        found.append((m.start(), m.group(1), TAG_RE.sub("", close.group(1)) if close else ""))
        masked = masked[:m.start()] + " " * (m.end() - m.start()) + masked[m.end():]
    # bare URLs
    for m in BARE_RE.finditer(masked):
        found.append((m.start(), m.group(0).rstrip(".,;:"), ""))
    found.sort(key=lambda x: x[0])
    out = []
    for _, u, t in found:
        u = html.unescape(u.strip())
        if not re.match(r"^https?://", u, re.I):
            continue  # relative links and in-page anchors
        if is_image_link(u) or own_repo_link(u, own):
            continue
        # link text without nested image markup
        t = MD_IMG_RE.sub(" ", t)
        t = IMG_TAG_RE.sub(" ", t)
        t = " ".join(TAG_RE.sub(" ", t).replace("**", "").replace("__", "").split())
        out.append((u, t))
    return out


def primary_link(links):
    def rank(u):
        h = host_of(u)
        if host_is(h, "arxiv.org"):
            return 1
        if host_is(h, "doi.org"):
            return 2
        if any(host_is(h, v) for v in VENUE_HOSTS):
            return 3
        if gh_repo(u):
            return 4
        if host_is(h, "huggingface.co"):
            return 5
        return 6
    best = None
    for i, (u, t) in enumerate(links):
        r = rank(u)
        if best is None or r < best[0]:
            best = (r, i)
    return best[1] if best else None


def entry_plain_text(text):
    t = MD_IMG_RE.sub(" ", text)
    t = IMG_TAG_RE.sub(" ", t)
    t = MD_LINK_RE.sub(lambda m: " " + MD_IMG_RE.sub(" ", m.group(1)) + " ", t)
    t = TAG_RE.sub(" ", t)
    t = BARE_RE.sub(" ", t)
    t = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", t)  # list marker
    t = t.replace("|", " ").replace("**", "").replace("__", "").replace("`", "")
    t = html.unescape(t)
    return " ".join(t.split())


def parse_list(lid, text, own):
    """Entries of one list file, per ADDENDUM 3.6. Returns (entries, stats)."""
    lines = text.splitlines()
    entries = []  # dicts: line_no, text, heading
    heading = ""
    in_fence = False
    cur = None
    stats = {"items": 0, "table_rows": 0, "skipped_meta": 0, "no_link": 0, "fenced_lines": 0}

    def close():
        nonlocal cur
        if cur is not None:
            entries.append(cur)
        cur = None

    for i, line in enumerate(lines):
        if FENCE_RE.match(line):
            close()
            in_fence = not in_fence
            continue
        if in_fence:
            stats["fenced_lines"] += 1
            continue
        h = heading_text(line)
        if h is not None:
            close()
            heading = h
            continue
        if not line.strip():
            close()
            continue
        if line.lstrip().startswith("|"):
            close()
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if SEP_RE.match(line):
                continue  # separator row
            if SEP_RE.match(nxt) and nxt.strip().startswith("|") or SEP_RE.match(nxt) and "|" in nxt:
                continue  # header row (the row just above a separator)
            entries.append({"line_no": i + 1, "text": line, "heading": heading, "kind": "table"})
            stats["table_rows"] += 1
            continue
        if LIST_ITEM_RE.match(line):
            close()
            cur = {"line_no": i + 1, "text": line, "heading": heading, "kind": "item"}
            stats["items"] += 1
            continue
        if cur is not None:
            cur["text"] += "\n" + line  # continuation line
    close()

    taken = []
    for e in entries:
        hl = (e["heading"] or "").lower()
        if any(w in hl for w in META_WORDS):
            stats["skipped_meta"] += 1
            continue
        links = entry_links(e["text"], own)
        if not links:
            stats["no_link"] += 1
            continue
        e["links"] = links
        taken.append(e)
    return taken, stats


# ---------------------------------------------------------------- main
def main():
    recs = {}  # record_id -> dict

    def add(rid, base, qid):
        if rid in recs:
            if qid not in recs[rid]["query_ids"]:
                recs[rid]["query_ids"].append(qid)
        else:
            base["record_id"] = rid
            base["query_ids"] = [qid]
            recs[rid] = base

    # arXiv
    out_of_window = []
    for fn in sorted(glob.glob(str(RAW / "arxiv-QA*.xml"))):
        qid = pathlib.Path(fn).name.split("-")[1]
        root = ET.parse(fn).getroot()
        for e in root.findall("a:entry", NS):
            r = parse_arxiv_entry(e)
            if not (WINDOW[0] <= r["first_version_date"] <= WINDOW[1]):
                out_of_window.append((qid, r["arxiv_id"], r["first_version_date"]))
                continue  # ADDENDUM 3.1: arXiv records are filtered afterwards on <published>
            r.update(source="arxiv", arm="query", url=f"https://arxiv.org/abs/{r['arxiv_id']}", repo_url="")
            add(f"arxiv:{r['arxiv_id']}", r, qid)

    # Semantic Scholar
    for fn in sorted(glob.glob(str(RAW / "s2-QS*.json"))):
        qid = pathlib.Path(fn).name.split("-")[1]
        for p in json.loads(pathlib.Path(fn).read_bytes()).get("data") or []:
            ext = p.get("externalIds") or {}
            a_from_doi, doi = doi_parts(ext.get("DOI") or "")
            aid = strip_v(ext.get("ArXiv", "") or "") or a_from_doi
            r = {"source": "semanticscholar", "arm": "query", "title": " ".join((p.get("title") or "").split()),
                 "first_author": "", "first_version_date": p.get("publicationDate") or (str(p.get("year")) if p.get("year") else ""),
                 "arxiv_id": aid, "doi": doi,
                 "abstract": " ".join((p.get("abstract") or "").split()), "venue": p.get("venue") or "",
                 "url": p.get("url") or "", "repo_url": "", "s2_date": p.get("publicationDate") or ""}
            add(f"s2:{p['paperId']}", r, qid)

    # GitHub
    for fn in sorted(glob.glob(str(RAW / "github-QG*.json"))):
        qid = pathlib.Path(fn).name.split("-")[1]
        for it in json.loads(pathlib.Path(fn).read_bytes()).get("items", []):
            r = {"source": "github", "arm": "query", "title": it["full_name"], "first_author": it["owner"]["login"],
                 "first_version_date": it["created_at"][:10], "arxiv_id": "", "doi": "",
                 "abstract": " ".join((it.get("description") or "").split()), "url": it["html_url"],
                 "repo_url": it["html_url"], "homepage": it.get("homepage") or "",
                 "stars": it.get("stargazers_count"), "language": it.get("language") or ""}
            add(f"gh:{it['full_name'].lower()}", r, qid)

    # Web
    for fn in sorted(glob.glob(str(RAW / "web-QW*.json"))):
        d = json.loads(pathlib.Path(fn).read_bytes())
        for i, l in enumerate(d["links"], 1):
            title = l["title"].strip()
            r = {"source": "web", "arm": "web", "title": title, "first_author": "", "first_version_date": "",
                 "arxiv_id": arxiv_from_url(l["url"]), "doi": "", "abstract": "", "url": l["url"],
                 "repo_url": (("https://" + gh_repo(l["url"])) if gh_repo(l["url"]) else ""),
                 "web_title_is_site_name": bool(SITE_ONLY.match(title))}
            add(f"web:{d['query_id']}-{i:02d}", r, d["query_id"])

    # Lists
    list_stats = {}
    for lid, named in LISTS.items():
        files = sorted(glob.glob(str(RAW / f"list-{lid}-????-??-??.md")))
        if not files:
            list_stats[lid] = {"status": "unreachable"}
            continue
        fn = files[-1]
        repo_json = json.loads(pathlib.Path(fn.replace(".md", "-repo.json")).read_bytes())
        commit_json = json.loads(pathlib.Path(fn.replace(".md", "-commit.json")).read_bytes())
        own = repo_json["full_name"]
        commit = commit_json["sha"]
        text = pathlib.Path(fn).read_bytes().decode("utf-8", "replace")
        taken, stats = parse_list(lid, text, own)
        stats.update(status="ok", repository=own, named=named, commit=commit, taken=len(taken),
                     file=pathlib.Path(fn).name)
        list_stats[lid] = stats
        for n, e in enumerate(taken, 1):
            links = e["links"]
            pi = primary_link(links)
            pu, pt = links[pi]
            if len(pt.split()) >= 3:
                title = pt
            else:
                title = entry_plain_text(e["text"])[:300]
            aid = arxiv_from_url(pu)
            doi = ""
            if host_is(host_of(pu), "doi.org"):
                doi = urllib.parse.unquote(urllib.parse.urlsplit(pu).path.lstrip("/")).lower()
                a2, doi = doi_parts(doi)
                aid = aid or a2
                if a2:
                    doi = doi  # kept; the arXiv id is the stronger key
            repo = next((gh_repo(u) for u, _ in links if gh_repo(u)), "")
            other = [u for j, (u, _) in enumerate(links) if j != pi]
            r = {"source": "list", "arm": "list", "title": title, "first_author": "", "first_version_date": "",
                 "arxiv_id": aid, "doi": doi, "abstract": "", "url": pu,
                 "repo_url": ("https://" + repo) if repo else "",
                 "list_id": lid, "list_commit": commit, "entry_no": n, "entry_line": e["line_no"],
                 "entry_heading": e["heading"], "entry_text": " ".join(e["text"].split()),
                 "other_links": other, "primary_link_text": pt}
            add(f"list:{lid}#{n:04d}", r, f"{lid}#{n}")

    # Step 2: metadata lookup for arXiv ids not returned by the arXiv queries
    have = {r["arxiv_id"] for r in recs.values() if r["source"] == "arxiv"}
    need = sorted({r["arxiv_id"] for r in recs.values() if r["source"] != "arxiv" and r["arxiv_id"]} - have)
    meta = {}
    cache = sorted(glob.glob(str(RAW / "arxiv-lookup-*.xml")))
    if not cache and not NO_LOOKUP:
        for i in range(0, len(need), 100):
            chunk = need[i:i + 100]
            url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
                {"id_list": ",".join(chunk), "max_results": 100})
            body, status, note = b"", None, []
            for attempt in range(11):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url), timeout=120) as resp:
                        body, status = resp.read(), resp.status
                    n = len(ET.fromstring(body).findall("a:entry", NS))
                    if n > 0 or attempt == 10:
                        break
                    note.append(f"empty answer, retry {attempt + 1}")
                except Exception as e:  # noqa
                    status = repr(e)[:80]
                    note.append(f"retry {attempt + 1} after {status}")
                time.sleep(min(5 * 2 ** attempt, 120))
            fn = RAW / f"arxiv-lookup-{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')}-{i // 100:03d}.xml"
            fn.write_bytes(body)
            n = len(ET.fromstring(body).findall("a:entry", NS)) if body else 0
            log("arxiv (metadata lookup, not a search)", "lookup", url, status, n,
                f"{len(chunk)} ids asked; {'; '.join(note) or 'retries=0'}; adds no record; raw={fn.name}")
            time.sleep(3)
        cache = sorted(glob.glob(str(RAW / "arxiv-lookup-*.xml")))
    for fn in cache:
        for e in ET.parse(fn).getroot().findall("a:entry", NS):
            if e.find("a:id", NS) is None or "/abs/" not in e.find("a:id", NS).text:
                continue
            m = parse_arxiv_entry(e)
            meta[m["arxiv_id"]] = m
    arx = {r["arxiv_id"]: r for r in recs.values() if r["source"] == "arxiv"}
    for r in recs.values():
        if r["source"] == "arxiv" or not r["arxiv_id"]:
            continue
        m = arx.get(r["arxiv_id"]) or meta.get(r["arxiv_id"])
        if not m:
            r["arxiv_meta"] = "not found"
            continue
        r["first_version_date"] = m["first_version_date"]  # first arXiv version
        r["first_author"] = r["first_author"] or m["first_author"]
        r["arxiv_meta_title"] = m["title"]
        r["arxiv_categories"] = m.get("categories", [])
        r["arxiv_comment"] = m.get("comment", "")
        if r["source"] == "web":
            r["title"] = m["title"]
            r["web_title_is_site_name"] = False
        if not r.get("abstract"):
            r["abstract"] = m["abstract"]
        r["doi"] = r["doi"] or m["doi"]

    # Step 3: deduplicate (union-find over arXiv id, DOI, normalised title, repository)
    parent = {k: k for k in recs}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    def key(r, keyname):
        if keyname == "arxiv_id":
            return r["arxiv_id"]
        if keyname == "doi":
            return r["doi"]
        if keyname == "title":
            if r["source"] == "github" or r.get("web_title_is_site_name"):
                return ""  # repository names and bare site names are not paper titles
            k = norm_title(r["title"])
            return k if len(k) >= 20 else ""
        if keyname == "repo":
            if r["arxiv_id"] or r["doi"]:
                return ""
            u = r["repo_url"]
            return gh_repo(u) if u else ""

    joins = {"arxiv_id": 0, "doi": 0, "title": 0, "repo": 0}
    for keyname in ("arxiv_id", "doi", "title", "repo"):
        seen = {}
        for rid in sorted(recs):
            k = key(recs[rid], keyname)
            if not k:
                continue
            if k in seen:
                if find(seen[k]) != find(rid):
                    joins[keyname] += 1
                union(seen[k], rid)
            else:
                seen[k] = rid
    groups = {}
    for rid in sorted(recs):
        groups.setdefault(find(rid), []).append(rid)
    gid = {}
    for i, g in enumerate(sorted(groups), 1):
        for rid in groups[g]:
            gid[rid] = f"E{i:04d}"
    for rid, r in recs.items():
        r["dedup_group"] = gid[rid]

    cols = ["record_id", "source", "query_ids", "title", "first_author", "first_version_date",
            "arxiv_id", "doi", "url", "repo_url", "dedup_group",
            "arm", "list_id", "list_commit", "entry_no", "entry_text", "other_links"]
    with (HERE / "records.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for rid in sorted(recs, key=lambda x: (recs[x]["dedup_group"], x)):
            r = recs[rid]
            w.writerow([r["record_id"], r["source"], ";".join(r["query_ids"]), r["title"], r["first_author"],
                        r["first_version_date"], r["arxiv_id"], r["doi"], r["url"], r["repo_url"], r["dedup_group"],
                        r["arm"], r.get("list_id", ""), r.get("list_commit", ""), r.get("entry_no", ""),
                        r.get("entry_text", ""), " ".join(r.get("other_links", []))])
    with OUT_FULL.open("w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(recs, key=lambda x: (recs[x]["dedup_group"], x)):
            f.write(json.dumps(recs[rid], ensure_ascii=False) + "\n")

    # counts
    summary = {
        "records_per_source": {}, "records_per_query": {}, "records_per_list": {},
        "records_total": len(recs), "dedup_groups": len(groups),
        "arxiv_out_of_window_dropped": out_of_window, "joins_per_key": joins,
        "arxiv_ids_looked_up": len(need), "arxiv_ids_found": sum(1 for a in need if a in meta),
        "list_parse": list_stats,
    }
    for r in recs.values():
        summary["records_per_source"][r["source"]] = summary["records_per_source"].get(r["source"], 0) + 1
        for q in r["query_ids"]:
            qq = q.split("#")[0]
            d = summary["records_per_list"] if r["source"] == "list" else summary["records_per_query"]
            d[qq] = d.get(qq, 0) + 1
    # groups by arm
    arm_of_group = {}
    for rid, r in recs.items():
        arm_of_group.setdefault(r["dedup_group"], set()).add(r["arm"])
    combos = {}
    for g, arms in arm_of_group.items():
        k = "+".join(sorted(arms))
        combos[k] = combos.get(k, 0) + 1
    summary["groups_by_arm_combination"] = combos
    (pathlib.Path(OUT_FULL).parent / "build_records-summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "arxiv_out_of_window_dropped"}, indent=1))
    print("arXiv records dropped as outside the window:", len(out_of_window))


if __name__ == "__main__":
    import sys
    NO_LOOKUP = "--no-lookup" in sys.argv  # dry run of the parsing only (writes to a scratch path)
    if NO_LOOKUP:
        OUT_FULL = pathlib.Path(sys.argv[-1]) / "records-full.jsonl"
        HERE = pathlib.Path(sys.argv[-1])
    main()
