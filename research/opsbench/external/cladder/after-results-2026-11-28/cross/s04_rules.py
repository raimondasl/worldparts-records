"""Step 4: apply CLadder's 0.005 rule to the audit's own R ranges, and decompose the rounding differences.

- the audit's verdict under its own rule is recomputed from its ranges (check of our reading of its code);
- the same ranges under CLadder's rule (exact.answer) give what the audit would say with CLadder's rule;
- then the gap to our 340 is split by reason.
Also: correlation range differences vs the box constraint, exp_away scale, ETT confounding E ranges from the printed
numbers, and the arrowhead ETT key error. Read-only; writes s04_out.json.
"""
import collections
import ctypes
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
try:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
except Exception:
    pass
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, 'C:/Users/raimo/world-model/_work/cladder-checks/checker')
import exact as E  # noqa: E402
import common as C  # noqa: E402

A = {int(r['id']): r for r in C.audit_rows()}
D = C.dev_records()
k1, k2, k3 = C.lists()
S = C.summary()
NI, _ = C.not_identified()
CX = set(S['c3_certified_item_ids_by_reading']['exact'])
CG = set(S['c3_certified_item_ids_by_reading']['gen'])
F = C.fnum
NUM = ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation', 'exp_away')


def cnt(it):
    return dict(sorted(collections.Counter(it).items()))


def thr(qt):
    return 0.5 if qt == 'marginal' else 0.0


def sign_rule(qt, pol, v):
    s = 1 if pol else -1
    if qt == 'ett':
        s = -s
    t = thr(qt)
    return 'yes' if (v > t if s > 0 else v < t) else 'no'


def probe_points(lo, hi):
    c = E.CUT
    cand = [lo, hi, 0.0, 0.5, c, -c, c - 1e-9, -c + 1e-9, 1e-9, -1e-9, 0.5 + 1e-9, 0.5 - 1e-9, (lo + hi) / 2]
    return sorted({min(max(x, lo), hi) for x in cand})


def answers(rule, qt, pol, lo, hi):
    out = set()
    for v in probe_points(lo, hi):
        a = E.answer(qt, v, pol) if rule == 'cladder' else sign_rule(qt, pol, v)
        out.add('no' if a == 'unknown' else a)  # CLadder's code answers 'no' when the value is exactly zero for these
    return out


out = {}
# 1. our reading of the audit's band rule: band iff the closed range contains the line (solver._core)
chk = collections.Counter()
rows = []
for i, a in A.items():
    qt = a['query_type']
    if qt not in NUM or a['R_low'] == '':
        continue
    if qt == 'ett' and a['graph_id'] == 'confounding':
        continue  # missing-weight rows, handled in (a)
    lo, hi = F(a['R_low']), F(a['R_high'])
    pol = D[i]['polarity']
    band_audit = a['reason'] == 'rounding band'
    band_rebuilt = lo <= thr(qt) <= hi
    chk[(band_audit, band_rebuilt)] += 1
    s_ans = answers('sign', qt, pol, lo, hi)
    c_ans = answers('cladder', qt, pol, lo, hi)
    key = a['label']

    def verdict(ans):
        return 'undecidable' if len(ans) == 2 else ('agree' if key in ans else 'contradict')
    rows.append({'id': i, 'qt': qt, 'graph': a['graph_id'], 'audit_R': a['reading_R'], 'band': band_audit,
                 'touches_line_only': band_audit and len(s_ans) == 1,
                 'sign_rule_verdict': verdict(s_ans), 'cladder_rule_verdict': verdict(c_ans),
                 'in340': i in k3, 'k1': i in k1, 'k2': i in k2})
out['band_rule_check'] = {f'audit_band={k[0]} closed_range_contains_line={k[1]}': v for k, v in chk.items()}
out['n_rows_with_R_range_excl_ett_conf'] = len(rows)
out['audit_R_vs_sign_rule_verdict'] = cnt(f"{r['audit_R']}|{r['sign_rule_verdict']}" for r in rows)
out['band_touching_line_only'] = sum(r['touches_line_only'] for r in rows)
out['band_touching_line_only_by_type'] = cnt(r['qt'] for r in rows if r['touches_line_only'])
out['audit_R_vs_cladder_rule_verdict'] = cnt(f"{r['audit_R']}|{r['cladder_rule_verdict']}" for r in rows)
# all 26 R-contradictions under CLadder's rule (ETT confounding has none)
rc = [r for r in rows if r['audit_R'] == 'contradict']
out['R_contradict_under_cladder_rule'] = {
    'n': len(rc), 'by': cnt(f"{r['qt']}|{r['graph']}|{r['cladder_rule_verdict']}" for r in rc),
    'ids': {v: sorted(r['id'] for r in rc if r['cladder_rule_verdict'] == v) for v in ('agree', 'undecidable', 'contradict')}}
