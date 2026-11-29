"""Speed-ups of AV-min that the owner approved on 2026-10-10 (AVMIN.md sections 16 and 17e-17g). Each one is
switchable on the decide command line and recorded in decision.json ('speedups'); the defaults are on.

batch_jacobian (decide --batch-jacobian on|off): the columns of a station's finite-difference Jacobian are solved in
one stacked station solve (agentview.model.stationbatch.simulate_station_batch, built from opsim's own functions)
instead of one simulate_station call per column. Every column gets the bits of its own call (tests/test_stationbatch.py,
tests/test_avmin.py), so the Jacobians, the fits and the decision are unchanged; only the CPU time falls. Trains keep
one call per column whatever the switch: their solve is sequential in time (the filter deposit), and stacking rows on a
train gave no gain (section 17f).

short_singles (decide --short-singles on|off): a shorter first round for the singles. Every single's stage-A fit
pauses after 2 of its 6 Jacobians; the competitive ones (fit.search.SHORT_RULE) go on to their full budget, exactly as
before, and the others stop there, marked 'short round' in decision.json (their chi2 an upper bound). When the pair
stage will run, every stopped single is resumed first (section 17g). Off, the search is build 2's.
"""

DEFAULTS = {"batch_jacobian": True, "short_singles": True}


def resolve(over=None) -> dict:
    """The run's speed-ups: the defaults, with the given switches applied. An unknown name is an error."""
    out = dict(DEFAULTS)
    for k, v in (over or {}).items():
        if k not in DEFAULTS:
            raise ValueError(f"unknown speed-up {k!r} (known: {sorted(DEFAULTS)})")
        out[k] = bool(v)
    return out
