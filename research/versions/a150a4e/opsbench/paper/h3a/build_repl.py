"""H3a amendment 2 (merged as research 2ff4dc1), item 2.7: build JOBS-H3A-REPL.json, its placeholder copy
JOBS-H3A-REPL-PLACEHOLDERS.json and the command file E3M-RUN2-H3A.txt of item 1.7, and run checks 1-5 of 2.7.

Run from $H with the brief's interpreter:  $PY -B build_repl.py --amendment <AMENDMENTS-H3A.md as merged>
It opens no closed folder and runs nothing on a census k. It checks every input against its SHA-256, builds the
three files in memory, runs every check, and writes the three files (refusing if any exists) only when all hold.
So a failed check leaves nothing new in $H. Check 6 (the runner's --dry-run) is a separate PowerShell line.
"""
import argparse
import difflib
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the frozen scripts
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # build_jobs.py and klists.py, beside this file (python -I drops it)
import build_jobs as BJ  # noqa: E402
import klists as KL  # noqa: E402

INPUTS = {  # every input, with the SHA-256 the run log and the hand-overs give
    "KLISTS-H3A.json": "d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9",
    "SUBSAMPLE-H3A.json": "ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549",
    "SUBSAMPLE-EXT.json": "5db18cf2dd9ea561268835c00e347791498902d601ceb75767e20e6222f0e031",
    "REPLACEMENTS-E3.json": "320626e6d364fc8207f372395fa16b23432244fcec1b21ab44378196c4bc89a7",
    "SCOPE-H3A-REPL-b02.jsonl": "59c7bea9a583538f0d30b59250c6f77eb049e958d34ef521468c895cc26dc382",
    "JOBS-H3A.json": "8f7181658e030cc01ec520ee88ba7664469b828dfc0009771b73e2904100f2ea",
    "JOBS-H3A-FULL.json": "f650d4bc520fde500c29b054d121c3dcfb793624f80339ac1b95f0e9d69b6ed7",
}
LATEST_SCOPE = "SCOPE-H3A-REPL-b02.jsonl"  # the latest scope file (2.5), the one the walk read
AMENDMENT_SHA = "c3c832d5bcd2c87b94e004a0bfedf807db98c6b0aab92fdc088bf99e41fa26c4"  # AMENDMENTS-H3A.md at 2ff4dc1
OUT_JOBS, OUT_COPY, OUT_CMD = "JOBS-H3A-REPL.json", "JOBS-H3A-REPL-PLACEHOLDERS.json", "E3M-RUN2-H3A.txt"
TOKENS = {  # 2.7, "The placeholder copy": fixed in the amendment, applied longest string first
    "C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a": "<H>",
    "D:/worldparts-data/mutation/venv-branch/Scripts/python.exe": "<VENV-PYTHON>",
    "C:/Users/raimo/world-model/_work/opsbench-h3a": "<FROZEN>",
    "D:/worldparts-data/census": "<CENSUS>",
}
CELL = KL.SUB_CELL  # F3/G-ind
REP_RUN = f"x-{BJ.HEAD}-{BJ.cname(CELL)}-rep-c01"  # the replacements' census X run at HEAD (2.7, 1.7)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def block_13(amend_text: str) -> list:
    """1.3's command block as printed in the merged amendment, without its two-space list indent."""
    lines = amend_text.split("\n")
    start = next(i for i, ln in enumerate(lines) if ln.startswith("- **1.3 The first run"))
    open_i = next(i for i in range(start, len(lines)) if lines[i] == "  ```")
    close_i = next(i for i in range(open_i + 1, len(lines)) if lines[i] == "  ```")
    body = lines[open_i + 1:close_i]
    if not all(ln.startswith("  ") for ln in body):
        raise SystemExit("1.3's block: a line without the list indent")
    return [ln[2:] for ln in body]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--amendment", required=True, help="AMENDMENTS-H3A.md as merged (research 2ff4dc1)")
    a = ap.parse_args(argv)
    os.chdir(HERE)
    errs = []

    # inputs, each checked against its SHA-256
    raw = {}
    for name, want in INPUTS.items():
        raw[name] = open(name, "rb").read()
        if sha(raw[name]) != want:
            errs.append(f"input {name}: SHA-256 {sha(raw[name])} is not {want}")
    amend = open(a.amendment, "rb").read()
    if sha(amend) != AMENDMENT_SHA:
        errs.append(f"amendment: SHA-256 {sha(amend)} is not {AMENDMENT_SHA}")
    if errs:
        print("\n".join(errs))
        return 2
    kl = json.loads(raw["KLISTS-H3A.json"])
    sub = json.loads(raw["SUBSAMPLE-H3A.json"])
    ext = json.loads(raw["SUBSAMPLE-EXT.json"])
    reps = json.loads(raw["REPLACEMENTS-E3.json"])["replacements"]
    scope = {}
    for ln in raw[LATEST_SCOPE].decode("utf-8").splitlines():
        rec = json.loads(ln)
        scope[rec["k"]] = rec

    # refs as the jobs builder writes them (build_jobs._ref: absolute, forward slashes)
    kl_path, _ = BJ._ref("KLISTS-H3A.json")
    ext_path, _ = BJ._ref("SUBSAMPLE-EXT.json")
    refs = dict(klists=kl_path, klists_sha256=INPUTS["KLISTS-H3A.json"],
                subsample=ext_path, subsample_sha256=INPUTS["SUBSAMPLE-EXT.json"])

    # the build (2.7): census X pair on the replacement k outside the X sample (if any), then the screen pairs
    cfg = BJ.CFG
    xset_build = {k for j in range(8) for k in kl["e3_x"][f"{CELL}|j{j}"]}
    extra = [k for k in ext["sub"] if k not in xset_build]
    jobs = []
    if extra:
        for v in BJ.VERSIONS:
            nm = f"x-{v}-{BJ.cname(CELL)}-rep-c01"
            jobs.append(BJ.job(nm, BJ.census_cmd(cfg, "run", v, f"{cfg['sealed']}/x/{v}/{nm}", CELL, extra, refs,
                                                 ("--checks", "all", "--subsample", refs["subsample"],
                                                  "--subsample-sha256", refs["subsample_sha256"])), cfg))
    for k in ext["sub"]:
        for v in BJ.VERSIONS:
            jobs.append(BJ.job(f"s-{v}-k{k:05d}", BJ.gate_cmd(cfg, BJ.SCREEN_STAGE, v, k,
                                                              f"{cfg['sealed']}/screen/{v}/k{k:05d}", refs), cfg))
    jobs_bytes = KL.file_bytes(jobs)

    # check 1: build_jobs.accepts, with SUBSAMPLE-EXT.json as the subsample
    for jb in jobs:
        e = BJ.accepts(jb, kl, ext, refs, cfg)
        if e:
            errs.append(f"check 1: {jb['name']}: {e}")
    # check 2: names unique, none a name of JOBS-H3A.json or JOBS-H3A-FULL.json
    names = [jb["name"].lower() for jb in jobs]
    old = {jb["name"].lower() for f in ("JOBS-H3A.json", "JOBS-H3A-FULL.json") for jb in json.loads(raw[f])}
    if len(set(names)) != len(names):
        errs.append("check 2: job names repeat")
    if set(names) & old:
        errs.append(f"check 2: names shared with the sealed or full-gate jobs: {sorted(set(names) & old)}")
    # check 3: the k rule of 3.3.5 as 2.7 reads it
    order = kl["e3_sub_order"]
    last_sub = max(order.index(k) for k in sub["sub"])
    for k in ext["sub"]:
        if k not in order or order.index(k) <= last_sub:
            errs.append(f"check 3: k {k} is not in the E3-sub order after the last subsample k")
        if k in sub["sub"]:
            errs.append(f"check 3: k {k} is in SUBSAMPLE-H3A.json's sub")
        if k % 8 not in KL.SUB_FRAME_J:
            errs.append(f"check 3: k {k} mod 8 is not in {KL.SUB_FRAME_J}")
    # check 4: the two files of 2.6
    if ext["sub"] != [r["k"] for r in reps]:
        errs.append("check 4: SUBSAMPLE-EXT.json's sub is not the k of REPLACEMENTS-E3.json in order")
    rk0 = [r["replaces"] for r in reps]
    if len(set(rk0)) != len(rk0):
        errs.append("check 4: replaces values repeat")
    if not set(rk0) <= set(sub["sub"]):
        errs.append("check 4: a replaces value is not in SUBSAMPLE-H3A.json's sub")
    elif [sub["sub"].index(k) for k in rk0] != sorted(sub["sub"].index(k) for k in rk0):
        errs.append("check 4: replaces values are not in subsample order")
    for k in ext["sub"]:
        rec = scope.get(k)
        if rec is None or rec.get("status") != "ok" or not KL.supported(rec):
            errs.append(f"check 4: k {k} has no supported scope record with status ok in {LATEST_SCOPE}")
    # (extra, as the operator's reading f7 asks) SUBSAMPLE-EXT.json names its two inputs by their SHA-256
    xt = ext.get("extends") or {}
    if xt.get("subsample_sha256") != INPUTS["SUBSAMPLE-H3A.json"] or \
            xt.get("replacements_sha256") != INPUTS["REPLACEMENTS-E3.json"]:
        errs.append("check 4 (extra): SUBSAMPLE-EXT.json's 'extends' does not name its two inputs by SHA-256")
    # check 5: the census X --k, against the rule computed separately from the build
    xset = set()
    for j in range(8):
        xset.update(kl["e3_x"][f"F3/G-ind|j{j}"])
    want_x = [k for k in ext["sub"] if k not in xset]
    xjobs = [jb for jb in jobs if jb["name"].startswith("x-")]
    if not want_x and xjobs:
        errs.append("check 5: census X jobs exist, but every replacement k is in the X sample")
    for jb in xjobs:
        got = [int(x) for x in BJ._arg(jb["cmd"], "--k").split(",")]
        if got != want_x:
            errs.append(f"check 5: {jb['name']} --k {got} is not {want_x}")
    if want_x and len(xjobs) != 2:
        errs.append("check 5: not exactly one census X job at each version")

    # the placeholder copy (2.7)
    text = jobs_bytes.decode("ascii")
    for tok in TOKENS.values():
        if tok in text:
            errs.append(f"copy: token {tok} occurs in the jobs file")
    copy = text
    for s in sorted(TOKENS, key=len, reverse=True):
        copy = copy.replace(s, TOKENS[s])
    for bad in ("C:/", "D:/", "C:\\", "D:\\", "c:/", "d:/"):
        if bad in copy:
            errs.append(f"copy: a local path ({bad}) is left; a further token is needed (2.9)")
    back = copy
    for s, tok in TOKENS.items():
        back = back.replace(tok, s)
    if sha(back.encode("ascii")) != sha(jobs_bytes):
        errs.append("copy: replacing the tokens back does not give the jobs file")
    copy_bytes = copy.encode("ascii")

    # the command file (1.7): 1.3's block as printed, with exactly the changes of 1.7 that apply
    old13 = block_13(amend.decode("utf-8"))
    new = []
    for ln in old13:
        if ln.startswith("    --scope SCOPE-H3A.jsonl "):
            new.append(f"    --scope {LATEST_SCOPE} --scope-sha256 {INPUTS[LATEST_SCOPE]} \\")
            new.append(f"    --replacements REPLACEMENTS-E3.json --replacements-sha256 {INPUTS['REPLACEMENTS-E3.json']} \\")
        elif ln == "    --run e3-draws-s1":
            new.append("    --run e3-draws-s1-rep")
        else:
            new.append(ln)
        if want_x and ln.startswith("    --census-run head=") and ln.endswith("-j6-c01 \\"):
            new.append(f"    --census-run head={cfg['sealed']}/x/{BJ.HEAD}/{REP_RUN} \\")
    cmd_bytes = ("\n".join(new) + "\n").encode("ascii")
    # its check against 1.3's block: the diff shows exactly the changes that apply, and no other
    diff = [d for d in difflib.ndiff(old13, new) if d[:1] in "+-"]
    removed = [d[2:] for d in diff if d.startswith("- ")]
    added = [d[2:] for d in diff if d.startswith("+ ")]
    exp_removed = [ln for ln in old13 if ln.startswith("    --scope SCOPE-H3A.jsonl ") or ln == "    --run e3-draws-s1"]
    exp_added = [f"    --scope {LATEST_SCOPE} --scope-sha256 {INPUTS[LATEST_SCOPE]} \\",
                 f"    --replacements REPLACEMENTS-E3.json --replacements-sha256 {INPUTS['REPLACEMENTS-E3.json']} \\"]
    if want_x:
        exp_added.append(f"    --census-run head={cfg['sealed']}/x/{BJ.HEAD}/{REP_RUN} \\")
    exp_added.append("    --run e3-draws-s1-rep")
    if len(exp_removed) != 2 or sorted(removed) != sorted(exp_removed) or sorted(added) != sorted(exp_added):
        errs.append("command file: its diff against 1.3's block is not exactly the changes of 1.7")

    # the expected CPU by type (2.8), from build_jobs.py's cost model only
    by_type = {}
    for k in ext["sub"]:
        by_type.setdefault(BJ.plant_type(k), []).append(k)
    cpu = {}
    for tp, ks in by_type.items():
        c = BJ.screen_cost(tp)
        cpu[f"screens, {tp}"] = dict(n_k=len(ks), jobs=2 * len(ks),
                                     **{q: round(2 * len(ks) * c[q] / 3600, 2) for q in ("low", "central", "high")})
    if want_x:
        cx = {q: 0.0 for q in ("low", "central", "high")}
        for k in want_x:
            st = BJ.stat(BJ.CHUNK_S[(CELL, k % 8)])
            for q in cx:
                cx[q] += 2 * st[q]
        cpu["census X"] = dict(n_k=len(want_x), jobs=2, **{q: round(cx[q] / 3600, 3) for q in cx})
    total = {q: round(sum(v[q] for v in cpu.values()), 2) for q in ("low", "central", "high")}

    if errs:
        print("REFUSED; nothing written:\n" + "\n".join(errs))
        return 2
    for path, data in ((OUT_JOBS, jobs_bytes), (OUT_COPY, copy_bytes), (OUT_CMD, cmd_bytes)):
        if os.path.exists(path):
            print(f"{path} exists: nothing is overwritten")
            return 2
    for path, data in ((OUT_JOBS, jobs_bytes), (OUT_COPY, copy_bytes), (OUT_CMD, cmd_bytes)):
        with open(path, "wb") as fh:
            fh.write(data)
    print(f"checks 1-5: OK ({len(jobs)} jobs: {len(xjobs)} census X, {len(jobs) - len(xjobs)} screens; "
          f"{len(ext['sub'])} replacement k, {len(want_x)} outside the X sample)")
    print("copy: OK (no token in the jobs file; no local path left; tokens back give the jobs file)")
    print("command file: OK (its diff against 1.3's block is exactly the changes of 1.7 that apply)")
    for path, data in ((OUT_JOBS, jobs_bytes), (OUT_COPY, copy_bytes), (OUT_CMD, cmd_bytes)):
        print(f"{sha(data)}  {path}")
    print("expected CPU-hours, build_jobs.py cost model (low / central / high):")
    for name, v in cpu.items():
        print(f"  {name}: {v['n_k']} k, {v['jobs']} jobs: {v['low']} / {v['central']} / {v['high']}")
    print(f"  total: {total['low']} / {total['central']} / {total['high']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
