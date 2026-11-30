"""Step 2: join the audit's per-task verdicts with our main-file lists and per-question run records.
Read-only on every input; writes s02_out.json next to this script."""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

A = {int(r['id']): r for r in C.audit_rows()}
D = C.dev_records()
M = C.main_rows()
k1, k2, k3 = C.lists()
S = C.summary()
NI, DR = C.not_identified()
CX = set(S['c3_certified_item_ids_by_reading']['exact'])
CG = set(S['c3_certified_item_ids_by_reading']['gen'])
IMP = set(S['c2_key_label_outside_prompt_box_item_ids'])
F = C.fnum
out = {}


def cnt(it):
    return dict(sorted(collections.Counter(it).items()))


def av(i):
    a = A[i]
    return {'E': a['reading_E'], 'R': a['reading_R'], 'reason': a['reason'],
            'E_range': [F(a['E_low']), F(a['E_high'])], 'R_range': [F(a['R_low']), F(a['R_high'])]}


def ours(i):
    d = D[i]
    p = d['per_model']
    tags = []
    if i in k1: tags.append('k1')
    if i in k2: tags.append('k2')
    if i in k3: tags.append('k3')
    if i in CX: tags.append('c3_cert_exact')
    if i in CG: tags.append('c3_cert_gen')
    if i in NI: tags.append('direction_not_recovered')
    o = {'tags': tags, 'graph': d['graph_id'], 'qt': d['query_type'], 'story': d['story_id'], 'key': d['label'],
         'polarity': d['polarity'], 'n_models': len(p)}
    if p:
        q = p[0]
        o.update({'stored': q['key_value'], 'exact': q['exact_value'], 'gen': q['gen_value'],
                  'textbook': q.get('textbook_value'), 'label_exact': q['label_from_exact'],
                  'label_exact_sign_rule': q['label_from_exact_by_cut']['0.0'],
                  'label_stored_sign_rule': q['label_from_key_by_cut']['0.0']})
        if 'c3' in q:
            c = q['c3']
            o['c3'] = {k: c.get(k) for k in ('box_range', 'labels_in_box', 'both_labels_in_box', 'sign_level',
                                              'literal_value', 'literal_label', 'certified')}
        if 'c3' in q.get('gen', {}):
            c = q['gen']['c3']
            o['c3_gen'] = {k: c.get(k) for k in ('box_range', 'labels_in_box', 'both_labels_in_box', 'certified')}
        for nm, src in (('c1_own_exact', q.get('c1')), ('c1_any_exact', q.get('c1_box_reading')),
                        ('c1_own_gen', q.get('gen', {}).get('c1')),
                        ('c1_own_textbook', q.get('textbook', {}).get('c1')),
                        ('c1_any_textbook', q.get('textbook', {}).get('c1_box_reading'))):
            if src:
                o[nm] = {'range': src.get('range'), 'status': src.get('status'),
                         'witness_yes': src.get('witness_yes'), 'witness_no': src.get('witness_no')}
        if 'worked_formula' in q:
            o['worked_formula_printed'] = q['worked_formula']['on_displayed_numbers']
            o['worked_formula_label'] = q['worked_formula']['label_on_displayed_numbers']
    return o


# ---------------- (a) effect on the treated, confounding graph
ettc = sorted(i for i, a in A.items() if a['query_type'] == 'ett' and a['graph_id'] == 'confounding')
k2_ett = sorted(i for i in k2 if k2[i]['query_type'] == 'ett')
E_und = sorted(i for i in ettc if A[i]['reading_E'] == 'undecidable')
R_und_missing = sorted(i for i in ettc if A[i]['reading_R'] == 'undecidable' and A[i]['reason'] == 'missing P(V1|X=1)')
a_ = {'n_ett_confounding_audit': len(ettc),
      'verdicts_ett_confounding': cnt(A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in ettc),
      'all_E_undecidable_by_reason_type': cnt(a['reason'] + '|' + a['query_type'] + '|' + a['graph_id'] for a in A.values() if a['reading_E'] == 'undecidable'),
      'E_undecidable_ett_confounding': E_und, 'n_E_und': len(E_und),
      'R_undecidable_missing': R_und_missing, 'n_R_und_missing': len(R_und_missing),
      'our_k2_ett': k2_ett, 'n_k2_ett': len(k2_ett),
      'E_und_equals_ours': E_und == k2_ett,
      'E_und_minus_ours': sorted(set(E_und) - set(k2_ett)), 'ours_minus_E_und': sorted(set(k2_ett) - set(E_und)),
      'R_und_minus_ours': sorted(set(R_und_missing) - set(k2_ett)),
      'ours_minus_R_und': sorted(set(k2_ett) - set(R_und_missing)),
      'R_und_missing_not_E_und': sorted(set(R_und_missing) - set(E_und))}