# 2. undecidable under CLadder's rule on the audit's ranges, vs our 340
und_cl = {r['id'] for r in rows if r['cladder_rule_verdict'] == 'undecidable'}
band = {r['id'] for r in rows if r['band']}
o340 = set(k3)
out['cladder_rule_undecidable_n'] = len(und_cl)
out['cladder_rule_undecidable_by_type'] = cnt(A[i]['query_type'] for i in und_cl)
out['band_and_cladder_und'] = len(band & und_cl)
out['band_not_cladder_und'] = len(band - und_cl)
out['cladder_und_not_band'] = len(und_cl - band)
out['cladder_und_not_band_by_audit_R'] = cnt(A[i]['reading_R'] for i in und_cl - band)
out['340_in_cladder_und'] = len(o340 & und_cl)
out['340_not_in_cladder_und'] = sorted(o340 - und_cl)


def why(i):
    a = A[i]
    qt, g = a['query_type'], a['graph_id']
    p = D[i]['per_model']
    tag = []
    if i in k1: tag.append('k1')
    if i in k2: tag.append('k2')
    t = ' [' + ','.join(tag) + ']' if tag else ''
    if qt in ('nde', 'nie') and g == 'arrowhead':
        return 'arrowhead NDE/NIE (audit range is of the worked-solution formula)' + t
    if (qt, g) == ('ate', 'IV'):
        return 'ATE on IV: no formula under the exact reading' + t
    if qt == 'marginal' and g not in ('chain', 'fork', 'collision'):
        return 'marginal, graph with loops: no formula under CLadder computation' + t
    if i in CX and i in CG:
        return 'certified under both readings (should be in 340)' + t
    if i in CX and i not in CG:
        return 'certified exact only' + t
    if i in CG and i not in CX:
        return 'certified CLadder-computation only' + t
    c = [q.get('c3') for q in p]
    if any(x is None for x in c):
        return 'no rounding check' + t
    if not all(x['both_labels_in_box'] for x in c):
        return 'our box: one answer' + t
    wy = all(x.get('witness_yes') for x in c)
    wn = all(x.get('witness_no') for x in c)
    return f'no pair within the generator ranges (witness yes {wy}, no {wn})' + t


out['cladder_und_not_in_340_why'] = cnt(why(i) for i in und_cl - o340)
out['cladder_und_not_in_340_why_by_type'] = cnt(A[i]['query_type'] + ' | ' + why(i) for i in und_cl - o340)
out['band_not_in_340_why'] = cnt(('also under CLadder rule: ' if i in und_cl else 'sign rule only: ') + why(i) for i in band - o340)
# which side of the generator range fails (correlation and exp_away)
gr = [i for i in und_cl - o340 if why(i).startswith('no pair')]
out['no_pair_detail'] = cnt(A[i]['query_type'] + '|' + why(i) for i in gr)

# 3. correlation: range differences and the box constraint P(Y=1,X=x) <= P(X=x)
corr = []
for i, a in A.items():
    if a['query_type'] != 'correlation' or a['R_low'] == '':
        continue
    p = D[i]['per_model']
    if len(p) != 1 or 'c3' not in p[0]:
        continue
    px, j0, j1 = D[i]['numbers']  # P(X=1), P(Y=1,X=0), P(Y=1,X=1) in percent
    binding = (j1 + 0.5 > px - 0.5) or (j0 + 0.5 > (100 - px) - 0.5)
    c = p[0]['c3']['box_range']
    d = max(abs(F(a['R_low']) - c[0]), abs(F(a['R_high']) - c[1]))
    wider = F(a['R_low']) < c[0] - 5e-7 or F(a['R_high']) > c[1] + 5e-7
    corr.append((i, binding, d, wider))
out['correlation'] = {
    'n': len(corr), 'n_binding': sum(b for _, b, _, _ in corr),
    'n_d_over_5e-7': sum(d > 5e-7 for _, _, d, _ in corr),
    'n_d_over_5e-7_and_binding': sum(d > 5e-7 and b for _, b, d, _ in corr),
    'n_d_over_5e-7_and_audit_wider': sum(d > 5e-7 and w for _, _, d, w in corr),
    'max_d_not_binding': max((d for _, b, d, _ in corr if not b), default=None),
    'max_d_binding': max((d for _, b, d, _ in corr if b), default=None),
    'n_binding_d_le_5e-7': sum(b and d <= 5e-7 for _, b, d, _ in corr),
    'n_audit_range_outside_minus1_1': sum(1 for i, *_ in corr if F(A[i]['R_low']) < -1 or F(A[i]['R_high']) > 1)}
