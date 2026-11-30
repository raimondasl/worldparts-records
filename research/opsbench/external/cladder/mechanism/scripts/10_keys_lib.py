"""Re-check of the stored model-level answer values with the pinned library.

For every released Bernoulli meta-model, rebuild it through CLadder's own classes
(cl_common.build_cladder_model) and compute the `groundtruth` block exactly as
generator.py:339-348 does, with pomegranate 0.14.8 and its default settings. Compare each
value with the stored one for exact (bit-for-bit) equality.

This repeats the core of 02_recompute.py in a separate run, so that the integration notes
rest on a run made for them. It writes the library values, so that tests can check stored
keys against them without importing the library.

Writes  <OUT>/out/10_keys_lib.jsonl  (one line per model: stored and library block)
        <OUT>/out/10_keys_lib.json   (counts per graph type)
Run:    cwd = cladder-repo, with the pomegranate 0.14.8 environment.
"""
import json
import os
import time
from collections import defaultdict

import cl_common as C

OUTDIR = os.path.join(C.OUT, 'out')


def block(model):
    """generator.py:339-348, verbatim calls."""
    return {
        'ATE(Y | X)': model.ate('X')['Y'],
        'ETT(Y | X)': model.ett('X')['Y'],
        'NDE(Y | X)': model.nde('X', 'Y')['Y'],
        'NIE(Y | X)': model.nie('X', 'Y')['Y'],
        'P(Y=1 | X=1)': model.marginals(X=1)['Y'],
        'P(Y=1 | X=0)': model.marginals(X=0)['Y'],
        **{f'P({k}=1)': v for k, v in model.marginals().items()},
    }


def main():
    t0 = time.time()
    per = defaultdict(lambda: {'models': 0, 'values': 0, 'bit_identical': 0, 'max_abs_diff': 0.0})
    mismatches = []
    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, '10_keys_lib.jsonl'), 'w', encoding='utf-8') as f:
        for i, mm in enumerate(m for m in C.load_meta() if m['equation_type'] == 'bernoulli'):
            model = C.build_cladder_model(mm)
            lib = {k: float(v) for k, v in block(model).items()}
            key = mm['groundtruth']
            assert set(lib) == set(key), (mm['model_id'], sorted(lib), sorted(key))
            s = per[mm['graph_id']]
            s['models'] += 1
            for k, kv in key.items():
                s['values'] += 1
                same = lib[k] == kv
                s['bit_identical'] += same
                s['max_abs_diff'] = max(s['max_abs_diff'], abs(lib[k] - kv))
                if not same:
                    mismatches.append({'model_id': mm['model_id'], 'field': k, 'stored': kv, 'library': lib[k]})
            f.write(json.dumps({'model_id': mm['model_id'], 'graph_id': mm['graph_id'],
                                'stored': key, 'library': lib}) + '\n')
            if (i + 1) % 1000 == 0:
                print(f'{i + 1} models, {time.time() - t0:.0f}s', flush=True)
    tot = {k: sum(s[k] for s in per.values()) for k in ('models', 'values', 'bit_identical')}
    out = {'per_graph': dict(per), 'totals': tot, 'mismatches': mismatches,
           'note': 'stored = meta-model groundtruth block; library = CLadder own methods, pomegranate 0.14.8 defaults'}
    with open(os.path.join(OUTDIR, '10_keys_lib.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    for g, s in per.items():
        print(f'{g:12s}', s)
    print('totals', tot, 'mismatches', len(mismatches), f'done in {time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
