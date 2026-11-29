"""Checks every example number quoted in DISCLOSURE-draft.md (v2, which replaced v1 on 2026-10-08).

Two modes, run one after the other (never at the same time):

1. Check mode, in the checker environment, from this folder:
     D:/worldparts-data/h1/mech/src/.venv/Scripts/python.exe disclosure_v2_checks.py
   Reads the CSV, the released meta-models, the witness files and the committed
   outputs (dev-summary.json, dev-examples.json, mechanism/prompt-numbers-check.json,
   mechanism/results.json, mechanism/out/11_minimal_repro.log, verify/out/all_witnesses.json)
   and recomputes each example with its own small exact enumeration. It imports no
   module of this folder (engine.py and the rest are not used), so it is a separate check.

2. Repro mode, in CLadder's pinned library environment (pomegranate 0.14.8), started
   from the CLadder repository folder:
     cd D:/worldparts-data/external/cladder-repo
     D:/worldparts-data/external/cladder-pomegranate/.venv/Scripts/python.exe \
         <this folder>/disclosure_v2_checks.py --repro
   Runs the code excerpt printed in the letter (REPRO_EXCERPT below), exactly as printed,
   after `import json` and `import numpy as np`, and prints the two values.

Check mode also confirms that the letter contains REPRO_EXCERPT verbatim and every
snippet in LETTER_SNIPPETS, so the letter and this script cannot drift apart silently.

Output: disclosure_v2_checks.out.txt (check mode first, repro mode appended).
"""
import csv
import itertools
import json
import re
import sys
from pathlib import Path

REPRO_EXCERPT = """\
from causalbenchmark.graphs import create_graph
with open('data/cladder-v1-meta-models.json', encoding='utf-8') as f:
    mm = next(m for m in json.load(f) if m['model_id'] == 2950)
params = {k[2:-1].split('|')[0].strip(): np.asarray(v, dtype=float) for k, v in mm['params'].items()}
model = create_graph(mm['graph_id'], params=params)
stored = mm['groundtruth']['P(Y=1)']   # 0.5034023676694459
library = model.marginals()['Y']       # 0.5034023676694459, the same value
"""


def repro():
    import os
    # "Python started from the repository folder": an interactive Python puts the current
    # folder first on sys.path; a script started by path does not, so add it here.
    cwd = os.getcwd()
    if not os.path.isdir(os.path.join(cwd, 'causalbenchmark')):
        raise SystemExit(f'run from the CLadder repository folder (cwd is {cwd})')
    sys.path.insert(0, cwd)
    import json as _json
    import numpy as _np
    ns = {'json': _json, 'np': _np}
    exec(REPRO_EXCERPT, ns)
    import pomegranate
    print('== repro mode: the letter excerpt, run as printed ==')
    print('python', sys.version.split()[0], '| numpy', _np.__version__, '| pomegranate', pomegranate.__version__)
    print('stored  =', repr(ns['stored']))
    print('library =', repr(ns['library']))
    print('stored == library:', ns['stored'] == ns['library'])
    print('REPRO_OK' if (ns['stored'] == ns['library'] == 0.5034023676694459) else 'REPRO_FAIL')


if len(sys.argv) > 1 and sys.argv[1] == '--repro':
    repro()
    sys.exit(0)

# ---------------------------------------------------------------------------
# Check mode
# ---------------------------------------------------------------------------
sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).resolve().parent
CSV_PATH = Path('D:/worldparts-data/external/cladder/full_v1.5_default.csv')
META_PATH = Path('D:/worldparts-data/external/cladder-repo/data/cladder-v1-meta-models.json')
WIT = Path('D:/worldparts-data/external/cladder-work/dev/witnesses')
ITEMS = Path('D:/worldparts-data/external/cladder-work/dev/items.jsonl')
LETTER = HERE / 'DISCLOSURE-draft.md'
CUT = 0.005
MINUS = '\u2212'

RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok)))
    print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f": {detail}" if detail else ''))


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


def pct(x):
    """The prompt's number format (Python '.0%')."""
    return int(format(float(x), '.0%')[:-1])


def r3(x):
    return f'{x:+.3f}'.replace('-', MINUS)


# --- a small exact enumeration, written for this script ----------------------
_KEY = re.compile(r'^p\((\w+)(?:\s*\|\s*(.*))?\)$')


class Net:
    def __init__(self, params):
        self.order, self.parents, self.cpt = [], {}, {}
        for k, v in params.items():
            m = _KEY.match(k.strip())
            var = m.group(1)
            self.order.append(var)
            self.parents[var] = tuple(p.strip() for p in m.group(2).split(',')) if m.group(2) else ()
            self.cpt[var] = v

    def p1(self, var, s):
        """P(var = 1 | its parents as set in state s)."""
        x = self.cpt[var]
        for p in self.parents[var]:
            x = x[s[p]]
        while isinstance(x, list):  # roots are stored as [p] in the meta-models
            x = x[0]
        return float(x)

    def states(self):
        for bits in itertools.product((0, 1), repeat=len(self.order)):
            s = dict(zip(self.order, bits))
            w = 1.0
            for v in self.order:
                q = self.p1(v, s)
                w *= q if s[v] else 1.0 - q
            yield s, w

    def prob(self, **ev):
        return sum(w for s, w in self.states() if all(s[k] == v for k, v in ev.items()))

    def cond(self, t, **ev):
        return self.prob(**{t: 1}, **ev) / self.prob(**ev)

    def do(self, **iv):
        """Each intervened variable loses its parents and becomes an independent
        yes/no variable with the given P(=1) (0 or 1 for a hard intervention)."""
        n = Net({})
        n.order = list(self.order)
        n.parents = dict(self.parents)
        n.cpt = dict(self.cpt)
        for v, p in iv.items():
            n.parents[v] = ()
            n.cpt[v] = float(p)
        return n

    def shortcut_marginal(self, var):
        """P(var = 1) if var's parents were independent, each at its exact marginal.
        With no evidence, this is what loopy belief propagation returns when the
        parents' own marginals are exact (as in the examples below)."""
        pa = self.parents[var]
        marg = {p: self.prob(**{p: 1}) for p in pa}
        tot = 0.0
        for bits in itertools.product((0, 1), repeat=len(pa)):
            s = dict(zip(pa, bits))
            w = 1.0
            for p in pa:
                w *= marg[p] if s[p] else 1.0 - marg[p]
            tot += w * self.p1(var, s)
        return tot


def ate(n):
    return n.do(X=1).prob(Y=1) - n.do(X=0).prob(Y=1)


