"""Exploratory (not in the protocol): robust C1 by story type and by sealed file, for the
three eligible types. Reads the confirmatory outputs only; imports the frozen code read-only
(run with python -B so no bytecode is written next to it)."""
import collections
import json
import sys

CL = r'C:\Users\raimo\world-model\reports\opsbench\external\cladder'
sys.path.insert(0, CL)
import run_confirm as rc  # noqa: E402

C = 'D:/worldparts-data/external/cladder-work/confirm/units.jsonl'
units = [json.loads(l) for l in open(C, encoding='utf-8')]
elig = [r for r in units if (r['query_type'], r['graph_id']) in rc.ROBUST_TYPES]
print('units', len(units), 'eligible', len(elig))


def kind(r):
    return 'nonsense' if str(r['story_id']).startswith('nonsense') else 'other'


t = collections.defaultdict(lambda: [0, 0])
f = collections.defaultdict(lambda: [0, 0])
combos = collections.defaultdict(set)
hit_combos = collections.defaultdict(set)
for r in elig:
    key = f"{r['query_type']}|{r['graph_id']}"
    h = bool(rc.robust_c1(r, 'own-spec'))
    t[(key, kind(r))][0] += 1
    t[(key, kind(r))][1] += h
    files = sorted({m[0].replace('test-', '').replace('-v1.5.csv', '') for m in r['members']})
    for fn in files:
        f[(key, fn)][0] += 1
        f[(key, fn)][1] += h
    c = (r['story_id'], r['graph_id'], r['query_type'], tuple(r['numbers']))
    combos[key].add(c)
    if h:
        hit_combos[key].add(c)
print('\nby story type: eligible units, robust C1 units')
for k in sorted(t):
    e, h = t[k]
    print(f'  {k[0]:16s} {k[1]:9s} {e:4d} {h:4d}  {h / e:.0%}' if e else k)
print('\nby sealed file (a unit counts in every file it appears in)')
for k in sorted(f):
    e, h = f[k]
    print(f'  {k[0]:16s} {k[1]:16s} {e:4d} {h:4d}  {h / e:.0%}')
print('\ncombinations without direction: eligible, with a robust-C1 unit')
for k in sorted(combos):
    print(f'  {k:16s} {len(combos[k]):4d} {len(hit_combos[k]):4d}')
print('  all', sum(len(v) for v in combos.values()), sum(len(v) for v in hit_combos.values()))
