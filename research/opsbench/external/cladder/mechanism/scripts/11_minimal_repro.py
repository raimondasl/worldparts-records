"""Minimal reproduction for the disclosure: one released model on the mediation graph
(X -> V2, X -> Y, V2 -> Y), its stored P(Y=1), the value CLadder's own code returns with
pomegranate 0.14.8, the exact value, and the value obtained by treating Y's two parents
as independent.

Run with cwd = the CLadder repository (commit 3d2d1169) and the pinned environment:
    D:/worldparts-data/external/cladder-pomegranate/.venv/Scripts/python.exe 11_minimal_repro.py
"""
import itertools
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.getcwd())  # the CLadder repository
from causalbenchmark.graphs import create_graph  # noqa: E402

MODEL_ID = 2950

with open('data/cladder-v1-meta-models.json', encoding='utf-8') as f:
    mm = next(m for m in json.load(f) if m['model_id'] == MODEL_ID)
# 'p(V2 | X)' -> 'V2'
params = {k[2:-1].split('|')[0].strip(): np.asarray(v, dtype=float) for k, v in mm['params'].items()}
model = create_graph(mm['graph_id'], params=params)

stored = mm['groundtruth']['P(Y=1)']
library = model.marginals()['Y']  # bayes.py:320-324: pomegranate predict_proba, default settings

px1 = float(params['X'].ravel()[0])  # P(X=1)
pv1 = params['V2']                 # P(V2=1 | X=x), indexed by x
py1 = params['Y']                  # P(Y=1 | X=x, V2=v), indexed by [x][v]


def p(bit, p1):
    return p1 if bit else 1.0 - p1


# exact: add up all 8 joint states
exact = sum(p(x, px1) * p(v, pv1[x]) * py1[x][v] for x, v in itertools.product((0, 1), repeat=2))
# loopy BP without evidence: Y's table averaged over the product of its parents' marginals
pv_marg = sum(p(x, px1) * pv1[x] for x in (0, 1))
independent = sum(p(x, px1) * p(v, pv_marg) * py1[x][v] for x, v in itertools.product((0, 1), repeat=2))

print(f"model {MODEL_ID}: story {mm['story_id']}, graph {mm['graph_id']}, structure {mm['structure']}")
print('parameters:', json.dumps(mm['params']))
print(f'stored groundtruth P(Y=1)        {stored!r}')
print(f'CLadder code, pomegranate 0.14.8 {library!r}')
print(f'exact (sum over 8 joint states)  {exact!r}')
print(f'parents treated as independent  {independent!r}')
print('stored == library:', stored == library, '| |stored - exact| =', abs(stored - exact),
      '| |library - independent| =', abs(library - independent))
