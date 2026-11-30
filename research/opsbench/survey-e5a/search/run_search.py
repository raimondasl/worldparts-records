"""E5(a) search runner (PROTOCOL.md section 4). Run once.

Sources: arXiv API (Q1-Q6), Semantic Scholar bulk search (SS1-SS6),
GitHub repository search via `gh api` (G1-G5), and one probe of paperswithcode.com.
Web search (W1-W3) is run separately with the agent's web search tool.

Raw responses go to D:/worldparts-data/survey-e5a/raw/.
One line per call is appended to search/LOG.md.
Only stdlib; the script parses text and counts.
"""
import datetime as dt
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

RAW = pathlib.Path("D:/worldparts-data/survey-e5a/raw")
HERE = pathlib.Path(__file__).resolve().parent
LOG = HERE / "LOG.md"
UA = "worldparts-e5a-survey/1.0 (public research; contact via github.com/raimondasl)"

M = ('(abs:LLM OR abs:LLMs OR abs:"language model" OR abs:"language models" '
     'OR abs:"language agents" OR abs:VLM OR abs:VLMs)')
F = ('(cat:cs.CL OR cat:cs.AI OR cat:cs.LG OR cat:cs.SE OR cat:cs.MA OR cat:cs.CV) '
     'AND submittedDate:[202301010000 TO 202609302359]')
ARXIV_Q = {
    "Q1": '(abs:"procedurally generated" OR abs:"procedural generation" OR abs:"programmatically generated") AND (abs:benchmark OR abs:benchmarks)',
    "Q2": '(abs:"automatically generated" OR abs:"synthetically generated" OR abs:"synthetic benchmark") AND (abs:benchmark OR abs:benchmarks) AND (abs:"ground truth" OR abs:"ground-truth" OR abs:verifiable OR abs:"automatically verified" OR abs:"automatic verification")',
    "Q3": '(abs:simulator OR abs:simulators OR abs:"simulation engine") AND (abs:benchmark OR abs:benchmarks) AND (abs:"ground truth" OR abs:"ground-truth")',
    "Q4": '(abs:"controllable difficulty" OR abs:"adjustable difficulty" OR abs:"tunable difficulty" OR abs:"scalable difficulty") AND (abs:generated OR abs:generator OR abs:generators)',
    "Q5": '(abs:"dynamic evaluation" OR abs:"dynamic benchmark" OR abs:"dynamically generated" OR abs:"contamination-free" OR abs:"contamination-resistant") AND (abs:generated OR abs:generator OR abs:generates)',
    "Q6": '(abs:"verifiable rewards" OR abs:"verifiable reward" OR abs:RLVR) AND (abs:"procedurally generated" OR abs:"procedural generation" OR abs:generators OR abs:"synthetic tasks" OR abs:"synthetic environments")',
}

SM = '(LLM | LLMs | "language model" | "language models" | "language agents" | VLM | VLMs)'
SS_Q = {
    "SS1": '("procedurally generated" | "procedural generation" | "programmatically generated") + (benchmark | benchmarks)',
    "SS2": '("automatically generated" | "synthetically generated" | "synthetic benchmark") + (benchmark | benchmarks) + ("ground truth" | "ground-truth" | verifiable | "automatically verified" | "automatic verification")',
    "SS3": '(simulator | simulators | "simulation engine") + (benchmark | benchmarks) + ("ground truth" | "ground-truth")',
    "SS4": '("controllable difficulty" | "adjustable difficulty" | "tunable difficulty" | "scalable difficulty") + (generated | generator | generators)',
    "SS5": '("dynamic evaluation" | "dynamic benchmark" | "dynamically generated" | "contamination-free" | "contamination-resistant") + (generated | generator | generates)',
    "SS6": '("verifiable rewards" | "verifiable reward" | RLVR) + ("procedurally generated" | "procedural generation" | generators | "synthetic tasks" | "synthetic environments")',
}

GH_Q = {
    "G1": '"procedurally generated" benchmark LLM in:name,description,readme created:2023-01-01..2026-09-30',
    "G2": '"synthetic benchmark" LLM in:name,description,readme created:2023-01-01..2026-09-30',
    "G3": 'simulator benchmark LLM "ground truth" in:name,description,readme created:2023-01-01..2026-09-30',
    "G4": '"task generator" LLM in:name,description,readme created:2023-01-01..2026-09-30',
    "G5": '"verifiable rewards" "procedurally generated" in:name,description,readme created:2023-01-01..2026-09-30',
}


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def log(source, qid, sent, status, n, note=""):
    sent = sent.replace("|", "\\|")
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"| {source} | {qid} | `{sent}` | {now()} | {status} | {n} | {note} |\n")


def http_get(url, accept=None):
    """GET with up to 10 retries and exponential backoff. Returns (status, bytes, attempts, last_error)."""
    last = None
    for attempt in range(11):  # first try + 10 retries
        req = urllib.request.Request(url, headers={"User-Agent": UA, **({"Accept": accept} if accept else {})})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, r.read(), attempt, None
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code not in (429, 500, 502, 503, 504):
                return e.code, e.read(), attempt, last
        except Exception as e:  # network errors
            last = repr(e)
        if attempt < 10:
            time.sleep(min(5 * 2 ** attempt, 120))
    return None, b"", 10, last


