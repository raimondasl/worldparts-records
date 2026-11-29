"""Recompute every Bernoulli meta-model's stored values with CLadder's own code (pomegranate
0.14.8, default settings) and with the independent exact enumerator.

Writes  ../out/values.jsonl  (one line per model: key, pom and exact values)
Run:    cwd = cladder-repo, PYTHONPATH = this folder.
"""
import json
import os
import time

import cl_common as C

OUTDIR = os.path.join(C.OUT, 'out')
os.makedirs(OUTDIR, exist_ok=True)


def main():
    meta = C.load_meta()
    t0 = time.time()
    n = 0
    path = os.path.join(OUTDIR, 'values.jsonl')
    with open(path, 'w', encoding='utf-8') as f:
        for mm in meta:
            if mm['equation_type'] != 'bernoulli':
                continue
            model = C.build_cladder_model(mm)
            pom = C.pom_values(model)
            mediators = pom.pop('_mediators')
            # explaining-away (associative.py:427-441) only exists on the collision graph
            if mm['graph_id'] == 'collision':
                pom['expaway'] = model.marginals(X=1, V3=1)['Y'] - model.marginals(V3=1)['Y']
            exact = C.exact_values(mm['params'], mediators)
            if mm['graph_id'] == 'collision':
                em = C.ExactModel(mm['params'])
                exact['expaway'] = float(em.marginals(evidence={'X': 1, 'V3': 1})['Y']
                                         - em.marginals(evidence={'V3': 1})['Y'])
            rec = {'model_id': mm['model_id'], 'graph_id': mm['graph_id'], 'story_id': mm['story_id'],
                   'builder': mm['builder'], 'mediators': mediators,
                   'key': mm['groundtruth'], 'pom': pom, 'exact': exact}
            f.write(json.dumps(rec) + '\n')
            n += 1
            if n % 500 == 0:
                print(f'{n} models, {time.time() - t0:.0f}s', flush=True)
    print(f'done: {n} Bernoulli models in {time.time() - t0:.0f}s -> {path}')


if __name__ == '__main__':
    main()
