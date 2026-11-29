"""For the C1 types: does CLadder's own printed estimand formula (evaluated on the
released model's shown quantities, exact) give the key's label? Writes
.../verify/worked_formula.json"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
_, meta = V.load()
B = json.load(open('D:/worldparts-data/external/cladder-work/dev/summary.json', encoding='utf-8'))
own = set(B['c1_other_label_item_ids']['own-spec'])
cnt = collections.Counter()
for r in map(json.loads, open(os.path.join(OUT, 'items_v.jsonl'), encoding='utf-8')):
    key = (r['qt'], r['graph'])
    if key not in (('ett', 'confounding'), ('nde', 'arrowhead'), ('nie', 'arrowhead'), ('ate', 'IV')):
        continue
    d = [x for x in r['per_model'] if x['bp_label'] == r['label']][0]
    s = d['exact_shown']
    if r['qt'] == 'ett':  # ett.py:42 string uses P(V1|X=1); the worked calculation (ett.py:56-60) uses P(V1)
        f = (1 - s[4]) * (s[1] - s[0]) + s[4] * (s[3] - s[2])
    elif r['qt'] == 'ate':  # Wald on the exact conditionals
        f = (s[1] - s[0]) / (s[3] - s[2])
    else:
        # s: P(Y|X,V3) [00,01,10,11], P(V3|X,V2) [00,01,10,11], P(V2)
        pk = {0: 1 - s[8], 1: s[8]}
        pv = lambda v, x, k: s[4 + 2 * x + k] if v else 1 - s[4 + 2 * x + k]
        py = lambda x, v: s[2 * x + v]
        if r['qt'] == 'nde':  # mediators.py:130-131
            f = sum((py(1, v) - py(0, v)) * pv(v, 0, k) * pk[k] for v in (0, 1) for k in (0, 1))
        else:  # mediators.py:219-220
            f = sum(py(0, v) * (pv(v, 1, k) - pv(v, 0, k)) * pk[k] for v in (0, 1) for k in (0, 1))
    lab = V.answer(r['qt'], f, r['polarity'])
    k = f"{r['qt']}|{r['graph']}"
    cnt[(k, 'n')] += 1
    cnt[(k, 'formula_label_equals_key')] += lab == r['label']
    if r['item_id'] in own:
        cnt[(k, 'c1_own_n')] += 1
        cnt[(k, 'c1_own_formula_label_equals_key')] += lab == r['label']
out = {f'{a}|{b}': v for (a, b), v in sorted(cnt.items())}
json.dump(out, open(os.path.join(OUT, 'worked_formula.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
