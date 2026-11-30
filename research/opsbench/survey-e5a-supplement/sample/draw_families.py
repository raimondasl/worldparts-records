"""E5(a) supplement, step 5: family draws (ADDENDUM.md section 9).

Recomputes the seed from the addendum commit, checks it against the sampling
run's saved output, reads the committed family lists, and draws one family for
each sampled benchmark with two or more kept families:

    random.Random(f"{sha}:{benchmark_id}").choice(sorted(kept))

It shuffles nothing and writes nothing; its standard output is saved as
sample/draw-families-stdout.json. Run from the repository root with
uv run --no-project --python 3.12 (CPython 3.12).
"""
import hashlib, json, random, subprocess, sys

ADDENDUM_COMMIT = "d62507b5aa9cc81476449cb514430455545a538b"
PATH = "opsbench/survey-e5a-supplement/ADDENDUM.md"
SAMPLE_DIR = "opsbench/survey-e5a-supplement/sample"

blob = subprocess.run(["git", "show", f"{ADDENDUM_COMMIT}:{PATH}"],
                      capture_output=True, check=True).stdout
sha = hashlib.sha256(blob).hexdigest()

with open(f"{SAMPLE_DIR}/sample-run-stdout.json", encoding="utf-8") as f:
    run = json.load(f)
assert run["sha256"] == sha, "seed differs from the sampling run"
assert run["addendum_commit"] == ADDENDUM_COMMIT, "addendum commit differs"

with open(f"{SAMPLE_DIR}/family-lists.json", encoding="utf-8") as f:
    lists = json.load(f)["benchmarks"]
assert set(lists) == set(run["sample"]), "family lists do not cover exactly the sample"

draws = []
for position, benchmark_id in enumerate(run["sample"], start=1):
    kept = lists[benchmark_id]["kept"]
    assert kept, f"no family kept for {benchmark_id}"
    if len(kept) >= 2:
        family = random.Random(f"{sha}:{benchmark_id}").choice(sorted(kept))
        drawn = True
    else:
        family = kept[0]
        drawn = False
    draws.append({"position": position, "benchmark_id": benchmark_id,
                  "n_kept": len(kept), "drawn": drawn, "family": family})

print(json.dumps({"python": sys.version, "addendum_commit": ADDENDUM_COMMIT,
                  "sha256": sha, "draws": draws}, indent=2))
