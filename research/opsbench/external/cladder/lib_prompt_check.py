"""Prompt numbers under the generator-faithful reading: CLadder's own code with the pinned
library (pomegranate 0.14.8) versus our BP replica (comp.py). Development data only.

The generator-faithful reading says a model prints what CLadder's own code computes. Until
now that was computed with our replica of loopy belief propagation (bp.py). This script
compares the replica's printed percentages with the ones CLadder's own question generator
printed when run with the pinned library, and writes a small fixture for the tests.

Inputs:
- LIB: one line per (released model, numeric query type), written by
  mechanism/scripts/09_prompt_numbers_lib.py in the pomegranate 0.14.8 environment:
  CLadder's given-information text, its whole percentages, and the raw values behind them.
- KEYS: mechanism/scripts/10_keys_lib.py output: the stored `groundtruth` block of every
  released Bernoulli model next to the block CLadder's own code computes with the library.
- VALUES: the mechanism job's mechanism/scripts/02_recompute.py output; only its exact
  values (an enumerator in exact rational arithmetic) are used, to pick fixture models and
  as the fixture's exact reference. Its library values must equal the KEYS run's.
- WITNESS_LIB: mechanism/scripts/12_witnesses_lib.py output: every witness model of the
  generator-faithful reading (run_dev.py, witnesses/gen/) and of the exact reading
  (witnesses/) run through CLadder's own generator with the library; compared with the
  witness files.
- ITEMS: run_dev.py output, for each item's mapping (candidate models) and printed numbers.
- The development CSV, the meta-models and cladder-v1-questions.json (data.py).

Writes mechanism/prompt-numbers-check.json (summary) and mechanism/library-fixture.json
(test fixture: tests/test_library.py).

Usage (one process, single-threaded BLAS):
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python lib_prompt_check.py
"""
from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import comp  # noqa: E402
import data  # noqa: E402
import engine  # noqa: E402
import shown  # noqa: E402

WORK = Path('D:/worldparts-data/external/cladder-work')
LIB = WORK / 'mechanism' / 'out' / '09_prompt_numbers_lib.jsonl'
VALUES = WORK / 'mechanism' / 'out' / 'values.jsonl'
KEYS = WORK / 'mechanism' / 'out' / '10_keys_lib.jsonl'
WITNESS_LIB = {t: WORK / 'mechanism' / 'out' / f'12_witnesses_lib_{t}.jsonl' for t in ('gen', 'exact')}
WITNESS_DIR = {'gen': WORK / 'dev' / 'witnesses' / 'gen', 'exact': WORK / 'dev' / 'witnesses'}
ITEMS = WORK / 'dev' / 'items.jsonl'
OUT_SUMMARY = HERE / 'mechanism' / 'prompt-numbers-check.json'
OUT_FIXTURE = HERE / 'mechanism' / 'library-fixture.json'

READINGS = ('gen', 'fast', 'exact')  # replica (judging), replica fast form (searches), exact
HIGHLIGHT = ('IV/ate/P(Y=1|V2=0)', 'IV/ate/P(Y=1|V2=1)',
             'arrowhead/ate/P(Y=1|X=0)', 'arrowhead/ate/P(Y=1|X=1)',
             'arrowhead/ett/P(Y=1|X=0)', 'arrowhead/ett/P(Y=1|X=1)',
             'arrowhead/marginal/P(Y=1|X=0)', 'arrowhead/marginal/P(Y=1|X=1)')


def _flatten(x):
    if isinstance(x, list):
        out = []
        for v in x:
            out += _flatten(v)
        return out
    return [float(x)]


def _norm_term(s: str) -> str:
    return s.replace(' ', '').lower()


def library_values(rec) -> list:
    """The raw values behind the printed percentages, in print order."""
    vals = _flatten(list(rec['given_info_values'].values()))
    if rec['query_type'] == 'exp_away':
        # the text prints X's own parameter (associative.py:352); the stored block keeps P(X)
        vals[0] = rec['x_param']
    return vals


