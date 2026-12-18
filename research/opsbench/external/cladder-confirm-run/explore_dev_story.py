"""Exploratory: development robust C1 by story type for the three eligible types, on the
direction-recovered items (same sets as dev-predictions.json). Read-only."""
import collections, json, sys
CL = r'C:\Users\raimo\world-model\reports\opsbench\external\cladder'
sys.path.insert(0, CL)
import predictions as P  # noqa: E402
items = [json.loads(l) for l in P.ITEMS.read_text(encoding='utf-8').splitlines() if l.strip()]
num = [r for r in items if r.get('per_model')]
num = [r for r in num if P.recover_direction(r) is not None]
S = json.load(open(CL + r'\dev-summary.json'))
rc = S['c1_robust_core']['own-spec']
hit = {('ett', 'confounding'): set(rc['ett_confounding']), ('nde', 'arrowhead'): set(rc['arrowhead_nde']),
       ('nie', 'arrowhead'): set(rc['arrowhead_nie'])}
t = collections.defaultdict(lambda: [0, 0])
for r in num:
    k = (r['query_type'], r['graph_id'])
    if k not in hit:
        continue
    kind = 'nonsense' if r['story_id'].startswith('nonsense') else 'other'
    t[(k, kind)][0] += 1
    t[(k, kind)][1] += r['item_id'] in hit[k]
print('direction-recovered numeric items', len(num))
for k in sorted(t):
    e, h = t[k]
    print(f'  {k[0][0]}|{k[0][1]:12s} {k[1]:9s} {e:4d} {h:4d}  {h / e:.0%}')
