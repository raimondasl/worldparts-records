"""Numeric and boolean answer keys: truth definitions (A6), estimator key functions, per-realisation
estimates with profile-likelihood intervals, and the tolerance and determinability rules of
PREREGISTRATION 6.4.

F1 key definitions (sealed appendix A6; the F1 plant runs one pump at a time, the *target*):

* ``head_deficit_bep_pp``: at the end of the record, 100 (H_cat - H) / H_cat at the catalogue BEP flow and
  catalogue speed, H the delivered head of the pump as built and worn and H_cat the catalogue head at the
  catalogue BEP flow (plant.md's point at Q_bep, which is the catalogue fit's H_s; the fitted model's head
  there differs from it by the fit residual, up to 0.25 % of head, so the printed point is the definition an
  agent reads; generator stage, 2026-09-25);
* ``wire_to_water_efficiency_pct``: over the last 24 h during which the target ran, 100 sum(rho g q H) /
  sum(P_el), H the pump head (discharge less suction), P_el the motor (and drive) input;
* ``extra_energy_mwh_per_yr``: V_year (SE - SE_new) with SE = E/V the specific energy of the target over
  the record, V_year = mean daily delivered volume x 365, and SE_new that of a new pump (catalogue curve,
  no wear) in the same system: a fixed-speed pump delivers its own flow (so it runs fewer hours for the
  same volume); a VFD pump follows the same flow schedule at the speed that delivers it;
* ``deterioration_real``: the head deficit rose by at least 2 pp over the record (d1 - d0 >= 2, the wear
  deficit being linear in time from d0 to d1).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from .spec import (
    BOOLEAN_THRESHOLDS,
    DET_W,
    NONDET_W,
    PROFILE_90,
    PROFILE_95,
    RANGE_RULE,
    RANGES,
    TOL_INFO_RULE,
    floor_for,
)

J_PER_MWH = 3.6e9


# ------------------------------------------------------------------------------------------ F1 truth


def f1_wear_condition(unit, d0, d1, t):
    """UnitCondition.w(t) of a wear deficit linear in time from d0 to d1 (pp, versus the as-built curve)."""
    from opsim.pump import w_for_deficit

    t = np.asarray(t, float)
    frac = (t - t[0]) / max(t[-1] + (t[1] - t[0] if t.size > 1 else 60.0) - t[0], 1.0)
    m = d0 + (d1 - d0) * frac
    grid = np.linspace(min(d0, d1), max(d0, d1), 201) if d1 != d0 else np.array([d0, d0 + 1e-9])
    wg = w_for_deficit(unit.pump, grid)
    return np.interp(m, grid, wg)


def f1_truth(task) -> dict:
    """Truth values of the F1 keys from the truth simulation (1-min grid) and opsim counterfactuals."""
    from opsim.pump import AsBuilt, delivered_head_at, w_for_deficit
    from opsim.station import simulate_station
    from opsim.water import G

    st = task.plant
    sim = task.sim
    drv = task.drivers
    tgt = task.f1["target"]
    i = [u.name for u in st.units].index(tgt)
    u = st.units[i]
    d0, d1 = task.f1["d0"], task.f1["d1"]
    s = sim.signals
    dt = float(drv.t[1] - drv.t[0])
    on = s[f"{tgt}.on"] > 0
    run = np.flatnonzero(on)
    last = run[-int(round(86400.0 / dt)):]
    hyd = s["rho"] * G * s[f"{tgt}.q"] * s[f"{tgt}.H"]
    eta = 100.0 * np.sum(hyd[last]) / np.sum(s[f"{tgt}.P_el"][last])
    # versus the catalogue head at the catalogue BEP flow (plant.md's point at Q_bep, the fit's H_s)
    head_def = 100.0 * (u.pump.h_s - delivered_head_at(u.pump, u.pump.q_s, 1.0, w_for_deficit(u.pump, d1))) / u.pump.h_s
    # energy counterfactual
    V = np.sum(s[f"{tgt}.q"][run]) * dt
    E = np.sum(s[f"{tgt}.P_el"][run]) * dt
    days = task.t_end / 86400.0
    v_year = V / days * 365.0
    new_units = list(st.units)
    new_units[i] = replace(u, pump=u.pump.with_asbuilt(AsBuilt()))
    st_new = replace(st, units=tuple(new_units))
    ucs = list(task.cond.units)
    ucs[i] = replace(ucs[i], w=0.0)
    cond_new = replace(task.cond, units=tuple(ucs))
    if u.drive is None:
        r = simulate_station(st_new, drv, cond_new)
        se_new = np.sum(r[f"{tgt}.P_el"][run]) / np.sum(r[f"{tgt}.q"][run])
    else:
        f = np.asarray(drv.f, float).copy()
        q_act = s[f"{tgt}.q"]
        fa = f[i].copy()
        fb = fa * 0.97
        qa = simulate_station(st_new, replace(drv, f=_setrow(f, i, fa)), cond_new)[f"{tgt}.q"]
        qb = simulate_station(st_new, replace(drv, f=_setrow(f, i, fb)), cond_new)[f"{tgt}.q"]
        for _ in range(8):
            with np.errstate(divide="ignore", invalid="ignore"):
                fc = np.where(on & (np.abs(qb - qa) > 0), fb - (qb - q_act) * (fb - fa) / (qb - qa), fb)
            fc = np.clip(fc, 5.0, 60.0)
            fa, qa = fb, qb
            fb = fc
            r = simulate_station(st_new, replace(drv, f=_setrow(f, i, fb)), cond_new)
            qb = r[f"{tgt}.q"]
            if np.max(np.abs(qb - q_act)[on]) <= 1e-9 * max(np.max(q_act), 1e-9):
                break
        se_new = np.sum(r[f"{tgt}.P_el"][run]) / np.sum(q_act[run])
    extra = v_year * (E / V - se_new) / J_PER_MWH
    return dict(head_deficit_bep_pp=float(head_def), wire_to_water_efficiency_pct=float(eta),
                extra_energy_mwh_per_yr=float(extra), deterioration_real=bool(d1 - d0 >= 2.0), rise=float(d1 - d0))


def _setrow(f, i, row):
    out = f.copy()
    out[i] = row
    return out


# ------------------------------------------------------------------------------- estimator key functions


class F1Keys:
    """F1 key functions g(theta) of a station model (oracle or reference) for one realisation's inputs."""

    KEYS = ("head_deficit_bep_pp", "wire_to_water_efficiency_pct", "extra_energy_mwh_per_yr", "rise")

    def __init__(self, ctx, model, target, max_energy_samples=150, max_eff_samples=96):
        self.ctx = ctx
        self.model = model
        self.target = target
        log = ctx.log
        i = model.names.index(target)
        self.i = i
        on = log.on[i] & log.steady
        run = np.flatnonzero(on)
        per_day = int(round(86400.0 / log.avg))
        last = run[-per_day:]
        self.eff_idx = last[:: max(1, int(np.ceil(last.size / max_eff_samples)))]
        step = max(1, int(np.ceil(run.size / max_energy_samples)))
        self.en_idx = run[::step]
        self.frac_running = float(np.mean(log.on[i]))
        self.days = ctx.task.t_end / 86400.0

    def _inputs(self, samples, idx):
        inp, valid = self.model.make_inputs(samples, self.ctx.log, idx, self.ctx.t_int)
        return inp, valid

    def values(self, Theta, hyp, samples, which=None):
        """Key values (S,) for parameter rows Theta, with inputs from ``samples`` (one realisation);
        ``which``: compute only these keys."""
        m = self.model
        Theta = np.atleast_2d(Theta)
        space = m.param_space(hyp)
        tgt = self.target
        want = set(self.KEYS if which is None else ([which] if isinstance(which, str) else which))
        out = {}
        if "head_deficit_bep_pp" in want:
            out["head_deficit_bep_pp"] = m.head_deficit_end(Theta, space, tgt)
        if "rise" in want:
            out["rise"] = Theta[:, space.index(f"{tgt}.d1")] - Theta[:, space.index(f"{tgt}.d0")]
        if "wire_to_water_efficiency_pct" in want:
            out.update(self._efficiency(Theta, hyp, space, samples))
        if "extra_energy_mwh_per_yr" in want:
            inp, valid = self._inputs(samples, self.en_idx)
            out["extra_energy_mwh_per_yr"] = self.energy(Theta, hyp, space, inp, valid)
        return out

    def _efficiency(self, Theta, hyp, space, samples):
        m = self.model
        tgt = self.target
        out = {}
        inp, valid = self._inputs(samples, self.eff_idx)
        sig = m.simulate(Theta, hyp, space=space, inputs=inp, keep_warm=False)
        rho = sig["rho"]
        from opsim.water import G

        v = valid[None, :]
        hyd = np.sum(np.where(v, rho * G * sig[f"{tgt}.q"] * sig[f"{tgt}.H"], 0.0), axis=1)
        pel = np.sum(np.where(v, sig[f"{tgt}.P_el"], 0.0), axis=1)
        out["wire_to_water_efficiency_pct"] = 100.0 * hyd / pel
        return out

    def energy(self, Theta, hyp, space, inp, valid):
        m = self.model
        tgt = self.target
        i = self.i
        sig = m.simulate(Theta, hyp, space=space, inputs=inp, keep_warm=False)
        v = valid[None, :]
        q = np.where(v, sig[f"{tgt}.q"], 0.0)
        pel = np.where(v, sig[f"{tgt}.P_el"], 0.0)
        nv = max(int(valid.sum()), 1)
        q_mean = q.sum(axis=1) / nv
        se = pel.sum(axis=1) / np.maximum(q.sum(axis=1), 1e-12)
        v_year = q_mean * self.frac_running * 86400.0 * 365.0
        m.newpump = tgt
        try:
            if m.units_have_drive(i):
                S = Theta.shape[0]
                f0 = inp["f"].copy()
                target_q = sig[f"{tgt}.q"]
                fa = np.tile(f0[i], (S, 1))
                fb = fa * 0.97

                batched = S > 1 and getattr(m, "per_row_frequency", False)

                def qn(fr):
                    ii = dict(inp)
                    if batched:
                        # every parameter set with its own frequency row, in one evaluation (the oracle's station
                        # models; the set-by-set loop was two thirds of a VFD F1 oracle realisation). The network
                        # solve is elementwise and the slip iteration only continues on converged elements, so the
                        # values equal the set-by-set loop's (bit-identical on the G-epa and G-ind VFD draws
                        # checked, tests/test_sequential.py); the references keep the loop
                        ff = np.tile(f0, (1, S))
                        ff[i] = fr.reshape(-1)
                        ii["f"] = ff
                        ii["f_per_row"] = True
                        sg = m.simulate(Theta, hyp, space=space, inputs=ii, keep_warm=False)
                        return sg[f"{tgt}.q"], sg[f"{tgt}.P_el"]
                    # one frequency row per parameter set: evaluate set by set
                    outq = np.empty_like(fr)
                    outp = np.empty_like(fr)
                    for s_ in range(S):
                        ff = f0.copy()
                        ff[i] = fr[s_]
                        ii["f"] = ff
                        sg = m.simulate(Theta[s_:s_ + 1], hyp, space=space, inputs=ii, keep_warm=False)
                        outq[s_] = sg[f"{tgt}.q"][0]
                        outp[s_] = sg[f"{tgt}.P_el"][0]
                    return outq, outp

                qa, _ = qn(fa)
                qb, pb = qn(fb)
                for _ in range(8):
                    with np.errstate(divide="ignore", invalid="ignore"):
                        fc = np.where(np.abs(qb - qa) > 0, fb - (qb - target_q) * (fb - fa) / (qb - qa), fb)
                    fa, qa = fb, qb
                    fb = np.clip(fc, 5.0, 60.0)
                    qb, pb = qn(fb)
                    if np.max(np.abs(qb - target_q)) <= 1e-8 * max(float(np.max(target_q)), 1e-9):
                        break
                se_new = np.where(v, pb, 0.0).sum(axis=1) / np.maximum(q.sum(axis=1), 1e-12)
            else:
                sg = m.simulate(Theta, hyp, space=space, inputs=inp, keep_warm=False)
                qn_ = np.where(v, sg[f"{tgt}.q"], 0.0)
                se_new = np.where(v, sg[f"{tgt}.P_el"], 0.0).sum(axis=1) / np.maximum(qn_.sum(axis=1), 1e-12)
        finally:
            m.newpump = None
        return v_year * (se - se_new) / J_PER_MWH


