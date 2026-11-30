"""Build search/records.csv from the raw responses (PROTOCOL.md section 4.3).

Step 1: parse every raw response into per-source records (one per item per source;
        query_ids lists every query of that source that returned it).
Step 2: metadata lookup (arXiv API id_list) for arXiv ids met in Semantic Scholar or
        web records but not returned by the arXiv queries, to get the first-version
        date, title and abstract. Lookups add no records; they are logged in LOG.md.
Step 3: deduplicate across records: arXiv id without version, then DOI, then
        normalised title (lower case, letters and digits only).

Outputs: search/records.csv, and D:/worldparts-data/survey-e5a/records-full.jsonl
(the same records with abstracts / descriptions, for the screening sheets).
Only stdlib; parses text and counts.
"""
import csv
import datetime as dt
import glob
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

RAW = pathlib.Path("D:/worldparts-data/survey-e5a/raw")
OUT_FULL = pathlib.Path("D:/worldparts-data/survey-e5a/records-full.jsonl")
HERE = pathlib.Path(__file__).resolve().parent
LOG = HERE / "LOG.md"
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom",
      "os": "http://a9.com/-/spec/opensearch/1.1/"}
UA = "worldparts-e5a-survey/1.0 (public research; contact via github.com/raimondasl)"
ARX_RE = re.compile(r"(?:arxiv\.org/(?:abs|pdf|html)/|papers\.cool/arxiv/|huggingface\.co/papers/|"
                    r"emergentmind\.com/papers/|alphaxiv\.org/(?:overview|abs)/|hyper\.ai/(?:[a-z]{2}/)?papers/|"
                    r"arxiv-vanity\.com/papers/)(\d{4}\.\d{4,5})", re.I)
SITE_ONLY = re.compile(r"^(www\.)?[a-z0-9.-]+\.[a-z]{2,}$", re.I)


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def strip_v(aid):
    return re.sub(r"v\d+$", "", aid)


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


