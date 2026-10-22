"""Run the tsumego audit (PROTOCOL.md; commands in RUN.md).

  python -I -B run_audit.py --phase dev --out DIR
  python -I -B run_audit.py --check-freeze
  python -I -B run_audit.py --phase confirm --confirm --out DIR [--rerun-reason TEXT]

`--phase dev` generates only the development seeds (samples.DEV) and refuses any confirmatory
RNG seed. `--phase confirm` needs `--confirm`, a passing freeze check, the pinned Python and no
earlier start in DIR (unless a rerun reason is given, which is recorded as a deviation).

Outputs in DIR: items.jsonl (tsumego, one record per item), controls.jsonl (negative controls),
positive.json (positive controls), summary.json (aggregates and decision inputs) and, for the
confirmatory phase, run-started.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # -I leaves the script's folder off sys.path

import controls  # noqa: E402
import mechanism  # noqa: E402
import rg_pinned  # noqa: E402
import samples  # noqa: E402
import tsumego_audit as ta  # noqa: E402

FREEZE_FILE = HERE / 'FREEZE-HASHES.txt'
DEV_SUMMARY = HERE / 'dev-out' / 'summary.json'


# ---------------------------------------------------------------------------
# Freeze
# ---------------------------------------------------------------------------

def py_files() -> list:
    return sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob('*.py') if '__pycache__' not in p.parts)


def check_freeze(text: str | None = None) -> dict:
    """Every .py file in this folder (tests and verify/ included) must match FREEZE-HASHES.txt
    (`git ls-tree -r <frozen commit> . | grep '\\.py$'`, run in this folder), and no .py file may
    be added or removed. `text` replaces the file's content (for tests)."""
    if text is None:
        if not FREEZE_FILE.exists():
            return {'ok': False, 'reason': 'FREEZE-HASHES.txt is missing (not frozen yet)'}
        text = FREEZE_FILE.read_text(encoding='utf-8')
    listed = {}
    for ln in text.splitlines():
        if not ln.strip():
            continue
        meta, path = ln.split('\t', 1)
        listed[path] = meta.split()[2]
    have = py_files()
    bad = [p for p in have if p in listed and rg_pinned.git_blob_id(HERE / p) != listed[p]]
    added = [p for p in have if p not in listed]
    removed = [p for p in listed if p not in have]
    ok = not (bad or added or removed)
    return {'ok': ok, 'files': len(have), 'differ': bad, 'added': added, 'removed': removed}


def script_ids() -> dict:
    return {p: rg_pinned.git_blob_id(HERE / p) for p in py_files()}


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

def generate(rg, entry, phase: str) -> list:
    """Items of one (generator, settings, seed, size) entry, in index order, through Reasoning
    Gym's own create_dataset (as eval/eval.py line 563) and __getitem__ (as its list(dataset)).
    A generation error is recorded and the next index is drawn from a fresh dataset object."""
    gen, setting, seed, size = entry
    params = samples.SETTINGS[(gen, setting)]
    ds = rg.create_dataset(gen, seed=seed, size=size, **params)
    out = []
    for i in range(size):
        if phase == 'dev' and samples.is_confirmatory_rng_seed(seed + i):
            raise RuntimeError(f'refusing confirmatory RNG seed {seed + i} in development')
        try:
            out.append((i, ds[i], None))
        except Exception as ex:  # recorded, counted as not checkable
            out.append((i, None, f'{type(ex).__name__}: {ex}'))
            ds = rg.create_dataset(gen, seed=seed, size=size, **params)
    return out


def tsumego_records(rg, entries: list, group: str, phase: str) -> list:
    recs = []
    for entry in entries:
        gen, setting, seed, size = entry
        params = samples.SETTINGS[(gen, setting)]
        cert = rg.create_dataset('tsumego', seed=0, size=1, **params)
        max_stones = cert.config.max_stones
        for i, e, err in generate(rg, entry, phase):
            head = {'group': group, 'gen': gen, 'setting': setting, 'seed': seed, 'idx': i, 'rng_seed': seed + i}
            if err is not None:
                recs.append({**head, 'error': err})
                continue
            try:
                rec = {**head, **ta.certify_entry(cert, e, max_stones)}
            except Exception as ex:
                recs.append({**head, 'error': f'{type(ex).__name__}: {ex}'})
                continue
            try:  # descriptive only; never changes a certificate
                rec['mechanism'] = mechanism.explain(rg, params, seed, i, e)
            except Exception as ex:
                rec['mechanism'] = {'replayed': False, 'error': f'{type(ex).__name__}: {ex}'}
            recs.append(rec)
    return recs


