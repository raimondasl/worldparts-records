"""Exploration: structure of meta-models, v1 questions and v1.5 CSV (development data only)."""
import json, collections
import pandas as pd
REPO = 'D:/worldparts-data/external/cladder-repo'
meta = json.load(open(f'{REPO}/data/cladder-v1-meta-models.json', encoding='utf-8'))
qs = json.load(open(f'{REPO}/data/cladder-v1-questions.json', encoding='utf-8'))
csv = pd.read_csv('D:/worldparts-data/external/cladder/full_v1.5_default.csv', keep_default_na=False)
print('meta models', len(meta))
print(collections.Counter((m['graph_id'], m['equation_type'], m['builder']) for m in meta))
print('meta ids contiguous', [m['model_id'] for m in meta] == list(range(len(meta))))
print('questions', len(qs))
print(collections.Counter((q['meta']['graph_id'], q['meta']['query_type']) for q in qs).most_common(80))
print('q with model_id', sum('model_id' in q['meta'] for q in qs))
print('csv', len(csv), csv.columns.tolist())
print(collections.Counter(zip(csv.graph_id, csv.query_type)).most_common(80))
qid = {q['question_id']: q for q in qs}
both = [i for i in csv.id if i in qid]
print('csv ids also in v1 questions', len(both))
same = 0
for _, r in csv.iterrows():
    q = qid.get(r['id'])
    if q is None: continue
    if r['prompt'].endswith(q['question']) and q['given_info'] in r['prompt']:
        same += 1
print('csv rows whose id matches a v1 question with the same given_info+question', same)