def question_check(lib) -> dict:
    """cladder-v1-questions.json stores, per question, the given-information text, the raw
    values behind it (`meta.given_info`) and the answer value (`meta.groundtruth`). Compare
    each with what CLadder's own generator produced with the library (09 run): raw values
    and answer values for exact equality, texts for identity. Questions are matched to a
    generated question by model id, query type and the meta flags they share."""
    per = collections.defaultdict(collections.Counter)
    for q in data.load_questions():
        mt = q['meta']
        qt = mt['query_type']
        if qt not in data.NUMERIC_TYPES or 'model_id' not in mt:
            continue
        c = per[f"{mt['graph_id']}/{qt}"]
        c['questions'] += 1
        r = lib.get((mt['model_id'], qt))
        if r is None:
            c['no_library_line'] += 1
            continue
        c['given_values_bit_identical'] += r['given_info_values'] == mt.get('given_info')
        c['given_text_identical'] += r['given_info_text'] == q['given_info']
        flags = {k: mt[k] for k in ('treated', 'polarity', 'result', 'baseline') if k in mt}
        hits = [e for e in r['questions'] if all(e['meta'].get(k) == v for k, v in flags.items())]
        c['matched_by_flags'] += bool(hits)
        if 'groundtruth' in mt:
            c['with_stored_value'] += 1
            c['stored_value_bit_identical'] += any(e['meta'].get('groundtruth') == mt['groundtruth'] for e in hits)
        c['question_and_answer_text_identical'] += any(
            e['question'] == q['question'] and e['answer'] == q['answer'] for e in hits)
    totals = collections.Counter()
    for c in per.values():
        totals.update(c)
    return {'per_graph_and_type': {k: dict(v) for k, v in sorted(per.items())}, 'totals': dict(totals),
            'source': str(data.QUESTIONS)}


