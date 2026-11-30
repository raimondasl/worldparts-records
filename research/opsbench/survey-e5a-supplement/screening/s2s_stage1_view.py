"""S2s: build the stage-1 view for the drawn check groups (ADDENDUM section 6).

For each drawn group: every record's title, source, date, ids, categories, venue, comment and
abstract; for list records, the entry text, heading and other links; for GitHub-only groups, the
description and the first 100 lines of the README with badges, images and HTML tags removed.
Reads only this round's search outputs. Writes a plain-text view to D:.
Run from the repository root with CPython 3.12: python s2s_stage1_view.py <draw-stdout.json>
"""
import collections, json, pathlib, re, sys

DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
OUT = DATA / "screening-S2s"
GH_REPO_RE = re.compile(r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.I)

IMG_LINKED = re.compile(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)")
IMG = re.compile(r"!\[[^\]]*\]\([^)]*\)")
REF_IMG = re.compile(r"!\[[^\]]*\]\[[^\]]*\]")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
HTML_TAG = re.compile(r"</?[A-Za-z][^>]*>")
BADGE_HOSTS = ("img.shields.io", "badge.fury.io")


def clean_readme(text):
    text = HTML_COMMENT.sub("", text)
    text = IMG_LINKED.sub("", text)
    text = IMG.sub("", text)
    text = REF_IMG.sub("", text)
    text = HTML_TAG.sub("", text)
    lines = []
    for ln in text.splitlines():
        if any(h in ln for h in BADGE_HOSTS) and ln.strip().startswith("["):
            continue  # reference-style badge definitions
        lines.append(ln.rstrip())
    return "\n".join(lines[:100])


def readme_for(repo_url):
    m = GH_REPO_RE.match(repo_url or "")
    if not m:
        return None
    stem = f"{m.group(1)}__{re.sub(r'[.]git$', '', m.group(2), flags=re.I)}".lower()
    hits = sorted((DATA / "readmes").glob(stem + ".*"))
    if not hits:
        return "(README not fetched)"
    p = hits[0]
    if p.name.endswith(".none.txt"):
        return p.read_text(encoding="utf-8").strip()
    return clean_readme(p.read_bytes().decode("utf-8", "replace"))


def main():
    draw = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    ids = draw["check"]
    recs = collections.defaultdict(list)
    for line in (DATA / "records-full.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        recs[r["dedup_group"]].append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for i, g in enumerate(sorted(ids)):
        rs = sorted(recs[g], key=lambda r: r["record_id"])
        out.append(f"=== [{i + 1}] GROUP {g} ({len(rs)} records)")
        gh_only = not any(r["arxiv_id"] or r["doi"] or r["source"] in ("arxiv", "semanticscholar") for r in rs)
        abstract_shown = set()
        for r in rs:
            out.append(f"-- {r['record_id']} | {r['source']} | {','.join(r['query_ids'])} | date {r['first_version_date']}"
                       f" | arxiv {r['arxiv_id'] or '-'} | doi {r['doi'] or '-'}")
            out.append(f"   TITLE: {r['title']}")
            if r.get("arxiv_meta_title") and r["arxiv_meta_title"] != r["title"]:
                out.append(f"   ARXIV TITLE: {r['arxiv_meta_title']}")
            cats = r.get("categories") or r.get("arxiv_categories")
            if cats:
                out.append(f"   CATS: {','.join(cats)}")
            com = r.get("comment") or r.get("arxiv_comment")
            if com:
                out.append(f"   COMMENT: {com}")
            if r.get("venue"):
                out.append(f"   VENUE: {r['venue']}")
            if r.get("repo_url"):
                out.append(f"   REPO: {r['repo_url']}")
            if r["source"] == "github":
                out.append(f"   LANG: {r.get('language')} | STARS: {r.get('stars')} | HOMEPAGE: {r.get('homepage')}")
            if r["source"] == "list":
                out.append(f"   LIST HEADING: {r.get('entry_heading')}")
                out.append(f"   ENTRY: {r.get('entry_text')}")
                if r.get("other_links"):
                    out.append(f"   OTHER LINKS: {' '.join(r['other_links'])}")
            ab = (r.get("abstract") or "").strip()
            if ab and ab not in abstract_shown:
                label = "DESCRIPTION" if r["source"] == "github" else "ABSTRACT"
                out.append(f"   {label}: {ab}")
                abstract_shown.add(ab)
        if gh_only:
            done = set()
            for r in rs:
                rd = readme_for(r.get("repo_url"))
                if rd is not None and r.get("repo_url", "").lower() not in done:
                    done.add(r.get("repo_url", "").lower())
                    out.append(f"   README (first 100 lines, cleaned) of {r['repo_url']}:")
                    out.extend("   | " + ln for ln in rd.splitlines())
        out.append("")
    (OUT / "stage1-check-view.txt").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("groups:", len(ids), "lines:", len(out))


if __name__ == "__main__":
    main()
