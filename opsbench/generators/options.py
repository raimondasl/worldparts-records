"""Resolving-measurement options of F3 tasks.

Every F3 ticket lists three or four options, so that the list's presence says nothing about the verdict. An
ambiguous draw lists its designed options (its class's breaker and non-breakers, validated by
``validation.diagnosis.resolves``); any other draw lists instruments of its plant that are not logged, chosen
deterministically from the task seed.
"""

from __future__ import annotations

import numpy as np

from validation.spec import Measurement

from .common import span_up, spec


def _station_pool(task):
    from .station import station_options

    st = task.plant
    u = st.units[st.duty[0]]
    return list(station_options(st, task.info, u.name).values())


def _filtration_pool(task):
    pl, info = task.plant, task.info
    q_span = span_up(1.5 * info["q_rated"] * 3600.0)
    nf = len(pl.filters)
    out = [Measurement("inlet_header_pressure", (spec("PT-001", "pressure", "H_in", (0.0, 4.0)),)),
           Measurement("outlet_header_pressure", (spec("PT-002", "pressure", "H_out", (0.0, 4.0)),))]
    for j, fl in enumerate(pl.filters):
        out.append(Measurement(f"flow_{fl.name}", (spec(f"FT-1{j + 1}", "flow", f"{fl.name}.q",
                                                         (0.0, span_up(1.5 * q_span / nf)), decimals=2),)))
    return out


def _train_pool(task):
    tr, info = task.plant, task.info
    u = tr.unit
    p_span = span_up(1.3 * 1000 * 9.81 * (info["h_need"] + 5.0) / 1e5)
    return [Measurement("tachometer", (spec("ST-101", "speed", f"{u.name}.n", (0.0, 3600.0), decimals=1),)),
            Measurement("discharge_pressure", (spec("PT-102", "pressure", f"{u.name}.H_dis", (0.0, p_span),
                                                    z_mount=u.z_eye),)),
            Measurement("pressure_before_valve", (spec("PT-301", "pressure", "H_vin", (0.0, p_span)),)),
            Measurement("valve_position", (spec("ZT-001", "position", "x_valve", (0.0, 100.0), decimals=2),))]


def f3_options(task):
    """The ticket's options in an order drawn from the task seed (an ambiguous draw's designed list starts with
    its class's breaker; the listed order must not say which option that is)."""
    rng = np.random.default_rng([int(task.seed) % (2**63), 31337])
    if task.resolving:
        opts = list(task.resolving)
    else:
        pool = {"station": _station_pool, "filtration": _filtration_pool, "train": _train_pool}[task.archetype](task)
        logged = {s.tag for s in task.sensors} | {s.signal for s in task.sensors}
        pool = [o for o in pool if o.sensors[0].tag not in logged and o.sensors[0].signal not in logged]
        k = min(len(pool), int(rng.integers(3, 5)))
        idx = sorted(rng.choice(len(pool), size=k, replace=False).tolist()) if k else []
        opts = [pool[i] for i in idx]
    return [opts[i] for i in rng.permutation(len(opts))]


__all__ = ["f3_options"]
