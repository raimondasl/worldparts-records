"""Closed-form check of the mechanism, without pomegranate.

With no evidence, every message a factor sends UP to a parent is uniform (the child's CPT sums
to 1), so loopy belief propagation reduces to a forward pass that treats each node's parents as
independent:  b(V=1) = sum_pa P(V=1 | pa) * prod_{p in pa} b(p).
This is exact when no two parents share an ancestor (chain, fork, collision) and wrong otherwise.
CLadder's stored P(V=1), ATE, NDE and NIE involve no evidence (interventions replace mechanisms,
bayes.py:458-463), so if loopy BP explains the key, the key must equal this forward pass.
(ETT and P(Y | X=x) involve evidence, so they are not covered by this closed form.)
Writes ../out/closed_form.json
"""
import json
import os
import statistics
from itertools import product

import cl_common as C

OUTDIR = os.path.join(C.OUT, 'out')


def forward(params, do=None):
    do = do or {}
    b = {}
    for name, parents, arr in C.parse_params(params):  # stored in topological order
        if name in do:
            b[name] = float(do[name])
            continue
        if not parents:
            b[name] = float(arr.ravel()[0])  # 'random' builder stores roots as [p]
            continue
        s = 0.0
        for combo in product([0, 1], repeat=len(parents)):
            w = 1.0
            for p, c in zip(parents, combo):
                w *= b[p] if c else 1 - b[p]
            s += float(arr[combo]) * w
        b[name] = s
    return b


def fwd_block(params, mediators):
    out = {f'P({k}=1)': v for k, v in forward(params).items()}
    d1, d0 = forward(params, {'X': 1}), forward(params, {'X': 0})
    out['ATE(Y | X)'] = d1['Y'] - d0['Y']
    if mediators:
        out['NDE(Y | X)'] = forward(params, {'X': 1, **{m: d0[m] for m in mediators}})['Y'] - d0['Y']
        out['NIE(Y | X)'] = forward(params, {'X': 0, **{m: d1[m] for m in mediators}})['Y'] - d0['Y']
    else:
        out['NDE(Y | X)'] = out['ATE(Y | X)']
        out['NIE(Y | X)'] = 0.0
    return out


def main():
    meta = {mm['model_id']: mm for mm in C.load_meta()}
    vals = {}
    with open(os.path.join(OUTDIR, 'values.jsonl'), encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            vals[r['model_id']] = r
    res = {}
    for g in C.LOOPY + C.LOOP_FREE:
        dk, dex = [], []
        for mid, r in vals.items():
            if r['graph_id'] != g:
                continue
            fb = fwd_block(meta[mid]['params'], r['mediators'])
            for k, v in fb.items():
                dk.append(abs(v - r['key'][k]))
                dex.append(abs(r['exact'][k] - r['key'][k]))
        res[g] = {'loopy': g in C.LOOPY, 'n_values': len(dk),
                  'forward_vs_key_max': max(dk), 'forward_vs_key_median': statistics.median(dk),
                  'exact_vs_key_max_same_values': max(dex),
                  'exact_vs_key_median_same_values': statistics.median(dex)}
        print(f"{g:12s} n={len(dk):5d} |forward-key| max {max(dk):.3g}   |exact-key| max {max(dex):.3g} "
              f"med {statistics.median(dex):.3g}")
    with open(os.path.join(OUTDIR, 'closed_form.json'), 'w', encoding='utf-8') as f:
        json.dump({'quantities': ['P(V=1) for all V', 'ATE(Y | X)', 'NDE(Y | X)', 'NIE(Y | X)'], 'per_graph': res},
                  f, indent=1)


if __name__ == '__main__':
    main()
