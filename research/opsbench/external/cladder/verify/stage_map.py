"""Stage 1 of the independent verification: map every numeric CLadder item to its
hidden model and recompute its answer, with our own code only (vcore.py).

Mapping key (our own): same story_id and graph_id; Bernoulli model; the model's
background text followed by a space starts the prompt; every printed percentage
equals the model rendered by the generator's path (loopy BP, our replica). We also
record whether exact rendering matches.

Output: D:/worldparts-data/external/cladder-work/verify/items_v.jsonl
"""
from __future__ import annotations

import collections
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
NUMERIC = ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation', 'exp_away')


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    df, meta = V.load()
    groups = collections.defaultdict(list)
    for mm in meta:
        if mm['equation_type'] == 'bernoulli':
            groups[(mm['story_id'], mm['graph_id'])].append(mm['model_id'])
    models = {}
    rcache = {}

    def model(mid):
        if mid not in models:
            models[mid] = V.M.from_params(meta[mid]['params'])
        return models[mid]

    def rend(mid, qt, backend):
        k = (mid, qt, backend)
        if k not in rcache:
            spec = V.shown_spec(qt, meta[mid]['structure'])
            rcache[k] = V.render(model(mid), spec, backend)
        return rcache[k]

    out = open(os.path.join(OUT, 'items_v.jsonl'), 'w', encoding='utf-8')
    n = 0
    stats = collections.Counter()
    for _, row in df.iterrows():
        qt = row['query_type']
        if qt not in NUMERIC:
            continue
        n += 1
        prompt = row['prompt']
        pol = V.polarity(qt, prompt)
        cands = [mid for mid in groups[(row['story_id'], row['graph_id'])]
                 if prompt.startswith(meta[mid]['background'] + ' ')]
        rec = {'item_id': int(row['id']), 'qt': qt, 'graph': row['graph_id'], 'story': row['story_id'],
               'prop': row['question_property'], 'label': row['label'], 'polarity': pol,
               'printed_value': V.printed_value(row['reasoning']), 'n_bg_candidates': len(cands)}
        if not cands:
            rec['status'] = 'no-background-candidate'
            out.write(json.dumps(rec) + '\n')
            stats['no-bg'] += 1
            continue
        bg = meta[cands[0]]['background']
        nums = V.numbers_after(prompt, bg)
        rec['numbers'] = nums
        bp_match, ex_match = [], []
        for mid in cands:
            if [V.pct(x) for x in rend(mid, qt, 'bp')] == nums:
                bp_match.append(mid)
            if [V.pct(x) for x in rend(mid, qt, 'exact')] == nums:
                ex_match.append(mid)
        rec['bp_render_match'] = bp_match
        rec['exact_render_match'] = ex_match
        per = []
        for mid in bp_match:
            m = model(mid)
            vb = V.estimand(qt, m, 'bp')
            ve = V.estimand(qt, m, 'exact')
            d = {'model_id': mid, 'bp_value': vb, 'exact_value': ve,
                 'bp_label': V.answer(qt, vb, pol), 'exact_label': V.answer(qt, ve, pol),
                 'bp_shown': rend(mid, qt, 'bp'), 'exact_shown': rend(mid, qt, 'exact')}
            gt = meta[mid].get('groundtruth', {})
            gk = {'ate': 'ATE(Y | X)', 'ett': 'ETT(Y | X)', 'nde': 'NDE(Y | X)', 'nie': 'NIE(Y | X)',
                  'marginal': 'P(Y=1)'}.get(qt)
            if gk:
                d['stored_value'] = gt[gk]
            if qt in ('nde', 'nie') and row['graph_id'] == 'arrowhead':
                d['textbook_value'] = V.tb_arrowhead(m, qt)
            per.append(d)
        # keep candidates whose generator-path label reproduces the item label
        keep = [d for d in per if d['bp_label'] == row['label']]
        rec['per_model'] = per
        rec['n_bp_candidates'] = len(per)
        rec['n_label_consistent'] = len(keep)
        if len(per) == 0:
            rec['status'] = 'unmapped'
        elif len(keep) == 0:
            rec['status'] = 'no-label-consistent-candidate'
        elif len(keep) == 1:
            rec['status'] = 'unique'
        else:
            vals = {(d['bp_label'], d['exact_label']) for d in keep}
            rec['status'] = 'ambiguous-same-labels' if len(vals) == 1 else 'ambiguous'
        stats[rec['status']] += 1
        out.write(json.dumps(rec) + '\n')
        if n % 1000 == 0:
            print(n, f'{time.time() - t0:.0f}s', dict(stats), flush=True)
    out.close()
    print('numeric items', n, dict(stats), f'{time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
