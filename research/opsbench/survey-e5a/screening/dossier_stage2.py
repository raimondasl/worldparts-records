"""Build compact reading dossiers for stage-2 groups from the cached pages (text parsing only).

Output: one text file per chunk of groups in the folder given as argv[1] (scratch, not archived).
For each group: S1 stage-1 note, record metadata, links found (GitHub, Hugging Face, project pages),
section headings, and short keyword-bearing sentences to locate the evidence in the paper.
"""
import collections, html, json, pathlib, re, sys

RAW = pathlib.Path("D:/worldparts-data/survey-e5a")
ST2 = RAW / "stage2"
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
ONLY = set(sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[2] else None

dec = {}
for l in (RAW / "s1" / "stage1-decisions.txt").read_text(encoding="utf-8").splitlines():
    g, d, c, r = l.split("|", 3); dec[g] = (d, c, r)
recs = [json.loads(l) for l in (RAW / "records-full.jsonl").read_text(encoding="utf-8").splitlines()]
groups = collections.defaultdict(list)
for r in recs:
    if dec[r["dedup_group"]][0] in "IU":
        groups[r["dedup_group"]].append(r)

KEY = re.compile(r"(generat|template|ground[- ]truth|gold|solver|verif|annotat|manual|human[- ]written|crowd|"
                 r"interactive|multi-turn|user simulator|simulat|environment|judge|GPT-4o? (?:to|as)|"
                 r"github|code (?:is|and data|will be)|release|available at|open-source|unique|filter|"
                 r"we construct|we collect|we curate|scraped|mined|real-world)", re.I)

def text_of(h):
    h = re.sub(r"(?s)<(script|style|math|annotation|svg)[^>]*>.*?</\1>", " ", h)
    return h

def links(h):
    out = collections.Counter()
    for u in re.findall(r'href="(https?://[^"#]+)"', h):
        u = html.unescape(u).rstrip("/.")
        m = re.match(r"https?://(?:www\.)?github\.com/([^/\s]+)/([^/\s?]+)", u)
        if m and m.group(1).lower() not in ("arxiv", "brucemiller"):
            out["gh:" + m.group(1) + "/" + re.sub(r"\.git$", "", m.group(2))] += 1
        elif u.rstrip("/") in ("https://huggingface.co/huggingface", "https://huggingface.co/docs/hub/spaces"):
            continue
        elif "huggingface.co" in u or "zenodo.org" in u or "github.io" in u or "figshare" in u or "osf.io" in u or "kaggle.com" in u:
            out[u[:120]] += 1
    return out

def sentences(h, n=24):
    t = re.sub(r"<[^>]+>", " ", text_of(h))
    t = html.unescape(re.sub(r"\s+", " ", t))
    ss = re.split(r"(?<=[.!?])\s+(?=[A-Z])", t)
    picked, seen = [], set()
    for s in ss:
        if "Report GitHub Issue" in s or "Submit without GitHub" in s or "Content selection saved" in s:
            continue
        if 40 < len(s) < 600 and KEY.search(s):
            k = s[:60]
            if k in seen: continue
            seen.add(k); picked.append(s[:240])
        if len(picked) >= 3 * n: break
    code = [x for x in picked if re.search(r"(?i)github|available at|code|release|open-source|huggingface", x)]
    rest = [x for x in picked if x not in code]
    return (code[:6] + rest)[:n]

def headings(h):
    hs = re.findall(r"(?s)<h[2-4][^>]*>(.*?)</h[2-4]>", h)
    out = []
    for x in hs:
        x = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x))).strip()
        if x and len(x) < 120: out.append(x)
    return out[:40]

def arxiv_ids(rs):
    ids = {r["arxiv_id"] for r in rs if r["arxiv_id"]}
    for r in rs:
        m = re.match(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})", (r.get("doi") or "").lower())
        if m: ids.add(m.group(1))
    return sorted(ids)

