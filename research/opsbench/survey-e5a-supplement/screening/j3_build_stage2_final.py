"""Step 4, J3 (screening adjudicator): agreement, stage2-final.csv, benchmark-level overlap,
eligible-new.txt, PRISMA counts and known-item recall (ADDENDUM.md sections 4.2, 6 and 7).

Reads (ADDENDUM section 8, role J):
  - this round's screening sheets: stage1-S1s.csv, stage1-check-S2s.csv, stage2-S1s.csv,
    stage2-S2s.csv, and J3's decisions in j3-adjudication.csv;
  - this round's search files: records.csv, counts.json, overlap-records.csv and the
    overlap summary on D:;
  - the main frame at commit 805f62a, hash-checked against ADDENDUM section 2: search/records.csv,
    screening/stage2-final.csv (only the columns dedup_group, record_ids, benchmark_id,
    S1_benchmark_id, S2_benchmark_id, merged_into), sample/eligible.txt, and
    screening/known-items-final.csv (only list, item, benchmark_id, retrieved_by_search,
    final_eligible).
Writes:
  screening/stage2-final.csv, screening/agreement.json, screening/overlap-benchmarks.csv,
  screening/known-items-supp.csv, screening/prisma-counts.json, sample/eligible-new.txt.
Only the standard library; it parses text and counts.
"""
import collections
import csv
import hashlib
import io
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROUND = HERE.parent
REPO = ROUND.parents[1]
DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
MAIN_COMMIT = "805f62a"
PINS = {
    "search/records.csv": "52978ae8959fd08993ca56cc71712a286b6727576542ccf8f6ae3c717ffaffac",
    "screening/stage2-final.csv": "0e1335c23240d887e8526127d07467b78d46f4943bcd05cc7c54da8c73ab4280",
    "sample/eligible.txt": "043470bfa0a103a512e15d796b5f0c6d0163ec83b8b7d6635f5d7c3c13fb6beb",
    "screening/known-items-final.csv": "5d39b87569eaa59f14c57c0cf044abbfed6d90ac71a66456cf0b8f6af9d6ed96",
}
MAIN_S2_COLS = ["dedup_group", "record_ids", "benchmark_id", "S1_benchmark_id", "S2_benchmark_id", "merged_into"]
KNOWN_COLS = ["list", "item", "benchmark_id", "retrieved_by_search", "final_eligible"]
ORDER = ["X-date", "X-type", "X-model", "X-gen", "X-gold", "X-interactive", "X-code", "X-lang", "X-access",
         "X-dup", "X-withdrawn"]
ARX_RE = re.compile(r"arxiv\.org/(?:abs|pdf|html|format)/(\d{4}\.\d{4,5})", re.I)
ARX_DOI_RE = re.compile(r"^10\.48550/arxiv\.(\d{4}\.\d{4,5})", re.I)
GH_RE = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", re.I)
GH_NOT_REPO = {"orgs", "topics", "features", "about", "sponsors", "marketplace", "settings", "apps"}
# Flags are read from the screeners' flags and notes; J3 corrects three that the text match gets wrong.
FLAG_OVERRIDES = {
    "E1198": ("flag_O1", "", "S1s found the generator (github.com/fudan-zvg/spar datasets/generate_data_josn.py), "
                                "so I5 does not rest on the scorer alone"),
    "E4725": ("flag_unverified_code", "", "the paper's temporary anonymous link is superseded by github.com/microsoft/TableProvider"),
}


def load(name):
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main_file(path):
    blob = subprocess.run(["git", "-C", str(REPO), "show", f"{MAIN_COMMIT}:opsbench/survey-e5a/{path}"],
                          capture_output=True, check=True).stdout
    h = hashlib.sha256(blob).hexdigest()
    if h != PINS[path]:
        raise SystemExit(f"STOP: main {path} reads back with SHA-256 {h}, not the pinned {PINS[path]}")
    return blob.decode("utf-8")


