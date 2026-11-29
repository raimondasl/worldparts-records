"""Step 5: id lists per group for the report tables (read-only; uses s02/s04 outputs and the inputs)."""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

A = {int(r['id']): r for r in C.audit_rows()}
D = C.dev_records()
k1, k2, k3 = C.lists()
NI, _ = C.not_identified()
S4 = json.loads((C.OUT / 's04_out.json').read_text(encoding='utf-8'))
F = C.fnum
out = {}


def cnt(it):
    return dict(sorted(collections.Counter(it).items()))


def place(i):
    if i in k1 and i in k2: return 'k1+k2'
    if i in k1: return 'k1'
    if i in k2: return 'k2'
    if i in k3: return 'k3'
    return 'none'


# (c) NDE/NIE band tasks
nn_band = sorted(i for i, a in A.items() if a['query_type'] in ('nde', 'nie') and a['reason'] == 'rounding band')
g = collections.defaultdict(list)
for i in nn_band:
    a = A[i]
    arrow = a['graph_id'] == 'arrowhead'
    g[('arrowhead' if arrow else 'other graph') + '|' + place(i)].append(i)
out['c_band_groups'] = {k: v for k, v in sorted(g.items())}


def c1flags(i):
    p = D[i]['per_model'][0]
    def both(x):
        return bool(x and x.get('witness_yes') and x.get('witness_no'))
    return {'key_right_exact_recipe': p['label_from_exact'] == D[i]['label'],
            'pair_recipe_exact_own': both(p.get('c1')),
            'pair_recipe_gen_own': both(p.get('gen', {}).get('c1')),
            'pair_textbook_own': both(p.get('textbook', {}).get('c1')),
            'recovered': i not in NI}


arrow_none = out['c_band_groups'].get('arrowhead|none', [])
out['c_band_arrowhead_none_flags'] = {i: c1flags(i) for i in arrow_none}
out['c_band_arrowhead_none_summary'] = cnt(','.join(sorted(k for k, v in c1flags(i).items() if v)) for i in arrow_none)
out['c_band_arrowhead_none_key_right'] = sum(c1flags(i)['key_right_exact_recipe'] for i in arrow_none)
out['c_band_arrowhead_none_pair_any_reading'] = sum(
    c1flags(i)['pair_recipe_exact_own'] or c1flags(i)['pair_recipe_gen_own'] or c1flags(i)['pair_textbook_own'] for i in arrow_none)
# under CLadder's rule on the audit's range, which band NDE/NIE stay undecidable?
und_ids = set()
for i in nn_band:
    pass

# all arrowhead NDE/NIE audit verdicts vs our lists
arr = [i for i, a in A.items() if a['query_type'] in ('nde', 'nie') and a['graph_id'] == 'arrowhead']
out['arrowhead_nn_n'] = len(arr)
out['arrowhead_nn_by_place_and_R'] = cnt(place(i) + '|' + A[i]['reading_R'] for i in arr)
out['arrowhead_nn_key_right_by_R'] = cnt(A[i]['reading_R'] + '|key right exact=' + str(D[i]['per_model'][0]['label_from_exact'] == D[i]['label']) for i in arr)

# (f) per-id verdicts for our 66 and 38
out['k2_go_ids_by_R'] = {v: sorted(i for i in k2 if k2[i]['query_type'] != 'ett' and A[i]['reading_R'] == v) for v in ('agree', 'undecidable', 'contradict')}
out['k2_go_recovered_ids_by_R'] = {v: sorted(i for i in k2 if k2[i]['query_type'] != 'ett' and i not in NI and A[i]['reading_R'] == v) for v in ('agree', 'undecidable', 'contradict')}
out['k1_ids_by_R'] = {v: sorted(i for i in k1 if A[i]['reading_R'] == v) for v in ('agree', 'undecidable', 'contradict')}
out['k1_go_ids_by_R'] = {v: sorted(i for i in k1 if k1[i]['query_type'] in ('nde', 'nie') and A[i]['reading_R'] == v) for v in ('agree', 'undecidable', 'contradict')}
out['k1_marginal_within_rounding_ids'] = sorted(i for i in k1 if k1[i]['exact_value_within_rounding'] == 'yes')
out['k1_marginal_within_rounding_R'] = cnt(A[i]['reading_R'] + '|' + A[i]['reason'] for i in out['k1_marginal_within_rounding_ids'])
out['k1_impossible_R'] = cnt(A[i]['reading_R'] for i in k1 if k1[i]['impossible_key'] == 'yes')
# the paper's "52 of the 62 have no key error read exactly" check
out['k2_recovered_not_k1'] = sum(1 for i in k2 if i not in NI and i not in k1)

# (e) the 26 undecidable-under-CLadder-rule but not audit band
rows = []
for i, a in A.items():
    pass
cl_und_not_band = []
for i, a in A.items():
    if a['R_low'] == '' or a['reason'] == 'rounding band' or a['query_type'] not in ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation', 'exp_away'):
        continue
    if a['query_type'] == 'ett' and a['graph_id'] == 'confounding':
        continue
    lo, hi = F(a['R_low']), F(a['R_high'])
    t = 0.5 if a['query_type'] == 'marginal' else 0.0
    if a['query_type'] in ('marginal', 'exp_away'):
        continue  # no cut: same as the sign rule apart from the line itself
    # CLadder's rule reaches both answers on a range strictly one side of zero iff it spans |v| = 0.005
    if (lo > 0 and lo < 0.005 <= hi) or (hi < 0 and lo <= -0.005 < hi):
        cl_und_not_band.append(i)
out['cladder_und_not_band_n'] = len(cl_und_not_band)
out['cladder_und_not_band_place'] = cnt(place(i) + '|' + A[i]['query_type'] + '|' + A[i]['graph_id'] for i in cl_und_not_band)
out['cladder_und_not_band_not_k3'] = sorted(i for i in cl_und_not_band if i not in k3)
# 340 split by audit verdict
out['k3_by_audit_R_reason'] = cnt(A[i]['reading_R'] + '|' + A[i]['reason'] for i in k3)
out['k3_by_cut_role_and_audit'] = cnt(k3[i]['cut_role'] + '|' + A[i]['reading_R'] + '|' + A[i]['reason'] for i in k3)
out['k3_recovered_by_audit_R'] = cnt(A[i]['reading_R'] + '|' + A[i]['reason'] for i in k3 if i not in NI)
out['band_by_type_with_dmv'] = cnt(a['query_type'] for a in A.values() if a['reason'] in ('rounding band', 'denominator may vanish'))

(C.OUT / 's05_out.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
print(json.dumps(out, indent=1, default=str))
