"""Sampling-step fetcher (E5(a) supplement, step 5).

Public pages only, default urllib User-Agent, no credentials, no identity
headers. Same-host calls at least 3.2 s apart (state kept on disk across runs).
Usage: python fetch.py <tsv>   where each line is  <url>\t<out file name>
Appends one line per call to LOG.md next to this script.
"""
import hashlib, json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
STATE = os.path.join(HERE, ".host-times.json")
LOG = os.path.join(HERE, "LOG.md")
GAP = 3.2

def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def load_state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except Exception:
        return {}

def log(line):
    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")

def gitls(url, out):
    import subprocess
    host = urlparse(url).netloc
    state = load_state()
    wait = GAP - (time.time() - state.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    t = now()
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    r = subprocess.run(["git", "-c", "credential.helper=", "ls-remote", "--symref", url, "HEAD", "refs/tags/*"],
                       capture_output=True, env=env, timeout=120)
    state = load_state(); state[host] = time.time()
    with open(STATE, "w") as f:
        json.dump(state, f)
    body = r.stdout
    path = os.path.join(RAW, out)
    with open(path, "wb") as f:
        f.write(body)
    sha = hashlib.sha256(body).hexdigest()
    note = "git ls-remote --symref HEAD refs/tags/*, no credential helper" + ("" if r.returncode == 0 else f"; exit {r.returncode}: {r.stderr.decode(errors='replace').strip()[:200]}")
    log(f"| {t} | {url} | git exit {r.returncode} | {len(body)} B | raw/{out} | {sha} | {note} |")
    print(r.returncode, len(body), out)

def fetch(url, out):
    if url.startswith("gitls:"):
        return gitls(url[6:], out)
    host = urlparse(url).netloc
    state = load_state()
    wait = GAP - (time.time() - state.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    for attempt in range(1, 11):
        t = now()
        status, body, note = None, b"", ""
        try:
            with urllib.request.urlopen(urllib.request.Request(url), timeout=60) as r:
                status, body = r.status, r.read()
                if r.geturl() != url:
                    note = f"redirect -> {r.geturl()}"
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read()
            if e.code == 403 and e.headers.get("X-RateLimit-Remaining") == "0":
                reset = int(e.headers.get("X-RateLimit-Reset", "0"))
                note = f"rate limit; reset {reset}"
        except Exception as e:
            note = f"error {type(e).__name__}: {e}"
        state = load_state(); state[host] = time.time()
        with open(STATE, "w") as f:
            json.dump(state, f)
        if status == 200 or status == 404:
            break
        log(f"| {t} | {url} | {status} | retry {attempt} | {note} |")
        if "rate limit" in note:
            reset = int(note.split("reset ")[1])
            time.sleep(max(5, reset - time.time() + 5))
        else:
            time.sleep(min(60, 3 * 2 ** attempt))
    path = os.path.join(RAW, out)
    with open(path, "wb") as f:
        f.write(body)
    sha = hashlib.sha256(body).hexdigest()
    log(f"| {t} | {url} | {status} | {len(body)} B | raw/{out} | {sha} | {note} |")
    print(status, len(body), out, note)

if __name__ == "__main__":
    if not os.path.exists(LOG):
        log("# Sampling-step fetch log (E5(a) supplement, step 5)\n\n| UTC | URL | status | size | file | SHA-256 | note |\n|---|---|---|---|---|---|---|")
    with open(sys.argv[1], encoding="utf-8") as f:
        for line in f:
            if line.strip():
                url, out = line.rstrip("\n").split("\t")
                fetch(url, out)