# does the wider range change any audit verdict? compare sign-rule verdicts on both ranges
chg = []
for i, b, d, w in corr:
    if d <= 5e-7:
        continue
    a = A[i]
    pol = D[i]['polarity']
    c = D[i]['per_model'][0]['c3']['box_range']
    va = answers('sign', 'correlation', pol, F(a['R_low']), F(a['R_high']))
    vo = answers('sign', 'correlation', pol, c[0], c[1])
    band_o = c[0] <= 0 <= c[1]
    if va != vo or (a['reason'] == 'rounding band') != band_o:
        chg.append(i)
out['correlation']['verdict_changes_if_audit_used_our_range'] = chg

# 4. shared questions: range differences by type, excluding the binding correlation cases
sh = sorted(set(k3) & band)
dd = collections.defaultdict(list)
for i in sh:
    a = A[i]
    lo, hi = F(a['R_low']), F(a['R_high'])
    d = max(abs(lo - float(k3[i]['range_exact_lo'])), abs(hi - float(k3[i]['range_exact_hi'])))
    qt = a['query_type']
    if qt == 'correlation':
        px, j0, j1 = D[i]['numbers']
        if (j1 + 0.5 > px - 0.5) or (j0 + 0.5 > (100 - px) - 0.5):
            qt = 'correlation (box constraint binds)'
    dd[qt].append(d)
out['shared'] = {'n': len(sh), 'by_type': {t: {'n': len(v), 'max_abs_diff': max(v)} for t, v in sorted(dd.items())}}
out['shared']['max_excluding_binding_correlation_and_exp_away'] = max(
    d for t, v in dd.items() if t not in ('correlation (box constraint binds)', 'exp_away') for d in v)

# 5. exp_away: audit value = (1 - P(X=1)) * our sign formula?
ea = []
for i, a in A.items():
    if a['query_type'] != 'exp_away' or a['E_low'] == '':
        continue
    p = D[i]['per_model'][0]
    lv = p.get('c3', {}).get('literal_value')
    if lv is None:
        continue
    px = D[i]['numbers'][0] / 100
    ea.append(abs(F(a['E_low']) - (1 - px) * lv))
out['exp_away_E_vs_(1-PX)*our_literal'] = {'n': len(ea), 'max_abs_diff': max(ea)}

# 6. ETT confounding: audit E range = the two printed stratum differences?
ee = []
for i, a in A.items():
    if a['query_type'] != 'ett' or a['graph_id'] != 'confounding':
        continue
    n = D[i]['numbers']  # P(Y|V1=0,X=0), P(Y|V1=0,X=1), P(Y|V1=1,X=0), P(Y|V1=1,X=1), P(V1)
    dv = [(n[1] - n[0]) / 100, (n[3] - n[2]) / 100]
    ee.append(max(abs(F(a['E_low']) - min(dv)), abs(F(a['E_high']) - max(dv))))
    if a['R_low'] != '':
        ee.append(max(abs(F(a['R_low']) - (min(dv) - 0.01)), abs(F(a['R_high']) - (max(dv) + 0.01))))
out['ett_confounding_ranges_from_printed'] = {'n_checks': len(ee), 'max_abs_diff': max(ee)}

# 7. the arrowhead ETT key error: do the printed numbers come from CLadder's code?
ett_k1 = [i for i in k1 if k1[i]['query_type'] == 'ett']
out['k1_ett'] = {i: {'graph': k1[i]['graph_id'], 'stored': k1[i]['stored_value'], 'exact': k1[i]['exact_value'],
                     'stored_answer': k1[i]['stored_answer'], 'exact_answer': k1[i]['exact_answer'],
                     'audit': [A[i]['reading_E'], A[i]['reading_R'], A[i]['E_low'], A[i]['R_low'], A[i]['R_high']],
                     'dev_render': D[i]['mapping'], 'literal': D[i]['per_model'][0].get('c3', {}).get('literal_value'),
                     'gen_c3': D[i]['per_model'][0].get('gen', {}).get('c3', {}).get('literal_value')} for i in ett_k1}

# 8. the 16 ATE-on-IV band tasks: certified under CLadder's computation?
iv = [i for i in band if A[i]['query_type'] == 'ate' and A[i]['graph_id'] == 'IV']
out['ate_iv_band'] = {'n': len(iv), 'gen_certified': sorted(set(iv) & CG), 'in340': sorted(set(iv) & o340),
                      'gen_c3_both_labels': sum(1 for i in iv if D[i]['per_model'][0].get('gen', {}).get('c3', {}).get('both_labels_in_box'))}

(HERE / 's04_out.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
print(json.dumps(out, indent=1, default=str))
