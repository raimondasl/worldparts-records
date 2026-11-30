"""One fitting problem: a world (hydraulic block), a hypothesis, a row mode, and the residual function for LM.

Residual vector = per tag, weighted residuals after projection of the bias segments and of a sensor-fault column,
followed by the soft ISO 9906 2B penalty entries of the as-built pumps.
"""

from __future__ import annotations

import numpy as np

from ..model.faults import Hyp
from .project import project, sensor_column


class Problem:
    def __init__(self, world, hyp: Hyp, vocab, mode="search", fixed=None, fault_bounds=None, sensor_bounds=None,
                 nuisance_bounds=None):
        self.world = world
        self.hyp = hyp
        self.mode = mode
        self.vocab = vocab
        params = list(world.nuisance())
        for fi in hyp.physical:
            params += world.fault_params(fi, vocab)
        seen = set()
        uniq = []
        for p in params:
            if p.name not in seen:
                uniq.append(p)
                seen.add(p.name)
        self.params = uniq
        self.fixed = dict(fixed or {})
        for p in self.params:
            if p.fixed and p.name not in self.fixed:
                self.fixed[p.name] = p.lo
        lo = {p.name: p.lo for p in self.params}
        hi = {p.name: p.hi for p in self.params}
        for k, (a, z) in (fault_bounds or {}).items():
            lo[k], hi[k] = a, z
        for k, (a, z) in (nuisance_bounds or {}).items():
            if k in lo:
                lo[k], hi[k] = max(lo[k], a), min(hi[k], z)
        self.free = [p for p in self.params if p.name not in self.fixed]
        self.names = [p.name for p in self.free]
        self.lo = np.array([lo[n] for n in self.names])
        self.hi = np.array([hi[n] for n in self.names])
        self.typ = np.array([max(abs(p.x0), 0.1 * (hi[p.name] - lo[p.name]), 1e-3) for p in self.free])
        self.x0 = np.array([p.x0 for p in self.free])
        # sensor faults: per tag (column over the observed rows, bounds)
        self.sensor = {}
        b = world.b
        t_end = float(world.t[-1] + 60.0)
        for fi in hyp.sensor:
            o = world.obs_by.get(fi.host)
            if o is None or o.sensor_fault != fi.name:
                raise ValueError(f"{fi.id}: host not an observation of that kind")
            if fi.name == "pressure_sensor_fault":
                a, z = -6.0 * o.acc, 6.0 * o.acc
            else:
                a, z = vocab[fi.name].lo, vocab[fi.name].hi
            if sensor_bounds and fi.id in sensor_bounds:
                a, z = sensor_bounds[fi.id]
            self.sensor[fi.host] = (fi, a, z, world.log.recal.get(fi.host, ()))
        self.t_end = t_end
        self.nsim = 0
        self.last = None
        self._b = b

    # ------------------------------------------------------------------------------------------------------------
    def pdict(self, x):
        d = dict(self.fixed)
        d.update(zip(self.names, np.asarray(x, float), strict=True))
        return d

    @property
    def batch_ok(self):
        """Speed-up A: the Jacobian's columns may be solved in one stacked call (a station, and the switch on)."""
        return bool(self.world.batch_capable and self.world.batch_jacobian)

    def evaluate(self, x, keep=False):
        p = self.pdict(x)
        res = self.world.simulate_memo(p, self.hyp, self.mode)  # an exact repeat reuses its solve (bit-identical)
        self.nsim += 1  # evaluations, solved or reused (the record's 'nsim')
        return self._residual(p, res, keep)

    def data(self, tag):
        """(rows, y, sigma, segments) of one observation tag in this problem's mode: the logged record. H3b
        (fit.expected.TargetProblem) puts another world's noise-free prediction in place of y."""
        return self.world.obs_data(self.mode, tag)

    def _residual(self, p, res, keep=False):
        """The weighted residual vector of a solved world at parameters p (readings, projection, penalty)."""
        w = self.world
        yh = w.readings(res, p, self.mode)
        out = []
        info = {}
        ncols = 0
        for o in w.obs:
            g, y, sig, seg = self.data(o.tag)
            if g.size == 0:
                continue
            yhat = yh[o.tag]
            extra = None
            if o.tag in self.sensor:
                fi, a, z, rc = self.sensor[o.tag]
                col = sensor_column(w.t[g], self.t_end, fi.form, fi.onset, rc)
                if fi.name == "flow_sensor_fault":
                    col = col * yhat / 100.0
                extra = (col, a, z)
            r, coef, nc = project(y, yhat, sig, seg, o.nseg, o.bias, o.hw, extra)
            ncols += nc
            out.append(r)
            if keep:
                info[o.tag] = dict(rows=g, y=y, yhat=yhat, sig=sig, coef=coef, r=r)
        pen = w.penalty(p)
        rv = np.concatenate(out + [pen]) if out else pen
        if keep:
            self.last = dict(p=p, info=info, aux=w.aux(res, p), ncols=ncols, pen=pen, res=res)
        self.ncols = ncols
        return rv

    def __call__(self, x):
        try:
            r = self.evaluate(x)
        except Exception:  # noqa: BLE001 - a non-convergent opsim solve is a bad point, not a crash
            self.failures = getattr(self, "failures", 0) + 1
            if getattr(self, "rsize", None) is None:
                raise
            return np.full(self.rsize, 1e4)
        self.rsize = r.size
        if not np.all(np.isfinite(r)):
            return np.full(r.size, 1e4)
        return r

    def call_many(self, xs):
        """``[self(x) for x in xs]`` with the simulations solved together (world.simulate_memo_many): the same
        residuals, evaluation count, failure count and memo use, point by point in order."""
        ps = [self.pdict(x) for x in xs]
        sims = self.world.simulate_memo_many(ps, self.hyp, self.mode)
        out = []
        for p, res in zip(ps, sims, strict=True):
            try:
                if isinstance(res, BaseException):
                    raise res
                self.nsim += 1
                r = self._residual(p, res)
            except Exception:  # noqa: BLE001 - as in __call__
                self.failures = getattr(self, "failures", 0) + 1
                if getattr(self, "rsize", None) is None:
                    raise
                out.append(np.full(self.rsize, 1e4))
                continue
            self.rsize = r.size
            out.append(r if np.all(np.isfinite(r)) else np.full(r.size, 1e4))
        return out

    def safe(self, x):
        try:
            return self(x)
        except Exception:  # noqa: BLE001 - a non-convergent opsim solve is a bad point, not a crash
            return None

    @property
    def n_obs(self):
        return self.world.rows[self.mode]["n"]
