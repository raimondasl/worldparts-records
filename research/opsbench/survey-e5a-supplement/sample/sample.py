import hashlib, json, random, subprocess, sys

ADDENDUM_COMMIT = "d62507b5aa9cc81476449cb514430455545a538b"
PATH = "opsbench/survey-e5a-supplement/ADDENDUM.md"

blob = subprocess.run(["git", "show", f"{ADDENDUM_COMMIT}:{PATH}"],
                      capture_output=True, check=True).stdout
sha = hashlib.sha256(blob).hexdigest()

with open("opsbench/survey-e5a-supplement/sample/eligible-new.txt", encoding="utf-8") as f:
    eligible = [line.strip() for line in f if line.strip()]
assert len(eligible) == len(set(eligible)), "duplicate ids"

ids = sorted(eligible)                  # plain Python string order
random.Random(int(sha, 16)).shuffle(ids)
sample, reserve = ids[:10], ids[10:]    # 10 or fewer eligible: all are sampled

def draw_family(benchmark_id, families):
    """One task family for a benchmark that has several (lists fixed before the draw)."""
    return random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))

print(json.dumps({"python": sys.version, "addendum_commit": ADDENDUM_COMMIT,
                  "sha256": sha, "n_eligible_new": len(eligible),
                  "sample": sample, "reserve": reserve}, indent=2))
