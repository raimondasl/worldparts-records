"""Cross-check of the general witness search against the frozen CLadder results (PREREG amendment 1).

    python cladder_crosscheck.py --out OUT.jsonl [--per-identified N] [--seed S] [--limit N]

On CLadder development items, under the exact reading with any-value support (the frozen code's 'box' support) and
CLadder's own estimand definitions and answer rule (the frozen engine, read only), the general search asks whether
both labels are reached by models that print the item's shown quantities exactly (at the released model's values,
the frozen code's 'released' mode). It covers the four pairs the frozen code analysed for C1 under the exact reading
(ETT confounding, NDE and NIE arrowhead, ATE IV: every item) and a sample of N items of every other ATE, ETT, NDE and
NIE pair (identified: the frozen code finds no C1 there by construction). Compare with dev-summary.json
c1_item_ids_by_reading['exact|generator']['box']."""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CLADDER = os.path.normpath(os.path.join(HERE, "..", "..", "cladder"))
sys.path.insert(0, CLADDER)

import gsearch as G  # noqa: E402
import comp  # noqa: E402  (frozen CLadder code, read only)
import data  # noqa: E402
import engine  # noqa: E402
import shown  # noqa: E402

ITEMS = "D:/worldparts-data/external/cladder-work/dev/items.jsonl"
NON_IDENTIFIED = {("ett", "confounding"), ("nde", "arrowhead"), ("nie", "arrowhead"), ("ate", "IV")}
TYPES = ("ate", "ett", "nde", "nie")


def graph_of(m):
    edges = [(p, v) for v in m.order for p in m.parents[v]]
    return G.Graph(list(m.order), edges, parent_order={v: tuple(m.parents[v]) for v in m.order})


def check(rec, idx, seed):
    qt, mid, pol = rec["query_type"], rec["per_model"][0]["model_id"], rec["polarity"]
    m = idx.model(mid)
    mm = idx.meta[mid]
    qs = shown.quantities(qt, mm["structure"])
    g = graph_of(m)
    printed = [G.Printed({q.var: 1}, dict(q.given), float(shown.value(m, q))) for q in qs if q.kind == "cond"]
    if len(printed) != len(qs):
        return dict(status="skipped: a shown quantity is not a conditional probability")

    def f(th):
        return float(comp.estimand(qt, m.with_flat(np.asarray(th)), "exact", "generator"))
    rng = np.random.default_rng(seed)
    th0 = m.flat()
    pts, best = G.feasible_points(g, printed, rng, n=G.N_FEAS)
    starts = [th0] + pts[: G.N_OPT - 1]
    lo, hi = G.effect_range(g, f, printed, starts, slack=0.0)
    if lo is None or hi is None:
        return dict(status="error: no feasible optimum", feas_residual=best)
    la, lb = engine.answer(qt, lo[0], pol), engine.answer(qt, hi[0], pol)
    return dict(status="C1" if la != lb else "none", range=[lo[0], hi[0]], labels=[la, lb],
                released=f(th0), released_label=engine.answer(qt, f(th0), pol))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-identified", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    idx = data.ModelIndex(data.load_meta())
    seen = collections.Counter()
    n = 0
    with open(ITEMS, encoding="utf-8") as fh, open(a.out, "w", encoding="utf-8") as out:
        for line in fh:
            r = json.loads(line)
            qt, gid = r.get("query_type"), r.get("graph_id")
            if qt not in TYPES or not r.get("per_model") or (r.get("mapping") or {}).get("status") != "unique":
                continue
            pair = (qt, gid)
            if pair not in NON_IDENTIFIED:
                if seen[pair] >= a.per_identified:
                    continue
            seen[pair] += 1
            t0 = time.process_time()
            try:
                res = check(r, idx, a.seed)
            except Exception as e:  # noqa: BLE001 - recorded, never dropped
                res = dict(status="error", error=f"{type(e).__name__}: {e}"[:300])
            res.update(item_id=r["item_id"], qt=qt, graph=gid, identified=pair not in NON_IDENTIFIED,
                       cpu_s=time.process_time() - t0)
            out.write(json.dumps(res) + "\n")
            out.flush()
            n += 1
            if a.limit and n >= a.limit:
                break
    print(f"{n} items -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
