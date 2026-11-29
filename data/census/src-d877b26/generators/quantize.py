"""Documented quantities at the precision a datasheet prints them.

The designs of ``opsim.design`` carry full-precision values; a plant's documents print lengths to 0.1 m,
elevations to 0.01 m, loss coefficients to two decimals, motor full-load speeds to 1 rpm and efficiencies
to 0.1 %. The generators round the plant itself to that precision right after drawing it, so that what
plant.md prints is exactly the plant that runs (and exactly what ``validation.doc`` gives the reference
estimators). Hidden realised values (roughness, loss multipliers, the as-built pump) are not documented and
are not rounded.
"""

from __future__ import annotations

from dataclasses import replace


def r(x, nd):
    return float(round(float(x), nd))


def pipe(p):
    return replace(p, length=r(p.length, 1), k_minor=r(p.k_minor, 2))


def motor(m):
    return replace(m, n_fl=r(m.n_fl, 0), eff=tuple(r(e, 3) for e in m.eff))


def drive(d):
    return None if d is None else replace(d, eff=tuple(r(e, 3) for e in d.eff))


def unit(u):
    return replace(u, suction=pipe(u.suction), discharge=pipe(u.discharge), k_strainer=r(u.k_strainer, 2),
                   k_check=r(u.k_check, 2), z_eye=r(u.z_eye, 2), motor=motor(u.motor), drive=drive(u.drive))


def station(st, info):
    st = replace(st, units=tuple(unit(u) for u in st.units), main1=pipe(st.main1), main2=pipe(st.main2),
                 outlet=pipe(st.outlet), z_leak=r(st.z_leak, 2), z_header=r(st.z_header, 2),
                 z_min_op=r(st.z_min_op, 2))
    info = dict(info, z_min=st.z_min_op, z_max=r(info["z_max"], 2), z_res=r(info["z_res"], 2),
                x_nom=r(info["x_nom"], 3))
    return st, info


def filtration(pl, info):
    filters = []
    rated = {}
    for fl in pl.filters:
        q, t = info["rated"][fl.name]
        filters.append(replace(fl, area=r(fl.area, 2), k_branch=r(fl.k_branch, 2)))
        rated[fl.name] = (r(q * 3600.0, 1) / 3600.0, float(t))
    pl = replace(pl, filters=tuple(filters), feed1=pipe(pl.feed1), feed2=pipe(pl.feed2), outlet=pipe(pl.outlet),
                 z_leak=r(pl.z_leak, 2))
    info = dict(info, rated=rated, z_out=r(info["z_out"], 2), q_set=r(info["q_set"] * 3600.0, 1) / 3600.0)
    return pl, info


def train(tr, info):
    uv = tr.uv
    uv = replace(uv, volume=r(uv.volume * 1000.0, 1) / 1000.0, e0=r(uv.e0, 2), path_cm=r(uv.path_cm, 2),
                 sensor_cm=r(uv.sensor_cm, 2), i0_sensor=r(uv.i0_sensor, 1), eoll=r(uv.eoll, 3), k_loss=r(uv.k_loss, 2))
    fl = replace(tr.filt, area=r(tr.filt.area, 2), k_branch=r(tr.filt.k_branch, 2))
    q, t = info["filter_rated"]
    tr = replace(tr, unit=unit(tr.unit), pipe1=pipe(tr.pipe1), filt=fl, pipe2=pipe(tr.pipe2), uv=uv,
                 pipe3=pipe(tr.pipe3), pipe4=pipe(tr.pipe4), pipe5=pipe(tr.pipe5), z_leak=r(tr.z_leak, 2),
                 z_min_op=r(tr.z_min_op, 2))
    info = dict(info, filter_rated=(r(q * 3600.0, 1) / 3600.0, float(t)))
    return tr, info


__all__ = ["station", "filtration", "train"]
