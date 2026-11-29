"""Per-task context and per-realisation data for each estimator.

``TaskContext`` caches what every realisation shares: the operating log, the export grid, the steady
bins (defined from the log), the truth exports and the Asimov observation template. ``prepare`` turns
one realisation (or the Asimov data set) into an estimator's binned observations and sets its forward
model's inputs.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import clean
from .bins import empirical_noise, make_bins, observe, warm_deadband
from .realise import operating_log, realisation, truth_exports


@dataclass(frozen=True)
class Estimator:
    name: str
    cleaning: str  # oracle | reference | naive
    sensor_mode: str  # oracle | reference | naive
    sigma_mode: str  # oracle | empirical


ORACLE = Estimator("oracle", "oracle", "oracle", "oracle")
RA = Estimator("R-a", "reference", "reference", "empirical")
RB = Estimator("R-b", "reference", "reference", "empirical")
R2 = Estimator("R2", "reference", "reference", "empirical")
NAIVE = Estimator("naive", "naive", "naive", "empirical")  # no bias profiled (A6.5)
ESTIMATORS = {e.name: e for e in (ORACLE, RA, RB, R2, NAIVE)}


def make_model(task, est: Estimator):
    """The estimator's forward model for this task's archetype and generator."""
    arch = task.archetype
    if est.name == "oracle":
        if task.generator == "G-epa":
            if arch != "station":
                raise KeyError(f"G-epa hosts the pump station only (sealed appendix A6.10), not {arch!r}")
            from .models.gepa import GepaOracleStation

            return GepaOracleStation(task)
        if arch == "station":
            from .models.station import OracleStation

            return OracleStation(task)
        if arch == "filtration":
            from .models.filtration import OracleFiltration

            return OracleFiltration(task)
        if arch == "train":
            from .models.train import OracleTrain

            return OracleTrain(task)
    if est.name in ("R-a", "R-b", "naive"):
        if arch == "station":
            from .models.refstation import RefStation

            return RefStation(task, variant=est.name)
        if arch == "filtration":
            from .models.filtration import RefFiltration

            return RefFiltration(task, variant=est.name)
        if arch == "train":
            from .models.train import RefTrain

            return RefTrain(task, variant=est.name)
    if est.name == "R2":
        from .models.epanet import EpanetStation

        return EpanetStation(task, oracle=False)
    raise KeyError((est.name, arch))


class TaskContext:
    """Shared, realisation-independent state of one task."""

    def __init__(self, task, must=None):
        self.task = task
        self.log = operating_log(task)
        self.exports = truth_exports(task)
        self.t_int = self.exports["t"]
        self.n_int = self.t_int.size
        exclude = None
        if task.archetype == "station":
            # no pump running with the valve shut: the isolated header pocket, not a steady network state
            on_any = np.any(self.log.on, axis=0)
            kv = task.plant.valve.kv(self.log.x_valve)
            exclude = (~on_any) & (kv <= 1e-9)
        elif task.archetype == "train":
            # pump stopped (the filter backwash): no flow, the chain heads are not a network state
            exclude = ~self.log.on[0]
        self.bins = make_bins(task, self.log, must=must, exclude=exclude)
        warm_deadband(task.sensors, self.log.avg)  # the oracle's deadband curves (disk-cached for the workers)
        self.asimov_samples = clean.asimov_samples(task, self.exports)
        self._templates = {}
        self.models = {}
        self.input_var = {}  # oracle-noise estimators: per tag, input-noise deviations (draws, evaluation samples)

    def model(self, est: Estimator):
        m = self.models.get(est.name)
        if m is None:
            m = make_model(self.task, est)
            self.models[est.name] = m
        return m

    def samples(self, est: Estimator, k: int | None, data=None, mask=None):
        """Kept samples of realisation k (None: the Asimov data set) under the estimator's cleaning."""
        if k is None:
            return self.asimov_samples
        if data is None:
            data, mask = realisation(self.task, k)
        if est.cleaning == "oracle":
            return clean.oracle_samples(self.task, data, mask, self.n_int)
        if est.cleaning == "reference":
            return clean.reference_samples(self.task, data, self.n_int, float(self.t_int[0]))
        return clean.naive_samples(self.task, data, self.n_int, float(self.t_int[0]))

    def observations(self, est: Estimator, samples, template=None, eval_valid=None, extra=None):
        """Binned observations. For the oracle, ``input_var`` adds the input-noise term (set once per task by
        ``setup_input_noise``) and ``extra`` the realisation's gap-fill term (``gap_input_deviations``)."""
        specs = self.task.sensors
        noise = None
        if est.sigma_mode == "empirical":
            noise = {s.tag: empirical_noise(s, samples, self.log.steady) for s in specs}
        iv = None
        st = self.input_var.get(est.name)
        if st is not None or extra:
            iv = {}
            for src in ((st or {}).get("dev", {}), extra or {}):
                for tag, d in src.items():
                    iv.setdefault(tag, []).append(d)
        return observe(self.bins, samples, specs, self.t_int, sigma_mode="oracle" if est.sigma_mode == "oracle"
                       else "empirical", noise=noise, template=template, eval_valid=eval_valid, input_var=iv)

    def setup_input_noise(self, est: Estimator, hyp, warm=None):
        """The oracle's errors-in-variables term (PREREGISTRATION 6.2 noise model; review finding 8): the
        measured inputs (temperature, levels, turbidity, UVT) carry their own noise into every prediction.
        The hypothesis ``hyp`` (the truth hypothesis the screen labels against) is fitted once to the Asimov
        data, the per-sample variance of each prediction from the inputs' noise is computed there
        (``input_noise_variance``), and the Asimov template is rebuilt with it. The same point (hypothesis and
        parameters) serves every realisation's gap-fill term (``gap_input_deviations``). A no-op for
        empirical-noise estimators (the references estimate their noise from the data) and when already set.
        Returns the Asimov fit (or None)."""
        if est.sigma_mode != "oracle" or est.name in self.input_var:
            return None
        from .diagnosis import fit_hypothesis

        model, obs = self.prepare(est, None)
        _, fit = fit_hypothesis(model, obs, hyp, est.sensor_mode, float(self.t_int[0]), self.task.t_end, warm=warm)
        self.input_var[est.name] = dict(dev=input_noise_variance(self, model, hyp, fit.theta), hyp=hyp,
                                        theta=np.asarray(fit.theta, float))
        self.prepare(est, None)
        return fit

    def prepare(self, est: Estimator, k: int | None, data=None, mask=None, asimov_noise=None):
        """(model, obs) of the estimator on realisation k (None: Asimov). On Asimov data an empirical-noise
        estimator uses ``asimov_noise`` (the noise it would estimate on a realisation) since noise-free
        data has none."""
        smp = self.samples(est, k, data, mask)
        model = self.model(est)
        model.bin_of = self.bins.bin_of  # R2 solves once per bin
        model.set_inputs(smp, self.log, self.bins.eval_idx, self.t_int)
        tmpl = self._templates.get(est.name)
        ev_ok = getattr(model, "eval_valid", None)
        if k is None:
            if est.sigma_mode == "empirical":
                if asimov_noise is None:
                    raise ValueError("Asimov data needs the estimator's noise estimate")
                obs = observe(self.bins, smp, self.task.sensors, self.t_int, sigma_mode="empirical",
                              noise=asimov_noise, eval_valid=ev_ok)
            else:
                obs = self.observations(est, smp, eval_valid=ev_ok)
            self._templates[est.name] = obs
            return model, obs
        extra = None
        st = self.input_var.get(est.name)
        if est.sigma_mode == "oracle" and st is not None:
            extra = gap_input_deviations(self, model, st["hyp"], st["theta"], smp, seed=k)
        obs = self.observations(est, smp, template=tmpl, eval_valid=ev_ok, extra=extra)
        return model, obs

    def noise_estimate(self, est: Estimator, k: int = 1):
        """An empirical-noise estimator's per-tag noise estimate from realisation k."""
        smp = self.samples(est, k)
        return {s.tag: empirical_noise(s, smp, self.log.steady) for s in self.task.sensors}


