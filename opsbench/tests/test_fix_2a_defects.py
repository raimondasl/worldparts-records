"""The two generator defects found by the owner's transcript check of 2026-09-27 (option 2a; sealed appendix A6.18).

* A direct-on-line treatment-train pump ran at 48 Hz (``opsim.design.train_drivers``) while plant.md states the
  grid frequency and events.csv logs no frequency; the references' operating log read the hidden 48 Hz
  (``validation.realise.operating_log``). A direct-on-line train now runs at its motor's nominal frequency, and
  plant.md says so; a train on a drive keeps its logged 48 Hz command.
* An F4 ticket stated the as-built pump as a nuisance even when plant.md prints the pump's works-test certificate,
  from which validation takes the pump as built. A certified pump's ticket now states no as-built nuisance.
"""

from __future__ import annotations

import os
from dataclasses import replace

import numpy as np
import pytest

from generators.plantdoc import train_control_text
from opsim.design import random_train, train_drivers
from opsim.pump import Drive

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _train(seed=0, **kw):
    rng = np.random.default_rng(seed)
    tr, info = random_train(rng)
    return replace(tr, **kw), info


def test_a_direct_on_line_train_runs_at_the_grid_frequency_and_a_drive_at_its_command():
    tr, info = _train()
    dol = replace(tr, unit=replace(tr.unit, drive=None))
    vfd = replace(tr, unit=replace(tr.unit, drive=Drive()))
    assert dol.unit.motor.f_nom == 50.0
    assert np.all(train_drivers(np.random.default_rng(1), dol, info, 50).f == 50.0)
    assert np.all(train_drivers(np.random.default_rng(1), vfd, info, 50).f == 48.0)


def test_the_frequency_fix_draws_nothing_so_every_other_driver_is_unchanged():
    tr, info = _train()
    a = train_drivers(np.random.default_rng(7), replace(tr, unit=replace(tr.unit, drive=None)), info, 60)
    b = train_drivers(np.random.default_rng(7), replace(tr, unit=replace(tr.unit, drive=Drive())), info, 60)
    for name in ("t", "t_c", "z_src", "z_cw", "turb", "uvt", "on", "u_valve", "q_sp", "in_service"):
        assert np.array_equal(getattr(a, name), getattr(b, name)), name
    assert a.lamp_hours0 == b.lamp_hours0 and a.sleeve_cleans == b.sleeve_cleans


@pytest.mark.parametrize("control", ["fixed", "valve_flow"])
def test_plant_md_states_the_grid_frequency_of_a_direct_on_line_pump(control):
    tr, _ = _train(control=control)
    dol = train_control_text(replace(tr, unit=replace(tr.unit, drive=None)))
    vfd = train_control_text(replace(tr, unit=replace(tr.unit, drive=Drive())))
    assert "pump runs direct on line at the grid frequency (50 Hz)" in dol
    assert "frequency command" not in dol
    assert "runs at a fixed frequency command" in vfd  # a drive's text is as before
    assert "direct on line" not in vfd


def test_a_flow_controlled_drive_text_is_unchanged():
    tr, _ = _train(control="vfd_flow")
    for drive in (None, Drive()):
        text = train_control_text(replace(tr, unit=replace(tr.unit, drive=drive)))
        assert text.startswith("A flow controller holds the flow measured by FT-001 at its setpoint through the "
                               "pump's drive (frequency limits")


def _dev_task(task_id):
    from generators.cells import PUBLIC_SEED, slot_table
    from generators.draws import draw_task
    from generators.truthfile import read_json

    meta = read_json(os.path.join(HERE, "truth", "dev", f"{task_id}.meta.json"))
    if meta is None:
        pytest.skip("the development truth folder is not here")
    slot = next(s for s in slot_table("dev", PUBLIC_SEED) if s.task_id == task_id)
    return draw_task(slot, PUBLIC_SEED, "dev", int(meta["attempt"]))


