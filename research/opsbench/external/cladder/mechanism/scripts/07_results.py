"""Assemble ../results.json from the outputs of scripts 02-06 and print the summary tables
used in MECHANISM-NOTES.md. Also records versions and input/script hashes."""
import glob
import hashlib
import json
import os
import sys

import numpy
import pomegranate

import cl_common as C

OUTDIR = os.path.join(C.OUT, 'out')


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def kind_of_flip(qt, key_value, exact_value):
    """'sign' = the decisive quantity changes side (effect sign, or P(Y=1) vs 0.5);
    'band' = only the generator's 0.005 cut is crossed (one of the two values is within it)."""
    if qt == 'marginal':
        return 'sign' if (key_value > 0.5) != (exact_value > 0.5) else 'band'
    if abs(key_value) < 0.005 or abs(exact_value) < 0.005:
        return 'band'
    return 'sign' if (key_value > 0) != (exact_value > 0) else 'other'


def load(name):
    with open(os.path.join(OUTDIR, name), encoding='utf-8') as f:
        return json.load(f)


def main():
    an = load('analysis.json')
    it = load('iterations.json')
    cf = load('closed_form.json')
    v15 = load('v15_items_all.json')

    # flip kinds
    v1_kinds = {}
    for f in an['v1_items']['flips']:
        k = kind_of_flip(f['query_type'], f['key_value'], f['exact_value'])
        v1_kinds[k] = v1_kinds.get(k, 0) + 1
    v15_kinds = {}
    for f in v15['flips']:
        k = kind_of_flip(f['query_type'], f['key_value'], f['exact_value'])
        f['kind'] = k
        v15_kinds[k] = v15_kinds.get(k, 0) + 1

    # iteration summary: smallest k from which values are bit-identical to the key; and whether
    # any k moves the loopy values closer to exact than the default
    iters = {}
    for g, d in it['per_graph'].items():
        byk = d['by_max_iterations']
        ks = [int(k) for k in byk]
        first_identical = next((k for k in sorted(ks)
                                if all(byk[str(j)]['n_bit_identical_to_key'] == byk[str(j)]['n_values']
                                       for j in ks if j >= k)), None)
        iters[g] = {'loopy': d['loopy'], 'n_models': len(d['model_ids']),
                    'first_k_all_values_bit_identical_to_key_for_all_larger_k': first_identical,
                    'abs_vs_exact_mean_by_k': {k: byk[k]['abs_vs_exact_mean'] for k in byk},
                    'abs_vs_exact_max_by_k': {k: byk[k]['abs_vs_exact_max'] for k in byk},
                    'abs_vs_key_max_by_k': {k: byk[k]['abs_vs_key_max'] for k in byk}}

    inputs = {p: sha256(p) for p in (C.META_PATH, C.QUESTIONS_PATH, C.CSV_PATH)}
    scripts = {os.path.basename(p): sha256(p) for p in sorted(glob.glob(os.path.join(C.OUT, 'scripts', '*.py')))}

    res = {
        'question': 'Does loopy belief propagation in pomegranate 0.14.8 explain why CLadder answer-key values '
                    'differ from exact computation on graphs with loops?',
        'environment': {'python': sys.version.split()[0], 'pomegranate': pomegranate.__version__,
                        'numpy': numpy.__version__, 'cladder_commit': '3d2d1169',
                        'inputs_sha256': inputs, 'scripts_sha256': scripts},
        'model_level': {g: {k: d[k] for k in ('loopy', 'n_models', 'n_values', 'pom_vs_key_bit_identical',
                                              'pom_vs_key', 'exact_vs_key', 'n_models_any_exact_key_ge_0.005')}
                        for g, d in an['model_level'].items()},
        'model_level_affected_quantities': {
            g: {q: s['exact_vs_key'] for q, s in d['per_quantity'].items() if s['exact_vs_key']['max'] > 1e-12}
            for g, d in an['model_level'].items()},
        'closed_form_forward_pass': cf,
        'v1_questions_items': {k: an['v1_items'][k] for k in ('source', 'rule_check',
                                                             'question_gt_vs_meta_block_max_absdiff', 'totals')},
        'v1_questions_per_graph': {g: {k: d[k] for k in ('loopy', 'n_items', 'pom_vs_key_bit_identical', 'pom_vs_key',
                                                         'exact_vs_key', 'label_flips_exact_vs_key')}
                                   for g, d in an['v1_items']['per_graph'].items()},
        'v1_questions_flip_kinds': v1_kinds,
        'v1_questions_flips_by_query': {g: {q: v['label_flips'] for q, v in d['by_query_type'].items() if v['label_flips']}
                                        for g, d in an['v1_items']['per_graph'].items()},
        'v15_items': {'source': v15['source'], 'per_graph': v15['per_graph'], 'totals': v15['totals'],
                      'flips_by_graph_and_query': v15['flips_by_graph_and_query'], 'flip_kinds': v15_kinds,
                      'flips': [{k: f[k] for k in ('id', 'graph_id', 'query_type', 'label', 'exact_label', 'key_value',
                                                  'exact_value', 'model_ids', 'treated', 'polarity', 'kind')}
                                for f in v15['flips']]},
        'model_level_label_flips': an['model_level_label_flips'],
        'iterations': {'ks': it['ks'], 'sample_sizes': it['sample_sizes'], 'per_graph': iters},
    }
    if os.path.exists(os.path.join(OUTDIR, 'shown_terms.json')):
        st = load('shown_terms.json')
        res['side_finding_shown_prompt_terms_also_bp'] = {
            'note': 'prompt percentages computed by CLadder (pomegranate) vs exact, all Bernoulli models on loopy graphs',
            'all_terms_checked': st['all_terms_checked'], 'affected_terms': st['affected_terms'],
            'v15_items_whose_shown_whole_percents_change_under_exact': {
                g: d.get('shown_differs_under_exact', 0) for g, d in v15['per_graph'].items()}}
    loopy_bit = all(an['model_level'][g]['pom_vs_key_bit_identical'] == an['model_level'][g]['n_values']
                    for g in C.LOOPY)
    loopy_v1_bit = all(an['v1_items']['per_graph'][g]['pom_vs_key_bit_identical'] ==
                       an['v1_items']['per_graph'][g]['n_items'] for g in C.LOOPY)
    no_k_helps = all(min(v['abs_vs_exact_mean_by_k'].values()) >= v['abs_vs_exact_mean_by_k']['100'] - 1e-15
                     for g, v in iters.items() if v['loopy'])
    res['verdict'] = {
        'pomegranate_reproduces_key_bit_identically_on_loopy_graphs': loopy_bit and loopy_v1_bit,
        'closed_form_forward_pass_matches_key_max_absdiff': max(v['forward_vs_key_max'] for v in cf['per_graph'].values()),
        'no_max_iterations_setting_moves_loopy_values_closer_to_exact_on_average': no_k_helps,
        'verdict': 'CONFIRMED' if (loopy_bit and loopy_v1_bit and no_k_helps) else 'SEE NOTES',
    }
    with open(os.path.join(C.OUT, 'results.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1)

    # ---- printed summary ----
    print('env', res['environment']['python'], res['environment']['pomegranate'], res['environment']['numpy'])
    print('\nMODEL LEVEL (all Bernoulli meta-models; groundtruth block)')
    print('graph        loopy models values  pom==key  |pom-key|max  |exact-key|max  |exact-key|median  models>=0.005')
    for g, d in res['model_level'].items():
        print(f"{g:12s} {str(d['loopy']):5s} {d['n_models']:6d} {d['n_values']:6d} {d['pom_vs_key_bit_identical']:9d} "
              f"{d['pom_vs_key']['max']:12.3g} {d['exact_vs_key']['max']:15.3g} {d['exact_vs_key']['median']:18.3g} "
              f"{d['n_models_any_exact_key_ge_0.005']:14d}")
    print('\nAFFECTED QUANTITIES (exact vs key max > 1e-12): max / median / n>=0.005')
    for g, d in res['model_level_affected_quantities'].items():
        if d:
            print(f'  {g:12s}', {q: (round(s['max'], 4), float(f"{s['median']:.3g}"), s['n_ge_0.005']) for q, s in d.items()})
    print('\nV1 QUESTIONS (per-question stored groundtruth)', res['v1_questions_items']['rule_check'],
          res['v1_questions_items']['totals'])
    print('graph        items pom==key |pom-key|max |exact-key|max |exact-key|median flips')
    for g, d in res['v1_questions_per_graph'].items():
        print(f"{g:12s} {d['n_items']:5d} {d['pom_vs_key_bit_identical']:8d} {d['pom_vs_key']['max']:12.3g} "
              f"{d['exact_vs_key']['max']:14.3g} {d['exact_vs_key']['median']:17.3g} {d['label_flips_exact_vs_key']:5d}")
    print('  flip kinds', v1_kinds, ' by query', res['v1_questions_flips_by_query'])
    print('\nV1.5 CSV ITEMS', res['v15_items']['totals'])
    print('  flip kinds', v15_kinds, ' by graph/query', res['v15_items']['flips_by_graph_and_query'])
    print('\nITERATIONS (mean |value-exact| by max_iterations; first k bit-identical to key)')
    for g, v in iters.items():
        print(f"  {g:12s} first_k={v['first_k_all_values_bit_identical_to_key_for_all_larger_k']}",
              {k: float(f'{x:.3g}') for k, x in v['abs_vs_exact_mean_by_k'].items()})
    print('\nVERDICT', res['verdict'])


if __name__ == '__main__':
    main()
