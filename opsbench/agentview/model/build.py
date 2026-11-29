"""Parsed documents to opsim plant objects (documented leaves only; hidden leaves at their documented centre).

Hidden leaves (realised roughness, minor-loss multipliers, the as-built pump, the filter's underdrain share and
deposit law, the UV sleeve) are set later from the nuisance vector; nothing here comes from plant.inp or from the
generator side.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import fields, is_dataclass

import numpy as np

from opsim.hydraulics import Pipe, Valve
from opsim.pump import Catalogue, Drive, Motor, PumpModel, fit_catalogue
from opsim.pumpunit import PumpUnit
from opsim.station import PumpStation
from opsim.train import TreatmentTrain
from opsim.treatment import MediaFilter, UVReactor

from ..errors import NotRepresentable

C_TSS_MID = 1.5e-3  # families.json 'fixed' (assumption at the generator's narrow midpoints)
CAPTURE_MID = 0.91
RUNOUT_MEMO = 512  # runout coefficients kept (one float per pump curve)
_RUNOUT = OrderedDict()


def _model_key(m):
    """Every field of a pump model (its shape's and as-built deviation's fields included): numbers as their bits
    (-0.0 and 0.0 stay apart), anything else by value."""
    nums, other = [], []
    for f in fields(m):
        v = getattr(m, f.name)
        for x in ([getattr(v, g.name) for g in fields(v)] if is_dataclass(v) else [v]):
            if isinstance(x, (int, float, np.number)) and not isinstance(x, bool):
                nums.append(x)
            else:
                other.append(x)
    return type(m.shape), np.array(nums, dtype=float).tobytes(), tuple(other)


class RunoutMemoPump(PumpModel):
    """opsim's PumpModel, with the runout coefficient kept per curve (a speed-up that cannot change any number).

    ``x_runout`` is a pure function of the model's fields (a 200-step scalar bisection on the head coefficient), and
    opsim's station and train solves call it about three times per simulation (``PumpUnit.q_imp_high``), almost always
    for a curve already seen: the as-built parameters change in a few Jacobian columns only. The value is opsim's own,
    computed once per distinct model (keyed by the bits of every field) and returned unchanged afterwards. Every other
    method is opsim's; ``with_asbuilt`` (dataclasses.replace) keeps the class."""

    def x_runout(self) -> float:
        key = _model_key(self)
        v = _RUNOUT.get(key)
        if v is None:
            v = PumpModel.x_runout(self)
            _RUNOUT[key] = v
            while len(_RUNOUT) > RUNOUT_MEMO:
                _RUNOUT.popitem(last=False)
        else:
            _RUNOUT.move_to_end(key)
        return v


def pipe_from(row, name=""):
    return Pipe(length=row.length, diameter=row.diameter, roughness=row.roughness_stated, k_minor=row.k_minor,
                u_minor=1.0, roughness_stated=row.roughness_stated, name=name or row.name)


def catalogue_model(b, unit):
    cv = b.curves[unit]
    s = next(x for x in b.pump_sets if x.unit == unit)
    cat = Catalogue(name=unit, n_rpm=s.cat_rpm, q=cv.q, h=cv.h, eta=cv.eta, q_bep=s.q_bep, rho=b.doc.cat_rho[unit],
                    npsh3=cv.npsh3)
    if cv.q[0] != 0.0 or cv.eta[0] is not None:
        raise NotRepresentable(f"{unit}: catalogue curve does not start at shut-off")
    fit = fit_catalogue(cat)
    return RunoutMemoPump.from_fit(fit, cat), cat, fit


def unit_from(b, unit, suction_row, discharge_row):
    s = next(x for x in b.pump_sets if x.unit == unit)
    model, cat, fit = catalogue_model(b, unit)
    motor = Motor(p_rated=s.rated_kw * 1e3, poles=s.poles, n_fl=s.n_fl, eff=s.eff, f_nom=b.doc.motor_f_nom[unit],
                  name=unit)
    drive = Drive(eff=s.drive_eff) if s.drive == "VFD" else None
    u = PumpUnit(name=unit, pump=model, motor=motor, suction=pipe_from(suction_row), discharge=pipe_from(discharge_row),
                 drive=drive, k_strainer=s.strainer_k, u_strainer=1.0, k_check=s.check_k, u_check=1.0, has_check=True,
                 z_eye=s.z_eye)
    return u, model, cat