a_['extra'] = {i: {'audit': av(i), 'ours': ours(i)} for i in a_['R_und_minus_ours']}
# audit E range (weight anywhere in [0,1]) vs our any-value range, on all 158
md = []
for i in ettc:
    o = D[i]['per_model'][0]
    r = o.get('c1_box_reading', {}).get('range')
    e = [F(A[i]['E_low']), F(A[i]['E_high'])]
    if r and e[0] is not None:
        md.append((max(abs(r[0] - e[0]), abs(r[1] - e[1])), i))
a_['E_range_vs_our_anyvalue_range'] = {'n_compared': len(md), 'max_abs_diff': max(md)[0] if md else None,
                                       'argmax': max(md)[1] if md else None}
md2 = []
for i in ettc:
    o = D[i]['per_model'][0]
    r = o.get('c1', {}).get('range')
    e = [F(A[i]['E_low']), F(A[i]['E_high'])]
    if r and e[0] is not None and D[i]['story_id'].startswith('nonsense'):
        md2.append((max(abs(r[0] - e[0]), abs(r[1] - e[1])), i))
a_['E_range_vs_our_ownspec_range_nonsense'] = {'n_compared': len(md2), 'max_abs_diff': max(md2)[0] if md2 else None}
a_['story_kind_counts'] = cnt('nonsense' if D[i]['story_id'].startswith('nonsense') else 'other' for i in ettc)
a_['R_und_missing_by_story_kind'] = cnt('nonsense' if D[i]['story_id'].startswith('nonsense') else 'other' for i in R_und_missing)
a_['E_und_by_story_kind'] = cnt('nonsense' if D[i]['story_id'].startswith('nonsense') else 'other' for i in E_und)
out['a'] = a_

# ---------------- (b) marginal contradictions under R
mRc = sorted(i for i, a in A.items() if a['query_type'] == 'marginal' and a['reading_R'] == 'contradict')
k1_marg = sorted(i for i in k1 if k1[i]['query_type'] == 'marginal')
out['b'] = {'audit_marginal_R_contradict': mRc, 'n': len(mRc), 'our_impossible_keys': sorted(IMP),
            'equal': mRc == sorted(IMP),
            'audit_verdicts_on_our_23_marginal_key_errors': cnt(A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in k1_marg),
            'n_k1_marginal': len(k1_marg),
            'audit_marginal_E_contradict_total': sum(1 for a in A.values() if a['query_type'] == 'marginal' and a['reading_E'] == 'contradict'),
            'audit_marginal_E_contradict_in_k1': sum(1 for i in k1_marg if A[i]['reading_E'] == 'contradict'),
            'audit_marginal_E_contradict_not_k1': sorted(i for i, a in A.items() if a['query_type'] == 'marginal' and a['reading_E'] == 'contradict' and i not in k1),
            'impossible_key_graphs': cnt(D[i]['graph_id'] for i in IMP)}
out['b']['E_contradict_marginal_not_k1_detail'] = {i: {'audit': av(i), 'ours': ours(i)} for i in out['b']['audit_marginal_E_contradict_not_k1']}
out['b']['k1_marginal_detail'] = {i: {'audit': av(i), 'impossible': i in IMP, 'within_rounding': k1[i]['exact_value_within_rounding']} for i in k1_marg}

