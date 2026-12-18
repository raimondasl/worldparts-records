"""Exploratory (not pre-registered): do the inputs of each LSR-Synth problem lie on a one-dimensional curve?
matsci: is T an exact linear function of epsilon? trajectory domains: is each state a single-valued smooth
function of t (one trajectory)?"""
import numpy as np, h5py, pyarrow.parquet as pq, collections
D = 'D:/worldparts-data/external/llm-srbench-data'
h = h5py.File(D + '/lsr_bench_data.hdf5', 'r')
out = collections.defaultdict(list)
for dom in ['bio_pop_growth', 'chem_react', 'matsci', 'phys_osc']:
    for r in pq.read_table(f'{D}/data/lsr_synth_{dom}-00000-of-00001.parquet').to_pylist():
        g = h['lsr_synth'][dom][r['name']]
        allx = np.concatenate([g[s][()][:, 1:].astype(float) for s in ('train', 'test', 'ood_test')])
        syms = [s for s, p in zip(r['symbols'], r['symbol_properties']) if p == 'V']
        if dom == 'matsci':
            ie, it = syms.index('epsilon'), syms.index('T')
            A = np.c_[np.ones(len(allx)), allx[:, ie]]
            coef, *_ = np.linalg.lstsq(A, allx[:, it], rcond=None)
            res = np.max(np.abs(allx[:, it] - A @ coef))
            out[dom].append((r['name'], res < 1e-2, round(float(coef[0]), 3), round(float(coef[1]), 3), float(res)))
        else:
            it = syms.index('t')
            o = np.argsort(allx[:, it], kind='stable')
            xs = allx[o]
            worst = 0.0
            for j in range(xs.shape[1]):
                if j == it: continue
                rng = np.ptp(xs[:, j]) or 1.0
                worst = max(worst, float(np.max(np.abs(np.diff(xs[:, j]))) / rng))
            out[dom].append((r['name'], worst < 0.05, worst))
for dom, v in out.items():
    print(dom, 'problems', len(v), 'on one curve:', sum(1 for x in v if x[1]))
    if dom == 'matsci':
        print('   T = a + b*eps fits; distinct (a, b):', collections.Counter((x[2], x[3]) for x in v if x[1]))
    else:
        print('   max jump between neighbours in t, as share of range: max %.3g' % max(x[2] for x in v))
