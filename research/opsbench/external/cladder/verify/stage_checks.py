"""Stage 3: class checks against the builder's flags (our code only; the builder's
outputs are read as data: id lists and witness parameter files).

Writes D:/worldparts-data/external/cladder-work/verify/checks.json and the compact
committed copy verify/verify-summary.json.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402
import vchecks as K  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
BDEV = 'D:/worldparts-data/external/cladder-work/dev'
HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261008


def load():
    with open(os.path.join(OUT, 'items_v.jsonl'), encoding='utf-8') as f:
        items = {r['item_id']: r for r in map(json.loads, f)}
    for r in items.values():
        r['keep'] = [d for d in r['per_model'] if d['bp_label'] == r['label']]
    with open(os.path.join(BDEV, 'summary.json'), encoding='utf-8') as f:
        B = json.load(f)
    bitems = {}
    with open(os.path.join(BDEV, 'items.jsonl'), encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            bitems[r['item_id']] = r
    _, meta = V.load()
    return items, B, bitems, meta


def wfiles(cls, iid, reading):
    pat = os.path.join(BDEV, 'witnesses', f'{cls}_{iid}_{reading}_*.json')
    out = {}
    for fn in glob.glob(pat):
        with open(fn, encoding='utf-8') as f:
            w = json.load(f)
        out[w.get('witness_for_label', w['witness_label'])] = w
    return out


def strat_sample(ids, key, n, rng):
    by = collections.defaultdict(list)
    for i in ids:
        by[key(i)].append(i)
    for k in by:
        rng.shuffle(by[k])
    out = []
    keys = sorted(by)
    while len(out) < min(n, len(ids)):
        for k in keys:
            if by[k] and len(out) < n:
                out.append(by[k].pop())
    return sorted(out)


def main():
    t0 = time.time()
    items, B, bitems, meta = load()
    rng = np.random.default_rng(SEED)
    R = {}

    # ------------------------------------------------------------------ identification identities
    ident = collections.defaultdict(lambda: {'n': 0, 'gen_max_err': 0.0, 'exact_max_err': 0.0})
    for r in items.values():
        for d in r['keep']:
            st = meta[d['model_id']]['structure']
            fb = K.formula(r['qt'], st, d['bp_shown'])
            fe = K.formula(r['qt'], st, d['exact_shown'])
            k = f"{r['qt']}|{r['graph']}"
            ident[k]['n'] += 1
            if fb is None:
                ident[k]['formula'] = 'none (not identified by our derivation)'
                continue
            if r['qt'] == 'exp_away':  # sign identity only
                ident[k]['gen_max_err'] = max(ident[k]['gen_max_err'], float(np.sign(fb) != np.sign(d['bp_value'])))
                ident[k]['exact_max_err'] = max(ident[k]['exact_max_err'], float(np.sign(fe) != np.sign(d['exact_value'])))
                ident[k]['formula'] = 'sign only'
                continue
            ident[k]['gen_max_err'] = max(ident[k]['gen_max_err'], abs(fb - d['bp_value']))
            ident[k]['exact_max_err'] = max(ident[k]['exact_max_err'], abs(fe - d['exact_value']))
            ident[k]['formula'] = 'yes'
    R['identification'] = dict(sorted(ident.items()))
    print('identification done', f'{time.time() - t0:.0f}s', flush=True)

    # ------------------------------------------------------------------ C1 (all items of the four types)
    c1_own = set(B['c1_other_label_item_ids']['own-spec'])
    c1_box = set(B['c1_other_label_item_ids']['box'])
    strata = {}
    for iid in c1_own:
        strata[iid] = f"{items[iid]['qt']}|{items[iid]['graph']}"
    sample40 = strat_sample(sorted(c1_own), lambda i: strata[i], 40, rng)
    R['c1_sample40'] = sample40
    c1 = {}
    for r in items.values():
        key = (r['qt'], r['graph'])
        if key not in (('ett', 'confounding'), ('nde', 'arrowhead'), ('nie', 'arrowhead'), ('ate', 'IV')):
            continue
        per = []
        for d in r['keep']:
            mm = meta[d['model_id']]
            e = {'model_id': d['model_id']}
            if r['qt'] == 'ett':
                for rd in ('own', 'box'):
                    e[rd] = K.ett_conf(mm, r, rd)
            elif r['qt'] in ('nde', 'nie'):
                for rd in ('own', 'box'):
                    e[rd] = K.arrowhead(mm, r, rd)
            else:
                st = mm['structure']
                e['wald_of_bp_shown_minus_key'] = K.formula('ate', st, d['bp_shown']) - d['bp_value']
                e['wald_of_exact_shown_minus_exact_ate'] = K.formula('ate', st, d['exact_shown']) - d['exact_value']
                e['released_renders_exact'] = d['model_id'] in r['exact_render_match']
                e['gen_reading'] = K.iv_gen_reading(mm, r)
                # builder's witnesses, re-verified by our code under both renderings
                for rd, brd in (('own', 'own-spec'), ('box', 'box')):
                    ws = wfiles('C1', r['item_id'], brd)
                    e[f'builder_witnesses_{rd}'] = {
                        lab: K.check_model(w['witness_params'], mm, 'ate', r['numbers'], r['polarity'], rd)
                        for lab, w in ws.items()}
            per.append(e)
        c1[r['item_id']] = {'qt': r['qt'], 'graph': r['graph'], 'label': r['label'], 'polarity': r['polarity'],
                            'prop': r['prop'], 'builder_own': r['item_id'] in c1_own,
                            'builder_box': r['item_id'] in c1_box, 'per': per}
    print('C1 done', f'{time.time() - t0:.0f}s', flush=True)

    # C1 tallies under each reading
    def other(lbl):
        return 'no' if lbl == 'yes' else 'yes'
    tal = collections.defaultdict(collections.Counter)
    disagree = collections.defaultdict(list)
    for iid, c in c1.items():
        k = f"{c['qt']}|{c['graph']}"
        o = other(c['label'])
        for rd in ('own', 'box'):
            if c['qt'] == 'ett':
                hit = all(o in e[rd]['reachable'] for e in c['per'])
                wit = all(e[rd].get('witness', {}).get('in_support') and e[rd]['witness'].get('renders_bp')
                          and e[rd]['witness'].get('renders_exact') and e[rd]['witness'].get('label_bp') == o
                          and e[rd]['witness'].get('label_exact') == o for e in c['per'])
                tal[f'{rd}|{k}']['other_label_reachable'] += hit
                tal[f'{rd}|{k}']['other_label_sign_level'] += all(e[rd]['other_label_sign_level'] for e in c['per'])
                tal[f'{rd}|{k}']['explicit_witness_verified'] += bool(wit)
                bset = c1_own if rd == 'own' else c1_box
                if hit != (iid in bset):
                    disagree[f'{rd}|{k}'].append(iid)
            elif c['qt'] in ('nde', 'nie'):
                for sem in ('gen', 'exact', 'textbook'):
                    ok = all(e[rd][sem].get('range') for e in c['per'])
                    if not ok:
                        tal[f'{rd}|{k}'][f'{sem}_lp_failed'] += 1
                        continue
                    reach = [e[rd][sem]['reachable'] for e in c['per']]
                    vs_key = all(o in x for x in reach)
                    both = all('yes' in x and 'no' in x for x in reach)
                    rel_other = all(e[rd][sem]['released_label'] != c['label'] for e in c['per'])
                    tal[f'{rd}|{k}'][f'{sem}_other_than_key_reachable'] += vs_key
                    tal[f'{rd}|{k}'][f'{sem}_other_than_key_sign_level'] += all(e[rd][sem]['other_label_sign_level'] for e in c['per'])
                    tal[f'{rd}|{k}'][f'{sem}_both_labels_reachable'] += both
                    tal[f'{rd}|{k}'][f'{sem}_released_label_differs_from_key'] += rel_other
                    w = [e[rd][sem].get('witness_other_vs_key') for e in c['per']]
                    tal[f'{rd}|{k}'][f'{sem}_explicit_witness_verified'] += all(
                        x and x['in_support'] and x['renders_bp'] and x['renders_exact']
                        and x['label_' + ('bp' if sem == 'gen' else sem)] == o for x in w)
                    if sem == 'exact':
                        bset = c1_own if rd == 'own' else c1_box
                        if vs_key != (iid in bset):
                            disagree[f'{rd}|{k}'].append(iid)
            else:
                e = c['per']
                tal[f'{rd}|{k}']['n'] += 1
                tal[f'{rd}|{k}']['wald_identity_holds_bp_1e-12'] += all(abs(x['wald_of_bp_shown_minus_key']) < 1e-12 for x in e)
                tal[f'{rd}|{k}']['released_renders_exact'] += all(x['released_renders_exact'] for x in e)
                bw = [x[f'builder_witnesses_{rd}'] for x in e]
                has_o = all(o in x for x in bw)
                tal[f'{rd}|{k}']['builder_other_witness_present'] += has_o
                if has_o:
                    ws = [x[o] for x in bw]
                    tal[f'{rd}|{k}']['builder_other_witness_ok_exact_reading'] += all(
                        w['in_support'] and w['renders_exact'] and w['label_exact'] == o for w in ws)
                    tal[f'{rd}|{k}']['builder_other_witness_renders_prompt_under_bp'] += all(w['renders_bp'] for w in ws)
                    tal[f'{rd}|{k}']['builder_other_witness_ok_gen_reading'] += all(
                        w['in_support'] and w['renders_bp'] and w['label_bp'] == o for w in ws)
                if rd == 'box':
                    gr = [x['gen_reading'] for x in e]
                    reach_o = all(o in g['reachable_box'] for g in gr)
                    tal['gen|' + k]['other_label_within_rounding_box'] += reach_o
                    tal['gen|' + k]['other_label_witness_verified'] += all(
                        g.get(f'witness_{o}', {}).get('renders_bp') and g[f'witness_{o}']['renders_exact']
                        and g[f'witness_{o}']['label_bp'] == o for g in gr)
    tal_n = collections.Counter(f"{c['qt']}|{c['graph']}" for c in c1.values())
    R['c1_n_by_type'] = dict(tal_n)
    R['c1_detail'] = c1
    R['c1_tallies'] = {k: dict(v) for k, v in sorted(tal.items())}
    R['c1_disagreements_with_builder'] = {k: v for k, v in disagree.items()}
    # sample-40 verdicts
    s40 = []
    for iid in sample40:
        c = c1[iid]
        o = other(c['label'])
        e = c['per'][0]
        if c['qt'] == 'ett':
            v = {'exact_reading': o in e['own']['reachable'], 'gen_reading': o in e['own']['reachable'],
                 'witness_verified': bool(e['own'].get('witness', {}).get('in_support')) and e['own']['witness']['renders_bp']
                 and e['own']['witness']['label_bp'] == o and e['own']['witness']['label_exact'] == o,
                 'range': e['own']['range']}
        elif c['qt'] in ('nde', 'nie'):
            v = {sem: (o in e['own'][sem].get('reachable', [])) for sem in ('gen', 'exact', 'textbook')}
            v['exact_released_label_differs_from_key'] = e['own']['exact']['released_label'] != c['label']
            v['exact_both_labels'] = 'yes' in e['own']['exact'].get('reachable', []) and 'no' in e['own']['exact'].get('reachable', [])
            v['ranges'] = {sem: e['own'][sem].get('range') for sem in ('gen', 'exact', 'textbook')}
        else:
            w = e['builder_witnesses_own'].get(o, {})
            v = {'exact_reading_builder_witness_ok': bool(w) and w['in_support'] and w['renders_exact'] and w['label_exact'] == o,
                 'gen_reading_builder_witness_renders_prompt': bool(w) and w['renders_bp'],
                 'gen_reading_other_label_within_rounding': o in e['gen_reading']['reachable_box'],
                 'wald_identity_err': e['wald_of_bp_shown_minus_key']}
        s40.append({'item_id': iid, 'type': f"{c['qt']}|{c['graph']}", 'label': c['label'], **v})
    R['c1_sample40_verdicts'] = s40

    # ------------------------------------------------------------------ C2 flips (all 38 + 30-sample)
    flips = sorted(B['c2_label_flip_item_ids'])
    s30 = strat_sample(flips, lambda i: items[i]['graph'], 30, rng)
    R['c2_sample30'] = s30
    c2 = []
    outside = set(B['c2_key_label_outside_prompt_box_item_ids'])
    for iid in flips:
        r = items[iid]
        d = r['keep'][0]
        st = meta[d['model_id']]['structure']
        e = {'item_id': iid, 'type': f"{r['qt']}|{r['graph']}", 'label': r['label'], 'in_sample30': iid in s30,
             'n_candidates': len(r['keep']), 'stored_minus_our_bp': d.get('stored_value', d['bp_value']) - d['bp_value'],
             'bp_value': d['bp_value'], 'exact_value': d['exact_value'],
             'exact_label': d['exact_label'], 'flip_confirmed': all(x['exact_label'] != r['label'] for x in r['keep'])}
        thr = V.boundary(r['qt'])
        e['clear'] = (d['bp_value'] - thr) * (d['exact_value'] - thr) < 0 and min(abs(d['bp_value'] - thr), abs(d['exact_value'] - thr)) >= 0.005
        e['sign_level'] = (d['bp_value'] - thr) * (d['exact_value'] - thr) < 0
        e['released_renders_exact'] = d['model_id'] in r['exact_render_match']
        if r['qt'] in ('nde', 'nie') and st == K.AH:
            e['box'] = 'not identified (C1 type)'
        else:
            br = K.box_range(r['qt'], st, r['numbers'])
            e['box_range'] = br
            e['labels_in_box'] = K.labels_reachable(r['qt'], r['polarity'], *br) if br else None
            e['key_label_outside_box'] = br is not None and r['label'] not in e['labels_in_box']
            e['builder_says_outside_box'] = iid in outside
        c2.append(e)
    R['c2'] = c2
    R['c2_counts'] = {
        'n': len(c2), 'confirmed': sum(e['flip_confirmed'] for e in c2),
        'clear': sum(e['clear'] for e in c2), 'sign_level': sum(e['sign_level'] for e in c2),
        'key_outside_box_ours': sorted(e['item_id'] for e in c2 if e.get('key_label_outside_box')),
        'key_outside_box_builder': sorted(outside),
    }
    print('C2 done', f'{time.time() - t0:.0f}s', flush=True)

    # ------------------------------------------------------------------ C3 ties (sample 20)
    cert = sorted(B['c3_certified_item_ids'])
    s20 = strat_sample(cert, lambda i: items[i]['qt'], 20, rng)
    c3 = []
    for iid in s20:
        r = items[iid]
        d = r['keep'][0]
        mm = meta[d['model_id']]
        st = mm['structure']
        br = K.box_range(r['qt'], st, r['numbers'])
        e = {'item_id': iid, 'type': f"{r['qt']}|{r['graph']}", 'label': r['label'], 'numbers': r['numbers'],
             'box_range': br, 'labels_in_box': K.labels_reachable(r['qt'], r['polarity'], *br) if br else None,
             'released_renders_exact': d['model_id'] in r['exact_render_match']}
        ws = wfiles('C3', iid, 'own-spec')
        e['builder_witnesses'] = {lab: K.check_model(w['witness_params'], mm, r['qt'], r['numbers'], r['polarity'], 'own')
                                  for lab, w in ws.items()}
        ok = {}
        for lab in ('yes', 'no'):
            w = e['builder_witnesses'].get(lab)
            ok[lab] = {'exact_reading': bool(w) and w['in_support'] and w['renders_exact'] and w['label_exact'] == lab,
                       'gen_reading': bool(w) and w['in_support'] and w['renders_bp'] and w['label_bp'] == lab}
        e['verdict'] = ok
        e['tie_confirmed_exact_reading'] = ok['yes']['exact_reading'] and ok['no']['exact_reading']
        e['tie_confirmed_gen_reading'] = ok['yes']['gen_reading'] and ok['no']['gen_reading']
        c3.append(e)
    R['c3_sample20'] = c3
    print('C3 done', f'{time.time() - t0:.0f}s', flush=True)

    # ------------------------------------------------------------------ literal contradictions (sample 10)
    lit = sorted(B['c3_literal_contradiction_item_ids'])
    s10 = sorted(rng.choice(lit, 10, replace=False).tolist())
    L = []
    for iid in s10:
        r = items[iid]
        st = meta[r['keep'][0]['model_id']]['structure']
        v = K.formula(r['qt'], st, [k / 100 for k in r['numbers']])
        lab = V.answer(r['qt'], v, r['polarity']) if v is not None else None
        L.append({'item_id': iid, 'type': f"{r['qt']}|{r['graph']}", 'numbers': r['numbers'], 'label': r['label'],
                  'literal_value': v, 'literal_label': lab, 'printed_value': r['printed_value'],
                  'contradiction_confirmed': lab is not None and lab != r['label'],
                  'via_unknown': lab == 'unknown'})
    R['literal_sample10'] = L

    # ------------------------------------------------------------------ controls (15 unflagged)
    flagged = set(c1_own) | set(c1_box) | set(flips) | set(cert) | set(lit)
    for iid, br in bitems.items():
        for p in br.get('per_model', []):
            if p.get('c3', {}).get('both_labels_in_box'):
                flagged.add(iid)
    pool = sorted(i for i, r in items.items() if i not in flagged and r['status'] == 'unique')
    s15 = sorted(rng.choice(pool, 15, replace=False).tolist())
    C = []
    for iid in s15:
        r = items[iid]
        d = r['keep'][0]
        mm = meta[d['model_id']]
        st = mm['structure']
        e = {'item_id': iid, 'type': f"{r['qt']}|{r['graph']}", 'label': r['label'],
             'bp_label_ok': d['bp_label'] == r['label'], 'exact_label_ok': d['exact_label'] == r['label']}
        key = (r['qt'], r['graph'])
        if key == ('ett', 'confounding'):
            x = K.ett_conf(mm, r, 'box')
            e['only_key_label_reachable'] = x['reachable'] == [r['label']]
        elif key in (('nde', 'arrowhead'), ('nie', 'arrowhead')):
            x = K.arrowhead(mm, r, 'box')
            e['only_key_label_reachable'] = {s: x[s].get('reachable') == [r['label']] for s in x}
        elif key == ('ate', 'IV'):
            x = K.iv_gen_reading(mm, r)
            e['only_key_label_reachable_gen'] = x['reachable_box'] == [r['label']]
        else:
            br = K.box_range(r['qt'], st, r['numbers'])
            labs = K.labels_reachable(r['qt'], r['polarity'], *br) if br else None
            lit_v = K.formula(r['qt'], st, [k / 100 for k in r['numbers']])
            e['labels_in_box'] = labs
            e['only_key_label_reachable'] = labs == [r['label']]
            e['literal_label_ok'] = V.answer(r['qt'], lit_v, r['polarity']) == r['label']
        C.append(e)
    R['controls15'] = C

    with open(os.path.join(OUT, 'checks.json'), 'w', encoding='utf-8') as f:
        json.dump(R, f, indent=1, default=float)
    compact = {k: R[k] for k in ('identification', 'c1_n_by_type', 'c1_tallies', 'c1_disagreements_with_builder',
                                 'c1_sample40', 'c1_sample40_verdicts', 'c2_sample30', 'c2_counts', 'c2',
                                 'c3_sample20', 'literal_sample10', 'controls15')}
    with open(os.path.join(HERE, 'verify-summary.json'), 'w', encoding='utf-8') as f:
        json.dump(compact, f, indent=1, default=float)
    print('done', f'{time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