# ---------------- (c) NDE / NIE
nn = sorted(i for i, a in A.items() if a['query_type'] in ('nde', 'nie'))
nn_Rc = sorted(i for i in nn if A[i]['reading_R'] == 'contradict')
nn_band = sorted(i for i in nn if A[i]['reason'] == 'rounding band')
k2_go = sorted(i for i in k2 if k2[i]['query_type'] in ('nde', 'nie'))
k1_go = sorted(i for i in k1 if k1[i]['query_type'] in ('nde', 'nie'))


def place(i):
    if i in k1 and i in k2: return 'key error and missing information'
    if i in k1: return 'key error only'
    if i in k2: return 'missing information only'
    return 'neither'


cc = {'n_nde_nie': len(nn), 'verdicts_by_type_graph': cnt(A[i]['query_type'] + '|' + A[i]['graph_id'] + '|' + A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in nn),
      'R_contradict': nn_Rc, 'n_R_contradict': len(nn_Rc), 'band': nn_band, 'n_band': len(nn_band),
      'R_contradict_by_type_graph': cnt(A[i]['query_type'] + '|' + A[i]['graph_id'] for i in nn_Rc),
      'band_by_type_graph': cnt(A[i]['query_type'] + '|' + A[i]['graph_id'] for i in nn_band),
      'R_contradict_place': cnt(A[i]['graph_id'] + '|' + place(i) for i in nn_Rc),
      'band_place': cnt(A[i]['graph_id'] + '|' + place(i) for i in nn_band),
      'R_contradict_detail': {i: {'audit': av(i), 'ours': ours(i), 'place': place(i)} for i in nn_Rc},
      'band_detail': {i: {'audit': av(i), 'ours': ours(i), 'place': place(i)} for i in nn_band},
      'our_k2_go_between_audit_verdicts': cnt(A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in k2_go),
      'our_k1_go_between_audit_verdicts': cnt(A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in k1_go),
      'n_k2_go': len(k2_go), 'n_k1_go': len(k1_go), 'n_k1_go_arrowhead': sum(1 for i in k1_go if k1[i]['graph_id'] == 'arrowhead'),
      'E_contradict_nn_place': cnt(A[i]['graph_id'] + '|' + place(i) for i in nn if A[i]['reading_E'] == 'contradict')}
# does the audit's E value equal CLadder's worked-solution formula on the printed numbers? (arrowhead)
wd = []
for i in nn:
    if A[i]['graph_id'] != 'arrowhead': continue
    q = D[i]['per_model'][0]
    w = q.get('worked_formula', {}).get('on_displayed_numbers')
    e = F(A[i]['E_low'])
    if w is not None and e is not None:
        wd.append((abs(w - e), i))
cc['arrowhead_E_vs_worked_formula'] = {'n': len(wd), 'max_abs_diff': max(wd)[0], 'argmax': max(wd)[1],
                                       'n_E_low_ne_E_high': sum(1 for i in nn if A[i]['graph_id'] == 'arrowhead' and A[i]['E_low'] != A[i]['E_high'])}
# for arrowhead NDE/NIE questions in neither list: is our key right under exact recipe, gen, textbook, with CLadder rule?
neither_arrow = [i for i in nn_Rc + nn_band if A[i]['graph_id'] == 'arrowhead' and place(i) == 'neither']
cc['neither_arrowhead'] = sorted(set(neither_arrow))
out['c'] = cc

# ---------------- (d) ETT contradictions under R
ettRc = sorted(i for i, a in A.items() if a['query_type'] == 'ett' and a['reading_R'] == 'contradict')
out['d'] = {'ids': ettRc, 'n': len(ettRc), 'detail': {i: {'audit': av(i), 'ours': ours(i), 'place': place(i)} for i in ettRc},
            'all_R_contradict_by_type': cnt(a['query_type'] for a in A.values() if a['reading_R'] == 'contradict'),
            'all_R_contradict_by_type_graph': cnt(a['query_type'] + '|' + a['graph_id'] for a in A.values() if a['reading_R'] == 'contradict')}

