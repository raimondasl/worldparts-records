"""Step 3: our exact engine (checker/exact.py) on the audit's 4 ETT and 13 NDE/NIE contradictions under reading R,
and on ETT question 27019 (the audit's 30th undetermined effect on the treated).

For each question: the drawn world (model_id from our 2026-10-08 run, checked to print the question's numbers), the
stored value, CLadder's recipe computed exactly and with loopy belief propagation, the textbook effect, and the answer
of each under CLadder's 0.005 rule and under the audit's sign rule (strict; a value on the line answers "no").
Arrowhead NDE/NIE: also the range of each definition over every outcome table that keeps the nine printed quantities at
the drawn world's exact values, with any values and within the story's own ranges (linear programmes, as in
stage3/related/task_2318.py). Read-only; prints JSON and writes s03_out.json next to this script.
"""
import csv
import ctypes
import itertools
import json
import os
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
import numpy as np  # noqa: E402
from scipy.optimize import linprog  # noqa: E402
import exact as E  # noqa: E402
import common as C  # noqa: E402

META = 'D:/worldparts-data/external/cladder-repo/data/cladder-v1-meta-models.json'
ETT_RC = [23669, 25363, 27535, 28887]
NN_RC = [2318, 2569, 2857, 2892, 14708, 14744, 19446, 22284, 23283, 23576, 25888, 27536, 27554]
EXTRA = [27019]
ITEMS = ETT_RC + NN_RC + EXTRA

A = {int(r['id']): r for r in C.audit_rows()}
D = C.dev_records()
Mrows = C.main_rows()
meta = {mm['model_id']: mm for mm in json.load(open(META, encoding='utf-8'))}


def sign_rule(qt, pol, v):
    """The audit's decide(): strict comparison with the line; ETT reversed; a value on the line answers 'no'."""
    s = 1 if pol else -1
    if qt == 'ett':
        s = -s
    t = 0.5 if qt == 'marginal' else 0.0
    return 'yes' if (v > t if s > 0 else v < t) else 'no'


def lp_ranges(m, mm, qt, qs):
    ypa = m.parents['Y']
    cells = list(itertools.product((0, 1), repeat=len(ypa)))

    def with_y(vec):
        mm2 = m.copy()
        arr = np.zeros((2,) * len(ypa))
        for c, val in zip(cells, vec):
            arr[c] = val
        mm2.cpt['Y'] = arr
        mm2._joint = None
        return mm2

    def lin(f):
        z = np.zeros(len(cells))
        f0 = f(with_y(z))
        coef = []
        for i in range(len(cells)):
            e = z.copy(); e[i] = 1.0
            coef.append(np.asarray(f(with_y(e))) - f0)
        return np.asarray(f0), np.array(coef)

    yq = [q for q in qs if q.var == 'Y']
    target = np.array(E.render(m, yq, 'exact'))
    c0, Cm = lin(lambda w: np.array(E.render(w, yq, 'exact')))
    A_eq, b_eq = Cm.T, target - c0
    gaps = []
    spec = mm.get('spec') or {}
    if mm.get('builder') == 'difficulty' and 'Y' in spec:
        L = E._mech_gaps(ypa, spec['Y'])
        for ia, a in enumerate(cells):
            for ib, bb in enumerate(cells):
                d = L[a] - L[bb]
                if d > 1e-12:
                    gaps.append((ia, ib, d))
    out = {}
    for defn in ('generator', 'textbook'):
        f0, Fv = lin(lambda w: E.estimand(qt, w, 'exact', defn))
        for label, use_gaps in (('any values', False), ('own ranges', True)):
            A_ub = b_ub = None
            if use_gaps and gaps:
                A_ub = np.zeros((len(gaps), len(cells))); b_ub = np.zeros(len(gaps))
                for k, (ia, ib, d) in enumerate(gaps):
                    A_ub[k, ia] = -1.0; A_ub[k, ib] = 1.0; b_ub[k] = -d
            res = []
            for sgn in (1, -1):
                r = linprog(sgn * Fv, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                            bounds=[(0.0, 1.0)] * len(cells), method='highs')
                res.append(float(f0 + Fv @ r.x) if r.status == 0 else None)
            out[f'{defn} | {label}'] = {'range': res, 'n_gap_constraints': len(gaps) if use_gaps else 0}
    return out