def run_arxiv():
    import xml.etree.ElementTree as ET
    ns = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/"}
    for qid, q in ARXIV_Q.items():
        full = f"{q} AND {M} AND {F}"
        start = 0
        while True:
            params = {"search_query": full, "start": start, "max_results": 500}
            url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
            # arXiv sometimes returns a short page while totalResults says more; retry such pages too
            for tries in range(11):
                status, body, att, err = http_get(url)
                n, total = -1, -1
                if status == 200:
                    root = ET.fromstring(body)
                    n = len(root.findall("a:entry", ns))
                    total = int(root.find("os:totalResults", ns).text)
                    if n < 500 and start + n < total:
                        note = f"short page ({n}) while totalResults={total}; retry {tries + 1}"
                        log("arxiv", qid, url, status, n, note)
                        time.sleep(min(5 * 2 ** tries, 120))
                        continue
                break
            fn = RAW / f"arxiv-{qid}-{today()}-start{start:05d}.xml"
            fn.write_bytes(body)
            log("arxiv", qid, url, status if status else f"unreachable: {err}", n,
                f"totalResults={total}; retries={att}; raw={fn.name}")
            time.sleep(3)
            if status != 200 or n < 500:
                break
            start += 500


def run_s2():
    base = "https://api.semanticscholar.org/graph/v1/paper/search/bulk"
    for qid, q in SS_Q.items():
        full = f"{q} + {SM}"
        token, page = None, 0
        while True:
            params = {"query": full,
                      "publicationDateOrYear": "2023-01-01:2026-09-30",
                      "fieldsOfStudy": "Computer Science",
                      "fields": "title,abstract,year,publicationDate,externalIds,venue,url"}
            if token:
                params["token"] = token
            url = base + "?" + urllib.parse.urlencode(params)
            status, body, att, err = http_get(url)
            fn = RAW / f"s2-{qid}-{today()}-page{page:03d}.json"
            fn.write_bytes(body)
            n, total = -1, -1
            if status == 200:
                d = json.loads(body)
                n = len(d.get("data") or [])
                total = d.get("total")
                token = d.get("token")
            log("semanticscholar", qid, url, status if status else f"unreachable: {err}", n,
                f"total={total}; retries={att}; raw={fn.name}")
            time.sleep(3)
            if status != 200 or not token:
                break
            page += 1


def run_github():
    for qid, q in GH_Q.items():
        cmd = ["gh", "api", "-X", "GET", "search/repositories", "-f", f"q={q}", "-f", "per_page=100"]
        last = None
        for attempt in range(11):
            r = subprocess.run(cmd, capture_output=True)
            if r.returncode == 0:
                break
            last = r.stderr.decode("utf-8", "replace").strip()[:200]
            if attempt < 10:
                time.sleep(min(5 * 2 ** attempt, 120))
        fn = RAW / f"github-{qid}-{today()}.json"
        fn.write_bytes(r.stdout)
        n, total = -1, -1
        if r.returncode == 0:
            d = json.loads(r.stdout)
            n, total = len(d.get("items", [])), d.get("total_count")
        sent = "gh api -X GET search/repositories -f q=" + q + " -f per_page=100"
        log("github", qid, sent, 200 if r.returncode == 0 else f"failed: {last}", n,
            f"total_count={total}; incomplete_results={json.loads(r.stdout).get('incomplete_results') if r.returncode == 0 else ''}; raw={fn.name}")
        time.sleep(3)


def run_pwc():
    url = "https://paperswithcode.com/search?q=procedurally+generated+benchmark"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body, status, final = r.read(), r.status, r.geturl()
    except urllib.error.HTTPError as e:
        body, status, final = e.read(), e.code, url
    except Exception as e:
        body, status, final = repr(e).encode(), None, url
    fn = RAW / f"paperswithcode-probe-{today()}.html"
    fn.write_bytes(body)
    log("paperswithcode", "probe", url, status if status else "unreachable", 0,
        f"final URL={final}; raw={fn.name}")


if __name__ == "__main__":
    which = sys.argv[1:] or ["pwc", "arxiv", "s2", "github"]
    RAW.mkdir(parents=True, exist_ok=True)
    if not LOG.exists():
        LOG.write_text("# Search log (PROTOCOL.md section 4.3)\n\n"
                       "One line per call. Times are UTC. For GitHub the exact command is shown.\n\n"
                       "| Source | Query id | Exact string or URL | UTC time | HTTP status | Records | Note |\n"
                       "|---|---|---|---|---|---|---|\n", encoding="utf-8", newline="\n")
    for w in which:
        {"pwc": run_pwc, "arxiv": run_arxiv, "s2": run_s2, "github": run_github}[w]()
