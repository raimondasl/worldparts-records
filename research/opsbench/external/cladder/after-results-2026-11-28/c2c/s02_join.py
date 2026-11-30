"""Join the corrected Corr2Cause test labels with our 2026-11-08 examination.
Reads, without changing them: the frozen control script, the examination's generator
rebuild (gen.py), its alternative readings (readings.py) and its mismatches.json; the pinned
original test.csv; the downloaded corrected test.csv (data only).
Usage: python -I -B -X utf8 s02_join.py ORIGINAL_TEST CORRECTED_TEST OUT_JSON
"""
import sys
sys.dont_write_bytecode = True
import csv, collections, hashlib, importlib.util, io, json

CL = 'C:/Users/raimo/world-model/reports/opsbench/external/cladder/'
EX = CL + 'corr2cause-examination-2026-11-08/'
orig_p, corr_p, out_p = sys.argv[1:4]

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return m

def blob(path):
    b = open(path, 'rb').read(); return hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()

c = load('c2c_frozen', CL + 'control_corr2cause.py')
gen = load('gen', EX + 'gen.py')
readings = load('readings', EX + 'readings.py')
hashes = {p: blob(p) for p in (CL + 'control_corr2cause.py', EX + 'gen.py', EX + 'readings.py', EX + 'mismatches.json')}
print(hashes)

def rows(p):
    return list(csv.DictReader(io.StringIO(open(p, 'rb').read().decode('utf-8'), newline='')))
O = rows(orig_p); C = rows(corr_p)
assert len(O) == len(C) == 1162 and all(a['input'] == b['input'] for a, b in zip(O, C))

items = []
for i, (r, q) in enumerate(zip(O, C)):
    names, stmts, hyp = c.parse(r['input'])
    ws, _ = c.witnesses(names, stmts)
    items.append(dict(row=i, names=names, stmts=stmts, hyp=hyp, ws=ws, key=int(r['label']),
                      corrected=int(q['label']), template=r['template'],
                      F=int(all(c.holds(g, hyp) for g in ws))))

tabs = {}
def label(x, wrong, fork):
    n = len(x['names']); idx = {v: i + 1 for i, v in enumerate(x['names'])}
    k = (x['names'], x['stmts'], wrong, fork)
    if k not in tabs:
        mec = [frozenset((idx[a], idx[b]) for a, b in g) for g in x['ws']]
        tabs[k] = (gen.table(n, mec, wrong, fork), len(mec))
    cnt, m = tabs[k]
    i, j, kk = gen.asked(x['hyp'], idx)
    return int(cnt.get((i, j, kk), 0) == m)

for x in items:
    x['W'] = label(x, True, True)    # generator as written
    x['RF'] = label(x, False, True)  # lookup corrected, loop bug kept
    x['WN'] = label(x, True, False)  # loop fixed, lookup as written
    x['I'] = label(x, False, False)  # both corrected
assert all(x['W'] == x['key'] for x in items), 'rebuild no longer reproduces the published labels'

M = json.load(open(EX + 'mismatches.json', encoding='utf-8'))
Mt = {m['row']: m for m in M if m['split'] == 'test'}
lookup17 = sorted(r for r, m in Mt.items() if m['grp'] == 'B:wrong-read')
other16 = sorted(r for r, m in Mt.items() if m['grp'] != 'B:wrong-read')
relabel = sorted(x['row'] for x in items if x['corrected'] != x['key'])
assert len(Mt) == 33 and len(lookup17) == 17 and len(other16) == 16
# our recomputation agrees with the stored examination fields
for r, m in Mt.items():
    x = items[r]
    assert (x['F'], x['I'], x['RF'], x['WN'], x['key']) == (m['F'], m['I'], m['correct_read_forkbug'], m['wrong_read_nofork'], m['key']), r
assert sum(x['F'] != x['key'] for x in items) == 33

