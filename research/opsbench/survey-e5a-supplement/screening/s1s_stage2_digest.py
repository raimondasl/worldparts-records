"""Stage-2 reading digests for screener S1s. It makes no decision.

For each stage-2 group fetched by s1s_stage2_fetch.py, writes a compact text that S1s reads first:
- the records (titles, ids, dates, arXiv comments, stage-1 reason);
- the paper's section outline, its code and data links, and sentences that bear on I1-I5, each with
  the section (arXiv HTML) or page (PDF) it comes from, so evidence can be cited as URL + section;
- for each repository: status, description, top-level files, README headings, and README lines that
  bear on generation, gold and evaluation.
S1s opens the full raw files (stage2/S1s/<group>/) whenever the digest leaves a criterion open.
Writes stage2/S1s/digest/dg-NNN.txt, 12 groups per file.
Run: uv run --no-project --python 3.12 --with pypdf python s1s_stage2_digest.py [--skip FILE --out NAME]
--skip FILE: one group id per line to leave out (groups already decided); --out NAME: output folder under stage2/S1s/.
"""
import collections
import csv
import html
import html.parser
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
S2DIR = DATA / "stage2" / "S1s"
OUT = S2DIR / "digest"
PER_FILE = 12

KW = {
    "I2": re.compile(r"generat|templat|procedur|synthes|synthetic|programmatic|automatic(ally)? (construct|creat|generat|build)|"
                     r"\bsampl|randomly|parameteri|simulat|solver|instantiat|curat|human[- ]written|hand[- ]written|"
                     r"manual(ly)?|annotat|collected|crawl|scrap|\bmined?\b|existing (data|bench)|derived from|"
                     r"sourced from|adapted from|rewrit|paraphras|seed", re.I),
    "I3": re.compile(r"ground[- ]truth|\bgold|answer key|\blabel|verif|checker|unit test|test case|exact[- ]match|"
                     r"judge|as a judge|grader|grading|human evaluat|annotator|rubric|reference (solution|answer)|"
                     r"automatic(ally)? (evaluat|grad|scor|check)|correctness|executed|execution", re.I),
    "I4": re.compile(r"interactiv|multi-turn|multi-round|environment|simulator|user simulat|feedback|\blive\b|"
                     r"real-time|opponent|\bgame\b|browse|web page|website|tool call|api call|step reward", re.I),
    "I5": re.compile(r"github\.com|huggingface\.co|anonymous\.4open|code (is|are|and data|will be)|open[- ]sourc|"
                     r"publicly available|we release|are released|is released|available at", re.I),
}
QUOTA = {"I2": 12, "I3": 10, "I4": 5, "I5": 5}
SNIP = 320


