"""E5(a) supplementary search runner (ADDENDUM.md section 3). Run once.

Sources:
  arXiv API (QA1-QA8), Semantic Scholar bulk search (QS1-QS8),
  GitHub repository search over the REST API without credentials (QG1-QG8),
  and the five named lists L1-L5 (section 3.6).
Web search (QW1-QW4) is run separately with the agent's web search tool.

Access rules (section 3.1):
  - no User-Agent is set, so every request carries urllib's default one;
  - no name, email, contact string, API key or token is sent; the gh CLI is not used;
  - calls to the same host are at least 3 seconds apart (retries included);
  - a call that still fails after 10 retries with backoff is logged as unreachable.

Raw responses go to D:/worldparts-data/survey-e5a-supplement/raw/.
One line per call is appended to search/LOG.md.
Only stdlib; the script parses text and counts.
"""
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

RAW = pathlib.Path("D:/worldparts-data/survey-e5a-supplement/raw")
HERE = pathlib.Path(__file__).resolve().parent
LOG = HERE / "LOG.md"

M = ('(abs:LLM OR abs:LLMs OR abs:"language model" OR abs:"language models" '
     'OR abs:"language agents" OR abs:VLM OR abs:VLMs)')
F = ('(cat:cs.CL OR cat:cs.AI OR cat:cs.LG OR cat:cs.SE OR cat:cs.MA OR cat:cs.CV) '
     'AND submittedDate:[202301010000 TO 202609302359]')
ARXIV_Q = {
    "QA1": '(abs:"procedurally generated" OR abs:"procedural generation" OR abs:"programmatically generated" OR abs:"programmatic generation" OR abs:"programmatically generate") AND (abs:dataset OR abs:datasets OR abs:evaluation OR abs:evaluate OR abs:tasks OR abs:"test suite" OR abs:"test set")',
    "QA2": '(abs:"rule-based generation" OR abs:"template-based generation" OR abs:"generated from templates" OR abs:"automatically constructed" OR abs:"automatic construction" OR abs:"automatically synthesized") AND (abs:benchmark OR abs:benchmarks OR abs:dataset OR abs:datasets OR abs:evaluation)',
    "QA3": '(abs:"simulator-based" OR abs:"simulation-based benchmark" OR abs:"simulation-based evaluation" OR abs:"simulation-based dataset" OR abs:"simulated data" OR abs:"simulation data" OR abs:"simulation outputs") AND (abs:benchmark OR abs:benchmarks OR abs:dataset OR abs:datasets OR abs:evaluation OR abs:tasks)',
    "QA4": '(abs:"task generator" OR abs:"task generators" OR abs:"environment generator" OR abs:"environment generators" OR abs:"instance generator" OR abs:"instance generators" OR abs:"problem generator" OR abs:"problem generators" OR abs:"question generator" OR abs:"question generators" OR abs:"data generator" OR abs:"data generators")',
    "QA5": '(abs:verifiable OR abs:verifier OR abs:verifiers OR abs:"rule-based reward" OR abs:"rule-based rewards") AND (abs:"synthetic tasks" OR abs:"synthetic environments" OR abs:"synthesized tasks" OR abs:"generated tasks" OR abs:"task synthesis" OR abs:"environment synthesis" OR abs:"data synthesis" OR abs:"synthetic data")',
    "QA6": '(abs:"reasoning environments" OR abs:"reasoning environment" OR abs:"training environments" OR abs:"RL environments" OR abs:"verifiable environments" OR abs:"synthetic environments") AND (abs:generated OR abs:generator OR abs:generators OR abs:procedural OR abs:procedurally OR abs:synthesized OR abs:scalable)',
    "QA7": '(abs:"synthetic tasks" OR abs:"synthetic task" OR abs:"synthetic dataset" OR abs:"synthetic datasets" OR abs:"synthetic evaluation" OR abs:"synthetic problems" OR abs:"fully synthetic") AND (abs:benchmark OR abs:benchmarks OR abs:evaluation OR abs:evaluate) AND (abs:generator OR abs:generators OR abs:procedural OR abs:procedurally OR abs:programmatic OR abs:programmatically OR abs:"rule-based" OR abs:template OR abs:templates OR abs:parameterized OR abs:parametric OR abs:configurable)',
    "QA8": '(abs:"configurable difficulty" OR abs:"difficulty control" OR abs:"difficulty-controllable" OR abs:"controllable complexity" OR abs:"tunable complexity" OR abs:"scalable complexity" OR abs:"controlled complexity" OR abs:"complexity levels" OR abs:"arbitrary difficulty" OR abs:"unlimited instances" OR abs:"infinitely many" OR abs:"arbitrarily many") AND (abs:generated OR abs:generator OR abs:generators OR abs:synthetic OR abs:synthesized OR abs:procedural)',
}

