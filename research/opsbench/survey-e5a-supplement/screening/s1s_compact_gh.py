# Tier-A compact view of GitHub-only records: header, description and the first N README lines.
import json, re, sys, os
VIEW = "D:/worldparts-data/survey-e5a-supplement/screening-S1s/view"
OUT = "D:/worldparts-data/survey-e5a-supplement/screening-S1s/view-compact"
N_LINES = int(sys.argv[1]) if len(sys.argv) > 1 else 22
idx = json.load(open(os.path.join(VIEW, "index.json")))
recs = []
for b in idx[85:155]:
    t = open(os.path.join(VIEW, b["batch"]), encoding="utf-8").read()
    for block in re.split(r"(?m)^(?=### E\d+ )", t):
        if not block.startswith("### E"):
            continue
        lines = block.rstrip("\n").split("\n")
        head = lines[0]
        if "| github |" not in head and "| github+" not in head:
            continue
        keep = [head]
        rl = 0
        for ln in lines[1:]:
            if ln.startswith("  | "):
                rl += 1
                if rl <= N_LINES:
                    s = ln[4:].strip()
                    if s and not re.fullmatch(r"[-=*_`|:\s]+", s):
                        keep.append("  | " + s[:170])
            else:
                keep.append(ln[:400])
        recs.append("\n".join(keep))
CH = 45
for i in range(0, len(recs), CH):
    with open(os.path.join(OUT, f"gh-{i//CH:03d}.txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(recs[i:i+CH]) + "\n")
print(len(recs), "records", (len(recs)+CH-1)//CH, "files")
