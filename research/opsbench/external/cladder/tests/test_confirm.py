"""run_confirm.py, tested on development data only (PROTOCOL-draft.md, section 10, step 1).

Nothing here reads a sealed file. The sealed v1.5 test files hold the development format
without the question sentence (section 4, counts only), so the "pseudo-sealed" rows below
are development rows with their question removed. On them:
- the direction-recovery rule recovers the printed direction on 6,843 numeric items and
  reports "direction not identified" for exactly the other 109 (dev-predictions.json);
- the confirmatory pipeline computes every item exactly as run_dev.py did (items.jsonl and
  the development witness files), with the development settings and with the protocol's;
- its outcome code reproduces the development numbers (dev-summary.json, and the
  direction-recovered shares of dev-predictions.json);
- every witness file it writes re-verifies from the file and its source row alone, and
  through the independent verifier (verify/check_all_witnesses.py, confirm mode);
- the freeze guard accepts an unchanged tree and refuses a changed, missing or extra file.

Set CLADDER_FULL_DEV=1 to also run the whole development file through the protocol
pipeline (about 15 minutes, one process).
"""
import collections
import csv
import importlib.util
import json
import math
import os
import shutil
import subprocess
from pathlib import Path

import pytest

import comp
import data
import engine
import run_confirm as R
import sealed_dedup
import shown
import support
from predictions import ITEMS, recover_direction

HERE = Path(R.__file__).resolve().parent
DEV_WITNESSES = Path('D:/worldparts-data/external/cladder-work/dev/witnesses')
needs_dev = pytest.mark.skipif(not ITEMS.exists(), reason='development items.jsonl not present')

# development items that cover every class: robust C1 (20875 ETT; 19516, 25041 arrowhead),
# IV ATE C1 under the exact reading only (1613), C3 ties (1121, 2390), C2 flips and an
# impossible key (23996, 4218), a direction that cannot be recovered (13292), the loopy
# marginal question (22290; 3547 C1 under the generator-faithful reading), loop-free items
# (1494, 1679), explaining away (1491), ETT on frontdoor (4167), an item with two candidate
# models in development (508), and items whose protocol mapping adds candidates with other
# tables (236, 2828, 3150)
SUBSET = (20875, 19516, 25041, 2461, 1613, 1121, 2390, 23996, 4218, 13292, 22290, 3547, 236, 2828, 3150,
          4, 7, 100, 508, 1491, 1494, 1679, 4167)


def pseudo_sealed(rows):
    """Development rows in the sealed v1.5 test files' format: no question sentence."""
    out = []
    for r in rows:
        r2 = dict(r)
        r2['prompt'] = data.split_question(r['prompt'])[0]
        r2['question_property'] = None
        out.append(r2)
    return out


def write_csv(path, rows):
    cols = [c for c in R.COLUMNS if c != 'question_property']
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r[c] for c in cols})


def same(a, b, path=''):
    """Deep equality that treats NaN as equal to NaN."""
    if isinstance(a, dict) and isinstance(b, dict):
        assert set(a) == set(b), (path, sorted(set(a) ^ set(b)))
        for k in a:
            same(a[k], b[k], f'{path}.{k}')
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            same(x, y, f'{path}[{i}]')
    elif isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        pass
    else:
        assert a == b, (path, a, b)


def strip_box_c3(pc):
    """A per-model record without the any-value C3 fields that only the confirmatory run adds."""
    pc = json.loads(json.dumps(pc))
    pc.pop('c3_box_reading', None)
    (pc.get('gen') or {}).pop('c3_box_reading', None)
    return pc


@pytest.fixture(scope='module')
def dev_rows():
    return R.read_rows(data.CSV)


@pytest.fixture(scope='module')
def dev_items():
    if not ITEMS.exists():
        pytest.skip('development items.jsonl not present')
    return {json.loads(l)['item_id']: json.loads(l) for l in ITEMS.read_text(encoding='utf-8').splitlines() if l.strip()}


@pytest.fixture(scope='module')
def mapper():
    return sealed_dedup.Mapper()


# ---------------------------------------------------------------------------
# The freeze guard (protocol section 2, "Scripts")
# ---------------------------------------------------------------------------

def _copy_tree(dst: Path):
    for p in HERE.rglob('*.py'):
        if '__pycache__' in p.parts:
            continue
        q = dst / p.relative_to(HERE)
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, q)


def _write_freeze(root: Path):
    lines = [f'100644 blob {R.git_blob_id(p)}\t{p.relative_to(root).as_posix()}'
             for p in sorted(root.rglob('*.py')) if '__pycache__' not in p.parts]
    (root / 'FREEZE-HASHES.txt').write_bytes(('\n'.join(lines) + '\n').encode('utf-8'))


