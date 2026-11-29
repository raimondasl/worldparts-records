"""Check that repositories named in S1's stage-2 decisions are public and hold code (read-only gh api calls).

Reads 'VERIFY gh:owner/repo' and 'VERIFY <url>' markers from the S1 decisions file, records repo metadata and the
top-level file listing in D:/worldparts-data/survey-e5a/stage2/verify.json. Already-checked entries are skipped.
"""
import json, pathlib, re, subprocess, time, urllib.request

DEC = pathlib.Path("D:/worldparts-data/survey-e5a/s1/stage2-decisions.txt")
OUT = pathlib.Path("D:/worldparts-data/survey-e5a/stage2/verify.json")
done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8")
    return (json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None), r.stderr[:200]

for line in DEC.read_text(encoding="utf-8").splitlines():
    parts = line.split("|")
    if len(parts) < 10: continue
    for m in re.finditer(r"VERIFY (gh:[\w.-]+/[\w.-]+|[\w.-]+\.[a-z]{2,}/[^\s;,)]*)", parts[9]):
        key = m.group(1)
        if key in done: continue
        rec = {"group": parts[0]}
        if key.startswith("gh:"):
            full = key[3:]
            meta, err = gh(f"repos/{full}")
            if meta is None:
                rec["status"] = "not found or not readable: " + err.strip()
            else:
                rec.update({k: meta.get(k) for k in ("full_name", "private", "archived", "created_at", "pushed_at", "size", "default_branch", "html_url")})
                rec["license"] = (meta.get("license") or {}).get("spdx_id")
                ls, _ = gh(f"repos/{full}/contents")
                if isinstance(ls, list):
                    rec["top"] = [(x["name"], x["type"]) for x in ls][:60]
                tree, _ = gh(f"repos/{full}/git/trees/{meta.get('default_branch')}?recursive=1")
                if isinstance(tree, dict):
                    files = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"]
                    rec["n_files"] = len(files)
                    rec["n_code"] = sum(1 for f in files if re.search(r"\.(py|ipynb|js|ts|rs|go|java|cpp|c|jl|sh|lean|dfy)$", f))
                    rec["truncated"] = tree.get("truncated")
                    rec["sample_code"] = [f for f in files if re.search(r"\.(py|rs|js|ts|go|jl|lean|dfy|cpp)$", f)][:25]
                rec["status"] = "ok"
            time.sleep(1)
        else:
            url = "https://" + key
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "worldparts-e5a-survey/1.0"}), timeout=60) as r:
                    body = r.read(400000).decode("utf-8", "replace")
                    rec.update({"status": f"http {r.status}", "final_url": r.geturl(),
                                "links": sorted(set(re.findall(r"https?://(?:github\.com|gitlab[\w.-]*|huggingface\.co|zenodo\.org)/[^\s\"'<>)]+", body)))[:20],
                                "login_wall": bool(re.search(r"(?i)sign in to|log in to continue|password", body[:20000]))})
            except Exception as e:
                rec["status"] = f"error {e}"
            time.sleep(2)
        done[key] = rec
        OUT.write_text(json.dumps(done, indent=1), encoding="utf-8")
        print(key, rec.get("status"), rec.get("n_code"), flush=True)
print("checked", len(done))
