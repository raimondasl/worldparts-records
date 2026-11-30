"""Example tasks built from opsim designs, for the tests and the timing runs of the validation engine.

The generator stage builds its own ``TaskSpec``s; these builders follow the A6 tag lists and conventions
so that the engine is exercised on realistic tasks: plants from ``opsim.design``, faults from
``opsim.faults``, sensors from the A3 error model and the historian of A4.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from opsim import design, historian
from opsim.faults import Fault, station_condition
from opsim.sensors import SensorSpec
from opsim.station import StationDrivers, simulate_station

from .spec import KeySpec, TaskSpec


def _span_up(x, steps=(1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)):
    """A round instrument span at or above x."""
    e = 10.0 ** np.floor(np.log10(max(x, 1e-9)))
    for s in steps:
        if s * e >= x:
            return float(s * e)
    return float(10 * e)


def station_reference(st, info):
    """The station's reference operating point (A5.1): duty pumps at the nominal frequency, the valve at
    its nominal position, sump and reservoir at their mean levels, 15 C."""
    nu = len(st.units)
    on = np.array([[i in st.duty] for i in range(nu)])
    return StationDrivers(t=np.zeros(1), t_c=np.full(1, 15.0), z_src=np.full(1, 0.5 * (info["z_min"] + info["z_max"])),
                          z_res=np.full(1, info["z_res"]), on=on, f=np.full((nu, 1), 50.0),
                          u_valve=np.full(1, info["x_nom"]))


def station_sensors(st, info, *, header=True, flow=True, flow2=False, suction=False, discharge=False, power=True,
                    speed=False, level=True, res_level=True, temp=True, valve_pos=False, vfd_tags=True):
    """A6 station tag list (options switch instruments on or off)."""
    q_span = _span_up(1.5 * info["q_duty"] * 3600.0)
    h_hdr = max(info["h_duty"], 5.0) + info["z_res"] - info["z_min"]
    p_span = _span_up(1.3 * 1000 * 9.81 * (h_hdr + 5.0) / 1e5)
    out = []
    if flow:
        out.append(SensorSpec("FT-101", "flow", "Q1", (0.0, q_span), decimals=2))
    if flow2:
        out.append(SensorSpec("FT-102", "flow", "Q2", (0.0, q_span), decimals=2))
    if header:
        out.append(SensorSpec("PT-101", "pressure", "H_hdr", (0.0, p_span), z_mount=st.z_header, decimals=4))
    for u in st.units:
        k = u.name[1:]
        if suction:
            out.append(SensorSpec(f"PT-2{k}1", "pressure", f"{u.name}.H_suc", (-1.0, 4.0), z_mount=u.z_eye, decimals=4))
        if discharge:
            out.append(SensorSpec(f"PT-2{k}2", "pressure", f"{u.name}.H_dis", (0.0, p_span), z_mount=u.z_eye,
                                  decimals=4))
        if power:
            out.append(SensorSpec(f"JT-3{k}0", "power", f"{u.name}.P_el", (0.0, _span_up(1.2 * u.motor.p_rated / 1e3)),
                                  decimals=3))
        if speed:
            out.append(SensorSpec(f"ST-4{k}0", "speed", f"{u.name}.n", (0.0, 3600.0), decimals=1))
        if vfd_tags and u.drive is not None:
            out.append(SensorSpec(f"SC-5{k}0", "frequency", f"{u.name}.f", (0.0, 60.0), decimals=2))
    if level:
        out.append(SensorSpec("LT-001", "level", "H_src", (0.0, _span_up(info["z_max"] + 1.0)), z_mount=0.0,
                              decimals=4))
    if res_level:
        z0 = float(np.floor(info["z_res"] - 3.0))
        out.append(SensorSpec("LT-002", "level", "H_res", (0.0, 6.0), z_mount=z0, decimals=4))
    if temp:
        out.append(SensorSpec("TT-001", "temperature", "T", (0.0, 40.0), decimals=3))
    if valve_pos:
        out.append(SensorSpec("ZT-001", "position", "x_valve", (0.0, 100.0), decimals=2))
    return tuple(out)


def station_task(seed, faults=(), *, n_units=2, n_duty=1, vfd=None, days=2.0, avg_s=60, family="F3",
                 stratum=None, sensors=None, sensor_kw=None, switching=True, candidates=None, resolving=(),
                 task_id=None, const_level=False, hist_kw=None, f1=None):
    """A pump-station task. ``faults``: opsim Fault list (plant and sensor faults) present all record.
    ``f1``: {"target": unit, "d0": pp, "d1": pp}: an F1 task whose target's wear deficit grows linearly
    from d0 to d1 over the record (the F1 plant runs one pump at a time: no parallel operation)."""
    rng = np.random.default_rng(seed)
    st, info = design.random_station(rng, n_units=n_units, n_duty=n_duty, vfd=vfd)
    N = int(round(days * 1440))
    drv = design.station_drivers(rng, st, info, N=N, dt=60.0, switching=switching)
    stated = {}
    if const_level:
        z = 0.5 * (info["z_min"] + info["z_max"])
        drv = replace(drv, z_src=np.full(N, z))
        stated["H_src"] = z
    ref = station_reference(st, info)
    cond, sfaults = station_condition(st, list(faults), drv, ref)
    if f1 is not None:
        from .keys import f1_wear_condition

        on = np.asarray(drv.on, bool)
        if np.any(on.sum(axis=0) > 1):
            raise ValueError("an F1 station runs one pump at a time")
        i = [u.name for u in st.units].index(f1["target"])
        ucs = list(cond.units)
        ucs[i] = replace(ucs[i], w=f1_wear_condition(st.units[i], f1["d0"], f1["d1"], drv.t))
        cond = replace(cond, units=tuple(ucs))
    sim = simulate_station(st, drv, cond)
    specs = sensors if sensors is not None else station_sensors(st, info, **(sensor_kw or {}))
    if const_level:
        specs = tuple(s for s in specs if s.signal != "H_src")
    reals = historian.draw_realisations(specs, rng, 0.0, float(N * 60.0), sfaults)
    hist = historian.HistorianConfig(avg_s=avg_s, **(hist_kw or {}))
    keys = {"diagnosis": KeySpec("diagnosis", "diagnosis")} if family == "F3" else {}
    if family == "F1":
        from .spec import RANGES, UNITS

        for k in ("head_deficit_bep_pp", "wire_to_water_efficiency_pct"):
            keys[k] = KeySpec(k, "estimate_or_undetermined", UNITS[k], RANGES[k], target=f1["target"])
        keys["extra_energy_mwh_per_yr"] = KeySpec("extra_energy_mwh_per_yr", "estimate", "MWh/yr",
                                                  RANGES["extra_energy_mwh_per_yr"], target=f1["target"])
        keys["deterioration_real"] = KeySpec("deterioration_real", "boolean", target=f1["target"])
    from opsim.faults import candidates as cand_fn

    feats = dict(has_pump=True, has_vfd=any(u.drive is not None for u in st.units),
                 has_standby=len(st.units) > len(st.duty), has_valve=True, has_strainer=True,
                 has_pressure_tx=any(s.kind == "pressure" for s in specs),
                 has_flowmeter=any(s.kind == "flow" for s in specs))
    cl = cand_fn("station", feats)
    task = TaskSpec(task_id=task_id or f"station-{seed}", family=family, generator="G-ind", archetype="station",
                    plant=st, info=info, drivers=drv, faults=list(faults), cond=cond, sensors=specs,
                    sensor_reals=reals, hist=hist, keys=keys, stratum=stratum,
                    candidates=tuple(candidates) if candidates is not None else cl.included, excluded=cl.excluded,
                    resolving=tuple(resolving), ref_drivers=ref, stated=stated, seed=seed, sim=sim)
    if f1 is not None:
        from .keys import f1_truth

        task.f1 = dict(f1)
        task.truth = f1_truth(task)
    return task


def truth_fault(name, magnitude, target=None, **kw):
    return Fault(name, magnitude, target, **kw)


def filtration_task(seed, faults=(), *, n_filters=3, days=7.0, avg_s=60, family="F2", stratum=None, sensors=None,
                    per_filter_flow=False, header_pressure=False, fouling_30d=None, candidates=None, task_id=None,
                    hist_kw=None, backwash_every_h=None, plant_hook=None):
    """A filtration task with a flow-controlled feed (A6). Tags: total flow, dp per filter, inlet turbidity,
    temperature, clearwell level (optionally per-filter flows and the inlet header pressure).
    ``plant_hook(plant) -> plant`` edits the drawn plant before the simulation (tests)."""
    from opsim.faults import candidates as cand_fn
    from opsim.faults import simulate_filtration_faults
    from opsim.filtration import FiltrationDrivers

    rng = np.random.default_rng(seed)
    pl, info = design.random_filtration(rng, n_filters=n_filters, feed_mode="flow", fouling_30d=fouling_30d)
    if plant_hook is not None:
        pl = plant_hook(pl)
    N = int(round(days * 1440))
    drv = design.filtration_drivers(rng, pl, info, N, dt=60.0, backwash_every_h=backwash_every_h)
    rated = info["rated"]
    ref = FiltrationDrivers(t=np.zeros(1), t_c=np.full(1, 15.0), z_src=np.full(1, 0.0), z_out=np.full(1, info["z_out"]),
                            turb=np.full(1, info["turb_mean"]), in_service=np.ones((n_filters, 1), bool),
                            on=np.ones(1, bool), q_set=np.full(1, info["q_set"]))
    cond, sfaults, sim = simulate_filtration_faults(pl, list(faults), drv, ref, rated)
    q_span = _span_up(1.5 * info["q_rated"] * 3600.0)
    dpmax = max(float(np.max(sim.signals[f"{fl.name}.dp"])) for fl in pl.filters) / 1e5
    dp_span = _span_up(1.5 * dpmax)
    if sensors is None:
        sensors = [SensorSpec("FT-001", "flow", "Q_feed", (0.0, q_span), decimals=2),
                   SensorSpec("AT-001", "turbidity", "turb_in", (0.0, 20.0), decimals=3),
                   SensorSpec("TT-001", "temperature", "T", (0.0, 40.0), decimals=3),
                   SensorSpec("LT-003", "level", "H_down", (0.0, 12.0), z_mount=0.0, decimals=4)]
        for j, fl in enumerate(pl.filters):
            sensors.append(SensorSpec(f"PDT-{j + 1}", "dp", f"{fl.name}.dp", (0.0, dp_span), decimals=5))
            if per_filter_flow:
                sensors.append(SensorSpec(f"FT-1{j + 1}", "flow", f"{fl.name}.q", (0.0, q_span / n_filters * 1.5),
                                          decimals=2))
        if header_pressure:
            sensors.append(SensorSpec("PT-001", "pressure", "H_in", (0.0, 4.0), z_mount=0.0, decimals=4))
    sensors = tuple(sensors)
    reals = historian.draw_realisations(sensors, rng, 0.0, float(N * 60.0), sfaults)
    hist = historian.HistorianConfig(avg_s=avg_s, **(hist_kw or {}))
    keys = {"diagnosis": KeySpec("diagnosis", "diagnosis")} if family == "F3" else {}
    feats = dict(has_pump=False, has_filter=True, has_pressure_tx=any(s.kind == "pressure" for s in sensors),
                 has_flowmeter=True)
    cl = cand_fn("filtration", feats)
    task = TaskSpec(task_id=task_id or f"filtration-{seed}", family=family, generator="G-ind", archetype="filtration",
                    plant=pl, info=info, drivers=drv, faults=list(faults), cond=cond, sensors=sensors,
                    sensor_reals=reals, hist=hist, keys=keys, stratum=stratum,
                    candidates=tuple(candidates) if candidates is not None else cl.included, excluded=cl.excluded,
                    ref_drivers=ref, rated=rated, seed=seed, sim=sim)
    return task


def train_sensors(tr, info, sim, *, suction=False, discharge=True, power=True, uv=True, uvt=True, flow2=False,
                  valve_pos=False, vfd_tags=True, speed=False):
    """A6 train tag list: pump flow, filter dp, temperature, turbidity, source and clearwell levels, and the
    optional pump pressures and power, UV intensity with the UVT analyser, downstream flow, valve position."""
    u = tr.unit
    q_span = _span_up(1.5 * info["q_design"] * 3600.0)
    dp_span = _span_up(1.5 * float(np.max(sim.signals[f"{tr.filt.name}.dp"])) / 1e5)
    p_span = _span_up(1.3 * 1000 * 9.81 * (info["h_need"] + 5.0) / 1e5)
    out = [SensorSpec("FT-001", "flow", "Q1", (0.0, q_span), decimals=2),
           SensorSpec("PDT-001", "dp", f"{tr.filt.name}.dp", (0.0, dp_span), decimals=5),
           SensorSpec("TT-001", "temperature", "T", (0.0, 40.0), decimals=3),
           SensorSpec("AT-001", "turbidity", "turb_in", (0.0, 20.0), decimals=3),
           SensorSpec("LT-001", "level", "H_src", (0.0, _span_up(info["z_src"] + 2.0)), z_mount=0.0, decimals=4),
           SensorSpec("LT-002", "level", "H_cw", (0.0, 6.0), z_mount=float(np.floor(info["z_cw"] - 3.0)),
                      decimals=4)]
    if suction:
        out.append(SensorSpec("PT-101", "pressure", f"{u.name}.H_suc", (-1.0, 4.0), z_mount=u.z_eye, decimals=4))
    if discharge:
        out.append(SensorSpec("PT-102", "pressure", f"{u.name}.H_dis", (0.0, p_span), z_mount=u.z_eye, decimals=4))
    if power:
        out.append(SensorSpec("JT-101", "power", f"{u.name}.P_el", (0.0, _span_up(1.2 * u.motor.p_rated / 1e3)),
                              decimals=3))
    if vfd_tags and u.drive is not None:
        out.append(SensorSpec("SC-101", "frequency", f"{u.name}.f", (0.0, 60.0), decimals=2))
    if speed:
        out.append(SensorSpec("ST-101", "speed", f"{u.name}.n", (0.0, 3600.0), decimals=1))
    if uv:
        i0 = tr.uv.i0_sensor
        out.append(SensorSpec("AIT-201", "uv", f"{tr.uv.name}.sensor", (0.0, _span_up(1.3 * i0)), decimals=2,
                              i_new=float(i0), clean_times=tuple(float(v) for v in sim.info.get("wipes", ()))))
    if uvt:
        out.append(SensorSpec("AT-202", "uvt", "uvt", (50.0, 100.0), decimals=2))
    if flow2:
        out.append(SensorSpec("FT-002", "flow", "Q2", (0.0, q_span), decimals=2))
    if valve_pos:
        out.append(SensorSpec("ZT-001", "position", "x_valve", (0.0, 100.0), decimals=2))
    return tuple(out)


def train_task(seed, faults=(), *, control="fixed", meter="up", days=2.0, avg_s=60, family="F3", stratum=None,
               sensors=None, sensor_kw=None, fouling_30d=None, candidates=None, resolving=(), task_id=None,
               hist_kw=None, plant_hook=None):
    """A treatment-train task (A6): plant from ``design.random_train``, faults present all record, the
    reference point of A5.1 (the pump at its nominal flow setpoint, clean filter, 15 C, mean levels).
    ``plant_hook(plant) -> plant`` edits the drawn plant before the simulation (tests)."""
    from opsim.faults import candidates as cand_fn
    from opsim.faults import simulate_train_faults
    from opsim.train import TrainDrivers

    rng = np.random.default_rng(seed)
    tr, info = design.random_train(rng, control=control, meter=meter, fouling_30d=fouling_30d)
    if plant_hook is not None:
        tr = plant_hook(tr)
    N = int(round(days * 1440))
    drv = design.train_drivers(rng, tr, info, N, dt=60.0)
    rated = info["filter_rated"]
    ref = TrainDrivers(t=np.zeros(1), t_c=np.full(1, 15.0), z_src=np.full(1, float(np.mean(drv.z_src))),
                       z_cw=np.full(1, float(np.mean(drv.z_cw))), turb=np.full(1, float(np.mean(drv.turb))),
                       uvt=np.full(1, float(np.mean(drv.uvt))), on=np.ones(1, bool),
                       f=np.full(1, float(np.mean(drv.f))), u_valve=np.full(1, float(np.mean(drv.u_valve))),
                       q_sp=np.full(1, float(np.mean(drv.q_sp))), in_service=np.ones(1, bool),
                       lamp_hours0=float(drv.lamp_hours0))
    run = np.asarray(drv.on, bool) & np.asarray(drv.in_service, bool)
    hours_end = float(drv.lamp_hours0 + np.sum(run[:-1]) * 60.0 / 3600.0)
    cond, sfaults, sim = simulate_train_faults(tr, list(faults), drv, ref, rated, hours_end)
    sim.info["wipes"] = tuple(drv.sleeve_cleans)
    specs = sensors if sensors is not None else train_sensors(tr, info, sim, **(sensor_kw or {}))
    reals = historian.draw_realisations(specs, rng, 0.0, float(N * 60.0), sfaults)
    hist = historian.HistorianConfig(avg_s=avg_s, **(hist_kw or {}))
    keys = {"diagnosis": KeySpec("diagnosis", "diagnosis")} if family == "F3" else {}
    feats = dict(has_pump=True, has_vfd=tr.unit.drive is not None, has_standby=False, has_uv=True, has_valve=True,
                 has_filter=True, has_strainer=True, has_pressure_tx=any(s.kind == "pressure" for s in specs),
                 has_flowmeter=True)
    cl = cand_fn("train", feats)
    return TaskSpec(task_id=task_id or f"train-{seed}", family=family, generator="G-ind", archetype="train",
                    plant=tr, info=info, drivers=drv, faults=list(faults), cond=cond, sensors=specs,
                    sensor_reals=reals, hist=hist, keys=keys, stratum=stratum,
                    candidates=tuple(candidates) if candidates is not None else cl.included, excluded=cl.excluded,
                    resolving=tuple(resolving), ref_drivers=ref, rated=rated, seed=seed, sim=sim)