# ---------------- (e) rounding
band = sorted(i for i, a in A.items() if a['reason'] == 'rounding band')
dmv = sorted(i for i, a in A.items() if a['reason'] == 'denominator may vanish')
zden = sorted(i for i, a in A.items() if a['reason'] == 'zero denominator')
o340 = sorted(k3)
both = sorted(set(band) & set(o340))
ours_only = sorted(set(o340) - set(band))
aud_only = sorted(set(band) - set(o340))
e = {'n_band': len(band), 'band_by_type': cnt(A[i]['query_type'] for i in band),
     'band_E_verdicts': cnt(A[i]['reading_E'] for i in band),
     'denominator_may_vanish': {i: {'audit': av(i), 'ours': ours(i)} for i in dmv},
     'zero_denominator': zden, 'zero_denominator_type': cnt(A[i]['query_type'] + '|' + A[i]['graph_id'] for i in zden),
     'n_340': len(o340), 'n_both': len(both), 'n_ours_only': len(ours_only), 'n_audit_only': len(aud_only),
     'both_by_type': cnt(A[i]['query_type'] for i in both), 'ours_only_by_type': cnt(A[i]['query_type'] for i in ours_only),
     'audit_only_by_type': cnt(A[i]['query_type'] for i in aud_only),
     'k1_in_340': sorted(set(k1) & set(o340)), 'k2_in_340': sorted(set(k2) & set(o340)),
     'k1_in_c3_cert_exact': sorted(set(k1) & CX), 'k1_in_c3_cert_gen': sorted(set(k1) & CG),
     'zero_denominator_in_340': sorted(set(zden) & set(o340)), 'dmv_in_340': sorted(set(dmv) & set(o340))}


def range_side(lo, hi, thr):
    if lo is None: return 'no range'
    if lo - thr < 0 < hi - thr: return 'crosses'
    return 'one side'


# ours only: why does the audit not call it band?
oo = []
for i in ours_only:
    a = A[i]
    thr = 0.5 if a['query_type'] == 'marginal' else 0.0
    lo, hi = F(a['R_low']), F(a['R_high'])
    oo.append({'id': i, 'qt': a['query_type'], 'graph': a['graph_id'], 'audit_R': a['reading_R'], 'audit_E': a['reading_E'],
               'audit_reason': a['reason'], 'audit_R_side_of_line': range_side(lo, hi, thr),
               'our_cut_role': k3[i]['cut_role'], 'recovered': i not in NI,
               'R_range': [lo, hi], 'our_range': [float(k3[i]['range_exact_lo']), float(k3[i]['range_exact_hi'])]})
e['ours_only'] = oo
e['ours_only_summary'] = cnt(f"{x['our_cut_role']}|audit {x['audit_R']}|{x['audit_R_side_of_line']}" for x in oo)


def why_audit_only(i):
    a = A[i]
    d = D[i]
    qt, g = a['query_type'], a['graph_id']
    p = d['per_model']
    if not p: return 'no record'
    tags = []
    if i in k1: tags.append('in our key-error list')
    if i in k2: tags.append('in our missing-information list')
    if qt in ('nde', 'nie') and g == 'arrowhead':
        return 'arrowhead NDE/NIE: no formula in the printed numbers for us' + ('; ' + '; '.join(tags) if tags else '')
    c = [q.get('c3') for q in p]
    if any(x is None for x in c):
        return 'no rounding check for this type and graph' + ('; ' + '; '.join(tags) if tags else '')
    both_lab = all(x['both_labels_in_box'] for x in c)
    if not both_lab:
        return 'our rule: one answer only in the rounding box (0.005 rule or one side)' + ('; ' + '; '.join(tags) if tags else '')
    cx = i in CX
    cg = i in CG
    if cx and not cg:
        gc = [q.get('gen', {}).get('c3') for q in p]
        if qt == 'marginal' and g not in ('chain', 'fork', 'collision'):
            return 'CLadder computation reading: marginal on a graph with loops is not identified' + ('; ' + '; '.join(tags) if tags else '')
        if any(x is not None and not x['both_labels_in_box'] for x in gc):
            return 'CLadder computation reading: one answer only' + ('; ' + '; '.join(tags) if tags else '')
        return 'certified exact, not under CLadder computation (no witness in ranges)' + ('; ' + '; '.join(tags) if tags else '')
    if not cx:
        return 'both answers in the box, but no table within the generator ranges for both (exact)' + ('; ' + '; '.join(tags) if tags else '')
    return 'certified both readings but not in list?!' + ('; ' + '; '.join(tags) if tags else '')