SM = '(LLM | LLMs | "language model" | "language models" | "language agents" | VLM | VLMs)'
SS_Q = {
    "QS1": '("procedurally generated" | "procedural generation" | "programmatically generated" | "programmatic generation" | "programmatically generate") + (dataset | datasets | evaluation | evaluate | tasks | "test suite" | "test set")',
    "QS2": '("rule-based generation" | "template-based generation" | "generated from templates" | "automatically constructed" | "automatic construction" | "automatically synthesized") + (benchmark | benchmarks | dataset | datasets | evaluation)',
    "QS3": '("simulator-based" | "simulation-based benchmark" | "simulation-based evaluation" | "simulation-based dataset" | "simulated data" | "simulation data" | "simulation outputs") + (benchmark | benchmarks | dataset | datasets | evaluation | tasks)',
    "QS4": '("task generator" | "task generators" | "environment generator" | "environment generators" | "instance generator" | "instance generators" | "problem generator" | "problem generators" | "question generator" | "question generators" | "data generator" | "data generators")',
    "QS5": '(verifiable | verifier | verifiers | "rule-based reward" | "rule-based rewards") + ("synthetic tasks" | "synthetic environments" | "synthesized tasks" | "generated tasks" | "task synthesis" | "environment synthesis" | "data synthesis" | "synthetic data")',
    "QS6": '("reasoning environments" | "reasoning environment" | "training environments" | "RL environments" | "verifiable environments" | "synthetic environments") + (generated | generator | generators | procedural | procedurally | synthesized | scalable)',
    "QS7": '("synthetic tasks" | "synthetic task" | "synthetic dataset" | "synthetic datasets" | "synthetic evaluation" | "synthetic problems" | "fully synthetic") + (benchmark | benchmarks | evaluation | evaluate) + (generator | generators | procedural | procedurally | programmatic | programmatically | "rule-based" | template | templates | parameterized | parametric | configurable)',
    "QS8": '("configurable difficulty" | "difficulty control" | "difficulty-controllable" | "controllable complexity" | "tunable complexity" | "scalable complexity" | "controlled complexity" | "complexity levels" | "arbitrary difficulty" | "unlimited instances" | "infinitely many" | "arbitrarily many") + (generated | generator | generators | synthetic | synthesized | procedural)',
}

GH_SUFFIX = " in:name,description,readme created:2023-01-01..2026-09-30"
GH_Q = {
    "QG1": '"programmatically generated" LLM',
    "QG2": '"procedurally generated" dataset LLM',
    "QG3": '"environment generator" LLM',
    "QG4": '"reasoning environments" LLM',
    "QG5": '"synthetic tasks" LLM',
    "QG6": '"rule-based generation" LLM',
    "QG7": '"simulation-based" benchmark LLM',
    "QG8": 'verifiable generator LLM',
}

LISTS = {
    "L1": ("MLGroupJLU/LLM-eval-survey", "README.md"),
    "L2": ("onejune2018/Awesome-LLM-Eval", "README.md"),
    "L3": ("zhangxjohn/LLM-Agent-Benchmark-List", "README.md"),
    "L4": ("TsinghuaC3I/Awesome-RL-for-LRMs", "README.md"),
    "L5": ("lyy1994/awesome-data-contamination", "README.md"),
}

_last_call = {}  # host -> monotonic time of the last call


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def log(source, qid, sent, status, n, note=""):
    sent = sent.replace("|", "\\|")
    note = str(note).replace("|", "\\|")
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"| {source} | {qid} | `{sent}` | {now()} | {status} | {n} | {note} |\n")


