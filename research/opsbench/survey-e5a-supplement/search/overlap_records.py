"""Record-level overlap with the main frame, before stage 1 (ADDENDUM.md section 4.1).

The main frame, read from commit 805f62a with `git show` (hashes checked against ADDENDUM section 2):
  - every record in the main search/records.csv;
  - every benchmark id in the main screening/stage2-final.csv, columns benchmark_id,
    S1_benchmark_id, S2_benchmark_id and merged_into (only these columns and dedup_group,
    record_ids are read; ADDENDUM section 8);
  - every id in the main sample/eligible.txt.

Keys (ADDENDUM 3.8 and 4.1): arXiv id (including arXiv DOIs and arXiv URLs), DOI, normalised
title (at least 20 characters), and repository. The repository key is used only for this
round's groups that carry neither an arXiv id nor a DOI. Benchmark ids give keys by prefix:
arxiv: -> arXiv id, doi: -> DOI, gh: -> repository (a "#name" suffix is dropped); url: ids give
no key.

Outputs:
  search/overlap-records.csv   one row per (this round's group, matched main item, key);
  D:/worldparts-data/survey-e5a-supplement/groups-after-overlap.json  (the groups left for stage 1);
  printed counts.
Only stdlib; parses text and counts.
"""
import collections
import csv
import hashlib
import io
import json
import pathlib
import re
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
MAIN_COMMIT = "805f62a"
PINS = {
    "search/records.csv": "52978ae8959fd08993ca56cc71712a286b6727576542ccf8f6ae3c717ffaffac",
    "screening/stage2-final.csv": "0e1335c23240d887e8526127d07467b78d46f4943bcd05cc7c54da8c73ab4280",
    "sample/eligible.txt": "043470bfa0a103a512e15d796b5f0c6d0163ec83b8b7d6635f5d7c3c13fb6beb",
}
STAGE2_COLS = ["dedup_group", "record_ids", "benchmark_id", "S1_benchmark_id", "S2_benchmark_id", "merged_into"]
ARX_RE = re.compile(r"(?:arxiv\.org/(?:abs|pdf|html|format)/|papers\.cool/arxiv/|huggingface\.co/papers/|"
                    r"emergentmind\.com/papers/|alphaxiv\.org/(?:overview|abs|pdf)/|"
                    r"arxiv-vanity\.com/papers/)(\d{4}\.\d{4,5})", re.I)
ARX_DOI_RE = re.compile(r"^10\.48550/arxiv\.(\d{4}\.\d{4,5})", re.I)
GH_REPO_RE = re.compile(r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.I)
SITE_ONLY = re.compile(r"^(www\.)?[a-z0-9.-]+\.[a-z]{2,}$", re.I)


def main_file(path):
    blob = subprocess.run(["git", "-C", str(REPO), "show", f"{MAIN_COMMIT}:opsbench/survey-e5a/{path}"],
                          capture_output=True, check=True).stdout
    h = hashlib.sha256(blob).hexdigest()
    if h != PINS[path]:
        raise SystemExit(f"STOP: {path} reads back with SHA-256 {h}, not the pinned {PINS[path]}")
    return blob.decode("utf-8")


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def gh_repo(u):
    m = GH_REPO_RE.match(u or "")
    if not m:
        return ""
    return f"github.com/{m.group(1).lower()}/{re.sub(r'[.]git$', '', m.group(2).lower())}"


def arxiv_keys(arxiv_id, doi, url):
    ks = set()
    if arxiv_id:
        ks.add(re.sub(r"v\d+$", "", arxiv_id))
    m = ARX_DOI_RE.match((doi or "").lower())
    if m:
        ks.add(m.group(1))
    m = ARX_RE.search(url or "")
    if m:
        ks.add(m.group(1))
    return ks


