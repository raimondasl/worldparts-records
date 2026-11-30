"""Hypotheses the ticket allows (AVMIN.md section 8): enumeration from the ticket and the plant's hosts only."""

from __future__ import annotations

from ..model.faults import FORMS, ONSETS, PUMP, SENSOR, FaultInst


def hosts(world, name):
    """Hosts of a fault in this plant (the ticket allows the name; the plant decides where it can sit)."""
    if name in PUMP:
        if world.archetype == "train":
            units = [world.unit_name]
        else:
            units = list(world.unames)
        if name == "pump_running_slow":
            units = [u for u in units if world.units[u].drive is not None]
        return units
    return [None]


def sensor_hosts(world, name):
    kind = "pressure" if name == "pressure_sensor_fault" else "flow"
    return [o.tag for o in world.obs if o.kind == kind]


def sensor_variants(world, name):
    out = []
    for tag in sensor_hosts(world, name):
        for form in FORMS:
            for on in ONSETS:
                out.append(FaultInst(name, tag, form, on))
    return out


def null_effect_reason(world, fi):
    """A pump fault on a unit that never runs in the record leaves every prediction unchanged (dropped). A check
    valve on a pump that runs at the reference operating point has no ticket magnitude (dropped)."""
    if world.archetype == "station" and fi.name in PUMP and fi.name != "check_valve_passing":
        i = world.unames.index(fi.host)
        if not world.log.on[i].any():
            return f"{fi.host} never runs in the record"
    if world.archetype == "station" and fi.name == "check_valve_passing":
        # task.md defines the magnitude as the "backflow through a standby pump's check valve at the reference
        # operating point"; plant.md names the pumps running at that point
        if fi.host in world.b.doc.ref["on"]:
            return (f"{fi.host} runs at the reference operating point (plant.md): the ticket states a check-valve "
                    "backflow only for a standby pump there")
        i = world.unames.index(fi.host)
        others = [j for j in range(len(world.unames)) if j != i]
        standby = (~world.log.on[i]) & world.log.on[others].any(axis=0) if others else world.log.on[i] & False
        if not standby.any():
            return f"{fi.host} is never on standby beside a running pump"
    return None


def physical_singles(world, ticket):
    """(single fault instances to fit in the hydraulic block, special names, dropped list)."""
    singles, dropped, special = [], [], []
    for n in ticket.allowed:
        if n in SENSOR:
            special.append(n)
            continue
        if n == "uv_lamp_degraded":
            if world.archetype != "train":
                dropped.append(dict(hyp=n, reason="no UV reactor"))
            else:
                special.append(n)
            continue
        if n == "low_suction_level" and (world.archetype == "train" or getattr(world, "i_lt1", None) is not None):
            special.append(n)  # the source level is logged: a derived feature of every world
            continue
        for h in hosts(world, n):
            fi = FaultInst(n, h)
            why = null_effect_reason(world, fi)
            if why:
                dropped.append(dict(hyp=fi.id, reason=why))
            else:
                singles.append(fi)
    return singles, special, dropped


__all__ = ["hosts", "sensor_hosts", "sensor_variants", "physical_singles", "null_effect_reason", "SENSOR"]
