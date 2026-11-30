"""Count-only description of the sealed confirmatory files (run once).

Prints, per file: name, size, whether its sha256 matches SHA256SUMS, the header names
(column names for CSV; field names for JSON records), the row count, the number of
unique item ids, and overlap with the development file by item id and by exact prompt
text (deduplication). Overlap by (model id, query type) is reported only if both files
have those columns. Item text, labels, answers and reasoning are compared inside the
script for deduplication only; nothing but counts and header names is printed.

Usage:
    python sealed_counts.py [--dir SEALED_DIR] [--dev DEV_CSV] [--out OUT_JSON]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

SEALED = Path('D:/worldparts-data/external/cladder/confirm-sealed')
DEV = Path('D:/worldparts-data/external/cladder/full_v1.5_default.csv')
ID_COLS = ('id', 'question_id')
PROMPT_COLS = ('prompt',)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read_csv(p: Path):
    csv.field_size_limit(1 << 30)
    with open(p, encoding='utf-8', newline='') as f:
        r = csv.reader(f)
        header = next(r)
        rows = [row for row in r]
    return header, rows


def col(header, names):
    for n in names:
        if n in header:
            return header.index(n)
    return None


def describe_rows(header, rows, dev):
    out = {'columns': header, 'rows': len(rows)}
    ic, pc = col(header, ID_COLS), col(header, PROMPT_COLS)
    mc, qc = col(header, ('model_id',)), col(header, ('query_type',))
    if ic is not None:
        ids = [r[ic] for r in rows]
        out['id_column'] = header[ic]
        out['unique_ids'] = len(set(ids))
        out['ids_in_dev'] = sum(1 for i in ids if i in dev['ids'])
    else:
        out['unique_ids'] = None
    if pc is not None:
        prompts = [r[pc] for r in rows]
        out['unique_prompts'] = len(set(prompts))
        out['rows_whose_prompt_is_in_dev'] = sum(1 for p in prompts if p in dev['prompts'])
        out['unique_prompts_not_in_dev'] = len(set(prompts) - dev['prompts'])
        if ic is not None:
            out['rows_with_same_id_and_prompt_as_dev'] = sum(
                1 for r in rows if dev['id_prompt'].get(r[ic]) == r[pc])
    if mc is not None and qc is not None and dev['model_query'] is not None:
        out['model_query_pairs_in_dev'] = sum(1 for r in rows if (r[mc], r[qc]) in dev['model_query'])
    else:
        out['model_query_overlap'] = 'not available (column missing in this file or in the development file)'
    return out


def describe_json(p: Path, dev):
    with open(p, encoding='utf-8') as f:
        obj = json.load(f)
    out = {'json_top_level': type(obj).__name__}
    recs = obj if isinstance(obj, list) else (list(obj.values()) if isinstance(obj, dict) else [])
    out['records'] = len(recs)
    if recs and all(isinstance(r, dict) for r in recs):
        fields = sorted({k for r in recs for k in r.keys()})
        out['field_names'] = fields
        idf = next((n for n in ID_COLS if n in fields), None)
        if idf is not None:
            ids = [str(r.get(idf)) for r in recs]
            out['id_field'] = idf
            out['unique_ids'] = len(set(ids))
            out['ids_in_dev'] = sum(1 for i in ids if i in dev['ids'])
        pf = next((n for n in PROMPT_COLS if n in fields), None)
        if pf is not None:
            prompts = [r.get(pf) for r in recs if isinstance(r.get(pf), str)]
            out['unique_prompts'] = len(set(prompts))
            out['records_whose_prompt_is_in_dev'] = sum(1 for x in prompts if x in dev['prompts'])
            out['unique_prompts_not_in_dev'] = len(set(prompts) - dev['prompts'])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=str(SEALED))
    ap.add_argument('--dev', default=str(DEV))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    sealed, devp = Path(a.dir), Path(a.dev)
    h, rows = read_csv(devp)
    ic, pc = col(h, ID_COLS), col(h, PROMPT_COLS)
    mc, qc = col(h, ('model_id',)), col(h, ('query_type',))
    dev = {'ids': {r[ic] for r in rows}, 'prompts': {r[pc] for r in rows},
           'id_prompt': {r[ic]: r[pc] for r in rows},
           'model_query': {(r[mc], r[qc]) for r in rows} if mc is not None and qc is not None else None}
    report = {'development_file': {'name': devp.name, 'rows': len(rows), 'unique_ids': len(dev['ids']),
                                   'unique_prompts': len(dev['prompts']), 'has_model_id_column': mc is not None},
              'files': {}}
    sums = {}
    sp = sealed / 'SHA256SUMS'
    if sp.exists():
        for line in sp.read_text(encoding='utf-8').splitlines():
            parts = line.split()
            if len(parts) == 2:
                sums[parts[1].lstrip('*')] = parts[0]
    union_prompts_v15_tests = set()
    for p in sorted(sealed.iterdir()):
        if p.name == 'SHA256SUMS' or not p.is_file():
            continue
        rec = {'bytes': p.stat().st_size}
        try:
            rec['sha256_matches_SHA256SUMS'] = sums.get(p.name) == sha256(p)
            if p.suffix == '.csv':
                hh, rr = read_csv(p)
                rec.update(describe_rows(hh, rr, dev))
                pci = col(hh, PROMPT_COLS)
                if p.name.startswith('test-') and pci is not None:
                    union_prompts_v15_tests |= {r[pci] for r in rr}
            elif p.suffix == '.json':
                rec.update(describe_json(p, dev))
        except Exception as e:  # never print content: class name only
            rec['error'] = type(e).__name__
        report['files'][p.name] = rec
    report['v1.5_test_files_union'] = {'unique_prompts': len(union_prompts_v15_tests),
                                       'unique_prompts_not_in_dev': len(union_prompts_v15_tests - dev['prompts'])}
    text = json.dumps(report, indent=1)
    print(text)
    if a.out:
        Path(a.out).write_text(text, encoding='utf-8')


if __name__ == '__main__':
    sys.exit(main())