def witness_check(idx: data.ModelIndex, tag: str, lib_path=None, wdir=None) -> dict:
    """Every witness file of one reading ('gen' or 'exact'), judged with the library's numbers
    (12 run): does CLadder's own code print the item's numbers for the witness model, and
    does its answer value give the witness's stated label under CLadder's rule? For exact
    witnesses the result is split by whether the reading changes that (query type, graph)
    pair (comp.affected): where it does not, the exact witness also stands for the
    generator-faithful reading, so the library must accept it. `lib_path` and `wdir` default
    to the development run's files."""
    lib_path = Path(lib_path) if lib_path is not None else WITNESS_LIB[tag]
    wdir = Path(wdir) if wdir is not None else WITNESS_DIR[tag]
    per = collections.defaultdict(collections.Counter)
    changed_detail = collections.defaultdict(collections.Counter)
    worst = {'max_abs_printed_value_diff': 0.0, 'max_abs_answer_value_diff': 0.0}
    failures = []
    files_seen = []
    with open(lib_path, encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            files_seen.append(r['file'])
            w = json.loads((wdir / r['file']).read_text(encoding='utf-8'))
            qt = r['query_type']
            aff = comp.affected(qt, idx.model(w['released_model_id']))
            changed = aff['render'] or aff['estimand']
            group = f"{w['class']}/{r['graph_id']}/{qt}" + ('' if tag == 'gen' else
                                                            ('/reading-changes-pair' if changed else '/reading-same'))
            c = per[group]
            c['witnesses'] += 1
            vals = library_values(r)
            printed_ok = r['printed_percent'] == w['prompt_numbers']
            treated = [v for v in r['values'] if v.get('treated', True)]
            v_lib = treated[0]['groundtruth']
            label_ok = engine.answer(qt, v_lib, w['polarity']) == w['witness_label']
            if tag == 'gen' or not changed:
                worst['max_abs_printed_value_diff'] = max(worst['max_abs_printed_value_diff'], max(
                    abs(a - b) for a, b in zip(vals, w['witness_rendered_values'])))
                worst['max_abs_answer_value_diff'] = max(worst['max_abs_answer_value_diff'],
                                                         abs(v_lib - w['witness_value']))
            c['library_prints_the_item_numbers'] += printed_ok
            c['library_label_equals_witness_label'] += label_ok
            c['accepted_by_library'] += printed_ok and label_ok
            if tag == 'exact' and changed:
                kind = 'other-label' if w['witness_label'] != w['key_label'] else 'key-label'
                d = changed_detail[f"{r['graph_id']}/{qt}/{w['support_reading']}/{kind}"]
                d['witnesses'] += 1
                d['library_prints_the_item_numbers'] += printed_ok
                d['accepted_by_library'] += printed_ok and label_ok
            if (tag == 'gen' or not changed) and not (printed_ok and label_ok):
                failures.append({'file': r['file'], 'printed': r['printed_percent'],
                                 'prompt_numbers': w['prompt_numbers'], 'library_value': v_lib,
                                 'witness_value': w['witness_value']})
    totals = collections.Counter()
    for k, c in per.items():
        totals.update({(f'{k.rsplit("/", 1)[1]}:' if tag == 'exact' else '') + kk: v for kk, v in c.items()})
    return {'per_class_graph_type': {k: dict(v) for k, v in sorted(per.items())}, 'totals': dict(totals),
            'exact_witnesses_on_changed_pairs_by_support_and_label': {k: dict(v) for k, v in sorted(changed_detail.items())},
            **worst, 'failures_where_the_library_must_accept': failures, 'source': str(lib_path),
            'files_run_through_the_library': files_seen}


class Replica:
    """Shown values of a released model under one reading, memoised per conditional."""

    def __init__(self, idx: data.ModelIndex):
        self.idx = idx
        self.cache = {}

    def values(self, mid: int, qt: str, how: str):
        mm = self.idx.meta[mid]
        qs = shown.quantities(qt, mm['structure'])
        if qs is None:
            return None, None
        m = self.idx.model(mid)
        comp_ = 'exact' if how == 'exact' else 'gen'
        base = comp.cond_fn(comp_, fast=(how == 'fast'))

        def cond(model, var, ev):
            key = (mid, how, var, tuple(sorted(ev.items())))
            if key not in self.cache:
                self.cache[key] = model.cond(var, **ev) if base is None else base(model, var, ev)
            return self.cache[key]

        return [q.label for q in qs], shown.render(m, qs, cond)


def _stat():
    return {'n': 0, 'max_abs_lib_gen': 0.0, 'max_abs_lib_fast': 0.0, 'max_abs_lib_exact': 0.0,
            'pct_lib_eq_gen': 0, 'pct_lib_eq_fast': 0, 'pct_lib_eq_exact': 0}


def _add(s, lib, rep):
    s['n'] += 1
    for how in READINGS:
        d = abs(lib - rep[how])
        s[f'max_abs_lib_{how}'] = max(s[f'max_abs_lib_{how}'], d)
        s[f'pct_lib_eq_{how}'] += engine.pct_int(lib) == engine.pct_int(rep[how])


def main():
    t0 = time.time()
    idx = data.ModelIndex(data.load_meta())
    rep = Replica(idx)
    lib = {}
    sanity = collections.Counter()
    with open(LIB, encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            lib[(r['model_id'], r['query_type'])] = r
    # ---- 1. sanity: the text percentages are the raw values formatted with '.0%' ---------
    for (mid, qt), r in lib.items():
        vals = library_values(r)
        sanity['lines'] += 1
        sanity['text_percents_equal_formatted_values'] += [engine.pct_int(v) for v in vals] == r['printed_percent']
        sanity['labels_reproduce_background'] += r['labels_reproduce_background']
        if qt in shown.TERMS:
            terms = shown.TERMS[qt].get(idx.meta[mid]['structure'])
            if terms is not None:
                sanity['estimand_terms_checked'] += 1
                sanity['estimand_terms_same_order'] += ([_norm_term(k) for k in r['given_info_values']]
                                                       == [_norm_term(t) for t in terms])
    print(dict(sanity), f'{time.time() - t0:.0f}s', flush=True)

    # ---- 2. model level: every released Bernoulli model and numeric query type -----------
    model_level = collections.defaultdict(_stat)
    pairs = collections.Counter()
    lib_rep = {}
    for (mid, qt), r in sorted(lib.items()):
        g = idx.meta[mid]['graph_id']
        labels, gen = rep.values(mid, qt, 'gen')
        if labels is None:
            pairs['library_prints_but_checker_has_no_shown_list'] += 1
            continue
        vals = library_values(r)
        if len(vals) != len(labels):
            pairs['length_mismatch'] += 1
            continue
        pairs['compared'] += 1
        _, fast = rep.values(mid, qt, 'fast')
        _, ex = rep.values(mid, qt, 'exact')
        lib_rep[(mid, qt)] = (labels, vals, gen, fast, ex)
        for i, lab in enumerate(labels):
            _add(model_level[f'{g}/{qt}/{lab}'], vals[i], {'gen': gen[i], 'fast': fast[i], 'exact': ex[i]})
    for mid, mm in idx.meta.items():
        if mm['equation_type'] != 'bernoulli':
            continue
        for qt in ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation', 'exp_away'):
            if qt == 'exp_away' and mm['graph_id'] != 'collision':
                continue  # shown.quantities does not restrict exp_away by graph; CLadder asks it on collision only
            if shown.quantities(qt, mm['structure']) is not None and (mid, qt) not in lib:
                pairs[f'checker_shows_but_library_failed:{mm["graph_id"]}/{qt}'] += 1
    print(dict(pairs), f'{time.time() - t0:.0f}s', flush=True)

    # ---- 3. item level: every numeric item of the development file ----------------------
    csv = data.load_items().set_index('id')
    by_sgb = collections.defaultdict(list)
    for mid, mm in idx.meta.items():
        if mm['equation_type'] == 'bernoulli':
            by_sgb[(mm['story_id'], mm['graph_id'])].append(mid)
    item_q = collections.defaultdict(_stat)
    item_q_csv = collections.defaultdict(collections.Counter)
    per_graph = collections.defaultdict(collections.Counter)
    by_story_type = collections.defaultdict(collections.Counter)
    disagreements = []
    exact_differs = {'all_candidates': [], 'first_candidate': []}
    n_items = 0
    with open(ITEMS, encoding='utf-8') as f:
        for line in f:
            it = json.loads(line)
            qt, g = it['query_type'], it['graph_id']
            if qt not in data.NUMERIC_TYPES:
                continue
            n_items += 1
            nums = it['numbers']
            mp = it['mapping']
            used = [mp['model_id']] if mp['model_id'] is not None else list(mp['candidates'])
            prompt = csv.loc[it['item_id'], 'prompt']
            pg = per_graph[f'{g}/{qt}']
            pg['items'] += 1
            # mapping without our replica: which background-matching models print the numbers?
            cands = [mid for mid in by_sgb[(it['story_id'], g)]
                     if prompt.startswith(idx.meta[mid]['background'] + ' ')]
            lib_hits = sorted(mid for mid in cands
                              if (mid, qt) in lib and lib[(mid, qt)]['printed_percent'] == nums)
            gen_hits = sorted(mid for mid in cands if (mid, qt) in lib_rep
                              and [engine.pct_int(v) for v in lib_rep[(mid, qt)][2]] == nums)
            pg['library_hits_equal_replica_hits'] += lib_hits == gen_hits
            pg['library_prints_numbers_all_used_models'] += all(
                (mid, qt) in lib and lib[(mid, qt)]['printed_percent'] == nums for mid in used)
            pg['replica_prints_numbers_all_used_models'] += all(
                (mid, qt) in lib_rep and [engine.pct_int(v) for v in lib_rep[(mid, qt)][2]] == nums for mid in used)
            ex_all = all([engine.pct_int(v) for v in lib_rep[(mid, qt)][4]] == nums for mid in used)
            ex_first = [engine.pct_int(v) for v in lib_rep[(used[0], qt)][4]] == nums
            pg['exact_prints_numbers_all_used_models'] += ex_all
            if not ex_all:
                exact_differs['all_candidates'].append(it['item_id'])
            if not ex_first:
                exact_differs['first_candidate'].append(it['item_id'])
            # the whole prompt text, as CLadder's own generator writes it
            text_ok = False
            for mid in used:
                r = lib.get((mid, qt))
                if r is None:
                    continue
                head = idx.meta[mid]['background'] + ' ' + r['given_info_text'] + ' '
                if any(head + q['question'] == prompt for q in r['questions']):
                    text_ok = True
            lab_ok = all(lib[(mid, qt)]['labels_reproduce_background'] for mid in used if (mid, qt) in lib)
            pg['library_text_equals_prompt'] += text_ok
            pg['labels_reproduce_background'] += lab_ok
            by_story_type[it['question_property']]['items'] += 1
            by_story_type[it['question_property']]['library_text_equals_prompt'] += text_ok
            by_story_type[it['question_property']]['labels_reproduce_background'] += lab_ok
            # per printed quantity: an item counts as agreeing when every model it maps to agrees
            labels = lib_rep[(used[0], qt)][0]
            for i, lab in enumerate(labels):
                key = f'{g}/{qt}/{lab}'
                s = item_q[key]
                s['n'] += 1
                ok = collections.Counter()
                for mid in used:
                    _, vals, gen, fast, ex = lib_rep[(mid, qt)]
                    p_lib = engine.pct_int(vals[i])
                    rep_i = {'gen': gen[i], 'fast': fast[i], 'exact': ex[i]}
                    for how in READINGS:
                        s[f'max_abs_lib_{how}'] = max(s[f'max_abs_lib_{how}'], abs(vals[i] - rep_i[how]))
                        ok[f'pct_lib_eq_{how}'] += p_lib == engine.pct_int(rep_i[how])
                    ok['lib_pct_eq_csv'] += p_lib == nums[i]
                    ok['gen_pct_eq_csv'] += engine.pct_int(gen[i]) == nums[i]
                    ok['exact_pct_eq_csv'] += engine.pct_int(ex[i]) == nums[i]
                    if p_lib != engine.pct_int(gen[i]):
                        disagreements.append({'item_id': it['item_id'], 'model_id': mid, 'quantity': key,
                                              'library': vals[i], 'replica': gen[i], 'printed': nums[i]})
                for k in ('pct_lib_eq_gen', 'pct_lib_eq_fast', 'pct_lib_eq_exact',
                          'lib_pct_eq_csv', 'gen_pct_eq_csv', 'exact_pct_eq_csv'):
                    item_q_csv[key][k] += ok[k] == len(used)
    for key, c in item_q_csv.items():
        item_q[key].update({k: 0 for k in ('pct_lib_eq_gen', 'pct_lib_eq_fast', 'pct_lib_eq_exact')})
        item_q[key].update(c)
    print(f'items: {n_items}; replica-library percent disagreements: {len(disagreements)}; '
          f'{time.time() - t0:.0f}s', flush=True)

    totals = collections.Counter()
    for c in per_graph.values():
        totals.update(c)
    summary = {
        'what': 'Printed percentages under the generator-faithful reading: CLadder own code with '
                'pomegranate 0.14.8 (library) versus the BP replica in comp.py (gen: bp.faithful_cond, '
                'used to judge witnesses; fast: bp.fast_gen_cond, used inside searches) and exact enumeration.',
        'inputs': {'library_lines': str(LIB), 'items': str(ITEMS), 'csv_sha256_expected': data.CSV_SHA256},
        'sanity': dict(sanity),
        'model_level_pairs': dict(pairs),
        'model_level_by_quantity': dict(sorted(model_level.items())),
        'model_level_highlight': {k: model_level[k] for k in HIGHLIGHT},
        'items_numeric': n_items,
        'items_by_graph_and_type': {k: dict(v) for k, v in sorted(per_graph.items())},
        'items_totals': dict(totals),
        'items_by_quantity': {k: dict(v) for k, v in sorted(item_q.items())},
        'items_highlight': {k: dict(item_q[k]) for k in HIGHLIGHT},
        'items_where_exact_rendering_differs': {k: {'n': len(v), 'ids': v} for k, v in exact_differs.items()},
        'replica_library_percent_disagreements': disagreements,
    }
    summary['verdict'] = {
        'replica_equals_library_on_every_printed_percent_items': not disagreements,
        'replica_equals_library_on_every_printed_percent_models': all(
            s['pct_lib_eq_gen'] == s['n'] for s in model_level.values()),
        'fast_form_equals_library_on_every_printed_percent_models': all(
            s['pct_lib_eq_fast'] == s['n'] for s in model_level.values()),
        'max_abs_lib_gen_models': max(s['max_abs_lib_gen'] for s in model_level.values()),
        'max_abs_lib_fast_models': max(s['max_abs_lib_fast'] for s in model_level.values()),
    }
    summary['headline'] = {
        'numeric_items': n_items,
        'items_with_a_replica_library_percent_disagreement': len({d['item_id'] for d in disagreements}),
        'model_query_type_pairs_compared': pairs['compared'],
        'items_library_hits_equal_replica_hits': totals['library_hits_equal_replica_hits'],
        'items_full_prompt_text_reproduced_by_library_run': totals['library_text_equals_prompt'],
        'items_whose_story_labels_reproduce_the_background': totals['labels_reproduce_background'],
        'items_text_check_by_story_type': {k: dict(v) for k, v in sorted(by_story_type.items())},
        'items_exact_rendering_differs_all_candidates': len(exact_differs['all_candidates']),
        'items_exact_rendering_differs_first_candidate': len(exact_differs['first_candidate']),
        'items_exact_rendering_differs_by_pair': {
            k: v['items'] - v['exact_prints_numbers_all_used_models'] for k, v in sorted(per_graph.items())
            if v['items'] != v['exact_prints_numbers_all_used_models']},
        'items_counted_by_one_rule_only': sorted(set(exact_differs['all_candidates'])
                                                 - set(exact_differs['first_candidate'])),
        'max_variables_per_bernoulli_model': max(len(idx.model(mid).order) for mid, mm in idx.meta.items()
                                                 if mm['equation_type'] == 'bernoulli'),
    }
    OUT_SUMMARY.write_text(json.dumps(summary, indent=1), encoding='utf-8')

    # ---- 4. stored keys versus the library (10_keys_lib.py run), and the fixture ----------
    keys_lib = {}
    key_check = collections.defaultdict(collections.Counter)
    with open(KEYS, encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            keys_lib[r['model_id']] = r
            stored = idx.meta[r['model_id']]['groundtruth']
            c = key_check[r['graph_id']]
            c['models'] += 1
            for k, kv in stored.items():
                c['values'] += 1
                c['library_bit_identical'] += r['library'][k] == kv
    key_totals = collections.Counter()
    for c in key_check.values():
        key_totals.update(c)
    summary['stored_model_values_vs_library'] = {'per_graph': {k: dict(v) for k, v in sorted(key_check.items())},
                                                 'totals': dict(key_totals), 'source': str(KEYS)}
    summary['stored_question_values_vs_library'] = question_check(lib)
    summary['generator_faithful_witnesses_vs_library'] = witness_check(idx, 'gen')
    summary['exact_witnesses_vs_library'] = witness_check(idx, 'exact')
    OUT_SUMMARY.write_text(json.dumps(summary, indent=1), encoding='utf-8')
    for t in ('generator_faithful', 'exact'):
        print(f'{t} witnesses vs library:', summary[f'{t}_witnesses_vs_library']['totals'],
              'must-accept failures:', len(summary[f'{t}_witnesses_vs_library']['failures_where_the_library_must_accept']))
    print('stored model values vs library:', dict(key_totals))
    print('stored question values vs library:', summary['stored_question_values_vs_library']['totals'])

    values = {}
    with open(VALUES, encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            values[r['model_id']] = r
    items_by_id = {}
    with open(ITEMS, encoding='utf-8') as f:
        for line in f:
            it = json.loads(line)
            items_by_id[it['item_id']] = it
    picks = []
    # the minimal reproduction: the model behind item 23996 (mediation, P(Y=1))
    repro = items_by_id[23996]['mapping']['model_id']
    picks.append((repro, 'P(Y=1)', 'minimal reproduction (item 23996)'))
    # per graph type: the stored field farthest from exact; plus one loop-free control
    for g in ('confounding', 'mediation', 'IV', 'arrowhead', 'frontdoor', 'diamond', 'diamondcut', 'chain'):
        best = None
        for mid, r in values.items():
            if r['graph_id'] != g:
                continue
            for k, kv in r['key'].items():
                d = abs(r['exact'][k] - kv)
                if best is None or d > best[0]:
                    best = (d, mid, k)
        picks.append((best[1], best[2], f'{g}: largest |exact - key|'))
    fx_models = []
    for mid, field, why in picks:
        r = values[mid]
        assert r['pom'][field] == keys_lib[mid]['library'][field]  # the two library runs agree
        fx_models.append({'model_id': mid, 'graph_id': r['graph_id'], 'field': field, 'why': why,
                          'library_value': keys_lib[mid]['library'][field],
                          'exact_value_mechanism': r['exact'][field]})
    fx_items = []
    want = []  # the first item (by id) whose exact rendering differs, for each affected pair
    for g, qt in (('IV', 'ate'), ('arrowhead', 'ate'), ('arrowhead', 'ett'), ('arrowhead', 'marginal')):
        for iid in sorted(exact_differs['all_candidates']):
            it = items_by_id[iid]
            if it['graph_id'] == g and it['query_type'] == qt and it['mapping']['model_id'] is not None:
                want.append(iid)
                break
    for iid in want:
        it = items_by_id[iid]
        mid = it['mapping']['model_id']
        labels, vals, gen, fast, ex = lib_rep[(mid, it['query_type'])]
        fx_items.append({'item_id': iid, 'graph_id': it['graph_id'], 'query_type': it['query_type'],
                         'model_id': mid, 'quantities': labels, 'csv_numbers': it['numbers'],
                         'library_printed_percent': lib[(mid, it['query_type'])]['printed_percent'],
                         'library_values': vals,
                         'exact_printed_percent': [engine.pct_int(v) for v in ex]})
    fixture = {
        'what': 'Values saved from running CLadder own code with pomegranate 0.14.8 '
                '(mechanism/scripts/02_recompute.py and 09_prompt_numbers_lib.py); read by tests/test_library.py, '
                'which imports no library.',
        'models': fx_models,
        'items': fx_items,
    }
    OUT_FIXTURE.write_text(json.dumps(fixture, indent=1), encoding='utf-8')

    # ---- console report -------------------------------------------------------------------
    print('\nmodel level, highlighted quantities (n, percent agreement library=replica, max |library - replica|, '
          'percent agreement library=exact):')
    for k in HIGHLIGHT:
        s = model_level[k]
        print(f'  {k:32s} n={s["n"]:4d} lib=gen {s["pct_lib_eq_gen"]:4d} max {s["max_abs_lib_gen"]:.2e} '
              f'lib=fast {s["pct_lib_eq_fast"]:4d} lib=exact {s["pct_lib_eq_exact"]:4d}')
    print('\nitems by graph/type:')
    for k, c in sorted(per_graph.items()):
        print(f'  {k:24s}', dict(c))
    print('\nitems, highlighted quantities:')
    for k in HIGHLIGHT:
        s = item_q[k]
        print(f'  {k:32s} n={s["n"]:4d} lib=gen {s["pct_lib_eq_gen"]:4d} lib=csv {s.get("lib_pct_eq_csv", 0):4d} '
              f'exact=csv {s.get("exact_pct_eq_csv", 0):4d} max |lib-gen| {s["max_abs_lib_gen"]:.2e}')
    print('\nverdict', summary['verdict'])
    print('items where exact rendering differs:', {k: len(v) for k, v in exact_differs.items()})
    print('fixture models:', [(m['model_id'], m['field']) for m in fx_models])
    print('fixture items:', [i['item_id'] for i in fx_items])
    print(f'done in {time.time() - t0:.0f}s -> {OUT_SUMMARY.name}, {OUT_FIXTURE.name}')


def check_confirm(confirm_dir) -> dict:
    """PROTOCOL-draft.md, section 6, step 4, for the confirmatory run (run_confirm.py output
    folder `confirm_dir`): after 12_witnesses_lib.py has run every witness of the folder through
    CLadder's own code with the pinned library, the library must print the item's numbers and
    give the stated label for every generator-faithful witness, and for every exact-reading
    witness of a (type, graph) pair that the reading does not change. Every witness file must
    have been run. Writes <confirm_dir>/library/library-check.json."""
    confirm_dir = Path(confirm_dir)
    idx = data.ModelIndex(data.load_meta())
    out = {}
    for tag in ('gen', 'exact'):
        wdir = confirm_dir / 'witnesses' / 'gen' if tag == 'gen' else confirm_dir / 'witnesses'
        r = witness_check(idx, tag, confirm_dir / 'library' / f'12_witnesses_lib_{tag}.jsonl', wdir)
        files = sorted(p.name for p in wdir.glob('*.json'))
        seen = r.pop('files_run_through_the_library')
        r['witness_files'] = len(files)
        r['every_file_run_once'] = sorted(seen) == files
        out[tag] = r
    # an empty or wrong folder must not pass: there is at least one witness file to check
    out['passed'] = (out['gen']['witness_files'] + out['exact']['witness_files'] > 0 and
                     all(out[t]['every_file_run_once'] and not out[t]['failures_where_the_library_must_accept']
                         for t in ('gen', 'exact')))
    (confirm_dir / 'library').mkdir(parents=True, exist_ok=True)
    (confirm_dir / 'library' / 'library-check.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    return out


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--confirm':
        res = check_confirm(sys.argv[2])
        for t in ('gen', 'exact'):
            print(t, 'witnesses:', res[t]['witness_files'], 'every file run once:', res[t]['every_file_run_once'],
                  'must-accept failures:', len(res[t]['failures_where_the_library_must_accept']), res[t]['totals'])
        print('passed:', res['passed'])
        sys.exit(0 if res['passed'] else 1)
    main()
