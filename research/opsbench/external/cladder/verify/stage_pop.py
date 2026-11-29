"""Stage 2: population-level recount from our own stage-1 output (items_v.jsonl).

Recounts, with our code only: key reproduction, prompt rendering (BP vs exact),
C2 label flips (exact label != item label), tolerance sensitivity of C2,
and the identification identities per (query type, graph) under both readings.
Writes D:/worldparts-data/external/cladder-work/verify/pop.json
"""
from __future__ import annotations

import collections
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
BUILDER = 'D:/worldparts-data/external/cladder-work/dev/summary.json'


def boundaries(qt):
    if qt == 'marginal':
        return [0.5, 0.005]
    if qt == 'exp_away':
        return [0.0]
    return [0.0, 0.005, -0.005]


def load_items():
    with open(os.path.join(OUT, 'items_v.jsonl'), encoding='utf-8') as f:
        return [json.loads(x) for x in f]


def main():
    items = load_items()
    P = {}
    # mapping
    st = collections.Counter(r['status'] for r in items)
    P['mapping_status'] = dict(st)
    P['n_numeric'] = len(items)
    P['n_with_several_bp_candidates'] = sum(1 for r in items if r['n_bp_candidates'] > 1)
    # keep label-consistent candidates
    for r in items:
        r['keep'] = [d for d in r['per_model'] if d['bp_label'] == r['label']]
    # key reproduction: stored value vs our BP replica, and printed 2-dec value
    mx = 0.0
    pv_bad = 0
    for r in items:
        for d in r['keep']:
            if 'stored_value' in d:
                mx = max(mx, abs(d['stored_value'] - d['bp_value']))
        if r['printed_value'] is not None and not any(abs(d['bp_value'] - r['printed_value']) <= 0.005 + 1e-12 for d in r['keep']):
            pv_bad += 1
    P['max_abs_stored_minus_our_bp'] = mx
    P['items_printed_value_inconsistent_with_bp'] = pv_bad
    # rendering: does exact rendering of the mapped model reproduce the prompt?
    ren = collections.Counter()
    for r in items:
        ok = all(d['model_id'] in r['exact_render_match'] for d in r['keep'])
        if not ok:
            ren[f"{r['qt']}|{r['graph']}"] += 1
    P['exact_render_fails_by_type'] = dict(ren)
    P['exact_render_fails_total'] = sum(ren.values())
    # C2: label from exact computation differs from the item label (all candidates agree)
    flips = []
    vd9 = collections.Counter()
    vd5 = collections.Counter()
    for r in items:
        k = r['keep']
        if all(abs(d['exact_value'] - d['bp_value']) > 1e-9 for d in k):
            vd9[r['qt']] += 1
        if all(abs(d['exact_value'] - d['bp_value']) > 0.005 for d in k):
            vd5[r['qt']] += 1
        if all(d['exact_label'] != r['label'] for d in k):
            flips.append(r)
    P['c2_value_diff_gt_1e-9'] = sum(vd9.values())
    P['c2_value_diff_gt_0.005'] = sum(vd5.values())
    P['c2_flip_count'] = len(flips)
    P['c2_flip_by_type'] = dict(collections.Counter(f"{r['qt']}|{r['graph']}" for r in flips))
    P['c2_flip_ids'] = sorted(r['item_id'] for r in flips)
    # tolerance sensitivity: distance of exact and BP values to every label boundary
    mind_all, mind_flip = 1.0, 1.0
    for r in items:
        for d in r['keep']:
            for b in boundaries(r['qt']):
                for v in (d['exact_value'], d['bp_value']):
                    mind_all = min(mind_all, abs(v - b))
                    if r in flips:
                        mind_flip = min(mind_flip, abs(v - b))
    P['min_distance_any_value_to_a_label_boundary'] = mind_all
    P['min_distance_to_boundary_among_flips'] = mind_flip
    # flips if the cut were moved (sensitivity), for cut in {0, 0.001, 0.005, 0.01}
    sens = {}
    for cut in (0.0, 0.001, 0.0025, 0.005, 0.01):
        old = V.CUT
        V.CUT = cut
        n = 0
        for r in items:
            k = r['keep']
            if all(V.answer(r['qt'], d['exact_value'], r['polarity']) != V.answer(r['qt'], d['bp_value'], r['polarity']) for d in k):
                n += 1
        V.CUT = old
        sens[str(cut)] = n
    P['c2_flips_exact_vs_bp_label_by_cut'] = sens
    # compare with builder's list
    with open(BUILDER, encoding='utf-8') as f:
        B = json.load(f)
    bflip = set(B['c2_label_flip_item_ids'])
    ours = set(P['c2_flip_ids'])
    P['c2_flip_vs_builder'] = {'builder': len(bflip), 'ours': len(ours), 'both': len(bflip & ours),
                               'only_builder': sorted(bflip - ours), 'only_ours': sorted(ours - bflip)}
    P['c2_flip_detail'] = [{'item_id': r['item_id'], 'qt': r['qt'], 'graph': r['graph'], 'label': r['label'],
                            'numbers': r['numbers'],
                            'bp_value': [d['bp_value'] for d in r['keep']],
                            'exact_value': [d['exact_value'] for d in r['keep']],
                            'exact_label': [d['exact_label'] for d in r['keep']]} for r in flips]
    with open(os.path.join(OUT, 'pop.json'), 'w', encoding='utf-8') as f:
        json.dump(P, f, indent=1)
    show = {k: v for k, v in P.items() if k not in ('c2_flip_detail',)}
    print(json.dumps(show, indent=1))


if __name__ == '__main__':
    main()