def ett(n):
    """Effect of treatment on the treated, with the hidden cause V1 (confounding graph)."""
    return sum((n.prob(V1=v, X=1) / n.prob(X=1)) * (n.cond('Y', V1=v, X=1) - n.cond('Y', V1=v, X=0))
               for v in (0, 1))


def nde_recipe(n, shortcut=False):
    """CLadder's NDE recipe (causalbenchmark/graphs/bayes.py lines 388-402):
    q0 = P(V3=1 | do(X=0)); NDE = P(Y=1 | do(X=1, V3 := q0)) - P(Y=1 | do(X=0)).
    shortcut=True computes the last term as if Y's parents were independent."""
    d0 = n.do(X=0)
    q0 = d0.prob(V3=1)
    a = n.do(X=1, V3=q0).prob(Y=1)
    b = d0.shortcut_marginal('Y') if shortcut else d0.prob(Y=1)
    return a - b


def nde_textbook(n):
    tot = 0.0
    for v2 in (0, 1):
        pv2 = n.prob(V2=v2)
        for v3 in (0, 1):
            pv3 = n.cond('V3', X=0, V2=v2) if v3 else 1 - n.cond('V3', X=0, V2=v2)
            tot += pv2 * pv3 * (n.cond('Y', X=1, V2=v2, V3=v3) - n.cond('Y', X=0, V2=v2, V3=v3))
    return tot


def label(qt, v, polarity):
    """CLadder's yes/no rules (checked against engine.py answer_* and the CLadder templates)."""
    if qt == 'marginal':
        return 'yes' if (v > 0.5) == polarity else 'no'
    if abs(v) < CUT:
        return 'no'
    if qt == 'ett':  # "more likely ... if not treated?" is yes when the effect is negative
        return 'yes' if (v < 0) == polarity else 'no'
    return 'yes' if (v > 0) == polarity else 'no'


POLARITY_WORDS = {'increase': True, 'decrease': False, 'more': True, 'less': False,
                  'positively': True, 'negatively': False}


def polarity_of(question):
    for w, p in POLARITY_WORDS.items():
        if re.search(r'\b' + w + r'\b', question):
            return p
    raise ValueError(question)


def box(f, intervals):
    """Min and max of a multilinear function over a box: attained at the corners."""
    vals = [f(*c) for c in itertools.product(*intervals)]
    return min(vals), max(vals)


def iv(k):
    return ((k - 0.5) / 100, (k + 0.5) / 100)


# --- load ----------------------------------------------------------------------
csv.field_size_limit(10 ** 9)
EXAMPLES = {23996: 2950, 22290: 2561, 25041: 3189, 20875: 2242, 23277: 2781, 1121: 259, 2390: 557}
rows = {}
marg_reason = []
with open(CSV_PATH, encoding='utf-8') as f:
    for row in csv.DictReader(f):
        if int(row['id']) in EXAMPLES:
            rows[int(row['id'])] = row
        if row['query_type'] == 'marginal':
            marg_reason.append(row['reasoning'])
with open(META_PATH, encoding='utf-8') as f:
    META = {m['model_id']: m for m in json.load(f)}
S = json.load(open(HERE / 'dev-summary.json', encoding='utf-8'))
EX = json.load(open(HERE / 'dev-examples.json', encoding='utf-8'))
PNC = json.load(open(HERE / 'mechanism' / 'prompt-numbers-check.json', encoding='utf-8'))
MRES = json.load(open(HERE / 'mechanism' / 'results.json', encoding='utf-8'))
AW = json.load(open(HERE / 'verify' / 'out' / 'all_witnesses.json', encoding='utf-8'))
ITEM = {}
with open(ITEMS, encoding='utf-8') as f:
    for line in f:
        d = json.loads(line)
        if d['item_id'] in EXAMPLES:
            ITEM[d['item_id']] = d


def wit(name, sub=''):
    p = (WIT / sub / name) if sub else (WIT / name)
    return json.load(open(p, encoding='utf-8'))


def item_basics(iid, qt, graph, nums, label_expected, question_expected):
    row = rows[iid]
    m = META[EXAMPLES[iid]]
    q = row['prompt'].rsplit('. ', 1)[-1]
    printed = [int(x) for x in re.findall(r'(?<![\w.])(\d{1,3})%', row['prompt'])]
    check(f'{iid}: CSV query type, graph, model story', row['query_type'] == qt and row['graph_id'] == graph
          and m['graph_id'] == graph and m['story_id'] == row['story_id'] and ITEM[iid]['per_model'][0]['model_id'] == EXAMPLES[iid],
          f"{qt}, {graph}, story {row['story_id']}, model {EXAMPLES[iid]}")
    check(f'{iid}: printed percentages', printed == nums, str(printed))
    check(f'{iid}: question', q == question_expected, q)
    check(f'{iid}: stored answer', row['label'] == label_expected, row['label'])
    return row, m, polarity_of(q)


print('== check mode ==')
print('CSV', CSV_PATH)
print('meta-models', META_PATH)
print()

# =============================================================================
# KIND 1: wrong answer key from a computing error (our class C2)
# =============================================================================
print('--- Kind 1 (C2) examples ---')
# 23996, mediation, model 2950
row, m, pol = item_basics(23996, 'marginal', 'mediation', [52, 23, 58], 'yes', 'Is uvzi more likely than not uvzi overall?')
n = Net(m['params'])
shown = [n.prob(X=1), n.cond('Y', X=0), n.cond('Y', X=1)]
check('23996: released model prints the prompt (exact)', [pct(x) for x in shown] == [52, 23, 58], str([round(x, 4) for x in shown]))
stored, exact, sc = m['groundtruth']['P(Y=1)'], n.prob(Y=1), n.shortcut_marginal('Y')
check('23996: stored P(Y=1) 0.503, exact 0.409, shortcut = stored',
      f'{stored:.3f}' == '0.503' and f'{exact:.3f}' == '0.409' and close(sc, stored, 1e-12),
      f'stored {stored!r}, exact {exact!r}, shortcut {sc!r}, error {stored - exact:.3f}')
check('23996: stored value equals dev-examples key value', close(stored, EX['23996']['per_model'][0]['key_value'], 1e-15))
check('23996: labels (stored yes, exact no)', label('marginal', stored, pol) == 'yes' and label('marginal', exact, pol) == 'no')
check('23996: P(V2=1 | X) = 0.966 / 0.576 (shortcut ignores this dependence)',
      f"{n.cond('V2', X=0):.3f}" == '0.966' and f"{n.cond('V2', X=1):.3f}" == '0.576')
