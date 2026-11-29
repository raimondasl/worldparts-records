"""Forward-model interface shared by the oracle and the reference estimators.

A forward model predicts, for rows of plant parameters theta (S, P) and a hypothesis, the error-free
reading of every observable tag at every evaluation sample: ``predict(Theta, hyp) -> {tag: (S, n_eval)}``.
Its inputs (measured temperatures and levels, the operating log) are set per realisation with
``set_inputs``. Sensor errors are not part of the forward model: the engine profiles them.
"""

from __future__ import annotations

import numpy as np

from opsim.faults import VOCABULARY
from opsim.water import G

from ..engine import SensorModel, sensor_model


def tag_reading(spec, value, rho):
    """Error-free reading in the tag's unit from a model signal (opsim.sensors.true_value)."""
    k = spec.kind
    if k == "flow":
        return value * 3600.0
    if k == "pressure":
        return rho * G * (value - spec.z_mount) / 1e5
    if k == "dp":
        return value / 1e5
    if k == "power":
        return value / 1e3
    if k == "level":
        return value - spec.z_mount
    if k == "position":
        return value * 100.0
    return value


class ForwardModel:
    """Base class. Subclasses set ``self.inputs_tags`` (signals taken from data as inputs) and implement
    ``param_space``, ``predict`` and optionally ``penalty`` and ``key_value``."""

    name = "model"
    sensor_mode = "oracle"

    def __init__(self, task):
        self.task = task
        self.specs = {s.tag: s for s in task.sensors}
        self.input_signals = set()

    # tags the model predicts (everything logged except its inputs and exact tags)
    def observable(self):
        out = []
        for s in self.specs.values():
            if s.signal in self.input_signals or s.kind in ("frequency", "command"):
                continue
            if self.supports(s.signal):
                out.append(s.tag)
        return out

    def supports(self, signal) -> bool:
        return True

    def sensor_model(self, spec, mode) -> SensorModel:
        return sensor_model(spec, mode)

    def sensor_fault_bounds(self, spec, name):
        """Magnitude bounds of a sensor-fault hypothesis in the fit's linear units (gain fraction or
        tag unit): 2 to 6 times the stated accuracy (A3, A5.1)."""
        acc = spec.accuracy_units()
        lo, hi = 2.0 * acc, 6.0 * acc
        if spec.fault_is_gain():
            lo, hi = lo / 100.0, hi / 100.0
        return lo, hi

    def penalty(self, Theta, hyp):
        return None

    def magnitude_bounds(self, name):
        v = VOCABULARY[name]
        return float(v.m_min), float(v.m_max)


def log_uniform_param(name, lo, hi):
    """(name, lo, hi, x0, scale) for a log-uniform nuisance parametrised by its logarithm."""
    a, b = np.log(lo), np.log(hi)
    return name, a, b, 0.5 * (a + b), (b - a) / 4.0


def station_inputs(model, samples, log, idx, t_int, stated):
    """Station model inputs at export intervals ``idx`` of one realisation: water temperature and sump and
    reservoir levels (measured, or the stated constant), and the operating log (pumps running, VFD
    frequency, valve position through the positioner). Returns (inputs dict, valid mask): a sample is
    invalid when a measured input would be interpolated across a longer gap than ``bins.input_gap`` allows
    (the oracle: 2 minutes; the references: MAX_INPUT_GAP intervals)."""
    from ..bins import input_gap, inputs_at

    idx = np.asarray(idx)
    n = idx.size
    valid = np.ones(n, bool)
    mg = input_gap(log.avg, getattr(model, "sensor_mode", "oracle") == "oracle")
    T = (inputs_at(samples, model.temp_tag.tag, idx, valid=valid, max_gap=mg) if model.temp_tag
         else np.full(n, stated["T"]))
    if model.level_tag is not None:
        zs = inputs_at(samples, model.level_tag.tag, idx, valid=valid, max_gap=mg) + model.level_tag.z_mount
        lvl = samples.val.get(model.level_tag.tag)
        level_mean = float(np.mean(lvl)) + model.level_tag.z_mount if lvl is not None and lvl.size else np.nan
    else:
        zs = np.full(n, float(stated["H_src"]))
        level_mean = np.nan
    zr = (inputs_at(samples, model.res_tag.tag, idx, valid=valid, max_gap=mg) + model.res_tag.z_mount
          if model.res_tag is not None else np.full(n, float(stated["H_res"])))
    inp = dict(T=T, H_src=zs, H_res=zr, on=log.on[:, idx], f=log.f[:, idx], x=log.x_valve[idx], t=t_int[idx], n=n,
               level_mean=level_mean, t0=float(t_int[0]), t_end=float(model.task.t_end))
    return inp, valid
