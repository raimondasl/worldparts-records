"""Witness construction and verification.

A *witness* for an item is a full model (every conditional table filled in) that
1. lies inside the generator's support (support.py),
2. renders the identical prompt: every displayed percentage, recomputed from the
   witness and formatted with the generator's '.0%' format, equals the number in the
   prompt (the rest of the prompt text does not depend on the parameters), and
3. gets the wanted label under the generator's own answer rule (engine.py).

Steps 2 and 3 use ONE computation reading (comp.py), the same for the prompt and the
answer: 'exact' (exact enumeration) or 'gen' (generator-faithful: CLadder's own
computation, with our loopy-BP replica). `verify` checks all three from scratch, with
the BP replica itself (never the fast closed form), and is the only judge of a witness;
the searches that propose witnesses are not trusted. Each witness record also notes
whether the same model would pass under the other reading.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import minimize

import comp
import engine
import shown
from engine import Model
from support import Support

MARGIN = 1e-9      # strictness margin for support checks (the support is an open set)
EPS_INT = 1e-7     # shrink of rounding intervals so the format lands on the right integer


@dataclass
class ItemContext:
    item_id: int
    qt: str
    graph: str
    structure: str
    story: str
    model_id: int
    meta: dict
    model: Model            # the released hidden model
    qs: List[shown.Quantity]
    numbers: List[int]      # percentages displayed in the prompt, in order
    polarity: bool
    key_label: str
    prompt: str
    given: str
    support: Support
    comp: str = 'exact'           # computation reading for prompt and answer (comp.py)
    definition: str = 'generator'  # 'generator' (CLadder's estimand) or 'textbook'

    def released_render(self) -> List[float]:
        return comp.render(self.model, self.qs, self.comp)

    def released_exact_render(self) -> List[float]:
        return shown.render(self.model, self.qs)

    def released_renders_prompt(self) -> bool:
        return [engine.pct_int(v) for v in self.released_render()] == self.numbers

    def released_value(self) -> float:
        return float(comp.estimand(self.qt, self.model, self.comp, self.definition))

    def with_comp(self, comp_: str, definition: str = 'generator') -> 'ItemContext':
        from dataclasses import replace
        return replace(self, comp=comp_, definition=definition)


_PCT = re.compile(r'(?<![\w.])(\d{1,3})%')


def rerender_prompt(ctx: ItemContext, ints: List[int]) -> str:
    """Substitute the witness's formatted numbers into the prompt's number slots."""
    start = ctx.prompt.index(ctx.given)
    seg = ctx.given
    it = iter(ints)
    new_seg = _PCT.sub(lambda m: f'{next(it)}%', seg)
    return ctx.prompt[:start] + new_seg + ctx.prompt[start + len(seg):]


@dataclass
class Verdict:
    ok: bool
    comp: str
    definition: str
    in_support: bool
    renders_prompt: bool
    prompt_identical: bool
    value: float
    label: str
    differs_from_key: bool
    textbook_value: Optional[float]
    textbook_label: Optional[str]
    rendered: List[float]
    rendered_ints: List[int]
    support_violations: List[str] = field(default_factory=list)


def verify(ctx: ItemContext, theta: np.ndarray, want_label: Optional[str] = None,
           comp_: Optional[str] = None, definition: Optional[str] = None) -> Verdict:
    """Judge a candidate under one computation reading (default: the context's)."""
    c = comp_ or ctx.comp
    d = definition or ctx.definition
    m = ctx.model.with_flat(np.asarray(theta, dtype=float))
    viol = ctx.support.violations(np.asarray(theta, dtype=float), MARGIN)
    try:
        vals = comp.render(m, ctx.qs, c)
        value = comp.estimand(ctx.qt, m, c, d)
    except (ZeroDivisionError, FloatingPointError):
        vals, value = [float('nan')] * len(ctx.qs), float('nan')
    ints = [engine.pct_int(v) if np.isfinite(v) else -1 for v in vals]
    renders = ints == ctx.numbers
    identical = renders and rerender_prompt(ctx, ints) == ctx.prompt
    label = engine.answer(ctx.qt, value, ctx.polarity) if np.isfinite(value) else 'undefined'
    try:
        tv = engine.estimand(ctx.qt, m, textbook=True)
        tl = engine.answer(ctx.qt, tv, ctx.polarity)
    except ZeroDivisionError:
        tv, tl = None, None
    target = want_label if want_label is not None else ('no' if ctx.key_label == 'yes' else 'yes')
    ok = (not viol) and renders and identical and label == target
    return Verdict(ok, c, d, not viol, renders, identical, float(value), label, label != ctx.key_label,
                   None if tv is None else float(tv), tl, [float(v) for v in vals], ints, viol)


def witness_record(ctx: ItemContext, theta: np.ndarray, v: Verdict, cls: str, mode: str,
                   reading: str, extra: Optional[dict] = None) -> dict:
    m = ctx.model.with_flat(np.asarray(theta, dtype=float))
    other = 'gen' if v.comp == 'exact' else 'exact'
    try:
        vo = verify(ctx, theta, v.label, other, 'generator')
        cross = {'comp': other, 'renders_prompt_numbers': vo.renders_prompt, 'rendered_numbers': vo.rendered_ints,
                 'value': vo.value, 'label': vo.label, 'would_pass_with_same_label': vo.ok}
    except Exception as e:  # pragma: no cover - informational only
        cross = {'comp': other, 'error': type(e).__name__}
    rec = {
        'class': cls, 'item_id': ctx.item_id, 'query_type': ctx.qt, 'graph_id': ctx.graph,
        'story_id': ctx.story, 'released_model_id': ctx.model_id, 'polarity': ctx.polarity,
        'key_label': ctx.key_label, 'mode': mode, 'support_reading': reading,
        'computation': v.comp, 'definition': v.definition,
        'witness_params': m.to_params(),
        'released_params': ctx.model.to_params(),
        'shown_quantities': [q.label for q in ctx.qs],
        'prompt_numbers': ctx.numbers,
        'witness_rendered_values': v.rendered,
        'witness_rendered_numbers': v.rendered_ints,
        'witness_value': v.value, 'witness_label': v.label,
        'witness_textbook_value': v.textbook_value, 'witness_textbook_label': v.textbook_label,
        'verified': {'computation': v.comp, 'definition': v.definition,
                     'in_support': v.in_support, 'renders_prompt_numbers': v.renders_prompt,
                     'prompt_text_identical': v.prompt_identical, 'label': v.label,
                     'label_differs_from_key': v.differs_from_key, 'ok': v.ok},
        'other_computation_check': cross,
    }
    if extra:
        rec.update(extra)
    return rec


# ---------------------------------------------------------------------------
# Generic constrained search (proposes witnesses; `verify` decides)
# ---------------------------------------------------------------------------

def shown_targets(ctx: ItemContext, mode: str) -> Tuple[np.ndarray, np.ndarray]:
    """Lower/upper targets for each shown quantity.
    'released': exactly the released model's values (under the context's reading);
    'face': exactly the displayed value k/100 (only for 0 < k < 100);
    'interval': the rounding interval of k, shrunk by EPS_INT."""
    if mode == 'released':
        t = np.array(ctx.released_render())
        return t, t
    if mode == 'face':
        if any(k in (0, 100) for k in ctx.numbers):
            raise ValueError('face mode needs 0 < k < 100')
        t = np.array(ctx.numbers, dtype=float) / 100.0
        return t, t
    lo = np.array([max(0.0, (k - 0.5) / 100 + EPS_INT) if k > 0 else 0.0 for k in ctx.numbers])
    hi = np.array([min(1.0, (k + 0.5) / 100 - EPS_INT) if k < 100 else 1.0 for k in ctx.numbers])
    return lo, hi


class _Evaluator:
    def __init__(self, ctx: ItemContext):
        self.ctx = ctx
        self._key = None
        self._val = None

    def __call__(self, theta):
        k = theta.tobytes()
        if k != self._key:
            m = self.ctx.model.with_flat(theta)
            try:
                r = np.array(comp.render(m, self.ctx.qs, self.ctx.comp, fast=True))
                e = comp.estimand(self.ctx.qt, m, self.ctx.comp, self.ctx.definition, fast=True)
            except (ZeroDivisionError, FloatingPointError):
                r = np.full(len(self.ctx.qs), np.nan)
                e = np.nan
            self._key, self._val = k, (r, e)
        return self._val


def slsqp_search(ctx: ItemContext, direction: int, mode: str, starts: List[np.ndarray],
                 maxiter: int = 200) -> List[np.ndarray]:
    """Maximise direction * label_direction * estimand subject to support and shown targets.
    Returns candidate parameter vectors (unverified)."""
    lo_t, hi_t = shown_targets(ctx, mode)
    sup = ctx.support
    ev = _Evaluator(ctx)
    d = engine.label_direction(ctx.qt, ctx.polarity) * direction
    # keep strictly inside the open support
    blo = sup.lo + 1e-6
    bhi = sup.hi - 1e-6
    bounds = list(zip(blo, bhi))
    eq = lo_t == hi_t
    cons = []
    if eq.any():
        cons.append({'type': 'eq', 'fun': lambda th: (ev(th)[0] - lo_t)[eq]})
    if (~eq).any():
        cons.append({'type': 'ineq', 'fun': lambda th: np.concatenate([(ev(th)[0] - lo_t)[~eq], (hi_t - ev(th)[0])[~eq]])})
    if len(sup.b):
        cons.append({'type': 'ineq', 'fun': lambda th: sup.A @ th - sup.b - 1e-6})
    out = []
    for th0 in starts:
        th0 = np.clip(np.asarray(th0, dtype=float), blo, bhi)
        try:
            res = minimize(lambda th: -d * ev(th)[1], th0, method='SLSQP', bounds=bounds,
                           constraints=cons, options={'maxiter': maxiter, 'ftol': 1e-12})
            if np.all(np.isfinite(res.x)):
                out.append(res.x)
        except (ValueError, ZeroDivisionError, FloatingPointError):
            continue
    return out


def random_starts(ctx: ItemContext, n: int, seed: int) -> List[np.ndarray]:
    """Random points inside the support's bounds that satisfy the gap rows
    (rejection sampling with a fallback to the released parameters)."""
    rng = np.random.default_rng(seed)
    sup = ctx.support
    out = []
    tries = 0
    while len(out) < n and tries < 2000:
        tries += 1
        th = rng.uniform(sup.lo, sup.hi)
        if not len(sup.b) or np.all(sup.A @ th - sup.b > 0):
            out.append(th)
    return out


def search_witness(ctx: ItemContext, want_label: str, modes: List[str], n_random: int = 3,
                   seed: int = 0, extra_starts: Optional[List[np.ndarray]] = None
                   ) -> Tuple[Optional[np.ndarray], Optional[Verdict], Optional[str], Dict]:
    """Try each mode in order; return the first verified witness with label `want_label`.
    Among verified candidates prefer the one farthest beyond the label boundary.
    `extra_starts` are tried first (verified directly, then used as search starts)."""
    info = {'tried_modes': [], 'best_value_by_mode': {}}
    want_dir = 1 if want_label == 'yes' else -1
    ld = engine.label_direction(ctx.qt, ctx.polarity)
    thr, c = engine.threshold(ctx.qt), engine.cut(ctx.qt)

    def robust(val):  # clearly on the wanted side, whatever the near-zero cut
        return want_dir * ld * (val - thr) >= max(c, 0.0) and (c > 0 or want_dir * ld * (val - thr) > 0)

    fallback = None
    for mode in modes:
        try:
            shown_targets(ctx, mode)
        except ValueError:
            continue
        if mode == 'released' and not ctx.released_renders_prompt():
            continue
        info['tried_modes'].append(mode)
        # the released model itself qualifies when it renders the prompt and has the wanted label;
        # use it directly only if it is clearly on the wanted side, else keep it as a fallback
        if mode in ('released', 'interval'):
            v0 = verify(ctx, ctx.model.flat(), want_label)
            if v0.ok:
                if robust(v0.value):
                    info['released_model_is_witness'] = True
                    return ctx.model.flat(), v0, mode, info
                fallback = fallback or (ctx.model.flat(), v0, mode)
        for th_x in (extra_starts or []):
            vx = verify(ctx, th_x, want_label)
            if vx.ok:
                if robust(vx.value):
                    info['best_value_by_mode'][mode] = vx.value
                    info['constructed_start_is_witness'] = True
                    return np.asarray(th_x, dtype=float), vx, mode, info
                fallback = fallback or (np.asarray(th_x, dtype=float), vx, mode)
        starts = list(extra_starts or []) + [ctx.model.flat()] + random_starts(ctx, n_random, seed)
        best_val = None
        for th0 in starts:  # stop at the first verified witness that is clearly on the wanted side
            for th in slsqp_search(ctx, want_dir, mode, [th0]):
                try:
                    val = comp.estimand(ctx.qt, ctx.model.with_flat(th), ctx.comp, ctx.definition, fast=True)
                except ZeroDivisionError:
                    continue
                if best_val is None or want_dir * ld * val > want_dir * ld * best_val:
                    best_val = val
                v = verify(ctx, th, want_label)
                if v.ok:
                    if robust(v.value):
                        info['best_value_by_mode'][mode] = val
                        return th, v, mode, info
                    fallback = fallback or (th, v, mode)
        info['best_value_by_mode'][mode] = best_val
    if fallback is not None:
        info['not_clearly_beyond_cut'] = True
        return fallback[0], fallback[1], fallback[2], info
    return None, None, None, info