lit = 0.52 * 0.58 + 0.48 * 0.23
lo, hi = box(lambda p, b, a: p * a + (1 - p) * b, [iv(52), iv(23), iv(58)])
check('23996: printed numbers give 0.30 + 0.11 = 0.412; any rounding-consistent world 0.405 to 0.419',
      f'{0.52 * 0.58:.2f}' == '0.30' and f'{0.48 * 0.23:.2f}' == '0.11' and f'{lit:.3f}' == '0.412'
      and f'{lo:.3f}' == '0.405' and f'{hi:.3f}' == '0.419', f'{lit:.4f}, [{lo:.5f}, {hi:.5f}]')
check('23996: worked solution ends with the stored value',
      '0.52*0.58 - 0.48*0.23 = 0.50' in row['reasoning'], row['reasoning'].splitlines()[-2])

# 22290, frontdoor, model 2561
row, m, pol = item_basics(22290, 'marginal', 'frontdoor', [64, 76, 54], 'no', 'Is xevu more likely than not xevu overall?')
n = Net(m['params'])
shown = [n.prob(X=1), n.cond('Y', X=0), n.cond('Y', X=1)]
check('22290: released model prints the prompt (exact)', [pct(x) for x in shown] == [64, 76, 54], str([round(x, 4) for x in shown]))
stored, exact, sc = m['groundtruth']['P(Y=1)'], n.prob(Y=1), n.shortcut_marginal('Y')
check('22290: stored 0.491, exact 0.618, shortcut = stored',
      f'{stored:.3f}' == '0.491' and f'{exact:.3f}' == '0.618' and close(sc, stored, 1e-12),
      f'stored {stored!r}, exact {exact!r}, shortcut {sc!r}, error {exact - stored:.3f}')
check('22290: labels (stored no, exact yes)', label('marginal', stored, pol) == 'no' and label('marginal', exact, pol) == 'yes')
check("22290: Y's parents are V1 and V3, linked through X (V1 -> X -> V3)",
      n.parents['Y'] == ('V1', 'V3') and n.parents['X'] == ('V1',) and n.parents['V3'] == ('X',),
      f"P(V3=1 | V1=0) {n.cond('V3', V1=0):.3f}, P(V3=1 | V1=1) {n.cond('V3', V1=1):.3f}")
lit = 0.64 * 0.54 + 0.36 * 0.76
lo, hi = box(lambda p, b, a: p * a + (1 - p) * b, [iv(64), iv(76), iv(54)])
check('22290: printed numbers give 0.35 + 0.27 = 0.619; rounding-consistent worlds 0.613 to 0.625',
      f'{0.64 * 0.54:.2f}' == '0.35' and f'{0.36 * 0.76:.2f}' == '0.27' and f'{lit:.3f}' == '0.619'
      and f'{lo:.3f}' == '0.613' and f'{hi:.3f}' == '0.625', f'{lit:.4f}, [{lo:.5f}, {hi:.5f}]')

# 25041, arrowhead NDE, model 3189
row, m, pol = item_basics(25041, 'nde', 'arrowhead', [40, 49, 42, 52, 72, 28, 32, 6, 50], 'yes',
                          'If we disregard the mediation effect through jyka, would zuph positively affect glimx?')
n = Net(m['params'])
shown = [n.cond('Y', X=x, V3=v) for x in (0, 1) for v in (0, 1)] + \
        [n.cond('V3', X=x, V2=v) for x in (0, 1) for v in (0, 1)] + [n.prob(V2=1)]
check('25041: released model prints the prompt (exact)', [pct(x) for x in shown] == [40, 49, 42, 52, 72, 28, 32, 6, 50])
stored = m['groundtruth']['NDE(Y | X)']
exact, sc, tb = nde_recipe(n), nde_recipe(n, shortcut=True), nde_textbook(n)
check('25041: stored +0.055, recipe exact -0.034, textbook -0.038, shortcut = stored',
      r3(stored) == '+0.055' and r3(exact) == MINUS + '0.034' and r3(tb) == MINUS + '0.038' and close(sc, stored, 1e-12),
      f'stored {stored!r}, exact {exact!r}, textbook {tb!r}, shortcut {sc!r}, error {stored - exact:.3f}')
check('25041: labels (stored yes, exact no)', label('nde', stored, pol) == 'yes' and label('nde', exact, pol) == 'no')
check('25041: P(V3=1 | X=0, V2) = 0.72 / 0.28 (the mediator depends on the hidden variable)',
      pct(n.cond('V3', X=0, V2=0)) == 72 and pct(n.cond('V3', X=0, V2=1)) == 28)

print()
print('--- Kind 1 (C2) counts ---')
flips = S['c2_label_flips']
flip_ids = set(S['c2_label_flip_item_ids'])
check('38 flips among 6,952 numeric items; 33 hidden tables',
      len(flip_ids) == 38 and S['n_numeric_items'] == 6952 and S['distinct_tables']['c2_flips']['distinct_tables'] == 33)
by_qt = {}
for fl in flips:
    by_qt[fl['query_type']] = by_qt.get(fl['query_type'], 0) + 1
graphs = {fl['graph_id'] for fl in flips}
check('by question type: 23 "more likely than not", 10 NIE, 4 NDE, 1 ETT (15 arrowhead effects)',
      by_qt == {'marginal': 23, 'nie': 10, 'nde': 4, 'ett': 1}
      and all(fl['graph_id'] == 'arrowhead' for fl in flips if fl['query_type'] != 'marginal'), str(by_qt))
check('no flip on the loop-free graphs (chain, fork, collision)', not graphs & {'chain', 'fork', 'collision'}, str(sorted(graphs)))
k = S['c2_flip_kind_detail']['counts']
check('30 move clearly across the line (23 P(Y=1) across 0.5, 7 effects across the cut zone); 8 touch the 0.005 zone',
      k['sign_marginal'] == 23 and k['sign_effect'] == 7 and k['cut_only_effect'] == 8, str(k))
# the same split, recomputed from the stored and exact values themselves
fv = {fl['item_id']: (fl['key_value'], fl['exact_value']) for fl in flips}
eff = [i for i, fl in ((fl['item_id'], fl) for fl in flips) if fl['query_type'] != 'marginal']
both_out = [i for i in eff if (fv[i][0] >= CUT and fv[i][1] <= -CUT) or (fv[i][0] <= -CUT and fv[i][1] >= CUT)]
one_in = [i for i in eff if any(-CUT < v < CUT for v in fv[i])]
mg = [fl for fl in flips if fl['query_type'] == 'marginal']
check('from the values: the 23 "more likely than not" flips cross 0.5; of the 15 effect flips, 7 go from beyond +0.005 '
      'to beyond -0.005 or back and 8 have one value strictly between -0.005 and +0.005',
      all((fl['key_value'] - 0.5) * (fl['exact_value'] - 0.5) < 0 for fl in mg) and len(mg) == 23
      and sorted(both_out) == sorted(S['c2_flip_kind_detail']['sign_effect']) and len(both_out) == 7
      and sorted(one_in) == sorted(S['c2_flip_kind_detail']['cut_only_effect']) and len(one_in) == 8
      and not set(both_out) & set(one_in), f'{len(both_out)} and {len(one_in)}')
