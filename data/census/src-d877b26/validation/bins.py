"""Steady bins (sealed appendix A6) and the binned observations every estimator fits.

Bins are defined from the operating log only, so every realisation shares them:

1. an export interval is *steady* when the discrete operating state (pumps running, filters in service,
   valve command) is constant over every simulation segment it averages;
2. steady intervals are grouped by fixed windows of ``BIN_S[avg]`` seconds aligned with the record start
   (15 min for 1-min exports, 60 min for 5- and 15-min exports) and by operating configuration inside a
   window; a group is a bin;
3. every bin enters the fit (``MAX_BINS = None``; review finding 9: a cap of 120 bins made the Asimov
   Delta chi2 of a label, and so the label, depend on the record length and the compute budget, while an
   agent fits the whole record). A cap, if ever set, keeps the bins the keys need first, then an even
   spread with every configuration represented, and the report records the bins used and available.

The model is evaluated at every export interval of the selected bins (the *evaluation samples*). For each
tag, a bin's observation is the mean of the tag's kept samples in the bin, and the model's prediction is
the mean of its per-sample predictions over the same samples (an aggregation matrix), so dropouts and
removed artefacts affect data and model alike. A tag enters a bin only with at least ``MIN_SAMPLES``
kept samples.
"""

from __future__ import annotations

import functools
import os
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp

from opsim.sensors import KINDS

from .spec import BIN_S, MAX_BINS, MIN_SAMPLES, EstimatorFailure


def config_keys(task, log) -> np.ndarray:
    """An integer configuration id per export interval."""
    parts = [log.on.astype(np.int64)]
    if log.in_service is not None:
        parts.append(log.in_service.astype(np.int64))
    if log.u_valve is not None:
        parts.append(np.round(np.asarray(log.u_valve) * 1e4).astype(np.int64)[None, :])
    stack = np.vstack(parts).T
    _, inv = np.unique(stack, axis=0, return_inverse=True)
    return inv.ravel()


@dataclass
class Bins:
    eval_idx: np.ndarray  # export-interval indices where the model is evaluated (sorted)
    bin_of: np.ndarray  # bin number of each evaluation sample
    n_bins: int
    config: np.ndarray  # configuration id per bin
    t_bin: np.ndarray  # bin start time (s)
    avg: int
    extra: dict = field(default_factory=dict)

    def usage(self) -> dict:
        """Bins and steady export intervals used by the fits against those available (review finding 9)."""
        return dict(self.extra.get("usage", {}), bins_used=int(self.n_bins), samples_used=int(self.eval_idx.size))


def make_bins(task, log, must=None, max_bins: int = MAX_BINS, exclude=None) -> Bins:
    """Steady bins from the operating log. ``must``: boolean mask over export intervals whose bins are
    always selected; ``exclude``: intervals never used (e.g. no pump running with the valve shut)."""
    avg = int(log.avg)
    B = BIN_S[avg]
    cfg = config_keys(task, log)
    ok = log.steady.copy()
    if exclude is not None:
        ok &= ~exclude
    win = np.floor((log.t - log.t[0]) / B).astype(np.int64)
    keys = win * (int(cfg.max()) + 1) + cfg
    idx = np.flatnonzero(ok)
    if idx.size == 0:
        raise EstimatorFailure(f"{task.task_id}: no steady intervals")
    uk, first, inv = np.unique(keys[idx], return_index=True, return_inverse=True)
    counts = np.bincount(inv)
    good = np.flatnonzero(counts >= MIN_SAMPLES)
    # candidate bins: (key, member intervals)
    members = [idx[inv == g] for g in good]
    bcfg = np.array([cfg[m[0]] for m in members])
    bt = np.array([log.t[m[0]] for m in members])
    nb = len(members)
    chosen = np.zeros(nb, bool)
    if must is not None:
        must = np.asarray(must, bool)
        for b, m in enumerate(members):
            if np.any(must[m]):
                chosen[b] = True
    # every configuration represented (up to 3 bins each, spread in time)
    for c in np.unique(bcfg):
        cb = np.flatnonzero(bcfg == c)
        pick = cb[np.unique(np.linspace(0, cb.size - 1, min(3, cb.size)).round().astype(int))]
        chosen[pick] = True
    if max_bins is None:
        chosen[:] = True
    else:
        room = max_bins - int(chosen.sum())
        rest = np.flatnonzero(~chosen)
        if room > 0 and rest.size:
            pick = rest[np.unique(np.linspace(0, rest.size - 1, min(room, rest.size)).round().astype(int))]
            chosen[pick] = True
    sel = np.flatnonzero(chosen)
    ev, bo = [], []
    for j, b in enumerate(sel):
        ev.append(members[b])
        bo.append(np.full(members[b].size, j))
    ev = np.concatenate(ev)
    bo = np.concatenate(bo)
    order = np.argsort(ev, kind="stable")
    usage = dict(bins_available=int(nb), samples_available=int(sum(m.size for m in members)),
                 steady_intervals=int(idx.size), intervals=int(log.t.size), max_bins=max_bins)
    return Bins(eval_idx=ev[order], bin_of=bo[order], n_bins=sel.size, config=bcfg[sel], t_bin=bt[sel], avg=avg,
                extra=dict(usage=usage))