def test_blob_ids_equal_git_hash_object():
    files = sorted(p for p in HERE.rglob('*.py') if '__pycache__' not in p.parts)
    try:
        res = subprocess.run(['git', 'hash-object', '--'] + [str(p) for p in files], cwd=HERE,
                             capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        pytest.skip('git not available')
    assert res.stdout.split() == [R.git_blob_id(p) for p in files]
    # two files have Windows line endings; their ids still match git's
    crlf = [p for p in files if b'\r\n' in p.read_bytes()]
    assert crlf


def test_freeze_guard_accepts_unchanged_and_refuses_changes(tmp_path):
    _copy_tree(tmp_path)
    _write_freeze(tmp_path)
    assert R.freeze_problems(tmp_path) == []
    assert R.require_freeze(tmp_path) == len(R.read_freeze(tmp_path / 'FREEZE-HASHES.txt'))
    f = tmp_path / 'engine.py'
    original = f.read_bytes()
    f.write_bytes(original.replace(b'CUT = 0.005', b'CUT = 0.0051'))
    assert R.freeze_problems(tmp_path) == ['changed: engine.py']
    with pytest.raises(SystemExit) as e:
        R.require_freeze(tmp_path)
    assert e.value.code == 3
    f.write_bytes(original + b'\r\n')  # a line ending is a change too
    assert R.freeze_problems(tmp_path) == ['changed: engine.py']
    f.write_bytes(original)
    (tmp_path / 'verify' / 'extra.py').write_text('x = 1\n', encoding='utf-8')
    assert R.freeze_problems(tmp_path) == ['not in the freeze list: verify/extra.py']
    (tmp_path / 'verify' / 'extra.py').unlink()
    (tmp_path / 'tests' / 'test_engine.py').unlink()
    assert R.freeze_problems(tmp_path) == ['missing: tests/test_engine.py']
    (tmp_path / 'FREEZE-HASHES.txt').unlink()
    assert R.freeze_problems(tmp_path) == ['FREEZE-HASHES.txt is missing']


def test_command_line_refuses_without_the_freeze_or_without_unseal():
    """Never opens a sealed file: either the freeze check stops it, or the missing --unseal."""
    if R.FREEZE_FILE.exists():
        assert R.freeze_problems() == [], 'this tree does not match FREEZE-HASHES.txt'
        assert R.main(['--check-freeze']) == 0
        assert R.main([]) == 2
    else:
        with pytest.raises(SystemExit) as e:
            R.main([])
        assert e.value.code == 3


# ---------------------------------------------------------------------------
# Direction recovery and deduplication on the development file
# ---------------------------------------------------------------------------

@needs_dev
def test_direction_recovered_on_development_file(dev_rows, mapper):
    """Protocol mapping and the section-4 rule, on development rows without their question:
    the printed direction on every item where the rule identifies one, and 'direction not
    identified' for exactly the 109 items of dev-predictions.json."""
    st = R.Settings(collapse_units=False, file_codes={})
    rows_out, units, counts, meta = R.build_units([('dev.csv', pseudo_sealed(dev_rows))], mapper, None, st,
                                                  R.GenValues(mapper.idx))
    status = collections.Counter(r['status'] for r in rows_out)
    assert status == {'unit': 6843, 'direction-not-identified': 109, 'non-numeric': 10112 - 6952}
    lost = sorted(int(r['id']) for r in rows_out if r['status'] == 'direction-not-identified')
    pred = json.loads(R.DEV_PREDICTIONS.read_text(encoding='utf-8'))['direction_recovery']
    assert lost == pred['not_identified_item_ids']
    printed = {int(r['id']): data.parse_prompt(r['prompt'], r['query_type'], None).polarity
               for r in dev_rows if r['query_type'] in data.NUMERIC_TYPES}
    assert len(units) == 6843
    assert all(u['polarity'] == printed[u['item_id']] for u in units)
    assert all(u['polarity'] is not None for u in units)


@needs_dev
def test_units_collapse_repeated_questions(dev_rows, mapper):
    """One unit per (story, graph, type, printed numbers, direction), counted once."""
    rows = pseudo_sealed(dev_rows)
    st = R.Settings(file_codes={})
    rows_out, units, counts, meta = R.build_units([('dev.csv', rows)], mapper, None, st, R.GenValues(mapper.idx))
    keys = {(r['story_id'], r['graph_id'], r['query_type'], tuple(sealed_dedup.numbers(r['prompt'])))
            for r in rows if r['query_type'] in data.NUMERIC_TYPES}
    assert meta['world_keys_not_duplicate'] == len(keys) == 5666  # section 4: development world keys
    assert sum(len(u['members']) for u in units) == 6843
    assert len({(u['story_id'], u['graph_id'], u['query_type'], tuple(u['numbers']), u['polarity'])
                for u in units}) == len(units)
    assert all(not u.get('label_conflicts') for u in units)


@needs_dev
def test_deduplication_rules(dev_rows, mapper):
    ref = R.DevReference(dev_rows, mapper)
    num = [r for r in dev_rows if r['query_type'] in data.NUMERIC_TYPES]
    r = dict(num[0])
    assert ref.duplicate_rule(r) == 1                                 # identical text
    r2 = dict(r, prompt=data.split_question(r['prompt'])[0])
    assert ref.duplicate_rule(r2) == 2                                # same id, text contained
    unused = str(max(int(x['id']) for x in dev_rows) + 1)
    assert ref.duplicate_rule(dict(r2, id=unused)) == 3               # same story, graph, type, numbers
    nums = sealed_dedup.numbers(r2['prompt'])
    k = nums[0]
    changed = sealed_dedup.PCT.sub(lambda m: f'{(k + 37) % 100}%', r2['prompt'], count=1)
    assert sealed_dedup.numbers(changed)[1:] == nums[1:] and sealed_dedup.numbers(changed)[0] != k
    assert ref.duplicate_rule(dict(r2, id=unused, prompt=changed)) is None
    assert ref.duplicate_rule(dict(r2, id=unused, prompt=changed, query_type='backadj')) is None
    # seen numbers: the same graph, type, numbers, direction and support as a development item
    mids = mapper.models(r['story_id'], r['graph_id'], r['query_type'], nums)
    sig = frozenset(R.support_signature(mapper.idx.meta[m]) for m in mids)
    pol = data.parse_prompt(r['prompt'], r['query_type'], None).polarity
    assert ref.seen_numbers(r['graph_id'], r['query_type'], list(nums), pol, sig)
    assert not ref.seen_numbers(r['graph_id'], r['query_type'], [(k + 37) % 100] + list(nums[1:]), pol, sig)
    # every development row is a duplicate of development data
    rows_out, units, counts, meta = R.build_units([('dev.csv', dev_rows[:300])], mapper, ref, R.Settings(file_codes={}),
                                                  R.GenValues(mapper.idx))
    assert not units
    assert all(x['status'] in ('non-numeric', 'duplicate-rule-1') for x in rows_out)


def test_file_tag_and_unit_ids():
    assert R.file_tag('test-anticommonsense-v1.5.csv') == 'anticommonsense'
    assert R.file_tag('dev-pseudo.csv') == 'dev-pseudo'
    assert sorted(R.FILE_CODE.values()) == [1, 2, 3, 4, 5]
    assert set(R.FILE_CODE) == set(R.SEALED_SHA256) == set(R.SEALED_ROWS) == set(R.CONFIRM_FILES)


# ---------------------------------------------------------------------------
# The pipeline reproduces the development run, item by item
# ---------------------------------------------------------------------------

@pytest.fixture(scope='module')
def dev_mode_run(tmp_path_factory, dev_rows, mapper):
    """The development file's own prompts, the development mapping and the printed direction:
    exactly run_dev.py's inputs."""
    rows = [r for r in dev_rows if int(r['id']) in SUBSET]
    out = tmp_path_factory.mktemp('devmode')
    st = R.Settings(mapping='development', direction='printed', collapse_units=False, c3_box=False, file_codes={})
    S = R.run_pipeline([('full_v1.5_default.csv', rows)], out, st, None, mapper)
    return out, S


@needs_dev
def test_development_settings_reproduce_development_records(dev_mode_run, dev_items):
    out, S = dev_mode_run
    recs = [json.loads(l) for l in (out / 'units.jsonl').read_text(encoding='utf-8').splitlines()]
    num = [i for i in SUBSET if 'per_model' in dev_items[i]]
    assert sorted(r['item_id'] for r in recs) == sorted(num)
    for r in recs:
        d = dev_items[r['item_id']]
        assert r['numbers'] == d['numbers'] and r['polarity'] == d['polarity'] and r['label'] == d['label']
        same(r['per_model'], d['per_model'], str(r['item_id']))
    assert not S['analysis_errors']


@needs_dev
def test_development_settings_reproduce_development_witnesses(dev_mode_run):
    """Every witness equals the development run's file of the same item, class, reading,
    support, label and model."""
    out, S = dev_mode_run
    files = sorted((out / 'witnesses').rglob('*.json'))
    assert len(files) == S['witness_files'] > 0
    for fn in files:
        w = json.loads(fn.read_text(encoding='utf-8'))
        rel = fn.relative_to(out / 'witnesses').parent
        dev = DEV_WITNESSES / rel / (f"{w['class']}_{w['item_id']}_{w['support_reading']}_"
                                     f"{w['witness_for_label']}_m{w['released_model_id']}.json")
        assert dev.exists(), dev.name
        d = json.loads(dev.read_text(encoding='utf-8'))
        for k in d:
            same(w[k], d[k], f'{fn.name}.{k}')


@pytest.fixture(scope='module')
def protocol_run(tmp_path_factory, dev_rows, mapper):
    """The protocol's settings on development rows without their question, read from a file
    in the sealed files' format."""
    sealed = tmp_path_factory.mktemp('pseudo_sealed')
    rows = pseudo_sealed([r for r in dev_rows if int(r['id']) in SUBSET])
    write_csv(sealed / 'dev-pseudo.csv', rows)
    out = tmp_path_factory.mktemp('protocol')
    S = R.run_pipeline([('dev-pseudo.csv', R.read_rows(sealed / 'dev-pseudo.csv'))], out,
                       R.Settings(collapse_units=False, file_codes={}), None, mapper)
    return out, S, sealed


@needs_dev
def test_protocol_settings_compute_each_candidate_as_development(protocol_run, dev_items):
    """Every candidate model that the development mapping also used gets the identical
    record; the protocol mapping may add candidates (other models of the same story and
    graph that print the same numbers), which run_dev.py's background tie-break removed."""
    out, S, _ = protocol_run
    recs = {r['item_id']: r for r in map(json.loads, (out / 'units.jsonl').read_text(encoding='utf-8').splitlines())}
    status = {int(r['id']): r['status'] for r in map(json.loads, (out / 'rows.jsonl').read_text(encoding='utf-8').splitlines())}
    assert status[13292] == 'direction-not-identified'
    shared = 0
    for i in SUBSET:
        d = dev_items[i]
        if 'per_model' not in d or status[i] != 'unit':
            continue
        r = recs[i]
        mine = {p['model_id']: p for p in r['per_model']}
        assert {p['model_id'] for p in d['per_model']} <= set(mine)
        for p in d['per_model']:
            same(strip_box_c3(mine[p['model_id']]), p, f'{i}/m{p["model_id"]}')
            shared += 1
    assert shared >= 15
    assert any(len(r['per_model']) > len(dev_items[i]['per_model']) for i, r in recs.items())


# ---------------------------------------------------------------------------
# Every witness re-verifies from its file and its source row
# ---------------------------------------------------------------------------

_GEN_CACHE = {}


def reverify(w, sub, src_rows, mapper):
    """test_witnesses.py's check for a confirmatory witness: the row is re-read from the
    source file, the numbers re-parsed, the released models re-mapped, the direction
    re-recovered; then the model is rebuilt and judged under its declared reading."""
    cm, df = w.get('computation', 'exact'), w.get('definition', 'generator')
    assert sub == {('exact', 'generator'): 'witnesses', ('gen', 'generator'): 'gen',
                   ('exact', 'textbook'): 'textbook'}[(cm, df)]
    row = src_rows[w['source_file']][str(w['source_id'])]
    assert row['prompt'] == w['prompt'] and row['label'].strip().lower() == w['key_label']
    qt = row['query_type']
    assert qt == w['query_type'] and row['graph_id'] == w['graph_id']
    nums = list(sealed_dedup.numbers(row['prompt']))
    assert nums == w['prompt_numbers']
    cands = mapper.models(row['story_id'], row['graph_id'], qt, nums)
    assert cands == w['candidate_model_ids'] and w['released_model_id'] in cands
    vals = []
    for m in cands:
        if (m, qt) not in _GEN_CACHE:
            _GEN_CACHE[(m, qt)] = comp.estimand(qt, mapper.idx.model(m), 'gen')
        vals.append({'gen_value': _GEN_CACHE[(m, qt)]})
    pol = recover_direction({'query_type': qt, 'label': row['label'].strip().lower(), 'per_model': vals})
    assert pol is not None and pol == w['polarity']
    mm = mapper.idx.meta[w['released_model_id']]
    m = engine.Model.from_params(w['witness_params'])
    assert m.order == mapper.idx.model(w['released_model_id']).order
    qs = shown.quantities(qt, mm['structure'])
    assert [engine.pct_int(x) for x in comp.render(m, qs, cm, fast=False)] == nums
    sup = support.build_support(mm, m, w['support_reading'])
    assert sup.contains(m.flat(), 1e-9), sup.violations(m.flat(), 1e-9)
    val = comp.estimand(qt, m, cm, df, fast=False)
    assert engine.answer(qt, val, pol) == w['witness_label'] == w['witness_for_label']
    assert val == pytest.approx(w['witness_value'], abs=1e-12)


@needs_dev
def test_witnesses_of_the_protocol_run_reverify(protocol_run, mapper):
    out, S, sealed = protocol_run
    files = sorted((out / 'witnesses').rglob('*.json'))
    assert len(files) == S['witness_files'] > 0
    src = {'dev-pseudo.csv': {r['id']: r for r in R.read_rows(sealed / 'dev-pseudo.csv')}}
    seen = set()
    for fn in files:
        w = json.loads(fn.read_text(encoding='utf-8'))
        reverify(w, fn.parent.name, src, mapper)
        seen.add((w.get('computation'), w.get('definition'), w['support_reading'], w['class']))
    # every reading, definition, support and class occurs
    assert {('exact', 'generator'), ('gen', 'generator'), ('exact', 'textbook')} <= {(a, b) for a, b, _, _ in seen}
    assert {'own-spec', 'box'} <= {c for _, _, c, _ in seen} and {'C1', 'C3'} <= {d for _, _, _, d in seen}


def _verifier():
    spec = importlib.util.spec_from_file_location('check_all_witnesses', HERE / 'verify' / 'check_all_witnesses.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@needs_dev
def test_independent_verifier_accepts_the_protocol_run(protocol_run):
    out, S, sealed = protocol_run
    res = _verifier().check_confirm(out, sealed, out / 'verify-all-witnesses.json')
    assert res['files'] == S['witness_files'] > 0
    assert res['all_accepted'], res['failed_files'][:5]


@needs_dev
def test_independent_verifier_rejects_a_tampered_witness(protocol_run, tmp_path):
    out, S, sealed = protocol_run
    t = tmp_path / 'tampered'
    shutil.copytree(out / 'witnesses', t / 'witnesses')
    fn = sorted((t / 'witnesses').glob('C1_*.json'))[0]
    w = json.loads(fn.read_text(encoding='utf-8'))
    w['polarity'] = not w['polarity']
    fn.write_text(json.dumps(w), encoding='utf-8')
    res = _verifier().check_confirm(t, sealed, t / 'v.json')
    assert not res['all_accepted'] and [f['file'] for f in res['failed_files']] == [fn.name]


CONFIRM_FINISHED = R.OUT / 'run-finished.json'


@pytest.mark.skipif(not CONFIRM_FINISHED.exists(), reason='the confirmatory run has not happened')
def test_confirmatory_witnesses_reverify(mapper):
    """Step 5 of section 10: every witness of the confirmatory run re-verifies from its file and
    its sealed source row. Runs only after the confirmatory run (it reads the sealed files)."""
    files = sorted((R.OUT / 'witnesses').rglob('*.json'))
    src = {name: {r['id']: r for r in R.read_rows(R.SEALED_DIR / name)} for name in R.CONFIRM_FILES}
    for fn in files:
        reverify(json.loads(fn.read_text(encoding='utf-8')), fn.parent.name, src, mapper)
    S = json.loads((R.OUT / 'summary.json').read_text(encoding='utf-8'))
    assert len(files) == S['witness_files']


# ---------------------------------------------------------------------------
# The outcome code reproduces the development numbers
# ---------------------------------------------------------------------------

def _as_units(recs):
    out = []
    for r in recs:
        u = dict(r)
        u.update(unit_id=str(r['item_id']), seen_numbers=False, members=[['dev', r['item_id']]])
        out.append(u)
    return out


@needs_dev
def test_outcomes_reproduce_development_summary(dev_items, idx):
    units = _as_units([r for r in dev_items.values() if 'per_model' in r])
    assert len(units) == 6952
    O = R.outcomes(units, idx, [], {})
    S = json.loads((HERE / 'dev-summary.json').read_text(encoding='utf-8'))
    p = O['primary_robust_c1']
    rc = S['c1_robust_core']
    assert p['eligible_units'] == 3 * 158
    assert p['by_type_and_graph']['ett|confounding']['robust_c1_units'] == len(rc['own-spec']['ett_confounding']) == 29
    assert p['by_type_and_graph']['nde|arrowhead']['robust_c1_units'] == len(rc['own-spec']['arrowhead_nde']) == 18
    assert p['by_type_and_graph']['nie|arrowhead']['robust_c1_units'] == len(rc['own-spec']['arrowhead_nie']) == 19
    assert p['robust_c1_units'] == S['distinct_tables']['c1_robust_core_own']['items'] == 66
    assert p['distinct_tables'] == S['distinct_tables']['c1_robust_core_own']['distinct_tables']
    assert p['any_value_support']['robust_c1_units'] == S['distinct_tables']['c1_robust_core_box']['items'] == 99
    assert p['any_value_support']['distinct_tables'] == S['distinct_tables']['c1_robust_core_box']['distinct_tables']
    assert sorted(c['item_id'] for c in p['certificates']) == sorted(
        rc['own-spec']['ett_confounding'] + rc['own-spec']['arrowhead_nde'] + rc['own-spec']['arrowhead_nie'])
    assert p['report_form'] == 'certificates'
    # each reading alone (own settings and any values)
    by = S['c1_by_reading']
    for key, t in p['c1_by_reading_definition_and_support'].items():
        cm, df, sup = key.split('|')
        for pair, v in t.items():
            k = f'{cm}|{df}|{sup}|{pair}'
            assert v['c1_units'] == (by[k]['c1_both_labels_witnessed'] if k in by else 0), k
    # C2
    c2 = O['descriptive_c2']
    assert c2['flips']['units'] == len(S['c2_label_flip_item_ids']) == 38
    assert c2['flips']['distinct_tables'] == S['distinct_tables']['c2_flips']['distinct_tables']
    assert c2['impossible_keys']['units'] == len(S['c2_key_label_outside_prompt_box_item_ids']) == 9
    assert c2['impossible_keys']['distinct_tables'] == S['distinct_tables']['c2_key_outside_prompt_box']['distinct_tables']
    assert c2['flips_by_cut'] == S['c2_flips_by_cut']
    assert c2['report_form'] == 'prevalence'
    mech = c2['pipeline_check_against_mechanism_values']
    if mech['available']:
        assert mech['checked'] == 6952 - 158 and mech['agree'] == mech['checked']
        assert mech['mechanism_flips'] == 38 and not mech['pipeline_fault']
    # C3
    c3o = O['secondary_c3']['own-spec']
    assert c3o['both_readings']['units'] == S['c3_certified_both_readings'] == 340
    assert c3o['exact_reading']['units'] == S['c3_totals_by_reading']['exact']['certified']
    assert c3o['generator_faithful_reading']['units'] == S['c3_totals_by_reading']['gen']['certified']
    assert c3o['exact_reading']['distinct_tables'] == S['distinct_tables']['c3_exact_certified']['distinct_tables']
    assert O['secondary_c3']['literal_contradictions_exact_reading']['units'] == \
        S['distinct_tables']['literal_contradictions_exact']['items']
    # internal negative controls
    nc = O['internal_negative_controls']
    assert nc['loop_free_graphs_c2_flips']['passed'] and nc['identified_types_with_a_c1_analysis']['passed']


@needs_dev
def test_outcomes_reproduce_development_predictions_with_recovered_direction(dev_items, idx):
    pred = json.loads(R.DEV_PREDICTIONS.read_text(encoding='utf-8'))
    lost = set(pred['direction_recovery']['not_identified_item_ids'])
    units = _as_units([r for r in dev_items.values() if 'per_model' in r and r['item_id'] not in lost])
    assert len(units) == 6843
    O = R.outcomes(units, idx, [], {})
    P = pred['direction_recovered']
    p = O['primary_robust_c1']
    assert (p['robust_c1_units'], p['eligible_units']) == (P['robust_c1_eligible_types']['k'], P['robust_c1_eligible_types']['n'])
    for pair, key in (('ett|confounding', 'robust_c1_ett_confounding'), ('nde|arrowhead', 'robust_c1_nde_arrowhead'),
                      ('nie|arrowhead', 'robust_c1_nie_arrowhead')):
        t = p['by_type_and_graph'][pair]
        assert (t['robust_c1_units'], t['eligible_units']) == (P[key]['k'], P[key]['n'])
    st = p['ett_confounding_by_story_type']
    assert (st['nonsense']['robust_c1_units'], st['nonsense']['eligible_units']) == \
        (P['robust_c1_ett_confounding_nonsense_stories']['k'], P['robust_c1_ett_confounding_nonsense_stories']['n'])
    assert (st['other']['robust_c1_units'], st['other']['eligible_units']) == \
        (P['robust_c1_ett_confounding_other_stories']['k'], P['robust_c1_ett_confounding_other_stories']['n'])
    c2 = O['descriptive_c2']
    assert (c2['flips']['units'], c2['units_checkable']) == (P['c2_flips_all_numeric']['k'], P['c2_flips_all_numeric']['n'])
    assert c2['impossible_keys']['units'] == P['c2_impossible_keys_all_numeric']['k']
    assert O['secondary_c3']['own-spec']['both_readings']['units'] == P['c3_both_readings_all_numeric']['k']
    lf = O['internal_negative_controls']['loop_free_graphs_c2_flips']
    assert (lf['units'], lf['flips']) == (P['control_loop_free_items']['n'], P['control_loop_free_items']['c2_flips'])
    D = R.decision_inputs(O, {}, {'passed': True}, {'equal': True})
    assert not D['cladder_null'] and not D['mixed_result'] and not D['any_control_failure']
    assert all(v['outside_development_interval'] is False for v in D['out_of_line_against_development_prediction'].values())


def test_outcomes_report_zeros(idx):
    O = R.outcomes([], idx, [], {})
    assert O['primary_robust_c1']['robust_c1_units'] == 0 and O['primary_robust_c1']['eligible_units'] == 0
    assert O['primary_robust_c1']['report_form'] == 'certificates'
    assert all(v['robust_c1_units'] == 0 for v in O['primary_robust_c1']['by_type_and_graph'].values())
    assert O['descriptive_c2']['flips']['units'] == 0
    assert len(O['descriptive_c2']['flips_by_type_and_graph']) >= 44  # every pair of section 4, zeros included
    D = R.decision_inputs(O, {'x': {'certificates': 0, 'passed': False}}, {'passed': True}, {'equal': True})
    assert D['cladder_null'] and not D['mixed_result'] and not D['any_control_failure']
    # a control that gives no certificate but fails its own check (e.g. items it could not parse) is visible
    assert D['control_own_checks_passed'] == {'x': False}


def test_only_corr2cause_is_a_negative_control(idx):
    """Owner decision 7 (2026-10-12): Reasoning Gym number_sequence is a descriptive external
    measurement, not a control: its task declares no rule space, so its certificates show
    underspecification (VALIDITY-FRAMEWORK class C) and are never a control failure (section 9).
    Corr2Cause stays the negative control: its space is declared, so a certificate there can
    only come from a fault in the code."""
    O = R.outcomes([], idx, [], {})
    rg = {'certificates': 3, 'items': 100, 'passed': True}
    c2c = {'certificates': 0, 'items': 1076, 'passed': True}
    D = R.decision_inputs(O, {'reasoning_gym_number_sequence': rg, 'corr2cause': c2c}, {'passed': True},
                          {'equal': True})
    assert not D['any_control_failure'] and D['control_failure'] == {'corr2cause': False}
    assert D['descriptive_external']['reasoning_gym_number_sequence'] == {'certificates': 3, 'items': 100}
    D = R.decision_inputs(O, {'reasoning_gym_number_sequence': rg, 'corr2cause': dict(c2c, certificates=1)},
                          {'passed': True}, {'equal': True})
    assert D['any_control_failure'] and D['control_failure'] == {'corr2cause': True}


def test_pipeline_with_no_rows(tmp_path, mapper):
    S = R.run_pipeline([('empty.csv', [])], tmp_path, R.Settings(file_codes={}), None, mapper)
    assert S['units'] == 0 and S['outcomes']['primary_robust_c1']['robust_c1_units'] == 0
    assert (tmp_path / 'summary.json').exists()


def test_positive_control_in_process(idx):
    res = R.positive_control(idx)
    assert res['passed'], [k for k, v in res['checks'].items() if not v]
    assert len(res['checks']) == sum(len(v) for v in __import__('c1').NON_IDENTIFIED.values()) + 2
    assert res['errors'] == {}


def test_positive_control_records_an_error_instead_of_stopping_the_run(idx, monkeypatch):
    """The positive control runs after the one-time analysis: an exception other than a failed
    assertion must be recorded as a failed control (section 8: no C1 count is reported), not
    stop the process before outcomes.json is written."""
    import types

    def boom(*a, **k):
        raise RuntimeError('boom')
    fake = types.SimpleNamespace(test_non_identified_pairs_vary=boom, test_identified_formulas=lambda idx, cm: None)
    monkeypatch.setattr(R, '_identification_tests', lambda: fake)
    res = R.positive_control(idx)
    assert res['passed'] is False
    assert res['errors'] and all('RuntimeError: boom' in v for v in res['errors'].values())
    assert not any(v for k, v in res['checks'].items() if k.startswith('non_identified_pair_varies'))
    assert all(v for k, v in res['checks'].items() if k.startswith('identified_formulas'))

    def broken():
        raise ImportError('cannot load')
    monkeypatch.setattr(R, '_identification_tests', broken)
    res = R.positive_control(idx)
    assert res['passed'] is False and res['checks'] == {} and 'ImportError' in res['errors']['module']


# ---------------------------------------------------------------------------
# Distinct hidden tables next to every item count (section 7)
# ---------------------------------------------------------------------------

@needs_dev
def test_distinct_tables_next_to_every_item_count(dev_items, idx):
    """Section 7: "distinct hidden tables next to every item count", breakdowns included."""
    pred = json.loads(R.DEV_PREDICTIONS.read_text(encoding='utf-8'))
    lost = set(pred['direction_recovery']['not_identified_item_ids'])
    units = _as_units([r for r in dev_items.values() if 'per_model' in r and r['item_id'] not in lost])
    for u in units:  # some units flagged, so that the "without seen numbers" counts differ
        u['seen_numbers'] = u['item_id'] % 3 == 0
    O = R.outcomes(units, idx, [], {})
    dt = lambda L: R.distinct_tables(L, idx)  # noqa: E731
    pair_of = lambda u: f"{u['query_type']}|{u['graph_id']}"  # noqa: E731
    unseen = [u for u in units if not u['seen_numbers']]
    robust = [u for u in units if R.robust_c1(u)]
    p = O['primary_robust_c1']
    for qt, g in R.ROBUST_TYPES:
        pair = f'{qt}|{g}'
        sub = [u for u in robust if not u['seen_numbers'] and pair_of(u) == pair]
        assert p['without_seen_numbers']['by_type_and_graph'][pair]['distinct_tables'] == dt(sub)
        hb = [u for u in units if pair_of(u) == pair and R.robust_c1(u, 'box')]
        assert p['any_value_support']['by_type_and_graph'][pair] == len(hb)
        assert p['any_value_support']['distinct_tables_by_type_and_graph'][pair] == dt(hb)
    ett = [u for u in robust if pair_of(u) == 'ett|confounding']
    non = [u for u in ett if u['story_id'].startswith('nonsense')]
    oth = [u for u in ett if not u['story_id'].startswith('nonsense')]
    assert p['ett_confounding_by_story_type']['nonsense']['distinct_tables'] == dt(non) > 0
    assert p['ett_confounding_by_story_type']['other']['distinct_tables'] == dt(oth)
    gk = [u for u in robust if all((pm.get('worked_formula') or {}).get('label_on_displayed_numbers') == u['label']
                                   for pm in u['per_model'])]
    wft = p['worked_formula_on_printed_numbers_distinct_tables']
    assert set(wft) == {'gives_the_key', 'other_label_or_mixed', 'unknown_exact_zero', 'undefined_division_by_zero'}
    assert wft['gives_the_key'] == dt(gk)
    c2 = O['descriptive_c2']
    for pair, v in c2['flips_by_type_and_graph'].items():
        assert v['distinct_tables'] == dt([u for u in units if pair_of(u) == pair and R.c2_flip(u)])
    for c in R.CUTS:
        sub = [u for u in units if all(pm['label_from_exact_by_cut'][str(c)] != pm['label_from_key_by_cut'][str(c)]
                                       for pm in u['per_model'])]
        assert c2['flips_by_cut'][str(c)] == len(sub)
        assert c2['flips_by_cut_distinct_tables'][str(c)] == dt(sub) > 0
    fu = [u for u in unseen if R.c2_flip(u)]
    assert c2['without_seen_numbers']['flips'] == len(fu) < c2['flips']['units']
    assert c2['without_seen_numbers']['flips_distinct_tables'] == dt(fu)
    assert c2['without_seen_numbers']['impossible_keys_distinct_tables'] == dt([u for u in fu if R.c2_impossible(u)])
    assert c2['key_label_outside_rounding_box_any_unit_distinct_tables'] == dt([u for u in units if R.c2_impossible(u)])
    c3o = O['secondary_c3']
    for sup, box in (('own-spec', False), ('box', True)):
        both = [u for u in units if R.c3_certified(u, 'exact', box) and R.c3_certified(u, 'gen', box)]
        for pair, n in c3o[sup]['both_readings_by_type_and_graph'].items():
            sub = [u for u in both if pair_of(u) == pair]
            assert n == len(sub)
            assert c3o[sup]['both_readings_by_type_and_graph_distinct_tables'][pair] == dt(sub)
    bu = [u for u in unseen if R.c3_certified(u, 'exact') and R.c3_certified(u, 'gen')]
    assert c3o['both_readings_without_seen_numbers'] == len(bu)
    assert c3o['both_readings_without_seen_numbers_distinct_tables'] == dt(bu) > 0


# ---------------------------------------------------------------------------
# Deduplication before the label check (section 4; sealed_dedup.py reads no label)
# ---------------------------------------------------------------------------

@needs_dev
def test_deduplication_comes_before_the_label_check(dev_rows, mapper):
    """A row is first tested against development data, as sealed_dedup.py did (it never reads
    the label). A new row whose label is not yes or no is not checkable, but its world key
    still counts in the section-4 comparison."""
    ref = R.DevReference([r for r in dev_rows if int(r['id']) % 2 == 0], mapper)
    num = [r for r in dev_rows if r['query_type'] in data.NUMERIC_TYPES]
    dup = next(r for r in num if int(r['id']) % 2 == 0)
    new = next(r for r in num if int(r['id']) % 2 == 1 and (r['story_id'], r['graph_id'], r['query_type'],
                                                            sealed_dedup.numbers(r['prompt'])) not in ref.world)
    rows = pseudo_sealed([dict(dup, label='maybe'), dict(new, label='maybe')])
    rows_out, units, counts, meta = R.build_units([('f.csv', rows)], mapper, ref, R.Settings(file_codes={}),
                                                  R.GenValues(mapper.idx))
    assert [r['status'] for r in rows_out] == ['duplicate-rule-2', 'label-not-yes-or-no']
    assert not units
    assert meta['world_keys_not_duplicate'] == 1 and meta['world_keys_not_duplicate_and_mapped'] == 1
    assert counts['f.csv']['numeric_label_other'] == 2


# ---------------------------------------------------------------------------
# The input pins are checked before the run counts as started
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not (data.CSV.exists() and data.META.exists()), reason='development inputs not present')
def test_command_line_checks_the_input_pins_before_the_run_starts(tmp_path, monkeypatch):
    """A wrong SHA256SUMS, development file or hidden-parameter pin stops the run before
    run-started.json is written and before any sealed file is opened, so that fixing it needs
    no --rerun-reason (nothing sealed was read)."""
    sealed, out = tmp_path / 'sealed', tmp_path / 'confirm'
    sealed.mkdir()
    (sealed / 'SHA256SUMS').write_text('pseudo\n', encoding='utf-8')
    monkeypatch.setattr(R, 'require_freeze', lambda *a, **k: 0)
    monkeypatch.setattr(R, 'SHA256SUMS_SHA256', '0' * 64)

    def no_read(*a, **k):
        raise AssertionError('a sealed file was opened')
    monkeypatch.setattr(R, 'read_sealed', no_read)
    assert R.main(['--unseal', '--out', str(out), '--sealed-dir', str(sealed)]) == 4
    assert not (out / 'run-started.json').exists()


# ---------------------------------------------------------------------------
# The re-checks of step 5 refuse an empty or incomplete witness folder
# ---------------------------------------------------------------------------

@needs_dev
def test_independent_verifier_refuses_an_empty_or_incomplete_folder(protocol_run, tmp_path):
    """A wrong folder (no witness files) or a missing witness file must not read as accepted."""
    out, S, sealed = protocol_run
    empty = tmp_path / 'empty'
    (empty / 'witnesses').mkdir(parents=True)
    res = _verifier().check_confirm(empty, sealed, empty / 'v.json')
    assert res['files'] == 0 and not res['all_accepted']
    part = tmp_path / 'part'
    shutil.copytree(out / 'witnesses', part / 'witnesses')
    shutil.copyfile(out / 'summary.json', part / 'summary.json')
    sorted((part / 'witnesses').rglob('*.json'))[0].unlink()
    res = _verifier().check_confirm(part, sealed, part / 'v.json')
    assert res['ok'] == res['files'] == S['witness_files'] - 1
    assert res['expected_files'] == S['witness_files'] and not res['all_accepted']


@pytest.mark.skipif(not data.META.exists(), reason='hidden parameters not present')
def test_library_check_refuses_an_empty_folder(tmp_path):
    import lib_prompt_check as L
    (tmp_path / 'witnesses' / 'gen').mkdir(parents=True)
    (tmp_path / 'library').mkdir()
    for tag in ('gen', 'exact'):
        (tmp_path / 'library' / f'12_witnesses_lib_{tag}.jsonl').write_text('', encoding='utf-8')
    res = L.check_confirm(tmp_path)
    assert res['passed'] is False


# ---------------------------------------------------------------------------
# The command line, end to end, on development data in the sealed files' place
# ---------------------------------------------------------------------------

@needs_dev
def test_command_line_end_to_end_on_development_data(tmp_path, monkeypatch, dev_rows):
    """main(['--unseal', ...]) as the confirmatory run calls it, with the sealed folder, the
    pins and the deduplication reference replaced by development data: half of the
    development file is the reference, and rows of the other half, without their question,
    stand in for two sealed files. The freeze guard is replaced (this tree is not frozen
    yet; test_freeze_guard_* tests it), and both controls run on small development inputs."""
    import functools
    import hashlib
    import control_corr2cause
    import control_numseq
    sealed, out = tmp_path / 'sealed', tmp_path / 'confirm'
    sealed.mkdir()
    ref = [r for r in dev_rows if int(r['id']) % 2 == 0]
    cols = list(R.COLUMNS)
    with open(tmp_path / 'reference.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in ref:
            w.writerow({c: r[c] for c in cols})
    odd = [r for r in dev_rows if int(r['id']) % 2 == 1]
    chosen = [r for r in odd if int(r['id']) in SUBSET] + odd[:40]
    names = ('test-first-v1.5.csv', 'test-second-v1.5.csv')
    write_csv(sealed / names[0], pseudo_sealed(chosen[:30]))
    write_csv(sealed / names[1], pseudo_sealed(chosen[20:]))  # ten rows in both files
    (sealed / 'SHA256SUMS').write_text('pseudo\n', encoding='utf-8')
    sha = {n: hashlib.sha256((sealed / n).read_bytes()).hexdigest() for n in names}
    monkeypatch.setattr(R, 'CONFIRM_FILES', names)
    monkeypatch.setattr(R, 'FILE_CODE', {names[0]: 1, names[1]: 2})
    monkeypatch.setattr(R, 'SEALED_SHA256', sha)
    monkeypatch.setattr(R, 'SEALED_ROWS', {names[0]: 30, names[1]: len(chosen) - 20})
    monkeypatch.setattr(R, 'SHA256SUMS_SHA256', hashlib.sha256((sealed / 'SHA256SUMS').read_bytes()).hexdigest())
    monkeypatch.setattr(R, 'DEV_REFERENCE_CSV', tmp_path / 'reference.csv')
    monkeypatch.setattr(R, 'require_freeze', lambda *a, **k: 0)
    monkeypatch.setattr(R, 'FREEZE_FILE', tmp_path / 'reference.csv')
    monkeypatch.setattr(control_numseq, 'EVAL_SETS', {
        'easy': {'seed': 3, 'size': 3, 'params': {'max_complexity': 1}},
        'hard': {'seed': 4, 'size': 3, 'params': {'max_complexity': 1, 'min_terms': 5, 'max_terms': 6}}})
    monkeypatch.setattr(control_corr2cause, 'run', functools.partial(control_corr2cause.run, split='dev.csv'))
    args = ['--unseal', '--out', str(out), '--sealed-dir', str(sealed)]
    assert R.main(args) == 0
    rep = json.loads((out / 'outcomes.json').read_text(encoding='utf-8'))
    S = json.loads((out / 'summary.json').read_text(encoding='utf-8'))
    assert rep['row_counts_equal_section_2'] and rep['units'] > 0 and rep['witnesses_all_verified']
    assert rep['rows_by_status'].get('unit', 0) > rep['units']  # the ten repeated rows join units
    assert any(k.startswith('duplicate-rule-') for k in rep['rows_by_status'])
    D = rep['decision_inputs']
    for k in ('primary_report_form', 'cladder_null', 'mixed_result', 'out_of_line_against_development_prediction',
              'any_control_failure', 'controls_that_did_not_run', 'control_own_checks_passed', 'c2_pipeline_fault',
              'descriptive_external',
              'positive_control_passed', 'dedup_counts_equal_section_4', 'analysis_errors'):
        assert k in D, k
    # the committed inputs that feed the decision rules are recorded by hash at the start
    started = json.loads((out / 'run-started.json').read_text(encoding='utf-8'))
    for name in ('sealed-dedup-counts.json', 'dev-predictions.json'):
        assert started['inputs_sha256'][name] == hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    assert D['controls_that_did_not_run'] == [] and D['positive_control_passed'] and D['analysis_errors'] == 0
    # owner decision 7: Reasoning Gym is never a control failure, only a descriptive count
    assert set(D['control_failure']) == {'corr2cause'}
    assert set(D['descriptive_external']) == {'reasoning_gym_number_sequence'}
    assert set(S['external_controls']) == {'reasoning_gym_number_sequence', 'corr2cause'}
    assert (out / 'controls' / 'corr2cause' / 'summary.json').exists()
    assert (out / 'run-started.json').exists() and (out / 'run-finished.json').exists()
    assert len(list((out / 'witnesses').rglob('*.json'))) == S['witness_files'] > 0
    # the run is done once
    assert R.main(args) == 5


# ---------------------------------------------------------------------------
# Optional: the whole development file through the protocol pipeline
# ---------------------------------------------------------------------------

@pytest.mark.skipif(os.environ.get('CLADDER_FULL_DEV') != '1', reason='set CLADDER_FULL_DEV=1 (about 15 minutes)')
def test_full_development_file_through_the_protocol_pipeline(dev_rows, dev_items, mapper, tmp_path_factory):
    out = Path(os.environ.get('CLADDER_FULL_DEV_OUT') or tmp_path_factory.mktemp('fulldev'))
    S = R.run_pipeline([('dev-pseudo.csv', pseudo_sealed(dev_rows))], out,
                       R.Settings(collapse_units=False, file_codes={}, progress=True), None, mapper)
    assert not S['analysis_errors']
    recs = [json.loads(l) for l in (out / 'units.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(recs) == 6843
    n_shared = 0
    for r in recs:
        d = dev_items[r['item_id']]
        mine = {p['model_id']: p for p in r['per_model']}
        for p in d['per_model']:
            same(strip_box_c3(mine[p['model_id']]), p, f"{r['item_id']}/m{p['model_id']}")
            n_shared += 1
    (out / 'full-dev-check.json').write_text(json.dumps({'units': len(recs), 'shared_candidate_records': n_shared,
                                                         'outcomes': S['outcomes']}, indent=1), encoding='utf-8')
    # the outcomes of the whole pipeline (protocol mapping, recovered direction) equal the
    # direction-recovered predictions of section 7 (dev-predictions.json, block direction_recovered)
    assert S['witnesses_all_verified'] and len(list((out / 'witnesses').rglob('*.json'))) == S['witness_files']
    P = json.loads(R.DEV_PREDICTIONS.read_text(encoding='utf-8'))['direction_recovered']
    O = S['outcomes']
    p = O['primary_robust_c1']
    assert (p['robust_c1_units'], p['eligible_units']) == (P['robust_c1_eligible_types']['k'], P['robust_c1_eligible_types']['n'])
    for pair, key in (('ett|confounding', 'robust_c1_ett_confounding'), ('nde|arrowhead', 'robust_c1_nde_arrowhead'),
                      ('nie|arrowhead', 'robust_c1_nie_arrowhead')):
        t = p['by_type_and_graph'][pair]
        assert (t['robust_c1_units'], t['eligible_units']) == (P[key]['k'], P[key]['n'])
    c2 = O['descriptive_c2']
    assert (c2['flips']['units'], c2['units_checkable']) == (P['c2_flips_all_numeric']['k'], P['c2_flips_all_numeric']['n'])
    assert c2['impossible_keys']['units'] == P['c2_impossible_keys_all_numeric']['k']
    assert O['secondary_c3']['own-spec']['both_readings']['units'] == P['c3_both_readings_all_numeric']['k']
    lf = O['internal_negative_controls']['loop_free_graphs_c2_flips']
    assert (lf['units'], lf['flips']) == (P['control_loop_free_items']['n'], P['control_loop_free_items']['c2_flips'])
    mech = c2['pipeline_check_against_mechanism_values']
    if mech['available']:
        assert mech['agree'] == mech['checked'] > 0 and not mech['pipeline_fault']