def ranges_answers(qt, pol, lo, hi):
    """Answers reachable on [lo, hi] (closed) under CLadder's rule and under the sign rule."""
    pts = sorted({lo, hi, 0.0 if lo <= 0 <= hi else lo, E.CUT if lo <= E.CUT <= hi else lo, -E.CUT if lo <= -E.CUT <= hi else lo,
                  min(max(0.0049999, lo), hi), min(max(-0.0049999, lo), hi), min(max(1e-9, lo), hi), min(max(-1e-9, lo), hi)})
    return (sorted({E.answer(qt, v, pol) for v in pts}), sorted({sign_rule(qt, pol, v) for v in pts}))


res = {}
for i in ITEMS:
    d = D[i]
    row = Mrows[i]
    qt, graph = d['query_type'], d['graph_id']
    nums = E.printed_numbers(row['prompt'])
    pol = E.polarity(qt, row['prompt'])
    assert nums == d['numbers'] and pol == d['polarity'], i
    mid = d['mapping']['model_id']
    mm = meta[mid]
    m = E.Model.from_params(mm['params'])
    qs = E.quantities(qt, graph)
    rend = {c: [E.pct_int(v) for v in E.render(m, qs, c)] == nums for c in ('exact', 'gen')}
    stored = mm['groundtruth'][f'{qt.upper()}(Y | X)']
    vals = {'stored': stored, 'recipe exact': E.estimand(qt, m, 'exact'), 'recipe loopy BP': E.estimand(qt, m, 'gen')}
    if qt in ('ett', 'nde', 'nie'):
        vals['textbook exact'] = E.estimand(qt, m, 'exact', 'textbook')
    a = A[i]
    o = {'qt': qt, 'graph': graph, 'story': d['story_id'], 'key': row['label'], 'polarity_increase': pol,
         'printed': nums, 'world': mid, 'renders_printed_numbers': rend,
         'values': {k: {'value': v, 'cladder_rule': E.answer(qt, v, pol), 'sign_rule': sign_rule(qt, pol, v)}
                    for k, v in vals.items()},
         'audit': {'E': a['reading_E'], 'R': a['reading_R'], 'reason': a['reason'],
                   'E_value': [C.fnum(a['E_low']), C.fnum(a['E_high'])], 'R_range': [C.fnum(a['R_low']), C.fnum(a['R_high'])]}}
    if a['R_low'] != '':
        lo, hi = C.fnum(a['R_low']), C.fnum(a['R_high'])
        cr, sr = ranges_answers(qt, pol, lo, hi)
        o['audit_R_range_answers'] = {'cladder_rule': cr, 'sign_rule': sr}
    if a['E_low'] != '':
        ev = C.fnum(a['E_low'])
        o['audit_E_value_answers'] = {'cladder_rule': E.answer(qt, ev, pol), 'sign_rule': sign_rule(qt, pol, ev)}
    if graph == 'arrowhead' and qt in ('nde', 'nie'):
        lr = lp_ranges(m, mm, qt, qs)
        for k, v in lr.items():
            lo_, hi_ = v['range']
            v['answers_cladder_rule'] = ranges_answers(qt, pol, lo_, hi_)[0]
        o['lp_ranges_printed_quantities_fixed'] = lr
    if i == 27019:
        # the two stratum differences P(Y|V1=v,X=1) - P(Y|V1=v,X=0): drawn world (exact) and printed
        dd = []
        for v in (0, 1):
            dd.append(m.cond('Y', V1=v, X=1) - m.cond('Y', V1=v, X=0))
        o['stratum_differences_exact'] = dd
        o['stratum_answers_cladder_rule'] = [E.answer('ett', x, pol) for x in dd]
        o['printed_labels'] = [q.label for q in qs]
    res[i] = o

(HERE / 's03_out.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
print(json.dumps(res, indent=1, default=str))