# ------------------------------------------------------------------------------------------ noise models


DEADBAND_FRAC = 0.001  # exception deadband of the historian (A4): 0.1 % of span
DB_RHO = np.geomspace(0.2, 6.0, 16)  # tabulated sigma_scan / deadband (above 6 the factor is 1 within 2 %)
DB_SAMPLES = 1_200_000  # 1-s scan samples per tabulated rho (20,000 one-minute averages)
_DB_CACHE_DIR = os.path.join(os.path.dirname(__file__), "_cache")


def _deadband_key(kind: str, span: tuple, avg: int) -> str:
    return f"{kind}|{float(span[0])!r}|{float(span[1])!r}|{int(avg)}"


@functools.lru_cache(maxsize=1)
def deadband_cache_path() -> str:
    """The deadband disk cache of this code: ``_cache/deadband-<hash>.json``, the hash over the sources that compute a
    curve (this module, opsim's historian and sensors) and numpy's version. A curve is a deterministic function of
    them, so a cache written by other code (or numpy) is never read, and checkpoints need not hash its contents (a
    growing cache would otherwise invalidate them whenever a curve is added)."""
    import hashlib

    import opsim.historian
    import opsim.sensors

    h = hashlib.sha256(np.__version__.encode())
    for mod in (__file__, opsim.historian.__file__, opsim.sensors.__file__):
        with open(mod, "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return os.path.join(_DB_CACHE_DIR, f"deadband-{h.hexdigest()[:12]}.json")


@functools.lru_cache(maxsize=256)
def deadband_curve(kind: str, span: tuple, avg: int) -> np.ndarray:
    """Variance factor of one tag's export average under exception-deadband compression (A4) over DB_RHO
    (rho = sigma_scan / deadband), by simulation of the historian's scan pipeline in the tag's own units
    (``opsim.historian``: the 1-s scan with white noise, the kind's quantum, the exception deadband of 0.1 %
    of this span, the time-weighted average of the held signal). The factor is var(export average - true
    average) over the modelled variance sigma_scan^2 / avg + q^2 / (12 avg).

    The quantum and the deadband are those of the tag, not a ratio: the historian compares quantised readings
    with the deadband, so the factor jumps with the exact ratio (a 0-600 m3/h flowmeter's deadband is exactly
    six quanta of 0.1 m3/h, and a table interpolated in quantum/deadband was 5 % off there). The true reading
    follows a slow process variation (20 deadbands, one cycle a day) at mid-span, so that the held value is
    refreshed as in a plant and the quantisation phase is averaged. Common random numbers over rho and a fixed
    seed make the curve deterministic; it is cached in memory and on disk (``deadband_cache_path``, shared by
    worker processes; ``warm_deadband`` fills it before a process pool starts)."""
    import json

    key = _deadband_key(kind, span, avg)
    path = deadband_cache_path()
    try:
        with open(path, encoding="utf-8") as fh:
            cached = json.load(fh).get(key)
        if cached is not None and len(cached) == DB_RHO.size:
            return np.asarray(cached, float)
    except (OSError, ValueError):
        pass
    from opsim.historian import exception_deadband

    q = float(KINDS[kind]["quant"])
    d = DEADBAND_FRAC * float(span[1] - span[0])
    rng = np.random.default_rng(20260924)
    n_int = max(400, DB_SAMPLES // int(avg))
    t = np.arange(n_int * int(avg), dtype=float)
    eps = rng.standard_normal(t.size)
    true = 0.5 * (span[0] + span[1]) + 20.0 * d * np.sin(2.0 * np.pi * t / 86400.0)
    t_avg = true.reshape(n_int, avg).mean(axis=1)
    out = np.empty(DB_RHO.size)
    for i, rho in enumerate(DB_RHO):
        x = true + rho * d * eps
        if q > 0:
            x = np.round(x / q) * q
        held, _ = exception_deadband(x, d)
        err = held.reshape(n_int, avg).mean(axis=1) - t_avg
        out[i] = float(np.var(err)) / ((rho * d) ** 2 / avg + q * q / (12.0 * avg))
    _store_curve(path, key, out)
    return out


def _store_curve(path, key, curve):
    """Merge one curve into the disk cache (atomic replace; a concurrent writer at worst drops an entry)."""
    import json
    import tempfile

    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            data = {}
        data[key] = [float(v) for v in curve]
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=0, sort_keys=True)
        os.replace(tmp, path)
    except OSError:
        pass


def _rho(spec, value):
    k = KINDS[spec.kind]
    v = np.abs(np.asarray(value, float))
    nb = k["nbasis"]
    s1 = k["sigma"] / 100.0 * v if nb == "reading" else np.full_like(v, k["sigma"] / 100.0 * spec.span_width
                                                                     if nb == "span" else k["sigma"])
    d = DEADBAND_FRAC * spec.span_width
    return s1 * np.sqrt(60.0) / d if d > 0 else np.full_like(v, np.inf)


def warm_deadband(specs, avg):
    """Build (or load) the deadband curve of every tag that can read below rho = 6 (reading-based tags always
    can; span- and absolute-noise tags only if their constant rho is below 6), before worker processes start."""
    for s in specs:
        k = KINDS[s.kind]
        if k["nbasis"] == "none" or s.span_width <= 0:
            continue
        if k["nbasis"] != "reading" and float(_rho(s, np.array([1.0]))[0]) >= DB_RHO[-1]:
            continue
        deadband_curve(s.kind, (float(s.span[0]), float(s.span[1])), int(avg))


def deadband_factor(spec, value, avg):
    """Variance factor (>= about 1) of an export average of this tag at these readings, from the exception
    deadband of A4 (``deadband_curve``). The A3 notes require it in the oracle's sigma: at readings that are
    low relative to span (a lightly loaded flowmeter, a tachometer at low speed) the deadband holds stale
    values and the average's variance grows (about 4 x at 4 % of a flowmeter's span). Below the tabulated range
    (sigma_scan < 0.2 deadband) the held value is stale for long stretches and the errors are no longer
    white; the factor is held at its value at 0.2 there. Its accuracy depends on how the process moves the
    reading when rho < 0.6 (about +-20 %); above rho = 0.8 it is within a few per cent."""
    k = KINDS[spec.kind]
    v = np.abs(np.asarray(value, float))
    if k["nbasis"] == "none" or spec.span_width <= 0:
        return np.ones_like(v)
    rho = _rho(spec, v)
    if np.all(rho >= DB_RHO[-1]):
        return np.ones_like(v)
    tab = deadband_curve(spec.kind, (float(spec.span[0]), float(spec.span[1])), int(avg))
    f = np.exp(np.interp(np.log(np.clip(rho, DB_RHO[0], DB_RHO[-1])), np.log(DB_RHO), np.log(tab)))
    return np.where(rho >= DB_RHO[-1], 1.0, np.maximum(f, 1.0))


def sigma_sample_oracle(spec, value, avg):
    """Noise SD of one export average (A3 realised model: sigma is that of a 1-min average; an average
    over ``avg`` seconds has sigma * sqrt(60 / avg)), with the quantisation of the 1-s scan and the
    variance factor of the exception deadband (A3 notes, A4; ``deadband_factor``)."""
    k = KINDS[spec.kind]
    v = np.abs(np.asarray(value, float))
    nb = k["nbasis"]
    if nb == "reading":
        s = k["sigma"] / 100.0 * v
    elif nb == "span":
        s = np.full_like(v, k["sigma"] / 100.0 * spec.span_width)
    elif nb == "abs":
        s = np.full_like(v, k["sigma"])
    else:
        s = np.zeros_like(v)
    s = s * np.sqrt(60.0 / avg)
    # quantisation of the 1-s scan (dithered by the scan noise) adds q^2/12 per scan
    q = k["quant"]
    if q > 0:
        s = np.sqrt(s * s + q * q / 12.0 / avg)
    return s * np.sqrt(deadband_factor(spec, v, avg))


def sigma_bin_oracle(spec, y, n, avg, input_var=None):
    """The oracle's SD of a bin mean of n kept export averages at bin mean y: the A3 noise with quantisation
    and deadband over n, plus the variance of the bin's predicted mean that the measured inputs' noise causes
    (``input_var``, from ``bin_input_variance``)."""
    nn = np.maximum(np.asarray(n, float), 1.0)
    var = sigma_sample_oracle(spec, np.abs(np.asarray(y, float)), avg) ** 2 / nn
    if input_var is not None:
        var = var + np.asarray(input_var, float)
    return np.sqrt(var)


def bin_input_variance(A, dev):
    """Variance of each bin's predicted mean from input noise: the mean over the draws of (A d)^2, with A the
    realisation's averaging matrix (its own kept samples) and d a draw's per-sample deviations
    (``pipeline.input_noise_variance``). Correlations between the samples of a bin (the deposit integration)
    are kept."""
    m = np.asarray(A @ np.asarray(dev, float).T)  # (bins, draws)
    return np.mean(m * m, axis=1)


def empirical_noise(spec, samples, idx_steady=None):
    """Reference estimators' noise estimate from the data (they do not know A3): the robust scale of the
    second differences of consecutive kept samples, sigma = 1.4826 MAD(d2) / sqrt(6), relative to the
    reading for reading-based instruments (as stated in plant.md)."""
    k = samples.idx.get(spec.tag)
    v = samples.val.get(spec.tag)
    if k is None or k.size < 5:
        return None
    cons = (k[2:] - k[1:-1] == 1) & (k[1:-1] - k[:-2] == 1)
    if idx_steady is not None:
        st = np.asarray(idx_steady, bool)
        cons &= st[k[2:]] & st[k[1:-1]] & st[k[:-2]]
    if cons.sum() < 5:
        return None
    reading_based = KINDS[spec.kind]["basis"] == "reading"
    if reading_based:
        base = np.abs(v[1:-1][cons])
        d2 = (v[2:] - 2 * v[1:-1] + v[:-2])[cons] / np.maximum(base, 1e-9)
    else:
        d2 = (v[2:] - 2 * v[1:-1] + v[:-2])[cons]
    mad = np.median(np.abs(d2 - np.median(d2)))
    s = 1.4826 * mad / np.sqrt(6.0)
    return ("rel" if reading_based else "abs", float(s))


# ------------------------------------------------------------------------------------------- observations


@dataclass
class TagObs:
    tag: str
    spec: object
    bins: np.ndarray  # bin numbers with data
    y: np.ndarray  # bin means (tag units)
    sigma: np.ndarray  # SD of the bin means
    n: np.ndarray  # samples per bin
    A: object  # sparse (len(bins), n_eval) averaging matrix onto the evaluation samples
    t: np.ndarray  # mean sample time per bin (s)
    seg: np.ndarray  # bias segment (recalibration period) per bin
    t_eval: np.ndarray | None = None  # times of the evaluation samples (the columns of A)


def observe(bins: Bins, samples, specs, t_int, sigma_mode: str = "oracle", min_samples: int = MIN_SAMPLES,
            noise=None, template: dict | None = None, eval_valid=None, input_var=None) -> dict:
    """Binned observations of every tag in ``specs`` (tag -> TagObs).

    With a ``template`` (the Asimov observations), every tag keeps the template's bins in the same order:
    a bin with too few kept samples in this realisation gets an infinite sigma (zero weight), so the
    residual vector keeps its layout across realisations (the Monte Carlo reuses the Asimov Jacobian).
    ``input_var`` (oracle): per tag, the prediction's deviations from input noise per draw and evaluation
    sample (``pipeline.input_noise_variance``, ``pipeline.gap_input_deviations``; a list of independent
    terms); a bin adds the variance of its mean (``bin_input_variance``)."""
    out = {}
    ev = bins.eval_idx
    n_eval = ev.size
    pos_of = np.full(int(ev.max()) + 1 if ev.size else 1, -1)
    pos_of[ev] = np.arange(n_eval)
    for spec in specs:
        tag = spec.tag
        tmpl = None if template is None else template.get(tag)
        if template is not None and tmpl is None:
            continue
        k = samples.idx.get(tag)
        if k is None:
            k = np.zeros(0, int)
            v = np.zeros(0)
        else:
            v = samples.val[tag]
        inb = k <= ev.max()
        k, v = k[inb], v[inb]
        p = pos_of[k]
        use = p >= 0
        if eval_valid is not None:
            use &= eval_valid[np.maximum(p, 0)]
        p, v = p[use], v[use]
        b = bins.bin_of[p]
        cnt = np.bincount(b, minlength=bins.n_bins)
        if tmpl is None:
            good = np.flatnonzero(cnt >= min_samples)
            if good.size == 0:
                continue
        else:
            good = tmpl.bins
        valid = cnt[good] >= min_samples
        m = np.isin(b, good[valid])
        p, v, b = p[m], v[m], b[m]
        rowmap = np.full(bins.n_bins, -1)
        rowmap[good] = np.arange(good.size)
        r = rowmap[b]
        nn = np.where(valid, cnt[good], 0).astype(float)
        wts = 1.0 / np.maximum(nn[r], 1.0)
        A = sp.csr_matrix((wts, (r, p)), shape=(good.size, n_eval))
        vfull = np.zeros(n_eval)
        vfull[p] = v
        y = np.asarray(A @ vfull)
        tt = np.asarray(A @ t_int[ev]) if tmpl is None else tmpl.t
        if sigma_mode == "oracle":
            iv = None if input_var is None else input_var.get(tag)
            if iv is not None:
                iv = sum(bin_input_variance(A, d) for d in (iv if isinstance(iv, list) else [iv]))
            sigma = sigma_bin_oracle(spec, y, nn, bins.avg, iv)
        else:
            est = None if noise is None else noise.get(tag)
            if est is None:
                sigma = np.full(good.size, np.nan)
            else:
                mode, s = est
                sigma = (s * np.abs(y) if mode == "rel" else np.full(good.size, s)) / np.sqrt(np.maximum(nn, 1.0))
        sigma = np.where(valid, sigma, np.inf)
        y = np.where(valid, y, 0.0)
        seg = np.searchsorted(np.sort(np.asarray(spec.recal_times, float)), tt, side="right")
        out[tag] = TagObs(tag=tag, spec=spec, bins=good, y=y, sigma=sigma, n=nn, A=A, t=tt, seg=seg,
                          t_eval=t_int[ev])
    return out


MAX_INPUT_GAP = 2  # an input may be interpolated across at most this many missing intervals (the references)
MAX_INPUT_GAP_S = 120.0  # the oracle: across at most this many seconds (review of 2026-09-26, finding 2)


def input_gap(avg_s, oracle: bool = True) -> int:
    """Missing export intervals a measured input may be interpolated across. The oracle's noise model treats a
    measured input as exact, which holds for an interpolation across a minute or two, not across 15-30 min of a
    5- or 15-minute export: on the F1 station ops-f1-003 (15-min exports) the bins within two intervals of a
    removed sump-level, reservoir-level or temperature row read chi2/bin 2.2-9.8 (residuals down to -22 sigma)
    against 0.93-1.02 elsewhere, which set the truth fit's median reduced chi2 to 1.32. So the oracle
    interpolates across at most ``MAX_INPUT_GAP_S`` (2 intervals at 1-min exports, as before; none at 5- and
    15-min exports, where an evaluation sample needs a kept sample of every measured input); an integrated
    input's gaps beyond that get the fill-error term (``pipeline.gap_input_deviations``). The references keep
    ``MAX_INPUT_GAP`` (their own design; their noise is estimated from the data)."""
    if not oracle:
        return MAX_INPUT_GAP
    return min(MAX_INPUT_GAP, int(MAX_INPUT_GAP_S // max(float(avg_s), 1.0)))
FILL_WINDOW_S = 7200.0  # integrated inputs: a long gap is filled from the kept samples within max(gap, 2 h)


def integrated_input(samples, tag, positions, t_int, fallback=None):
    """An *integrated* input (turbidity, whose solids load the filter deposit accumulates) at export intervals
    ``positions``: the kept sample where there is one, linear interpolation across short gaps, and across a
    gap longer than MAX_INPUT_GAP intervals (a removed frozen run, up to 3 h) a cubic in time fitted to the
    kept samples within max(gap length, FILL_WINDOW_S) on each side. Linear interpolation across such a gap
    misses the process variation inside it (the train's filter dp read chi2/n 2.2-2.5 on realisations with
    long turbidity gaps); a gap with fewer than 4 kept samples on either side is filled linearly."""
    k = samples.idx.get(tag)
    if k is None or k.size == 0:
        if fallback is None:
            raise KeyError(f"input tag {tag!r} has no data")
        return np.broadcast_to(np.asarray(fallback, float), np.shape(positions)).copy()
    v = samples.val[tag]
    positions = np.asarray(positions)
    out = np.interp(positions, k, v)
    if k.size < 8:
        return out
    tk = t_int[k]
    for g in np.flatnonzero(np.diff(k) > MAX_INPUT_GAP + 1):
        a, b = k[g], k[g + 1]
        ta, tb = t_int[a], t_int[b]
        w = max(tb - ta, FILL_WINDOW_S)
        left = (tk >= ta - w) & (tk <= ta)
        right = (tk >= tb) & (tk <= tb + w)
        if left.sum() < 4 or right.sum() < 4:
            continue
        sel = left | right
        tc, ts = 0.5 * (ta + tb), max(0.5 * (tb - ta) + w, 1.0)
        X = np.vander((tk[sel] - tc) / ts, 4)
        coef, *_ = np.linalg.lstsq(X, v[sel], rcond=None)
        inside = (positions > a) & (positions < b)
        if np.any(inside):
            out[inside] = np.vander((t_int[positions[inside]] - tc) / ts, 4) @ coef
    return out


def long_gaps(samples, tag, max_gap: int = MAX_INPUT_GAP):
    """(first kept index, next kept index) of every gap longer than ``max_gap`` intervals in a tag."""
    k = samples.idx.get(tag)
    if k is None or k.size < 2:
        return []
    return [(int(k[g]), int(k[g + 1])) for g in np.flatnonzero(np.diff(k) > max_gap + 1)]


def gap_fill_errors(samples, tag, t_int, a, b, n: int = 16, max_gap: int = MAX_INPUT_GAP):
    """Cross-validated error curves of ``integrated_input``'s fill for a gap of the length of (a, b): pseudo-gaps
    of that length are cut where the tag's record around them has no long gap and at least 90 % of its samples
    (isolated dropouts are allowed: at 1 % a complete stretch of several hundred samples almost never occurs),
    filled the same way, and compared with the kept values inside (whose noise averages out over a gap; the
    error at an isolated missing sample is interpolated). Up to ``n`` pseudo-gaps, evenly spread over the
    admissible positions; ``max_gap``: the gaps that count as long (``input_gap``). Returns (n_found, b - a - 1)
    errors."""
    k = samples.idx[tag]
    v = samples.val[tag]
    L = b - a
    avg = float(t_int[1] - t_int[0]) if t_int.size > 1 else 60.0
    w = int(np.ceil(max(L * avg, FILL_WINDOW_S) / avg))
    n_int = t_int.size
    kept = np.zeros(n_int, bool)
    kept[k] = True
    long_miss = np.zeros(n_int, bool)  # samples inside a long gap
    for g0, g1 in long_gaps(samples, tag, max_gap):
        long_miss[g0 + 1:g1] = True
    long_miss[:k[0]] = True
    long_miss[k[-1] + 1:] = True
    ck = np.concatenate([[0], np.cumsum(kept)])
    cl = np.concatenate([[0], np.cumsum(long_miss)])
    starts = np.arange(w, n_int - L - w)
    if starts.size == 0:
        return np.zeros((0, max(L - 1, 0)))
    lo, hi = starts - w, starts + L + w + 1
    ok = starts[((cl[hi] - cl[lo]) == 0) & ((ck[hi] - ck[lo]) >= 0.9 * (hi - lo))]
    if ok.size == 0:
        return np.zeros((0, max(L - 1, 0)))
    pick = ok[np.unique(np.linspace(0, ok.size - 1, min(n, ok.size)).round().astype(int))]
    val = np.full(n_int, np.nan)
    val[k] = v
    errs = []
    for p in pick:
        inside = np.arange(p + 1, p + L)
        keep = np.setdiff1d(k, inside, assume_unique=True)
        fill = integrated_input(type(samples)(idx={tag: keep}, val={tag: val[keep]}, n_intervals=n_int), tag,
                                inside, t_int)
        e = fill - val[inside]
        good = np.isfinite(e)
        if good.sum() < 2:
            continue
        errs.append(np.interp(np.arange(e.size), np.flatnonzero(good), e[good]))
    return np.array(errs) if errs else np.zeros((0, max(L - 1, 0)))


def inputs_at(samples, tag, positions, fallback=None, valid=None, max_gap: int = MAX_INPUT_GAP):
    """A measured input at export intervals ``positions``: the kept sample there, else linear
    interpolation in time over the tag's kept samples (``fallback`` if the tag is missing). If ``valid``
    (a boolean array over positions) is given, positions inside a gap of more than ``max_gap`` missing
    intervals are marked invalid in it (their evaluation samples are dropped from every bin: an input is never
    interpolated across a long gap such as a removed frozen run; ``input_gap`` gives the oracle's limit)."""
    k = samples.idx.get(tag)
    if k is None or k.size == 0:
        if fallback is None:
            raise KeyError(f"input tag {tag!r} has no data")
        return np.broadcast_to(np.asarray(fallback, float), positions.shape).copy()
    if valid is not None:
        j = np.searchsorted(k, positions)
        right = np.where(j < k.size, k[np.minimum(j, k.size - 1)] - positions, np.inf)
        left = np.where(j > 0, positions - k[np.maximum(j - 1, 0)], np.inf)
        exact = right == 0
        g = max_gap + 1
        gap_ok = exact | ((left <= g) & (right <= g) & (left + right <= g))
        valid &= gap_ok
    return np.interp(positions, k, samples.val[tag])
