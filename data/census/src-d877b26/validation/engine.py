"""The shared estimation engine (PREREGISTRATION 6.2-6.5): bounded weighted least squares on binned
observations, with pluggable forward models.

Structure of a fit
------------------
The parameters are split in two:

* *plant parameters* theta (nuisance such as the as-built pump deviation, loss multipliers and roughness,
  and the hypothesis' fault magnitudes), bounded, fitted with scipy's trust-region-reflective
  ``least_squares``;
* *sensor parameters* (a gain or offset per instrument and calibration period, window-fouling drift, and
  the magnitude of a sensor-fault hypothesis), which enter the readings linearly and are profiled out
  exactly for every theta by a small bounded linear least squares (variable projection; Golub and
  Pereyra 1973). A sensor-fault hypothesis also profiles its onset over the bin times and its mode
  (offset or linear drift to the record end).

The residual of a tag in a bin is (y - reading(theta))/sigma with sigma the bin's noise SD, so
chi2 = sum of squared residuals is the weighted chi-square of A6.

Jacobians are forward differences evaluated in one batched model call (the base point and every
perturbed point together). Monte Carlo refits on realisations start with a chord (fixed-Jacobian)
Levenberg-Marquardt from the Asimov optimum (``chord_fit``) and then run to a Gauss-Newton convergence test
(``lm_solve(converge=True)``), with a second, cold start from the prior centre (``validate._chord``). Profile
likelihood intervals are computed by bounded linear least squares on the linearised problem at the
optimum (``profile_linear``) or by constrained nonlinear refits (``profile_exact``; ``profile_magnitude`` for
a fault magnitude, including one profiled inside the variable projection).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import least_squares, lsq_linear

from opsim.sensors import KINDS

from .spec import PROFILE_95, EstimatorFailure

# ------------------------------------------------------------------------------------------ parameters


@dataclass(frozen=True)
class Param:
    name: str
    lo: float
    hi: float
    x0: float
    scale: float
    kind: str = "nuisance"  # nuisance | fault


@dataclass
class ParamSpace:
    params: list

    @property
    def names(self):
        return [p.name for p in self.params]

    @property
    def lo(self):
        return np.array([p.lo for p in self.params], float)

    @property
    def hi(self):
        return np.array([p.hi for p in self.params], float)

    @property
    def x0(self):
        return np.array([p.x0 for p in self.params], float)

    @property
    def scale(self):
        return np.array([p.scale for p in self.params], float)

    def index(self, name):
        return self.names.index(name)

    def __len__(self):
        return len(self.params)


@dataclass(frozen=True)
class Hyp:
    """A diagnosis hypothesis: a tuple of (fault name, target) pairs; () is ``none``."""

    faults: tuple = ()

    @property
    def names(self):
        return tuple(f for f, _ in self.faults)

    @property
    def label(self):
        return "none" if not self.faults else "+".join(f"{f}@{t}" if t else f for f, t in self.faults)

    @property
    def level(self):
        return len(self.faults)

    def has(self, name):
        return any(f == name for f, _ in self.faults)

    def target(self, name):
        for f, t in self.faults:
            if f == name:
                return t
        return None


NONE = Hyp(())
SENSOR_FAULTS = ("pressure_sensor_fault", "flow_sensor_fault")


# ------------------------------------------------------------------------------ sensor parameters (VP)


@dataclass(frozen=True)
class SensorModel:
    """How an estimator treats one instrument's systematic error: bias type and bound, optional
    window-fouling drift bound (per 30 days, gain), and the recalibration and cleaning times."""

    kind: str  # gain | offset
    bound: float  # gain: fraction; offset: tag units
    drift: tuple | None = None  # (lo, hi) gain drift per 30 days since the last cleaning
    recal: tuple = ()
    clean: tuple = ()


def sensor_model(spec, mode: str) -> SensorModel:
    """Oracle: the realised-bias prior of A3 (and the UV window drift); references: the stated accuracy
    as a uniform bound (checklist item 5); naive: no bias and no drift (A6.5: the datasheet at face value)."""
    k = KINDS[spec.kind]
    if k["bias"] == "none" or mode == "naive":
        kind = "gain" if k["bias"] == "gain" else "offset"
        return SensorModel(kind, 0.0, recal=tuple(spec.recal_times), clean=tuple(spec.clean_times))
    if mode == "oracle":
        b = k["b"]
        drift = tuple(v / 100.0 for v in k["drift"]) if "drift" in k else None
    else:
        b = k["stated"]
        drift = (-k["stated"] / 100.0, k["stated"] / 100.0) if "drift" in k else None
    if k["bias"] == "gain":
        return SensorModel("gain", b / 100.0, drift, tuple(spec.recal_times), tuple(spec.clean_times))
    if k["bias"] == "offset_span":
        bound = b / 100.0 * spec.span_width
    elif k["bias"] == "offset_new":
        bound = b / 100.0 * spec.i_new
    else:
        bound = b
    return SensorModel("offset", bound, drift, tuple(spec.recal_times), tuple(spec.clean_times))


def _bls1(x, r, w, lo, hi):
    """min_c sum w (r - c x)^2, lo <= c <= hi, vectorised over rows (x, r: (S, n))."""
    sxx = np.sum(w * x * x, axis=1)
    sxr = np.sum(w * x * r, axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        c = np.where(sxx > 0, sxr / np.where(sxx > 0, sxx, 1.0), 0.0)
    return np.clip(c, lo, hi)


def _bls2(x1, x2, r, w, lo, hi):
    """Exact 2-variable box-bounded weighted LS, vectorised over rows: the best of the interior
    solution (if feasible), the four edges and the four corners."""
    a11 = np.sum(w * x1 * x1, axis=1)
    a22 = np.sum(w * x2 * x2, axis=1)
    a12 = np.sum(w * x1 * x2, axis=1)
    b1 = np.sum(w * x1 * r, axis=1)
    b2 = np.sum(w * x2 * r, axis=1)
    rr = np.sum(w * r * r, axis=1)

    def obj(c1, c2):
        return rr - 2 * (c1 * b1 + c2 * b2) + c1 * c1 * a11 + c2 * c2 * a22 + 2 * c1 * c2 * a12

    cands = []
    det = a11 * a22 - a12 * a12
    with np.errstate(divide="ignore", invalid="ignore"):
        c1 = np.where(det > 1e-300, (a22 * b1 - a12 * b2) / np.where(det > 1e-300, det, 1.0), np.nan)
        c2 = np.where(det > 1e-300, (a11 * b2 - a12 * b1) / np.where(det > 1e-300, det, 1.0), np.nan)
    feas = (c1 >= lo[0]) & (c1 <= hi[0]) & (c2 >= lo[1]) & (c2 <= hi[1])
    cands.append((np.where(feas, c1, lo[0]), np.where(feas, c2, lo[1]), np.where(feas, 0.0, np.inf)))
    for fix2 in (lo[1], hi[1]):
        with np.errstate(divide="ignore", invalid="ignore"):
            c = np.where(a11 > 0, (b1 - fix2 * a12) / np.where(a11 > 0, a11, 1.0), 0.0)
        c = np.clip(c, lo[0], hi[0])
        cands.append((c, np.full_like(c, fix2), 0.0))
    for fix1 in (lo[0], hi[0]):
        with np.errstate(divide="ignore", invalid="ignore"):
            c = np.where(a22 > 0, (b2 - fix1 * a12) / np.where(a22 > 0, a22, 1.0), 0.0)
        c = np.clip(c, lo[1], hi[1])
        cands.append((np.full_like(c, fix1), c, 0.0))
    best = None
    for c1, c2, pen in cands:
        o = obj(c1, c2) + pen
        if best is None:
            best = [c1.copy(), c2.copy(), o]
        else:
            m = o < best[2]
            best[0] = np.where(m, c1, best[0])
            best[1] = np.where(m, c2, best[1])
            best[2] = np.where(m, o, best[2])
    return best[0], best[1], best[2]


def _box_ls(G, b, rr, lo, hi):
    """Exact box-bounded least squares from the normal equations, vectorised over rows:
    min_c rr - 2 b.c + c' G c subject to lo <= c <= hi, with G (R, k, k) positive semi-definite, b (R, k),
    rr (R,) and bounds (k,). Every variable is at its lower bound, at its upper bound or free (3^k active
    sets); the free variables solve the reduced normal equations, the feasible candidate with the smallest
    objective is the optimum (a convex quadratic's minimum over a box is a KKT point, and every KKT point is
    one of these candidates). Meant for the 2 to 5 sensor columns of one tag. Returns (c (R, k), obj (R,))."""
    G = np.asarray(G, float)
    b = np.asarray(b, float)
    R, k = b.shape
    lo = np.asarray(lo, float)
    hi = np.asarray(hi, float)
    best_c = np.zeros((R, k))
    best_o = np.full(R, np.inf)
    scale = np.maximum(np.einsum("rii->r", G) / max(k, 1), 1e-300)
    for pattern in itertools.product((0, 1, 2), repeat=k):  # 0: lower bound, 1: upper bound, 2: free
        pat = np.array(pattern)
        if np.any((pat < 2) & (lo == hi) & (pat == 1)):
            continue  # a fixed variable is covered by its lower bound
        c = np.where(pat == 0, lo, hi)[None, :].repeat(R, axis=0)
        free = np.flatnonzero(pat == 2)
        fix = np.flatnonzero(pat < 2)
        if free.size:
            if np.any(lo[free] == hi[free]):
                continue
            Gff = G[:, free][:, :, free]
            rhs = b[:, free] - np.einsum("rij,rj->ri", G[:, free][:, :, fix], c[:, fix])
            ridge = 1e-12 * scale[:, None, None] * np.eye(free.size)[None]
            cf = np.linalg.solve(Gff + ridge, rhs[:, :, None])[:, :, 0]
            tol = 1e-9 * np.maximum(hi[free] - lo[free], 1e-300)
            feas = np.all((cf >= lo[free] - tol) & (cf <= hi[free] + tol), axis=1)
            c[:, free] = np.clip(cf, lo[free], hi[free])
        else:
            feas = np.ones(R, bool)
        obj = rr - 2.0 * np.einsum("ri,ri->r", b, c) + np.einsum("ri,rij,rj->r", c, G, c)
        better = feas & (obj < best_o)
        if np.any(better):
            best_o = np.where(better, obj, best_o)
            best_c[better] = c[better]
    return best_c, best_o


def _gram(X, r, w):
    """Normal-equation terms of columns X (R, n, k) for residual r (R, n) with weights w (n,)."""
    Xw = X * w[None, :, None]
    return np.einsum("rni,rnj->rij", Xw, X), np.einsum("rni,rn->ri", Xw, r), np.einsum("rn,rn->r", r * w[None, :], r)


def _last_before(times, t):
    """For each t, the last event time <= t (or -inf)."""
    tt = np.sort(np.asarray(times, float))
    k = np.searchsorted(tt, t, side="right") - 1
    return np.where(k >= 0, tt[np.maximum(k, 0)], -np.inf)


@dataclass
class TagTerm:
    """A tag's observation with its sensor model and optional sensor-fault hypothesis."""

    obs: object  # bins.TagObs
    sm: SensorModel
    fault: tuple | None = None  # (m_lo, m_hi) magnitude bounds of a sensor-fault hypothesis on this tag
    t_end: float = 0.0
    t_start: float = 0.0
    fault_grid: np.ndarray | None = None  # candidate onsets
    pin: float | None = None  # a fixed signed fault magnitude (linear units), for its profile likelihood


