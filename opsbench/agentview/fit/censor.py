"""H3b (owner decision OD1 (b); framework section 6; DOCONLY-DESIGN-2026-10-15 sections 2.1 and 6 item 6): an ACCEPT
that a G row could bind is censored, never counted as evidence that a task is valid.

A G row is a box derived from, or numerically tied to, the generator's settings (families.json, documented setting:
the as-built shape terms, the falling curve, the roughness and minor-loss ratios, the deposit law, the irreversible
fraction, the UV window drift, and the leak exponent's lower edge). Hidden information may make a rejection harder to
obtain, never accept a task: an ACCEPT is an absence claim (no other class within the margin), and a G box can only
have removed worlds.

Which rows 'could bind' (the operational test, AV-min's reading): a row binds when a world the ACCEPT rests on sits on
the edge of its box (BaseWorld.binding_rows: a free parameter at an end of its box; an as-built curve within 1e-3 of
failing 'strictly falling'; the UV block's sleeve-rate box at its upper end, which carries the window drift). The
worlds the ACCEPT rests on:
* the best world of the primary reading;
* the class-best world of every other class in its table, at any distance: each could come nearer with that box
  freed (on k13102 freeing a box that is not G, the slip leaf, moved the pipe-scaling class from an observed 55.2 in
  build 5 to 2.36, so a class far outside the expected delta chi2's window is not safe);
* the worlds the margin's expected delta chi2 rests on (fit.expected: each competitor refitted to the best world's
  noise-free prediction; review of the H3b build, 2026-10-17): a G box that stops one of those refits binds the
  margin itself;
* the world the primary reading's R2 grades when it is not the best world (owner decision of 2026-10-17, (a): the
  lowest world of the best world's class that the decide found, a point of its own magnitude profile below it;
  decide.pipeline.graded_world): the rows its point recorded (fit.interval.hyd_interval, point_rows).
A G row no such world presses on is taken not to bind. That is narrower than the labeller's reading, which states every
absence claim as censored by the G rows (its records' bounded_by): under that reading every ACCEPT would be censored.
Gold-blind: computed on the primary reading's class table and its expected delta chi2 record, whatever the decision;
the rules mark an ACCEPT with it.
"""

from __future__ import annotations

from .classes import class_table

CENSOR_RULE = (
    "censored ACCEPT (H3b, OD1 (b), framework section 6): an ACCEPT is censored when a G row (a box derived from, or "
    "tied to, the generator's settings: documented rows 3, 4, 6, 7, 10, the deposit law, the irreversible fraction and "
    "the leak exponent's lower edge) binds a world it rests on: the best world of the primary reading, the "
    "class-best world of another class of its table (at any distance), a world the margin's expected delta chi2 "
    "rests on (a competitor refitted to the best world's prediction), or the world the reading's R2 grades when it "
    "is a point of the best world's own magnitude profile below it (owner decision of 2026-10-17), sits on the edge "
    "of that box (a parameter at an end of its box; an as-built curve within 1e-3 of failing 'strictly falling'; the "
    "UV sleeve-rate box at its upper end, which carries the window drift). A censored ACCEPT is reported apart and "
    "never counted as evidence that a task is valid. A G row no such world presses on is taken not to bind (the "
    "labeller's reading would censor every ACCEPT).")


def is_g(basis):
    """Whether a basis code names a box tied to the generator (G, alone or in a combination)."""
    return "G" in str(basis or "").replace("+", " ").split()


def world_rows(search, cand):
    """Every row a candidate world presses on (its hydraulic world's and, on a train, its UV fit's), with basis
    codes."""
    hf = cand.hyd
    w = search.ctx.world[hf.setting]
    rows = list(w.binding_rows(hf.p)) if hasattr(w, "binding_rows") else []
    if cand.uv not in ("", None) and search.uv and hf.setting in search.uv and hf.setting in search.ctx.uv:
        fit = search.uv[hf.setting].get(cand.uv)
        if fit is not None:
            rows += [dict(r, block="uv") for r in search.ctx.uv[hf.setting].binding_rows(fit)]
    return rows


def _keep(rows):
    """The fields of a row the record keeps, and its note where it has one (an error row's reason)."""
    out = []
    for r in rows:
        d = {k: r.get(k) for k in ("param", "row", "side", "value", "basis", "block")}
        if r.get("note"):
            d["note"] = r["note"]
        out.append(d)
    return out