def log(source, qid, sent, status, n, note=""):
    t = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"| {source} | {qid} | `{sent}` | {t} | {status} | {n} | {note} |\n")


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
    for fn in sorted(glob.glob(str(RAW / "arxiv-Q*.xml"))):
        qid = pathlib.Path(fn).name.split("-")[1]
        root = ET.parse(fn).getroot()
        for e in root.findall("a:entry", NS):
            r = parse_arxiv_entry(e)
            r.update(source="arxiv", url=f"https://arxiv.org/abs/{r['arxiv_id']}", repo_url="")
            add(f"arxiv:{r['arxiv_id']}", r, qid)

    # Semantic Scholar
    for fn in sorted(glob.glob(str(RAW / "s2-SS*.json"))):
        qid = pathlib.Path(fn).name.split("-")[1]
        for p in json.loads(pathlib.Path(fn).read_bytes()).get("data") or []:
            ext = p.get("externalIds") or {}
            r = {"source": "semanticscholar", "title": " ".join((p.get("title") or "").split()),
                 "first_author": "", "first_version_date": p.get("publicationDate") or (str(p.get("year")) if p.get("year") else ""),
                 "arxiv_id": strip_v(ext.get("ArXiv", "") or ""), "doi": (ext.get("DOI") or "").lower(),
                 "abstract": " ".join((p.get("abstract") or "").split()), "venue": p.get("venue") or "",
                 "url": p.get("url") or "", "repo_url": "", "s2_date": p.get("publicationDate") or ""}
            add(f"s2:{p['paperId']}", r, qid)

    # GitHub
    for fn in sorted(glob.glob(str(RAW / "github-G*.json"))):
        qid = pathlib.Path(fn).name.split("-")[1]
        for it in json.loads(pathlib.Path(fn).read_bytes()).get("items", []):
            r = {"source": "github", "title": it["full_name"], "first_author": it["owner"]["login"],
                 "first_version_date": it["created_at"][:10], "arxiv_id": "", "doi": "",
                 "abstract": " ".join((it.get("description") or "").split()), "url": it["html_url"],
                 "repo_url": it["html_url"], "homepage": it.get("homepage") or "",
                 "stars": it.get("stargazers_count"), "language": it.get("language") or ""}
            add(f"gh:{it['full_name'].lower()}", r, qid)

    # Web
    for fn in sorted(glob.glob(str(RAW / "web-W*.json"))):
        d = json.loads(pathlib.Path(fn).read_bytes())
        for i, l in enumerate(d["links"], 1):
            m = ARX_RE.search(l["url"])
            title = l["title"].strip()
            r = {"source": "web", "title": title, "first_author": "", "first_version_date": "",
                 "arxiv_id": m.group(1) if m else "", "doi": "", "abstract": "", "url": l["url"],
                 "repo_url": "", "web_title_is_site_name": bool(SITE_ONLY.match(title))}
            add(f"web:{d['query_id']}-{i:02d}", r, d["query_id"])

    # Step 2: metadata lookup for arXiv ids not returned by the arXiv queries
    have = {r["arxiv_id"] for r in recs.values() if r["source"] == "arxiv"}
    need = sorted({r["arxiv_id"] for r in recs.values() if r["source"] != "arxiv" and r["arxiv_id"]} - have)
    meta = {}
    cache = sorted(glob.glob(str(RAW / "arxiv-lookup-*.xml")))
    if not cache:
        for i in range(0, len(need), 100):
            chunk = need[i:i + 100]
            url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(
                {"id_list": ",".join(chunk), "max_results": 100})
            body, status = b"", None
            for attempt in range(11):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as resp:
                        body, status = resp.read(), resp.status
                    n = len(ET.fromstring(body).findall("a:entry", NS))
                    if n > 0 or attempt == 10:
                        break
                except Exception as e:  # noqa
                    status = repr(e)[:80]
                time.sleep(min(5 * 2 ** attempt, 120))
            fn = RAW / f"arxiv-lookup-{dt.date.today().isoformat()}-{i // 100:03d}.xml"
            fn.write_bytes(body)
            n = len(ET.fromstring(body).findall("a:entry", NS)) if body else 0
            log("arxiv (metadata lookup, not a search)", "lookup", url, status, n,
                f"{len(chunk)} ids asked; raw={fn.name}")
            time.sleep(3)
        cache = sorted(glob.glob(str(RAW / "arxiv-lookup-*.xml")))
    for fn in cache:
        for e in ET.parse(fn).getroot().findall("a:entry", NS):
            if e.find("a:id", NS) is None or "/abs/" not in e.find("a:id", NS).text:
                continue
            m = parse_arxiv_entry(e)
            meta[m["arxiv_id"]] = m
    for r in recs.values():
        if r["source"] != "arxiv" and r["arxiv_id"]:
            m = meta.get(r["arxiv_id"])
            if m:
                r["first_version_date"] = m["first_version_date"]  # first arXiv version
                r["first_author"] = r["first_author"] or m["first_author"]
                r["arxiv_meta_title"] = m["title"]
                if r["source"] == "web":
                    r["title"] = m["title"]
                    r["abstract"] = m["abstract"]
                    r["web_title_is_site_name"] = False
                if not r.get("abstract"):
                    r["abstract"] = m["abstract"]
                r["doi"] = r["doi"] or m["doi"]
    # arXiv first-version dates also for S2 records whose arXiv id the arXiv queries returned
    arx = {r["arxiv_id"]: r for r in recs.values() if r["source"] == "arxiv"}
    for r in recs.values():
        if r["source"] != "arxiv" and r["arxiv_id"] in arx:
            a = arx[r["arxiv_id"]]
            r["first_version_date"] = a["first_version_date"]
            r["first_author"] = r["first_author"] or a["first_author"]
            if r["source"] == "web":
                r["title"], r["abstract"], r["web_title_is_site_name"] = a["title"], a["abstract"], False

    # Step 3: deduplicate (union-find over arXiv id, then DOI, then normalised title)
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

    for keyname in ("arxiv_id", "doi", "title"):
        seen = {}
        for rid in sorted(recs):
            r = recs[rid]
            if keyname == "title":
                if r["source"] == "github" or r.get("web_title_is_site_name"):
                    continue  # repository names and bare site names are not paper titles
                k = norm_title(r["title"])
            else:
                k = r[keyname]
            if not k:
                continue
            if k in seen:
                union(seen[k], rid)
            else:
                seen[k] = rid
    groups = {}
    for rid in sorted(recs):
        groups.setdefault(find(rid), []).append(rid)
    order = sorted(groups, key=lambda g: g)
    gid = {}
    for i, g in enumerate(order, 1):
        for rid in groups[g]:
            gid[rid] = f"D{i:04d}"
    for rid, r in recs.items():
        r["dedup_group"] = gid[rid]

    cols = ["record_id", "source", "query_ids", "title", "first_author", "first_version_date",
            "arxiv_id", "doi", "url", "repo_url", "dedup_group"]
    with (HERE / "records.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for rid in sorted(recs, key=lambda x: (recs[x]["dedup_group"], x)):
            r = recs[rid]
            w.writerow([r["record_id"], r["source"], ";".join(r["query_ids"]), r["title"], r["first_author"],
                        r["first_version_date"], r["arxiv_id"], r["doi"], r["url"], r["repo_url"], r["dedup_group"]])
    with OUT_FULL.open("w", encoding="utf-8", newline="\n") as f:
        for rid in sorted(recs, key=lambda x: (recs[x]["dedup_group"], x)):
            f.write(json.dumps(recs[rid], ensure_ascii=False) + "\n")
    by_src = {}
    for r in recs.values():
        by_src[r["source"]] = by_src.get(r["source"], 0) + 1
    print("records per source:", by_src, "total:", len(recs), "dedup groups:", len(groups))
    print("arXiv ids looked up:", len(need), "found:", sum(1 for a in need if a in meta))


if __name__ == "__main__":
    main()
