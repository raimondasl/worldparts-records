"""C3 sample items on arrowhead whose builder witnesses do not render under BP:
try simple generator-faithful witnesses (Y depends on X only, so BP equals exact)
for both labels. Writes .../verify/c3_gen_witness.json"""
import itertools, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402
import vchecks as K  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
_, meta = V.load()
items = {}
with open(os.path.join(OUT, 'items_v.jsonl'), encoding='utf-8') as f:
    for r in map(json.loads, f):
        items[r['item_id']] = r
res = {}
for iid in (2390, 7150, 7318, 21517):
    r = items[iid]
    d = [x for x in r['per_model'] if x['bp_label'] == r['label']][0]
    mm = meta[d['model_id']]
    out = {}
    g = [np.linspace(K.interval(k)[0] + 1e-6, K.interval(k)[1] - 1e-6, 41) for k in r['numbers']]
    for lab in ('yes', 'no'):
        for rd in ('box', 'own'):
            ok = None
            for y0, y1 in itertools.product(*g):
                if V.answer(r['qt'], y1 - y0, r['polarity']) != lab:
                    continue
                p = dict(mm['params'])
                p['p(Y | X, V2, V3)'] = [[[y0, y0], [y0, y0]], [[y1, y1], [y1, y1]]]
                c = K.check_model(p, mm, r['qt'], r['numbers'], r['polarity'], rd)
                if c['in_support'] and c['renders_bp'] and c['label_bp'] == lab:
                    ok = {'y0': y0, 'y1': y1, 'value_bp': c['value_bp']}
                    break
            out[f'{lab}_{rd}'] = ok
    res[iid] = out
    print(iid, r['qt'], r['label'], r['numbers'], {k: (v is not None) for k, v in out.items()})
json.dump(res, open(os.path.join(OUT, 'c3_gen_witness.json'), 'w'), indent=1)
