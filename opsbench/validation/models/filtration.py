"""Filtration forward models (archetype b, flow-controlled feed; sealed appendix A6): the oracle and the
reference estimators R-a and R-b, sharing the deposit dynamics and the flow split.

The plant: a controlled feed flow Q_feed (the setpoint schedule, a known input), the feed line with an
optional leak, 2 to 4 parallel pressure filters, the outlet to the clearwell. Each filter is a branch
h = alpha q + beta q|q| (vessel plus fittings); the flows split so that every in-service filter sees the
same header head difference. The deposit of each filter follows the solids it retains since its last
backwash; in *load units* X = M / kappa (kappa = c_TSS x capture, per filter), X grows at turbidity x
q / A and resets at a backwash, and the irreversible fouling adds f_irr a M at each backwash start.

Integration is at export resolution over the whole record, with the backwash bookkeeping of
``realise.backwash_bookkeeping`` from the 1-min operating log (in-service seconds after the last reset and
before a backwash start), so it reproduces opsim's 1-min explicit Euler for a rate that is constant over
an interval. The split and the deposits are coupled; three Picard passes (equal split first) converge
far below the data noise, because the split depends only weakly on the deposit.

Vessel drop (Pa) of filter j at flow q, viscosity mu (dp_r the stated clean drop at rated flow q_r and
temperature, times a rounding nuisance r in [0.995, 1.005]):

* oracle (opsim's media filter, A2): dp_r r [(1 - s)(mu / mu_r)(q / q_r) c (1 + F)(1 + A1 X + B2 X^2)
  + s (q / q_r)|q / q_r|], with s the underdrain share of the clean drop (U(0.1, 0.3) prior), A1 = a kappa,
  B2 = b kappa^2 (the products of the design priors), F the fouling factor a M_irr (F0 at the record start,
  plus f_irr A1 X at each backwash), c the ``clogged_filter`` factor (calibrated so the clean vessel
  drop at rated flow and temperature is m x rated at the record end, fouling included, as opsim does);
* R-a (power law, 6.5): dp_r r (mu / mu_r)(q / q_r)^n (1 + F)(1 + e1 X + e2 X^2), n in [1, 2];
  fouling F = F0 + g x (cumulative load of the record);
* R-b (linear plus quadratic, 6.5): as the oracle's form with the share in [0, 0.5] and R-a's fouling.

References use their own water correlations and the stated fittings K times a multiplier in [0.7, 1.3];
the oracle the realised-prior multiplier U(0.9, 1.1). The turbidity input's fouling drift (A3: up to
+3 % per 30 days, reset at cleaning) is an oracle nuisance; its gain bias is absorbed by A1 and B2.
"""

from __future__ import annotations

import numpy as np

from opsim.water import G, density, viscosity

from ..bins import input_gap, inputs_at, integrated_input
from ..doc import document_filtration
from ..engine import Param, ParamSpace
from .base import ForwardModel, tag_reading
from .refstation import RefPipe, ref_density, ref_viscosity

DAY = 86400.0


def oracle_f0_max(task) -> float:
    """Upper end of the oracle's prior on the initial fouling factor F0 = a M_irr at the record start: the
    generator's own prior (PREREGISTRATION 6.2: the oracle knows the generating priors). The generators start
    every filter with no irreversible deposit (M_irr0 = 0, so the documented rated clean drop is the drop at the
    record start), so F0 is fixed at 0 unless a task states a wider prior in ``task.info["F0_max"]``. (With the
    old box [0, 0.3], `none` reproduced a clean-bed ratio of about 1.3 at the box edge, nesting a
    `clogged_filter` truth at m_min; review finding 16.)"""
    info = task.info if isinstance(task.info, dict) else {}
    return float(info.get("F0_max", 0.0))


def oracle_x0_max(task) -> float:
    """Upper end of the oracle's prior on a filter's initial deposit X0 (load units) at the record start: the
    generator's own prior. The generators start every record after a backwash of every filter (events.csv lists
    it), so their prior is the point X0 = 0 and they state ``task.info["X0_max"] = 0``; the parameter is then
    left out. Tasks without the statement keep the engine's former box [0, 300] (generator stage, 2026-09-25;
    the A6.8 open item on X0)."""
    info = task.info if isinstance(task.info, dict) else {}
    return float(info.get("X0_max", 300.0))


