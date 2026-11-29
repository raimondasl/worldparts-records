"""Stage-1 screening view for screener S1s (ADDENDUM.md section 6, "What the screener sees").

Builds, for every deduplication group left after the record-level overlap step, the text the
screener reads at stage 1:
- papers: title(s) and abstract;
- GitHub-only groups: the repository description and the first 100 lines of the README, with
  badges, images and HTML tags removed (blank lines are dropped for display; nothing else is cut);
- list records: also the entry's heading, text and other links.
It also prints the first-version date, the sources and the query or list ids.

Reads only this round's search outputs (records-full.jsonl, groups-after-overlap.json, readmes/).
Writes batch files to D:/worldparts-data/survey-e5a-supplement/screening-S1s/view/.
It makes no decision. Only stdlib. Run: uv run --no-project --python 3.12 python s1s_stage1_view.py
"""
import collections
import json
import pathlib
import re

DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
OUT = DATA / "screening-S1s" / "view"
BATCH_CHARS = 60000  # a batch closes once it holds this many characters
GH_REPO_RE = re.compile(r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.I)

IMG_MD = re.compile(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)|!\[[^\]]*\]\([^)]*\)")
HTML_TAG = re.compile(r"<[^>]+>")
RST_IMG = re.compile(r"^\s*\.\.\s+(\|[^|]+\|\s+)?(image|figure)::", re.I)
RST_OPT = re.compile(r"^\s+:(target|alt|width|height|align|scale):", re.I)
BADGE_HOSTS = ("img.shields.io", "badge.fury.io", "badgen.net")


def clean_readme(text):
    lines = text.splitlines()[:100]
    out = []
    for ln in lines:
        if RST_IMG.match(ln) or RST_OPT.match(ln):
            continue
        ln = IMG_MD.sub("", ln)
        ln = HTML_TAG.sub("", ln)
        if any(h in ln for h in BADGE_HOSTS) and len(ln.strip()) < 300 and ln.strip().startswith(("[", "|")):
            continue
        if ln.strip():
            out.append(ln.rstrip())
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    left = json.loads((DATA / "groups-after-overlap.json").read_text(encoding="utf-8"))
    recs = [json.loads(l) for l in (DATA / "records-full.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = collections.defaultdict(list)
    for r in recs:
        groups[r["dedup_group"]].append(r)
    left = sorted(left)
    rendered = []
    for g in left:
        if True:
            rs =sorted(groups[g], key=lambda r: r["record_id"])
            srcs = sorted(set(r["source"] for r in rs))
            qids = []
            for r in rs:
                q = r["query_ids"]
                if isinstance(q, str):
                    q = q.strip("[]").replace("'", "").split(", ")
                qids += q
            dates = sorted(r["first_version_date"] for r in rs if r.get("first_version_date"))
            arx = sorted(set(r["arxiv_id"] for r in rs if r.get("arxiv_id")))
            dois = sorted(set(r["doi"] for r in rs if r.get("doi")))
            repos = sorted(set(r["repo_url"] for r in rs if r.get("repo_url")))
            head = (f"### {g} | date {dates[0] if dates else '?'} | {'+'.join(srcs)} | "
                    f"{','.join(sorted(set(qids)))} | arxiv {','.join(arx) or '-'} | doi {','.join(dois) or '-'} | "
                    f"repo {','.join(repos) or '-'}")
            lines = [head]
            titles = []
            for r in rs:
                for t in (r.get("arxiv_meta_title"), r.get("title")):
                    if t and t not in titles and not (r["source"] == "github" and t == r.get("title") and False):
                        titles.append(t)
            # one title line per distinct title (GitHub owner/repo titles kept as the repo name)
            for t in titles[:4]:
                lines.append(f"T: {t}")
            cats = sorted(set(c for r in rs for c in (r.get("categories") or [])))
            venue = sorted(set(r.get("venue") for r in rs if r.get("venue")))
            if cats or venue:
                lines.append(f"meta: cats {','.join(cats)} | venue {'; '.join(venue)}")
            comments = sorted(set((r.get("comment") or r.get("arxiv_comment") or "") for r in rs) - {""})
            if comments:
                lines.append("comment: " + " / ".join(comments)[:300])
            paper_abs = ""
            for pref in ("arxiv", "semanticscholar", "list", "web"):
                for r in rs:
                    if r["source"] == pref and r.get("abstract") and len(r["abstract"]) > len(paper_abs):
                        paper_abs = r["abstract"]
                if paper_abs:
                    break
            if paper_abs:
                lines.append("ABS: " + re.sub(r"\s+", " ", paper_abs).strip())
            for r in rs:
                if r["source"] == "list":
                    lines.append(f"LIST {r['record_id']} [{r.get('entry_heading','')}]: "
                                 + re.sub(r"\s+", " ", r.get("entry_text", ""))[:700])
                    ol = r.get("other_links")
                    if ol and ol != "[]":
                        lines.append("  other links: " + str(ol)[:500])
                if r["source"] == "web":
                    lines.append(f"WEB {r['record_id']}: {r.get('title','')} <{r.get('url','')}>")
            gh_only = srcs == ["github"] or (not arx and not dois and not paper_abs and
                                             all(s in ("github", "list", "web") for s in srcs))
            for r in rs:
                if r["source"] == "github":
                    lines.append(f"GH {r['record_id']} created {r.get('first_version_date','')} stars {r.get('stars','')} "
                                 f"lang {r.get('language','')} home {r.get('homepage','') or '-'}")
                    lines.append("DESC: " + (r.get("abstract") or "(none)"))
            if gh_only:
                for repo in repos:
                    m = GH_REPO_RE.match(repo)
                    if not m:
                        continue
                    stem = f"{m.group(1)}__{re.sub(r'[.]git$', '', m.group(2), flags=re.I)}".lower()
                    files = list((DATA / "readmes").glob(stem + ".*"))
                    if not files:
                        lines.append(f"README {repo}: (not fetched)")
                        continue
                    f = files[0]
                    if f.name.endswith(".none.txt"):
                        lines.append(f"README {repo}: (none found)")
                        continue
                    txt = f.read_text(encoding="utf-8", errors="replace")
                    cl = clean_readme(txt)
                    lines.append(f"README {repo} (first 100 lines, cleaned, {len(cl)} non-blank):")
                    lines += ["  | " + ln for ln in cl]
            rendered.append((g, "\n".join(lines)))
    for old in OUT.glob("batch-*.txt"):
        old.unlink()
    index, cur = [], []

    def flush():
        name = f"batch-{len(index):03d}.txt"
        (OUT / name).write_text("\n\n".join(t for _, t in cur) + "\n", encoding="utf-8")
        index.append({"batch": name, "first": cur[0][0], "last": cur[-1][0], "n": len(cur),
                      "groups": [g for g, _ in cur]})
        cur.clear()

    for g, text in rendered:
        if cur and sum(len(t) for _, t in cur) + len(text) > BATCH_CHARS:
            flush()
        cur.append((g, text))
    if cur:
        flush()
    (OUT / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    print("groups", len(left), "batches", len(index))


if __name__ == "__main__":
    main()
