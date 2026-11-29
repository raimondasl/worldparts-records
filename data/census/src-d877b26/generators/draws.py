"""One draw of a slot: the seed sequence, the family builder and the plant-constraint redraws.

``draw_task(slot, set_seed, stream, attempt)`` returns a ``TaskSpec`` or raises ``Redraw`` when the draw
cannot host the slot's truth on its plant (for example a suction-fault cap below m_min + floor); such
constraint redraws are logged like validity rejections (rule ``plant``, estimator ``generator``).
"""

from __future__ import annotations

from .cells import Slot, draw_rng, realisation_seed
from .station import Redraw


def draw_task(slot: Slot, set_seed, stream: str, attempt: int, mutation=None):
    """``mutation``: None (the default: the draw exactly as it always was), a ``generators.mutation.Mutation`` or a
    tuple of them. Neutral operators are dropped first; with any operator left the stream must be ``census`` and
    the draw runs inside the mutation scope, which records what applied in ``task.info['mutation']``."""
    from .gepa import GepaEdge

    muts = ()
    if mutation is not None:
        from . import mutation as mut

        muts = mut.normalise(mutation)
        if muts:
            mut.check_stream(stream)
    try:
        if not muts:
            return _draw_task(slot, set_seed, stream, attempt)
        with mut.scope(slot, set_seed, stream, attempt, muts) as sc:
            return mut.finish(_draw_task(slot, set_seed, stream, attempt), sc)
    except GepaEdge as e:
        raise Redraw(str(e)) from e


def _draw_task(slot: Slot, set_seed, stream: str, attempt: int):
    rng = draw_rng(set_seed, stream, slot.cell, slot.cell_slot, attempt)
    seed = realisation_seed(set_seed, stream, slot.cell, slot.cell_slot, attempt)
    fam, arch = slot.family, slot.archetype
    if fam == "F3":
        if arch == "station":
            from .station import f3_station

            return f3_station(slot, seed, rng)
        if arch == "filtration":
            from .filtration import f3_filtration

            return f3_filtration(slot, seed, rng)
        if arch == "train":
            from .train import f3_train

            return f3_train(slot, seed, rng)
    if fam == "F1":
        from .f1 import f1_station

        return f1_station(slot, seed, rng)
    if fam == "F2":
        from .filtration import f2_filtration

        return f2_filtration(slot, seed, rng)
    if fam == "F4":
        from .f4 import f4_station

        return f4_station(slot, seed, rng)
    raise KeyError((fam, arch))


def accept_slot(cell, k: int, set_name: str = "test"):
    """The k-th acceptance draw of a cell (PREREGISTRATION 6.5: 200 public-seed draws per cell) takes the
    slot template k mod n of the test set's slots of that cell, so a cell's acceptance rate is measured on the
    test distribution of its strata, groups and scenarios."""
    from dataclasses import replace

    from .cells import GENERATOR_CLASSES, slot_table

    slots = [s for s in slot_table(set_name) if s.cell == tuple(cell)]
    slots.sort(key=lambda s: s.cell_slot)
    base = slots[k % len(slots)]
    kw = {}
    if base.stratum == "ambiguous":  # every equivalence class of the generator equally often
        classes = GENERATOR_CLASSES[base.generator]
        kw["group"] = classes[(k // len(slots)) % len(classes)]
    if base.family in ("F1", "F2"):  # the boolean strata alternate with k, as they do over a set's slots
        key = "deterioration" if base.family == "F1" else "fouling_real"
        kw["extra"] = dict(base.extra, **{key: bool(k % 2 == 0)})
    return replace(base, set="accept", task_id=f"acc-{cell[0].lower()}-{cell[1].lower()}-{k:03d}", cell_slot=k,
                   **kw)


__all__ = ["draw_task", "accept_slot", "Redraw"]