def main():
    # ---- main frame keys
    mk = {"arxiv": collections.defaultdict(set), "doi": collections.defaultdict(set),
          "title": collections.defaultdict(set), "repo": collections.defaultdict(set)}
    mrec = {}
    for r in csv.DictReader(io.StringIO(main_file("search/records.csv"))):
        item = f"main record {r['record_id']} ({r['dedup_group']})"
        mrec[r["record_id"]] = r
        for a in arxiv_keys(r["arxiv_id"], r["doi"], r["url"]):
            mk["arxiv"][a].add(item)
        if r["doi"]:
            mk["doi"][r["doi"].lower()].add(item)
        if r["source"] != "github":
            t = norm_title(r["title"])
            if len(t) >= 20 and not SITE_ONLY.match(r["title"].strip()):
                mk["title"][t].add(item)
        for u in (r["repo_url"], r["url"]):
            g = gh_repo(u)
            if g:
                mk["repo"][g].add(item)
    n_main_records = len(mrec)

    ids = set()
    rd = csv.DictReader(io.StringIO(main_file("screening/stage2-final.csv")))
    n_stage2 = 0
    for r in rd:
        n_stage2 += 1
        for c in ("benchmark_id", "S1_benchmark_id", "S2_benchmark_id", "merged_into"):
            for v in re.split(r"[;,\s]+", r.get(c) or ""):
                if v.strip():
                    ids.add(("stage2-final:" + c, v.strip()))
    elig = [l.strip() for l in main_file("sample/eligible.txt").splitlines() if l.strip()]
    for v in elig:
        ids.add(("eligible.txt", v))
    no_key_ids = set()
    for src, v in sorted(ids):
        base = v.split("#", 1)[0]
        item = f"main benchmark id {v} ({src})"
        if base.startswith("arxiv:"):
            mk["arxiv"][re.sub(r"v\d+$", "", base[6:])].add(item)
        elif base.startswith("doi:"):
            d = base[4:].lower()
            mk["doi"][d].add(item)
            m = ARX_DOI_RE.match(d)
            if m:
                mk["arxiv"][m.group(1)].add(item)
        elif base.startswith("gh:"):
            mk["repo"]["github.com/" + base[3:].lower().rstrip("/")].add(item)
        else:
            no_key_ids.add(v)

    # ---- this round's groups
    recs = [json.loads(l) for l in (DATA / "records-full.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = collections.defaultdict(list)
    for r in recs:
        groups[r["dedup_group"]].append(r)

    rows = []
    overlap = {}
    for g in sorted(groups):
        rs = groups[g]
        keys = {"arxiv": set(), "doi": set(), "title": set(), "repo": set()}
        for r in rs:
            keys["arxiv"] |= arxiv_keys(r["arxiv_id"], r["doi"], r["url"] if r["source"] in ("web", "list") else "")
            if r["doi"]:
                keys["doi"].add(r["doi"].lower())
            if r["source"] != "github" and not r.get("web_title_is_site_name"):
                t = norm_title(r["title"])
                if len(t) >= 20:
                    keys["title"].add(t)
        if not keys["arxiv"] and not keys["doi"]:
            for r in rs:
                gr = gh_repo(r.get("repo_url") or "") or (gh_repo(r["url"]) if r["source"] in ("github", "web") else "")
                if gr:
                    keys["repo"].add(gr)
        matched = []
        for kt in ("arxiv", "doi", "title", "repo"):
            for k in sorted(keys[kt]):
                for item in sorted(mk[kt].get(k, ())):
                    matched.append((kt, k, item))
        if matched:
            overlap[g] = matched
            for kt, k, item in matched:
                rows.append([g, ";".join(r["record_id"] for r in rs), item, kt, k])

    with (HERE / "overlap-records.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["dedup_group", "record_ids", "matched_main_item", "key", "key_value"])
        w.writerows(rows)

    left = [g for g in sorted(groups) if g not in overlap]
    (DATA / "groups-after-overlap.json").write_text(json.dumps(left, indent=0), encoding="utf-8")

    # ---- counts
    def arms(g):
        return "+".join(sorted({r["arm"] for r in groups[g]}))

    def sources(g):
        return "+".join(sorted({r["source"] for r in groups[g]}))

    c = {
        "main_records_read": n_main_records, "main_stage2_rows_read": n_stage2,
        "main_benchmark_ids_read": len({v for _, v in ids}), "main_ids_without_key (url: ids)": sorted(no_key_ids),
        "groups_total": len(groups), "groups_overlap": len(overlap), "groups_left_for_stage1": len(left),
        "overlap_groups_by_matching_keys": dict(collections.Counter("+".join(sorted({m[0] for m in ms})) for ms in overlap.values())),
        "overlap_groups_by_arm": dict(collections.Counter(arms(g) for g in overlap)),
        "overlap_groups_by_source": dict(collections.Counter(sources(g) for g in overlap)),
        "left_groups_by_arm": dict(collections.Counter(arms(g) for g in left)),
        "left_groups_by_source": dict(collections.Counter(sources(g) for g in left)),
        "overlap_rows": len(rows),
        "stop_rule_6000": "STOP and ask the owner" if len(left) > 6000 else "not triggered",
    }
    (DATA / "overlap-summary.json").write_text(json.dumps(c, indent=1), encoding="utf-8")
    print(json.dumps(c, indent=1))


if __name__ == "__main__":
    main()