res = dict(input_blobs=hashes, n=len(items))
res['relabelled_rows'] = relabel
res['lookup17_rows'] = lookup17
res['other16_rows'] = other16
res['relabelled_and_lookup17'] = sorted(set(relabel) & set(lookup17))
res['relabelled_not_lookup17'] = sorted(set(relabel) - set(lookup17))
res['lookup17_not_relabelled'] = sorted(set(lookup17) - set(relabel))
res['relabelled_and_other16'] = sorted(set(relabel) & set(other16))
res['relabelled_not_in_our_33'] = sorted(set(relabel) - set(Mt))

# which generator setting the corrected file matches
for name in ('W', 'RF', 'WN', 'I', 'F'):
    res['corrected_equals_' + name] = sum(x['corrected'] == x[name] for x in items)
res['rows_corrected_ne_RF'] = [x['row'] for x in items if x['corrected'] != x['RF']]
res['rows_corrected_ne_I'] = [x['row'] for x in items if x['corrected'] != x['I']]
res['rows_lookup_fix_changes'] = [x['row'] for x in items if x['RF'] != x['key']]
res['rows_loop_fix_changes_label'] = [x['row'] for x in items if x['WN'] != x['key']]
# our frozen reading against the two label sets
res['frozen_agrees_published'] = sum(x['F'] == x['key'] for x in items)
res['frozen_agrees_corrected'] = sum(x['F'] == x['corrected'] for x in items)
res['rows_frozen_ne_corrected'] = [x['row'] for x in items if x['F'] != x['corrected']]

per = []
for r in relabel:
    x = items[r]
    per.append(dict(row=r, template=x['template'], hyp=list(x['hyp']), n_variables=len(x['names']),
                    graphs_in_class=len(x['ws']), published=x['key'], corrected=x['corrected'],
                    frozen_reading=x['F'], gen_as_written=x['W'], gen_lookup_fixed=x['RF'],
                    gen_both_fixed=x['I'], gen_loop_fixed_only=x['WN'],
                    examination_group=Mt[r]['grp'] if r in Mt else None,
                    hypothesis_text=O[r]['input'].split('\nHypothesis:')[1].strip()))
res['per_item'] = per
# the 16 other disagreements: what the corrected file says
res['other16_detail'] = [dict(row=r, grp=Mt[r]['grp'], hyp=list(items[r]['hyp']), published=items[r]['key'],
                              corrected=items[r]['corrected'], frozen=items[r]['F']) for r in other16]

# the relabelled items outside our 33: readings and per-graph truth
extra = []
for r in res['relabelled_not_in_our_33']:
    x = items[r]; kind, a, b = x['hyp']
    rd = {nm: int(all(f(g, a, b) for g in x['ws'])) for nm, f in readings.R[kind].items()}
    per_graph = [int(c.holds(g, x['hyp'])) for g in x['ws']]
    extra.append(dict(row=r, text=O[r]['input'], hyp=list(x['hyp']), readings=rd,
                      frozen_true_in=sum(per_graph), graphs=len(x['ws']),
                      graphs_edges=[sorted(a + '>' + b for a, b in g) for g in x['ws']],
                      published=x['key'], corrected=x['corrected'], RF=x['RF'], I=x['I'], WN=x['WN']))
res['outside_33_detail'] = extra

# label transitions within the relabelled set, by examination group
res['transitions'] = dict(collections.Counter(f"{x['published']}->{x['corrected']}" for x in per))
json.dump(res, open(out_p, 'w', encoding='utf-8'), indent=1)
for k, v in res.items():
    if k not in ('per_item', 'outside_33_detail', 'other16_detail'):
        print(k, v)
for p in per: print({k: v for k, v in p.items() if k != 'hypothesis_text'}, '|', p['hypothesis_text'])
print()
for d in res['other16_detail']: print(d)
print()
for e in extra:
    print(json.dumps({k: v for k, v in e.items()}, indent=0))
