"""Turn 'VERIFY ...' I5 markers in S1's stage-2 decisions into y/n using verify.json plus listed manual checks."""
import json, re, pathlib
DEC = pathlib.Path("D:/worldparts-data/survey-e5a/s1/stage2-decisions.txt")
V = json.loads(pathlib.Path("D:/worldparts-data/survey-e5a/stage2/verify.json").read_text(encoding="utf-8"))
MANUAL = {  # key -> (ok, evidence) from checks made on 2026-10-09
 "anonymous.4open.science/r/BloomAPR-2087": (True, "Anonymous GitHub repo linked in the paper; public without sign-in, contents not machine-checked (site serves a bot check)"),
 "anonymous.4open.science/r/babybench-0513": (True, "Anonymous GitHub repo linked in the paper; public without sign-in, contents not machine-checked (site serves a bot check)"),
 "anonymous.4open.science/r/firefly_opensource-1C78": (True, "Anonymous GitHub repo linked in the paper; public without sign-in, contents not machine-checked (site serves a bot check)"),
 "gitlab.ub.uni-bielefeld.de/s.kenneweg/TRAVELER": (False, "public GitLab repo holds 14 files, all JSON data, README and .gitignore; no generator or scoring code (GitLab API listing 2026-10-09)"),
 "gh:deepsense-ai/agent-based-simulation-benchmark": (False, "repo holds data, prompts, answers and a manuscript; README says the simulation is described, no simulator or scoring code (listing 2026-10-09)"),
 "gh:Doldrums/spatial_captcha": (False, "repo linked in the paper returns HTTP 404 (2026-10-09); no other official repo found"),
 "gh:graphinfer/GraphInfer-Bench": (False, "repo linked in the paper returns HTTP 404 (2026-10-09); Hugging Face graphinfer/graphinfer holds parquet data only"),
 "gh:PatrickAllenCooper/blanc": (False, "repo linked in the paper returns HTTP 404 (2026-10-09); Hugging Face PatrickAllenCooper/DeFAb holds 779 data files and no code"),
 "gh:LukasMosser/geo-strat-rl": (False, "repo linked in the paper returns HTTP 404 (2026-10-09); linked Hugging Face test set lists no files"),
 "gh:tenstorrent/waveformqa": (False, "repo linked in the paper returns HTTP 404 (2026-10-09)"),
 "gh:AuroraLHL/OptMATH": (False, "repo linked in the paper returns HTTP 404 (2026-10-09)"),
}
lines = DEC.read_text(encoding="utf-8").splitlines()
out, report = [], []
for l in lines:
    p = l.split("|")
    while len(p) < 12: p.append("")
    i5 = p[9]
    if not i5.startswith("VERIFY"):
        out.append("|".join(p)); continue
    keys = re.findall(r"VERIFY (gh:[\w.-]+/[\w.-]+|[\w.-]+\.[a-z]{2,}/[^\s;,)]*)", i5)
    key = keys[0] if keys else None
    ok, ev = None, None
    if key in MANUAL:
        ok, ev = MANUAL[key]
    elif key in V:
        r = V[key]
        if r.get("status") == "ok" and not r.get("private"):
            nc = r.get("n_code") or 0
            if nc > 0:
                ok, ev = True, f"{key} public, {r.get('n_files')} files incl. {nc} code files (gh api listing 2026-10-09)"
            else:
                ok, ev = False, f"{key} public but holds no code: {r.get('n_files')} files, e.g. {[t[0] for t in (r.get('top') or [])][:6]} (gh api listing 2026-10-09)"
        elif str(r.get("status","")).startswith("not found"):
            ok, ev = False, f"{key} returns HTTP 404 (2026-10-09)"
    if ok is None:
        report.append(("UNRESOLVED", p[0], key)); out.append("|".join(p)); continue
    if ok:
        p[9] = "y: " + ev
    else:
        p[9] = "n: " + ev
        p[3], p[4] = "EX", "X-code"
    report.append(("Y" if ok else "N", p[0], key))
    out.append("|".join(p))
DEC.write_text("\n".join(out) + "\n", encoding="utf-8")
for r in report: print(*r)
