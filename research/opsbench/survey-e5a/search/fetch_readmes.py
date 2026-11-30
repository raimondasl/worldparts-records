"""Fetch the README (first 100 lines kept) of every GitHub record, for stage-1 screening (PROTOCOL 6)."""
import json, pathlib, subprocess, time
RAW = pathlib.Path("D:/worldparts-data/survey-e5a")
out = RAW / "readmes"
recs = [json.loads(l) for l in (RAW / "records-full.jsonl").read_text(encoding="utf-8").splitlines()]
for r in recs:
    if r["source"] != "github":
        continue
    fn = out / (r["title"].replace("/", "__") + ".md")
    if fn.exists():
        continue
    for attempt in range(4):
        p = subprocess.run(["gh", "api", f"repos/{r['title']}/readme", "-H", "Accept: application/vnd.github.raw"],
                           capture_output=True)
        if p.returncode == 0 or b"404" in p.stderr:
            break
        time.sleep(5 * 2 ** attempt)
    txt = p.stdout.decode("utf-8", "replace") if p.returncode == 0 else f"(no README: {p.stderr.decode('utf-8','replace').strip()[:120]})"
    fn.write_text("\n".join(txt.splitlines()[:100]), encoding="utf-8")
print("done", len(list(out.glob("*.md"))))