N_INPUT_DRAWS = 48  # Monte Carlo draws of the input noise (errors in variables): 20 % on a bin's term


def input_noise_variance(ctx, model, hyp, theta, samples=None, n_draws: int = N_INPUT_DRAWS, seed: int = 4242):
    """Per observable tag, the prediction's deviations (at the evaluation samples) caused by the noise of the
    measured inputs (errors in variables; review finding 8). The model is evaluated at ``theta`` under ``hyp``
    with its input tags (the ``input_signals`` a task logs) replaced by ``n_draws`` noisy copies of the
    noise-free data, each sample perturbed by the oracle's export noise of that input (A3 noise, quantisation,
    deadband: ``sigma_sample_oracle``). The Monte Carlo covers every way an input enters: instantaneously
    (viscosity from the temperature, the UV sensor from the UVT, heads from levels) and through the deposit
    integration (turbidity and its lag term), whose errors are correlated across the samples of a bin. The
    deviations are kept per draw, so that ``bins.observe`` takes the variance of each bin mean across the draws
    with the realisation's own kept samples (``bin_input_variance``); a tag whose input-noise variance is below
    1e-4 of its A3 noise is left out. The inputs are restored afterwards. Returns {tag: (n_draws, n_eval)}."""
    from .bins import sigma_sample_oracle
    from .clean import Samples

    task = model.task
    smp = ctx.asimov_samples if samples is None else samples
    specs = [s for s in task.sensors if s.signal in model.input_signals and s.tag in smp.idx]
    ev = ctx.bins.eval_idx
    theta = np.atleast_2d(np.asarray(theta, float))
    model.set_inputs(smp, ctx.log, ev, ctx.t_int)
    base = model.predict(theta, hyp)
    tags = list(base)
    out = {}
    if not specs:
        return out
    dev = {tag: np.zeros((n_draws, ev.size), np.float32) for tag in tags}
    rng = np.random.default_rng([int(task.seed), int(seed)])
    sd = {s.tag: sigma_sample_oracle(s, np.abs(smp.val[s.tag]), ctx.log.avg) for s in specs}
    try:
        for i in range(n_draws):
            val = dict(smp.val)
            for s in specs:
                val[s.tag] = smp.val[s.tag] + sd[s.tag] * rng.standard_normal(smp.val[s.tag].size)
            model.set_inputs(Samples(idx=smp.idx, val=val, n_intervals=smp.n_intervals), ctx.log, ev, ctx.t_int)
            pred = model.predict(theta, hyp)
            for tag in tags:
                d = np.asarray(pred[tag][0] - base[tag][0], float)
                dev[tag][i] = np.where(np.isfinite(d), d, 0.0)
    finally:
        model.set_inputs(smp, ctx.log, ev, ctx.t_int)
    for tag in tags:
        spec = model.specs[tag]
        a3 = sigma_sample_oracle(spec, np.abs(np.asarray(base[tag][0], float)), ctx.log.avg) ** 2
        if np.mean(dev[tag].astype(float) ** 2) > 1e-4 * np.mean(a3):
            out[tag] = dev[tag]
    return out


