"""Instruments: stated accuracy, realised error model (sealed appendix A3) and sensor faults.

A task draws one ``SensorRealisation`` per tag (biases, drift rates, an optional fault); the three
bundle realisations r1-r3 share it and differ only in noise and historian artefacts
(``opsim.historian``). Noise levels are stated for 1-minute averages; the 1-s scan noise is
sigma * sqrt(60) so that 1-minute averages of the scan have the stated sigma.

Error model per kind (A3; 'reading' = % of reading, 'span' = % of span):

    kind         stated accuracy           realised bias                 noise (1 min)       quant.
    flow         0.5 % reading             gain U(-0.4, 0.4) %           0.15 % reading      0.1 m3/h
    pressure     0.25 % span               offset U(-0.2, 0.2) % span    0.05 % span         0.01 bar
    dp           0.5 % span                offset U(-0.4, 0.4) % span    0.1 % span          -
    power        1 % reading               gain U(-0.8, 0.8) %           0.3 % reading       -
    level        5 mm                      offset U(-4, 4) mm            2 mm                -
    temperature  0.2 K                     offset U(-0.15, 0.15) K       0.05 K              -
    turbidity    2 % reading (>= 0.02 NTU) gain U(-1.5, 1.5) %,          1 % reading         -
                                           fouling drift +U(0, 3) % per 30 d (reset at cleaning)
    uv           5 % of new-lamp reading   offset U(-3, 3) % of new,     0.5 % reading (*)   -
                                           window drift -U(0, 5) % per 30 d (reset at cleaning) (*)
    uvt          0.5 %UVT                  offset U(-0.3, 0.3)           0.1                 -
    position     1 % travel                offset U(-0.8, 0.8) %         0.2 %               -
    frequency    exact (commanded value)   none                          none                -
    command      exact (commanded value)   none                          none                -
    speed (*)    0.25 % reading            gain U(-0.2, 0.2) %           0.05 % reading      1 rpm

(*) completed by the opsim session (A5 notes): the UV noise and drift magnitudes and the tachometer are
not in the A3 table.

A recalibration event redraws the bias from its prior (and clears a sensor fault); a cleaning event
resets the fouling drift. Sensor faults (F3 truths): a persistent offset from ``t_start``, or a linear
drift from ``t_start`` reaching the magnitude at the end of the record. For reading-based kinds the
fault is a gain error (magnitude in % of reading); for the others it is an offset in the tag's unit.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .water import G

# kind: (accuracy basis, stated, bias type, bias half-width, noise basis, sigma, quantum, unit)
KINDS = {
    "flow": dict(basis="reading", stated=0.5, bias="gain", b=0.4, nbasis="reading", sigma=0.15, quant=0.1,
                 unit="m3/h"),
    "pressure": dict(basis="span", stated=0.25, bias="offset_span", b=0.2, nbasis="span", sigma=0.05,
                     quant=0.01, unit="bar"),
    "dp": dict(basis="span", stated=0.5, bias="offset_span", b=0.4, nbasis="span", sigma=0.1, quant=0.0,
               unit="bar"),
    "power": dict(basis="reading", stated=1.0, bias="gain", b=0.8, nbasis="reading", sigma=0.3, quant=0.0,
                  unit="kW"),
    "level": dict(basis="abs", stated=0.005, bias="offset_abs", b=0.004, nbasis="abs", sigma=0.002, quant=0.0,
                  unit="m"),
    "temperature": dict(basis="abs", stated=0.2, bias="offset_abs", b=0.15, nbasis="abs", sigma=0.05,
                        quant=0.0, unit="degC"),
    "turbidity": dict(basis="reading", stated=2.0, stated_abs=0.02, bias="gain", b=1.5, nbasis="reading",
                      sigma=1.0, quant=0.0, unit="NTU", drift=(0.0, 3.0)),
    "uv": dict(basis="new_reading", stated=5.0, bias="offset_new", b=3.0, nbasis="reading", sigma=0.5,
               quant=0.0, unit="W/m2", drift=(-5.0, 0.0)),
    "uvt": dict(basis="abs", stated=0.5, bias="offset_abs", b=0.3, nbasis="abs", sigma=0.1, quant=0.0, unit="%"),
    "position": dict(basis="abs", stated=1.0, bias="offset_abs", b=0.8, nbasis="abs", sigma=0.2, quant=0.0,
                     unit="%"),
    "frequency": dict(basis="exact", stated=0.0, bias="none", b=0.0, nbasis="none", sigma=0.0, quant=0.0,
                      unit="Hz"),
    # a flow controller's output to its valve, in % travel (valve-flow trains; logged fix 2026-09-27)
    "command": dict(basis="exact", stated=0.0, bias="none", b=0.0, nbasis="none", sigma=0.0, quant=0.0,
                    unit="%"),
    "speed": dict(basis="reading", stated=0.25, bias="gain", b=0.2, nbasis="reading", sigma=0.05, quant=1.0,
                  unit="rpm"),
}
DRIFT_DAYS = 30.0


@dataclass(frozen=True)
class SensorSpec:
    """A historian tag. ``signal`` names the simulator signal; ``z_mount`` is the transmitter elevation
    (pressure) or the level zero (level), in m above datum; ``span`` is the 4-20 mA range in the tag's
    unit; ``i_new`` is the new-lamp reading for a UV sensor (W/m2)."""

    tag: str
    kind: str
    signal: str
    span: tuple
    z_mount: float = 0.0
    decimals: int = 3
    recal_times: tuple = ()
    clean_times: tuple = ()
    i_new: float = 0.0

    @property
    def unit(self) -> str:
        return KINDS[self.kind]["unit"]

    @property
    def span_width(self) -> float:
        return float(self.span[1] - self.span[0])

    def stated_accuracy(self) -> str:
        k = KINDS[self.kind]
        if k["basis"] == "reading":
            extra = f" or +-{k['stated_abs']} {k['unit']}" if "stated_abs" in k else ""
            return f"+-{k['stated']} % of reading{extra}"
        if k["basis"] == "span":
            return f"+-{k['stated']} % of span ({self.span[0]}-{self.span[1]} {k['unit']})"
        if k["basis"] == "new_reading":
            return f"+-{k['stated']} % of the new-lamp reading ({self.i_new} {k['unit']})"
        if k["basis"] == "abs":
            return f"+-{k['stated']} {k['unit']}"
        return "exact (commanded value)"

    def accuracy_units(self) -> float:
        """Stated accuracy in the fault-magnitude unit: % of reading for reading-based kinds, else the
        tag's unit."""
        k = KINDS[self.kind]
        if k["basis"] == "reading":
            return k["stated"]
        if k["basis"] == "span":
            return k["stated"] / 100.0 * self.span_width
        if k["basis"] == "new_reading":
            return k["stated"] / 100.0 * self.i_new
        return k["stated"]

    def fault_is_gain(self) -> bool:
        return KINDS[self.kind]["basis"] == "reading"


