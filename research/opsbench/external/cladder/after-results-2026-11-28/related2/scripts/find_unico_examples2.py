"""Read-only: locate UniCo's 'insufficient' (3%) and 'incorrect' (0.412, key yes) examples. Usage: python -I find_unico_examples2.py CSV"""
import sys, csv, re
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf8", newline="")))
for r in rows:
    p = r["prompt"]
    if re.search(r"jyka positively affect kwox through yupt", p):
        m = re.search(r"For those who are not jyka, the probability of kwox is (\d+)%", p)
        print("NIE", r["id"], r["graph_id"], r["label"], r["question_property"], "notjyka=", m.group(1) if m else None)
    if re.search(r"Is uvzi more likely than not uvzi overall", p):
        px = re.search(r"overall probability of (\w+) is (\d+)%", p)
        ys = re.findall(r"probability of uvzi is (\d+)%", p)
        print("MARG", r["id"], r["graph_id"], r["label"], r["question_property"], px.groups() if px else None, ys, "| reasoning tail:", r["reasoning"][-60:].replace("\n"," "))