N_GAP_DRAWS = 16  # Monte Carlo draws of the fill error of an integrated input's long gaps (per realisation)


def gap_input_deviations(ctx, model, hyp, theta, samples, n_draws: int = N_GAP_DRAWS, seed: int = 0):
    """The prediction's deviations caused by the unknown values of an *integrated* input (turbidity, whose
    solids load the filter deposit accumulates) inside the long gaps of one realisation (removed frozen runs of
    up to 3 h, dropouts; a gap is long beyond ``bins.input_gap``: 2 intervals at 1-min exports, any gap at 5-
    and 15-min exports). The model fills a gap from the kept samples around it (``bins.integrated_input``), but
    the fill misses the process variation inside it, and the deposit carries the error until the next backwash
    (the train's filter dp read chi2/n 1.7-2.5 on realisations with two 3-h turbidity gaps). Each draw adds to
    every gap's fill the cross-validated error curve of the same fill on a pseudo-gap of the same length cut
    where the record is complete (``bins.gap_fill_errors``), with a random sign; the model is evaluated at
    ``theta`` under ``hyp`` (the point of ``setup_input_noise``). Returns {tag: (n_draws, n_eval)} for the tags
    it moves by more than 1e-4 of their A3 variance, or {} when there is no long gap (the inputs are restored)."""
    from .bins import gap_fill_errors, input_gap, integrated_input, long_gaps, sigma_sample_oracle
    from .clean import Samples

    sig = getattr(model, "integrated_signals", set())
    tags = [s.tag for s in model.task.sensors if s.signal in sig and s.tag in samples.idx]
    mg = input_gap(ctx.log.avg)  # 2 intervals at 1-min exports; every gap at 5- and 15-min exports
    gaps = {tag: long_gaps(samples, tag, mg) for tag in tags}
    if not any(gaps.values()):
        return {}
    ev = ctx.bins.eval_idx
    t_int = ctx.t_int
    theta = np.atleast_2d(np.asarray(theta, float))
    allidx = np.arange(ctx.n_int)
    fills = {tag: integrated_input(samples, tag, allidx, t_int) for tag in tags}
    errs = {(tag, a, b): gap_fill_errors(samples, tag, t_int, a, b, max_gap=mg) for tag in tags for a, b in gaps[tag]}
    model.set_inputs(samples, ctx.log, ev, t_int)
    base = model.predict(theta, hyp)
    dev = {tag: np.zeros((n_draws, ev.size), np.float32) for tag in base}
    rng = np.random.default_rng([int(ctx.task.seed), 5151, int(seed)])
    try:
        for i in range(n_draws):
            idx, val = dict(samples.idx), dict(samples.val)
            for tag in tags:
                series = fills[tag].copy()
                for a, b in gaps[tag]:
                    E = errs[(tag, a, b)]
                    if E.shape[0]:
                        series[a + 1:b] += (1.0 if rng.random() < 0.5 else -1.0) * E[rng.integers(E.shape[0])]
                idx[tag], val[tag] = allidx, series
            model.set_inputs(Samples(idx=idx, val=val, n_intervals=samples.n_intervals), ctx.log, ev, t_int)
            pred = model.predict(theta, hyp)
            for tag in base:
                d = np.asarray(pred[tag][0] - base[tag][0], float)
                dev[tag][i] = np.where(np.isfinite(d), d, 0.0)
    finally:
        model.set_inputs(samples, ctx.log, ev, t_int)
    out = {}
    for tag in base:
        a3 = sigma_sample_oracle(model.specs[tag], np.abs(np.asarray(base[tag][0], float)), ctx.log.avg) ** 2
        if np.mean(dev[tag].astype(float) ** 2) > 1e-4 * np.mean(a3):
            out[tag] = dev[tag]
    return out
