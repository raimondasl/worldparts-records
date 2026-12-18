"""Aggregate counts only (no problem names) from the two term-check runs."""
import json, collections, sys
def load(p): return [json.loads(l) for l in open(p, encoding='utf-8')]
def counts(rows, keep):
    out = {}
    rs = [r for r in rows if keep(r)]
    out['problems'] = len(rs)
    out['by_domain'] = dict(collections.Counter(r['domain'] for r in rs))
    out['n_terms'] = dict(sorted(collections.Counter(r.get('n_terms') for r in rs).items()))
    out['noise_free'] = sum(1 for r in rs if not r['noise']['noisy'])
    out['gold_fails_acc01'] = {s: sum(1 for r in rs if not r['gold_acc'][s]['pass']) for s in ('train', 'test', 'ood')}
    for mode in ('no_refit', 'refit'):
        for split in ('train', 'test', 'ood'):
            c1 = c2 = 0
            d1 = collections.Counter(); d2 = collections.Counter()
            for r in rs:
                a = b = False
                for t in r['terms']:
                    d = t[split] if mode == 'no_refit' else t.get('refit', {}).get(split)
                    if not d: continue
                    a |= d['case1']; b |= d['case2']
                c1 += a; c2 += b
                if a: d1[r['domain']] += 1
                if b: d2[r['domain']] += 1
            out[f'{mode}_{split}'] = {'case1_problems': c1, 'case2_problems': c2, 'case1_by_domain': dict(d1), 'case2_by_domain': dict(d2)}
    # refit case 1 on train that also holds on test and OOD
    both = 0
    for r in rs:
        for t in r['terms']:
            rf = t.get('refit', {})
            if rf.get('train', {}).get('case1') and rf.get('test', {}).get('case1') and rf.get('ood', {}).get('case1'):
                both += 1; break
    out['refit_case1_train_also_test_and_ood_problems'] = both
    return out
r1 = load(sys.argv[1]); r2 = load(sys.argv[2])
agg = {
  'population': {'lsr_synth_problems': len(r1), 'by_domain': dict(collections.Counter(r['domain'] for r in r1)),
                 'paper_says_per_summarising_fetch_unverified': {'chemistry': 36, 'biology': 24, 'physics': 43, 'material_science': 25, 'total': 128}},
  'preregistered_reading': {'status': dict(collections.Counter(r['status'] for r in r1)),
                            'checked': counts(r1, lambda r: r['status'] == 'checked')},
  'repaired_reading_chemistry': {
      'status': dict(collections.Counter(r['status'] for r in r2 if r['domain'] == 'chem_react')),
      'gold_reproduces_train_within_precision': sum(1 for r in r2 if r['domain'] == 'chem_react' and r.get('noise', {}).get('q99_resid_over_precision', 9e9) <= 1),
      'confirmed': counts(r2, lambda r: r['domain'] == 'chem_react' and r.get('noise', {}).get('q99_resid_over_precision', 9e9) <= 1)},
}
json.dump(agg, open(sys.argv[3], 'w', encoding='utf-8'), indent=1)
print(json.dumps(agg, indent=1)[:6000])