def control_records(rg, entries: list, group: str, phase: str) -> list:
    recs = []
    for entry in entries:
        gen, setting, seed, size = entry
        probe = rg.create_dataset(gen, seed=0, size=1, **samples.SETTINGS[(gen, setting)])
        for i, e, err in generate(rg, entry, phase):
            head = {'group': group, 'gen': gen, 'setting': setting, 'seed': seed, 'idx': i, 'rng_seed': seed + i}
            if err is not None:
                recs.append({**head, 'error': err})
                continue
            try:
                recs.append({**head, **controls.check_sudoku_entry(gen, probe, e)})
            except Exception as ex:
                recs.append({**head, 'error': f'{type(ex).__name__}: {ex}'})
    return recs


def control_summary(recs: list) -> dict:
    out = {}
    keys = sorted({(r['gen'], r['setting']) for r in recs})
    for gen, setting in keys + [('all', 'all')]:
        rs = [r for r in recs if (gen == 'all' or (r['gen'], r['setting']) == (gen, setting))]
        ok = [r for r in rs if 'error' not in r]
        out[f'{gen}/{setting}'] = {
            'items': len(rs), 'errors': len(rs) - len(ok),
            'certificates': sum(r['certificate'] for r in ok),
            'certificate_A': sum(r['certificate_A'] for r in ok),
            'certificate_B': sum(r['certificate_B'] for r in ok),
            'key_not_full_credit': sum(not r['key_full_credit'] for r in ok),
            'puzzle_differs_from_metadata': sum(not r['puzzle_equals_metadata'] for r in ok),
        }
    return out


def tsumego_summaries(recs: list) -> dict:
    out = {}
    for group in sorted({r['group'] for r in recs}):
        g = [r for r in recs if r['group'] == group]
        out[group] = {'pooled': ta.summarise(g)}
        for setting in sorted({r['setting'] for r in g}):
            out[group][setting] = ta.summarise([r for r in g if r['setting'] == setting])
    return out


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_jsonl(path: Path, recs: list) -> None:
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for r in recs:
            f.write(json.dumps(r, sort_keys=True) + '\n')


# ---------------------------------------------------------------------------
# Decision inputs (PROTOCOL.md sections 7-9)
# ---------------------------------------------------------------------------

