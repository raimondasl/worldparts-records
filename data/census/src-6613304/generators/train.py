"""Treatment-train draws for F3 (G-ind only): pump, pressure filter, UV reactor, control valve and clearwell.

Records are 2 days at 1 minute. The instruments follow A6.1 and the train findings of A6.1 ("train
instruments the candidates need"): the suction pressure (without it a strainer at m_min hides inside the
as-built head tolerance), a tachometer on a VFD pump (a 3 % slow pump is otherwise gray) and a meter
downstream of the leak point (a 2 % leak is otherwise gray), with the pump discharge pressure and power,
the UV intensity and the UVT analyser. The filter starts clean after the backwash that precedes the record
(``task.info["X0_max"] = 0``); the lamp's age at the start and the sleeve wipes are in the maintenance log.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from opsim import design, historian
from opsim.faults import Fault, candidates, simulate_train_faults
from opsim.train import TrainDrivers
from validation.spec import TaskSpec

from . import mutation as _mut
from .common import draw_historian, export_interval, hold_steps, span_up, spec, with_recalibration
from .station import MAG_PRIOR, Redraw, f3_keys, sensor_fault

DAYS = 2.0
TRAIN_INSIDE = ("worn_pump", "pump_running_slow", "throttled_valve", "pipe_scaling", "leak", "clogged_filter",
                "uv_lamp_degraded")


def reference(tr, drv):
    return TrainDrivers(t=np.zeros(1), t_c=np.full(1, 15.0), z_src=np.full(1, float(np.mean(drv.z_src))),
                        z_cw=np.full(1, float(np.mean(drv.z_cw))), turb=np.full(1, float(np.mean(drv.turb))),
                        uvt=np.full(1, float(np.mean(drv.uvt))), on=np.ones(1, bool),
                        f=np.full(1, float(np.mean(drv.f))), u_valve=np.full(1, float(np.mean(drv.u_valve))),
                        q_sp=np.full(1, float(np.mean(drv.q_sp))), in_service=np.ones(1, bool),
                        lamp_hours0=float(drv.lamp_hours0))


def tags(tr, info, sim, *, discharge=True, power=True, speed=None, flow2=True, valve_pos=False, valve_cmd=False):
    u = tr.unit
    q_span = span_up(1.5 * info["q_design"] * 3600.0)
    dp_span = span_up(1.5 * float(np.max(sim.signals[f"{tr.filt.name}.dp"])) / 1e5)
    p_span = span_up(1.3 * 1000 * 9.81 * (info["h_need"] + 5.0) / 1e5)
    out = [spec("FT-001", "flow", "Q1", (0.0, q_span), decimals=2),
           spec("PDT-001", "dp", f"{tr.filt.name}.dp", (0.0, dp_span), decimals=5),
           spec("TT-001", "temperature", "T", (0.0, 40.0), decimals=3),
           spec("AT-001", "turbidity", "turb_in", (0.0, 20.0), decimals=3),
           spec("LT-001", "level", "H_src", (0.0, span_up(info["z_src"] + 2.0)), z_mount=0.0),
           spec("LT-002", "level", "H_cw", (0.0, 6.0), z_mount=float(np.floor(info["z_cw"] - 3.0))),
           spec("PT-101", "pressure", f"{u.name}.H_suc", (-1.0, 4.0), z_mount=u.z_eye)]
    if discharge:
        out.append(spec("PT-102", "pressure", f"{u.name}.H_dis", (0.0, p_span), z_mount=u.z_eye))
    if power:
        out.append(spec("JT-101", "power", f"{u.name}.P_el", (0.0, span_up(1.2 * u.motor.p_rated / 1e3)), decimals=3))
    if u.drive is not None:
        out.append(spec("SC-101", "frequency", f"{u.name}.f", (0.0, 60.0), decimals=2))
    if speed if speed is not None else u.drive is not None:
        out.append(spec("ST-101", "speed", f"{u.name}.n", (0.0, 3600.0), decimals=1))
    i0 = tr.uv.i0_sensor
    out.append(spec("AIT-201", "uv", f"{tr.uv.name}.sensor", (0.0, span_up(1.3 * i0)), decimals=2, i_new=float(i0),
                    clean_times=tuple(float(v) for v in sim.info.get("wipes", ()))))
    out.append(spec("AT-202", "uvt", "uvt", (50.0, 100.0), decimals=2))
    if flow2:
        out.append(spec("FT-002", "flow", "Q2", (0.0, q_span), decimals=2))
    if valve_pos:
        out.append(spec("ZT-001", "position", "x_valve", (0.0, 100.0), decimals=2))
    if valve_cmd:
        # the flow controller's output, which every estimator's operating log carries (validation.realise): logged
        # like a drive's frequency command (logged fix 2026-09-27; before it, a valve-flow train logged none)
        out.append(spec("FC-001", "command", "x_cmd", (0.0, 100.0), decimals=2))
    return tuple(out)


def f3_train(slot, seed, rng):
    control = str(rng.choice(["fixed", "valve_flow", "vfd_flow"]))
    from .quantize import train as q

    tr, info = q(*design.random_train(rng, control=control, meter="up"))
    N = int(round(DAYS * 1440))
    drv = design.train_drivers(rng, tr, info, N, dt=60.0)
    # the flow setpoint as the operator sets it: steps every 3-9 h (events.csv lists them)
    drv = replace(drv, q_sp=hold_steps(rng, drv.q_sp, drv.t, digits=7))
    if not bool(np.asarray(drv.in_service, bool)[-30:].all()):
        raise Redraw("a backwash in the last half hour of the record")
    # mutation hooks (generators.mutation): the objects themselves unless a census draw asks for M1 or M1b
    drv = _mut.drivers(drv, tr, "pre_ref")
    tr = _mut.pump(tr)
    ref = reference(tr, drv)
    drv = _mut.drivers(drv, tr, "post_ref")
    rated = info["filter_rated"]
    run = np.asarray(drv.on, bool) & np.asarray(drv.in_service, bool)
    hours_end = float(drv.lamp_hours0 + np.sum(run[:-1]) * 60.0 / 3600.0)
    faults = []
    if slot.stratum == "single":
        pool = [n for n in TRAIN_INSIDE if n != "pump_running_slow" or tr.unit.drive is not None]
        name = str(rng.choice(pool))
        lo, hi = MAG_PRIOR[name]
        m = round(float(rng.uniform(lo, hi)), 3)
        if name in ("worn_pump", "pump_running_slow"):
            faults.append(Fault(name, m, tr.unit.name))
        elif name == "clogged_filter":
            faults.append(Fault(name, m, tr.filt.name))
        elif name == "leak":
            faults.append(Fault(name, m, beta=round(float(rng.uniform(0.5, 1.0)), 3)))
        else:
            faults.append(Fault(name, m))
    elif slot.stratum not in ("no_fault", "sensor"):
        raise KeyError(slot.stratum)
    cond, sfaults, sim = simulate_train_faults(tr, list(faults), drv, ref, rated, hours_end)
    sim.info["wipes"] = tuple(drv.sleeve_cleans)
    specs = tags(tr, info, sim, discharge=bool(rng.random() < 0.8), power=True, flow2=True,
                 valve_pos=bool(rng.random() < 0.4), valve_cmd=control == "valve_flow")
    if slot.stratum == "sensor":
        # the controller's meter (FT-001 under flow control) is not a fault target: opsim's train takes the true
        # metered-flow setpoint, so a fault on it would not move the plant as a real control loop would
        cands = [s for s in specs if s.kind in ("pressure", "flow") and s.tag != "FT-001"]
        s = cands[int(rng.integers(len(cands)))]
        f = sensor_fault(rng, s, DAYS * 86400.0, "pressure_sensor_fault" if s.kind == "pressure"
                         else "flow_sensor_fault")
        faults.append(f)
        cond, sfaults, sim = simulate_train_faults(tr, list(faults), drv, ref, rated, hours_end)
        sim.info["wipes"] = tuple(drv.sleeve_cleans)
    t_end = float(N * 60.0)
    faulty = {f.target for f in faults if f.name in ("pressure_sensor_fault", "flow_sensor_fault")}
    specs = with_recalibration(rng, specs, t_end, exclude=faulty | {"FT-001"})
    reals = historian.draw_realisations(specs, rng, 0.0, t_end, sfaults)
    hist = draw_historian(rng, DAYS, export_interval(DAYS, len(specs)))
    feats = dict(has_pump=True, has_vfd=tr.unit.drive is not None, has_standby=False, has_uv=True, has_valve=True,
                 has_filter=True, has_strainer=True, has_pressure_tx=True, has_flowmeter=True)
    cl = candidates("train", feats)
    return TaskSpec(task_id=slot.task_id, family=slot.family, generator="G-ind", archetype="train", plant=tr,
                    info=dict(info, X0_max=0.0, control=control), drivers=drv, faults=faults, cond=cond,
                    sensors=specs, sensor_reals=reals, hist=hist, keys=f3_keys(), stratum=slot.stratum,
                    candidates=cl.included, excluded=cl.excluded, ref_drivers=ref, rated=rated, seed=seed, sim=sim)


__all__ = ["f3_train", "tags", "DAYS"]
