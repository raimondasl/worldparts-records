"""The generator's parameter support: which models CLadder's builders can produce.

'Support' here means the set of parameter values a builder can output for a given
story, graph and specification ('spec'). A witness must lie inside it.

Builders (repo commit 3d2d1169):
- 'difficulty' (config/queries/reg.yml:4-5; builders.py:397-428 with
  _MechanismCorrelationBuilder builders.py:258-393):
  * a source variable gets Uniform(mn, mx) where (mn, mx) is the spec range, or one of
    [(0.01, 0.2), (0.4, 0.6), (0.8, 0.99)] when the spec is a bin index
    (builders.py:265-274, 389);
  * a variable with parents gets gapped probabilities (builders.py:342-375): with
    constraint c_i per parent (spec value; +-1 means +-0.2, builders.py:374), define
    L(bits) = sum_i c_i * bits_i - min. `_sample_gapped_numbers` (builders.py:277-317)
    draws values in (0, 1) whose sorted differences are at least the gaps of L, and
    ties in L are shuffled (builders.py:359-368). The reachable set is therefore
      { p in (0,1)^(2^k) : p(a) - p(b) >= L(a) - L(b) whenever L(a) > L(b) };
  * a variable not named in the spec keeps BayesNet's default Uniform[0,1)
    (bayes.py:555-559, 25-28).
- 'random' (config/final/non.yml:4, the nonsense stories; builders.py:125-147):
  every parameter Uniform[0, 1) (builders.py:137).
- 'deterministic' (config/queries/det.yml): 0/1 tables; no numeric support needed.

We use each item's *own* spec (the narrowest reading: worlds the generator could have
drawn for this very item). A witness inside it is also inside any wider reading.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import List, Tuple

import numpy as np

from engine import Model

SOURCE_BINS = [(0.01, 0.2), (0.4, 0.6), (0.8, 0.99)]  # builders.py:270, 612
DEFAULT_GAP = 0.2  # builders.py:261, 374


@dataclass
class Support:
    lo: np.ndarray       # lower bound per flat parameter
    hi: np.ndarray       # upper bound per flat parameter
    A: np.ndarray        # rows a: a @ theta >= b  (gap constraints)
    b: np.ndarray
    builder: str
    reading: str

    def violations(self, theta: np.ndarray, margin: float = 0.0) -> List[str]:
        out = []
        for i, (x, l, h) in enumerate(zip(theta, self.lo, self.hi)):
            if not (l + margin <= x <= h - margin) and not (l == h == x):
                out.append(f'param {i}={x:.6g} outside [{l:.6g}, {h:.6g}]')
        if len(self.b):
            slack = self.A @ theta - self.b
            for k in np.where(slack < margin)[0]:
                out.append(f'gap row {k} slack {slack[k]:.3g}')
        return out

    def contains(self, theta: np.ndarray, margin: float = 0.0) -> bool:
        return not self.violations(theta, margin)


def _mech_gaps(parents: Tuple[str, ...], spec_node: dict) -> np.ndarray:
    cons = [spec_node.get(p, 0.0) for p in parents]
    cons = [DEFAULT_GAP * c if abs(c) == 1 else c for c in cons]
    L = np.zeros((2,) * len(parents))
    for bits in itertools.product((0, 1), repeat=len(parents)):
        L[bits] = sum(c * b for c, b in zip(cons, bits))
    return L - L.min()


def build_support(meta: dict, model: Model, reading: str = 'own-spec') -> Support:
    """reading: 'own-spec' (generator policy for this item's spec) or 'box'
    (every parameter anywhere in [0, 1]; a wide sensitivity reading)."""
    builder = meta.get('builder')
    spec = meta.get('spec') or {}
    n = model.flat().size
    lo, hi = np.zeros(n), np.ones(n)
    A, b = [], []
    if reading == 'box' or builder == 'random':
        return Support(lo, hi, np.zeros((0, n)), np.zeros(0), builder, reading)
    if builder != 'difficulty':
        raise ValueError(f'no numeric support for builder {builder!r}')
    for v in model.order:
        pa = model.parents[v]
        if v not in spec:
            continue  # default Uniform[0,1)
        if not pa:
            s = spec[v]
            if isinstance(s, int):
                mn, mx = SOURCE_BINS[s]
            elif isinstance(s, (list, tuple)) and not isinstance(s[0], (list, tuple)):
                mn, mx = s
            else:
                # list of ranges: the generator picks one at random; keep the hull and flag it
                mn, mx = min(r[0] for r in s), max(r[1] for r in s)
            i = model.flat_index(v)
            lo[i], hi[i] = mn, mx
        else:
            L = _mech_gaps(pa, spec[v])
            cells = list(itertools.product((0, 1), repeat=len(pa)))
            for a_bits in cells:
                for b_bits in cells:
                    d = L[a_bits] - L[b_bits]
                    if d > 1e-12:
                        row = np.zeros(n)
                        row[model.flat_index(v, a_bits)] = 1.0
                        row[model.flat_index(v, b_bits)] = -1.0
                        A.append(row)
                        b.append(d)
    A = np.array(A) if A else np.zeros((0, n))
    return Support(lo, hi, A, np.array(b), builder, reading)
