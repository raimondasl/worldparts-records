"""Re-check EVERY witness file of a builder run with the verifier's independent code
(vcore.py / vchecks.py only; no builder module is imported).

For each file, by its declared reading:
- exact reading, generator definition (witnesses/): in support, prints the prompt with
  exact conditionals, and the generator's estimand computed exactly gives the label;
- generator-faithful reading (witnesses/gen/): in support, prints the prompt through our
  own BP replica, and the generator's estimand computed with BP gives the label;
- textbook definition (witnesses/textbook/): in support, prints the prompt exactly, and
  the textbook natural effect gives the label.

Two modes:
- no arguments: the development run (run_dev.py). Also tallies what CLadder's own
  computation would print for the exact-reading IV witnesses. Writes
  D:/worldparts-data/external/cladder-work/verify/all_witnesses.json and
  verify/out/all_witnesses.json.
- `--confirm DIR [--sealed-dir SEALED]`: the confirmatory run (run_confirm.py, output DIR).
  The sealed prompts lack the question (PROTOCOL-draft.md, section 4), so for every witness
  this code re-derives, with its own functions, everything the witness file states about its
  item: it reads the item's row from the source file named in the witness (the sealed file,
  or in tests a development file in the same format), takes the printed percentages from
  the whole prompt, finds the released models (same story and graph, own BP rendering
  prints the percentages), and recovers the question's direction from the key with its own
  answer rules (section 4, steps 2-4). The witness is accepted only if all of these equal
  what the file says and the model check passes. Writes DIR/verify-all-witnesses.json.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
import vcore as V  # noqa: E402
import vchecks as K  # noqa: E402

OUT = 'D:/worldparts-data/external/cladder-work/verify'
WDIR = Path('D:/worldparts-data/external/cladder-work/dev/witnesses')
SEALED = Path('D:/worldparts-data/external/cladder/confirm-sealed')
HERE = os.path.dirname(os.path.abspath(__file__))


def _accepted(sub, chk, lab):
    if sub == 'gen':
        return chk['in_support'] and chk['renders_bp'] and chk['label_bp'] == lab
    if sub == 'textbook':
        return chk['in_support'] and chk['renders_exact'] and chk.get('label_textbook') == lab
    return chk['in_support'] and chk['renders_exact'] and chk['label_exact'] == lab


def main():
    df, meta = V.load()
    prompts = {int(r.id): r for r in df.itertuples()}
    tally = collections.Counter()
    bad = []
    iv_dev = collections.Counter()
    for fn in sorted(WDIR.rglob('*.json')):
        w = json.loads(fn.read_text(encoding='utf-8'))
        sub = fn.parent.name
        mm = meta[w['released_model_id']]
        row = prompts[w['item_id']]
        nums = V.numbers_after(row.prompt, mm['background'])
        pol = V.polarity(w['query_type'], row.prompt)
        reading = 'own' if w['support_reading'] == 'own-spec' else 'box'
        chk = K.check_model(w['witness_params'], mm, w['query_type'], nums, pol, reading)
        lab = w['witness_for_label']
        ok = _accepted(sub, chk, lab)
        key = f"{sub}|{w['class']}|{w['query_type']}|{w['graph_id']}|{w['support_reading']}"
        tally[key + '|files'] += 1
        tally[key + '|ok'] += bool(ok)
        if not ok:
            bad.append(fn.name)
        if (sub, w['class'], w['query_type'], w['graph_id'], w['support_reading']) == \
                ('witnesses', 'C1', 'ate', 'IV', 'own-spec') and lab != row.label:
            iv_dev[max(abs(a - b) for a, b in zip(chk['ints_bp'], nums))] += 1
    res = {'files': sum(v for k, v in tally.items() if k.endswith('|files')),
           'ok': sum(v for k, v in tally.items() if k.endswith('|ok')),
           'failed_files': bad,
           'by_group': dict(sorted(tally.items())),
           'iv_exact_own_other_label_witnesses_bp_print_max_point_difference': dict(sorted(iv_dev.items()))}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'all_witnesses.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1)
    shutil.copy(os.path.join(OUT, 'all_witnesses.json'), os.path.join(HERE, 'out', 'all_witnesses.json'))
    print(json.dumps({k: v for k, v in res.items() if k != 'by_group'}, indent=1))


# ---------------------------------------------------------------------------
# Confirmatory run
# ---------------------------------------------------------------------------

def _read_source(path: Path) -> dict:
    csv.field_size_limit(1 << 30)
    with open(path, encoding='utf-8', newline='') as f:
        return {row['id']: row for row in csv.DictReader(f)}


class _Items:
    """Own mapping and own direction recovery for the rows named by witness files."""

    def __init__(self, meta):
        self.meta = meta
        self.groups = collections.defaultdict(list)
        for mm in meta:
            if mm['equation_type'] == 'bernoulli':
                self.groups[(mm['story_id'], mm['graph_id'])].append(mm['model_id'])
        self.models, self.rend, self.vals, self.cache = {}, {}, {}, {}

    def model(self, mid):
        if mid not in self.models:
            self.models[mid] = V.M.from_params(self.meta[mid]['params'])
        return self.models[mid]

    def printed(self, mid, qt):
        k = (mid, qt)
        if k not in self.rend:
            spec = V.shown_spec(qt, self.meta[mid]['structure'])
            self.rend[k] = [V.pct(x) for x in V.render(self.model(mid), spec, 'bp')]
        return self.rend[k]

    def value(self, mid, qt):
        k = (mid, qt)
        if k not in self.vals:
            self.vals[k] = V.estimand(qt, self.model(mid), 'bp')
        return self.vals[k]

    def item(self, key, row):
        """(numbers, candidate model ids, recovered polarity or None) for one source row."""
        if key not in self.cache:
            qt = row['query_type']
            nums = [int(x) for x in V._P.findall(row['prompt'])]
            cands = [mid for mid in self.groups[(row['story_id'], row['graph_id'])]
                     if self.printed(mid, qt) == nums]
            dirs = []
            for mid in cands:
                v = self.value(mid, qt)
                fits = [pol for pol in (True, False) if V.answer(qt, v, pol) == row['label'].strip().lower()]
                dirs.append(fits[0] if len(fits) == 1 else None)
            pol = dirs[0] if dirs and None not in dirs and len(set(dirs)) == 1 else None
            self.cache[key] = (nums, cands, pol)
        return self.cache[key]


def check_confirm(confirm_dir, sealed_dir=SEALED, out_json=None) -> dict:
    """Every witness file under confirm_dir/witnesses, re-derived from its source row."""
    confirm_dir, sealed_dir = Path(confirm_dir), Path(sealed_dir)
    with open(V.META, encoding='utf-8') as f:
        meta = json.load(f)
    items = _Items(meta)
    sources = {}
    tally = collections.Counter()
    bad = []
    for fn in sorted((confirm_dir / 'witnesses').rglob('*.json')):
        w = json.loads(fn.read_text(encoding='utf-8'))
        sub = fn.parent.name
        reasons = []
        name = w['source_file']
        if name not in sources:
            sources[name] = _read_source(sealed_dir / name)
        row = sources[name].get(str(w['source_id']))
        if row is None:
            reasons.append('source row not found')
        else:
            qt = row['query_type']
            nums, cands, pol = items.item((name, str(w['source_id'])), row)
            if row['prompt'] != w.get('prompt'):
                reasons.append('prompt differs from the source row')
            if qt != w['query_type'] or row['graph_id'] != w['graph_id'] or row['story_id'] != w['story_id']:
                reasons.append('type, graph or story differs')
            if row['label'].strip().lower() != w['key_label']:
                reasons.append('key label differs')
            if nums != w['prompt_numbers']:
                reasons.append('printed numbers differ')
            if sorted(cands) != sorted(w['candidate_model_ids']) or w['released_model_id'] not in cands:
                reasons.append('released models differ')
            if pol is None or pol != w['polarity']:
                reasons.append('direction differs or not identified')
            if not reasons:
                reading = 'own' if w['support_reading'] == 'own-spec' else 'box'
                chk = K.check_model(w['witness_params'], meta[w['released_model_id']], qt, nums, pol, reading)
                if not _accepted(sub, chk, w['witness_for_label']):
                    reasons.append('model check failed')
        ok = not reasons
        key = f"{sub}|{w['class']}|{w['query_type']}|{w['graph_id']}|{w['support_reading']}"
        tally[key + '|files'] += 1
        tally[key + '|ok'] += ok
        if not ok:
            bad.append({'file': fn.name, 'reasons': reasons})
    res = {'mode': 'confirm', 'confirm_dir': str(confirm_dir), 'sealed_dir': str(sealed_dir),
           'files': sum(v for k, v in tally.items() if k.endswith('|files')),
           'ok': sum(v for k, v in tally.items() if k.endswith('|ok')),
           'failed_files': bad, 'by_group': dict(sorted(tally.items()))}
    # the number of witness files the run says it wrote (a count only), so that a wrong or
    # incomplete folder cannot read as accepted
    summary = confirm_dir / 'summary.json'
    res['expected_files'] = json.loads(summary.read_text(encoding='utf-8')).get('witness_files') \
        if summary.exists() else None
    res['all_accepted'] = (res['files'] > 0 and res['files'] == res['ok'] and
                           res['expected_files'] in (None, res['files']))
    out_json = Path(out_json) if out_json else confirm_dir / 'verify-all-witnesses.json'
    out_json.write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--confirm', default='', help='output folder of run_confirm.py')
    ap.add_argument('--sealed-dir', default=str(SEALED))
    a = ap.parse_args()
    if a.confirm:
        r = check_confirm(a.confirm, a.sealed_dir)
        print(json.dumps({k: v for k, v in r.items() if k != 'by_group'}, indent=1))
        sys.exit(0 if r['all_accepted'] else 1)
    main()
