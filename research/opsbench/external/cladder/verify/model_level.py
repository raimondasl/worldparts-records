"""Model-level check (all released Bernoulli models): stored key fields against our
exact enumeration and our BP replica. Writes .../verify/model_level_v.json"""
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
_, meta = V.load()
F = {'ATE(Y | X)': ('ate',), 'ETT(Y | X)': ('ett',), 'NDE(Y | X)': ('nde',), 'NIE(Y | X)': ('nie',)}
diff = collections.defaultdict(list)
bpmax = 0.0
for mm in meta:
    if mm['equation_type'] != 'bernoulli':
        continue
    m = V.M.from_params(mm['params'])
    gt = mm['groundtruth']
    g = mm['graph_id']
    for k, (qt,) in F.items():
        ve, vb = V.estimand(qt, m, 'exact'), V.estimand(qt, m, 'bp')
        diff[(g, k)].append(abs(ve - gt[k]))
        bpmax = max(bpmax, abs(vb - gt[k]))
    me, mb = V.marg(m, {}, 'exact'), V.marg(m, {}, 'bp')
    diff[(g, 'P(Y=1)')].append(abs(me['Y'] - gt['P(Y=1)']))
    bpmax = max(bpmax, abs(mb['Y'] - gt['P(Y=1)']))
    for x in (0, 1):
        k = f'P(Y=1 | X={x})'
        ve, vb = V.marg(m, {'X': x}, 'exact')['Y'], V.marg(m, {'X': x}, 'bp')['Y']
        diff[(g, k)].append(abs(ve - gt[k]))
        bpmax = max(bpmax, abs(vb - gt[k]))
out = {'bp_replica_max_abs_diff_all_fields': bpmax, 'exact_vs_stored': {}}
for (g, k), v in sorted(diff.items()):
    v = np.array(v)
    if v.max() > 1e-12:
        out['exact_vs_stored'][f'{g}|{k}'] = {'n': len(v), 'median': float(np.median(v)), 'max': float(v.max()),
                                              'n_gt_0.005': int((v > 0.005).sum())}
    else:
        out['exact_vs_stored'].setdefault('_matching_fields_max', 0.0)
        out['exact_vs_stored']['_matching_fields_max'] = max(out['exact_vs_stored']['_matching_fields_max'], float(v.max()))
json.dump(out, open(os.path.join(OUT, 'model_level_v.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
