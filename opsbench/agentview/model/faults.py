"""Hypotheses: fault instances, their natural (opsim) parameters and the conversion to ticket magnitudes.

A fault is fitted in its natural opsim parameter (AVMIN.md section 8) and converted to the ticket's magnitude once,
at the optimum. Bounds come from the ticket's plausible range, mapped to natural-parameter bounds at the documented
centre; the converted magnitude is re-checked against the range afterwards.
"""

from __future__ import annotations

from dataclasses import dataclass

SENSOR = ("pressure_sensor_fault", "flow_sensor_fault")
PUMP = ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "reverse_rotation", "blocked_suction_strainer",
        "air_entrainment", "check_valve_passing")
ONSETS = tuple(i / 8.0 for i in range(8))
FORMS = ("offset", "drift")


@dataclass(frozen=True)
class FaultInst:
    name: str
    host: str | None = None  # pump unit (pump faults), tag (sensor faults)
    form: str | None = None  # sensor faults: offset | drift
    onset: float = 0.0  # sensor faults: fraction of the record

    @property
    def id(self) -> str:
        s = self.name
        if self.host:
            s += f"@{self.host}"
        if self.form:
            s += f":{self.form}@{self.onset:.3f}"
        return s

    @property
    def is_sensor(self) -> bool:
        return self.name in SENSOR

    def pname(self) -> str:
        """Name of the natural parameter (none for sensor faults and reverse rotation)."""
        return f"f:{self.name}" + (f"@{self.host}" if self.host else "")


@dataclass(frozen=True)
class Hyp:
    faults: tuple = ()

    @property
    def id(self) -> str:
        return "none" if not self.faults else "+".join(f.id for f in self.faults)

    @property
    def names(self) -> tuple:
        return tuple(sorted(f.name for f in self.faults))

    @property
    def sensor(self) -> tuple:
        return tuple(f for f in self.faults if f.is_sensor)

    @property
    def physical(self) -> tuple:
        return tuple(f for f in self.faults if not f.is_sensor)

    def has(self, name) -> bool:
        return any(f.name == name for f in self.faults)


NONE = Hyp(())
