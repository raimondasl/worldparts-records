"""Fetch reading material for stage-2 records (read-only, public sources).

For every stage-1 include/unsure group:
  - arXiv papers: the abs page and the HTML full text (arxiv.org/html/<id>), 3 s apart;
  - GitHub repos: repo metadata and the full README via `gh api`;
  - Semantic Scholar records without arXiv id: the S2 paper record (externalIds, openAccessPdf).
Everything is cached under D:/worldparts-data/survey-e5a/stage2/. Network only; no heavy computation.
"""
import json, pathlib, re, subprocess, sys, time, urllib.request, urllib.error

RAW = pathlib.Path("D:/worldparts-data/survey-e5a")
OUT = RAW / "stage2"
UA = {"User-Agent": "worldparts-e5a-survey/1.0 (read-only literature screening)"}

def get(url, tries=6):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, b""
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(5 * 2 ** a)
                continue
            return e.code, b""
        except Exception:
            time.sleep(5 * 2 ** a)
    return -1, b""

dec = {}
for l in (RAW / "s1" / "stage1-decisions.txt").read_text(encoding="utf-8").splitlines():
    g, d, c, r = l.split("|", 3)
    dec[g] = d
recs = [json.loads(l) for l in (RAW / "records-full.jsonl").read_text(encoding="utf-8").splitlines()]
groups = {}
for r in recs:
    if dec[r["dedup_group"]] in "IU":
        groups.setdefault(r["dedup_group"], []).append(r)

def arxiv_ids(rs):
    ids = {r["arxiv_id"] for r in rs if r["arxiv_id"]}
    for r in rs:
        m = re.match(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})", (r.get("doi") or "").lower())
        if m:
            ids.add(m.group(1))
    return sorted(ids)

log = []
for g, rs in sorted(groups.items()):
    for a in arxiv_ids(rs):
        for kind, url in (("abs", f"https://arxiv.org/abs/{a}"), ("html", f"https://arxiv.org/html/{a}")):
            p = OUT / "arxiv" / f"{a}.{kind}.html"
            if p.exists():
                continue
            st, body = get(url)
            p.write_bytes(body)
            log.append((g, kind, a, st, len(body)))
            time.sleep(3)
    for r in rs:
        if r["source"] == "github":
            full = r["title"]
            o, n = full.split("/", 1)
            p = OUT / "gh" / f"{o}__{n}.json"
            if p.exists():
                continue
            meta = subprocess.run(["gh", "api", f"repos/{full}"], capture_output=True, text=True, encoding="utf-8")
            rd = subprocess.run(["gh", "api", f"repos/{full}/readme", "-H", "Accept: application/vnd.github.raw"],
                                capture_output=True, text=True, encoding="utf-8")
            p.write_text(json.dumps({"meta": meta.stdout if meta.returncode == 0 else "ERR " + meta.stderr[:300],
                                     "readme": rd.stdout if rd.returncode == 0 else "ERR " + rd.stderr[:300]}), encoding="utf-8")
            log.append((g, "gh", full, meta.returncode, len(rd.stdout)))
            time.sleep(1)
        elif r["source"] == "semanticscholar" and not arxiv_ids(rs):
            pid = r["record_id"].split(":", 1)[1]
            p = OUT / "s2" / f"{pid}.json"
            if p.exists():
                continue
            st, body = get(f"https://api.semanticscholar.org/graph/v1/paper/{pid}?fields=title,externalIds,openAccessPdf,url,venue,publicationDate,abstract")
            p.write_bytes(body)
            log.append((g, "s2", pid, st, len(body)))
            time.sleep(6)
    print(g, flush=True)
(OUT / "fetch-log.json").write_text(json.dumps(log, indent=0), encoding="utf-8")
print("done", len(log))