gaps = sorted((abs(a - b), i) for i, (a, b) in fv.items())
gv = [g for g, _ in gaps]
med = (gv[18] + gv[19]) / 2
check('kind-1 errors |stored - exact|: 0.001 to 0.127 (0.13), median 0.014; 8 of 38 are 0.05 or more; '
      '22290, 23996 and 25041 among the 5 largest',
      f'{gv[0]:.3f}' == '0.001' and f'{gv[-1]:.3f}' == '0.127' and f'{gv[-1]:.2f}' == '0.13' and f'{med:.3f}' == '0.014'
      and sum(g >= 0.05 for g in gv) == 8 and {22290, 23996, 25041} <= {i for _, i in gaps[-5:]},
      f'min {gv[0]:.4f}, median {med:.4f}, max {gv[-1]:.4f}; largest five {[(i, round(g, 3)) for g, i in gaps[-5:]]}')
c3x_ = set(S['c3_certified_item_ids_by_reading']['exact'])
c3g_ = set(S['c3_certified_item_ids_by_reading']['gen'])
move14 = sorted(c3x_ & flip_ids)
check('14 of the 38 are rounding cases once computed exactly (exact-reading kind-3 list), all "more likely than not", '
      'no impossible key among them, none under their code\'s computation',
      move14 == [1377, 2142, 2143, 3809, 4243, 10904, 14201, 14202, 14635, 17337, 18785, 20883, 24852, 26735]
      and all(fl['query_type'] == 'marginal' for fl in flips if fl['item_id'] in move14)
      and not set(move14) & set(S['c2_key_label_outside_prompt_box_item_ids']) and not c3g_ & flip_ids, str(move14))
marg_q = {}
with open(CSV_PATH, encoding='utf-8') as f:
    for row_ in csv.DictReader(f):
        if row_['query_type'] == 'marginal':
            marg_q[int(row_['id'])] = row_['prompt'].rsplit('. ', 1)[-1]
mol = {i: ('more' if re.search(r'\bmore likely\b', q) else 'less' if re.search(r'\bless likely\b', q) else '?')
       for i, q in marg_q.items()}
fm = [mol[fl['item_id']] for fl in mg]
check('the 23 "more likely than not" flips: 11 ask "more likely", 12 "less likely" (all 1,580: 760 and 820); '
      'some stories word it "Is ringing alarm more likely than silent alarm overall?"',
      fm.count('more') == 11 and fm.count('less') == 12 and list(mol.values()).count('more') == 760
      and list(mol.values()).count('less') == 820 and len(mol) == 1580
      and 'Is ringing alarm more likely than silent alarm overall?' in marg_q.values())
imp = S['c2_key_label_outside_prompt_box_item_ids']
check('9 impossible keys (8 tables), including 23996 and 22290',
      len(imp) == 9 and S['distinct_tables']['c2_key_outside_prompt_box']['distinct_tables'] == 8 and {23996, 22290} <= set(imp), str(imp))
check('23996, 22290, 25041 are among the 38', {23996, 22290, 25041} <= flip_ids)
lib_models = PNC['stored_model_values_vs_library']['totals']
lib_q = PNC['stored_question_values_vs_library']['totals']
check('their code with pomegranate 0.14.8 reproduces 60,880 stored model values and 7,272 stored question values bit for bit',
      lib_models['values'] == lib_models['library_bit_identical'] == 60880
      and lib_q['questions'] == lib_q['stored_value_bit_identical'] == 7272)
it = MRES['iterations']
loopy = [g for g, v in it['per_graph'].items() if v['loopy']]
check('more iterations change nothing: up to 1,000, in 60 worlds on each of the 7 graphs with loops (a sample, not all)',
      max(it['ks']) == 1000 and len(loopy) == 7 and all(it['sample_sizes'][g] == 60 for g in loopy)
      and all(v['abs_vs_key_max_by_k']['1000'] == 0.0 and v['abs_vs_key_max_by_k']['100'] == 0.0
              for g, v in it['per_graph'].items() if v['loopy']), str(sorted(loopy)))
er = PNC['items_where_exact_rendering_differs']
check('printed numbers that exact computation would change: 270 items (271 counting item 2535)',
      er['first_candidate']['n'] == 270 and er['all_candidates']['n'] == 271)
log = (HERE / 'mechanism' / 'out' / '11_minimal_repro.log').read_text(encoding='utf-8')
check('committed minimal-repro log: stored == library == 0.5034023676694459, exact 0.40920093910740163',
      'stored == library: True' in log and '0.5034023676694459' in log and '0.40920093910740163' in log)
dif = S['c2_model_level_differing_fields']
want = {f'{g}|P(Y=1)' for g in loopy} | {f'arrowhead|{q}' for q in
                                         ('ATE(Y | X)', 'ETT(Y | X)', 'NDE(Y | X)', 'NIE(Y | X)', 'P(Y=1 | X=0)', 'P(Y=1 | X=1)')}
check('stored values that differ from exact: P(Y=1) on the 7 graphs with loops, and arrowhead ATE, ETT, NDE, NIE, P(Y | X); '
      'every other stored quantity agrees to floating-point rounding',
      set(dif) == want and S['c2_model_level_max_diff_in_matching_fields'] < 1e-14,
      f"max difference elsewhere {S['c2_model_level_max_diff_in_matching_fields']:.1e}")
pr = META[2950]['params']
rounded = ([f'{x:.3f}' for x in pr['p(X)']], [f'{x:.3f}' for x in pr['p(V2 | X)']],
           [f'{x:.3f}' for x in sum(pr['p(Y | X, V2)'], [])])
check('model 2950 parameters, rounded: P(X=1) 0.522; P(V2=1 | X) 0.966, 0.576; P(Y=1 | X, V2) 0.351, 0.221, 0.095, 0.933',
      rounded == (['0.522'], ['0.966', '0.576'], ['0.351', '0.221', '0.095', '0.933'])
      and f"{META[2950]['groundtruth']['P(Y=1)']:.4f}" == '0.5034' and f'{Net(pr).prob(Y=1):.4f}' == '0.4092', str(rounded))