# ------------------------------------------------------------------------------------- key statistics


def key_range(name):
    base = name.split("_F")[0] if name.startswith("hours_to_trigger") else name
    if base.startswith("hours_to_trigger"):
        return RANGES["hours_to_trigger"]
    return RANGES[base]


def interval_answer(est_kind, value, lo95, hi95, lo90, hi90, rng):
    """An estimator's answer to a numeric key: cannot_determine when its interval exceeds half the plausible
    range (references: the 90 % interval, PREREGISTRATION 6.5; the oracle: its 95 % profile interval, the
    interval that defines determinability in 6.4), otherwise the estimate with its 90 % interval."""
    L, U = rng
    lo, hi = (lo95, hi95) if est_kind == "oracle" else (lo90, hi90)
    if hi - lo > 0.5 * (U - L):
        return "cannot_determine"
    return {"value": float(np.clip(value, L, U)), "lo90": float(lo90), "hi90": float(hi90)}


def key_statistics(name, truth, est_vals, widths95, floor_extra=None, kind="estimate_or_undetermined", rng=None,
                   floor_key=None):
    """SD, W, determinability and tolerance of a numeric key from the oracle's per-realisation estimates
    and 95 % profile interval widths (PREREGISTRATION 6.4). Returns a dict with a ``reject`` reason or None.

    Rules, in order (every one logged as the rejection reason):

    * W in the gray band (0.2, 0.5): rejected (6.4);
    * an ``estimate`` key (no cannot_determine answer: F1 extra energy, the F2 keys, F3 magnitudes) with
      W > 0.2: rejected, since it could only be graded as determinable (review finding 10);
    * a determinable key with 2 tol > 0.35 (U - L): rejected (6.4, the range rule; every kept key);
    * a determinable key whose median 95 % profile half-width exceeds tol: rejected. tol = max(3 SD, floor)
      uses the noise-only spread of the realisations (they share the realised nuisance), while the interval
      carries the nuisance too; a tolerance narrower than the data's information would make a pass depend on
      where an optimiser stops in a flat valley (review finding 7; A6.5 "tolerance and information")."""
    L, U = rng if rng is not None else key_range(name)
    est = np.asarray(est_vals, float)
    widths = np.asarray(widths95, float)
    sd = float(np.std(est, ddof=1)) if est.size > 1 else 0.0
    W = float(np.median(widths)) / (U - L)
    half = 0.5 * float(np.median(widths))
    det = None
    reject = None
    if W <= DET_W:
        det = True
    elif W >= NONDET_W:
        det = False
    else:
        reject = f"W = {W:.3f} in the gray band ({DET_W}, {NONDET_W})"
    if kind == "estimate" and W > DET_W:
        reject = reject or f"estimate key not determinable: W = {W:.3f} > {DET_W} (no cannot_determine answer)"
        det = None
    fk = floor_key or (name if not name.startswith("hours_to_trigger") else "hours_to_trigger")
    fl = floor_for(fk, truth, floor_extra)
    tol = max(3.0 * sd, fl)
    if det and 2.0 * tol > RANGE_RULE * (U - L):
        reject = f"2 tol = {2 * tol:.3g} > {RANGE_RULE} (U - L)"
    elif det and TOL_INFO_RULE and half > tol:
        reject = f"tolerance {tol:.3g} narrower than the median 95 % half-width {half:.3g}"
    return dict(sd=sd, W=W, half95=half, determinable=det, tol=tol, floor=fl, reject=reject, range=(L, U))


def boolean_margin(name, true_quantity, tol):
    """A boolean key is kept only if the true state lies at least one tolerance from its threshold."""
    thr = BOOLEAN_THRESHOLDS[name]
    return abs(true_quantity - thr) >= tol


__all__ = ["F1Keys", "f1_truth", "f1_wear_condition", "interval_answer", "key_statistics", "boolean_margin",
           "PROFILE_90", "PROFILE_95"]
