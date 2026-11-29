# Tier-A compact view, tighter caps (used from E4695 on): abstract 950 chars, one LIST line, README lines (max 10) only when no abstract.
# header, first two title lines, comment, abstract (first 1100 chars), first two LIST lines (250 chars),
# and up to 14 cleaned README lines when present. Full view (view/batch-NNN.txt) read when needed.
import json, re, os
VIEW = "D:/worldparts-data/survey-e5a-supplement/screening-S1s/view"
OUT = "D:/worldparts-data/survey-e5a-supplement/screening-S1s/view-compact"
idx = json.load(open(os.path.join(VIEW, "index.json")))
recs = []
for b in idx[154:]:
    t = open(os.path.join(VIEW, b["batch"]), encoding="utf-8").read()
    for block in re.split(r"(?m)^(?=### E\d+ )", t):
        if not block.startswith("### E"): continue
        g = int(block[5:9])
        if g < 4695: continue
        lines = block.rstrip("\n").split("\n")
        keep = [lines[0][:300]]; nt = nl = nr = 0; has_abs = any(l.startswith("ABS: ") for l in lines)
        for ln in lines[1:]:
            if ln.startswith("T: "):
                nt += 1
                if nt <= 2: keep.append(ln[:220])
            elif ln.startswith("comment: "): keep.append(ln[:200])
            elif ln.startswith("ABS: "): keep.append(ln[:950])
            elif ln.startswith("LIST "):
                nl += 1
                if nl <= 1: keep.append(ln[:200])
            elif ln.startswith("README "):
                if not has_abs: keep.append(ln[:120])
            elif ln.startswith("  | "):
                s = ln[4:].strip()
                if s and not re.fullmatch(r"[-=*_`|:<>!\[\]()\s]+", s) and not s.startswith(("<!--", "***", "[![", "-->")):
                    nr += 1
                    if nr <= 10 and not has_abs: keep.append("  | " + s[:170])
            elif ln.startswith("  other links"): pass
            else: keep.append(ln[:300])
        recs.append("\n".join(keep))
CH = 45
n = 0
for i in range(0, len(recs), CH):
    with open(os.path.join(OUT, f"restb-{i//CH:03d}.txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(recs[i:i+CH]) + "\n")
    n += 1
print(len(recs), "records", n, "files")