def decision_inputs(ts: dict, cs: dict, pos: dict, dev_summary: dict | None) -> dict:
    prim = ts['primary']['pooled']
    o1 = prim['outcome1_primary']
    out = {
        'outcome1_label': o1['label'],
        'outcome1_count': o1['count'],
        'outcome1_n': prim['checked'],
        'outcome2_C2_label_exact_on_published_items': prim['outcome2_ceiling']['declared']['label_exact_on_these_items'],
        'outcome2_C2_upper_ceiling': prim['outcome2_ceiling']['declared']['upper_ceiling'],
        'outcome2_C2_lower_ceiling': prim['outcome2_ceiling']['declared']['lower_ceiling'],
        'negative_control_certificates': cs['all/all']['certificates'],
        'negative_control_failure': cs['all/all']['certificates'] > 0,
        'negative_control_errors': cs['all/all']['errors'],
        'positive_control_passed': pos['passed'],
        'generation_or_analysis_errors': sum(v['pooled']['errors'] for v in ts.values()),
        'pipeline_checks_all_zero': all(v == 0 for g in ts.values() for v in g['pooled']['pipeline_checks'].values()),
    }
    if 'secondary' in ts:
        sec = ts['secondary']['pooled']
        out['secondary_outcome1_label'] = sec['outcome1_primary']['label']
        out['secondary_outcome2_C2_label_generator_level'] = sec['outcome2_ceiling']['declared']['label_generator_level']
    if dev_summary is not None:
        dev_rate = dev_summary['tsumego']['dev']['pooled']['outcome1_primary']['rate']
        lo, hi = o1['ci95']
        out['development_rate'] = dev_rate
        out['out_of_line'] = not (lo <= dev_rate <= hi)
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(phase: str, out_dir: Path, rerun_reason: str | None = None) -> dict:
    t0, c0 = time.time(), time.process_time()
    out_dir = Path(out_dir)
    plan = samples.plan(phase)
    started = None
    dev_summary = None
    if phase == 'confirm':
        fz = check_freeze()
        if not fz['ok']:
            raise SystemExit(f'freeze check failed: {fz}')
        if rg_pinned.python_version() != rg_pinned.PYTHON:
            raise SystemExit(f'Python {rg_pinned.python_version()} is not the pinned {rg_pinned.PYTHON}')
        out_dir.mkdir(parents=True, exist_ok=True)
        marker = out_dir / 'run-started.json'
        prior = None
        if marker.exists():
            if not rerun_reason:
                raise SystemExit(f'{marker} exists: the confirmatory run happens once (see RUN.md)')
            prior = json.loads(marker.read_text(encoding='utf-8'))
        dev_summary = json.loads(DEV_SUMMARY.read_text(encoding='utf-8'))
        if dev_summary.get('scripts') != script_ids():
            raise SystemExit('dev-out/summary.json was not made by the frozen code: re-run the development '
                             'phase and commit it before the freeze (RUN.md step 1)')
        started = {'started': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'freeze': fz,
                   'dev_summary_sha256': sha256_file(DEV_SUMMARY),
                   'rerun_reason': rerun_reason, 'prior_start': prior}
        marker.write_text(json.dumps(started, indent=1), encoding='utf-8')
    else:
        out_dir.mkdir(parents=True, exist_ok=True)
    rg = rg_pinned.load()

    recs = []
    if phase == 'dev':
        recs += tsumego_records(rg, plan['tsumego'], 'dev', phase)
    else:
        recs += tsumego_records(rg, plan['tsumego_primary'], 'primary', phase)
        recs += tsumego_records(rg, plan['tsumego_secondary'], 'secondary', phase)
    crecs = control_records(rg, plan['negative_controls'], 'negative_control', phase)
    pos = controls.positive_controls(rg)

    write_jsonl(out_dir / 'items.jsonl', recs)
    write_jsonl(out_dir / 'controls.jsonl', crecs)
    # compact list of every item with a certificate, a T3, an error or a control certificate
    compact = [{k: r.get(k) for k in ('group', 'gen', 'setting', 'seed', 'idx', 'template', 'key', 'key_captures',
                                       'capturing_moves', 'type', 'sub', 'class_declared', 'class_most', 'error')}
               for r in recs if 'error' in r or r['type'] != 'none']
    compact += [{k: r.get(k) for k in ('group', 'gen', 'setting', 'seed', 'idx', 'certificate_A', 'certificate_B',
                                        'error')}
                for r in crecs if 'error' in r or r['certificate']]
    write_jsonl(out_dir / 'certificates.jsonl', compact)
    (out_dir / 'positive.json').write_text(json.dumps(pos, indent=1, sort_keys=True), encoding='utf-8')

    ts = tsumego_summaries(recs)
    cs = control_summary(crecs)
    summ = {
        'phase': phase,
        'protocol': 'PROTOCOL.md (reasoning-gym-tsumego)',
        'rg_commit': rg.commit,
        'rg_sources': rg.sources,
        'python': platform.python_version(),
        'scripts': script_ids(),
        'plan': {k: [list(e) for e in v] for k, v in plan.items()},
        'settings': {f'{g}/{s}': v for (g, s), v in samples.SETTINGS.items()},
        'items_sha256': sha256_file(out_dir / 'items.jsonl'),
        'controls_sha256': sha256_file(out_dir / 'controls.jsonl'),
        'tsumego': ts,
        'negative_controls': cs,
        'positive_controls': {k: {'passed': v['passed'], 'type': v['type'], 'sub': v['sub'], 'key': v['key'],
                                  'key_captures': v['key_captures']} for k, v in pos['items'].items()},
        'positive_controls_passed': pos['passed'],
        'wall_seconds': time.time() - t0,
        'cpu_seconds': time.process_time() - c0,
    }
    if phase == 'confirm':
        summ['decision_inputs'] = decision_inputs(ts, cs, pos, dev_summary)
        summ['run_started'] = started
    (out_dir / 'summary.json').write_text(json.dumps(summ, indent=1, sort_keys=True), encoding='utf-8')
    return summ


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--phase', choices=['dev', 'confirm'])
    ap.add_argument('--out')
    ap.add_argument('--confirm', action='store_true', help='required for --phase confirm')
    ap.add_argument('--rerun-reason')
    ap.add_argument('--check-freeze', action='store_true')
    a = ap.parse_args(argv)
    if a.check_freeze:
        fz = check_freeze()
        print(('freeze: OK (%d .py files match FREEZE-HASHES.txt)' % fz['files']) if fz['ok'] else f'freeze: FAILED {fz}')
        return 0 if fz['ok'] else 1
    if not a.phase or not a.out:
        ap.error('--phase and --out are required')
    if a.phase == 'confirm' and not a.confirm:
        ap.error('--phase confirm needs --confirm (it generates the confirmatory items)')
    s = run(a.phase, Path(a.out), a.rerun_reason)
    brief = {'phase': s['phase'], 'cpu_seconds': round(s['cpu_seconds'], 1),
             'positive_controls_passed': s['positive_controls_passed'],
             'negative_control_certificates': s['negative_controls']['all/all']['certificates']}
    if a.phase == 'dev':
        p = s['tsumego']['dev']['pooled']
        brief['dev_outcome1'] = p['outcome1_primary']
    else:
        brief['decision_inputs'] = s['decision_inputs']
    print(json.dumps(brief, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