ao = []
for i in aud_only:
    a = A[i]
    p = D[i]['per_model']
    c = p[0].get('c3') if p else None
    thr = 0.5 if a['query_type'] == 'marginal' else 0.0
    ao.append({'id': i, 'qt': a['query_type'], 'graph': a['graph_id'], 'audit_E': a['reading_E'], 'why': why_audit_only(i),
               'R_range': [F(a['R_low']), F(a['R_high'])], 'our_box_range': c['box_range'] if c else None,
               'our_labels_in_box': c['labels_in_box'] if c else None, 'in_k1': i in k1, 'in_k2': i in k2,
               'n_models': len(p), 'story': D[i]['story_id']})
e['audit_only'] = ao
e['audit_only_why'] = cnt(x['why'] for x in ao)
e['audit_only_why_by_type'] = cnt(x['qt'] + ' | ' + x['why'] for x in ao)

# range comparison on shared questions (both lists): audit R vs our exact box range (and gen)
diffs = []
for i in both:
    a = A[i]
    lo, hi = F(a['R_low']), F(a['R_high'])
    ex = (float(k3[i]['range_exact_lo']), float(k3[i]['range_exact_hi']))
    ge = (float(k3[i]['range_gen_lo']), float(k3[i]['range_gen_hi']))
    diffs.append({'id': i, 'qt': a['query_type'], 'd_exact': max(abs(lo - ex[0]), abs(hi - ex[1])),
                  'd_gen': max(abs(lo - ge[0]), abs(hi - ge[1]))})
e['shared_range_diff'] = {
    'n': len(diffs), 'max_d_exact': max(x['d_exact'] for x in diffs), 'argmax_exact': max(diffs, key=lambda x: x['d_exact'])['id'],
    'max_d_gen': max(x['d_gen'] for x in diffs),
    'by_type_max_exact': {t: max(x['d_exact'] for x in diffs if x['qt'] == t) for t in sorted({x['qt'] for x in diffs})},
    'n_over_5e-7_exact': sum(1 for x in diffs if x['d_exact'] > 5e-7),
    'n_over_1e-6_exact': sum(1 for x in diffs if x['d_exact'] > 1e-6),
    'top5_exact': sorted(diffs, key=lambda x: -x['d_exact'])[:5]}
# range comparison on every question where both have a range for the same quantity (exact reading, one candidate model)
allc = []
for i, a in A.items():
    if a['R_low'] == '': continue
    p = D[i]['per_model']
    if len(p) != 1 or 'c3' not in p[0]: continue
    c = p[0]['c3']
    if c['box_range'][0] is None: continue
    lo, hi = F(a['R_low']), F(a['R_high'])
    allc.append({'id': i, 'qt': a['query_type'], 'graph': a['graph_id'],
                 'd': max(abs(lo - c['box_range'][0]), abs(hi - c['box_range'][1]))})
by = collections.defaultdict(list)
for x in allc:
    by[x['qt']].append(x)
e['all_range_diff_by_type'] = {t: {'n': len(v), 'max': max(y['d'] for y in v), 'argmax': max(v, key=lambda y: y['d'])['id'],
                                   'n_over_5e-7': sum(1 for y in v if y['d'] > 5e-7),
                                   'n_over_1e-4': sum(1 for y in v if y['d'] > 1e-4)}
                               for t, v in sorted(by.items())}
e['all_range_diff_by_type_excl_expaway'] = {
    'n': sum(len(v) for t, v in by.items() if t != 'exp_away'),
    'max': max(y['d'] for t, v in by.items() if t != 'exp_away' for y in v)}
# recovered-direction 274
e['recovered_274'] = len([i for i in o340 if i not in NI])
e['recovered_274_in_band'] = len([i for i in both if i not in NI])
out['e'] = e