# =============================================================================
# KIND 2: missing information (our class C1)
# =============================================================================
print()
print('--- Kind 2 (C1) examples ---')
# 20875, ETT on confounding, model 2242
row, m, pol = item_basics(20875, 'ett', 'confounding', [70, 8, 38, 100, 27], 'yes',
                          'For those who are rixq, would it be more likely to see xevu if the individual was not rixq?')
n = Net(m['params'])
shown = [n.cond('Y', V1=v, X=x) for v in (0, 1) for x in (0, 1)] + [n.prob(V1=1)]
check('20875: released model prints the prompt', [pct(x) for x in shown] == [70, 8, 38, 100, 27])
stored, exact = m['groundtruth']['ETT(Y | X)'], ett(n)
check('20875: stored ETT -0.327 (yes), exact the same', r3(stored) == MINUS + '0.327' and close(stored, exact, 1e-12)
      and label('ett', stored, pol) == 'yes', f'{stored!r}')
d0 = n.cond('Y', V1=0, X=1) - n.cond('Y', V1=0, X=0)
d1 = n.cond('Y', V1=1, X=1) - n.cond('Y', V1=1, X=0)
rng = EX['20875']['per_model'][0]['c1']['range']
check('20875: with the printed tables fixed, ETT can be anything between -0.618 and +0.616 (only P(X | V1) moves; '
      'the limits are the differences within the two zuph groups; the committed range stops just inside them)',
      close(d0, rng[0], 1e-5) and close(d1, rng[1], 1e-5) and r3(d0) == r3(rng[0]) == MINUS + '0.618'
      and r3(d1) == r3(rng[1]) == '+0.616', f'limits {d0!r}, {d1!r}; committed range {rng}')
check('20875: released P(rixq | not zuph) 0.37 and P(rixq | zuph) 0.31 (never printed); share of zuph among rixq 0.24',
      f"{n.cond('X', V1=0):.2f}" == '0.37' and f"{n.cond('X', V1=1):.2f}" == '0.31' and f"{n.cond('V1', X=1):.2f}" == '0.24',
      f"{n.cond('X', V1=0):.4f}, {n.cond('X', V1=1):.4f}, P(zuph | rixq) {n.cond('V1', X=1):.4f}")
for fn, lab, val in [('C1_20875_own-spec_no_m2242.json', 'no', '+0.604'), ('C1_20875_own-spec_yes_m2242.json', 'yes', MINUS + '0.617')]:
    w = wit(fn)
    wn = Net(w['witness_params'])
    ws = [wn.cond('Y', V1=v, X=x) for v in (0, 1) for x in (0, 1)] + [wn.prob(V1=1)]
    wv = ett(wn)
    check(f'20875 witness {fn}: prints the same five numbers, ETT {val}, answer {lab}',
          [pct(x) for x in ws] == [70, 8, 38, 100, 27] and r3(wv) == val and label('ett', wv, pol) == lab
          and close(wv, w['witness_value'], 1e-12),
          f"ETT {wv!r}; P(rixq | not zuph) {wn.cond('X', V1=0):.4f}, P(rixq | zuph) {wn.cond('X', V1=1):.4f}, "
          f"P(zuph | rixq) {wn.cond('V1', X=1):.4f}")
check('20875: printed differences within the zuph groups: 0.08 - 0.70 = -0.62 and 1.00 - 0.38 = +0.62',
      f'{0.08 - 0.70:.2f}' == '-0.62' and f'{1.00 - 0.38:.2f}' == '0.62')
check('20875: worked-solution formula asks for P(V1=v|X=1) but the arithmetic uses the overall P(V1): 0.73 and 0.27',
      'P(V1=v|X=1)' in row['reasoning'] and '0.73 * (0.08 - 0.70) + 0.27 * (1.00 - 0.38) = -0.33' in row['reasoning'],
      ' | '.join(row['reasoning'].splitlines()[-2:]))

# 23277, NDE on arrowhead, model 2781
row, m, pol = item_basics(23277, 'nde', 'arrowhead', [26, 70, 20, 68, 75, 88, 40, 10, 66], 'no',
                          'If we disregard the mediation effect through yupt, would jyka positively affect kwox?')
n = Net(m['params'])
shown = [n.cond('Y', X=x, V3=v) for x in (0, 1) for v in (0, 1)] + \
        [n.cond('V3', X=x, V2=v) for x in (0, 1) for v in (0, 1)] + [n.prob(V2=1)]
check('23277: released model prints the prompt (exact)', [pct(x) for x in shown] == [26, 70, 20, 68, 75, 88, 40, 10, 66])
stored, exact, tb = m['groundtruth']['NDE(Y | X)'], nde_recipe(n), nde_textbook(n)
check('23277: stored -0.254 (no); recipe exact -0.247; textbook -0.254; not a kind-1 flip',
      r3(stored) == MINUS + '0.254' and r3(exact) == MINUS + '0.247' and r3(tb) == MINUS + '0.254'
      and label('nde', stored, pol) == 'no' and label('nde', exact, pol) == 'no' and 23277 not in flip_ids,
      f'{stored!r}, {exact!r}, {tb!r}')
w = wit('C1_23277_own-spec_yes_m2781.json')
wn = Net(w['witness_params'])
ws = [wn.cond('Y', X=x, V3=v) for x in (0, 1) for v in (0, 1)] + \
     [wn.cond('V3', X=x, V2=v) for x in (0, 1) for v in (0, 1)] + [wn.prob(V2=1)]
wv = nde_recipe(wn)
same_rest = all(close(Net(w['witness_params']).p1(v, s), n.p1(v, s), 1e-15)
                for v in ('V2', 'X', 'V3') for s in [dict(zip(('X', 'V2'), b)) for b in itertools.product((0, 1), repeat=2)])
check('23277 witness (exact reading): same nine printed numbers, only the 8-entry table of the outcome differs, NDE +0.111, answer yes',
      [pct(x) for x in ws] == [26, 70, 20, 68, 75, 88, 40, 10, 66] and same_rest and r3(wv) == '+0.111'
      and label('nde', wv, pol) == 'yes' and close(wv, w['witness_value'], 1e-12), f'{wv!r}')
wt = wit('C1_23277_own-spec_yes_m2781.json', 'textbook')
wtn = Net(wt['witness_params'])
wts = [wtn.cond('Y', X=x, V3=v) for x in (0, 1) for v in (0, 1)] + \
      [wtn.cond('V3', X=x, V2=v) for x in (0, 1) for v in (0, 1)] + [wtn.prob(V2=1)]
