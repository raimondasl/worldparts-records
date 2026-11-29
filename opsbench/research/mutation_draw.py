"""Mutated census draws and their clean twins (generators.mutation; MUTATIONS.md section 6).

    set UV_PROJECT_ENVIRONMENT=D:/worldparts-data/mutation/venv-branch
    D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/mutation_draw.py \\
        --out D:/worldparts-data/mutation/runs/<name> --cell F3/G-ind --k 0-9 --op M1:1.0 [--op M3] \\
        [--op M8:0.05] [--op M5:0.1:side=centre] --realisations 1 [--no-twin]

Per draw, under <out>/<F3_G-ind>/k<k>/a<attempt>/: clean/ (unless --no-twin) and mut/, each with r<k>/ (the bundle),
task.pkl, draw.json and datasheet.json; mut/ also holds mutation.json (the record, the operators not applicable or
infeasible on this draw, and the twin difference: the agent files that changed, the document lines that changed,
and the physical effect size, the RMS change of each logged true signal in units of its stated accuracy); each
folder has SHA256SUMS. <out>/run.jsonl holds the timings. The attempt is the first one whose clean draw is not a
redraw; every twin uses it. M5 without a target runs its planning pass (``mutation.plan_m5``) on the clean draw.

One process, idle priority, BLAS at one thread. Never the generators command line, a Runtime, a pool, a POOL.lock,
a checkpoint folder or a work/ folder; only the census stream; --out must be a new folder under
D:/worldparts-data/mutation.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import difflib  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

SCRATCH = "D:/worldparts-data/mutation"
TEXT_DOCS = ("plant.md", "task.md", "events.csv", "plant.inp")


def _norm(p):
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/").rstrip("/")


def check_out(out):
    o, root = _norm(out), _norm(SCRATCH)
    if not o.startswith(root + "/"):
        raise SystemExit(f"--out must be under {SCRATCH}")
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: nothing is overwritten")


def parse_ks(text):
    out = []
    for part in text.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def files_of(d):
    out = {}
    for root, _, names in os.walk(d):
        for n in names:
            p = os.path.join(root, n)
            out[os.path.relpath(p, d).replace(os.sep, "/")] = p
    return out


def write_sums(d):
    lines = [f"{sha(p)}  {rel}" for rel, p in files_of(d).items() if rel != "SHA256SUMS"]
    with open(os.path.join(d, "SHA256SUMS"), "w", encoding="ascii", newline="\n") as fh:
        fh.write("\n".join(sorted(lines, key=lambda s: s[66:])) + "\n")


def write_draw(task, slot, d, ks):
    """task.pkl, draw.json, datasheet.json and r<k>/ of a draw (the writers honour a mutation record)."""
    from generators.bundle import write_bundle
    from generators.devset import datasheet_answers, ticket_options

    os.makedirs(d)
    with open(os.path.join(d, "task.pkl"), "wb") as fh:
        pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
    faults = [dict(name=f.name, target=f.target, magnitude=f.magnitude, mode=f.mode, sign=f.sign, t_start=f.t_start,
                   beta=f.beta) for f in task.faults]
    with open(os.path.join(d, "draw.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"status": "ok", "faults": faults}, fh, indent=1, default=float)
    with open(os.path.join(d, "datasheet.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(datasheet_answers(task), fh, indent=1, sort_keys=True, default=float)
    opts = ticket_options(task) if task.family == "F3" else None
    for k in ks:
        write_bundle(task, slot, slot.set, os.path.join(d, f"r{k}"), k, options=opts)


def accuracy_abs(spec, x):
    """A tag's stated accuracy in its own unit at readings x (None for an exact command)."""
    from opsim.sensors import KINDS

    k = KINDS[spec.kind]
    b = k["basis"]
    if b == "reading":
        return max(k["stated"] / 100.0 * float(np.mean(np.abs(x))), float(k.get("stated_abs", 0.0)) or 1e-12)
    if b == "span":
        return k["stated"] / 100.0 * spec.span_width
    if b == "new_reading":
        return k["stated"] / 100.0 * spec.i_new
    if b == "abs":
        return float(k["stated"])
    return None


def clip_fraction(spec, x):
    """The fraction of error-free export values at or beyond the tag's 4-20 mA span (the transmitter clips them)."""
    lo, hi = float(spec.span[0]), float(spec.span[1])
    x = np.asarray(x, float)
    return float(np.mean((x <= lo) | (x >= hi))) if x.size else 0.0


