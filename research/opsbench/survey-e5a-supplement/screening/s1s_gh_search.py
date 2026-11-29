"""S1s stage 2: GitHub repository name search for groups whose paper gives no code link.

Usage: python s1s_gh_search.py GROUP "query" [GROUP "query" ...]
Unauthenticated GitHub search API, default urllib User-Agent, one call per 8 s.
Writes D:/worldparts-data/survey-e5a-supplement/stage2/S1s/ghsearch/<GROUP>.json and appends a log line.
"""
import json, sys, time, urllib.parse, urllib.request, datetime, os

OUT = "D:/worldparts-data/survey-e5a-supplement/stage2/S1s/ghsearch"
os.makedirs(OUT, exist_ok=True)
args = sys.argv[1:]
for i in range(0, len(args), 2):
    g, q = args[i], args[i + 1]
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode({"q": q, "per_page": 10})
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
        status = 200
    except Exception as e:  # keep going on errors
        data, status = {"error": str(e)}, getattr(e, "code", None)
    items = [
        {k: it.get(k) for k in ("full_name", "description", "created_at", "html_url", "stargazers_count")}
        for it in data.get("items", [])
    ]
    rec = {"group": g, "query": q, "url": url, "status": status,
           "fetched": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "total": data.get("total_count"), "items": items}
    with open(f"{OUT}/{g}.json", "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
    with open(f"{OUT}/log.tsv", "a", encoding="utf-8") as f:
        f.write(f"{rec['fetched']}\t{g}\t{q}\t{status}\t{rec['total']}\n")
    print(g, q, status, rec["total"])
    for it in items[:6]:
        print("   ", it["full_name"], "|", (it["description"] or "")[:90], "|", it["created_at"])
    time.sleep(8)