def norm_id(b):
    b = (b or "").strip()
    if b.startswith("gh:"):
        return b.lower().rstrip("/")
    if b.startswith("doi:"):
        return b.lower()
    if b.startswith("url:"):
        return "url:" + re.sub(r"^https?://", "", b[4:], flags=re.I).lower().rstrip("/")
    return b


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def repos_in(text):
    out = set()
    for m in GH_RE.finditer(text or ""):
        owner, repo = m.group(1).lower(), re.sub(r"\.git$", "", m.group(2).lower()).rstrip(".")
        if owner in GH_NOT_REPO or not repo:
            continue
        out.add(f"github.com/{owner}/{repo}")
    return out


def kappa(pairs, pos):
    n = len(pairs)
    a = sum(1 for x, y in pairs if x == y)
    p1 = sum(1 for x, _ in pairs if x == pos) / n
    p2 = sum(1 for _, y in pairs if y == pos) / n
    pe = p1 * p2 + (1 - p1) * (1 - p2)
    po = a / n
    return {"n": n, "agree": a, "percent_agreement": round(100 * po, 1),
            "kappa": None if pe == 1 else round((po - pe) / (1 - pe), 3),
            "table": {f"{x}|{y}": c for (x, y), c in sorted(collections.Counter(pairs).items())}}


