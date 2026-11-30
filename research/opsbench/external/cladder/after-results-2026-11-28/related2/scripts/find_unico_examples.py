"""Find UniCo's three CLadder example questions in CLadder files (read-only). Usage: python -I find_unico_examples.py FILE..."""
import sys, csv, json, re
pats = [("insufficient", r"jyka positively affect kwox through yupt"),
        ("ambiguous", r"captain negatively affect prisoner through the corporal and the private"),
        ("incorrect", r"Is uvzi more likely than not uvzi overall")]
for fn in sys.argv[1:]:
    rows = []
    if fn.endswith(".csv"):
        with open(fn, encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        d = json.load(open(fn, encoding="utf8"))
        rows = d if isinstance(d, list) else list(d.values())
    print("=====", fn, len(rows))
    for name, p in pats:
        hits = [r for r in rows if re.search(p, json.dumps(r, ensure_ascii=False))]
        print(name, len(hits))
        for h in hits[:12]:
            s = json.dumps(h, ensure_ascii=False)
            m = re.search(r"For those who are not jyka, the probability of kwox is (\d+)%", s)
            if name == "insufficient":
                print("  ", h.get("id") or h.get("question_id"), h.get("query_type"), h.get("graph_id"), h.get("label") or h.get("answer"), "not-jyka P:", m.group(1) if m else None, s[:80].replace("\n"," "))
            else:
                print("  ", h.get("id") or h.get("question_id"), h.get("query_type"), h.get("graph_id"), h.get("label") or h.get("answer"), s[-260:])
