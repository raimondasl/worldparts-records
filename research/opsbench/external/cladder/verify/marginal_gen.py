"""Generator-faithful reading: is the marginal question identified on loopy graphs?
Counts confounding and mediation marginal items whose other label is reachable by a
box-support model that renders the identical prompt under the generator's (BP) path.
Writes D:/worldparts-data/external/cladder-work/verify/marginal_gen.json"""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402
import vchecks as K  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
_, meta = V.load()
res = collections.Counter()
ids = collections.defaultdict(list)
with open(os.path.join(OUT, 'items_v.jsonl'), encoding='utf-8') as f:
    for r in map(json.loads, f):
        if r['qt'] != 'marginal' or r['graph'] not in ('confounding', 'mediation'):
            continue
        keep = [d for d in r['per_model'] if d['bp_label'] == r['label']]
        o = 'no' if r['label'] == 'yes' else 'yes'
        hit = True
        for d in keep:
            rg = K.marginal_gen_range(meta[d['model_id']])
            reach = K.labels_reachable('marginal', r['polarity'], *rg) if rg else []
            hit &= o in reach
        res[(r['graph'], 'n')] += 1
        res[(r['graph'], 'other_label_reachable_gen')] += hit
        if hit:
            ids[r['graph']].append(r['item_id'])
out = {f'{a}|{b}': v for (a, b), v in res.items()}
out['ids'] = ids
json.dump(out, open(os.path.join(OUT, 'marginal_gen.json'), 'w'), indent=1)
print({k: v for k, v in out.items() if k != 'ids'})
