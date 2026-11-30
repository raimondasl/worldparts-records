"""Step 6: per-id lists for 'undecidable under CLadder's rule on the audit's R range' (read-only; writes s06_out.json)."""
import collections
import ctypes
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
try:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
except Exception:
    pass
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, 'C:/Users/raimo/world-model/_work/cladder-checks/checker')
import exact as E  # noqa: E402
import common as C  # noqa: E402
import s04_rules as R  # noqa: E402  (re-runs step 4 in memory; its own output file is rewritten identically)

A, D, k1, k2, k3 = R.A, R.D, R.k1, R.k2, R.k3
F = C.fnum
out = {}
und, band = set(), set()
for i, a in A.items():
    qt = a['query_type']
    if qt not in R.NUM or a['R_low'] == '' or (qt == 'ett' and a['graph_id'] == 'confounding'):
        continue
    lo, hi = F(a['R_low']), F(a['R_high'])
    if len(R.answers('cladder', qt, D[i]['polarity'], lo, hi)) == 2:
        und.add(i)
    if a['reason'] == 'rounding band':
        band.add(i)


def place(i):
    t = [n for n, s in (('k1', k1), ('k2', k2), ('k3', k3)) if i in s]
    return '+'.join(t) or 'none'


x = sorted(und - band)
out['cladder_und_not_band'] = {i: {'qt': A[i]['query_type'], 'graph': A[i]['graph_id'], 'audit_R': A[i]['reading_R'],
                                   'place': place(i), 'R': [A[i]['R_low'], A[i]['R_high']]} for i in x}
out['cladder_und_not_band_by_place'] = dict(collections.Counter(place(i) for i in x))
y = sorted(band - und)
out['band_not_cladder_und_n'] = len(y)
out['band_not_cladder_und_by_type_place'] = dict(sorted(collections.Counter(A[i]['query_type'] + '|' + place(i) for i in y).items()))
touch = [i for i in y if len(R.answers('sign', A[i]['query_type'], D[i]['polarity'], F(A[i]['R_low']), F(A[i]['R_high']))) == 1]
out['band_not_cladder_und_touching_line_only'] = len(touch)
out['band_not_cladder_und_true_0005'] = len(y) - len(touch)
out['band_not_cladder_und_true_0005_ids'] = sorted(set(y) - set(touch))
(HERE / 's06_out.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
print(json.dumps(out, indent=1))