def pace(url):
    """Keep calls to the same host at least 3 seconds apart."""
    host = urllib.parse.urlsplit(url).hostname
    last = _last_call.get(host)
    if last is not None:
        gap = time.monotonic() - last
        if gap < 3.0:
            time.sleep(3.0 - gap)
    _last_call[host] = time.monotonic()


def http_get(url, accept=None, github=False):
    """GET with up to 10 retries and exponential backoff; no User-Agent is set (urllib default).

    Returns (status, body, retries, notes, final_url, headers).
    For GitHub, a rate-limit answer makes the runner wait for the reset; the wait is noted
    and does not count as a retry.
    """
    notes = []
    retries = 0
    waits = 0
    while True:
        headers = {"Accept": accept} if accept else {}
        req = urllib.request.Request(url, headers=headers)
        pace(url)
        err = None
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
                return r.status, body, retries, notes, r.geturl(), dict(r.headers)
        except urllib.error.HTTPError as e:
            body = e.read()
            hdr = dict(e.headers or {})
            err = f"HTTP {e.code}"
            if github and e.code in (403, 429) and waits < 6:
                remaining = hdr.get("X-RateLimit-Remaining") or hdr.get("x-ratelimit-remaining")
                reset = hdr.get("X-RateLimit-Reset") or hdr.get("x-ratelimit-reset")
                retry_after = hdr.get("Retry-After") or hdr.get("retry-after")
                if retry_after or remaining == "0":
                    if retry_after:
                        wait = int(retry_after) + 1
                    else:
                        wait = max(1, int(reset) - int(time.time()) + 2)
                    wait = min(wait, 3700)
                    notes.append(f"rate limit (HTTP {e.code}, remaining={remaining}); waited {wait}s for reset")
                    waits += 1
                    time.sleep(wait)
                    continue
            if e.code not in (429, 500, 502, 503, 504):
                return e.code, body, retries, notes, url, hdr
        except Exception as e:  # network errors
            err = repr(e)[:160]
        if retries >= 10:
            notes.append(f"unreachable after 10 retries: {err}")
            return None, b"", retries, notes, url, {}
        wait = min(5 * 2 ** retries, 120)
        notes.append(f"retry {retries + 1} after {err}, backoff {wait}s")
        retries += 1
        time.sleep(wait)


def run_arxiv():
    ns = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/"}
    for qid, q in ARXIV_Q.items():
        full = f"{q} AND {M} AND {F}"
        start = 0
        while True:
            params = {"search_query": full, "start": start, "max_results": 500}
            url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
            notes_all = []
            # arXiv sometimes returns a short page while totalResults says more; such pages are retried too
            for tries in range(11):
                status, body, att, notes, _, _ = http_get(url)
                notes_all += notes
                n, total = -1, -1
                if status == 200:
                    root = ET.fromstring(body)
                    n = len(root.findall("a:entry", ns))
                    total = int(root.find("os:totalResults", ns).text)
                    if n < 500 and start + n < total and tries < 10:
                        log("arxiv", qid, url, status, n,
                            f"short page ({n}) while totalResults={total}; page retried ({tries + 1})")
                        time.sleep(min(5 * 2 ** tries, 120))
                        continue
                break
            fn = RAW / f"arxiv-{qid}-{today()}-start{start:05d}.xml"
            fn.write_bytes(body)
            log("arxiv", qid, url, status if status else "unreachable", n,
                f"totalResults={total}; {'; '.join(notes_all) or 'retries=0'}; raw={fn.name}")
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
            status, body, att, notes, _, _ = http_get(url)
            fn = RAW / f"s2-{qid}-{today()}-page{page:03d}.json"
            fn.write_bytes(body)
            n, total = -1, -1
            if status == 200:
                d = json.loads(body)
                n = len(d.get("data") or [])
                total = d.get("total")
                token = d.get("token")
            log("semanticscholar", qid, url, status if status else "unreachable", n,
                f"total={total}; {'; '.join(notes) or 'retries=0'}; raw={fn.name}")
            if status != 200 or not token:
                break
            page += 1


