"""Group records by dedup_group and write a compact stage-1 view (scratch, not archived)."""
import json, pathlib, sys
RAW = pathlib.Path("D:/worldparts-data/survey-e5a")
OUT = pathlib.Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
recs = [json.loads(l) for l in (RAW / "records-full.jsonl").read_text(encoding="utf-8").splitlines()]
groups = {}
for r in recs:
    groups.setdefault(r["dedup_group"], []).append(r)
pri = {"arxiv": 0, "semanticscholar": 1, "web": 2, "github": 3}
rows = []
for g, rs in sorted(groups.items()):
    rs.sort(key=lambda r: (pri[r["source"]], r["record_id"]))
    rep = rs[0]
    abstract = next((r["abstract"] for r in rs if r.get("abstract")), "")
    date = rep["first_version_date"]
    srcq = ",".join(sorted({f"{r['source'][:2]}:{q}" for r in rs for q in r["query_ids"]}))
    ids = ";".join(r["record_id"] for r in rs)
    venue = next((r.get("venue") for r in rs if r.get("venue")), "")
    rows.append({"g": g, "rep": rep["record_id"], "ids": ids, "date": date, "srcq": srcq, "title": rep["title"],
                 "abstract": abstract, "venue": venue, "source": rep["source"], "arxiv": rep["arxiv_id"],
                 "comment": rep.get("comment", ""), "url": rep["url"]})
(RAW / "groups.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
papers = [r for r in rows if r["source"] != "github"]
gh = [r for r in rows if r["source"] == "github"]
print("groups", len(rows), "paper groups", len(papers), "github groups", len(gh))
outside = [r for r in rows if r["date"] and not ("2023-01-01" <= r["date"][:10] <= "2026-09-30")]
print("outside window by date:", len(outside), [ (r['g'], r['date']) for r in outside][:20])
nodate = [r["g"] for r in rows if not r["date"]]
print("no date:", nodate)
noabs = [r["g"] for r in papers if not r["abstract"]]
print("paper groups without abstract:", len(noabs))
CH = 60
for i in range(0, len(papers), CH):
    with (OUT / f"p{i // CH:03d}.txt").open("w", encoding="utf-8") as f:
        for r in papers[i:i + CH]:
            extra = f" [venue: {r['venue']}]" if r["venue"] else ""
            cm = f" [arXiv comment: {r['comment'][:200]}]" if r["comment"] else ""
            f.write(f"## {r['g']} | {r['date']} | {r['srcq']} | {r['arxiv'] or r['url']}{extra}{cm}\n{r['title']}\n{r['abstract'] or '(no abstract)'}\n\n")
print("paper chunks:", (len(papers) + CH - 1) // CH)
