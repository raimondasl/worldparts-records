"""The UV block of a treatment train (AVMIN.md section 9.1): the duty sensor AIT-201 only.

Reading = i0 x lamp(hours) x lamp_k x sleeve(t) x (UVT/UVT_ref)^(sensor water layer) + offset (per recalibration
segment), with lamp hours from the operating log (they accrue while the pump delivers), the sleeve factor falling
linearly between wipes (a rate that also carries the sensor window's drift, which resets at the same wipes), an
initial sleeve state before the first wipe, and the UVT analyser's input bias. No hydraulic simulation is needed.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from ..fit.noise import centred_median
from ..fit.project import project
from .nuisance import basis_of, setting_family


class UVBlock:
    def __init__(self, world, setting="wide"):
        b = world.b
        self.world = world
        self.tag = world.uv_tag
        self.setting = setting
        fam = setting_family(setting)
        self.fam = fam
        ins = b.instrument(self.tag)
        self.ins = ins
        j = world.cols[self.tag]
        y = b.hist.values[:, j]
        bad = world.all_bad_base.copy()
        uvt_tag = world.i_uvt.tag
        if uvt_tag in world.driver_bad:
            bad |= world.driver_bad[uvt_tag]
        self.valid = world.valid[:, j] & ~bad
        self.y = y
        t = world.t
        run = world.log.on[0] & world.log.in_service
        self.hours = world.lamp_hours0 + np.concatenate([[0.0], np.cumsum(run[:-1])]) * 60.0 / 3600.0
        self.hours_end = world.hours_end()
        last = np.full(t.size, t[0])
        for tw in world.log.wipes:
            last = np.where(t >= tw, tw, last)
        self.days = (t - last) / 86400.0
        first = min(world.log.wipes) if world.log.wipes else np.inf
        self.before = t < first
        self.uvt = world.uvt
        uv = world.tr0.uv
        self.uv = uv
        nz = world.noise[self.tag]
        ref = centred_median(np.where(self.valid, y, np.nan))
        ref = np.where(np.isfinite(ref), ref, y)
        self.sig = nz.sigma_rows(ref)
        rec = world.log.recal.get(self.tag, ())
        self.seg = np.searchsorted(np.asarray(sorted(rec), float), t, side="right") if rec else np.zeros(t.size, int)
        self.nseg = int(self.seg.max()) + 1
        if setting == "narrow":
            self.hw = fam["bias"]["half_width"]["uv"][0] / 100.0 * ins.i_new
            bu = fam["bias"]["half_width"]["uvt"][0]
        else:
            self.hw = ins.stated_abs()
            bu = world.i_uvt.stated_abs()
        rate = fam["sleeve_rate_per_day"]
        drift = fam["uv_window_drift_pct_30d"]
        self.rate_box = (float(rate[0]), float(rate[1]) - float(drift[0]) / 100.0 / 30.0)
        self.s0_box = tuple(float(v) for v in fam["sleeve0"])
        self.uvt_box = (-bu, bu)
        self.rows = np.flatnonzero(self.valid)
        self.labels = dict(rate=fam["sleeve_label"] + "; carries the sensor window drift " + fam["drift_label"],
                           sleeve0=fam["sleeve_label"], b_uvt="input bias of the UVT analyser (stated or prior)")

    def lamp(self, lamp_k=1.0):
        return self.uv.lamp_output(self.hours, lamp_k)

    def predict(self, rate, s0, b_uvt, lamp_k, rows):
        sf = np.maximum(1.0 - rate * self.days[rows], 0.5)
        sf = np.where(self.before[rows], np.maximum(sf - s0, 0.5), sf)
        uvt = self.uvt[rows] - b_uvt
        return self.uv.sensor(self.uv.lamp_output(self.hours[rows], lamp_k), sf, uvt)

    def lamp_k_box(self, m_lo=0.0, m_hi=60.0):
        L = float(self.uv.lamp_output(self.hours_end))
        return (1.0 - m_hi / 100.0) / L, (1.0 - m_lo / 100.0) / L

    def magnitude(self, lamp_k):
        return 100.0 * (1.0 - float(self.uv.lamp_output(self.hours_end, lamp_k)))

    def residual(self, x, with_k, rows=None, y=None):
        """The block's weighted residuals after the offset projection. y (H3b, fit.expected): data in place of the
        logged AIT-201 values, on every row (the expected delta chi2 fits a world to another's noise-free
        prediction)."""
        rows = self.rows if rows is None else rows
        rate, s0, bu = x[0], x[1], x[2]
        k = x[3] if with_k else 1.0
        yh = self.predict(rate, s0, bu, k, rows)
        yy = self.y if y is None else y
        r, coef, nc = project(yy[rows], yh, self.sig[rows], self.seg[rows], self.nseg, "offset", self.hw)
        return r, coef, nc

    def noise_free(self, fit):
        """A fit's noise-free prediction of AIT-201 on the block's rows (the model plus its projected offsets), as an
        array over the record (NaN off the rows)."""
        names = list(fit["x"])
        x = np.array([fit["x"][n] for n in names])
        with_k = "f:uv_lamp_degraded" in fit["x"]
        r, _, _ = self.residual(x, with_k)
        out = np.full(self.y.size, np.nan)
        out[self.rows] = self.y[self.rows] - r * self.sig[self.rows]
        return out

    def fit_to(self, y, with_k=False, k_box=None, x0=None):
        """The block's least-squares fit to data y in place of the log (H3b, fit.expected), from x0 (a fit's 'x') and
        the block's own starts; returns (chi2, x)."""
        lo = [self.rate_box[0], self.s0_box[0], self.uvt_box[0]]
        hi = [self.rate_box[1], self.s0_box[1], self.uvt_box[1]]
        names = ["uv_rate", "uv_sleeve0", "b_uvt"]
        if with_k:
            a, z = k_box or self.lamp_k_box()
            lo.append(a)
            hi.append(z)
            names.append("f:uv_lamp_degraded")
        lo, hi = np.array(lo), np.array(hi)
        hi = np.where(hi <= lo, lo + 1e-12, hi)
        starts = [0.5 * (lo + hi)]
        if x0:
            starts.insert(0, np.clip(np.array([x0.get(n, 0.5 * (a + b)) for n, a, b in zip(names, lo, hi,
                                                                                        strict=True)]), lo, hi))
        best = None
        for s in starts:
            fr = least_squares(lambda x: self.residual(x, with_k, y=y)[0], s, bounds=(lo, hi), method="trf",
                               x_scale="jac", max_nfev=200, xtol=1e-10, ftol=1e-10)
            c = float(fr.fun @ fr.fun)
            if best is None or c < best[0]:
                best = (c, fr.x)
        return best[0], dict(zip(names, map(float, best[1]), strict=True))

    def binding_rows(self, fit, tol=1e-6):
        """H3b (fit.censor): the UV block's boxes a fit presses on. The sleeve rate's box is [rate_lo, rate_hi + the
        window drift]: its upper end carries the drift (row 10, G), its lower end is the sleeve rate's own bound (J;
        review of the H3b build, 2026-10-17: either end was coded G). The initial sleeve state is J and the UVT
        analyser's input bias D."""
        out = []
        boxes = (("uv_rate", self.rate_box, ("sleeve", "drift")), ("uv_sleeve0", self.s0_box, ("sleeve", "sleeve")),
                 ("b_uvt", self.uvt_box, ("bias", "bias")))
        for name, (lo, hi), (key_lo, key_hi) in boxes:
            if name not in fit["x"] or hi <= lo:
                continue
            v = float(fit["x"][name])
            e = tol * max(hi - lo, 1e-12)
            side = "lo" if v <= lo + e else ("hi" if v >= hi - e else None)
            if side is not None:
                key = key_lo if side == "lo" else key_hi
                out.append(dict(param=name, row=key, side=side, value=v, box=[float(lo), float(hi)],
                                basis=basis_of(self.fam, key)))
        return out

    def fit(self, with_k=False, k_box=None):
        """Least-squares fit of the block; returns dict(chi2, x, names, coef, n, p, magnitude)."""
        lo = [self.rate_box[0], self.s0_box[0], self.uvt_box[0]]
        hi = [self.rate_box[1], self.s0_box[1], self.uvt_box[1]]
        names = ["uv_rate", "uv_sleeve0", "b_uvt"]
        if with_k:
            a, z = k_box or self.lamp_k_box()
            lo.append(a)
            hi.append(z)
            names.append("f:uv_lamp_degraded")
        lo, hi = np.array(lo), np.array(hi)
        fixed = hi <= lo
        hi = np.where(fixed, lo + 1e-12, hi)
        best = None
        starts = [0.5 * (lo + hi)]
        if with_k:
            for frac in (0.1, 0.5, 0.9):
                s = 0.5 * (lo + hi)
                s[3] = lo[3] + frac * (hi[3] - lo[3])
                starts.append(s)
        s = 0.5 * (lo + hi)
        s[0] = lo[0] + 0.2 * (hi[0] - lo[0])
        starts.append(s)
        for x0 in starts:
            fr = least_squares(lambda x: self.residual(x, with_k)[0], x0, bounds=(lo, hi), method="trf",
                               x_scale="jac", max_nfev=200, xtol=1e-10, ftol=1e-10)
            c = float(fr.fun @ fr.fun)
            if best is None or c < best[0]:
                best = (c, fr.x)
        c, x = best
        r, coef, nc = self.residual(x, with_k)
        p = int(np.sum(~fixed)) + nc
        out = dict(chi2=c, x=dict(zip(names, map(float, x), strict=True)), coef=[float(v) for v in coef],
                   n=int(self.rows.size), p=p, ncols=nc)
        if with_k:
            out["magnitude"] = self.magnitude(x[3])
        else:
            out["magnitude_none"] = self.magnitude(1.0)
        return out
