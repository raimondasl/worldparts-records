"""Progress of the generation runs, read from the files alone (``uv run python -m generators status``): no process
needs to be watched and no wait script is needed. Per development slot (``devset.slot_state``): its rejected
attempts and then the attempt in progress, screening, screened, r1 written, validating (n, realisations per
estimator), accepted, or unfilled at the redraw limit; per acceptance cell: screens and full validations written; the
scheduler's courtesy mode (``work/COURTESY.json``, written every 2 s by a running generation command)."""

from __future__ import annotations

import json
import os
import time

CELLS = ("F1_G-ind", "F1_G-epa", "F2_G-ind", "F3_G-ind", "F3_G-epa", "F4_G-ind", "F4_G-epa")


def status(work, truth_root, set_name="dev", bundles_root=None) -> str:
    out = [time.strftime("%Y-%m-%d %H:%M")]
    from .cells import PUBLIC_SEED, slot_table
    from .devset import slot_state, status_line
    from .truthfile import read_json

    bundles_root = bundles_root or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(work))),
                                                "opsbench-bundles")
    for s in slot_table(set_name, PUBLIC_SEED) if set_name == "dev" else []:
        out.append(status_line(slot_state(s, work, truth_root, bundles_root)))
    for c in CELLS:
        d = os.path.join(work, "accept", c)
        names = os.listdir(d) if os.path.isdir(d) else []
        n_s = sum(n.startswith("screen_") for n in names)
        fulls = [r for r in (read_json(os.path.join(d, n)) for n in names if n.startswith("full_")) if r is not None]
        acc = sum(bool(r.get("accepted")) for r in fulls)
        out.append(f"accept {c}: screens {n_s}/200, full {len(fulls)} ({acc} accepted)")
    line = courtesy_line(work)
    if line:
        out.append(line)
    out.append(pool_line(work))
    for f, what in (("PAUSE", "every worker is frozen until it is removed"),
                    ("WORKERS", "it caps the running workers")):
        if os.path.exists(os.path.join(work, f)):
            out.append(f"note: work/{f} exists: {what}")
    note = workers_note(work)
    if note:
        out.append(note)
    return "\n".join(out)


def pool_line(work) -> str:
    """Which command holds the work folder's pool lock (one pool at a time; ``scheduler.acquire_pool_lock``)."""
    from .scheduler import pool_holder

    who = pool_holder(work)
    if who is None:
        return "pool: none running (a generation command may start)"
    return (f"pool: pid {who.get('pid', '?')} ({who.get('what') or '?'}) since {who.get('started', '?')}; another "
            "generation command refuses to start until it ends")


def workers_note(work, cap=3):
    """A note when ``work/WORKERS`` does not cap the running workers at 3 or fewer: FREEZES.md's session setting
    ('Validation during sessions: at most 3 worker processes', PREREGISTRATION 8) names that file."""
    path = os.path.join(work, "WORKERS")
    try:
        with open(path, encoding="utf-8") as fh:
            n = int(fh.read().strip())
    except FileNotFoundError:
        return (f"note: work/WORKERS is absent: before any Stage 0 session, write {cap} (or fewer) to it (FREEZES.md: "
                f"validation during sessions uses at most {cap} worker processes)")
    except (OSError, ValueError):
        return f"note: work/WORKERS is unreadable: write a number, {cap} or fewer, before any Stage 0 session"
    if n > cap:
        return (f"note: work/WORKERS says {n}: during the Stage 0 sessions it must be {cap} or fewer (FREEZES.md, "
                "PREREGISTRATION 8)")
    return None


def courtesy_line(work, now=None, stale_s=60.0):
    """The scheduler's courtesy state from ``work/COURTESY.json``, or None when no run has written it. A state not
    updated for over ``stale_s`` seconds (and not 'stopped') means the run's main process is gone."""
    try:
        with open(os.path.join(work, "COURTESY.json"), encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError):
        return None
    idle = rec.get("idle_s")
    idle_txt = "unknown" if idle is None else (f"{idle / 60:.1f} min" if idle >= 60 else f"{idle:.0f} s")
    line = (f"courtesy ({rec.get('time', '?')}): {rec.get('mode', '?')}, owner idle {idle_txt}; limit "
            f"{rec.get('limit', '?')} of {rec.get('workers', '?')} workers: {rec.get('running', '?')} running, "
            f"{rec.get('frozen', '?')} frozen")
    if rec.get("freezing") is False:
        line += " (freezing is off: no kill-on-close job object; the limit holds back new jobs only)"
    age = (time.time() if now is None else now) - float(rec.get("t", 0.0))
    if rec.get("mode") != "stopped" and age > stale_s:
        line += f" (no update for {age / 60:.0f} min: the run's main process is not running)"
    return line


__all__ = ["status", "courtesy_line", "pool_line", "workers_note"]
