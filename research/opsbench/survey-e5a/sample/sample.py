import hashlib, json, random, subprocess, sys

PROTOCOL_COMMIT = "2b2f73e7e527dcde327bb6f89f867f9b20ff580d"
PATH = "opsbench/survey-e5a/PROTOCOL.md"

blob = subprocess.run(["git", "show", f"{PROTOCOL_COMMIT}:{PATH}"],
                      capture_output=True, check=True).stdout
sha = hashlib.sha256(blob).hexdigest()

with open("opsbench/survey-e5a/sample/eligible.txt", encoding="utf-8") as f:
    eligible = [line.strip() for line in f if line.strip()]
assert len(eligible) == len(set(eligible)), "duplicate ids"

ids = sorted(eligible)                  # plain Python string order
random.Random(int(sha, 16)).shuffle(ids)
sample, reserve = ids[:15], ids[15:]    # 15 or fewer eligible: all are sampled

def draw_family(benchmark_id, families):
    """One task family for a benchmark that has several (lists fixed before the draw)."""
    return random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))

print(json.dumps({"python": sys.version, "protocol_commit": PROTOCOL_COMMIT,
                  "sha256": sha, "n_eligible": len(eligible),
                  "sample": sample, "reserve": reserve}, indent=2))
