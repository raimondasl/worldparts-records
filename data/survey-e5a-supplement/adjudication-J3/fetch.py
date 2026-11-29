"""J3 step 8 fetcher: opens only sources the coders cite, at the pinned versions.
Default urllib User-Agent, no credentials, no identifying headers.
Same-host calls at least 3.2 s apart. One line per request in fetch-log.tsv.
Usage: python fetch.py <name>=<url> [<name>=<url> ...]
"""
import sys, time, urllib.request, urllib.error, hashlib, datetime
from urllib.parse import urlparse
from pathlib import Path

OUT = Path(__file__).parent / "raw"
LOG = Path(__file__).parent / "fetch-log.tsv"
last = {}
for arg in sys.argv[1:]:
    name, url = arg.split("=", 1)
    host = urlparse(url).netloc
    wait = 3.2 - (time.time() - last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    t = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    status, n, sha = "", 0, ""
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            body = r.read()
            status = str(r.status)
        (OUT / name).write_bytes(body)
        n, sha = len(body), hashlib.sha256(body).hexdigest()
    except urllib.error.HTTPError as e:
        status = f"HTTP {e.code}"
    except Exception as e:
        status = f"ERR {type(e).__name__}: {e}"
    last[host] = time.time()
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"{t}\t{name}\t{url}\t{status}\t{n}\t{sha}\n")
    print(t, name, status, n)