def test_ops_f3_002_runs_its_direct_on_line_pump_at_50_hz():
    task = _dev_task("ops-f3-002")
    u = task.plant.unit
    assert u.drive is None
    on = np.asarray(task.drivers.on, bool) & np.asarray(task.drivers.in_service, bool)
    assert np.all(np.asarray(task.sim.signals[f"{u.name}.f"], float)[on] == 50.0)


def _slot_draw(task_id, attempt):
    from generators.cells import PUBLIC_SEED, slot_table
    from generators.draws import draw_task

    slot = next(s for s in slot_table("dev", PUBLIC_SEED) if s.task_id == task_id)
    return draw_task(slot, PUBLIC_SEED, "dev", attempt)


def test_a_valve_flow_train_logs_its_controller_output_exactly():
    """D3: every estimator's operating log carries the valve position the flow controller sets
    (``validation.realise.operating_log``); the agent now gets the controller's output as FC-001, an exact tag, and
    the positioner deadband from plant.md, so the valve position is the documented play of the logged command."""
    from generators.plantdoc import plant_document
    from opsim.hydraulics import positioner_play
    from opsim.sensors import true_value
    from validation.pipeline import ESTIMATORS, make_model

    task = _slot_draw("ops-f3-002", 3)  # attempt 3 of the train slot is a valve-flow train
    assert task.plant.control == "valve_flow"
    fc = next(s for s in task.sensors if s.tag == "FC-001")
    assert (fc.kind, fc.signal) == ("command", "x_cmd")
    x_cmd = np.asarray(task.sim.signals["x_cmd"], float)
    assert np.array_equal(true_value(fc, task.sim), 100.0 * x_cmd)
    on = np.asarray(task.drivers.on, bool) & np.asarray(task.drivers.in_service, bool)
    x_valve = np.asarray(task.sim.signals["x_valve"], float)
    play = positioner_play(x_cmd, task.plant.valve.deadband)
    assert np.max(np.abs(play[on] - x_valve[on])) < 1e-9
    assert np.ptp(x_valve[on]) > 0.01  # the controller moves the valve: the command is information
    for est in ("oracle", "R-a"):
        assert "FC-001" not in make_model(task, ESTIMATORS[est]).observable()  # an input, never a residual
    md = plant_document(task)["md"]
    assert "(its output, the valve's travel command, is logged as FC-001)" in md
    assert "(the flow controller's output, logged as FC-001, is the travel command)." in md
    assert "see events.csv for the commands" not in md


def test_a_fixed_train_logs_no_controller_output():
    task = _dev_task("ops-f3-002")
    assert task.plant.control == "fixed"
    assert not any(s.kind == "command" for s in task.sensors)


def _f4_ticket(task):
    from generators.plantdoc import plant_document
    from generators.ticket import f4_md

    return "\n".join(f4_md(task, plant_document(task)))


def test_a_certified_pump_has_no_as_built_nuisance_in_its_f4_ticket():
    task = _dev_task("ops-f4-001")
    u = task.plant.units[0]
    assert u.name in task.certificate  # the task validation takes the pump as built from
    md = _f4_ticket(task)
    assert f"- pump {u.name} as built: none; its works-test certificate (plant.md) gives the as-built curve;" in md
    assert "head scale" not in md and "flow scale" not in md


def test_an_uncertified_pump_keeps_its_as_built_nuisance_line():
    task = _dev_task("ops-f4-002")
    u = task.plant.units[0]
    assert u.name not in task.certificate
    md = _f4_ticket(task)
    line = next(ln for ln in md.splitlines() if ln.startswith(f"- pump {u.name} as built"))
    assert line == (f"- pump {u.name} as built, against the catalogue curve: flow scale 0.92 to 1.08, head scale 0.95 "
                    "to 1.05, head slope -0.05 to 0.05 of the catalogue BEP head per unit relative flow, loss-power "
                    "scale 0.85 to 1.3 and loss-power slope -0.15 to 0.15 per unit relative flow;")
