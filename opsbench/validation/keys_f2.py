"""F2 keys: filter clogging forecast (PREREGISTRATION 4; sealed appendix A6.2).

Conventions (A6): the record ends with every filter in service; the forecast starts at the record end
with no backwash, the future feed flow (the mean setpoint of the record's last day), the stated future
turbidity and 15 C; ``trigger_bar`` is the stated backwash trigger (vessel dp, the same for every filter).

* ``hours_to_trigger_<filter>``: hours until the filter's vessel dp reaches the trigger;
* ``clean_bed_dp_bar``: the target filter's clean vessel drop (no deposit) after the latest backwash, at
  its rated flow and 15 C, in bar (fouling and any clogging included);
* ``fouling_real``: that clean-bed drop at the record end is at least 5 % above the record start;
* ``first_to_trigger``: the filter with the fewest hours.

Truth: opsim's own simulation from the truth state at the record end (``simulate_filtration`` with
constant future drivers on its 1-min grid). Estimators: the same forecast with their fitted forms and
states (``FiltModel.forecast``), a Heun integration on a 15-min step.
"""

from __future__ import annotations

import numpy as np

from opsim.filtration import FiltrationCondition, FiltrationDrivers, simulate_filtration
from opsim.water import viscosity

H_MAX = 240.0


def f2_future(task):
    f2 = task.f2
    log_q = np.asarray(task.drivers.q_set, float)
    per_day = int(round(86400.0 / float(task.drivers.t[1] - task.drivers.t[0])))
    q = float(np.mean(log_q[-per_day:])) if f2.get("q_future") is None else float(f2["q_future"])
    return dict(q=q, turb=float(f2["turb_future"]), T=float(f2.get("T_future", 15.0)), trigger=float(f2["trigger_bar"]))


def f2_truth(task) -> dict:
    pl = task.plant
    sim = task.sim
    fut = f2_future(task)
    nf = len(pl.filters)
    M_end = [float(sim.signals[f"{fl.name}.M"][-1]) for fl in pl.filters]
    Mi_end = [float(sim.signals[f"{fl.name}.M_irr"][-1]) for fl in pl.filters]
    Mi_0 = [float(sim.signals[f"{fl.name}.M_irr"][0]) for fl in pl.filters]
    clog_end = [float(np.asarray(c).ravel()[-1]) if np.ndim(c) else float(c) for c in task.cond.clog] or [1.0] * nf
    if len(clog_end) < nf:
        clog_end += [1.0] * (nf - len(clog_end))
    N = int(H_MAX * 60) + 1
    t = np.arange(N) * 60.0
    drv = FiltrationDrivers(t=t, t_c=np.full(N, fut["T"]), z_src=np.zeros(N),
                            z_out=np.full(N, float(np.mean(task.drivers.z_out))), turb=np.full(N, fut["turb"]),
                            in_service=np.ones((nf, N), bool), on=np.ones(N, bool), q_set=np.full(N, fut["q"]))
    cond = FiltrationCondition(clog=tuple(clog_end), M0=tuple(M_end), M_irr0=tuple(Mi_end))
    res = simulate_filtration(pl, drv, cond)
    out = {}
    trig = fut["trigger"] * 1e5
    for fl in pl.filters:
        dp = res.signals[f"{fl.name}.dp"]
        k = np.flatnonzero(dp >= trig)
        if k.size == 0:
            h = H_MAX
        elif k[0] == 0:
            h = 0.0
        else:
            i = k[0]
            h = (t[i - 1] + (trig - dp[i - 1]) / (dp[i] - dp[i - 1]) * 60.0) / 3600.0
        out[f"hours_to_trigger_{fl.name}"] = float(h)
    tgt = task.f2["target"]
    j = [fl.name for fl in pl.filters].index(tgt)
    fl = pl.filters[j]
    q_r, _ = task.rated[tgt]
    mu15 = float(viscosity(15.0))
    c_end = fl.clean_dp(q_r, mu15, Mi_end[j], clog_end[j])
    c_0 = fl.clean_dp(q_r, mu15, Mi_0[j], 1.0)
    out["clean_bed_dp_bar"] = float(c_end / 1e5)
    out["fouling_rise"] = float(c_end / c_0 - 1.0)
    out["fouling_real"] = bool(out["fouling_rise"] >= 0.05)
    hrs = {fl.name: out[f"hours_to_trigger_{fl.name}"] for fl in pl.filters}
    out["first_to_trigger"] = min(hrs, key=hrs.get)
    return out


def with_f2(task, target=None, trigger_factor=1.6, turb_future=None):
    """Attach the F2 statement (A6 conventions) and its truth to a filtration task: the trigger is
    ``trigger_factor`` x the largest rated clean drop (bar), the future turbidity the record's mean."""
    from opsim.water import viscosity as mu

    pl = task.plant
    dps = [fl.clean_dp(task.rated[fl.name][0], float(mu(task.rated[fl.name][1]))) for fl in pl.filters]
    task.f2 = dict(target=target or pl.filters[0].name, trigger_bar=float(f"{trigger_factor * max(dps) / 1e5:.3g}"),
                   turb_future=float(np.mean(task.drivers.turb)) if turb_future is None else turb_future,
                   T_future=15.0)
    task.truth = f2_truth(task)
    return task


class F2Keys:
    """F2 key functions of a filtration model for the realisation whose inputs the model holds."""

    def __init__(self, task, model):
        self.task = task
        self.model = model
        self.fut = f2_future(task)
        self.names = [f["name"] for f in model.filters]
        self.target = task.f2["target"]
        self.KEYS = tuple(f"hours_to_trigger_{n}" for n in self.names) + ("clean_bed_dp_bar", "fouling_rise")

    def values(self, Theta, hyp, samples=None, which=None):
        m = self.model
        Theta = np.atleast_2d(Theta)
        space = m.param_space(hyp)
        want = set(self.KEYS if which is None else ([which] if isinstance(which, str) else which))
        tr = m.trajectory(Theta, hyp, space, m.inputs)
        out = {}
        j = self.names.index(self.target)
        if want & {"clean_bed_dp_bar", "fouling_rise"}:
            c_end = m.clean_bed(tr, j, F=tr["F_end"][j])
            c_0 = m.clean_bed(tr, j, F=tr["F_start"][j], clog=np.ones((Theta.shape[0], 1)))
            out["clean_bed_dp_bar"] = c_end / 1e5
            out["fouling_rise"] = c_end / c_0 - 1.0
        if any(k.startswith("hours_to_trigger") for k in want):
            hrs = m.forecast(tr, self.fut)
            for i, n in enumerate(self.names):
                out[f"hours_to_trigger_{n}"] = hrs[:, i]
        return out
