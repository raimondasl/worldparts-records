"""The checker's witnesses, run through CLadder's own code with the pinned library.

Every witness (run_dev.py output) is a complete hidden model that prints the item's numbers
and gets a stated answer under one reading: <dev>/witnesses/gen/*.json under the
generator-faithful reading (judged with our BP replica), <dev>/witnesses/*.json under the
exact reading. For query types and graphs that the reading does not change, the exact
witnesses also stand for the generator-faithful reading. Here each witness model is rebuilt
through CLadder's own classes (cl_common.build_cladder_model) and run through CLadder's
own question generator with pomegranate 0.14.8, as 09_prompt_numbers_lib.py does for the
released models. The comparison with the witness file is made by lib_prompt_check.py.

Writes  <OUT>/out/12_witnesses_lib_<tag>.jsonl  (one line per witness file)
Run:    cwd = cladder-repo, with the pomegranate 0.14.8 environment:
        12_witnesses_lib.py gen      (the generator-faithful witnesses)
        12_witnesses_lib.py exact    (the exact-reading witnesses, CLadder's own definition)
Confirmatory run (PROTOCOL-draft.md, section 6, step 4): two more arguments name the
witness folder and the output file, for example
        12_witnesses_lib.py gen   <confirm>/witnesses/gen <confirm>/library/12_witnesses_lib_gen.jsonl
        12_witnesses_lib.py exact <confirm>/witnesses     <confirm>/library/12_witnesses_lib_exact.jsonl
and lib_prompt_check.py --confirm <confirm> compares the output with the witness files.
"""
import glob
import json
import os
import re
import time

import numpy as np

import cl_common as C

OUTDIR = os.path.join(C.OUT, 'out')
WDIRS = {'gen': 'D:/worldparts-data/external/cladder-work/dev/witnesses/gen',
         'exact': 'D:/worldparts-data/external/cladder-work/dev/witnesses'}
PCT = re.compile(r'(?<![\w.])(\d{1,3})%')


def _plain(x):
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return _plain(x.tolist())
    if isinstance(x, (np.floating, float)):
        return float(x)
    if isinstance(x, (np.integer, int)) and not isinstance(x, bool):
        return int(x)
    return x


def main():
    import sys
    from causalbenchmark.queries import create_query
    from causalbenchmark.verbal import load_story, validate_story

    t0 = time.time()
    meta = {mm['model_id']: mm for mm in C.load_meta()}
    queries = {}
    tag = sys.argv[1]
    wdir = sys.argv[2] if len(sys.argv) > 2 else WDIRS[tag]
    out_path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(OUTDIR, f'12_witnesses_lib_{tag}.jsonl')
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    files = sorted(glob.glob(os.path.join(wdir, '*.json')))
    n = 0
    with open(out_path, 'w', encoding='utf-8') as f:
        for fn in files:
            with open(fn, encoding='utf-8') as g:
                w = json.load(g)
            qt = w['query_type']
            released = meta[w['released_model_id']]
            model = C.build_cladder_model({'graph_id': w['graph_id'], 'params': w['witness_params'],
                                           'structure': released['structure']})
            story = load_story(w['story_id'])
            story['phenomenon'] = w['graph_id']
            labels = validate_story(story.copy())
            if qt not in queries:
                queries[qt] = create_query(qt)
            entries = list(queries[qt].generate_questions(model, labels))
            texts = {e['given_info'] for e in entries}
            assert len(texts) == 1, fn
            text = texts.pop()
            rec = {'file': os.path.basename(fn), 'item_id': w['item_id'], 'query_type': qt,
                   'graph_id': w['graph_id'], 'printed_percent': [int(x) for x in PCT.findall(text)],
                   'given_info_values': _plain(entries[0]['meta'].get('given_info')),
                   'x_param': float(np.asarray(model.get_variable('X').param).ravel()[0]) if qt == 'exp_away' else None,
                   'values': [{k: _plain(e['meta'][k]) for k in ('treated', 'polarity', 'result', 'baseline', 'groundtruth')
                               if k in e['meta']} for e in entries]}
            f.write(json.dumps(rec) + '\n')
            n += 1
            if n % 1000 == 0:
                print(f'{n} witnesses, {time.time() - t0:.0f}s', flush=True)
    print(f'done: {n} witness files ({tag}) in {time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
