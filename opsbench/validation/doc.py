"""The documented plant: exactly what plant.md and tables/ state (PREREGISTRATION section 5).

The reference and naive estimators build their models only from this, never from the truth plant:
catalogue points at a stated speed, the catalogue best-efficiency flow, motor and drive nameplates and
efficiency tables, pipe lengths, diameters, stated roughness and stated minor-loss coefficients, the
valve's Kv table (10 % travel steps), type and rangeability, filter clean drops at rated flow and
temperature, UV ratings, elevations, the instrument list, and the reference operating point. Hidden
realised values (roughness, loss multipliers, as-built deviation, filter media split, fouling rates)
are not in it.
"""

from __future__ import annotations

import numpy as np


def _pipe(p):
    return dict(length=float(p.length), diameter=float(p.diameter), roughness=float(p.roughness_stated
                if p.roughness_stated is not None else p.roughness), k_minor=float(p.k_minor))


def _catalogue(cat):
    return dict(n_rpm=float(cat.n_rpm), q=np.asarray(cat.q, float), h=np.asarray(cat.h, float),
                eta=np.array([np.nan if v is None else v for v in cat.eta], float), q_bep=float(cat.q_bep),
                rho=float(cat.rho))


def _unit(u, cat):
    m = u.motor
    return dict(name=u.name, catalogue=_catalogue(cat),
                motor=dict(p_rated=float(m.p_rated), poles=int(m.poles), n_fl=float(m.n_fl), eff=tuple(m.eff),
                           f_nom=float(m.f_nom)),
                drive=None if u.drive is None else dict(eff=tuple(u.drive.eff)),
                suction=_pipe(u.suction), discharge=_pipe(u.discharge), k_strainer=float(u.k_strainer),
                k_check=float(u.k_check), z_eye=float(u.z_eye), has_check=bool(u.has_check))


def _valve(v):
    travel, kv = v.datasheet_table()
    return dict(travel=travel / 100.0, kv=kv, kv_max=float(v.kv_max), rangeability=float(v.rangeability),
                deadband=float(v.deadband), kind="equal percentage")


def document_station(task) -> dict:
    st = task.plant
    cat = task.info["catalogue"]
    return dict(archetype="station", units=[_unit(u, cat) for u in st.units], main1=_pipe(st.main1),
                main2=_pipe(st.main2), outlet=_pipe(st.outlet), valve=_valve(st.valve), z_leak=float(st.z_leak),
                z_header=float(st.z_header), site_elevation=float(st.site_elevation), z_min_op=float(st.z_min_op),
                duty=tuple(st.duty), stated=dict(task.stated), certificate=certificate_points(task))


def certificate_points(task) -> dict:
    """Works-test certificates as plant.md prints them: unit -> {q m3/h, h m, eta %, rho} at catalogue speed
    (``task.info["certificate_points"]``; the oracle's own as-built pump is ``task.certificate``)."""
    info = task.info if isinstance(task.info, dict) else {}
    return {u: dict(q=np.asarray(p["q"], float), h=np.asarray(p["h"], float), eta=np.asarray(p["eta"], float),
                    rho=float(p.get("rho", 998.2)))
            for u, p in info.get("certificate_points", {}).items()}


def document_filtration(task) -> dict:
    """The documented filtration stage: per filter the area, the rated flow and temperature, the clean
    vessel drop at rated flow and temperature (rounded as a datasheet prints it, 3 significant figures),
    the branch fittings' stated K and diameter; the feed and outlet pipes; elevations."""
    pl = task.plant
    from opsim.water import viscosity

    rated = task.rated or task.info.get("rated", {})
    filters = []
    for fl in pl.filters:
        q_r, t_r = rated[fl.name]
        dp = float(fl.clean_dp(q_r, float(viscosity(t_r))))
        filters.append(dict(name=fl.name, area=float(fl.area), q_rated=float(q_r), t_rated=float(t_r),
                            dp_rated=float(f"{dp:.3g}"), k_branch=float(fl.k_branch), d_branch=float(fl.d_branch)))
    return dict(archetype="filtration", filters=filters, feed1=_pipe(pl.feed1), feed2=_pipe(pl.feed2),
                outlet=_pipe(pl.outlet), z_leak=float(pl.z_leak), feed_mode=pl.feed_mode, stated=dict(task.stated))


def document_train(task) -> dict:
    """The documented treatment train: the pump set, the five pipes, the filter (clean vessel drop at rated
    flow and temperature, 3 significant figures; branch fittings), the UV reactor's rating (volume,
    E0, reference UVT, path, sensor water layer, new-lamp sensor reading, lamp life, end-of-life factor,
    inlet loss coefficient), the valve's Kv table, elevations, the control description (mode, meter
    position, frequency limits), the lamp age at the record start and the sleeve-wipe log."""
    tr = task.plant
    from opsim.water import viscosity

    fl = tr.filt
    q_r, t_r = task.rated
    dp = float(fl.clean_dp(q_r, float(viscosity(t_r))))
    uv = tr.uv
    drv = task.drivers
    return dict(archetype="train", unit=_unit(tr.unit, task.info["catalogue"]),
                pipes=[_pipe(p) for p in (tr.pipe1, tr.pipe2, tr.pipe3, tr.pipe4, tr.pipe5)],
                filt=dict(name=fl.name, area=float(fl.area), q_rated=float(q_r), t_rated=float(t_r),
                          dp_rated=float(f"{dp:.3g}"), k_branch=float(fl.k_branch), d_branch=float(fl.d_branch)),
                uv=dict(name=uv.name, volume=float(uv.volume), e0=float(uv.e0), uvt_ref=float(uv.uvt_ref),
                        path_cm=float(uv.path_cm), sensor_cm=float(uv.sensor_cm), i0=float(uv.i0_sensor),
                        life=float(uv.lamp_life_h), eoll=float(uv.eoll), k_loss=float(uv.k_loss),
                        d_inlet=float(uv.d_inlet)),
                valve=_valve(tr.valve), z_leak=float(tr.z_leak), z_min_op=float(tr.z_min_op),
                site_elevation=float(tr.site_elevation), control=tr.control, meter=tr.meter,
                f_min=float(tr.f_min), f_max=float(tr.f_max), lamp_hours0=float(drv.lamp_hours0),
                sleeve_cleans=tuple(float(v) for v in drv.sleeve_cleans), stated=dict(task.stated),
                certificate=certificate_points(task))
