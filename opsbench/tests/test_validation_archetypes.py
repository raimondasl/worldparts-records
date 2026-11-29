"""Filtration and treatment-train forward models of the validation engine (sealed appendix A6).

With the plant's hidden nuisance values placed on the oracle's parametrisation (its loss diagonals), the
oracle at the true parameters reproduces opsim's export averages from the true inputs: the deposit
dynamics (fine sequence, fouling at backwash starts, the Euler half-step lag), the flow split and the
train's network solve. The reference forms differ from the oracle's.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from opsim.faults import Fault
from opsim.water import viscosity
from validation.clean import Samples
from validation.diagnosis import truth_hyp
from validation.fixtures import filtration_task, train_task
from validation.models.station import diag_rough, diag_u
from validation.pipeline import TaskContext
from validation.realise import truth_exports

T0, LNR0, TS, TD = 0.37, 0.21, 0.62, 0.28


def _true_samples(task):
    ex = truth_exports(task)
    n = ex["t"].size
    smp = Samples(idx={s.tag: np.arange(n) for s in task.sensors},
                  val={s.tag: np.asarray(ex["true"][s.tag], float) for s in task.sensors}, n_intervals=n)
    return smp, ex


def _theta(space, vals):
    missing = [nm for nm in space.names if nm not in vals]
    assert not missing, missing
    return np.array([vals[nm] for nm in space.names], float)


def _check(model, task, th, hyp, tol_sigma=0.1, tol_med=2e-6):
    """Largest error in units of the tag's 1-min noise sigma, and median relative error, per tag. (The
    largest dp error, about 0.05 sigma, is the record's last interval, whose historian average holds the
    final step's value: the scan beyond the last simulation step is clamped.)"""
    ctx = TaskContext(task)
    smp, ex = _true_samples(task)
    ev = ctx.bins.eval_idx
    model.set_inputs(smp, ctx.log, ev, ctx.t_int)
    pred = model.predict(th[None, :], hyp)
    worst, med = {}, {}
    for tag, p in pred.items():
        b = np.asarray(ex["true"][tag])[ev]
        sig = np.maximum(task.sensor_reals[tag].sigma_1min(b), 1e-12)
        worst[tag] = float(np.max(np.abs(p[0] - b) / sig))
        med[tag] = float(np.median(np.abs(p[0] - b) / np.maximum(np.abs(b), 1e-9)))
    print(task.task_id, {k: f"{v:.2g}" for k, v in worst.items()}, {k: f"{v:.2g}" for k, v in med.items()})
    assert max(worst.values()) <= tol_sigma, worst
    assert max(med.values()) <= tol_med, med
    return worst


def _filtration_on_diagonal(pl):
    return replace(pl, feed2=replace(pl.feed2, roughness=pl.feed2.roughness_stated * float(diag_rough(T0)),
                                     u_minor=float(diag_u(T0))),
                   outlet=replace(pl.outlet, roughness=pl.outlet.roughness_stated * float(diag_rough(T0)),
                                  u_minor=float(diag_u(T0))))


@pytest.mark.parametrize("faults", [[], [Fault("clogged_filter", 1.6, "F2")]])
def test_oracle_filtration_reproduces_opsim_at_the_truth(faults):
    from validation.models.filtration import OracleFiltration

    task = filtration_task(5, faults, n_filters=3, days=2.0, avg_s=60, header_pressure=True, per_filter_flow=True,
                           plant_hook=_filtration_on_diagonal)
    model = OracleFiltration(task)
    hyp = truth_hyp(task)
    vals = {"turb.drift": 0.0, "T.off": 0.0, "pipes.t": T0}
    for f, d in zip(task.plant.filters, model.filters, strict=True):
        q_r, t_r = task.rated[f.name]
        dp = float(f.clean_dp(q_r, float(viscosity(t_r))))
        kappa = task.plant.c_tss * f.capture
        vals.update({f"{f.name}.r": dp / d["dp_rated"], f"{f.name}.s": f.k_u * q_r**2 / dp,
                     f"{f.name}.A1": f.a_dep * kappa, f"{f.name}.B2": f.b_dep * kappa**2, f"{f.name}.firr": f.f_irr,
                     f"{f.name}.ub": f.u_branch, f"{f.name}.F0": 0.0, f"{f.name}.X0": 0.0})
    for fa in faults:
        vals[f"{fa.name}@{fa.target}"] = fa.magnitude
    th = _theta(model.param_space(hyp), vals)
    _check(model, task, th, hyp)


def _train_on_diagonal(tr):
    u = tr.unit
    pipes = {k: replace(getattr(tr, k), roughness=getattr(tr, k).roughness_stated * np.exp(LNR0),
                        u_minor=float(diag_u(T0))) for k in ("pipe1", "pipe2", "pipe3", "pipe4", "pipe5")}
    unit = replace(u, suction=replace(u.suction, roughness=u.suction.roughness_stated * float(diag_rough(TS)),
                                      u_minor=float(diag_u(TS))), u_strainer=float(diag_u(TS)),
                   discharge=replace(u.discharge, roughness=u.discharge.roughness_stated * float(diag_rough(TD)),
                                     u_minor=float(diag_u(TD))), u_check=float(diag_u(TD)))
    return replace(tr, unit=unit, filt=replace(tr.filt, u_branch=float(diag_u(T0))),
                   uv=replace(tr.uv, u_loss=float(diag_u(T0))), **pipes)