check('23277 witness (textbook definition): same printed numbers, textbook NDE +0.148, answer yes',
      [pct(x) for x in wts] == [26, 70, 20, 68, 75, 88, 40, 10, 66] and r3(nde_textbook(wtn)) == '+0.148'
      and label('nde', nde_textbook(wtn), pol) == 'yes', f'{nde_textbook(wtn)!r}')
wg = wit('C1_23277_own-spec_yes_m2781.json', 'gen')
check('23277 witness (their code\'s computation): file value +0.155, answer yes (accepted by their library, see below)',
      r3(wg['witness_value']) == '+0.155' and wg['witness_label'] == 'yes', f"{wg['witness_value']!r}")
pm = ITEM[23277]['per_model'][0]
rngs = {'recipe, exact': pm['c1']['range'], 'their computation': pm['gen']['c1']['range'], 'textbook': pm['textbook']['c1']['range']}
check('23277 ranges: -0.303..+0.114 (recipe, exact; in the letter), -0.332..+0.159 (their computation) and '
      '-0.340..+0.152 (textbook; both cut from the letter in the revision)',
      [r3(x) for x in rngs['recipe, exact']] == [MINUS + '0.303', '+0.114']
      and [r3(x) for x in rngs['their computation']] == [MINUS + '0.332', '+0.159']
      and [r3(x) for x in rngs['textbook']] == [MINUS + '0.340', '+0.152'], str(rngs))

print()
print('--- Kind 2 (C1) counts ---')
core = S['c1_robust_core']['own-spec']
core_ids = set(core['ett_confounding']) | set(core['arrowhead_nde']) | set(core['arrowhead_nie'])
check('robust core 66 items (58 tables): ETT confounding 29, NDE arrowhead 18, NIE arrowhead 19',
      len(core['ett_confounding']) == 29 and len(core['arrowhead_nde']) == 18 and len(core['arrowhead_nie']) == 19
      and len(core_ids) == 66 and S['distinct_tables']['c1_robust_core_own']['items'] == 66
      and S['distinct_tables']['c1_robust_core_own']['distinct_tables'] == 58)
check('20875 and 23277 are in the robust core; 25041 too (it is also a kind-1 flip)', {20875, 23277, 25041} <= core_ids)
tot = S['c1_totals_by_reading']
check('exact reading 155 items (136 tables); their computation 355 (305 tables); IV average effect 70, exact reading only',
      S['distinct_tables']['c1_exact_own']['items'] == 155 and S['distinct_tables']['c1_exact_own']['distinct_tables'] == 136
      and S['distinct_tables']['c1_gen_own']['items'] == 355 and S['distinct_tables']['c1_gen_own']['distinct_tables'] == 305
      and len(core['iv_ate_exact_only']) == 70)
gen_marg = sum(v['c1_both_labels_witnessed'] for k2, v in S['c1_by_reading'].items()
               if k2.startswith('gen|generator|own-spec|marginal|'))
check('their computation: 274 "more likely than not" items on graphs with loops; all 9 impossible keys among them',
      gen_marg == 274 and set(S['c2_key_outside_prompt_box_under_gen_reading']['own-spec']['c1_gen']) == set(imp), str(gen_marg))
# how clear the other answer is, for the 66, under every version computed for the item
clear = 0
with open(ITEMS, encoding='utf-8') as f:
    for line in f:
        d = json.loads(line)
        if d['item_id'] not in core_ids:
            continue
        p = d['per_model'][0]
        # 'gen' is {'same_as_exact': True} where their computation equals exact computation
        versions = [p['c1']] + ([p['gen']['c1']] if 'c1' in p['gen'] else []) + \
                   ([p['textbook']['c1']] if 'textbook' in p else [])
        assert 'c1' in p['gen'] or p['gen'].get('same_as_exact') is True
        clear += all(v['opposite_side_of_released'] for v in versions)
check('59 of the 66: the other answer is reached at least 0.005 beyond zero, on the other side, in every version',
      clear == 59, f'{clear} of 66')

# =============================================================================
# KIND 3: rounding decides (our class C3)
# =============================================================================
print()
print('--- Kind 3 (C3) examples ---')
row, m, pol = item_basics(1121, 'ate', 'mediation', [67, 67], 'yes',
                          'Will taking the elevator increase the chance of penguin death?')
n = Net(m['params'])
check('1121: released model prints 67% and 67%', [pct(n.cond('Y', X=0)), pct(n.cond('Y', X=1))] == [67, 67])
stored = m['groundtruth']['ATE(Y | X)']
check('1121: stored effect +0.00577 (yes), exact the same', f'{stored:.5f}' == '0.00577' and close(stored, ate(n), 1e-12)
      and label('ate', stored, pol) == 'yes', f'{stored!r}')
lo, hi = box(lambda a, b: b - a, [iv(67), iv(67)])
check('1121: rounding allows any effect from -0.01 to +0.01', close(lo, -0.01, 1e-12) and close(hi, 0.01, 1e-12))
w = wit('C3_1121_own-spec_no_m259.json')
wn = Net(w['witness_params'])
check('1121 witness: P(death | stairs) 0.6749999, P(death | elevator) 0.6650001, prints 67%/67%, effect -0.0099998, answer no',
      [pct(wn.cond('Y', X=0)), pct(wn.cond('Y', X=1))] == [67, 67] and f"{wn.cond('Y', X=0):.7f}" == '0.6749999'
      and f"{wn.cond('Y', X=1):.7f}" == '0.6650001' and f'{ate(wn):.7f}' == '-0.0099998' and label('ate', ate(wn), pol) == 'no',
      f"{wn.cond('Y', X=0)!r}, {wn.cond('Y', X=1)!r}, {ate(wn)!r}")
check('1121: worked solution prints "0.67 - 0.67 = 0.01"', '0.67 - 0.67 = 0.01' in row['reasoning'])
vm = META[259]['variable_mapping']
check('1121: X = 1 is taking the elevator; Y = 1 is penguin death',
      'elevator' in vm.get('X1', '') and 'stairs' in vm.get('X0', '') and 'death' in vm.get('Y1', ''),
      str({k2: v for k2, v in vm.items() if k2 in ('X1', 'X0', 'Y1', 'Y0')}))

row, m, pol = item_basics(2390, 'ate', 'arrowhead', [58, 57], 'yes',
                          'Will male gender decrease the chance of admission acceptance?')