def effect_size(clean, mut):
    """{tag: RMS over the export intervals of (mutated - clean) error-free reading / stated accuracy, and the
    fraction of each twin's error-free export values at or beyond the span (``clipped_mut`` above
    ``clipped_clean``: the mutation drives the channel into the transmitter's clip, so the agent reads a saturated
    channel, not the whole shift)}. The study's common effect axis for physics operators is ``rms_over_accuracy``;
    a dose is only the input setting (M8's leaves differ by orders of magnitude in effect at one dose)."""
    from validation.realise import truth_exports

    a, b = truth_exports(clean)["true"], truth_exports(mut)["true"]
    specs = {s.tag: s for s in mut.sensors}
    out = {}
    for s in clean.sensors:
        if s.tag not in b or a[s.tag].shape != b[s.tag].shape:
            continue
        acc = accuracy_abs(s, a[s.tag])
        rms = float(np.sqrt(np.mean((b[s.tag] - a[s.tag]) ** 2)))
        cc, cm = clip_fraction(s, a[s.tag]), clip_fraction(specs.get(s.tag, s), b[s.tag])
        out[s.tag] = dict(rms=rms, accuracy=acc, rms_over_accuracy=None if not acc else rms / acc,
                          clipped_clean=cc, clipped_mut=cm, reaches_clip=bool(cm > cc))
    return out


def twin_diff(cdir, mdir, k):
    c, m = files_of(os.path.join(cdir, f"r{k}")), files_of(os.path.join(mdir, f"r{k}"))
    changed = sorted(f for f in set(c) | set(m) if f not in c or f not in m or sha(c[f]) != sha(m[f]))
    lines = {}
    for f in changed:
        if f == "data/historian.csv" or f not in c or f not in m:
            continue
        a = open(c[f], encoding="utf-8", errors="replace").read().splitlines()
        b = open(m[f], encoding="utf-8", errors="replace").read().splitlines()
        lines[f] = [ln for ln in difflib.unified_diff(a, b, lineterm="", n=0) if ln[:1] in "+-"
                    and not ln.startswith(("+++", "---"))][:200]
    return dict(files_changed=changed, only_clean=sorted(set(c) - set(m)), only_mut=sorted(set(m) - set(c)),
                lines_changed=lines)


