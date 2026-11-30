"""Find UniCo's three CLadder examples in CLadder's main file (read only)."""
import csv, sys, re
path = sys.argv[1]
rows = list(csv.DictReader(open(path, encoding="utf-8", newline="")))
print("rows", len(rows))
def norm(s): return " ".join(s.replace("\u2019", "'").split())
ex = {
 "insufficient": "Jyka has a direct effect on yupt. Yupt has a direct effect on kwox. For those who are not jyka, the probability of kwox is 3%. For those who are jyka, the probability of kwox is 3%. Does jyka positively affect kwox through yupt?",
 "ambiguous": "The captain has a direct effect on the private and the corporal. The corporal has a direct effect on prisoner. The private has a direct effect on prisoner. For captains who release prisoners, the probability of the prisoner's death is 30%. For captains who execute prisoners, the probability of the prisoner's death is 69%. Does the captain negatively affect prisoner through the corporal and the private?",
 "incorrect": "Zuph has a direct effect on wibl and uvzi. Wibl has a direct effect on uvzi. The overall probability of zuph is 52%. For those who are not zuph, the probability of uvzi is 23%. For those who are zuph, the probability of uvzi is 58%. Is uvzi more likely than not uvzi overall?",
}
for k, s in ex.items():
    hits = [r for r in rows if norm(s) in norm(r["prompt"])]
    print(k, "verbatim hits:", [(r["id"], r["label"], r["query_type"], r["graph_id"], r["story_id"]) for r in hits])
# looser search for the ambiguous one: question sentence only, and numbers
q = "Does the captain negatively affect prisoner through the corporal and the private?"
hits = [r for r in rows if q in norm(r["prompt"])]
print("ambiguous question sentence hits:", len(hits), [(r["id"], r["label"], r["query_type"], r["graph_id"]) for r in hits])
for r in hits:
    m = re.findall(r"(\d+)%", r["prompt"])
    print("  ", r["id"], m)
for r in rows:
    if r["id"] in ("23996", "27383"):
        print(r["id"], r["label"], r["query_type"], r["graph_id"], r["story_id"])
        print("   reasoning:", r["reasoning"].replace("\n", " | ")[:600])