def _error_rows(e):
    """A failed row reading, recorded and taken as binding (an ACCEPT is never helped by an error)."""
    return [dict(param="error", row="error", basis="G", value=None, side=None, note=f"{type(e).__name__}: {e}")]


def point_rows(search, setting, p):
    """The rows the hydraulic world of ``setting`` at parameters ``p`` presses on, as censor_record keeps them (owner
    decision of 2026-10-17, (a): a magnitude profile's point records them, fit.interval.hyd_interval, so the censor
    can read a profile point that the primary reading's R2 grades). Its UV fit is its profile's world's."""
    w = search.ctx.world[setting]
    if not hasattr(w, "binding_rows"):
        return []
    try:
        return _keep(w.binding_rows(p))
    except Exception as e:  # noqa: BLE001 - as censor_record
        return _keep(_error_rows(e))


def censor_record(search, cands, reading="ticket", exp=None, graded=None):
    """decision.json 'censor': the G rows that bind the worlds an ACCEPT of this reading would rest on (module
    docstring), gold-blind. ``exp``: the reading's expected delta chi2 record (fit.expected.expected_table), whose
    entries carry the rows their refit worlds press on (refit_rows). ``graded``: the world the reading's R2 grades
    (decide.pipeline.graded_world, gold-blind; owner decision of 2026-10-17, (a)): when it is a point of the best
    world's own magnitude profile, below it, the ACCEPT rests on that world too, and the rows its point recorded are
    read (a point with no rows recorded is taken as binding)."""
    tab = class_table(cands, reading)
    out = dict(rule=CENSOR_RULE, reading=reading, worlds=[], binding=[], censors=False)
    if not tab:
        return out
    best = min(tab.values(), key=lambda c: c.chi2)
    order = [best] + sorted((c for cls, c in tab.items() if cls != best.cls), key=lambda c: c.chi2)
    for c in order:
        try:
            rows = world_rows(search, c)
        except Exception as e:  # noqa: BLE001 - recorded, and taken as binding (an ACCEPT is never helped by an error)
            rows = _error_rows(e)
        g = [r for r in rows if is_g(r.get("basis"))]
        ent = dict(world=c.id, cls=list(c.cls), dchi2=float(c.chi2 - best.chi2), best=c is best,
                   source="the best world" if c is best else "a class-best world", rows=_keep(rows),
                   g_rows=sorted({r["row"] for r in g}))
        out["worlds"].append(ent)
        if g:
            out["binding"].append(dict(world=c.id, cls=list(c.cls), dchi2=ent["dchi2"], g_rows=ent["g_rows"],
                                       params=sorted({r["param"] for r in g}), source=ent["source"]))
    if graded and graded.get("of") == best.id and (graded.get("below") or 0.0) > 0.0:
        rows = graded.get("rows")
        if rows is None:
            rows = _error_rows(ValueError("the point recorded no rows"))
        g = [r for r in rows if is_g(r.get("basis"))]
        ent = dict(world=graded["id"], cls=list(best.cls), dchi2=-float(graded["below"]), best=False,
                   source=f"the world the reading's R2 grades ({graded.get('at')})", rows=_keep(rows),
                   g_rows=sorted({r["row"] for r in g}))
        out["worlds"].append(ent)
        if g:
            out["binding"].append(dict(world=ent["world"], cls=ent["cls"], dchi2=ent["dchi2"], g_rows=ent["g_rows"],
                                       params=sorted({r["param"] for r in g}), source=ent["source"]))
    for e in (exp or {}).get("entries") or []:
        rows = e.get("refit_rows")
        if rows is None:  # the observed fallback: its world is the class-best world, checked above
            continue
        g = [r for r in rows if is_g(r.get("basis"))]
        ent = dict(world=f"{e['id']} (refit)", cls=list(e["cls"]), dchi2=float(e["dchi2"]), best=False,
                   source="the world the margin's expected delta chi2 rests on (" + str(e.get("refit_source")) + ")",
                   rows=_keep(rows), g_rows=sorted({r["row"] for r in g}))
        out["worlds"].append(ent)
        if g:
            out["binding"].append(dict(world=ent["world"], cls=ent["cls"], dchi2=ent["dchi2"], g_rows=ent["g_rows"],
                                       params=sorted({r["param"] for r in g}), source=ent["source"]))
    out["censors"] = bool(out["binding"])
    return out


__all__ = ["CENSOR_RULE", "is_g", "world_rows", "point_rows", "censor_record"]