def true_value(spec: SensorSpec, sim) -> np.ndarray:
    """The instrument's error-free reading in its unit along the simulation grid."""
    s = sim.signals
    x = np.asarray(s[spec.signal], float)
    k = spec.kind
    if k == "flow":
        return x * 3600.0
    if k == "pressure":
        return s["rho"] * G * (x - spec.z_mount) / 1e5
    if k == "dp":
        return x / 1e5
    if k == "power":
        return x / 1e3
    if k == "level":
        return x - spec.z_mount
    if k in ("position", "command"):
        return x * 100.0
    return x.copy()


@dataclass(frozen=True)
class SensorFault:
    tag: str
    mode: str  # "offset" or "drift"
    magnitude: float  # signed; % of reading for reading-based kinds, else the tag's unit
    t_start: float = 0.0  # s


@dataclass
class SensorRealisation:
    """Task-level realised errors of one tag."""

    spec: SensorSpec
    bias_times: np.ndarray  # start times of bias segments (first is -inf)
    bias_values: np.ndarray  # bias per segment (fraction for gains, unit for offsets)
    drift_per_s: float = 0.0  # relative gain drift per second (turbidity, uv)
    fault: SensorFault | None = None
    extra: dict = field(default_factory=dict)

    def gain_offset(self, t):
        """Deterministic reading = true * (1 + gain) + offset along times t (no noise)."""
        k = KINDS[self.spec.kind]
        t = np.asarray(t, float)
        seg = np.searchsorted(self.bias_times, t, side="right") - 1
        b = self.bias_values[seg]
        gain = np.zeros_like(t)
        off = np.zeros_like(t)
        if k["bias"] == "gain":
            gain = gain + b
        elif k["bias"] in ("offset_span", "offset_abs", "offset_new"):
            off = off + b
        if self.drift_per_s:
            last = np.full_like(t, -np.inf)
            for tc in sorted(self.spec.clean_times):
                last = np.where(t >= tc, tc, last)
            t0 = self.extra.get("t_rec0", float(t[0]) if t.size else 0.0)
            since = t - np.where(np.isfinite(last), last, t0)
            gain = gain + self.drift_per_s * since
        f = self.fault
        if f is not None:
            t_end = self.extra.get("t_end", float(t[-1]) if t.size else 1.0)
            if f.mode == "offset":
                w = (t >= f.t_start).astype(float)
            else:
                w = np.clip((t - f.t_start) / max(t_end - f.t_start, 1.0), 0.0, 1.0)
            # a recalibration after the fault start clears it
            for tr in self.spec.recal_times:
                if tr > f.t_start:
                    w = np.where(t >= tr, 0.0, w)
            if self.spec.fault_is_gain():
                gain = gain + w * f.magnitude / 100.0
            else:
                off = off + w * f.magnitude
        return gain, off

    def reading(self, true, t):
        g, o = self.gain_offset(t)
        return np.asarray(true, float) * (1.0 + g) + o

    def invert(self, reading, t):
        """True value that gives this (noise-free) reading, e.g. for a controller acting on the tag."""
        g, o = self.gain_offset(t)
        return (np.asarray(reading, float) - o) / (1.0 + g)

    def sigma_1min(self, value):
        """Noise standard deviation of a 1-minute average at this reading."""
        spec = self.spec
        k = KINDS[spec.kind]
        nb = k["nbasis"]
        if nb == "reading":
            return k["sigma"] / 100.0 * np.abs(value)
        if nb == "span":
            return np.full_like(np.asarray(value, float), k["sigma"] / 100.0 * spec.span_width)
        if nb == "abs":
            return np.full_like(np.asarray(value, float), k["sigma"])
        return np.zeros_like(np.asarray(value, float))


def draw_realisation(spec: SensorSpec, rng: np.random.Generator, t_start: float, t_end: float,
                     fault: SensorFault | None = None) -> SensorRealisation:
    """Draw the realised bias segments (redrawn at each recalibration) and drift for one tag."""
    k = KINDS[spec.kind]
    times = [-np.inf] + sorted(float(x) for x in spec.recal_times)
    vals = []
    for _ in times:
        u = rng.uniform(-k["b"], k["b"]) if k["bias"] != "none" else 0.0
        if k["bias"] == "gain":
            vals.append(u / 100.0)
        elif k["bias"] == "offset_span":
            vals.append(u / 100.0 * spec.span_width)
        elif k["bias"] == "offset_new":
            vals.append(u / 100.0 * spec.i_new)
        else:
            vals.append(u)
    drift = 0.0
    if "drift" in k:
        lo, hi = k["drift"]
        drift = rng.uniform(lo, hi) / 100.0 / (DRIFT_DAYS * 86400.0)
    return SensorRealisation(spec=spec, bias_times=np.array(times), bias_values=np.array(vals, float),
                             drift_per_s=drift, fault=fault, extra=dict(t_rec0=t_start, t_end=t_end))