def main():
    st1 = {r["dedup_group"]: r for r in load("stage1-S1s.csv")}
    chk = load("stage1-check-S2s.csv")
    s1 = {r["dedup_group"]: r for r in load("stage2-S1s.csv")}
    s2 = {r["dedup_group"]: r for r in load("stage2-S2s.csv")}
    jt = {r["dedup_group"]: r for r in load("j3-adjudication.csv")}
    with (ROUND / "search/records.csv").open(encoding="utf-8", newline="") as f:
        recs = list(csv.DictReader(f))
    bygroup = collections.defaultdict(list)
    for r in recs:
        bygroup[r["dedup_group"]].append(r)

    # ------------------------------------------------------------ agreement before adjudication
    pairs1 = []
    for r in chk:
        g = r["dedup_group"]
        a = "pass" if st1[g]["decision"] in ("include", "unsure") else "exclude"
        b = "pass" if r["decision"] in ("include", "unsure") else "exclude"
        pairs1.append((a, b))
    to_stage2_from_check = sorted(r["dedup_group"] for r in chk
                                  if r["decision"] in ("include", "unsure") and st1[r["dedup_group"]]["decision"] == "exclude")
    both = sorted(set(s1) & set(s2))
    pairs2 = [(s1[g]["decision"], s2[g]["decision"]) for g in both]
    code_pairs = [(s1[g]["exclusion_code"], s2[g]["exclusion_code"]) for g in both
                  if s1[g]["decision"] == s2[g]["decision"] == "excluded"]
    id_agree = sum(1 for g in both if s1[g]["decision"] == s2[g]["decision"] == "eligible"
                   and norm_id(s1[g]["benchmark_id"]) == norm_id(s2[g]["benchmark_id"]))
    n_both_elig = sum(1 for g in both if s1[g]["decision"] == s2[g]["decision"] == "eligible")
    agreement = {
        "stage1_check": {**kappa(pairs1, "pass"), "categories": "include or unsure (pass) against exclude",
                         "checked_groups": len(chk), "S2s_pass_S1s_exclude_sent_to_stage2": to_stage2_from_check},
        "stage2": {**kappa(pairs2, "eligible"), "categories": "eligible against excluded",
                   "groups_assessed_by_both": len(both)},
        "stage2_exclusion_code_when_both_excluded": {"n": len(code_pairs),
                                                     "same_code": sum(1 for x, y in code_pairs if x == y)},
        "stage2_benchmark_id_when_both_eligible": {"n": n_both_elig, "same_id_after_case_normalisation": id_agree},
        "groups_assessed_by_S2s_only": sorted(set(s2) - set(s1)),
    }

    # ------------------------------------------------------------ final decisions
    final = []
    default_code_rows = []
    for g in sorted(set(s1) | set(s2)):
        a, b = s1.get(g), s2[g]
        row = {"dedup_group": g, "record_ids": b["record_ids"],
               "title": st1[g]["title"], "arms": "+".join(sorted({r["arm"] for r in bygroup[g]})),
               "S1_decision": a["decision"] if a else f"stage1 {st1[g]['decision']}",
               "S1_exclusion_code": a["exclusion_code"] if a else st1[g]["exclusion_code"],
               "S1_benchmark_id": a["benchmark_id"] if a else "",
               "S2_decision": b["decision"], "S2_exclusion_code": b["exclusion_code"],
               "S2_benchmark_id": b["benchmark_id"]}
        if not a:
            status = "S2s only"
        elif a["decision"] != b["decision"]:
            status = "disagree: eligibility"
        elif a["decision"] == "excluded" and a["exclusion_code"] != b["exclusion_code"]:
            status = "disagree: exclusion code"
        elif norm_id(a["benchmark_id"]) != norm_id(b["benchmark_id"]):
            status = "disagree: benchmark id"
        else:
            status = "agree"
        row["agreement"] = status
        if g in jt:
            t = jt[g]
            dec, code, bid, merged = t["J_decision"], t["J_exclusion_code"], norm_id(t["J_benchmark_id"]), t["J_merged_into"]
            unit, flags, jreason, by = t["J_unit"], t["J_flags"], t["J_reason"], "J3"
            if dec == "eligible":
                src = a if (a and a["decision"] == "eligible") else b
                unit = unit or src.get("unit", "")
                if not flags:
                    flags = "; ".join(x for x in ((a or {}).get("flags", "") if (a and a["decision"] == "eligible") else "",
                                                   b.get("flags", "") if b["decision"] == "eligible" else "") if x)
        elif status == "disagree: exclusion code":
            ca, cb = a["exclusion_code"], b["exclusion_code"]
            first = min((ca, cb), key=ORDER.index)
            src, who = (a, "S1s") if first == ca else (b, "S2s")
            dec, code = "excluded", first
            bid = norm_id(src["benchmark_id"])
            merged = src.get("merged_into", "")
            unit, flags, by = "", "", "J3 (rule j default)"
            why = (src.get("evidence") or "")[:260]
            jreason = (f"Rule (j): both excluded ({ca} by S1s, {cb} by S2s); {first} comes first in main section 5's order "
                       f"and {who}'s cited evidence supports it: {why}")
            default_code_rows.append(g)
        else:
            if status not in ("agree", "disagree: benchmark id"):
                raise SystemExit(f"{g}: {status} without a J3 row")
            dec = b["decision"]
            code = b["exclusion_code"]
            bid = norm_id(b["benchmark_id"])
            if status == "disagree: benchmark id" and norm_id(a["benchmark_id"]) != bid:
                raise SystemExit(f"{g}: benchmark ids differ beyond case and no J3 row")
            merged = b.get("merged_into", "") or (a.get("merged_into", "") if a else "")
            unit = (a.get("unit") if a and a.get("unit") else b.get("unit", "")) if dec == "eligible" else ""
            flags = "; ".join(x for x in ((a or {}).get("flags", ""), b.get("flags", "")) if x) if dec == "eligible" else ""
            jreason = "" if status == "agree" else "Ids differ only in letter case; main section 4.3 writes gh: ids in lower case."
            by = "screeners" if status == "agree" else "J3 (id case)"
        allflags = " ".join([flags, (a or {}).get("flags", ""), (a or {}).get("notes", ""), b.get("flags", "")])
        row.update({"benchmark_id": bid, "decision": dec, "exclusion_code": code, "merged_into": merged,
                    "unit": unit if dec == "eligible" else "", "flags": flags if dec == "eligible" else "",
                    "flag_O1": "yes" if dec == "eligible" and re.search(r"\bO1\b|scorer only", allflags) else "",
                    "flag_unverified_code": "yes" if dec == "eligible" and re.search(r"anonymous", allflags, re.I) else "",
                    "decided_by": by, "J_issue": jt[g]["issue"] if g in jt else ("code" if g in default_code_rows else ""),
                    "J_reason": jreason})
        if g in FLAG_OVERRIDES:
            col, val, why = FLAG_OVERRIDES[g]
            row[col] = val
            row["J_reason"] = (row["J_reason"] + " " if row["J_reason"] else "") + f"J3 flag correction ({col} cleared): {why}."
        final.append(row)

    # benchmark ids of eligible rows must be unique
    elig = [r for r in final if r["decision"] == "eligible"]
    dup = [k for k, v in collections.Counter(r["benchmark_id"] for r in elig).items() if v > 1]
    if dup:
        raise SystemExit(f"eligible ids appear in more than one group: {dup}")

    cols = ["dedup_group", "record_ids", "title", "arms", "benchmark_id", "decision", "exclusion_code", "merged_into",
            "unit", "flags", "flag_O1", "flag_unverified_code", "agreement", "decided_by", "J_issue", "J_reason",
            "S1_decision", "S1_exclusion_code", "S1_benchmark_id", "S2_decision", "S2_exclusion_code", "S2_benchmark_id"]
    with (HERE / "stage2-final.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(final)

    # ------------------------------------------------------------ main frame
    mrecs = list(csv.DictReader(io.StringIO(main_file("search/records.csv"))))
    ms2 = [{c: r.get(c, "") for c in MAIN_S2_COLS} for r in csv.DictReader(io.StringIO(main_file("screening/stage2-final.csv")))]
    melig = {l.strip() for l in main_file("sample/eligible.txt").splitlines() if l.strip()}
    known = [{c: r.get(c, "") for c in KNOWN_COLS} for r in csv.DictReader(io.StringIO(main_file("screening/known-items-final.csv")))]

    s2_groups = {r["dedup_group"] for r in ms2}
    s2_records = set()
    for r in ms2:
        s2_records |= {x.strip() for x in re.split(r"[;,\s]+", r["record_ids"]) if x.strip()}
    s2_ids = collections.defaultdict(set)   # id -> columns
    for r in ms2:
        for c in ("benchmark_id", "S1_benchmark_id", "S2_benchmark_id", "merged_into"):
            for v in re.split(r"[;,\s]+", r[c] or ""):
                if v.strip():
                    s2_ids[norm_id(v.strip())].add(c)

    def rec_status(r):
        if r["record_id"] in s2_records or r["dedup_group"] in s2_groups:
            return "main stage 2"
        return "main stage 1 (record excluded)"

    def id_status(v):
        if v in {norm_id(x) for x in melig}:
            return "main eligible"
        return "main stage 2, not eligible (id in " + ",".join(sorted(s2_ids[v])) + ")"

    mk = collections.defaultdict(list)  # (kind, key) -> [(item, status)]
    for r in mrecs:
        item, st = f"main record {r['record_id']} ({r['dedup_group']})", rec_status(r)
        ks = set()
        if r["arxiv_id"]:
            ks.add(("arxiv", re.sub(r"v\d+$", "", r["arxiv_id"])))
        m = ARX_DOI_RE.match((r["doi"] or "").lower())
        if m:
            ks.add(("arxiv", m.group(1)))
        if r["doi"]:
            ks.add(("doi", r["doi"].lower()))
        if r["source"] != "github" and len(norm_title(r["title"])) >= 20:
            ks.add(("title", norm_title(r["title"])))
        for u in (r["repo_url"], r["url"]):
            ks |= {("repo", x) for x in repos_in(u)}
        for k in ks:
            mk[k].append((item, st))
    for v in set(s2_ids) | {norm_id(x) for x in melig}:
        base = v.split("#", 1)[0]
        item, st = f"main benchmark id {v}", id_status(v)
        if base.startswith("arxiv:"):
            mk[("arxiv", base[6:])].append((item, st))
        elif base.startswith("doi:"):
            mk[("doi", base[4:])].append((item, st))
        elif base.startswith("gh:"):
            mk[("repo", "github.com/" + base[3:])].append((item, st))

    # main records that are main eligible through their stage-2 row
    rec_to_ids = collections.defaultdict(set)
    for r in ms2:
        ids_here = {norm_id(v.strip()) for c in ("benchmark_id",) for v in re.split(r"[;,\s]+", r[c] or "") if v.strip()}
        for x in re.split(r"[;,\s]+", r["record_ids"]):
            if x.strip():
                rec_to_ids[x.strip()] |= ids_here

    # ------------------------------------------------------------ benchmark-level overlap (section 4.2)
    ov_rows = []
    overlap_ids = {}
    s1e = {g: r for g, r in s1.items()}
    for r in elig:
        g, bid = r["dedup_group"], r["benchmark_id"]
        keys = {}
        base = bid.split("#", 1)[0]
        if base.startswith("arxiv:"):
            keys[("arxiv", base[6:])] = "benchmark id"
        elif base.startswith("doi:"):
            keys[("doi", base[4:])] = "benchmark id"
        elif base.startswith("gh:"):
            keys[("repo", "github.com/" + base[3:])] = "benchmark id"
        for x in bygroup[g]:
            if x["arxiv_id"]:
                keys.setdefault(("arxiv", re.sub(r"v\d+$", "", x["arxiv_id"])), "group record")
            m = ARX_RE.search(x["url"] or "")
            if m:
                keys.setdefault(("arxiv", m.group(1)), "group record")
            if x["doi"]:
                keys.setdefault(("doi", x["doi"].lower()), "group record")
            if x["source"] != "github" and len(norm_title(x["title"])) >= 20:
                keys.setdefault(("title", norm_title(x["title"])), "group record")
            for rr in repos_in((x["repo_url"] or "") + " " + (x["url"] if x["source"] == "github" else "")):
                keys.setdefault(("repo", rr), "group record")
        ev = " ".join([(s1e.get(g) or {}).get("evidence", ""), (s1e.get(g) or {}).get("notes", ""), s2[g].get("evidence", "")])
        for rr in repos_in(ev):
            keys.setdefault(("repo", rr), "stage-2 evidence")
        for k, where in sorted(keys.items()):
            for item, st in mk.get(k, []):
                ov_rows.append({"dedup_group": g, "benchmark_id": bid, "key": k[0], "key_value": k[1],
                                "key_from": where, "matched_main_item": item, "main_status": st})

    # J3 review of matches that rest only on a repository or a name (rule f); filled below
    with (HERE / "j3-overlap-review.csv").open(encoding="utf-8", newline="") as f:
        review = {(r["dedup_group"], r["matched_main_item"]): r for r in csv.DictReader(f)}
    out_rows, unreviewed = [], []
    for o in ov_rows:
        strong = o["key"] in ("arxiv", "doi") or (o["key"] == "repo" and o["key_from"] == "benchmark id") \
            or (o["key"] == "title")
        rv = review.get((o["dedup_group"], o["matched_main_item"]))
        if strong:
            verdict, why = "overlap", f"{o['key']} key of the {o['key_from']}"
        elif rv:
            verdict, why = rv["J_verdict"], rv["J_reason"]
        else:
            verdict, why = "UNREVIEWED", ""
            unreviewed.append(o)
        o.update({"J_verdict": verdict, "J_reason": why})
        out_rows.append(o)
    if unreviewed:
        print("UNREVIEWED repository-only matches:")
        for o in unreviewed:
            print("  ", o["dedup_group"], o["benchmark_id"], o["key_value"], o["matched_main_item"], o["main_status"])
    for o in out_rows:
        if o["J_verdict"] == "overlap":
            overlap_ids.setdefault(o["benchmark_id"], []).append(o)

    def main_decision(rows):
        sts = {o["main_status"] for o in rows}
        if any(s == "main eligible" for s in sts):
            return "main eligible"
        # a main record whose stage-2 row's final id is main eligible
        for o in rows:
            m = re.match(r"main record (\S+) ", o["matched_main_item"])
            if m and any(i in {norm_id(x) for x in melig} for i in rec_to_ids.get(m.group(1), ())):
                return "main eligible"
        if any(s.startswith("main stage 2") for s in sts):
            return "main excluded at stage 2"
        return "main excluded at stage 1"

    ocols = ["dedup_group", "benchmark_id", "key", "key_value", "key_from", "matched_main_item", "main_status",
             "J_verdict", "J_reason", "benchmark_main_decision", "this_round_eligible"]
    with (HERE / "overlap-benchmarks.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ocols, lineterminator="\n")
        w.writeheader()
        for o in out_rows:
            o["benchmark_main_decision"] = main_decision(overlap_ids[o["benchmark_id"]]) if o["benchmark_id"] in overlap_ids else ""
            o["this_round_eligible"] = "yes"
            w.writerow(o)

    new_ids = sorted({r["benchmark_id"] for r in elig} - set(overlap_ids))
    (ROUND / "sample").mkdir(exist_ok=True)
    with (ROUND / "sample/eligible-new.txt").open("w", encoding="utf-8", newline="\n") as f:
        f.write("".join(i + "\n" for i in new_ids))

    # ------------------------------------------------------------ known items (section 7)
    kn = []
    titles = json.loads((HERE / "j3-known-item-titles.json").read_text(encoding="utf-8"))
    conf = {(r["item"], r["dedup_group"]): r for r in csv.DictReader((HERE / "j3-known-item-review.csv").open(encoding="utf-8", newline=""))}
    final_by_group = {r["dedup_group"]: r for r in final}
    st1_by_group = st1
    ov_groups = {r["dedup_group"] for r in csv.DictReader((ROUND / "search/overlap-records.csv").open(encoding="utf-8", newline=""))}
    for k in known:
        if k["final_eligible"] != "yes":
            continue
        a = k["benchmark_id"].split(":", 1)[1] if k["benchmark_id"].startswith("arxiv:") else ""
        cands = {}
        for x in recs:
            why = []
            if a and (x["arxiv_id"].startswith(a) or a in (x["url"] or "") or a in (x["other_links"] or "")
                      or (x["doi"] or "").lower() == f"10.48550/arxiv.{a}"):
                why.append("arxiv")
            if a and norm_title(x["title"]) == norm_title(titles.get(a, "")):
                why.append("title")
            for rr in repos_in((x["repo_url"] or "") + " " + (x["url"] or "")):
                if any(t in rr.split("/")[-1].replace("-", "").replace("_", "") for t in titles.get(a + "#repo", [])):
                    why.append("repo")
            if why:
                cands.setdefault(x["dedup_group"], set()).update(why)
                cands.setdefault(("rec", x["dedup_group"]), set()).add(f"{x['record_id']}[{x['arm']}]")
        groups = sorted(g for g in cands if isinstance(g, str))
        confirmed = []
        for g in groups:
            rv = conf.get((k["item"], g))
            if rv is None:
                print(f"UNREVIEWED known-item candidate: {k['item']} {g} {sorted(cands[g])}")
                continue
            if rv["J_verdict"] == "confirmed":
                confirmed.append(g)
        arms = sorted({x["arm"] for g in confirmed for x in bygroup[g]})
        if not confirmed:
            this_status = "not retrieved"
        else:
            sts = []
            for g in confirmed:
                if g in ov_groups:
                    sts.append(f"{g}: record-level overlap")
                elif g in final_by_group:
                    fr = final_by_group[g]
                    if fr["decision"] == "eligible":
                        sts.append(f"{g}: eligible, " + ("benchmark-level overlap" if fr["benchmark_id"] in overlap_ids else "new eligible"))
                    else:
                        sts.append(f"{g}: excluded {fr['exclusion_code']}")
                else:
                    sts.append(f"{g}: stage 1 {st1_by_group[g]['decision']} {st1_by_group[g]['exclusion_code']}")
            this_status = "; ".join(sts)
        kn.append({"list": k["list"], "item": k["item"], "benchmark_id": k["benchmark_id"],
                   "main_retrieved": k["retrieved_by_search"], "supp_retrieved": "yes" if confirmed else "no",
                   "supp_groups": ";".join(confirmed),
                   "supp_records": ";".join(sorted(r for g in confirmed for r in cands[("rec", g)])),
                   "supp_arms": "+".join(arms),
                   "supp_candidates_rejected": ";".join(g for g in groups if g not in confirmed),
                   "combined_retrieved": "yes" if (confirmed or k["retrieved_by_search"] == "yes") else "no",
                   "this_round_status": this_status})
    with (HERE / "known-items-supp.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(kn[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(kn)

    def recall(lst, col, arm=None):
        rows = [r for r in kn if r["list"] == lst]
        if arm:
            hit = [r for r in rows if r["supp_retrieved"] == "yes" and arm in r["supp_arms"].split("+")]
        else:
            hit = [r for r in rows if r[col] == "yes"]
        return {"retrieved": len(hit), "eligible_items": len(rows), "items": [r["item"] for r in hit]}

    recall_tab = {f"list {l}": {"main_alone": recall(l, "main_retrieved"), "this_round_alone": recall(l, "supp_retrieved"),
                                "this_round_by_arm": {a: recall(l, None, a) for a in ("query", "list", "web")},
                                "combined": recall(l, "combined_retrieved")} for l in ("1", "2")}

    # ------------------------------------------------------------ PRISMA counts
    counts = json.loads((ROUND / "search/counts.json").read_text(encoding="utf-8"))
    ovs = json.loads((DATA / "overlap-summary.json").read_text(encoding="utf-8"))
    st1_screened = len(st1)
    st1_excl = [g for g, r in st1.items() if r["decision"] == "exclude" and g not in set(to_stage2_from_check)]
    st1_reason = collections.Counter(st1[g]["exclusion_code"] for g in st1_excl)
    # benchmarks: X-dup rows fold into their target; every other row is one benchmark
    bench = {}
    for r in final:
        if r["exclusion_code"] == "X-dup":
            continue
        bench.setdefault(r["benchmark_id"], []).append(r)
    bdec = {}
    for b, rows in bench.items():
        if any(r["decision"] == "eligible" for r in rows):
            bdec[b] = "eligible"
        else:
            bdec[b] = min((r["exclusion_code"] for r in rows), key=ORDER.index)
    dup_rows = [r for r in final if r["exclusion_code"] == "X-dup"]
    by_reason = collections.Counter(v for v in bdec.values() if v != "eligible")

    # arm of each new eligible benchmark: all groups mapped to it (X-dup rows included)
    arm_of = collections.defaultdict(set)
    for r in final:
        b = r["benchmark_id"]
        arm_of[b] |= set(r["arms"].split("+"))
    for r in dup_rows:  # a dup merged into a group: credit that group's benchmark
        tgt = next((x for x in final if x["dedup_group"] == r["merged_into"]), None)
        if tgt:
            arm_of[tgt["benchmark_id"]] |= set(r["arms"].split("+"))

    def armcat(b):
        s = arm_of[b]
        return "only queries" if s == {"query"} else "only lists" if s == {"list"} else "only web" if s == {"web"} \
            else "more than one arm (" + "+".join(sorted(s)) + ")"

    ov_split = collections.Counter(main_decision(v) for v in overlap_ids.values())
    prisma = {
        "records_total": counts["records_total"], "records_per_source": counts["records_per_source"],
        "records_per_query_or_list": counts["records_per_query_or_list"],
        "lists": {k: {"repository": v["repository"], "commit": v["commit"], "status": v["status"],
                      "entries_taken": v["entries_taken"]} for k, v in counts["lists"].items()},
        "dedup_groups": counts["dedup_groups"],
        "record_level_overlap_groups": ovs["groups_overlap"],
        "record_level_overlap_by_source": ovs["overlap_groups_by_source"],
        "record_level_overlap_by_arm": ovs["overlap_groups_by_arm"],
        "stage1_groups_screened": st1_screened,
        "stage1_S1s_decisions": dict(collections.Counter(r["decision"] for r in st1.values())),
        "stage1_check_groups": len(chk),
        "stage1_check_disagreements_sent_to_stage2": len(to_stage2_from_check),
        "stage1_groups_excluded": len(st1_excl),
        "stage1_excluded_by_reason": dict(sorted(st1_reason.items(), key=lambda kv: ORDER.index(kv[0]))),
        "stage2_groups_assessed": len(final),
        "stage2_groups_by_final_decision": dict(collections.Counter(r["decision"] for r in final)),
        "stage2_groups_X-dup_folded": len(dup_rows),
        "benchmarks_assessed": len(bdec),
        "benchmarks_excluded": sum(1 for v in bdec.values() if v != "eligible"),
        "benchmarks_excluded_by_reason": dict(sorted(by_reason.items(), key=lambda kv: ORDER.index(kv[0]))),
        "benchmarks_eligible": sum(1 for v in bdec.values() if v == "eligible"),
        "benchmark_level_overlap": len(overlap_ids),
        "benchmark_level_overlap_by_main_decision": dict(ov_split),
        "benchmark_level_overlap_ids": {b: main_decision(v) for b, v in sorted(overlap_ids.items())},
        "new_eligible_benchmarks": len(new_ids),
        "new_eligible_by_arm": dict(collections.Counter(armcat(b) for b in new_ids)),
        "new_eligible_flag_O1": sum(1 for r in elig if r["benchmark_id"] in new_ids and r["flag_O1"] == "yes"),
        "new_eligible_flag_unverified_code": sum(1 for r in elig if r["benchmark_id"] in new_ids and r["flag_unverified_code"] == "yes"),
        "sampled": "not yet (step 5)", "replaced": "not yet", "coded": "not yet",
        "J3_rows": {"eligibility": sum(1 for r in final if r["agreement"] == "disagree: eligibility"),
                    "S2s_only": sum(1 for r in final if r["agreement"] == "S2s only"),
                    "exclusion_code": sum(1 for r in final if r["agreement"] == "disagree: exclusion code"),
                    "exclusion_code_rule_j_default": len(default_code_rows),
                    "benchmark_id": sum(1 for r in final if r["agreement"] == "disagree: benchmark id")},
        "J3_on_eligibility_disagreements": dict(collections.Counter(
            (("S1s eligible" if r["S1_decision"] == "eligible" else "S2s eligible") + " -> " + r["decision"])
            for r in final if r["agreement"] == "disagree: eligibility")),
        "known_item_recall": recall_tab,
    }
    (HERE / "prisma-counts.json").write_text(json.dumps(prisma, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "agreement.json").write_text(json.dumps(agreement, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"agreement": {k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != 'S2s_pass_S1s_exclude_sent_to_stage2'})
                                    for k, v in agreement.items()}, "new_eligible": len(new_ids),
                      "overlap": len(overlap_ids), "recall": recall_tab}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
