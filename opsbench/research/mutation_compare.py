"""Master-against-branch identity check of the mutation hooks (MUTATIONS.md section 7.2).

Runs with whichever code the interpreter imports (the editable install of venv-master or venv-branch), so the same
script draws on both sides; it imports nothing of ``generators.mutation`` except for --neutral (branch only).

    draw   draw the sample and write, per draw, under <out>/<stream>/<label>/a<attempt>/: r<k>/ (bundle), task.pkl,
           draw.json, datasheet.json and SHA256SUMS; timing.jsonl at <out> (never compared)
    diff   compare two such folders file by file (every file but timing.jsonl); exit 1 on any difference

    # master (venv-master imports D:/worldparts-data/mutation/master-src-9ee0110), census index added at run time
    venv-master/Scripts/python.exe -P research/mutation_compare.py draw --out D:/worldparts-data/mutation/cmp/master \\
        --sample design --stream-index census=3
    venv-branch/Scripts/python.exe -P research/mutation_compare.py draw --out D:/worldparts-data/mutation/cmp/branch \\
        --sample design
    venv-branch/Scripts/python.exe -P research/mutation_compare.py draw --out .../cmp/branch-neutral \\
        --sample census --neutral all
    venv-branch/Scripts/python.exe -P research/mutation_compare.py diff .../cmp/master .../cmp/branch

Draw specs: ``dev:ops-f3-002:3`` (a dev slot by id, attempt 3), ``accept:F3/G-ind:5:0`` (``draws.accept_slot``),
``census:F3/G-ind:0:0`` (``template_slot``, which is ``mutation.census_slot`` re-stated here so master can run it).
Never the test stream. One process, idle priority, BLAS at one thread; --out under D:/worldparts-data/mutation.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

SCRATCH = "D:/worldparts-data/mutation"
CELLS = ("F1/G-ind", "F1/G-epa", "F2/G-ind", "F3/G-ind", "F3/G-epa", "F4/G-ind", "F4/G-epa")
DEV = ("dev:ops-f1-002:1", "dev:ops-f2-003:0", "dev:ops-f3-002:0", "dev:ops-f3-002:3", "dev:ops-f4-001:1")


def sample(name):
    census = [f"census:{c}:{k}:0" for c in CELLS for k in (0, 1, 2)]
    accept = [f"accept:{c}:{k}:0" for c in CELLS for k in (0, 1)]
    if name == "design":  # 40 draws: census k 0-2 (21), accept k 0-1 (14), five dev draws
        return census + accept + list(DEV)
    if name == "census":
        return census
    if name == "golden":  # tests/data/mutation_golden.json: census k 0 of every cell but F1/G-epa, two more
        return [f"census:{c}:0:0" for c in CELLS if c != "F1/G-epa"] + ["dev:ops-f3-002:3", "accept:F3/G-ind:5:0"]
    raise SystemExit(f"unknown sample {name}")


def template_slot(cell, k, set_name="census"):
    """The census slot of ``generators.mutation.census_slot``, from the constant templates only (no slot table,
    so not even the test stream's id shuffle runs)."""
    from generators.cells import COUNTS, F3_TEMPLATES, F4_TEMPLATES, GENERATOR_CLASSES, Slot

    cell = tuple(cell)
    fam, gen = cell
    n = COUNTS["test"][cell]
    j = k % n
    stratum = group = None
    extra = {}
    arch = "station"
    if fam == "F3":
        stratum, arch, group = F3_TEMPLATES[("test", gen)][j]
        if stratum == "ambiguous":
            classes = GENERATOR_CLASSES[gen]
            group = classes[(k // n) % len(classes)]
    elif fam == "F1":
        extra = {"deterioration": bool(k % 2 == 0)}
    elif fam == "F2":
        arch = "filtration"
        extra = {"fouling_real": bool(k % 2 == 0)}
    else:
        scen, power, cert, qs = F4_TEMPLATES[("test", gen)][j]
        extra = {"scenario": scen, "power": power, "certificate": cert, "quantities": qs}
    return Slot(set=set_name, task_id=f"ops-{fam.lower()}-c{k:04d}", family=fam, generator=gen, cell_slot=int(k),
                archetype=arch, stratum=stratum, group=group, extra=extra)


def neutral_mutations(which):
    from generators.mutation import OPS, Mutation

    ops = OPS if which == "all" else tuple(which.split(","))
    return tuple(Mutation(op, 0.0) for op in ops)  # M5 with no target is its neutral setting


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _norm(p):
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/").rstrip("/")


def draw(a):
    if not _norm(a.out).startswith(_norm(SCRATCH) + "/"):
        raise SystemExit(f"--out must be under {SCRATCH}")
    import generators
    import generators.cells as C

    for kv in a.stream_index:
        name, idx = kv.split("=")
        if name in C.STREAM and C.STREAM[name] != int(idx):
            raise SystemExit(f"stream {name} already has index {C.STREAM[name]}")
        if int(idx) in C.STREAM.values() and name not in C.STREAM:
            raise SystemExit(f"index {idx} is taken")
        C.STREAM[name] = int(idx)
    from generators.bundle import write_bundle
    from generators.devset import datasheet_answers, ticket_options
    from generators.draws import Redraw, accept_slot, draw_task
    from generators.scheduler import idle_priority

    idle_priority()
    print("code:", os.path.dirname(generators.__file__), flush=True)
    specs = list(a.draw or []) + (sample(a.sample) if a.sample else [])
    if any(s.split(":")[0] == "test" for s in specs):
        raise SystemExit("never the test stream")
    muts = neutral_mutations(a.neutral) if a.neutral else None
    seed = C.PUBLIC_SEED
    ks = [int(x) for x in a.realisations.split(",")]
    os.makedirs(a.out, exist_ok=True)
    for spec in specs:
        parts = spec.split(":")
        stream = parts[0]
        if stream == "dev":
            task_id, attempt = parts[1], int(parts[2])
            slot = next(s for s in C.slot_table("dev", seed) if s.task_id == task_id)
            label = task_id
        else:
            cell, k, attempt = tuple(parts[1].split("/")), int(parts[2]), int(parts[3])
            slot = accept_slot(cell, k) if stream == "accept" else template_slot(cell, k, stream)
            label = f"{cell[0]}_{cell[1]}_k{k:03d}"
        d = os.path.join(a.out, stream, label, f"a{attempt:03d}")
        if os.path.exists(d):
            raise SystemExit(f"{d} exists: nothing is overwritten")
        os.makedirs(d)
        t0 = time.perf_counter()
        try:
            task = draw_task(slot, seed, stream, attempt) if muts is None else draw_task(slot, seed, stream, attempt,
                                                                                         mutation=muts)
        except Redraw as e:
            with open(os.path.join(d, "draw.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump({"status": "redraw", "detail": str(e)}, fh, indent=1)
            _timing(a.out, dict(draw=spec, status="redraw", s_draw=round(time.perf_counter() - t0, 2)))
            continue
        if muts is not None and "mutation" in task.info:
            raise SystemExit(f"{spec}: a neutral mutation left a record")
        t1 = time.perf_counter()
        with open(os.path.join(d, "task.pkl"), "wb") as fh:
            pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
        faults = [dict(name=f.name, target=f.target, magnitude=f.magnitude, mode=f.mode, sign=f.sign,
                       t_start=f.t_start, beta=f.beta) for f in task.faults]
        with open(os.path.join(d, "draw.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"status": "ok", "faults": faults}, fh, indent=1, default=float)
        with open(os.path.join(d, "datasheet.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(datasheet_answers(task), fh, indent=1, sort_keys=True, default=float)
        opts = ticket_options(task) if task.family == "F3" else None
        for k in ks:
            write_bundle(task, slot, slot.set, os.path.join(d, f"r{k}"), k, options=opts)
        lines = []
        for root, _, names in os.walk(d):
            for n in names:
                pth = os.path.join(root, n)
                lines.append(f"{sha(pth)}  {os.path.relpath(pth, d).replace(os.sep, '/')}")
        with open(os.path.join(d, "SHA256SUMS"), "w", encoding="ascii", newline="\n") as fh:
            fh.write("\n".join(sorted(lines, key=lambda s: s[66:])) + "\n")
        _timing(a.out, dict(draw=spec, status="ok", family=task.family, archetype=task.archetype,
                            s_draw=round(t1 - t0, 2), s_write=round(time.perf_counter() - t1, 2)))
    return 0


def _timing(out, rec):
    print(rec, flush=True)
    with open(os.path.join(out, "timing.jsonl"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec) + "\n")


def _files(d):
    out = {}
    for root, _, names in os.walk(d):
        for n in names:
            p = os.path.join(root, n)
            rel = os.path.relpath(p, d).replace(os.sep, "/")
            if rel != "timing.jsonl":
                out[rel] = p
    return out


def diff(a):
    left, right = _files(a.left), _files(a.right)
    common = sorted(set(left) & set(right))
    if a.common_only:
        only = []
    else:
        only = sorted(set(left) ^ set(right))
    bad = [rel for rel in common if sha(left[rel]) != sha(right[rel])]
    for rel in only:
        print(f"only in {'left' if rel in left else 'right'}: {rel}")
    for rel in bad:
        print(f"differs: {rel}")
    draws = len({os.path.dirname(r) for r in common if r.endswith("draw.json")})
    print(f"{len(common)} files compared ({draws} draws), {len(bad)} differ, {len(only)} on one side only")
    return 1 if bad or only else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draw")
    d.add_argument("--out", required=True)
    d.add_argument("--draw", action="append")
    d.add_argument("--sample", choices=("design", "census", "golden"))
    d.add_argument("--realisations", default="1,2")
    d.add_argument("--stream-index", action="append", default=[], help="NAME=INDEX added to cells.STREAM (master)")
    d.add_argument("--neutral", default=None, help="'all' or OP,OP: draw with those operators at their neutral setting")
    c = sub.add_parser("diff")
    c.add_argument("left")
    c.add_argument("right")
    c.add_argument("--common-only", action="store_true", help="compare the files both sides have (a subset run)")
    a = ap.parse_args()
    return draw(a) if a.cmd == "draw" else diff(a)


if __name__ == "__main__":
    sys.exit(main())