# ---------------- (f) how the audit rates our 66 and 38
f = {}
k2rec = [i for i in k2 if i not in NI]
f['n_k2'] = len(k2); f['n_k2_recovered'] = len(k2rec)
f['k2_by_type_verdict'] = cnt(k2[i]['query_type'] + '|' + A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in k2)
f['k2_recovered_by_type_verdict'] = cnt(k2[i]['query_type'] + '|' + A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in k2rec)
f['k2_recovered_R'] = cnt(A[i]['reading_R'] for i in k2rec)
f['k2_recovered_E'] = cnt(A[i]['reading_E'] for i in k2rec)
f['k2_not_recovered'] = sorted(set(k2) & NI)
f['k2_R_contradict'] = sorted(i for i in k2 if A[i]['reading_R'] == 'contradict')
f['k2_E_contradict'] = sorted(i for i in k2 if A[i]['reading_E'] == 'contradict')
k1rec = [i for i in k1 if i not in NI]
f['n_k1'] = len(k1); f['n_k1_recovered'] = len(k1rec); f['k1_not_recovered'] = sorted(set(k1) & NI)
f['k1_by_type_verdict'] = cnt(k1[i]['query_type'] + '|' + k1[i]['graph_id'] + '|' + A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in k1)
f['k1_R'] = cnt(A[i]['reading_R'] for i in k1)
f['k1_E'] = cnt(A[i]['reading_E'] for i in k1)
f['k1_by_flag'] = {
    'impossible_key(9)': cnt(A[i]['reading_R'] for i in k1 if k1[i]['impossible_key'] == 'yes'),
    'within_rounding(14)': cnt(A[i]['reading_E'] + '|' + A[i]['reading_R'] for i in k1 if k1[i]['exact_value_within_rounding'] == 'yes'),
    'n/a_arrowhead_go_between(14)': cnt(A[i]['reading_E'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in k1 if k1[i]['impossible_key'] == 'n/a'),
    'cut_only(8)': cnt(A[i]['reading_E'] + '|' + A[i]['reading_R'] for i in k1 if k1[i]['cut_only'] == 'yes'),
    'other': cnt(A[i]['reading_E'] + '|' + A[i]['reading_R'] for i in k1 if k1[i]['impossible_key'] == 'no' and k1[i]['exact_value_within_rounding'] == 'no')}
f['k1_rows'] = {i: {'qt': k1[i]['query_type'], 'graph': k1[i]['graph_id'], 'imp': k1[i]['impossible_key'],
                    'within': k1[i]['exact_value_within_rounding'], 'cut_only': k1[i]['cut_only'], 'k2': k1[i]['also_kind2'],
                    'E': A[i]['reading_E'], 'R': A[i]['reading_R'], 'reason': A[i]['reason'], 'recovered': i not in NI}
                for i in sorted(k1)}
f['k2_rows'] = {i: {'qt': k2[i]['query_type'], 'k1': k2[i]['also_kind1'], 'E': A[i]['reading_E'], 'R': A[i]['reading_R'],
                    'reason': A[i]['reason'], 'recovered': i not in NI,
                    'E_range': [F(A[i]['E_low']), F(A[i]['E_high'])], 'R_range': [F(A[i]['R_low']), F(A[i]['R_high'])]}
                for i in sorted(k2)}
out['f'] = f

(C.OUT / 's02_out.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
small = {
    'a': {k: v for k, v in a_.items() if k not in ('extra',)},
    'b': {k: v for k, v in out['b'].items() if k not in ('E_contradict_marginal_not_k1_detail', 'k1_marginal_detail')},
    'c': {k: v for k, v in cc.items() if k not in ('R_contradict_detail', 'band_detail')},
    'd': {k: v for k, v in out['d'].items() if k != 'detail'},
    'e': {k: v for k, v in e.items() if k not in ('ours_only', 'audit_only', 'denominator_may_vanish')},
    'f': {k: v for k, v in f.items() if k not in ('k1_rows', 'k2_rows')}}
print(json.dumps(small, indent=1, default=str))
