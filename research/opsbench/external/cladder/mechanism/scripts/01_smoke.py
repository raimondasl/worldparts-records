"""Smoke test + timing: a few models per graph type through CLadder's classes (pomegranate) and the exact enumerator."""
import time, collections
import cl_common as C
import pomegranate, numpy
print('pomegranate', pomegranate.__version__, 'numpy', numpy.__version__)
meta = C.load_meta()
per = collections.defaultdict(list)
for mm in meta:
    if mm['equation_type'] == 'bernoulli' and len(per[mm['graph_id']]) < 3:
        per[mm['graph_id']].append(mm)
for g, mms in per.items():
    for mm in mms:
        t0 = time.time()
        model = C.build_cladder_model(mm)
        pv = C.pom_values(model)
        t1 = time.time()
        ev = C.exact_values(mm['params'], pv['_mediators'])
        t2 = time.time()
        gt = mm['groundtruth']
        dp = max(abs(pv[k] - gt[k]) for k in gt)
        de = max(abs(ev[k] - gt[k]) for k in gt)
        print(f"{g:12s} model {mm['model_id']:5d} med={pv['_mediators']} pom-key {dp:.3g} exact-key {de:.3g}  t_pom {t1-t0:.2f}s t_exact {t2-t1:.2f}s")
