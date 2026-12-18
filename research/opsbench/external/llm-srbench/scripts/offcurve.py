"""For each refitted case-1 term: compare the refitted shorter formula with the answer key at random points
OFF the data curve (uniform in the box of the training inputs). Equal everywhere = redundancy in the key;
equal only on the curve = absorption through the data design. Prints counts only."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, h5py, pyarrow.parquet as pq, sympy
import term_check as T
D = 'D:/worldparts-data/external/llm-srbench-data'
h = h5py.File(D + '/lsr_bench_data.hdf5', 'r')
rows = [json.loads(l) for l in open('D:/worldparts-data/external/llmsr-check/run1.jsonl', encoding='utf-8')]
meta = {}
for dom in ['bio_pop_growth', 'matsci', 'phys_osc']:
    for r in pq.read_table(f'{D}/data/lsr_synth_{dom}-00000-of-00001.parquet').to_pylist():
        meta[(dom, r['name'])] = r
rng = np.random.default_rng(20261013)
kinds = []
for rec in rows:
    if rec['status'] != 'checked': continue
    for t in rec['terms']:
        if not t.get('refit', {}).get('train', {}).get('case1'): continue
        r = meta[(rec['domain'], rec['name'])]
        e = T.parse(r['expression'], r['symbols'])
        args = [sympy.Symbol(s) for s, p in zip(r['symbols'], r['symbol_properties']) if p == 'V']
        consts = sorted(e.free_symbols - set(args), key=lambda s: s.name)
        d = h['lsr_synth'][rec['domain']][rec['name']]['train'][()]
        X, y = d[:, 1:].astype(float), d[:, 0].astype(float)
        cvals = np.array([rec['fitted_constants'][c.name] for c in consts]) if consts else np.array([])
        terms = T.flat_terms(e)
        short = sympy.Add(*[x for j, x in enumerate(terms) if j != t['k']], evaluate=False)
        sp, ps, x0 = T.floats_to_params(short)
        c, fs = T.fit(sp, args, list(ps) + list(consts), list(x0) + list(cvals), X, y)
        fg = T.lam(e, list(args) + list(consts))
        lo, hi = X.min(0), X.max(0)
        Z = lo + (hi - lo) * rng.random((4000, X.shape[1]))
        a, b = T.ev(fg, Z, cvals), T.ev(fs, Z, c)
        ok = np.isfinite(a) & np.isfinite(b)
        rel = np.max(np.abs(a[ok] - b[ok])) / (np.max(np.abs(a[ok])) or 1.0)
        kinds.append((rec['domain'], 'everywhere' if rel < 1e-6 else 'only on the curve', rel))
import collections
print(collections.Counter((k[0], k[1]) for k in kinds))
print('max relative difference off the curve, by kind:', {k: max(x[2] for x in kinds if x[1] == k) for k in set(x[1] for x in kinds)})
print('min relative difference among "only on the curve":', min([x[2] for x in kinds if x[1] != 'everywhere'] or [None]))
