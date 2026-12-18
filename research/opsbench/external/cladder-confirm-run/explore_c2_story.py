"""Exploratory: C2 flips and impossible keys by story type, development (direction-recovered
items) against confirmatory units. Read-only."""
import collections, json, sys
CL = r'C:\Users\raimo\world-model\reports\opsbench\external\cladder'
sys.path.insert(0, CL)
import predictions as P  # noqa: E402
kind = lambda r: 'nonsense' if str(r['story_id']).startswith('nonsense') else 'other'
items = [json.loads(l) for l in P.ITEMS.read_text(encoding='utf-8').splitlines() if l.strip()]
num = [r for r in items if r.get('per_model') and P.recover_direction(r) is not None]
S = json.load(open(CL + r'\dev-summary.json'))
fl, imp = set(S['c2_label_flip_item_ids']), set(S['c2_key_label_outside_prompt_box_item_ids'])
t = collections.defaultdict(lambda: [0, 0, 0])
for r in num:
    x = t[kind(r)]; x[0] += 1; x[1] += r['item_id'] in fl; x[2] += r['item_id'] in imp
print('development (items): n, flips, impossible')
for k, (n, a, b) in sorted(t.items()):
    print(f'  {k:9s} {n:6d} {a:4d} {b:4d}  {a / n:.2%} {b / n:.2%}')
O = json.load(open('D:/worldparts-data/external/cladder-work/confirm/outcomes.json'))['outcomes']['descriptive_c2']
fl, imp = set(O['flip_unit_ids']), set(O['impossible_key_unit_ids'])
t = collections.defaultdict(lambda: [0, 0, 0])
for l in open('D:/worldparts-data/external/cladder-work/confirm/units.jsonl', encoding='utf-8'):
    r = json.loads(l)
    x = t[kind(r)]; x[0] += 1; x[1] += r['unit_id'] in fl; x[2] += r['unit_id'] in imp
print('confirmatory (units): n, flips, impossible')
for k, (n, a, b) in sorted(t.items()):
    print(f'  {k:9s} {n:6d} {a:4d} {b:4d}  {a / n:.2%} {b / n:.2%}')