n = Net(m['params'])
check('2390: released model prints 58% and 57% (exact)', [pct(n.cond('Y', X=0)), pct(n.cond('Y', X=1))] == [58, 57])
stored = m['groundtruth']['ATE(Y | X)']
check('2390: stored effect -0.011 (yes); exact -0.012 (also yes)', r3(stored) == MINUS + '0.011' and r3(ate(n)) == MINUS + '0.012'
      and label('ate', stored, pol) == 'yes' and label('ate', ate(n), pol) == 'yes', f'{stored!r}, {ate(n)!r}')
lo, hi = box(lambda a, b: b - a, [iv(58), iv(57)])
check('2390: rounding allows any effect from -0.02 to 0', close(lo, -0.02, 1e-12) and close(hi, 0.0, 1e-12))
w = wit('C3_2390_own-spec_no_m557.json')
wn = Net(w['witness_params'])
check('2390 witness (exact reading): prints 58%/57%, effect -0.0000002, answer no (inside the 0.005 zone)',
      [pct(wn.cond('Y', X=0)), pct(wn.cond('Y', X=1))] == [58, 57] and f'{ate(wn):.7f}' == '-0.0000002'
      and label('ate', ate(wn), pol) == 'no', f'{ate(wn)!r}')
wg = wit('C3_2390_own-spec_no_m557.json', 'gen')
check('2390 witness (their computation): file value -0.0000002, answer no', f"{wg['witness_value']:.7f}" == '-0.0000002'
      and wg['witness_label'] == 'no')

print()
print('--- Kind 3 (C3) counts ---')
c3x = set(S['c3_certified_item_ids_by_reading']['exact'])
c3g = set(S['c3_certified_item_ids_by_reading']['gen'])
c3 = c3x & c3g
bt = S['c3_certified_both_readings_by_type_and_cut']
with_cut = sum(v for k2, v in bt.items() if k2.endswith('|cut'))
check('340 under both readings (383 exact, 354 their computation); 324 with the 0.005 cut, 16 without (13 "more likely than not", 3 explaining away)',
      len(c3) == 340 == S['c3_certified_both_readings'] and len(c3x) == 383 and len(c3g) == 354 and with_cut == 324
      and bt['marginal|no_cut'] == 13 and bt['exp_away|no_cut'] == 3, str(bt))
check('1121 and 2390 are among the 340', {1121, 2390} <= c3)
lit_ids = set(S['c3_literal_contradiction_item_ids'])
check('owner notes only: 60 of the 340 are literal contradictions (printed numbers at face value give the other answer), 1121 among them',
      len(lit_ids & c3) == 60 and 1121 in lit_ids,
      f'{len(lit_ids & c3)} of 340; 1121 among them: {1121 in lit_ids}')
# Does the 0.005 cut matter? From the rounding range ('box_range') and the 'sign_level' flag that c3.py
# stores per item and world ('sign_level': the range reaches past the yes/no line by at least the cut on
# both sides). Over all candidate worlds of an item, as run_dev.py does. A range end within 1e-12 of zero
# counts as zero (item 5957's lower end is -5.6e-17: 0.91 - 0.90 times 0.42 at the corner, floating-point noise).
EPS0 = 1e-12


def cut_role(cs):
    if all(c['sign_level'] for c in cs):
        return 'past_both'
    if all(c['box_range'][0] < -EPS0 and c['box_range'][1] > EPS0 for c in cs):
        return 'crosses_zero'
    if all(not c['sign_level'] and (c['box_range'][0] >= -EPS0 or c['box_range'][1] <= EPS0) for c in cs):
        return 'one_side'
    return 'mixed'


role = {'exact': {}, 'gen': {}}
qt3 = {}
with open(ITEMS, encoding='utf-8') as f:
    for line in f:
        d = json.loads(line)
        if d['item_id'] not in c3:
            continue
        per = d['per_model']
        assert all('c3' in p['gen'] or p['gen'].get('same_as_exact') is True for p in per)
        qt3[d['item_id']] = d['query_type']
        role['exact'][d['item_id']] = cut_role([p['c3'] for p in per])
        role['gen'][d['item_id']] = cut_role([p['gen']['c3'] if 'c3' in p['gen'] else p['c3'] for p in per])
cnt = {r: {k2: list(v.values()).count(k2) for k2 in ('past_both', 'crosses_zero', 'one_side', 'mixed')} for r, v in role.items()}
one_side = {i for i, v in role['exact'].items() if v == 'one_side'}
check('kind 3 and the cut: 280 reach past the yes/no line on both sides, 11 cross zero only, 49 stay on one side of zero '
      '(so one answer comes only from the cut); the same under both readings; 1121 in the 280, 2390 in the 49',
      cnt['exact'] == cnt['gen'] == {'past_both': 280, 'crosses_zero': 11, 'one_side': 49, 'mixed': 0}
      and one_side == {i for i, v in role['gen'].items() if v == 'one_side'} and len(role['exact']) == 340
      and role['exact'][1121] == 'past_both' and role['exact'][2390] == 'one_side', str(cnt))
r27430 = json.loads(next(l for l in open(ITEMS, encoding='utf-8') if l.startswith('{"item_id": 27430,')))
b27430 = [p['c3']['box_range'] for p in r27430['per_model']]
check('owner notes only: item 27430 crosses zero, range -0.0011 to +0.064',
      role['exact'][27430] == 'crosses_zero' and len(b27430) == 1
      and f'{b27430[0][0]:.4f}' == '-0.0011' and f'{b27430[0][1]:.3f}' == '0.064', str(b27430))
check('owner notes only: the 49 and the 60 face-value contradictions share 4 questions; the 16 without a cut are all in the 280',
      len(one_side & lit_ids) == 4 and sum(q in ('marginal', 'exp_away') for q in qt3.values()) == 16
      and all(role[r][i] == 'past_both' for r in role for i, q in qt3.items() if q in ('marginal', 'exp_away')),
      f'{sorted(one_side & lit_ids)}')
w_x = wit('C3_2390_own-spec_no_m557.json')
w_g = wit('C3_2390_own-spec_no_m557.json', 'gen')
check('owner notes only: 2390 exact-reading witness prints 57%/58% under their code; the gen witness prints 58%/57% '
      'under both computations (each file\'s other_computation_check)',
      w_x['other_computation_check']['rendered_numbers'] == [57, 58] and not w_x['other_computation_check']['renders_prompt_numbers']
      and w_g['witness_rendered_numbers'] == [58, 57] and w_g['other_computation_check']['rendered_numbers'] == [58, 57]
      and w_g['other_computation_check']['would_pass_with_same_label'])

