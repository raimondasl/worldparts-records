# Second-pass check of text cut by the compact views: README lines 23-100 of GitHub-only groups
# E3250-E4013, and abstract text beyond the cut for E4014-E4742, for groups S1s excluded.
import json, re, os
VIEW = "D:/worldparts-data/survey-e5a-supplement/screening-S1s/view"
OUT = "D:/worldparts-data/survey-e5a-supplement/screening-S1s/trunc-review"
dec = {}
for l in open("stage1-decisions.tsv", encoding="utf-8"):
    p = l.rstrip("\n").split("\t")
    dec[p[0]] = p
KW = re.compile(r"benchmark|procedur|synthetic|verifiab|verifier|\bgym\b|puzzle|RLVR|ground[- ]truth|solver|task generator|generated tasks|leaderboard|eval(uation)? (set|suite|harness)", re.I)
idx = json.load(open(os.path.join(VIEW, "index.json")))
blocks = {}
for b in idx:
    t = open(os.path.join(VIEW, b["batch"]), encoding="utf-8").read()
    for block in re.split(r"(?m)^(?=### E\d+ )", t):
        m = re.match(r"### (E\d+) ", block)
        if m:
            blocks[m.group(1)] = block
gh_out, ab_out = [], []
for g, block in blocks.items():
    if dec[g][1] != "X":
        continue
    lines = block.rstrip("\n").split("\n")
    head = lines[0]
    if "E3250" <= g <= "E4013" and ("| github |" in head or "| github+" in head):
        rl = [ln[4:] for ln in lines[1:] if ln.startswith("  | ")]
        rest = rl[22:]
        cut = [s for s in rl[:22] if len(s.strip()) > 170]
        hits = [s for s in rest if KW.search(s)] + [s for s in cut if KW.search(s[170:])]
        if hits:
            gh_out.append(f"{head}\n  DEC {dec[g][2]} {dec[g][3]}\n" + "\n".join("  > " + h.strip()[:300] for h in hits[:12]))
    if "E4014" <= g <= "E4742":
        cutn = 1095 if g < "E4695" else 945  # the compact view kept the line "ABS: " + text, cut at 1100 or 950 characters
        for ln in lines[1:]:
            if ln.startswith("ABS"):
                a = ln.split(":", 1)[1] if ":" in ln[:6] else ln[3:]
                a = a.strip()
                if len(a) > cutn and KW.search(a[cutn:]):
                    ab_out.append(f"{head[:200]}\n  DEC {dec[g][2]} {dec[g][3]}\n  REST: {a[cutn:]}")
open(os.path.join(OUT, "gh-tail.txt"), "w", encoding="utf-8").write("\n".join(gh_out) + "\n")
open(os.path.join(OUT, "abs-tail.txt"), "w", encoding="utf-8").write("\n".join(ab_out) + "\n")
print("gh groups with hits", len(gh_out), "abs groups with hits", len(ab_out))