blocks = []
for g in sorted(groups):
    if ONLY and g not in ONLY: continue
    rs = groups[g]; d, c, reason = dec[g]
    b = [f"## {g} | S1 stage1={d} | {reason}"]
    for r in rs:
        b.append(f"- {r['record_id']} | {r['first_version_date']} | {r['title'][:110]}")
    for a in arxiv_ids(rs):
        ab = (ST2 / "arxiv" / f"{a}.abs.html")
        hh = (ST2 / "arxiv" / f"{a}.html.html")
        abs_h = ab.read_text(encoding="utf-8", errors="replace") if ab.exists() else ""
        m = re.search(r'(?s)<td class="tablecell comments[^"]*">(.*?)</td>', abs_h)
        if m: b.append("comments: " + html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()[:300])
        m = re.search(r"(?s)Submission history</h2>(.*?)</div>", abs_h)
        if m:
            vs = re.findall(r"\[v(\d+)\]\s*</?[^>]*>?\s*([A-Za-z]{3}, \d+ [A-Za-z]{3} \d{4})", m.group(1))
            if vs: b.append("versions: " + "; ".join(f"v{v} {dt}" for v, dt in vs))
        if re.search(r"This paper has been withdrawn|withdrawn", abs_h[:50000], re.I) and "withdrawn" in abs_h.lower():
            if re.search(r"(?i)comments:.*withdrawn", re.sub(r"<[^>]+>", " ", abs_h)): b.append("NOTE: abs page mentions withdrawn")
        full = hh.read_text(encoding="utf-8", errors="replace") if hh.exists() else ""
        if len(full) < 5000:
            b.append(f"arXiv {a}: no HTML full text (size {len(full)}); abstract links: " + ", ".join(k for k in links(abs_h)))
            continue
        L = links(full) + links(abs_h)
        b.append(f"arXiv {a} links: " + ", ".join(f"{k}({v})" for k, v in L.most_common(12)))
        b.append("headings: " + " | ".join(headings(full)))
        for s in sentences(full): b.append("  * " + s)
    for r in rs:
        if r["source"] == "github":
            o, n = r["title"].split("/", 1)
            p = ST2 / "gh" / f"{o}__{n}.json"
            if p.exists():
                j = json.loads(p.read_text(encoding="utf-8"))
                try:
                    m = json.loads(j["meta"])
                    b.append(f"repo {r['title']}: created {m.get('created_at')} pushed {m.get('pushed_at')} license {(m.get('license') or {}).get('spdx_id')} archived {m.get('archived')} size_kb {m.get('size')}")
                except Exception:
                    b.append(f"repo {r['title']}: meta {j['meta'][:120]}")
                rd = j["readme"]
                ax = sorted(set(re.findall(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", rd)))
                b.append(f"README length {len(rd)}; arXiv ids in README: {ax}")
                hs = [h.strip() for h in re.findall(r"(?m)^#{1,4}\s+(.+)$", rd)][:30]
                b.append("README headings: " + " | ".join(hs))
                rt = re.sub(r"(?s)```.*?```", " ", rd)
                rt = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", " ", rt)
                for s in sentences("<p>" + rt + "</p>", 14): b.append("  * " + s)
        elif r["source"] in ("semanticscholar", "web") and not arxiv_ids([r]):
            pid = r["record_id"].split(":", 1)[1]
            p = ST2 / "s2" / f"{pid}.json"
            if p.exists() and p.stat().st_size:
                try:
                    j = json.loads(p.read_text(encoding="utf-8"))
                    b.append(f"S2: venue {j.get('venue')} externalIds {j.get('externalIds')} openAccessPdf {(j.get('openAccessPdf') or {}).get('url')}")
                except Exception:
                    pass
    blocks.append("\n".join(b))

CH = 9
for i in range(0, len(blocks), CH):
    (OUT / f"s{i // CH:03d}.txt").write_text("\n\n".join(blocks[i:i + CH]) + "\n", encoding="utf-8")
print(len(blocks), "groups", (len(blocks) + CH - 1) // CH, "chunks")
