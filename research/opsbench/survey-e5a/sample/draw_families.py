"""Family draws and sample.json for the official E5(a) sample (PROTOCOL.md section 8).

sample.py (Appendix C) was run once, on sample/eligible.txt; its stdout is sample/sample-run-stdout.json.
This script does not shuffle or redraw anything. It:
  1. recomputes the seed exactly as sample.py does (SHA-256 of PROTOCOL.md at the protocol commit) and
     checks it against the run's output;
  2. reads the family lists fixed in sample/family-lists.json;
  3. applies section 8's draw, random.Random(f"{sha}:{benchmark_id}").choice(sorted(families)),
     copied verbatim from sample.py's draw_family, to every benchmark with two or more families;
  4. writes sample/sample.json.
Run from the repository root:

    uv run --no-project --python 3.12 python opsbench/survey-e5a/sample/draw_families.py
"""
import hashlib, json, pathlib, random, subprocess, sys

PROTOCOL_COMMIT = "2b2f73e7e527dcde327bb6f89f867f9b20ff580d"
PATH = "opsbench/survey-e5a/PROTOCOL.md"
HERE = pathlib.Path("opsbench/survey-e5a/sample")

blob = subprocess.run(["git", "show", f"{PROTOCOL_COMMIT}:{PATH}"],
                      capture_output=True, check=True).stdout
sha = hashlib.sha256(blob).hexdigest()

def draw_family(benchmark_id, families):
    """One task family for a benchmark that has several (lists fixed before the draw)."""
    return random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))

run = json.loads((HERE / "sample-run-stdout.json").read_text(encoding="utf-8"))
assert run["sha256"] == sha and run["protocol_commit"] == PROTOCOL_COMMIT
eligible = [l.strip() for l in (HERE / "eligible.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
assert run["n_eligible"] == len(eligible) == 204
assert sorted(run["sample"] + run["reserve"]) == sorted(eligible)

fl = json.loads((HERE / "family-lists.json").read_text(encoding="utf-8"))["benchmarks"]

def unit(bid, role):
    e = fl[bid]
    fams = e["families"]
    assert set(fams) <= set(e["listed"]) and not set(fams) & set(e["removed"])
    assert len(fams) == len(set(fams)), bid
    if len(fams) >= 2:
        drawn, how = draw_family(bid, fams), "draw"
    elif len(fams) == 1:
        drawn, how = fams[0], "only family"
    else:
        drawn, how = None, "no family passes I2-I4"
    out = {"benchmark_id": bid, "name": e["name"], "role": role,
           "family_source": e["source"], "families_listed": e["listed"],
           "families_removed": e["removed"], "families": sorted(fams),
           "drawn_family": drawn, "draw_method": how, "pins": e["pins"], "notes": e["notes"]}
    if not fams and e["removed"]:
        # what the draw would give if J does not confirm the removals (all listed families kept)
        out["drawn_family_if_removals_not_confirmed"] = draw_family(bid, e["listed"])
    return out

sampled = [unit(b, "sampled") for b in run["sample"]]
ineligible = [u["benchmark_id"] for u in sampled if u["drawn_family"] is None]
replacements, used = [], 0
for b in ineligible:
    r = run["reserve"][used]; used += 1
    replacements.append({"replaced": b, "by": r, "reserve_position": used,
                         "status": "proposed by the sampling step; section 8 replaces a sampled benchmark only "
                                   "when J confirms its ineligibility from the cited evidence",
                         "evidence": fl[b]["removed"]})
reserve_units = [unit(r["by"], "first unused reserve, pending J") for r in replacements]

out = {
    "protocol_commit": PROTOCOL_COMMIT, "sha256": sha,
    "sampling_date": "2026-10-09",
    "sample_run": {"script": "opsbench/survey-e5a/sample/sample.py (Appendix C, run once, unchanged)",
                   "command": "uv run --no-project --python 3.12 python opsbench/survey-e5a/sample/sample.py",
                   "run_utc": "2026-10-09T16:04:57Z", "python": run["python"],
                   "stdout": "opsbench/survey-e5a/sample/sample-run-stdout.json",
                   "input": "opsbench/survey-e5a/sample/eligible.txt (204 ids, committed in 68891e5)"},
    "family_draw": {"script": "opsbench/survey-e5a/sample/draw_families.py", "python": sys.version,
                    "formula": 'random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))',
                    "lists": "opsbench/survey-e5a/sample/family-lists.json"},
    "n_eligible": run["n_eligible"],
    "sample_ids": run["sample"],
    "reserve_ids": run["reserve"],
    "sampled": sampled,
    "replacements": replacements,
    "reserve_units_prepared": reserve_units,
    "coding_units": [
        {"benchmark_id": u["benchmark_id"], "name": u["name"], "family": u["drawn_family"]}
        for u in sampled if u["drawn_family"] is not None
    ] + [
        {"benchmark_id": u["benchmark_id"], "name": u["name"], "family": u["drawn_family"],
         "condition": "replaces " + r["replaced"] + " if J confirms"}
        for u, r in zip(reserve_units, replacements)
    ],
}
(HERE / "sample.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
for u in out["coding_units"]:
    print(f'{u["benchmark_id"]:42s} {u["name"][:34]:34s} {u["family"]}' + (f'  [{u["condition"]}]' if "condition" in u else ""))
for u in sampled:
    if u["drawn_family"] is None:
        print("no codable family:", u["benchmark_id"], "| draw if removals not confirmed:",
              u.get("drawn_family_if_removals_not_confirmed"))