def feasibility(task):
    """Notes that make a mutated draw infeasible for the study (recorded, not counted)."""
    out = []
    if task.archetype == "train" and task.plant.control == "valve_flow":
        x = np.asarray(task.sim.signals["x_valve"], float)
        q = np.asarray(task.sim.signals["Q1"], float)
        run = q > 1e-6
        frac = float(np.mean(x[run] >= 0.999)) if np.any(run) else 0.0
        if frac > 0:
            out.append(f"valve V-1 saturated open in {100 * frac:.2f} % of the running steps")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cell", action="append", required=True, help="F3/G-ind (repeatable)")
    ap.add_argument("--k", required=True, help="census slots: 0-9 or 0,3,5")
    ap.add_argument("--op", action="append", default=[], help="OP[:DOSE][:key=value] (repeatable)")
    ap.add_argument("--realisations", default="1")
    ap.add_argument("--no-twin", action="store_true", help="do not write the clean twin")
    ap.add_argument("--max-attempts", type=int, default=10)
    ap.add_argument("--m5-n-scan", type=int, default=40)
    a = ap.parse_args()
    check_out(a.out)

    from generators.cells import PUBLIC_SEED
    from generators.draws import Redraw, draw_task
    from generators.mutation import (
        MutationInfeasible,
        census_slot,
        last_not_applicable,
        normalise,
        parse_op,
        plan_m5,
        record,
    )
    from generators.scheduler import idle_priority
    from opsim.roots import ConvergenceError

    idle_priority()
    seed = PUBLIC_SEED
    stream = "census"
    parsed = [parse_op(t) for t in a.op]
    # an M5 without a target is neutral to draw_task, but here it asks for the planning pass (plan_m5)
    to_plan = [m for m in parsed if m.op == "M5" and m.opt("target") is None]
    ops = normalise([m for m in parsed if m not in to_plan]) + tuple(to_plan)
    if len({m.op for m in ops}) != len(ops):
        raise SystemExit("an operator is given twice")
    ks_real = [int(x) for x in a.realisations.split(",")]
    os.makedirs(a.out)
    with open(os.path.join(a.out, "run.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(dict(argv=sys.argv, ops=[dict(op=m.op, dose=m.dose, opts=dict(m.opts)) for m in ops],
                       code=os.path.dirname(os.path.dirname(os.path.abspath(sys.modules["generators"].__file__)))),
                  fh, indent=1, default=str)

    def log(rec):
        print(json.dumps(rec, default=str), flush=True)
        with open(os.path.join(a.out, "run.jsonl"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, default=str) + "\n")

    for cell_txt in a.cell:
        cell = tuple(cell_txt.split("/"))
        for k in parse_ks(a.k):
            slot = census_slot(cell, k)
            t0 = time.perf_counter()
            clean = att = None
            redraws = []
            for att_ in range(a.max_attempts):
                try:
                    clean = draw_task(slot, seed, stream, att_)
                    att = att_
                    break
                except Redraw as e:
                    redraws.append(str(e))
            if clean is None:
                log(dict(cell=cell_txt, k=k, status="no clean draw", redraws=redraws))
                continue
            t_clean = time.perf_counter() - t0
            base = os.path.join(a.out, f"{cell[0]}_{cell[1]}", f"k{k:04d}", f"a{att:03d}")
            cdir, mdir = os.path.join(base, "clean"), os.path.join(base, "mut")
            if not a.no_twin:
                write_draw(clean, slot, cdir, ks_real)
                write_sums(cdir)
            infeasible, muts, plan = {}, [], None
            t1 = time.perf_counter()
            for m in ops:
                if m.op == "M5" and m.opt("target") is None:
                    try:
                        m, plan = plan_m5(slot, seed, att, m.dose, side=m.opt("side", "centre"), fault=m.opt("fault"),
                                          key=m.opt("key"), task=clean, n_scan=a.m5_n_scan)
                    except MutationInfeasible as e:
                        infeasible["M5"] = str(e)
                        continue
                muts.append(m)
            t_plan = time.perf_counter() - t1
            t2 = time.perf_counter()
            mut = None
            if muts:
                try:
                    mut = draw_task(slot, seed, stream, att, mutation=tuple(muts))
                except (Redraw, MutationInfeasible, ConvergenceError) as e:
                    infeasible["draw"] = f"{type(e).__name__}: {e}"
            t_mut = time.perf_counter() - t2
            rec = record(mut) if mut is not None else None
            applied = {e["op"] for e in rec["ops"]} if rec else set()
            na = last_not_applicable() if mut is not None else {}
            na.update({m.op: "not applied on this draw" for m in muts if m.op not in applied and m.op not in na
                       and mut is not None})
            side = dict(record=rec, requested=[dict(op=m.op, dose=m.dose, opts=dict(m.opts)) for m in ops],
                        not_applicable=na, infeasible=infeasible, notes=feasibility(mut) if mut is not None else [],
                        m5_plan=plan, attempt=att, redraws_before=redraws)
            if mut is not None and rec is not None:
                if side["notes"]:
                    infeasible["feasibility"] = "; ".join(side["notes"])
                write_draw(mut, slot, mdir, ks_real)
                if not a.no_twin:
                    side["twin_diff"] = twin_diff(cdir, mdir, ks_real[0])
                    side["effect"] = effect_size(clean, mut)
            os.makedirs(mdir, exist_ok=True)
            with open(os.path.join(mdir, "mutation.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(side, fh, indent=1, default=str)
            write_sums(mdir)
            eff = side.get("effect") or {}
            top = max(((t, v["rms_over_accuracy"]) for t, v in eff.items() if v["rms_over_accuracy"] is not None),
                      key=lambda x: x[1], default=None)
            log(dict(cell=cell_txt, k=k, attempt=att, applied=sorted(applied), not_applicable=na,
                     infeasible=infeasible, files_changed=side.get("twin_diff", {}).get("files_changed"),
                     max_effect=top, clipped=sorted(t for t, v in eff.items() if v.get("reaches_clip")),
                     s_clean=round(t_clean, 2), s_plan=round(t_plan, 2), s_mut=round(t_mut, 2),
                     s_total=round(time.perf_counter() - t0, 2)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
