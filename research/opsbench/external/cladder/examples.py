"""Collect the numbers quoted in CLADDER-DEV-2026-10-08.md and DISCLOSURE-draft.md for the
worked examples, from the outputs of the final run_dev.py run (development data only).

Reads D:/worldparts-data/external/cladder-work/dev/{items.jsonl, witnesses/} and the
development CSV; writes dev-examples.json next to this file.

Usage: python examples.py 20875 1613 ...   (default: the ids quoted in the documents)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import data  # noqa: E402

OUT = Path('D:/worldparts-data/external/cladder-work/dev')
DEFAULT = [20875, 1613, 2461, 23996, 25041, 4218, 22290, 1121, 2390, 9570, 26793]


def witness_files(iid):
    out = []
    for fn in sorted((OUT / 'witnesses').rglob(f'*_{iid}_*.json')):
        w = json.loads(fn.read_text(encoding='utf-8'))
        out.append({'file': str(fn.relative_to(OUT)), 'class': w['class'], 'computation': w.get('computation'),
                    'definition': w.get('definition'), 'support': w['support_reading'],
                    'for_label': w['witness_for_label'], 'value': w['witness_value'],
                    'rendered_numbers': w['witness_rendered_numbers'], 'ok': w['verified']['ok'],
                    'passes_other_reading': w['other_computation_check'].get('would_pass_with_same_label'),
                    'other_reading_prints': w['other_computation_check'].get('rendered_numbers'),
                    'free_quantities': w.get('free_quantities'), 'range_of_estimand': w.get('range_of_estimand')})
    return out


def main():
    ids = [int(a) for a in sys.argv[1:]] or DEFAULT
    want = set(ids)
    items = {}
    with open(OUT / 'items.jsonl', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if r['item_id'] in want:
                items[r['item_id']] = r
    df = data.load_items().set_index('id')
    res = {}
    for iid in ids:
        r = items[iid]
        row = df.loc[iid]
        e = {'query_type': r['query_type'], 'graph_id': r['graph_id'], 'story_id': r['story_id'],
             'question_property': r['question_property'], 'label': r['label'], 'numbers': r.get('numbers'),
             'polarity': r.get('polarity'), 'worked_solution_last_lines': row['reasoning'].split('\n')[-3:]}
        if 'per_model' in r:
            pm = []
            for p in r['per_model']:
                q = {k: p.get(k) for k in ('model_id', 'key_value', 'exact_value', 'gen_value', 'textbook_value',
                                            'label_from_exact', 'c2_label_flip', 'c2_flip_kind',
                                            'released_exact_renders_prompt', 'released_gen_renders_prompt',
                                            'c2_key_label_outside_prompt_box', 'worked_formula')}
                for fld in ('c1', 'c1_box_reading', 'c3'):
                    if fld in p:
                        q[fld] = {k: v for k, v in p[fld].items() if not k.startswith('search_')}
                if 'textbook' in p:
                    q['textbook'] = p['textbook']
                q['gen'] = {k: ({kk: vv for kk, vv in v.items() if not kk.startswith('search_')}
                                if isinstance(v, dict) else v) for k, v in p['gen'].items()}
                pm.append(q)
            e['per_model'] = pm
        if 'structural' in r:
            e['structural'] = r['structural']
        e['witnesses'] = witness_files(iid)
        res[iid] = e
    import collections
    meta = data.load_meta()
    res['meta_models'] = {'total': len(meta),
                          'by_equation_type': dict(collections.Counter(m['equation_type'] for m in meta))}
    (HERE / 'dev-examples.json').write_text(json.dumps(res, indent=1, default=float), encoding='utf-8')
    print(json.dumps({k: ({kk: v[kk] for kk in ('query_type', 'graph_id', 'label', 'numbers')}
                          if k != 'meta_models' else v) for k, v in res.items()}, indent=1))


if __name__ == '__main__':
    main()