def _recur(x0, keep, inc):
    """x[0] = x0; x[i+1] = keep[i] x[i] + inc[i] (keep in {0, 1}), vectorised over rows. Returns x of
    length n + 1 (the value at every interval start and at the end)."""
    S, n = inc.shape
    C = np.concatenate([np.zeros((S, 1)), np.cumsum(inc, axis=1)], axis=1)  # C[:, i+1] = sum_{k<=i} inc
    idx = np.arange(n)
    last = np.where(keep < 0.5, idx[None, :], -1)
    last = np.maximum.accumulate(last, axis=1)  # last reset at or before i
    out = np.empty((S, n + 1))
    out[:, 0] = x0
    base = np.where(last >= 0, np.take_along_axis(C, np.maximum(last, 0), axis=1), -x0[:, None])
    out[:, 1:] = C[:, 1:] - base
    return out


def branch_flow(delta, a, b):
    d = np.abs(delta)
    q = 2.0 * d / (a + np.sqrt(a * a + 4.0 * b * d))
    return np.sign(delta) * q, 1.0 / (a + 2.0 * b * q)


class FiltModel(ForwardModel):
    def __init__(self, task, variant="oracle"):
        super().__init__(task)
        self.variant = variant
        self.sensor_mode = "oracle" if variant == "oracle" else "reference"
        self.doc = document_filtration(task)
        self.filters = self.doc["filters"]
        self.names = [f["name"] for f in self.filters]
        self.nf = len(self.filters)
        self.input_signals = {"T", "turb_in", "H_down"}
        self.integrated_signals = {"turb_in"}  # inputs the deposit integrates (gaps filled)
        self.temp_tag = next((s for s in task.sensors if s.signal == "T"), None)
        self.turb_tag = next((s for s in task.sensors if s.signal == "turb_in"), None)
        self.down_tag = next((s for s in task.sensors if s.signal == "H_down"), None)
        self.pl = task.plant  # the oracle's knowledge of fittings diameters, pipes (stated values only are used)
        if variant == "oracle":
            self.mu = viscosity
            self.rho = density
        else:
            self.mu = ref_viscosity
            self.rho = ref_density
        self.newstate = None
        self.inputs = None

    def supports(self, signal):
        if "." in signal:
            return signal.split(".")[-1] in ("q", "dp")
        return signal in ("Q_feed", "Q_f", "H_in", "H_out", "H_leak")

    # ------------------------------------------------------------------------------------ inputs
    def set_inputs(self, samples, log, eval_idx, t_int):
        self.inputs, self.eval_valid = self.make_inputs(samples, log, eval_idx, t_int)
        self._split_warm = None

    def make_inputs(self, samples, log, eval_idx, t_int):
        task = self.task
        n = t_int.size
        allidx = np.arange(n)
        valid_all = np.ones(n, bool)
        mg = input_gap(log.avg, self.sensor_mode == "oracle")  # the oracle interpolates across 2 min at most
        T = (inputs_at(samples, self.temp_tag.tag, allidx, valid=valid_all, max_gap=mg) if self.temp_tag
             else np.full(n, 15.0))
        turb = (integrated_input(samples, self.turb_tag.tag, allidx, t_int) if self.turb_tag
                else np.full(n, task.stated["turb"]))
        down = (inputs_at(samples, self.down_tag.tag, allidx, valid=valid_all, max_gap=mg) + self.down_tag.z_mount
                if self.down_tag else np.full(n, task.stated.get("H_down", 0.0)))
        bk = getattr(task, "_fine", None)
        if bk is None:
            from ..realise import fine_sequence

            bk = fine_sequence(task, t_int, log.avg, log.steady)
            task._fine = bk
        q_set = log.extra["q_set"]
        clean = np.sort(np.asarray(self.turb_tag.clean_times if self.turb_tag else (), float))
        if clean.size:
            last = np.searchsorted(clean, t_int, side="right") - 1
            since = (t_int - np.where(last >= 0, clean[np.maximum(last, 0)], t_int[0])) / (30.0 * DAY)
        else:
            since = (t_int - t_int[0]) / (30.0 * DAY)
        dt_sim = float(task.drivers.t[1] - task.drivers.t[0])
        prod = np.maximum(turb * q_set, 1e-12)
        dlog = np.gradient(np.log(prod), t_int)
        lag = 1.0 - 0.5 * dt_sim * dlog
        inp = dict(T=T, turb=turb, H_down=down, q_set=q_set, svc=log.in_service, bk=bk, t=t_int, avg=log.avg,
                   eval_idx=np.asarray(eval_idx), n=np.asarray(eval_idx).size, since=since, lag=lag)
        return inp, valid_all[np.asarray(eval_idx)]

    # ------------------------------------------------------------------------------ parameters
    def param_space(self, hyp):
        ps = []
        naive = getattr(self, "name", "") == "naive"
        for f in ([] if naive else self.filters):
            nm = f["name"]
            ps.append(Param(f"{nm}.r", 0.995, 1.005, 1.0, 0.0025))
            if self.variant == "oracle":
                ps += [Param(f"{nm}.s", 0.1, 0.3, 0.2, 0.05),
                       Param(f"{nm}.A1", 0.2 * 1e-3 * 0.85, 0.8 * 2e-3 * 0.97, 5e-4, 3e-4),
                       Param(f"{nm}.B2", 0.0, 0.15 * (2e-3 * 0.97) ** 2, 1e-7, 1.5e-7),
                       Param(f"{nm}.firr", 0.0, 0.05, 0.01, 0.0125),
                       Param(f"{nm}.ub", 0.9, 1.1, 1.0, 0.05)]
            else:
                if self.variant == "R-a":
                    ps.append(Param(f"{nm}.n", 1.0, 2.0, 1.2, 0.25))
                else:
                    ps.append(Param(f"{nm}.s", 0.0, 0.5, 0.2, 0.125))
                ps += [Param(f"{nm}.A1", 0.0, 3e-3, 5e-4, 7.5e-4), Param(f"{nm}.B2", 0.0, 2e-6, 1e-7, 5e-7),
                       Param(f"{nm}.g", 0.0, 2e-5, 2e-6, 5e-6), Param(f"{nm}.ub", 0.7, 1.3, 1.0, 0.15)]
            f0_hi = oracle_f0_max(self.task) if self.variant == "oracle" else 0.3
            if f0_hi > 0:
                ps.append(Param(f"{nm}.F0", 0.0, f0_hi, min(0.02, f0_hi / 2), f0_hi / 4))
            x0_hi = oracle_x0_max(self.task) if self.variant == "oracle" else 300.0
            if x0_hi > 0:
                ps.append(Param(f"{nm}.X0", 0.0, x0_hi, min(10.0, x0_hi / 2), x0_hi / 4))
        if self.variant == "oracle":
            ps.append(Param("turb.drift", 0.0, 0.03, 0.01, 0.0075))
        if self.temp_tag is not None and not naive:
            # laminar bed loss is proportional to viscosity: the temperature transmitter's bias matters
            # (A3: +-0.15 K realised; references: the stated +-0.2 K)
            b = 0.15 if self.variant == "oracle" else 0.2
            ps.append(Param("T.off", -b, b, 0.0, b / 2))
        if any(s_.signal in ("H_in", "H_out", "H_leak") for s_ in self.task.sensors) and not naive:
            ps.append(Param("pipes.t", 0.0, 1.0, 0.5, 0.25) if self.variant == "oracle"
                      else Param("pipes.t", 0.7, 1.3, 1.0, 0.15))
        for name, tgt in hyp.faults:
            if name in ("pressure_sensor_fault", "flow_sensor_fault"):
                continue
            key = f"{name}@{tgt}" if tgt else name
            lo, hi = self.magnitude_bounds(name)
            ps.append(Param(key, lo, hi, np.sqrt(lo * hi) if lo > 0 else 0.5 * (lo + hi), (hi - lo) / 4, "fault"))
            if name == "leak":
                ps.append(Param("leak.beta", 0.5, 1.0 if self.variant == "oracle" else 1.5, 0.75, 0.125))
        return ParamSpace(ps)

    # --------------------------------------------------------------------------------- physics
    def _mu_rated(self, j):
        """Viscosity at filter j's rated temperature (a constant of the plant document), computed once: the
        forecast and the split call ``_coef`` about two million times per profile (exact: the same value)."""
        cache = self.__dict__.setdefault("_mu_r", {})
        if j not in cache:
            cache[j] = self.mu(self.filters[j]["t_rated"])
        return cache[j]

    def _coef(self, rows, j, mu, rho, X, F, clog):
        """alpha (m per m3/s) and beta (m per (m3/s)^2) of filter j's branch, and the vessel drop
        function's pieces, for arrays (S, n)."""
        f = self.filters[j]
        nm = f["name"]
        dp_r = f["dp_rated"] * rows[f"{nm}.r"][:, None]
        q_r = f["q_rated"]
        mu_r = self._mu_rated(j)
        dep = 1.0 + rows[f"{nm}.A1"][:, None] * X + rows[f"{nm}.B2"][:, None] * X * X
        if self.variant == "R-a":
            nexp = rows[f"{nm}.n"][:, None]
            lin_share = 1.0
            s = 0.0
        else:
            s = rows[f"{nm}.s"][:, None]
            lin_share = 1.0 - s
            nexp = None
        lin = dp_r * lin_share * (mu / mu_r) / q_r * clog * (1.0 + F) * dep  # Pa per (m3/s)
        quad = dp_r * s / q_r**2 if nexp is None else None  # Pa per (m3/s)^2
        ab = 0.25 * np.pi * f["d_branch"] ** 2
        kb = f["k_branch"] * rows[f"{nm}.ub"][:, None] / (2.0 * G * ab * ab)
        return lin, quad, nexp, kb, dp_r, q_r

    def _vessel(self, q, lin, quad, nexp, dp_r, q_r, mu, mu_r, F, dep_lin_only=None):
        if nexp is None:
            return lin * q + quad * q * np.abs(q)
        # power law: dp_r (mu/mu_r)(q/q_r)^n (1+F)(dep) with lin holding dp_r (mu/mu_r)/q_r (1+F) dep
        return lin * q_r * np.sign(q) * np.abs(q / q_r) ** nexp

    def _split(self, rows, Qf, mu, rho, X, F, clog, svc):
        """Flows of the in-service filters sharing Qf (S, n): Newton on the header difference."""
        S, n = Qf.shape
        pieces = [self._coef(rows, j, mu, rho, X[j], F[j], clog[j]) for j in range(self.nf)]
        delta = np.zeros((S, n))
        # start: the previous solve of this shape (a warm start: the same inputs, nearby parameters), else
        # the equal split with the head of the first in-service filter
        cnt = np.maximum(svc.sum(axis=0), 1)
        q0 = Qf / cnt[None, :]
        warm = getattr(self, "_split_warm", None)
        if warm is not None and warm[0].shape == (S, n):
            delta = warm[0].copy()
            qs = [q.copy() for q in warm[1]]
        else:
            for j, (lin, quad, nexp, kb, dp_r, q_r) in enumerate(pieces):
                h = (self._vessel(q0, lin, quad, nexp, dp_r, q_r, mu, None, None)) / (rho * G) + kb * q0 * q0
                delta = np.where(svc[j][None, :] & (delta == 0), h, delta)
            qs = [np.zeros((S, n)) for _ in range(self.nf)]
        for _ in range(30):
            tot = np.zeros((S, n))
            dtot = np.zeros((S, n))
            for j, (lin, quad, nexp, kb, _dp_r, q_r) in enumerate(pieces):
                if nexp is None:
                    a = lin / (rho * G)
                    b = quad / (rho * G) + kb
                    q, dq = branch_flow(delta, a, b)
                else:
                    # warm start from the previous Newton step's flow (the equal split at the first)
                    q, dq = self._powerlaw_flow(delta, lin, nexp, kb, q_r, rho, q0=np.where(qs[j] > 0, qs[j], q0))
                q = np.where(svc[j][None, :], q, 0.0)
                dq = np.where(svc[j][None, :], dq, 0.0)
                qs[j] = q
                tot += q
                dtot += dq
            step = (tot - Qf) / np.maximum(dtot, 1e-12)
            delta = np.maximum(delta - step, 1e-9)
            if np.max(np.abs(step) / np.maximum(delta, 1e-6)) < 1e-12:
                break
        if np.all(np.isfinite(delta)):
            self._split_warm = (delta.copy(), [q.copy() for q in qs])
        return qs, delta

    def _powerlaw_flow(self, delta, lin, nexp, kb, q_r, rho, q0=None):
        """Flow through h = (lin q_r / (rho g)) (q/q_r)^n + kb q^2 = delta (monotone, convex): Newton from
        ``q0`` or the quadratic-free guess."""
        c = lin * q_r / (rho * G)
        q = q_r * np.maximum(delta / np.maximum(c, 1e-12), 1e-12) ** (1.0 / nexp) if q0 is None else q0.copy()
        for _ in range(40):
            z = (q / q_r) ** (nexp - 1.0)
            h = c * z * (q / q_r) + kb * q * q
            dh = c * nexp / q_r * z + 2.0 * kb * q
            step = (h - delta) / np.maximum(dh, 1e-12)
            q = np.maximum(q - step, 1e-12)
            if np.max(np.abs(step) / q) < 1e-13:
                break
        dh = c * nexp / q_r * (q / q_r) ** (nexp - 1.0) + 2.0 * kb * q
        return q, 1.0 / dh

    def _rows(self, Theta, space):
        cols = {nm: Theta[:, j] for j, nm in enumerate(space.names)}
        S = Theta.shape[0]
        for f in self.filters:  # face values where a space has no such parameter (the naive estimator)
            nm = f["name"]
            for k, v in (("r", 1.0), ("s", 0.2), ("n", 1.0), ("A1", 5e-4), ("B2", 0.0), ("firr", 0.0), ("g", 0.0),
                         ("ub", 1.0), ("F0", 0.0), ("X0", 0.0)):
                cols.setdefault(f"{nm}.{k}", np.full(S, v))
        return cols

    def trajectory(self, Theta, hyp, space=None, inputs=None, passes=5, c_leak=None):
        """Deposits, fouling and flows over the whole record for parameter rows Theta, on the fine
        sequence (``realise.fine_sequence``): a steady interval is one element, a non-steady interval one
        element per minute with its own service state. The deposit recursion per element e of duration d:
        X_end = keep X_start + rate d (keep = 0 out of service), fouling += f_irr A1 X_start at a backwash
        start; the value used in an interval is the element's mid-point deposit."""
        space = space or self.param_space(hyp)
        inp = inputs or self.inputs
        Theta = np.atleast_2d(Theta)
        S = Theta.shape[0]
        rows = self._rows(Theta, space)
        if c_leak is not None:
            rows["_cleak"] = c_leak
        parent, dur, svc_f, start_f = inp["bk"]
        m = parent.size
        T = inp["T"][parent][None, :] - (rows["T.off"][:, None] if "T.off" in rows else 0.0)
        mu = self.mu(T)
        rho = self.rho(T)
        Qfeed = np.broadcast_to(inp["q_set"][parent][None, :], (S, m)).copy()
        turb = inp["turb"][parent][None, :] * np.ones((S, 1))
        if self.variant == "oracle":
            turb = turb / (1.0 + rows["turb.drift"][:, None] * inp["since"][parent][None, :])
            # opsim integrates the deposit by explicit Euler on its 1-min grid, with the turbidity and flow of
            # each step's start: 30 s before the middle of the export averages the model reads. The oracle
            # knows the scheme: the rate carries that half-step lag (first order in the inputs' slopes)
            turb = turb * inp["lag"][parent][None, :]
        # the value an export average sees: the historian averages a 1-s scan of the linearly interpolated
        # 1-min signal, so a linear ramp over an element is seen (dur - 1)/2 s after its start (oracle); the
        # references take the mid-point
        half = 0.5 * (dur - 1.0) if self.variant == "oracle" else 0.5 * dur
        clog = [np.ones((S, 1)) for _ in range(self.nf)]
        X0 = [rows[f"{f['name']}.X0"] for f in self.filters]
        F0 = [rows[f"{f['name']}.F0"] for f in self.filters]
        Xmid = [np.zeros((S, m)) for _ in range(self.nf)]
        F = [np.zeros((S, m)) + F0[j][:, None] for j in range(self.nf)]
        cnt = np.maximum(svc_f.sum(axis=0), 1)
        qs = [np.where(svc_f[j][None, :], Qfeed / cnt[None, :], 0.0) for j in range(self.nf)]
        clog_key = {tgt: f"clogged_filter@{tgt}" for name, tgt in hyp.faults if name == "clogged_filter"}
        Qf = Qfeed
        H = None
        X_end = [None] * self.nf
        F_end = [None] * self.nf
        for _ in range(passes):
            for j, f in enumerate(self.filters):
                nm = f["name"]
                on = svc_f[j][None, :]
                rate = np.where(on, turb * np.maximum(qs[j], 0.0) / f["area"], 0.0)
                keep = on.astype(float) * np.ones((S, 1))
                xs = _recur(X0[j], keep, rate * dur[None, :])
                Xmid[j] = np.where(on, xs[:, :-1] + rate * half[None, :], 0.0)
                if self.variant == "oracle":
                    dF = rows[f"{nm}.firr"][:, None] * rows[f"{nm}.A1"][:, None] * xs[:, :-1] * start_f[j][None, :]
                else:
                    dF = rows[f"{nm}.g"][:, None] * rate * dur[None, :]  # fouling linear in the cumulative load
                Fcum = np.concatenate([np.zeros((S, 1)), np.cumsum(dF, axis=1)], axis=1)
                F[j] = F0[j][:, None] + Fcum[:, :-1]
                X_end[j] = xs[:, -1]
                F_end[j] = F0[j] + Fcum[:, -1]
                if nm in clog_key:
                    mm = rows[clog_key[nm]]
                    s_ = rows[f"{nm}.s"] if self.variant != "R-a" else np.zeros(S)
                    Fe = F0[j] + Fcum[:, -1]
                    # clean vessel drop at rated flow and temperature = m x rated at the record end (A5.1)
                    c = (mm - s_) / ((1.0 - s_) * (1.0 + Fe)) if self.variant != "R-a" else mm / (1.0 + Fe)
                    clog[j] = np.maximum(c, 1.0)[:, None]
            Qf, QL, H = self._network(rows, hyp, Qfeed, mu, rho, Xmid, F, clog, svc_f, inp, S, parent)
            qs = H["qs"]
        # the export intervals' values: the steady intervals' single elements (non-steady ones are not in bins)
        n = inp["t"].size
        first = np.full(n, -1)
        first[parent[::-1]] = np.arange(m)[::-1]
        pick = lambda a: a[:, first]  # noqa: E731
        return dict(rows=rows, Xmid=[pick(x) for x in Xmid], F=[pick(x) for x in F], qs=[pick(q) for q in qs],
                    Qf=pick(Qf), QL=pick(QL), mu=pick(mu * np.ones((S, 1))), rho=pick(rho * np.ones((S, 1))),
                    clog=clog, H={k: pick(v) for k, v in H.items() if k != "qs"}, S=S, X_end=X_end, F_end=F_end,
                    F_start=F0, fine=dict(Xmid=Xmid, F=F, qs=qs, parent=parent, dur=dur))

    # ----------------------------------------------------------------------------------- F2 keys
    def clean_bed(self, tr, j, F, clog=None, T=15.0):
        """Clean vessel drop (Pa) of filter j at its rated flow and T, with fouling F (S,)."""
        rows = tr["rows"]
        S = tr["S"]
        mu = np.full((S, 1), float(self.mu(T)))
        rho = np.full((S, 1), float(self.rho(T)))
        cl = tr["clog"][j] if clog is None else clog
        lin, quad, nexp, kb, dp_r, q_r = self._coef(rows, j, mu, rho, np.zeros((S, 1)), F[:, None], cl)
        q = np.full((S, 1), q_r)
        return self._vessel(q, lin, quad, nexp, dp_r, q_r, mu, None, None)[:, 0]

    def forecast(self, tr, fut, dt=900.0, h_max=240.0):
        """Hours until each filter's vessel dp reaches the trigger, from the record-end state, under constant
        future flow, turbidity and temperature and no backwash (Heun steps of ``dt``). (S, nf)."""
        rows = tr["rows"]
        S = tr["S"]
        mu = np.full((S, 1), float(self.mu(fut["T"])))
        rho = np.full((S, 1), float(self.rho(fut["T"])))
        Q = np.full((S, 1), fut["q"])
        trig = fut["trigger"] * 1e5
        X = [x[:, None].copy() for x in tr["X_end"]]
        F = [f[:, None] for f in tr["F_end"]]
        svc = np.ones((self.nf, 1), bool)
        hours = np.full((S, self.nf), h_max)
        done = np.zeros((S, self.nf), bool)
        prev = None

        def state(Xs):
            qs, _ = self._split(rows, Q, mu, rho, Xs, F, tr["clog"], svc)
            dps = []
            for j in range(self.nf):
                lin, quad, nexp, kb, dp_r, q_r = self._coef(rows, j, mu, rho, Xs[j], F[j], tr["clog"][j])
                dps.append(self._vessel(qs[j], lin, quad, nexp, dp_r, q_r, mu, None, None)[:, 0])
            return qs, np.stack(dps, axis=1)

        n_steps = int(h_max * 3600.0 / dt)
        for k in range(n_steps + 1):
            qs, dp = state(X)
            new = (dp >= trig) & ~done
            if np.any(new):
                if prev is None:
                    hk = np.zeros_like(dp)
                else:
                    frac = (trig - prev) / np.maximum(dp - prev, 1e-12)
                    hk = ((k - 1) + np.clip(frac, 0.0, 1.0)) * dt / 3600.0
                hours = np.where(new, hk, hours)
                done |= new
            if np.all(done):
                break
            prev = dp
            r1 = [fut["turb"] * np.maximum(qs[j], 0.0) / self.filters[j]["area"] for j in range(self.nf)]
            Xp = [X[j] + dt * r1[j] for j in range(self.nf)]
            qs2, _ = state(Xp)
            X = [X[j] + 0.5 * dt * (r1[j] + fut["turb"] * np.maximum(qs2[j], 0.0) / self.filters[j]["area"])
                 for j in range(self.nf)]
        return hours

    def _network(self, rows, hyp, Qfeed, mu, rho, Xmid, F, clog, svc, inp, S, parent=None):
        """Split with the leak (if hypothesised) and the header heads."""
        pl = self.doc
        nu = mu / rho
        scal = rows.get("pipe_scaling", None)
        scal = np.zeros(S) if scal is None else scal
        feed2, outp = self._pipes(rows, S)
        Qf = Qfeed
        QL = np.zeros_like(Qfeed)
        c_leak = rows.get("_cleak")
        for _ in range(1 if c_leak is None else 25):
            qs, delta = self._split(rows, Qf, mu, rho, Xmid, F, clog, svc)
            ho, _ = outp.loss(Qf, nu)
            down = inp["H_down"] if parent is None else inp["H_down"][parent]
            H_out = down[None, :] + ho
            H_in = H_out + delta
            h2, _ = feed2.loss(Qf, nu, scal[:, None])
            HL = H_in + h2
            if c_leak is None:
                break
            beta = rows["leak.beta"][:, None]
            QLn = c_leak[:, None] * np.maximum(HL - pl["z_leak"], 0.0) ** beta
            Qf_new = Qfeed - QLn
            if np.max(np.abs(Qf_new - Qf)) <= 1e-12 * np.max(Qfeed):
                Qf, QL = Qf_new, QLn
                break
            Qf, QL = 0.5 * (Qf + Qf_new), QLn
        return Qf, QL, dict(qs=qs, H_in=H_in, H_out=H_out, H_leak=HL)

    def _pipes(self, rows, S):
        """Feed (after the leak point) and outlet pipes. Oracle: opsim's Pipe on the diagonal of the
        roughness (log-uniform [0.5, 2]) and minor-loss (U(0.9, 1.1)) priors; references: their friction
        form with a loss multiplier."""
        from dataclasses import replace as _rep

        pl = self.doc
        t = rows.get("pipes.t")
        if self.variant == "oracle":
            from .station import diag_rough, diag_u

            tt = np.full(S, 0.5) if t is None else t
            f2 = self.task.plant.feed2
            o = self.task.plant.outlet
            f2 = _rep(f2, roughness=(f2.roughness_stated * diag_rough(tt))[:, None], u_minor=diag_u(tt)[:, None])
            o = _rep(o, roughness=(o.roughness_stated * diag_rough(tt))[:, None], u_minor=diag_u(tt)[:, None])
            return f2, o
        m = np.ones(S) if t is None else t
        f2 = RefPipe(pl["feed2"], "colebrook" if self.variant != "R-a" else "swamee", mult=m[:, None])
        o = RefPipe(pl["outlet"], "colebrook" if self.variant != "R-a" else "swamee", mult=m[:, None])
        return f2, o

    def _leak_calibrate(self, rows, hyp, inp, S):
        """leak: C_L so that the leak is m % of the feed at the reference point (clean filters, all in
        service, 15 C, nominal feed)."""
        m = rows["leak"]
        Qr = np.full((S, 1), float(np.mean(inp["q_set"])))
        T = np.full((1, 1), 15.0)
        mu, rho = self.mu(T), self.rho(T)
        X = [np.zeros((S, 1)) for _ in range(self.nf)]
        F = [np.zeros((S, 1)) for _ in range(self.nf)]
        clog = [np.ones((S, 1)) for _ in range(self.nf)]
        svc = np.ones((self.nf, 1), bool)
        ref_inp = dict(H_down=np.array([float(np.mean(inp["H_down"]))]))
        c = np.full(S, 1e-4)
        rows = dict(rows)
        for _ in range(40):
            rows["_cleak"] = c
            Qf, QL, _ = self._network(rows, hyp, Qr, mu, rho, X, F, clog, svc, ref_inp, S)
            meas = 100.0 * QL[:, 0] / Qr[:, 0]
            cn = c * m / np.maximum(meas, 1e-12)
            if np.all(np.abs(cn - c) <= 1e-10 * c):
                c = cn
                break
            c = cn
        return c

    def simulate(self, Theta, hyp, space=None, inputs=None, keep_warm=True):
        """Signals at the evaluation samples (and the whole trajectory in ``self.last_traj``)."""
        space = space or self.param_space(hyp)
        inp = inputs or self.inputs
        Theta = np.atleast_2d(Theta)
        S = Theta.shape[0]
        c_leak = None
        if hyp.has("leak"):
            c_leak = self._leak_calibrate(self._rows(Theta, space), hyp, inp, S)
        tr = self.trajectory(Theta, hyp, space, inp, c_leak=c_leak)
        self.last_traj = tr
        ev = inp["eval_idx"]
        out = {}
        mu = tr["mu"]
        n = inp["t"].size
        for j, f in enumerate(self.filters):
            nm = f["name"]
            lin, quad, nexp, kb, dp_r, q_r = self._coef(tr["rows"], j, mu, tr["rho"], tr["Xmid"][j], tr["F"][j],
                                                         tr["clog"][j])
            q = tr["qs"][j]
            out[f"{nm}.q"] = q[:, ev]
            out[f"{nm}.dp"] = self._vessel(q, lin, quad, nexp, dp_r, q_r, mu, None, None)[:, ev]
        out["Q_f"] = tr["Qf"][:, ev]
        out["Q_feed"] = np.broadcast_to(inp["q_set"][None, :], (S, n))[:, ev]
        for k in ("H_in", "H_out", "H_leak"):
            out[k] = tr["H"][k][:, ev]
        out["rho"] = np.broadcast_to(tr["rho"], (S, n))[:, ev]
        return out

    def predict(self, Theta, hyp):
        sig = self.simulate(Theta, hyp)
        return {tag: tag_reading(self.specs[tag], sig[self.specs[tag].signal], sig["rho"]) for tag in self.observable()}


class OracleFiltration(FiltModel):
    name = "oracle"

    def __init__(self, task):
        super().__init__(task, "oracle")


class RefFiltration(FiltModel):
    def __init__(self, task, variant="R-a"):
        super().__init__(task, "R-b" if variant == "naive" else variant)
        self.name = variant
