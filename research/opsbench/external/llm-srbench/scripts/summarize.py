import json, sys, collections
rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]
st = collections.Counter(r['status'] for r in rows)
print('status', dict(st))
chk = [r for r in rows if r['status'].startswith('checked')]
single = [r for r in rows if r['status'].startswith('single')]
print('noisy', sum(r['noise']['noisy'] for r in chk + single), 'of', len(chk + single))
import numpy as np
q = [r['noise']['q99_resid_over_precision'] for r in chk + single]
print('q99 resid/precision: min %.3g median %.3g max %.3g' % (min(q), np.median(q), max(q)))
print('gold Acc_0.1 pass: train', sum(r['gold_acc']['train']['pass'] for r in chk + single), 'test', sum(r['gold_acc']['test']['pass'] for r in chk + single), 'ood', sum(r['gold_acc']['ood']['pass'] for r in chk + single), 'of', len(chk + single))
print('n_terms', collections.Counter(r.get('n_terms') for r in rows))
print('symbolic constants', sum(bool(r.get('symbolic_constants')) for r in rows))
for mode in ('norefit', 'refit'):
    for split in ('train', 'test', 'ood'):
        c1 = c2 = 0
        t1 = t2 = 0
        for r in chk:
            a = b = False
            for t in r['terms']:
                d = t[split] if mode == 'norefit' else t.get('refit', {}).get(split)
                if not d: continue
                a |= d['case1']; b |= d['case2']
                t1 += d['case1']; t2 += d['case2']
            c1 += a; c2 += b
        print(f'{mode:7s} {split:5s} problems with a case-1 term: {c1}; with a case-2 term: {c2}  (terms: {t1}, {t2}) of {len(chk)} checked')
by = collections.defaultdict(lambda: [0, 0, 0])
for r in chk:
    a = any(t['train']['case1'] for t in r['terms']); b = any(t['train']['case2'] for t in r['terms'])
    x = by[r['domain']]; x[0] += 1; x[1] += a; x[2] += b
print('by domain (checked, case1, case2; train, no refit):', dict(by))
for r in rows:
    if r['status'].startswith('not'):
        print('NOT CHECKABLE', r['domain'], r['status'], r.get('error', '')[:160])