def _train_truth(task, model, hyp):
    tr = task.plant
    fl = tr.filt
    q_r, t_r = task.rated
    dp = float(fl.clean_dp(q_r, float(viscosity(t_r))))
    kappa = tr.c_tss * fl.capture
    ab = tr.unit.pump.asbuilt
    u, f = tr.unit.name, fl.name
    vals = {f"{u}.f_q": ab.f_q, f"{u}.f_h": ab.f_h, f"{u}.s_h": ab.s_h, f"{u}.f_l": ab.f_l, f"{u}.s_l": ab.s_l,
            f"{u}.ts": TS, f"{u}.td": TD, "pipes.lnr": LNR0, "pipes.t": T0, f"{f}.s": fl.k_u * q_r**2 / dp,
            f"{f}.A1": fl.a_dep * kappa, f"{f}.B2": fl.b_dep * kappa**2, f"{f}.firr": fl.f_irr, "turb.drift": 0.0,
            f"{f}.r": dp / model.doc["filt"]["dp_rated"], f"{f}.F0": 0.0, f"{f}.X0": 0.0, "T.off": 0.0,
            "uv.rate": task.cond.sleeve_rate}
    for fa in task.faults:
        key = f"{fa.name}@{fa.target}" if fa.name not in ("leak", "uv_lamp_degraded", "throttled_valve") else fa.name
        vals[key] = fa.magnitude
        if fa.name == "leak":
            vals["leak.beta"] = fa.beta
    return _theta(model.param_space(hyp), vals)


@pytest.mark.parametrize("control, faults", [
    ("fixed", []),
    ("valve_flow", [Fault("clogged_filter", 1.6, "F1")]),
    ("vfd_flow", [Fault("uv_lamp_degraded", 30.0)]),
    ("fixed", [Fault("leak", 6.0, beta=0.7)]),
])
def test_oracle_train_reproduces_opsim_at_the_truth(control, faults):
    """The train oracle (opsim's pump set and components with per-element parameters, the netstation
    solve with the train chain as its main, the deposit fixed point, the UV sensor) against opsim's
    simulate_train at the true parameters, from the true inputs, in every control mode."""
    from validation.models.train import OracleTrain

    task = train_task(3, faults, control=control, days=1.5, sensor_kw=dict(suction=True, flow2=True, speed=True),
                      plant_hook=_train_on_diagonal)
    model = OracleTrain(task)
    hyp = truth_hyp(task)
    th = _train_truth(task, model, hyp)
    _check(model, task, th, hyp)


def test_train_reference_forms_differ_from_the_oracle():
    from validation.models.train import OracleTrain, RefTrain

    task = train_task(3, [], control="fixed", days=1.0)
    o = OracleTrain(task)
    for variant in ("R-a", "R-b"):
        m = RefTrain(task, variant)
        assert m.chain.valve is not o.chain.valve and type(m.chain.valve) is not type(o.chain.valve)
        assert type(m.U) is not type(o.U)
        x = np.linspace(0.35, 0.95, 13)
        assert np.max(np.abs(m.chain.valve.kv(x) / o.chain.valve.kv(x) - 1)) > 1e-4
    assert RefTrain(task, "R-a").power and not RefTrain(task, "R-b").power


def test_f2_keys_of_the_oracle_at_the_truth_match_opsim():
    """F2 known answer: the oracle's forecast from the true parameters (its deposit state at the record end,
    a Heun integration on a 15-min step) gives opsim's hours to trigger (1-min explicit Euler) to about
    0.01 h, far inside the tolerance (10 % or 3 h), and the clean-bed drop and its rise exactly."""
    from validation.keys_f2 import F2Keys, with_f2
    from validation.models.filtration import OracleFiltration

    task = filtration_task(3, [], n_filters=3, days=4.0, avg_s=300, fouling_30d=0.04,
                           plant_hook=_filtration_on_diagonal)
    task = with_f2(task)
    model = OracleFiltration(task)
    hyp = truth_hyp(task)
    vals = {"turb.drift": 0.0, "T.off": 0.0, "pipes.t": T0}
    for f, d in zip(task.plant.filters, model.filters, strict=True):
        q_r, t_r = task.rated[f.name]
        dp = float(f.clean_dp(q_r, float(viscosity(t_r))))
        kappa = task.plant.c_tss * f.capture
        vals.update({f"{f.name}.r": dp / d["dp_rated"], f"{f.name}.s": f.k_u * q_r**2 / dp,
                     f"{f.name}.A1": f.a_dep * kappa, f"{f.name}.B2": f.b_dep * kappa**2, f"{f.name}.firr": f.f_irr,
                     f"{f.name}.ub": f.u_branch, f"{f.name}.F0": 0.0, f"{f.name}.X0": 0.0})
    th = _theta(model.param_space(hyp), vals)
    ctx = TaskContext(task)
    smp, _ = _true_samples(task)
    model.set_inputs(smp, ctx.log, ctx.bins.eval_idx, ctx.t_int)
    got = {k: float(v[0]) for k, v in F2Keys(task, model).values(th[None, :], hyp).items()}
    truth = task.truth
    for f in task.plant.filters:
        key = f"hours_to_trigger_{f.name}"
        assert abs(got[key] - truth[key]) <= 0.05, (key, got[key], truth[key])
    assert got["clean_bed_dp_bar"] == pytest.approx(truth["clean_bed_dp_bar"], rel=1e-6)
    assert got["fouling_rise"] == pytest.approx(truth["fouling_rise"], abs=1e-6)