def build_train(b):
    doc = b.doc
    u_name = b.pump_sets[0].unit
    unit, model, cat = unit_from(b, u_name, b.pipe(f"{u_name} suction"), b.pipe(f"{u_name} discharge"))
    names = ["pipe 1", "pipe 2", "pipe 3", "pipe 4", "pipe 5"]
    rows = [b.pipe(n) for n in names]
    exp = [(f"pump {u_name}", None), (None, None), (None, "intermediate chamber"),
           ("intermediate chamber", "valve V-1"),
           ("valve V-1", "clearwell")]
    for r, (frm, to) in zip(rows, exp, strict=True):
        if (frm and r.frm != frm) or (to and r.to != to):
            raise NotRepresentable(f"train pipe {r.name} runs {r.frm} -> {r.to}")
    fr = b.filters[0]
    if abs(fr.d_branch - fr.d_branch) > 0:
        raise NotRepresentable("filter branch")
    filt = MediaFilter(name=fr.name, area=fr.area, r_kc=1.0, k_u=0.0, a_dep=0.5, b_dep=0.0, capture=CAPTURE_MID,
                       f_irr=0.0, k_branch=fr.k_branch, u_branch=1.0, d_branch=fr.d_branch)
    uvd = b.uv
    uv = UVReactor(name="UV1", volume=uvd["volume_l"] / 1000.0, e0=uvd["e0"], uvt_ref=uvd["uvt_ref"],
                   path_cm=uvd["path_cm"], sensor_cm=uvd["sensor_cm"], i0_sensor=uvd["i0"], lamp_life_h=uvd["life_h"],
                   eoll=uvd["eoll"], k_loss=uvd["k_loss"], u_loss=1.0, d_inlet=uvd["d_inlet"])
    v = doc.valve
    if abs(v.dn - rows[3].diameter) > 1e-9:
        raise NotRepresentable("valve DN differs from pipe 4")
    valve = Valve(kv_max=v.kv_max, rangeability=v.rangeability, deadband=v.deadband, name="V-1")
    tr = TreatmentTrain(unit=unit, pipe1=pipe_from(rows[0]), filt=filt, pipe2=pipe_from(rows[1]), uv=uv,
                        pipe3=pipe_from(rows[2]), pipe4=pipe_from(rows[3]), valve=valve, pipe5=pipe_from(rows[4]),
                        z_leak=doc.z_leak, meter=doc.meter, control=doc.control, c_tss=C_TSS_MID,
                        site_elevation=doc.site_elevation, z_min_op=doc.z_min_op, name="train")
    return dict(tr=tr, cat_model=model, catalogue=cat, rated=(fr.q_rated, fr.t_rated), dp_clean=fr.dp_clean,
                lamp_hours0=uvd["hours0"])


def build_station(b):
    doc = b.doc
    units, cats = [], {}
    for s in b.pump_sets:
        u, model, cat = unit_from(b, s.unit, b.pipe(f"{s.unit} suction"), b.pipe(f"{s.unit} discharge"))
        if abs(u.z_eye - doc.z_eye_common) > 0.005:
            raise NotRepresentable(f"{s.unit}: eye elevation differs from the common one")
        units.append(u)
        cats[s.unit] = model
    v = doc.valve
    m1, m2, out = b.pipe("main 1"), b.pipe("main 2"), b.pipe("outlet")
    valve = Valve(kv_max=v.kv_max, rangeability=v.rangeability, deadband=v.deadband, name="V-1")
    duty = tuple(i for i, s in enumerate(b.pump_sets) if s.unit in doc.duty)
    st = PumpStation(units=tuple(units), main1=pipe_from(m1), main2=pipe_from(m2), valve=valve, outlet=pipe_from(out),
                     z_leak=doc.z_leak, z_header=doc.z_header, site_elevation=doc.site_elevation, z_min_op=doc.z_min_op,
                     duty=duty, name="station")
    return dict(st=st, cat_models=cats)


__all__ = ["build_train", "build_station", "catalogue_model", "pipe_from", "np"]