print()
print('--- Overlaps between the kinds ---')
check('kind 1 and kind 2 (38 flips and the 66): 11 items', len(flip_ids & core_ids) == 11, str(sorted(flip_ids & core_ids)))
check('kind 1 and kind 3 (38 flips and the 340): none', not flip_ids & c3, f'{len(flip_ids & c3)}: {sorted(flip_ids & c3)}')
check('kind 2 and kind 3 (the 66 and the 340): none', not core_ids & c3, f'{len(core_ids & c3)}: {sorted(core_ids & c3)}')

print()
print('--- Witness files and library ---')
check('all 7,198 witness files re-checked by the independent verifier code, none failed',
      AW['files'] == AW['ok'] == 7198 and AW['failed_files'] == [])
gw = PNC['generator_faithful_witnesses_vs_library']['per_class_graph_type']
n_gw = sum(v['witnesses'] for v in gw.values())
n_acc = sum(v['accepted_by_library'] for v in gw.values())
check('their library accepts all 3,893 witnesses built under their own computation', n_gw == n_acc == 3893, f'{n_acc} of {n_gw}')

print()
print('--- Worked-solution template for "more likely than not" ---')
pat_minus = re.compile(r'^\d\.\d\d\*\d\.\d\d - \d\.\d\d\*\d\.\d\d = ', re.M)
pat_plus = re.compile(r'^\d\.\d\d\*\d\.\d\d \+ \d\.\d\d\*\d\.\d\d = ', re.M)
nm = sum(bool(pat_minus.search(r)) for r in marg_reason)
npl = sum(bool(pat_plus.search(r)) for r in marg_reason)
check('all 1,580 marginal worked solutions print "a*b - c*d =" where the formula line has a plus', nm == 1580 == len(marg_reason) and npl == 0,
      f'{nm} of {len(marg_reason)} use a minus sign, {npl} a plus sign')

print()
print('--- Optional paragraph in the owner notes (not in the letter) ---')
det = S['det_label_contradicts_prompt_sentence_item_ids']
check('diamondcut deterministic items whose answer contradicts the prompt sentence: 37', len(det) == 37, f'first: {det[:3]}')

# =============================================================================
# The letter itself
# =============================================================================
print()
print('--- The letter ---')
text = LETTER.read_text(encoding='utf-8') if LETTER.exists() else ''
check('letter file exists', LETTER.exists(), str(LETTER.name))
body = text.split('\n---\n', 1)[1] if '\n---\n' in text else text
check('letter contains the code excerpt verbatim', REPRO_EXCERPT in text)
LETTER_SNIPPETS = [
    # in short
    '38 questions', '(by 0.001 to 0.13)', '66 questions. No rounding involved', '340 questions',
    'in 49 of them, one of the two answers comes only from the 0.005 cut', '11 questions have both kind 1 and kind 2',
    '14 questions of kind 1 would move to kind 3',
    # kind 1
    '38 of the 6,952', 'from 33 different sets of hidden numbers', '23 are overall-probability questions', '15 are effect questions',
    '10 natural indirect effect (NIE), 4 natural direct effect (NDE) and 1 effect', 'In 30 of the 38', 'across 0.5 (23)', 'or back (7)', 'In the other 8',
    'from 0.001 to 0.127 (median 0.014)', 'In 14 of the 38', 'none of the 9 impossible keys',
    'in 60 worlds of each graph with loops',
    '9 of the 38', 'impossible keys', '60,880', '7,272', '1,000 iterations changed nothing', '270 questions',
    '52% are zuph', '23% of those who are not zuph and 58% of those who are', 'The stored value is 0.503',
    '0.52 × 0.58 + 0.48 × 0.23 = 0.30 + 0.11 = 0.41', 'between 0.405 and 0.419', 'is 0.409', 'off by 0.094',
    '0.966 without zuph, 0.576 with it',
    '64% are yomx', '76% of those who are not yomx and 54% of those who are', 'The stored value is 0.491',
    '0.64 × 0.54 + 0.36 × 0.76 = 0.35 + 0.27 = 0.62', 'between 0.613 and 0.625', 'The exact value is 0.618',
    'off by 0.127', 'stored value +0.055', 'gives −0.034', 'is −0.038', '72% without zory, 28% with it',
    '11 of the 38 are like this',
    'is 0.5034',
    'gives 0.4092', 'Python 3.9.25 with numpy 1.26.4',
    # kind 2
    '66 questions (from 58 different sets of hidden numbers)', '29 ETT questions', '18 NDE and 19 NIE questions', 'In 59 of the 66',
    '155 questions', '355 if',
    '70%, 8%, 38% and 100%', '27% are zuph', 'stored value −0.327', '0.62 less likely with rixq (8% against 70%)',
    '0.62 more likely (100% against 38%)', '(0.37 and 0.31)', '24% of the rixq', 'effect is −0.327',
    '(0.993 against 0.004)', '99% of the rixq', '+0.604', 'from −0.618 to +0.616',
    '(26%, 70%, 20% and 68%)', '(66%)', 'stored value −0.254', '+0.111', 'from −0.303 to +0.114',
    # kind 3
    '340 questions, however', '324 of them', 'other 16 are 13', '3 explaining-away', 'In 291 of the 340', 'in 280, as in example 3a',
    'in 11, it crosses zero', 'In the other 49, as in example 3b',
    '67% for those who take the stairs and 67%', 'stored effect 0.00577', 'from −0.01 to +0.01',
    '0.6749999 (stairs) and 0.6650001 (elevator)', 'effect is −0.0099998', '"0.67 - 0.67 = 0.01"',
    '58% for those who are not male and 57%', 'stored effect −0.011', 'from −0.02 to 0',
    'effect of −0.0000002',
    # reading question
    '70 questions, among the 155', '274 questions, including all 9 impossible keys',
    # embargo
    '[OWNER: the date 30 days after sending]', 'at least 7 days', 'for 30 days from today',
]
missing = [s for s in LETTER_SNIPPETS if s not in body]
GONE = ['hidden tables', 'In 60 of the 340', '−0.332 to +0.159', 'plays a part in most', 'No rounding involved. Fix: compute',
        'kinds 1 and 3', 'far from the exact', 'crosses the line clearly', 'in the world without zuph', 'Under one reading only']
present = [s for s in GONE if s in body]
check('letter body no longer contains the phrases the independent check asked to remove', not present, str(present))
check('letter body contains every checked snippet', not missing, f'missing: {missing}' if missing else f'{len(LETTER_SNIPPETS)} snippets')
words = len(re.findall(r'\S+', body))
check('letter body word count', True, f'{words} words (everything after the first "---" line)')

print()
n_fail = sum(1 for _, ok in RESULTS if not ok)
print(f'{len(RESULTS)} checks, {n_fail} failed')
print('ALL_OK' if n_fail == 0 else 'SOME_FAILED')
