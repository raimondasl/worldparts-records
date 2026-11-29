"""Step 1: input hashes, and how the audit's id maps to the main file's id."""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

out = {}
out['audit_sha256'] = C.sha256(C.AUDIT)
out['audit_git_blob'] = C.git_blob(C.AUDIT)
out['audit_bytes'] = C.AUDIT.stat().st_size
out['main_sha256'] = C.sha256(C.MAIN)
out['main_bytes'] = C.MAIN.stat().st_size

A = C.audit_rows()
M = C.main_rows()
D = C.dev_records()
out['audit_rows'] = len(A)
out['audit_columns'] = list(A[0].keys())
ids = [int(r['id']) for r in A]
out['audit_ids_unique'] = len(set(ids)) == len(ids)
out['main_rows'] = len(M)
out['audit_ids_in_main'] = sum(i in M for i in ids)
out['main_ids_not_in_audit'] = len(set(M) - set(ids))
out['dev_records'] = len(D)

# compare query_type, graph, label, rung on every row
mism = collections.Counter()
for r in A:
    m = M[int(r['id'])]
    for a, b in (('query_type', 'query_type'), ('graph_id', 'graph_id'), ('label', 'label'), ('rung', 'rung')):
        if str(r[a]).strip() != str(m[b]).strip():
            mism[a] += 1
out['row_field_mismatches_all_rows'] = dict(mism)

# 25 spaced rows printed in full for the report, plus the prompt's printed percentages
import re
step = max(1, len(A) // 25)
sample = []
for r in A[::step][:25]:
    i = int(r['id'])
    m = M[i]
    d = D.get(i)
    sample.append({'id': i, 'audit': [r['query_type'], r['graph_id'], r['label']],
                   'main': [m['query_type'], m['graph_id'], m['label']],
                   'dev_numbers': d['numbers'] if d else None,
                   'main_prompt_percentages': [int(x) for x in re.findall(r'(\d+)%', m['prompt'])]})
out['sample_25'] = sample
out['sample_25_all_equal'] = all(s['audit'] == s['main'] for s in sample)
out['sample_numbers_equal_dev'] = sum(1 for s in sample if s['dev_numbers'] is not None and s['dev_numbers'] == s['main_prompt_percentages'])
out['sample_with_numbers'] = sum(1 for s in sample if s['dev_numbers'])

# dev records vs main
out['dev_ids_in_main'] = sum(i in M for i in D)
dm = sum(1 for i, d in D.items() if (d['query_type'], d['graph_id'], d['label']) != (M[i]['query_type'], M[i]['graph_id'], M[i]['label']))
out['dev_vs_main_mismatch'] = dm
num = [i for i, d in D.items() if d.get('numbers')]
out['dev_numeric'] = len(num)

# verdict tables
out['reading_E'] = dict(collections.Counter(r['reading_E'] for r in A))
out['reading_R'] = dict(collections.Counter(r['reading_R'] for r in A))
out['E_R'] = dict(collections.Counter(r['reading_E'] + '|' + r['reading_R'] for r in A))
out['reasons'] = dict(collections.Counter(r['reason'] for r in A).most_common())
out['reason_by_R'] = {k: dict(v) for k, v in
                      ((rr, collections.Counter(r['reason'] for r in A if r['reading_R'] == rr)) for rr in ('agree', 'contradict', 'undecidable'))}
out['audit_rows_with_R_range'] = sum(1 for r in A if r['R_low'] != '')
out['audit_rows_with_R_range_and_dev_numbers'] = sum(1 for r in A if r['R_low'] != '' and int(r['id']) in D and D[int(r['id'])].get('numbers'))
out['dev_numeric_without_audit_R_range'] = sorted(i for i in num if not any(True for _ in [0]) or False)[:0]
aR = {int(r['id']) for r in A if r['R_low'] != ''}
out['dev_numeric_not_in_aR'] = sorted(set(num) - aR)[:40]
out['n_dev_numeric_not_in_aR'] = len(set(num) - aR)
out['n_aR_not_dev_numeric'] = len(aR - set(num))
out['aR_not_dev_numeric_sample'] = sorted(aR - set(num))[:40]

(C.OUT / 's01_out.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
print(json.dumps({k: v for k, v in out.items() if k not in ('sample_25',)}, indent=1))