def run_github():
    for qid, q in GH_Q.items():
        params = {"q": q + GH_SUFFIX, "per_page": 100}
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(params)
        status, body, att, notes, _, hdr = http_get(url, accept="application/vnd.github+json", github=True)
        fn = RAW / f"github-{qid}-{today()}-000.json"
        fn.write_bytes(body)
        n, total, inc = -1, -1, ""
        if status == 200:
            d = json.loads(body)
            n, total, inc = len(d.get("items", [])), d.get("total_count"), d.get("incomplete_results")
        rl = hdr.get("X-RateLimit-Remaining") or hdr.get("x-ratelimit-remaining")
        log("github", qid, url, status if status else "unreachable", n,
            f"total_count={total}; incomplete_results={inc}; first page of 100 kept; "
            f"ratelimit_remaining={rl}; {'; '.join(notes) or 'retries=0'}; raw={fn.name}")


def run_lists():
    for lid, (repo, path) in LISTS.items():
        # 1. default branch
        url = f"https://api.github.com/repos/{repo}"
        status, body, att, notes, final, hdr = http_get(url, accept="application/vnd.github+json", github=True)
        fn = RAW / f"list-{lid}-{today()}-repo.json"
        fn.write_bytes(body)
        if status != 200:
            log("list", lid, url, status if status else "unreachable", 0,
                f"repository not reachable: logged as UNREACHABLE, nothing replaces it; "
                f"{'; '.join(notes)}; raw={fn.name}")
            continue
        d = json.loads(body)
        full_name, branch = d["full_name"], d["default_branch"]
        rename = ""
        if full_name.lower() != repo.lower() or final != url:
            rename = f"RENAMED/redirected: {repo} -> {full_name} (final URL {final}); followed; "
        log("list", lid, url, status, 0,
            f"{rename}default_branch={branch}; full_name={full_name}; {'; '.join(notes) or 'retries=0'}; raw={fn.name}")
        # 2. HEAD commit of the default branch
        url = f"https://api.github.com/repos/{full_name}/commits/{urllib.parse.quote(branch, safe='')}"
        status, body, att, notes, final, hdr = http_get(url, accept="application/vnd.github+json", github=True)
        fn = RAW / f"list-{lid}-{today()}-commit.json"
        fn.write_bytes(body)
        if status != 200:
            log("list", lid, url, status if status else "unreachable", 0,
                f"commit not reachable: logged as UNREACHABLE; {'; '.join(notes)}; raw={fn.name}")
            continue
        c = json.loads(body)
        sha = c["sha"]
        cdate = (c.get("commit") or {}).get("committer", {}).get("date", "")
        log("list", lid, url, status, 0,
            f"HEAD commit={sha}; commit date={cdate}; {'; '.join(notes) or 'retries=0'}; raw={fn.name}")
        # 3. the file at that commit
        url = f"https://raw.githubusercontent.com/{full_name}/{sha}/{path}"
        status, body, att, notes, final, hdr = http_get(url)
        fn = RAW / f"list-{lid}-{today()}.md"
        if status != 200:
            fn = RAW / f"list-{lid}-{today()}-missing.txt"
            fn.write_bytes(body)
            log("list", lid, url, status if status else "unreachable", 0,
                f"file missing: logged as UNREACHABLE, nothing replaces it; {'; '.join(notes)}; raw={fn.name}")
            continue
        fn.write_bytes(body)
        log("list", lid, url, status, len(body.decode("utf-8", "replace").splitlines()),
            f"commit={sha}; records column here = lines in file (entries are counted by build_records.py); "
            f"{'; '.join(notes) or 'retries=0'}; raw={fn.name}")


if __name__ == "__main__":
    which = sys.argv[1:] or ["arxiv", "s2", "github", "lists"]
    RAW.mkdir(parents=True, exist_ok=True)
    if not LOG.exists():
        LOG.write_text("# Search log (ADDENDUM.md section 3.8)\n\n"
                       "One line per call. Times are UTC. Every request uses its tool's default User-Agent "
                       "(Python urllib for the scripts) and carries no name, contact detail, key or token. "
                       "GitHub is called through its REST API without credentials.\n\n"
                       "| Source | Query or list id | Exact string, URL or command | UTC time | HTTP status | Records | Note (waits, retries) |\n"
                       "|---|---|---|---|---|---|---|\n", encoding="utf-8", newline="\n")
    for w in which:
        {"arxiv": run_arxiv, "s2": run_s2, "github": run_github, "lists": run_lists}[w]()
