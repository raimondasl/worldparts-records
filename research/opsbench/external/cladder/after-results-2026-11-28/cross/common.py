"""Shared loaders for the per-task cross-check (read-only on every input).

Inputs (all read, none written):
  AUDIT   third-party per-task verdicts (CC BY 4.0), read as data only
  MAIN    CLadder main file, our pinned copy
  DEV     our full main-file run of 2026-10-08 (one record per question)
  LISTS   our three lists
  PRED    dev-predictions.json (direction recovery on the main file)
"""
import csv
import hashlib
import json
from pathlib import Path

AUDIT = Path('D:/worldparts-data/external/cladder-audit-v1.0-download/label_readings.csv')
MAIN = Path('D:/worldparts-data/external/cladder/full_v1.5_default.csv')
DEV = Path('D:/worldparts-data/external/cladder-work/dev/items.jsonl')
LISTS = Path('C:/Users/raimo/world-model/_work/cladder-checks/lists')
SUMMARY = LISTS / 'source' / 'summary.json'
PRED = Path('C:/Users/raimo/world-model/_work/paper-related/code/research/opsbench/external/cladder/dev-predictions.json')
OUT = Path(__file__).resolve().parent


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def git_blob(p):
    data = Path(p).read_bytes()
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def audit_rows():
    with open(AUDIT, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def main_rows():
    csv.field_size_limit(1 << 26)
    with open(MAIN, encoding='utf-8', newline='') as f:
        return {int(r['id']): r for r in csv.DictReader(f)}


def dev_records():
    out = {}
    with open(DEV, encoding='utf-8') as f:
        for line in f:
            d = json.loads(line)
            out[d['item_id']] = d
    return out


def read_list(name):
    with open(LISTS / name, encoding='utf-8', newline='') as f:
        lines = [ln for ln in f if not ln.startswith('#')]
    return list(csv.DictReader(lines))


def lists():
    k1 = read_list('kind1_wrong_keys.csv')
    k2 = read_list('kind2_missing_information.csv')
    k3 = read_list('kind3_rounding.csv')
    return ({int(r['item_id']): r for r in k1}, {int(r['item_id']): r for r in k2}, {int(r['item_id']): r for r in k3})


def summary():
    return json.loads(SUMMARY.read_text(encoding='utf-8'))


def not_identified():
    P = json.loads(PRED.read_text(encoding='utf-8'))
    dr = P['direction_recovery']
    ids = set(dr['not_identified_item_ids'])
    assert len(ids) == dr['direction_not_identified'] == 109
    return ids, dr


def fnum(x):
    return None if x in ('', None) else float(x)