def _columns(term: TagTerm, p):
    """Linear bias columns for predictions p (S, n): list of (x (S, n), lo, hi, name)."""
    sm = term.sm
    o = term.obs
    cols = []
    segs = np.unique(o.seg)
    for s in segs:
        m = (o.seg == s).astype(float)
        if sm.kind == "gain":
            cols.append((p * m, -sm.bound, sm.bound, f"gain{s}"))
        else:
            cols.append((np.broadcast_to(m, p.shape), -sm.bound, sm.bound, f"offset{s}"))
    if sm.drift is not None:
        t0 = term.t_start
        last = _last_before(sm.clean, o.t)
        since = (o.t - np.where(np.isfinite(last), last, t0)) / (30.0 * 86400.0)
        cols.append((p * since, sm.drift[0], sm.drift[1], "drift"))
    return cols


def project(term: TagTerm, p):
    """Profile the sensor parameters of one tag for predictions p (S, n bins).

    Returns (residual (S, n) normalised by sigma, info dict)."""
    o = term.obs
    w = 1.0 / o.sigma**2
    r = np.broadcast_to(o.y, p.shape) - p
    cols = _columns(term, p)
    S = p.shape[0]
    info = {}
    names = [c[3] for c in cols]
    if term.fault is None:
        # separable when the columns are disjoint segments (no drift): 1-D closed forms
        if len(cols) == 1 or (term.sm.drift is None):
            fit = np.zeros_like(p)
            for x, lo, hi, name in cols:
                c = _bls1(x, r, w, lo, hi)
                fit = fit + c[:, None] * x
                info[name] = c
            return (r - fit) / o.sigma, info
        if len(cols) == 2:
            (x1, lo1, hi1, n1), (x2, lo2, hi2, n2) = cols
            c1, c2, _ = _bls2(x1, x2, r, w, np.array([lo1, lo2]), np.array([hi1, hi2]))
            info[n1], info[n2] = c1, c2
            return (r - c1[:, None] * x1 - c2[:, None] * x2) / o.sigma, info
        # general case (several calibration segments with drift): exact box LS over the columns
        X = np.stack([np.broadcast_to(c[0], p.shape) for c in cols], axis=2)
        G, b, rr = _gram(X, r, w)
        c, _ = _box_ls(G, b, rr, np.array([c_[1] for c_ in cols]), np.array([c_[2] for c_ in cols]))
        for j, nm in enumerate(names):
            info[nm] = c[:, j]
        return (r - np.einsum("snk,sk->sn", X, c)) / o.sigma, info
    # sensor-fault hypothesis: every calibration segment's bias, the drift (if any) and the fault column,
    # with the fault's onset, mode (offset from the onset, or a linear drift from it to the record end) and
    # sign profiled. A recalibration after the onset clears the fault (A3); the segments' biases are
    # independent, as the realised model redraws them at each recalibration.
    m_lo, m_hi = term.fault
    signs = (1.0, -1.0) if term.pin is None else (float(np.sign(term.pin)) or 1.0,)
    X0 = np.stack([np.broadcast_to(c[0], p.shape) for c in cols], axis=2)  # (S, n, kb)
    lo_b = np.array([c[1] for c in cols], float)
    hi_b = np.array([c[2] for c in cols], float)
    kb = len(cols)
    Gbb, bb, rr = _gram(X0, r, w)
    Xw = X0 * w[None, :, None]
    rw = r * w[None, :]
    T = term.t_end
    T0 = term.t_start
    span = max(T - T0, 1.0)
    te = o.t_eval if o.t_eval is not None else o.t
    recal = np.asarray(term.sm.recal, float)
    n = p.shape[1]

    def shapes(t0s, mode):
        # the fault's share in each bin (m, n), from its per-sample shape (an onset inside a bin mixes it)
        t0s = np.asarray(t0s, float)[:, None]
        if mode == "offset":
            s_ = (te[None, :] >= t0s).astype(float)
        else:
            s_ = np.clip((te[None, :] - t0s) / np.maximum(T - t0s, 1.0), 0.0, 1.0)
        for tr in recal:
            s_ = np.where((tr > t0s) & (te[None, :] >= tr), 0.0, s_)
        return np.asarray((o.A @ s_.T).T) if o.t_eval is not None else s_

    def allowed(t0s, mode):
        # an offset from the record start is only a larger calibration bias, which the plant nuisance
        # absorbs: offsets start inside the record (A6: onsets in [0.1, 0.9] of the record); a drift may
        # start at the record start
        t0s = np.asarray(t0s, float)
        if mode == "offset":
            return t0s[(t0s >= T0 + 0.1 * span) & (t0s <= T0 + 0.9 * span)]
        return t0s[t0s <= T0 + 0.9 * span]

    best_obj = np.full(S, np.inf)
    best_c = np.zeros((S, kb + 1))
    best_t0 = np.full(S, np.nan)
    best_mode = np.array([""] * S, dtype=object)
    chunk = max(1, int(2_000_000 // max(S * n, 1)))

    def evaluate(t0s, mode):
        nonlocal best_obj, best_c, best_t0, best_mode
        t0s = allowed(t0s, mode)
        for a in range(0, t0s.size, chunk):
            ch = t0s[a:a + chunk]
            Sh = shapes(ch, mode)
            keep = np.any(Sh > 0, axis=1)
            if not np.any(keep):
                continue
            Sh, ch = Sh[keep], ch[keep]
            m = ch.size
            fx = p[:, None, :] * Sh[None, :, :] if term.sm.kind == "gain" else np.broadcast_to(Sh[None], (S, m, n))
            G = np.empty((S, m, kb + 1, kb + 1))
            G[:, :, :kb, :kb] = Gbb[:, None]
            gbf = np.einsum("sni,smn->smi", Xw, fx)
            G[:, :, :kb, kb] = gbf
            G[:, :, kb, :kb] = gbf
            G[:, :, kb, kb] = np.einsum("smn,smn->sm", fx * w[None, None, :], fx)
            b = np.concatenate([np.broadcast_to(bb[:, None, :], (S, m, kb)),
                                np.einsum("smn,sn->sm", fx, rw)[:, :, None]], axis=2)
            rr_ = np.broadcast_to(rr[:, None], (S, m))
            for sign in signs:
                if term.pin is not None:
                    lo = np.concatenate([lo_b, [term.pin]])
                    hi = np.concatenate([hi_b, [term.pin]])
                else:
                    lo = np.concatenate([lo_b, [m_lo if sign > 0 else -m_hi]])
                    hi = np.concatenate([hi_b, [m_hi if sign > 0 else -m_lo]])
                c, obj = _box_ls(G.reshape(S * m, kb + 1, kb + 1), b.reshape(S * m, kb + 1), rr_.reshape(S * m),
                                 lo, hi)
                obj = obj.reshape(S, m)
                j = np.argmin(obj, axis=1)
                oj = obj[np.arange(S), j]
                better = oj < best_obj
                if np.any(better):
                    best_obj = np.where(better, oj, best_obj)
                    cj = c.reshape(S, m, kb + 1)[np.arange(S), j]
                    best_c[better] = cj[better]
                    best_t0[better] = ch[j][better]
                    best_mode[better] = mode

    grid = np.asarray(term.fault_grid, float)
    for mode in ("offset", "drift"):  # coarse: the bin times
        evaluate(grid, mode)
    if not np.isfinite(best_obj[0]):
        raise EstimatorFailure(f"{o.tag}: no admissible sensor-fault onset")
    if o.t_eval is not None:  # refine at export-sample resolution around the best coarse onset
        t_best, m_best = best_t0[0], best_mode[0]
        gaps = np.diff(np.sort(grid))
        width = 2.0 * (float(np.median(gaps)) if gaps.size else 3600.0)
        evaluate(np.unique(te[(te >= t_best - width) & (te <= t_best + width)]), m_best)
    res = np.empty_like(p)
    for t0, mode in {(float(t), str(md)) for t, md in zip(best_t0, best_mode, strict=True)}:
        rows = np.flatnonzero((best_t0 == t0) & (best_mode == mode))
        sh = shapes([t0], mode)[0]
        fx = p[rows] * sh[None, :] if term.sm.kind == "gain" else np.broadcast_to(sh, (rows.size, n))
        fit = np.einsum("snk,sk->sn", X0[rows], best_c[rows, :kb]) + best_c[rows, kb][:, None] * fx
        res[rows] = (r[rows] - fit) / o.sigma
    for j, nm in enumerate(names):
        info[nm] = best_c[:, j]
    info["fault"] = [(float(best_t0[s]), str(best_mode[s]), float(best_c[s, kb]), float(best_c[s, 0]))
                     for s in range(S)]
    return res, info


# ----------------------------------------------------------------------------------------- the problem


@dataclass
class FitResult:
    theta: np.ndarray
    chi2: float
    n_res: int
    n_par: int
    J: np.ndarray | None = None
    r: np.ndarray | None = None
    info: dict = field(default_factory=dict)
    ok: bool = True

    @property
    def dof(self):
        return max(self.n_res - self.n_par, 1)

    @property
    def chi2_red(self):
        return self.chi2 / self.dof


class Problem:
    """One hypothesis fitted by one forward model to one binned data set."""

    def __init__(self, model, hyp: Hyp, obs: dict, sensor_mode: str, t_start: float, t_end: float,
                 tags=None, fault_tag=None):
        self.model = model
        self.hyp = hyp
        self.space = model.param_space(hyp)
        self.tags = [t for t in (tags or list(obs)) if t in obs and t in model.observable()]
        self.terms = []
        for tag in self.tags:
            o = obs[tag]
            if o.y.size == 0 or not np.any(np.isfinite(o.sigma) & (o.sigma > 0)):
                continue
            if not np.all(np.isfinite(o.sigma) & (o.sigma > 0)):
                from dataclasses import replace as _rep

                o = _rep(o, sigma=np.where(np.isfinite(o.sigma) & (o.sigma > 0), o.sigma, np.inf))
            sm = model.sensor_model(o.spec, sensor_mode)
            fault = None
            grid = None
            for name, tgt in hyp.faults:
                if name in SENSOR_FAULTS and tgt == tag:
                    fault = model.sensor_fault_bounds(o.spec, name)
                    grid = np.unique(np.concatenate([[t_start], o.t]))
            self.terms.append(TagTerm(obs=o, sm=sm, fault=fault, t_end=t_end, t_start=t_start, fault_grid=grid))
        self.row_valid = (np.concatenate([np.isfinite(t.obs.sigma) for t in self.terms]) if self.terms
                          else np.zeros(0, bool))
        self.n_res = int(self.row_valid.sum())
        n_sensor = 0
        for t in self.terms:
            n_sensor += len(np.unique(t.obs.seg)) + (1 if t.sm.drift is not None else 0) + (2 if t.fault else 0)
        self.n_sensor = n_sensor
        self._cache = None
        self.n_eval_calls = 0

    # --------------------------------------------------------------------------------- residuals
    def residuals(self, Theta):
        """Residual matrix (S, n_res) for parameter rows Theta (S, P), and per-row info."""
        Theta = np.atleast_2d(np.asarray(Theta, float))
        self.n_eval_calls += 1
        pred = self.model.predict(Theta, self.hyp)
        parts, infos = [], {}
        for term in self.terms:
            p = pred[term.obs.tag]
            pb = np.asarray((term.obs.A @ p.T).T)
            res, info = project(term, pb)
            parts.append(res)
            infos[term.obs.tag] = info
        pen = self.model.penalty(Theta, self.hyp)
        if pen is not None:
            parts.append(pen)
        R = np.concatenate(parts, axis=1) if parts else np.zeros((Theta.shape[0], 0))
        R = np.where(np.isfinite(R), R, 1e6)
        if self.row_valid.size < R.shape[1]:
            self.row_valid = np.concatenate([self.row_valid, np.ones(R.shape[1] - self.row_valid.size, bool)])
        return R, infos

    def fitted_readings(self, theta) -> dict:
        """The fitted reading of every tag in its bins at theta: the model's prediction plus every profiled
        sensor term (the biases of each calibration segment, the drift, a sensor fault), i.e. y - r sigma
        for the bins with data and the bare prediction for the others. On Asimov data at a hypothesis'
        optimum this is the hypothesis' own noise-free data set."""
        Theta = np.atleast_2d(np.asarray(theta, float))
        pred = self.model.predict(Theta, self.hyp)
        out = {}
        for term in self.terms:
            o = term.obs
            pb = np.asarray((o.A @ pred[o.tag].T).T)
            res, _ = project(term, pb)
            fin = np.isfinite(o.sigma)
            out[o.tag] = np.where(fin, o.y - res[0] * np.where(fin, o.sigma, 0.0), pb[0])
        return out

    def fun(self, theta):
        c = self._cache
        if c is not None and np.array_equal(c[0], theta):
            return c[1]
        R, _ = self.residuals(theta[None, :])
        self._cache = (theta.copy(), R[0], None)
        return R[0]

    def steps(self, theta):
        sp = self.space
        h = 1e-6 * np.maximum(sp.scale, 1e-12)
        up = theta + h <= sp.hi
        return np.where(up, h, -h)

    def jacobian(self, theta, base=None):
        """Forward-difference Jacobian from one batched evaluation. Returns (J, r0)."""
        h = self.steps(theta)
        P = theta.size
        Th = np.repeat(theta[None, :], P + 1, axis=0)
        Th[1 + np.arange(P), np.arange(P)] += h
        R, _ = self.residuals(Th)
        r0 = R[0]
        J = (R[1:] - r0[None, :]).T / h[None, :]
        self._cache = (theta.copy(), r0, J)
        return J, r0

    def jac(self, theta):
        c = self._cache
        if c is not None and np.array_equal(c[0], theta) and c[2] is not None:
            return c[2]
        J, _ = self.jacobian(theta)
        return J

    # ---------------------------------------------------------------------------------------- fits
    LAM_MIN = 1e-5  # minimum Levenberg-Marquardt damping (relative to the squared column norms)
    STEP_CAP = 1.0  # largest step per iteration, in parameter scales (a quarter of a prior box)

    def _damped_step(self, Js, r, blo, bhi, lam):
        """argmin ||r + Js d||^2 + lam ||D d||^2 in the box, with D the column norms; capped."""
        dn = np.sqrt(np.sum(Js * Js, axis=0))
        dn = np.where(dn > 0, dn, 1.0)
        A = np.vstack([Js, np.sqrt(lam) * np.diag(dn)])
        b = np.concatenate([-r, np.zeros(Js.shape[1])])
        cap = self.STEP_CAP
        lo = np.maximum(blo, -cap)
        hi = np.minimum(bhi, cap)
        try:
            sol = lsq_linear(A, b, bounds=(lo, hi), method="bvls")
        except Exception:
            sol = lsq_linear(A, b, bounds=(lo, hi), method="trf")
        return sol.x

    def lm(self, x0, max_iter=40, abs_tol=1e-4, rel_tol=1e-9, converge=False, stats=None):
        """Bounded Levenberg-Marquardt (see ``lm_solve``)."""
        return lm_solve(self, x0, max_iter=max_iter, abs_tol=abs_tol, rel_tol=rel_tol, converge=converge,
                        stats=stats)

    def fit(self, x0=None, starts=None, max_iter=40, converge=False) -> FitResult:
        """Bounded fit from x0 (default: the prior centre) and any extra ``starts``; the best is kept.
        ``converge``: run each start to the Gauss-Newton convergence test (``lm_solve``); the result's info
        then carries ``converged`` and ``pred_gn`` of the kept start."""
        sp = self.space
        lo, hi = sp.lo, sp.hi
        if len(sp) == 0:
            R, info = self.residuals(np.zeros((1, 0)))
            r = R[0]
            info = dict(info, converged=True, pred_gn=0.0)
            return FitResult(theta=np.zeros(0), chi2=float(r @ r), n_res=self.n_res, n_par=self.n_sensor, r=r,
                             J=np.zeros((r.size, 0)), info=info)
        cands = [sp.x0 if x0 is None else np.clip(x0, lo, hi)]
        if starts:
            cands += [np.clip(s, lo, hi) for s in starts]
        best = None
        err = None
        for s0 in cands:
            st = {}
            try:
                th, chi2, J, r = self.lm(s0, max_iter=max_iter, converge=converge, stats=st)
            except Exception as e:  # a forward-model failure makes this start unusable
                err = repr(e)
                continue
            if best is None or chi2 < best[1]:
                best = (th, chi2, J, r, st)
        if best is None:
            return FitResult(theta=cands[0], chi2=np.inf, n_res=self.n_res, n_par=len(sp) + self.n_sensor, ok=False,
                             info={"error": err})
        th, chi2, J, r, st = best
        _, info = self.residuals(th[None, :])
        info = dict(info, converged=st.get("converged", False), pred_gn=st.get("pred_gn", np.nan),
                    iterations=st.get("iterations", 0))
        return FitResult(theta=th, chi2=chi2, n_res=self.n_res, n_par=len(sp) + self.n_sensor, J=J, r=r, info=info)

    def fit_trf(self, x0=None, starts=None, max_nfev=60) -> FitResult:
        sp = self.space
        lo, hi = sp.lo, sp.hi
        if len(sp) == 0:
            R, info = self.residuals(np.zeros((1, 0)))
            r = R[0]
            return FitResult(theta=np.zeros(0), chi2=float(r @ r), n_res=self.n_res, n_par=self.n_sensor, r=r,
                             J=np.zeros((r.size, 0)), info=info)
        cands = [sp.x0 if x0 is None else np.clip(x0, lo, hi)]
        if starts:
            cands += [np.clip(s, lo, hi) for s in starts]
        best = None
        for s0 in cands:
            s0 = np.clip(s0, lo + 1e-12 * (hi - lo), hi - 1e-12 * (hi - lo))
            try:
                res = least_squares(self.fun, s0, jac=self.jac, bounds=(lo, hi), x_scale=sp.scale,
                                    method="trf", ftol=1e-9, xtol=1e-9, gtol=1e-9, max_nfev=max_nfev)
                self.last_status = (res.status, res.nfev, res.njev)
            except Exception as e:  # a forward-model failure makes this start unusable
                res = None
                err = repr(e)
            if res is None:
                continue
            chi2 = float(res.fun @ res.fun)
            if best is None or chi2 < best[1]:
                best = (res.x.copy(), chi2)
        if best is None:
            return FitResult(theta=cands[0], chi2=np.inf, n_res=self.n_res, n_par=len(sp) + self.n_sensor, ok=False,
                             info={"error": err})
        th = best[0]
        J, r = self.jacobian(th)
        _, info = self.residuals(th[None, :])
        return FitResult(theta=th, chi2=float(r @ r), n_res=self.n_res, n_par=len(sp) + self.n_sensor, J=J, r=r,
                         info=info)

    def chord_fit(self, theta0, J0, maxiter=30, tol=1e-7) -> FitResult:
        """Refit from theta0 with the fixed Jacobian J0 (Monte Carlo realisations): Levenberg-Marquardt on
        the exact residuals with J0 held fixed, the damping adapted to the ratio of actual to predicted
        reduction (a curved nuisance valley needs damping: an undamped chord step along it overshoots, and
        backtracking along that one direction stalled on the treatment train). ``maxiter`` counts residual
        evaluations."""
        sp = self.space
        th = np.asarray(theta0, float).copy()
        if len(sp) == 0:
            R, info = self.residuals(np.zeros((1, 0)))
            r = R[0]
            return FitResult(theta=th, chi2=float(r @ r), n_res=self.n_res, n_par=self.n_sensor, r=r, J=J0, info=info)
        R, _ = self.residuals(th[None, :])
        r = R[0]
        chi2 = float(r @ r)
        sc = sp.scale
        J0 = np.where(self.row_valid[: J0.shape[0], None], J0, 0.0)
        Js = J0 * sc[None, :]
        lam = 1e-3
        for _ in range(maxiter):
            d = _damped_step(Js, r, (sp.lo - th) / sc, (sp.hi - th) / sc, lam, self.STEP_CAP)
            if not np.all(np.isfinite(d)):
                break
            lin = r + Js @ d
            pred = chi2 - float(lin @ lin)
            if pred <= 1e-4 + 1e-9 * chi2:
                break
            tn = np.clip(th + d * sc, sp.lo, sp.hi)
            Rn, _ = self.residuals(tn[None, :])
            c2 = float(Rn[0] @ Rn[0])
            if c2 < chi2:
                rho = (chi2 - c2) / pred
                lam = max(self.LAM_MIN, lam / 5.0) if rho > 0.75 else (lam if rho > 0.25 else lam * 3.0)
                moved = np.max(np.abs(tn - th) / sc)
                th, r, chi2 = tn, Rn[0], c2
                if moved <= tol:
                    break
            else:
                lam *= 10.0
                if lam > 1e8:
                    break
        _, info = self.residuals(th[None, :])
        return FitResult(theta=th, chi2=chi2, n_res=self.n_res, n_par=len(sp) + self.n_sensor, J=J0, r=r, info=info)


# ------------------------------------------------------------------------------------------- profiles


def _active_free(theta, lo, hi, grad, tol=1e-9):
    """Parameters not held at a bound by the gradient at the optimum."""
    span = np.maximum(hi - lo, 1e-300)
    at_lo = (theta - lo) <= tol * span
    at_hi = (hi - theta) <= tol * span
    return ~((at_lo & (grad > 0)) | (at_hi & (grad < 0)))


def profile_linear(fit: FitResult, space: ParamSpace, a: np.ndarray, g0: float, key_bounds=(-np.inf, np.inf),
                   level=PROFILE_95, scale_chi2: float = 1.0):
    """Profile-likelihood interval of g(theta) ~ g0 + a . d on the linearised problem at ``fit``:
    Delta chi2(c) = min ||r + J d||^2 - chi2_min over the box with a . d = c - g0. Returns (lo, hi).

    ``scale_chi2`` divides chi2 (the reduced chi-square scaling of the checklist, item 6)."""
    J = fit.J
    r = fit.r
    th = fit.theta
    lo, hi = space.lo, space.hi
    sc = space.scale
    Js = J * sc[None, :]
    as_ = a * sc
    base_lo = (lo - th) / sc
    base_hi = (hi - th) / sc
    grad = Js.T @ r
    L, U = key_bounds

    # fast path: no bound active at the optimum or along the profile -> analytic quadratic
    free = _active_free(th, lo, hi, grad * sc) & (np.abs(as_) + np.abs(Js).sum(axis=0) > 0)
    chi0 = float(r @ r)

    def dchi(c):
        # min ||r + Js x||^2 s.t. as_.x = c - g0 (penalty row), box bounds
        wgt = 1e4 * (np.linalg.norm(Js) + 1.0) / max(np.linalg.norm(as_), 1e-300)
        A = np.vstack([Js, wgt * as_[None, :]])
        b = np.concatenate([-r, [wgt * (c - g0)]])
        sol = lsq_linear(A, b, bounds=(base_lo, base_hi), method="bvls")
        x = sol.x
        rr = r + Js @ x
        miss = as_ @ x - (c - g0)
        if abs(miss) > 1e-6 * max(abs(c - g0), 1e-9) + 1e-9:
            return np.inf  # c not reachable within the box
        return (float(rr @ rr) - chi0) / scale_chi2

    target = level
    fs = np.flatnonzero(free)
    if fs.size:
        Jf = Js[:, fs]
        af = as_[fs]
        try:
            M = Jf.T @ Jf
            Minv = np.linalg.pinv(M)
            var = float(af @ Minv @ af)
        except np.linalg.LinAlgError:
            var = np.inf
        if np.isfinite(var) and var > 0:
            half = np.sqrt(target * scale_chi2 * var)
            # check the analytic endpoints stay within the box
            ok = True
            for sgn in (1.0, -1.0):
                x = np.zeros_like(as_)
                x[fs] = sgn * half * (Minv @ af) / var
                if np.any(x < base_lo - 1e-12) or np.any(x > base_hi + 1e-12):
                    ok = False
            if ok and np.linalg.matrix_rank(Jf) == fs.size:
                return max(g0 - half, L), min(g0 + half, U)

    # general path: bracket and bisect Delta chi2(c) = target on each side (convex in c)
    width_guess = max(abs(g0), 1.0) * 1e-3 + (U - L if np.isfinite(U - L) else 1.0) * 1e-3
    reach_lo = float(g0 + np.sum(np.minimum(as_ * base_lo, as_ * base_hi)))
    reach_hi = float(g0 + np.sum(np.maximum(as_ * base_lo, as_ * base_hi)))
    out = []
    for sgn in (-1.0, 1.0):
        lim = max(L, reach_lo) if sgn < 0 else min(U, reach_hi)
        if (lim - g0) * sgn <= 0:
            out.append(g0)
            continue
        a_, b_ = g0, None
        step = width_guess
        while True:
            c = g0 + sgn * step
            if (c - lim) * sgn >= 0:
                c = lim
                if dchi(c) <= target:
                    b_ = None
                    a_ = c
                    break
                b_ = c
                break
            v = dchi(c)
            if v > target:
                b_ = c
                break
            a_ = c
            step *= 4.0
        if b_ is None:
            out.append(a_)
            continue
        for _ in range(40):
            m = 0.5 * (a_ + b_)
            if dchi(m) > target:
                b_ = m
            else:
                a_ = m
            if abs(b_ - a_) <= 1e-6 * max(abs(g0), 1.0):
                break
        out.append(0.5 * (a_ + b_))
    return out[0], out[1]


def profile_nonlinear(problem: Problem, fit: FitResult, g, g0: float, key_bounds, level=PROFILE_95,
                      rel_tol: float = 1e-4, max_nfev: int = 40):
    """Profile interval of a scalar function g(theta) (vectorised over rows) by constrained refits:
    at each trial value c, minimise chi2 + ((g(theta) - c)/eps)^2."""
    sp = problem.space
    L, U = key_bounds
    chi0 = fit.chi2
    span = (U - L) if np.isfinite(U - L) else max(abs(g0), 1.0)
    eps = 1e-4 * span

    class _Constrained:
        def __init__(self, c):
            self.c = c
            self.cache = None

        def fun(self, th):
            if self.cache is not None and np.array_equal(self.cache[0], th):
                return self.cache[1]
            R, _ = problem.residuals(th[None, :])
            gv = float(np.atleast_1d(g(th[None, :]))[0])
            out = np.concatenate([R[0], [(gv - self.c) / eps]])
            self.cache = (th.copy(), out)
            return out

        def jac(self, th):
            h = problem.steps(th)
            P = th.size
            Th = np.repeat(th[None, :], P + 1, axis=0)
            Th[1 + np.arange(P), np.arange(P)] += h
            R, _ = problem.residuals(Th)
            gv = np.atleast_1d(g(Th))
            full = np.concatenate([R, ((gv - self.c) / eps)[:, None]], axis=1)
            return (full[1:] - full[0][None, :]).T / h[None, :]

    def dchi(c, x0):
        cp = _Constrained(c)
        res = least_squares(cp.fun, x0, jac=cp.jac, bounds=(sp.lo, sp.hi), x_scale=sp.scale, method="trf",
                            ftol=1e-10, xtol=1e-10, gtol=1e-10, max_nfev=max_nfev)
        R, _ = problem.residuals(res.x[None, :])
        gv = float(np.atleast_1d(g(res.x[None, :]))[0])
        if abs(gv - c) > 1e-3 * span:
            return np.inf, res.x
        return float(R[0] @ R[0]) - chi0, res.x

    out = []
    for sgn in (-1.0, 1.0):
        lim = L if sgn < 0 else U
        a_, x_a = g0, fit.theta.copy()
        b_ = None
        step = 0.01 * span
        while True:
            c = g0 + sgn * step
            if (c - lim) * sgn >= 0:
                v, x = dchi(lim, x_a)
                if v <= level:
                    a_ = lim
                else:
                    b_ = lim
                break
            v, x = dchi(c, x_a)
            if v > level:
                b_ = c
                break
            a_, x_a = c, x
            step *= 3.0
        if b_ is None:
            out.append(a_)
            continue
        for _ in range(30):
            m = 0.5 * (a_ + b_)
            v, x = dchi(m, x_a)
            if v > level:
                b_ = m
            else:
                a_, x_a = m, x
            if abs(b_ - a_) <= rel_tol * span:
                break
        out.append(0.5 * (a_ + b_))
    return out[0], out[1]


def _damped_step(Js, r, blo, bhi, lam, cap):
    """argmin ||r + Js d||^2 + lam ||D d||^2 in the box, with D the column norms; steps capped."""
    dn = np.sqrt(np.sum(Js * Js, axis=0))
    dn = np.where(dn > 0, dn, 1.0)
    A = np.vstack([Js, np.sqrt(lam) * np.diag(dn)])
    b = np.concatenate([-r, np.zeros(Js.shape[1])])
    lo = np.maximum(blo, -cap)
    hi = np.minimum(bhi, cap)
    try:
        sol = lsq_linear(A, b, bounds=(lo, hi), method="bvls")
    except Exception:
        sol = lsq_linear(A, b, bounds=(lo, hi), method="trf")
    return sol.x


GN_ABS = 0.01  # Gauss-Newton convergence test: predicted reduction <= GN_ABS + GN_REL chi2 (chi2 units)
GN_REL = 1e-5
GN_LAM = 1e-12  # damping of the Gauss-Newton test step (numerical regularisation only)


def gn_prediction(Js, r, blo, bhi):
    """The (nearly) undamped Gauss-Newton step in the box, capped at Problem.STEP_CAP scales, and its predicted
    chi2 reduction. For a quadratic chi2 = r'r with Hessian 2 J'J, the predicted reduction of the full step is
    chi2 - chi2_min, and every linear function a.theta lies within sqrt(pred) times its noise SD
    sqrt(a' (J'J)^-1 a) of its value at the optimum (Cauchy-Schwarz): a prediction of 0.01 bounds the distance
    of every key from the optimum by 0.1 SD."""
    d = _damped_step(Js, r, blo, bhi, GN_LAM, Problem.STEP_CAP)
    lin = r + Js @ d
    return d, float(r @ r) - float(lin @ lin)


def lm_solve(obj, x0, max_iter=40, abs_tol=1e-4, rel_tol=1e-9, converge=False, stats=None):
    """Bounded Levenberg-Marquardt on an object with ``space``, ``residuals(Th)`` and ``jacobian(th)``.

    Each step solves min ||r + J d||^2 + lam ||D d||^2 within the box (D the scaled column norms; lam never
    below Problem.LAM_MIN and steps capped at Problem.STEP_CAP scales, since the problems are
    ill-conditioned along flat nuisance directions). A step is accepted when chi2 falls; lam adapts to the
    ratio of actual to predicted reduction. Stops when the predicted reduction is below
    abs_tol + rel_tol chi2 (absolute, so an exact fit terminates too). Returns (theta, chi2, J, r).

    ``converge=True`` (review finding 5): the damping floor makes a damped step crawl along a shallow valley,
    and a small damped step is no evidence of an optimum. Each iteration then also tries the undamped
    Gauss-Newton step in the box (``gn_prediction``), backtracking by halves, keeps whichever of it and the
    damped step lowers chi2 more, and the fit stops only when the Gauss-Newton step predicts a reduction of
    at most GN_ABS + GN_REL chi2 (or when no step lowers chi2, or after ``max_iter`` iterations). ``stats``
    (a dict) receives the iterations, the last Gauss-Newton prediction and whether the test was met."""
    sp = obj.space
    lo, hi, sc = sp.lo, sp.hi, sp.scale
    th = np.clip(np.asarray(x0, float), lo, hi)
    J, r = obj.jacobian(th)
    chi2 = float(r @ r)
    lam = 1e-3
    conv = False
    pred_gn = np.nan
    it = 0
    for it in range(max_iter):  # noqa: B007
        Js = J * sc[None, :]
        blo = (lo - th) / sc
        bhi = (hi - th) / sc
        cand = None
        if converge:
            d_gn, pred_gn = gn_prediction(Js, r, blo, bhi)
            if pred_gn <= GN_ABS + GN_REL * chi2:
                conv = True
                break
            for frac in (1.0, 0.5, 0.25, 0.125):
                tn = np.clip(th + frac * d_gn * sc, lo, hi)
                Rn, _ = obj.residuals(tn[None, :])
                c2 = float(Rn[0] @ Rn[0])
                if c2 < chi2:
                    cand = (tn, c2)
                    break
        accepted = False
        for _ in range(10):
            d = _damped_step(Js, r, blo, bhi, lam, Problem.STEP_CAP)
            lin = r + Js @ d
            pred = chi2 - float(lin @ lin)
            if pred <= abs_tol + rel_tol * chi2:
                break
            tn = np.clip(th + d * sc, lo, hi)
            Rn, _ = obj.residuals(tn[None, :])
            c2 = float(Rn[0] @ Rn[0])
            rho = (chi2 - c2) / pred
            if c2 < chi2:
                accepted = True
                lam = max(Problem.LAM_MIN, lam / 5.0) if rho > 0.75 else (lam if rho > 0.25 else lam * 3.0)
                break
            lam *= 10.0
        if accepted and (cand is None or c2 < cand[1]):
            cand = (tn, c2)
        if cand is None:
            break
        gain = chi2 - cand[1]
        th = cand[0]
        J, r = obj.jacobian(th)
        chi2 = float(r @ r)
        if not converge and gain <= abs_tol + rel_tol * chi2:
            break
    if stats is not None:
        stats.update(iterations=it + 1, pred_gn=float(pred_gn), converged=bool(conv))
    return th, chi2, J, r


class Constrained:
    """A problem with one extra residual (g(theta) - c) / eps that pins a scalar function g at c."""

    def __init__(self, problem, g, c, eps):
        self.p = problem
        self.g = g
        self.c = c
        self.eps = eps
        self.space = problem.space

    def residuals(self, Th):
        R, info = self.p.residuals(Th)
        gv = np.atleast_1d(self.g(Th))
        return np.concatenate([R, ((gv - self.c) / self.eps)[:, None]], axis=1), info

    def jacobian(self, th):
        h = self.p.steps(th)
        P = th.size
        Th = np.repeat(th[None, :], P + 1, axis=0)
        Th[1 + np.arange(P), np.arange(P)] += h
        R, _ = self.residuals(Th)
        return (R[1:] - R[0][None, :]).T / h[None, :], R[0]


def profile_exact(problem, fit, g, g0, key_bounds, level=PROFILE_95, guess=None, scale_chi2=1.0, max_evals=14,
                  solve_at=None, x_starts=None, return_thetas=False):
    """Profile-likelihood interval of g(theta) by constrained refits (the exact profile). On each side the
    endpoint solves sqrt(Delta chi2(c) / scale_chi2) = sqrt(level): the square root of a profile is close
    to linear in c, so a safeguarded secant (Illinois regula falsi once bracketed) converges in a few
    constrained fits, each a warm-started Levenberg-Marquardt. ``guess``: the first trial point on each side
    (the linearised interval, or the Asimov endpoints on a realisation). ``x_starts``: (lo side, hi side)
    parameter vectors that start the first constrained fit on each side (the Asimov endpoints' parameters
    moved by the realisation's shift; review finding 6). ``solve_at(c, x0) -> (theta, chi2, reachable)``
    replaces the constrained refit (a magnitude profiled inside the variable projection). Returns (lo, hi),
    clipped to the key's bounds, and with ``return_thetas`` also the parameters at each endpoint."""
    L, U = key_bounds
    span = (U - L) if np.isfinite(U - L) else max(abs(g0), 1.0)
    eps = 1e-5 * span
    chi0 = fit.chi2
    root = np.sqrt(level)

    def f_of(c, x0):
        if solve_at is not None:
            th, chi2_raw, reachable = solve_at(c, x0)
            d = (chi2_raw - chi0) / scale_chi2
            if not reachable:
                d = max(d, 100.0 * level)
            return np.sqrt(max(d, 0.0)) - root, th
        cp = Constrained(problem, g, c, eps)
        th, chi2, J, r = lm_solve(cp, x0, max_iter=8, abs_tol=0.01)
        R, _ = problem.residuals(th[None, :])
        gv = float(np.atleast_1d(g(th[None, :]))[0])
        d = (float(R[0] @ R[0]) - chi0) / scale_chi2
        if abs(gv - c) > 1e-3 * span:
            d = max(d, 100.0 * level)  # c not reachable: treat as excluded
        return np.sqrt(max(d, 0.0)) - root, th

    out, thetas = [], []
    for side, sgn in ((0, -1.0), (1, 1.0)):
        lim = L if sgn < 0 else U
        lo_c = min(g0, lim)
        hi_c = max(g0, lim)
        a, fa, xa = g0, -root, fit.theta.copy()
        x_first = None if x_starts is None or x_starts[side] is None else np.asarray(x_starts[side], float)
        step = abs((guess[side] if guess is not None else g0) - g0)
        step = min(max(step, 1e-3 * span), abs(lim - g0)) if np.isfinite(lim) else max(step, 1e-3 * span)
        c = g0 + sgn * step
        b = fb = None
        n = 0
        while n < max_evals:  # secant from (g0, -root) until bracketed
            c = float(np.clip(c, lo_c, hi_c))
            fc, x = f_of(c, x_first if (n == 0 and x_first is not None) else xa)
            n += 1
            if fc > 0:
                b, fb = c, fc
                break
            if c == lim:
                a, fa, xa = c, fc, x
                break
            slope = (fc - fa) / (c - a) if c != a else 0.0
            a, fa, xa = c, fc, x
            nxt = c - fc / slope if slope * sgn > 0 else g0 + 2.0 * (c - g0)
            c = nxt if (nxt - c) * sgn > 0 else g0 + 2.0 * (c - g0)
        if b is None:
            out.append(a)
            thetas.append(xa)
            continue
        last = 0
        while n < max_evals and abs(b - a) > 1e-4 * span:
            m = b - fb * (b - a) / (fb - fa)
            if not (min(a, b) < m < max(a, b)):
                m = 0.5 * (a + b)
            fm, x = f_of(m, xa)
            n += 1
            if abs(fm) < 0.02 * root:
                a = b = m
                xa = x
                break
            if fm > 0:
                b, fb = m, fm
                if last == 1:
                    fa *= 0.5
                last = 1
            else:
                a, fa, xa = m, fm, x
                if last == -1:
                    fb *= 0.5
                last = -1
        out.append(0.5 * (a + b))
        thetas.append(xa)
    if return_thetas:
        return (out[0], out[1]), thetas
    return out[0], out[1]


def profile_magnitude(problem, fit, name, key_bounds, level=PROFILE_95, scale_chi2=1.0, max_evals=12):
    """Exact profile-likelihood interval of one fault magnitude of the problem's hypothesis, in the fit's
    linear units (review finding 5: F3 magnitudes get W and the tolerance-information rule as F1 keys do).

    * A plant fault's magnitude is a parameter: ``profile_exact`` with g(theta) = that column.
    * A sensor fault's magnitude is profiled inside the variable projection (with its onset and mode): it
      is pinned at each trial value (``TagTerm.pin``), and the plant parameters are refitted.

    ``key_bounds``: the admissible range of the magnitude (for a sensor fault the fitted sign's
    [m_min, m_max]). Returns (value at the optimum, lo, hi)."""
    hyp = problem.hyp
    tgt = hyp.target(name)
    if name in SENSOR_FAULTS:
        term = next(t for t in problem.terms if t.obs.tag == tgt)
        g0 = float(fit.info[tgt]["fault"][0][2])

        def solve_at(c, x0):
            term.pin = float(c)
            try:
                if len(problem.space):
                    th, chi2, _, _ = lm_solve(problem, x0, max_iter=8, abs_tol=0.01)
                else:
                    th = np.zeros(0)
                    R, _ = problem.residuals(th[None, :])
                    chi2 = float(R[0] @ R[0])
            finally:
                term.pin = None
            return th, chi2, True

        lo, hi = profile_exact(problem, fit, None, g0, key_bounds, level, scale_chi2=scale_chi2, max_evals=max_evals,
                               solve_at=solve_at)
        return g0, lo, hi
    key = f"{name}@{tgt}" if tgt else name
    j = problem.space.index(key)
    g0 = float(fit.theta[j])
    a = np.zeros(len(problem.space))
    a[j] = 1.0
    lin = profile_linear(fit, problem.space, a, g0, key_bounds, level, scale_chi2)
    lo, hi = profile_exact(problem, fit, lambda Th: np.atleast_2d(Th)[:, j], g0, key_bounds, level, guess=lin,
                           scale_chi2=scale_chi2, max_evals=max_evals)
    return g0, lo, hi
