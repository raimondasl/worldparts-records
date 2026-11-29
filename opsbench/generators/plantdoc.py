"""plant.md and tables/*.csv: the plant as documented, in datasheet style (PREREGISTRATION 5).

Everything here is what a plant's documentation states: catalogue pump curves at a stated speed with the
catalogue best-efficiency flow and the acceptance grade, motor nameplates (synchronous and full-load speed,
efficiency at 25/50/75/100 % load) and drive efficiency tables, stated pipe data and minor-loss
coefficients, the valve's Kv table with its type and rangeability, filter clean drops at rated flow and
temperature, the UV reactor's rating, the instrument list with stated accuracy and mounting elevation, the
controls and the reference operating point. It is the same set of facts as ``validation.doc`` (what the
reference estimators read), printed for people and agents.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .bundle import fnum, instrument_rows, instruments_csv, md_table


def _dn(d):
    return f"DN {int(round(d * 1000))}"


def _pipe_row(name, frm, to, p, extra_k=None, note=""):
    k = p.k_minor if extra_k is None else extra_k
    return (name, frm, to, fnum(p.length, 7), _dn(p.diameter), fnum(p.roughness_stated * 1000.0, 3), fnum(k, 6),
            note)


PIPE_HEAD = ("Pipe", "From", "To", "Length (m)", "Diameter", "Roughness, stated (mm)", "Minor-loss K (stated)",
             "Notes")


def _pipes_df(rows):
    return pd.DataFrame(rows, columns=["pipe", "from", "to", "length_m", "diameter", "roughness_mm", "minor_loss_k",
                                       "notes"])


def _pump_section(u, cat, tables, grade="ISO 9906:2012 grade 2B at the catalogue best-efficiency point", cert=None):
    q = np.asarray(cat.q, float)
    rows = []
    for j in range(q.size):
        eta = cat.eta[j]
        npsh = cat.npsh3[j] if cat.npsh3 is not None else None
        rows.append((fnum(q[j], 6), fnum(cat.h[j], 6), "" if eta is None else fnum(eta, 4),
                     "" if npsh is None else fnum(npsh, 4)))
    tables[f"pump_curve_{u.name}"] = pd.DataFrame(rows, columns=["flow_m3h", "head_m", "efficiency_pct", "npsh3_m"])
    m = u.motor
    n_sync = 120.0 * m.f_nom / m.poles
    eff = [fnum(100 * e, 4) for e in m.eff]
    lines = [f"### Pump set {u.name}", "",
             f"- Pump: single-stage centrifugal, catalogue curve at {fnum(cat.n_rpm, 5)} rpm (full-diameter impeller, "
             f"clean cold water, catalogue density {fnum(cat.rho, 5)} kg/m³); catalogue best-efficiency flow "
             f"{fnum(cat.q_bep, 6)} m³/h.",
             f"- Acceptance: {grade}. " + ("The works-test certificate of this pump is on file (below)." if cert
                                            else "No works-test certificate is on file."),
             f"- Impeller eye elevation: {u.z_eye:.2f} m.",
             f"- Motor: {fnum(m.p_rated / 1e3, 4)} kW, {m.poles} poles, {fnum(m.f_nom, 3)} Hz; synchronous speed "
             f"{fnum(n_sync, 5)} rpm; full-load speed {fnum(m.n_fl, 6)} rpm; efficiency at 25/50/75/100 % load "
             f"{' / '.join(eff)} % (linear between these points, constant outside them).",
             ("- Drive: variable-frequency drive; efficiency at 25/50/75/100 % motor load "
              + " / ".join(fnum(100 * e, 4) for e in u.drive.eff) + " % (same interpolation). The power meter "
              "measures the drive input." if u.drive is not None else
              "- Starter: direct on line (no drive); the power meter measures the motor input."),
             f"- Suction strainer: loss coefficient K = {fnum(u.k_strainer, 6)} (referred to the suction pipe "
             f"velocity). Check valve on the discharge: K = {fnum(u.k_check, 6)} open (discharge pipe velocity); it "
             "closes on reverse flow.",
             "", "Catalogue curve (tables/pump_curve_" + u.name + ".csv):", "",
             md_table(("Flow (m³/h)", "Head (m)", "Efficiency (%)", "NPSH3 (m)"), rows), ""]
    if cert:
        crow = [(fnum(a, 6), f"{b:.2f}", f"{c:.1f}") for a, b, c in zip(cert["q"], cert["h"], cert["eta"], strict=True)]
        tables[f"certificate_{u.name}"] = pd.DataFrame(crow, columns=["flow_m3h", "head_m", "efficiency_pct"])
        lines += [f"Works-test certificate of pump {u.name} (tables/certificate_{u.name}.csv): the pump as built, "
                  f"tested at the catalogue speed {fnum(cat.n_rpm, 5)} rpm with clean cold water (density "
                  f"{fnum(cert.get('rho', 998.2), 5)} kg/m³); efficiency is the pump's (hydraulic over shaft power).", "",
                  md_table(("Flow (m³/h)", "Head (m)", "Efficiency (%)"), crow), ""]
    return lines, dict(unit=u.name, rated_kw=m.p_rated / 1e3, poles=m.poles, sync_rpm_50hz=n_sync,
                       full_load_rpm=m.n_fl, eff_25=m.eff[0], eff_50=m.eff[1], eff_75=m.eff[2], eff_100=m.eff[3],
                       drive="VFD" if u.drive is not None else "DOL",
                       drive_eff_25=u.drive.eff[0] if u.drive else "", drive_eff_50=u.drive.eff[1] if u.drive else "",
                       drive_eff_75=u.drive.eff[2] if u.drive else "", drive_eff_100=u.drive.eff[3] if u.drive else "",
                       strainer_k=u.k_strainer, check_valve_k=u.k_check, eye_elevation_m=round(u.z_eye, 3),
                       catalogue_speed_rpm=cat.n_rpm, bep_flow_m3h=cat.q_bep)


# the treatment train's documented nominal valve position (plant.md; plant.inp uses it too)
TRAIN_X_NOM = 0.7


def _valve_section(v, x_nom, where, dn, tables, note=""):
    travel, kv = v.datasheet_table()
    tables["valve_kv"] = pd.DataFrame({"travel_pct": travel, "kv_m3h": kv})
    rows = [(fnum(a, 3), fnum(b, 4)) for a, b in zip(travel, kv, strict=True)]
    return ["## Control valve V-1", "",
            f"- Globe control valve, equal-percentage trim, rangeability R = {fnum(v.rangeability, 3)}, "
            f"Kvs = {fnum(v.kv_max, 5)} m³/h, {dn}; installed {where}.",
            f"- Positioner deadband +-{fnum(100 * v.deadband, 3)} % of travel; a command of 1 % or less closes the "
            "valve tight.",
            f"- Nominal position: {fnum(100 * x_nom, 4)} % travel. {note}",
            "", "Manufacturer's Kv table (tables/valve_kv.csv; Kv in m³/h at 1 bar):", "",
            md_table(("Travel (%)", "Kv (m³/h)"), rows), ""]


def _historian_section(task):
    cfg = task.hist
    avg = int(cfg.avg_s)
    return ["## Historian export", "",
            f"- data/historian.csv, long format (timestamp, tag, value, quality): time-weighted averages over "
            f"{avg // 60}-minute intervals, labelled with the interval start.",
            f"- Timestamps are local time ({cfg.tz}), including any daylight-saving change.",
            "- The historian stores a value when it moves by more than 0.1 % of the instrument span (exception "
            "deadband); averages are computed on the stored signal.",
            "- events.csv lists operations, backwashes, maintenance and instrument recalibrations in the same local "
            "time.", ""]


def station_document(task):
    st = task.plant
    info = task.info
    cat = info["catalogue"]
    tables = {}
    units = st.units
    names = [u.name for u in units]
    where = {"Q1": "station outflow in main 1, upstream of the intermediate chamber",
             "Q2": "main 2 at the reservoir inlet, downstream of the intermediate chamber",
             "H_hdr": "discharge header", "H_vin": "upstream of control valve V-1", "H_src": "wet well (sump)",
             "H_res": "reservoir", "T": "water temperature in the header", "x_valve": "control valve V-1",
             # the F3 tickets' further resolving options (devset.ticket_options), never logged: no internal signal
             # name reaches a ticket
             "H_leak": "intermediate chamber, end of main 1", "H_vout": "downstream of control valve V-1"}
    for u in units:
        where.update({f"{u.name}.H_suc": f"pump {u.name} suction", f"{u.name}.H_dis": f"pump {u.name} discharge "
                      "(upstream of its check valve)", f"{u.name}.P_el": f"pump set {u.name} electrical input",
                      f"{u.name}.n": f"pump {u.name} shaft", f"{u.name}.f": f"pump {u.name} drive command",
                      f"{u.name}.q": f"pump {u.name} discharge branch"})
    ref = task.ref_drivers
    duty = [u.name for i, u in enumerate(units) if i in st.duty]
    lines = ["# Plant documentation: raw-water pumping station", "",
             "## Layout", "",
             f"Water is drawn from a wet well by {len(units)} centrifugal pump set{'s' if len(units) > 1 else ''} "
             f"({', '.join(names)}) in a dry pit. Each set has a suction pipe with a strainer, the pump and motor"
             f"{' (some on variable-frequency drives)' if any(u.drive for u in units) else ''}, and a discharge pipe "
             "with a check valve into a common discharge header. The rising main runs from the header to an "
             "intermediate chamber (main 1) and on to the reservoir (main 2); control valve V-1 sits at the "
             "reservoir end of main 2 and discharges through a short outlet pipe into the reservoir.", "",
             "Elevations (m above the site datum, the wet-well floor at 0.00 m):", "",
             f"- Wet well: normal operating range {info['z_min']:.2f} to {info['z_max']:.2f} m; minimum operating "
             f"level {st.z_min_op:.2f} m.",
             f"- Pump impeller eyes: {units[0].z_eye:.2f} m. Discharge header: {st.z_header:.2f} m.",
             f"- Intermediate chamber (end of main 1): {st.z_leak:.2f} m.",
             f"- Reservoir: nominal water level {info['z_res']:.2f} m.",
             f"- Site elevation {fnum(st.site_elevation, 4)} m above sea level.", ""]
    for key, v in sorted(task.stated.items()):
        if key == "H_src":
            lines.append(f"- The wet-well level is held at {v:.2f} m by the inlet control; it is not logged.")
        elif key == "H_res":
            lines.append(f"- The reservoir level is held at {v:.2f} m; it is not logged.")
    lines.append("")
    prow = []
    for u in units:
        prow.append(_pipe_row(f"{u.name} suction", "wet well", f"pump {u.name}", u.suction,
                              note="entrance and bends; strainer listed with the pump set"))
        prow.append(_pipe_row(f"{u.name} discharge", f"pump {u.name}", "header", u.discharge,
                              note="bends and isolating valve; check valve listed with the pump set"))
    prow.append(_pipe_row("main 1", "header", "intermediate chamber", st.main1))
    prow.append(_pipe_row("main 2", "intermediate chamber", "valve V-1", st.main2))
    prow.append(_pipe_row("outlet", "valve V-1", "reservoir", st.outlet, note="includes the exit loss"))
    tables["pipes"] = _pipes_df(prow)
    lines += ["## Pipes (tables/pipes.csv)", "", md_table(PIPE_HEAD, prow), "",
              "Roughness and minor-loss coefficients are the design values; K is referred to the pipe's own velocity.",
              "", "## Pump sets", ""]
    mot = []
    for u in units:
        sec, row = _pump_section(u, cat, tables, cert=task.info.get("certificate_points", {}).get(u.name))
        lines += sec
        mot.append(row)
    tables["pump_sets"] = pd.DataFrame(mot)
    lines += _valve_section(st.valve, info["x_nom"], "at the reservoir end of main 2", _dn(st.main1.diameter), tables)
    ref_on = np.asarray(ref.on, bool).reshape(len(units), -1)[:, 0]
    lines += ["## Controls and operation", "",
              f"- Duty pump{'s' if len(duty) > 1 else ''}: {', '.join(duty)}; "
              + ("the other sets are standby and join or rotate as the events log shows." if len(units) > len(duty)
                 else "a single set.") ,
              "- Pumps on a variable-frequency drive follow the frequency command logged under their SC tag; "
              "direct-on-line pumps run at the grid frequency (50 Hz). Parallel pumps run at one speed.",
              "- The control valve holds its commanded position (events.csv lists every command).",
              f"- Reference operating point (the point at which a leak and a check-valve backflow are stated): "
              f"{', '.join(n for n, o in zip(names, ref_on, strict=True) if o)} running at 50 Hz, valve V-1 at "
              f"{fnum(100 * float(np.asarray(ref.u_valve).ravel()[0]), 4)} % travel, wet well at "
              f"{float(np.asarray(ref.z_src).ravel()[0]):.2f} m, reservoir at {float(np.asarray(ref.z_res).ravel()[0]):.2f} m,"
              " water at 15 °C.", "",
              "## Water", "",
              "- Raw water; temperature logged (TT-001). Use standard properties of pure water at the logged "
              "temperature.", "",
              "## Instruments (tables/instruments.csv)", "",
              md_table(("Tag", "Measures", "Location", "Unit", "Range (4-20 mA)", "Stated accuracy",
                        "Mounting / zero elevation"), instrument_rows(task, where)), "",
              "Pressure transmitters read gauge pressure at their mounting elevation. Level transmitters read the "
              "water surface above their zero elevation.", ""]
    tables["instruments"] = instruments_csv(task, where)
    lines += _historian_section(task)
    lines += ["## Maintenance and event log", "", "See events.csv. Instrument recalibrations reset the "
              "transmitter's zero and span at the time listed.", ""]
    return dict(md="\n".join(lines), tables=tables, where=where)


def _media_text(fl):
    out = []
    for lay in fl.media or ():
        depth, d, _, _ = lay
        kind = "anthracite" if d >= 1.0e-3 else "silica sand"
        out.append(f"{kind} {depth:.2f} m, effective size {d * 1000:.2f} mm")
    return "; ".join(out)


def _filter_rows(task, filters, rated):
    from opsim.water import viscosity

    rows = []
    for fl in filters:
        q_r, t_r = rated[fl.name]
        dp = float(fl.clean_dp(q_r, float(viscosity(t_r))))
        rows.append((fl.name, fnum(fl.area, 6), fnum(q_r * 3600.0, 7), fnum(t_r, 3), f"{dp / 1e5:.3g}",
                     fnum(fl.k_branch, 6), _dn(fl.d_branch), _media_text(fl)))
    return rows


FILTER_HEAD = ("Filter", "Area (m²)", "Rated flow (m³/h)", "Rated temperature (°C)",
               "Clean-bed vessel drop at rated flow and temperature (bar)", "Branch fittings K", "Branch diameter",
               "Media")


def filtration_document(task):
    pl = task.plant
    tables = {}
    # locations of logged instruments (plant.md) and of the F3 tickets' resolving options (task.md): every signal an
    # option can name has an entry, so no internal signal name reaches a ticket ("H_out", "Q_f")
    where = {"Q_feed": "feed main, upstream of the inlet chamber", "turb_in": "feed water, inlet chamber",
             "T": "feed water", "H_down": "clearwell", "H_in": "filter inlet header", "H_out": "filter outlet header",
             "Q_f": "outlet pipe, upstream of the clearwell"}
    for fl in pl.filters:
        where[f"{fl.name}.dp"] = f"filter {fl.name} vessel, inlet to outlet flange"
        where[f"{fl.name}.q"] = f"filter {fl.name} outlet"
        where[f"{fl.name}.turb_out"] = f"filter {fl.name} outlet"
    rows = _filter_rows(task, pl.filters, task.rated)
    tables["filters"] = pd.DataFrame(rows, columns=["filter", "area_m2", "rated_flow_m3h", "rated_temperature_c",
                                                    "clean_dp_bar", "branch_k", "branch_diameter", "media"])
    prow = [_pipe_row("feed 1", "feed control station", "inlet chamber", pl.feed1),
            _pipe_row("feed 2", "inlet chamber", "filter inlet header", pl.feed2),
            _pipe_row("outlet", "filter outlet header", "clearwell", pl.outlet)]
    tables["pipes"] = _pipes_df(prow)
    lines = ["# Plant documentation: pressure filtration stage", "", "## Layout", "",
             f"A flow-controlled feed (the controller's setpoints are in events.csv) supplies {len(pl.filters)} "
             "parallel pressure filters through feed main 1, an inlet chamber and feed main 2 to the filter inlet "
             "header. The filtered water leaves through a common outlet header and the outlet pipe into the "
             "clearwell. Filters are backwashed in turn; a filter is out of service (no flow) during its backwash "
             "(about 10 to 20 minutes).", "",
             f"- Inlet chamber elevation {pl.z_leak:.2f} m; clearwell level zero at the site datum 0.00 m.",
             f"- Site elevation {fnum(pl.site_elevation, 4)} m above sea level.", "",
             "## Pipes (tables/pipes.csv)", "", md_table(PIPE_HEAD, prow), "",
             "## Filters (tables/filters.csv)", "", md_table(FILTER_HEAD, rows), "",
             "The clean-bed vessel drop is the pressure drop across the vessel with freshly backwashed media at the "
             "rated flow and temperature (the manufacturer's value, three significant figures). The branch fittings' "
             "K is referred to the branch pipe velocity.", "",
             "## Controls and operation", "",
             "- The feed flow is held at the controller's setpoint (events.csv).",
             "- Filters are backwashed on the plant's schedule (events.csv). Before the record the plant was "
             "restarted and every filter was backwashed; each filter starts the record with clean media.",
             "- Reference operating point (the point at which a leak is stated): the feed at "
             f"{fnum(3600 * float(np.asarray(task.ref_drivers.q_set).ravel()[0]), 5)} m³/h, every filter in "
             "service with clean media, water at 15 °C.", "",
             "## Water", "", "- Temperature and inlet turbidity are logged. Use standard properties of pure water "
             "at the logged temperature.", "",
             "## Instruments (tables/instruments.csv)", "",
             md_table(("Tag", "Measures", "Location", "Unit", "Range (4-20 mA)", "Stated accuracy",
                       "Mounting / zero elevation"), instrument_rows(task, where)), ""]
    tables["instruments"] = instruments_csv(task, where)
    lines += _historian_section(task)
    lines += ["## Maintenance and event log", "", "See events.csv.", ""]
    return dict(md="\n".join(lines), tables=tables, where=where)


def train_control_text(tr, fc_logged=True):
    """plant.md's sentence on how the train is controlled. A direct-on-line pump has no frequency command: it runs at
    the grid frequency (logged fix 2026-09-27; before it, the sentence named a frequency command for every train).
    ``fc_logged`` False (a research draw whose FC-001 channel mutation M2 removed) leaves out the FC-001 clause."""
    u = tr.unit
    runs = ("runs at a fixed frequency command" if u.drive is not None
            else f"runs direct on line at the grid frequency ({fnum(u.motor.f_nom, 3)} Hz)")
    fc = " (its output, the valve's travel command, is logged as FC-001)" if fc_logged else ""
    return {"fixed": f"The pump {runs} and the valve holds its commanded position.",
            "valve_flow": "A flow controller holds the flow measured by FT-001 at its setpoint by moving valve V-1"
                          f"{fc}; the pump {runs}.",
            "vfd_flow": "A flow controller holds the flow measured by FT-001 at its setpoint through the pump's drive "
                        f"(frequency limits {fnum(tr.f_min, 3)} to {fnum(tr.f_max, 3)} Hz); valve V-1 holds its "
                        "commanded position."}[tr.control]


def train_document(task):
    tr = task.plant
    info = task.info
    cat = info["catalogue"]
    u = tr.unit
    tables = {}
    uv = tr.uv
    where = {"Q1": "pump discharge" if tr.meter == "up" else "downstream of the intermediate chamber",
             "Q2": "clearwell inlet, downstream of the intermediate chamber", "T": "raw water",
             "turb_in": "raw water, filter inlet", "H_src": "source tank", "H_cw": "clearwell",
             f"{tr.filt.name}.dp": f"filter {tr.filt.name} vessel", "uvt": "UV reactor inlet (analyser)",
             f"{uv.name}.sensor": f"UV reactor {uv.name} duty sensor", "x_valve": "control valve V-1",
             f"{u.name}.H_suc": f"pump {u.name} suction", f"{u.name}.H_dis": f"pump {u.name} discharge",
             f"{u.name}.P_el": f"pump set {u.name} electrical input", f"{u.name}.n": f"pump {u.name} shaft",
             f"{u.name}.f": f"pump {u.name} drive command", "x_cmd": "flow controller output to control valve V-1",
             # the F3 tickets' resolving options (task.md): no internal signal name reaches a ticket ("H_vin")
             "H_vin": "upstream of control valve V-1", "H_vout": "downstream of control valve V-1",
             f"{tr.filt.name}.turb_out": f"filter {tr.filt.name} outlet"}
    prow = [_pipe_row(f"{u.name} suction", "source tank", f"pump {u.name}", u.suction),
            _pipe_row(f"{u.name} discharge", f"pump {u.name}", "pipe 1", u.discharge),
            _pipe_row("pipe 1", f"pump {u.name}", f"filter {tr.filt.name}", tr.pipe1),
            _pipe_row("pipe 2", f"filter {tr.filt.name}", f"UV reactor {uv.name}", tr.pipe2),
            _pipe_row("pipe 3", f"UV reactor {uv.name}", "intermediate chamber", tr.pipe3),
            _pipe_row("pipe 4", "intermediate chamber", "valve V-1", tr.pipe4),
            _pipe_row("pipe 5", "valve V-1", "clearwell", tr.pipe5, note="includes the exit loss")]
    tables["pipes"] = _pipes_df(prow)
    frows = _filter_rows(task, [tr.filt], {tr.filt.name: task.rated})
    tables["filters"] = pd.DataFrame(frows, columns=["filter", "area_m2", "rated_flow_m3h", "rated_temperature_c",
                                                     "clean_dp_bar", "branch_k", "branch_diameter", "media"])
    uv_rows = [("Reactor volume", f"{fnum(uv.volume * 1000, 7)} L"),
               ("Fluence rate at reference UVT, new lamp, clean sleeve", f"{fnum(uv.e0, 6)} mW/cm²"),
               ("Reference UVT", f"{fnum(uv.uvt_ref, 3)} % (1 cm)"), ("Effective optical path", f"{fnum(uv.path_cm, 6)} cm"),
               ("Sensor water layer", f"{fnum(uv.sensor_cm, 6)} cm"),
               ("Sensor reading, new lamp, clean sleeve, reference UVT", f"{fnum(uv.i0_sensor, 7)} W/m²"),
               ("Rated lamp life", f"{fnum(uv.lamp_life_h, 5)} h"),
               ("End-of-lamp-life output factor", f"{fnum(uv.eoll, 6)} (output falls linearly with running hours)"),
               ("Inlet loss coefficient K", f"{fnum(uv.k_loss, 6)} on {_dn(uv.d_inlet)}"),
               ("Lamp running hours at the record start", f"{fnum(task.drivers.lamp_hours0, 6)} h")]
    tables["uv_reactor"] = pd.DataFrame(uv_rows, columns=["item", "value"])
    from .mutation import dropped_tags

    fc_logged = "FC-001" not in dropped_tags(task)  # always, unless research mutation M2 removed the channel
    ctl = train_control_text(tr, fc_logged)
    lines = ["# Plant documentation: treatment train", "", "## Layout", "",
             f"Pump set {u.name} draws from a source tank and delivers through pipe 1 to pressure filter "
             f"{tr.filt.name}, pipe 2 to UV reactor {uv.name}, pipe 3 to an intermediate chamber, pipe 4 to control "
             "valve V-1 and pipe 5 into the clearwell. The pump stops while the filter is backwashed.", "",
             f"- Source tank: floor at the datum 0.00 m; minimum operating level {tr.z_min_op:.2f} m.",
             f"- Intermediate chamber elevation {tr.z_leak:.2f} m; site elevation {fnum(tr.site_elevation, 4)} m above "
             "sea level.", "",
             "## Pipes (tables/pipes.csv)", "", md_table(PIPE_HEAD, prow), ""]
    sec, row = _pump_section(u, cat, tables, cert=info.get("certificate_points", {}).get(u.name))
    tables["pump_sets"] = pd.DataFrame([row])
    lines += ["## Pump set", ""] + sec
    lines += ["## Filter (tables/filters.csv)", "", md_table(FILTER_HEAD, frows), "",
              "The clean-bed vessel drop is the manufacturer's value at the rated flow and temperature (three "
              "significant figures). Before the record the filter was backwashed; it starts the record clean.", "",
              "## UV reactor (tables/uv_reactor.csv)", "", md_table(("Item", "Value"), uv_rows), "",
              "The duty sensor reads the UV intensity through the water layer stated above; the sleeve and the "
              "sensor window are wiped at the times in events.csv.", ""]
    # under valve flow control the controller's output is the valve command, logged as FC-001 (logged fix 2026-09-27)
    lines += _valve_section(tr.valve, TRAIN_X_NOM, "at the clearwell end of pipe 4", _dn(tr.pipe4.diameter), tables,
                            note="(the flow controller's output, logged as FC-001, is the travel command)."
                            if tr.control == "valve_flow" and fc_logged else "(see events.csv for the commands).")
    lines += ["## Controls and operation", "", f"- {ctl}",
              f"- Flowmeter FT-001 is {'upstream' if tr.meter == 'up' else 'downstream'} of the intermediate chamber.",
              "- Reference operating point (the point at which a leak is stated): " + _train_ref_text(task), "",
              "## Water", "", "- Temperature, turbidity and UVT are logged. Use standard properties of pure water at "
              "the logged temperature.", "",
              "## Instruments (tables/instruments.csv)", "",
              md_table(("Tag", "Measures", "Location", "Unit", "Range (4-20 mA)", "Stated accuracy",
                        "Mounting / zero elevation"), instrument_rows(task, where)), ""]
    tables["instruments"] = instruments_csv(task, where)
    lines += _historian_section(task)
    lines += ["## Maintenance and event log", "", "See events.csv (backwashes, UV wipes, recalibrations).", ""]
    return dict(md="\n".join(lines), tables=tables, where=where)


def _train_ref_text(task):
    tr = task.plant
    rd = task.ref_drivers

    def one(v):
        return float(np.asarray(v).ravel()[0])

    parts = []
    if tr.control in ("valve_flow", "vfd_flow"):
        parts.append(f"the flow controller at {fnum(3600 * one(rd.q_sp), 6)} m³/h")
    if tr.control in ("fixed", "valve_flow") and tr.unit.drive is not None:
        parts.append(f"the drive at {fnum(one(rd.f), 5)} Hz")
    elif tr.control in ("fixed", "valve_flow"):
        parts.append("the pump at the grid frequency")
    if tr.control in ("fixed", "vfd_flow"):
        parts.append(f"valve V-1 at {fnum(100 * one(rd.u_valve), 4)} % travel")
    parts += [f"source tank at {one(rd.z_src):.2f} m", f"clearwell at {one(rd.z_cw):.2f} m",
              "the filter in service with clean media", "water at 15 °C"]
    return ", ".join(parts) + "."


def plant_document(task):
    return {"station": station_document, "filtration": filtration_document, "train": train_document}[
        task.archetype](task)


__all__ = ["plant_document", "TRAIN_X_NOM"]