class LtxText(html.parser.HTMLParser):
    """Text of an arXiv (LaTeXML) HTML page as (section label, paragraph) pairs."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []          # (section, text)
        self.heads = []        # section labels in order
        self.sec = "front"
        self.buf = []
        self.in_head = 0
        self.head_buf = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if tag in ("script", "style", "math", "annotation", "nav", "footer"):
            self.skip += 1
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and "ltx_title" in cls:
            self.flush()
            self.in_head += 1
            self.head_buf = []
        if tag in ("p", "li", "td", "figcaption", "div") and self.buf and tag != "div":
            self.flush()

    def handle_endtag(self, tag):
        if tag in ("script", "style", "math", "annotation", "nav", "footer") and self.skip:
            self.skip -= 1
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self.in_head:
            self.in_head -= 1
            label = re.sub(r"\s+", " ", "".join(self.head_buf)).strip()
            if label:
                self.sec = label[:90]
                self.heads.append(self.sec)
        if tag in ("p", "li", "figcaption", "td"):
            self.flush()

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_head:
            self.head_buf.append(data)
        else:
            self.buf.append(data)

    def flush(self):
        t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        if len(t) > 30:
            self.out.append((self.sec, t))
        self.buf = []


def html_paper(path):
    p = LtxText()
    p.feed(pathlib.Path(path).read_text(encoding="utf-8", errors="replace"))
    p.flush()
    raw = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    return p.out, p.heads, raw


def pdf_paper(path):
    try:
        import pypdf
    except ImportError:
        return [], [], ""
    try:
        rd = pypdf.PdfReader(str(path))
    except Exception:  # noqa: BLE001
        return [], [], ""
    out, heads, raw = [], [], []
    for i, pg in enumerate(rd.pages):
        try:
            t = pg.extract_text() or ""
        except Exception:  # noqa: BLE001
            t = ""
        raw.append(t)
        for ln in t.splitlines():
            if re.match(r"^\s*(\d{1,2}(\.\d{1,2}){0,2}|[A-H](\.\d{1,2})?)\s+[A-Z][A-Za-z ,:&-]{3,60}$", ln) and len(heads) < 60:
                heads.append(f"p.{i + 1} {ln.strip()[:70]}")
        t = re.sub(r"-\n(?=[a-z])", "", t)
        t = re.sub(r"\s+", " ", t)
        out.append((f"p.{i + 1}", t))
    return out, heads, "\n".join(raw)


def sentences(paras):
    for sec, t in paras:
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z(\[])", t):
            s = s.strip()
            if 25 <= len(s):
                yield sec, s


SEC_LOW = re.compile(r"related work|background|prior work|conclusion|limitation|broader impact|acknowledg|ethic", re.I)
SEC_MID = re.compile(r"abstract|introduction|^front$|^1 ", re.I)


def pick(paras):
    """Sentences per criterion, preferring method, data and evaluation sections over the front matter."""
    cands = collections.defaultdict(list)
    seen = set()
    for n, (sec, s) in enumerate(sentences(paras)):
        low = sec.lower()
        if low.startswith(("references", "bibliography")) or low.endswith("references"):
            continue
        if SEC_LOW.search(sec):
            continue
        prio = 1 if SEC_MID.search(sec) else 0
        for k, rx in KW.items():
            if rx.search(s):
                key = s[:120]
                if key in seen:
                    break
                seen.add(key)
                cands[k].append((prio, n, sec, s[:SNIP] + (" ..." if len(s) > SNIP else "")))
                break
    chosen = {}
    for k, lst in cands.items():
        top = sorted(lst, key=lambda x: (x[0], x[1]))[:QUOTA[k]]
        chosen[k] = [(sec, s) for _, _, sec, s in sorted(top, key=lambda x: x[1])]
    return chosen


def links(raw):
    gh = []
    for m in re.finditer(r"(https?://)?(github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+|huggingface\.co/(datasets/)?[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+|anonymous\.4open\.science/r/[A-Za-z0-9_.-]+)", raw):
        u = m.group(2).rstrip(".")
        if u.lower().startswith(("github.com/arxiv/html_feedback", "github.com/brucemiller")):
            continue
        if u not in gh:
            gh.append(u)
    return gh[:12]


def repo_page_info(path):
    raw = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    desc = re.search(r'<meta name="description" content="([^"]*)"', raw)
    items = re.findall(r'"name":"([^"]+)","path":"([^"]+)","contentType":"(file|directory)"', raw)
    names = []
    for name, pth, kind in items:
        if "/" in pth:
            continue
        lab = name + ("/" if kind == "directory" else "")
        if lab not in names:
            names.append(lab)
    if not names:  # older page layout
        for m in re.finditer(r'class="js-navigation-open[^"]*"[^>]*title="([^"]+)"', raw):
            if m.group(1) not in names:
                names.append(m.group(1))
    created = re.search(r'"createdAt":"([0-9T:-]+Z)"', raw)
    return (html.unescape(desc.group(1)) if desc else ""), names[:60], (created.group(1) if created else "")


README_KW = re.compile(r"generat|synthes|procedur|template|gold|ground[- ]truth|answer|verif|evaluat|score|grade|"
                       r"judge|test|benchmark|dataset|task|paper|arxiv|license|install|usage|seed|difficulty", re.I)


def readme_info(path):
    t = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    lines = [ln.rstrip() for ln in t.splitlines()]
    heads = [f"L{i + 1} {ln.strip()[:100]}" for i, ln in enumerate(lines) if re.match(r"^\s{0,3}#{1,4}\s", ln)][:35]
    first = [f"L{i + 1} {ln.strip()[:200]}" for i, ln in enumerate(lines) if ln.strip() and not re.match(r"^\s*\[?!?\[?\]?\(", ln)][:18]
    kw = [f"L{i + 1} {ln.strip()[:220]}" for i, ln in enumerate(lines)
          if ln.strip() and README_KW.search(ln) and i > 30][:22]
    return len(lines), heads, first, kw


def main():
    global OUT
    skip = set()
    if "--skip" in sys.argv:
        skip = set(pathlib.Path(sys.argv[sys.argv.index("--skip") + 1]).read_text(encoding="utf-8").split())
    if "--out" in sys.argv:
        OUT = S2DIR / sys.argv[sys.argv.index("--out") + 1]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {r["dedup_group"]: r for r in csv.DictReader(open(HERE / "stage1-S1s.csv", encoding="utf-8"))}
    recs = collections.defaultdict(list)
    for line in (DATA / "records-full.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        recs[r["dedup_group"]].append(r)
    groups = [g for g, r in sorted(rows.items()) if r["decision"] in ("include", "unsure")]
    blocks = []
    for g in groups:
        if g in skip:
            continue
        mp = S2DIR / g / "manifest.json"
        if not mp.exists():
            continue
        man = json.loads(mp.read_text(encoding="utf-8"))
        b = [f"########## {g} | stage 1: {rows[g]['decision']} | {rows[g]['reason'][:200]}"]
        for r in sorted(recs[g], key=lambda r: r["record_id"])[:6]:
            b.append(f"REC {r['record_id']} | {r['source']} | {r['first_version_date']} | {r['title'][:150]}"
                     + (f" | doi {r['doi']}" if r.get("doi") else "") + (f" | repo {r['repo_url']}" if r.get("repo_url") else ""))
            if r.get("comment"):
                b.append(f"  COMMENT {r['comment'][:200]}")
        if len(recs[g]) > 6:
            b.append(f"REC ... {len(recs[g]) - 6} more records")
        if man.get("anonymous_links"):
            b.append("ANON " + " ".join(man["anonymous_links"]))
        p = man.get("paper") or {}
        b.append(f"PAPER {p.get('kind')} {p.get('url', '')} {('arxiv:' + p['arxiv']) if p.get('arxiv') else ''} "
                 f"{('[' + man['arxiv_from'] + ']') if man.get('arxiv_from') else ''}".rstrip())
        paras, heads, raw = [], [], ""
        if p.get("kind") == "html":
            paras, heads, raw = html_paper(p["file"])
        elif p.get("kind") == "pdf":
            paras, heads, raw = pdf_paper(p["file"])
        if heads:
            b.append("OUTLINE " + " || ".join(h[:60] for h in heads[:30]))
        if raw:
            ln = links(raw)
            if ln:
                b.append("LINKS " + " ".join(ln))
        if paras:
            ch = pick(paras)
            for k in ("I2", "I3", "I4", "I5"):
                for sec, s in ch.get(k, []):
                    b.append(f"{k} [{sec[:40]}] {s}")
        elif p.get("kind") in (None, "none"):
            ab = " ".join(r.get("abstract") or "" for r in recs[g])[:1500]
            if ab:
                b.append(f"ABSTRACT {ab}")
        for ri, rp in enumerate(man.get("repos", [])):
            b.append(f"REPO {rp['repo']} | page {rp.get('page_status')} | readme {rp.get('readme_source', rp.get('readme_status', 'none'))}")
            if rp.get("page"):
                desc, files, created = repo_page_info(rp["page"])
                b.append(f"  DESC {desc[:250]}")
                if files:
                    b.append("  FILES " + " ".join(files))
            if rp.get("readme"):
                n, heads_r, first, kw = readme_info(rp["readme"])
                b.append(f"  README {n} lines; headings: " + " | ".join(h[:60] for h in heads_r[:20]))
                if ri == 0:  # full README lines only for the first repository (the records' own, else the paper's first code link)
                    for x in first:
                        b.append("  R " + x)
                    for x in kw:
                        b.append("  R+ " + x)
        if man.get("readme_arxiv"):
            b.append(f"README-ARXIV {man['readme_arxiv']}")
        blocks.append("\n".join(b))
    for i in range(0, len(blocks), PER_FILE):
        (OUT / f"dg-{i // PER_FILE:03d}.txt").write_text("\n\n".join(blocks[i:i + PER_FILE]) + "\n", encoding="utf-8")
    print("groups", len(blocks), "files", (len(blocks) + PER_FILE - 1) // PER_FILE)


if __name__ == "__main__":
    main()
