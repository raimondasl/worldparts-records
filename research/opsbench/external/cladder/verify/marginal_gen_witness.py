"""Explicit, fully verified witnesses for the generator-faithful marginal finding
(confounding only): build the model at a grid point, render it with our BP replica,
and recompute the generator's P(Y) and label. Prints one line per checked item."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402
import vchecks as K  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
_, meta = V.load()
ids = json.load(open(os.path.join(OUT, 'marginal_gen.json')))['ids']['confounding']
items = {}
with open(os.path.join(OUT, 'items_v.jsonl'), encoding='utf-8') as f:
    for r in map(json.loads, f):
        items[r['item_id']] = r
rng = np.random.default_rng(20261008)
pick = sorted(rng.choice(ids, 8, replace=False).tolist())
res = []
for iid in pick:
    r = items[iid]
    d = [x for x in r['per_model'] if x['bp_label'] == r['label']][0]
    mm = meta[d['model_id']]
    m = V.M.from_params(mm['params'])
    px = (1 - m.t['V1']) * m.t['X'][0] + m.t['V1'] * m.t['X'][1]
    ys = [V.marg_exact(m, {'X': x})['Y'] for x in (0, 1)]
    o = 'no' if r['label'] == 'yes' else 'yes'
    found = None
    for b in np.linspace(0.02, 0.98, 49):
        for q0 in np.linspace(0.02, 0.98, 49):
            q1 = (px - (1 - b) * q0) / b
            if not (0.01 < q1 < 0.99):
                continue
            w = {1: b * q1 / px, 0: b * (1 - q1) / (1 - px)}
            for choice in range(4):
                R = np.zeros((2, 2))
                okk = True
                for x in (0, 1):
                    lo, hi = K._t_range(ys[x], w[x])
                    if lo > hi:
                        okk = False
                        break
                    t = (lo + 1e-6) if (choice >> x) & 1 else (hi - 1e-6)
                    R[1, x] = t
                    R[0, x] = (ys[x] - w[x] * t) / (1 - w[x])
                if not okk or R.min() <= 0 or R.max() >= 1:
                    continue
                p = {'p(V1)': float(b), 'p(X | V1)': [float(q0), float(q1)], 'p(Y | V1, X)': R.tolist()}
                chk = K.check_model(p, mm, 'marginal', r['numbers'], r['polarity'], 'box')
                if chk['in_support'] and chk['renders_bp'] and chk['label_bp'] == o:
                    found = (b, q0, chk['value_bp'], chk['value_exact'], chk['label_exact'])
                    break
            if found:
                break
        if found:
            break
    res.append({'item_id': iid, 'label': r['label'], 'key_bp_value': d['bp_value'], 'witness': found})
    print(iid, r['label'], round(d['bp_value'], 4), found)
json.dump(res, open(os.path.join(OUT, 'marginal_gen_witness.json'), 'w'), indent=1)
