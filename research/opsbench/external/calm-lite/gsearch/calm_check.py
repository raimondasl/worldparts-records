"""CaLM Lite items -> the general witness search (PREREG amendment 1).

    python calm_check.py FILE.json --out OUT.jsonl [--limit N] [--seed S]

Reads a CaLM Lite JSON-lines file and, per item, parses the stated graph, the printed probabilities
(Background.data_info_math), the treatment and outcome (Reason Step 1) and the effect's definition (Reason Step 4:
the treatment values and the outcome value; never its numbers), runs gsearch.analyse, and writes one JSON line per
item. Items without a Step 4 state that there is no edge or path; their effect is zero in every model of the graph.
Every witness is re-checked with the frozen CLadder Model class (an independent code path: printed numbers from its
joint, do() from its own intervention, the mediation effects on an augmented graph)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CLADDER = os.path.normpath(os.path.join(HERE, "..", "..", "cladder"))
sys.path.insert(0, CLADDER)

import gsearch as G  # noqa: E402
from engine import Model  # noqa: E402  (frozen CLadder code, read only)

ASSIGN = r"[A-Z]=\d(?:,\s*[A-Z]=\d)*"
P_RE = re.compile(r"P\((%s)(?:\|(%s))?\)=([0-9.]+)" % (ASSIGN, ASSIGN))


def _assign(s):
    return {a.split("=")[0].strip(): int(a.split("=")[1]) for a in s.split(",")} if s else {}


def parse_graph(text):
    m = re.search(r"nodes (.*?), and \d+ edges? (.*?)\.?$", text.strip())
    if m:
        nodes = [n.strip() for n in m.group(1).split(",") if n.strip()]
        edges = re.findall(r"([A-Z])->([A-Z])", m.group(2))
    else:  # no edges
        m = re.search(r"nodes (.*?)(?:, and 0 edges?)?\.?$", text.strip())
        nodes = [n.strip() for n in re.split(r",|and", m.group(1)) if n.strip()]
        edges = []
    return G.Graph(nodes, [tuple(e) for e in edges])


def parse_printed(math):
    return [G.Printed(_assign(t), _assign(c), float(v), f"P({t}{'|' + c if c else ''})={v}")
            for t, c, v in P_RE.findall(math or "")]


def _symbolic(step4, name):
    """The symbolic definition: Step 4 up to the start of its expansion with every variable assigned."""
    body = step4.split(name + "=", 1)[1]
    m = re.search(r"=\s*\[?\s*P\(", body)
    return body[: m.start()] if m else body


def parse_query(x):
    """(kind, params, notes) for an item. kind: ATE, CDE, ETT, NDE, NIE; params feed the estimand builders."""
    t = x["Type"]
    reason = x["Reason"] if isinstance(x["Reason"], dict) else {}
    s1 = reason.get("Step 1", "")
    m = re.search(r"treatment \(([A-Z])\).*?outcome \(([A-Z])\)", s1)
    if not m:
        raise ValueError("no treatment/outcome in Step 1")
    X, Y = m.group(1), m.group(2)
    s4 = reason.get("Step 4", "")
    if not s4:
        return t, dict(x=X, y=Y, structural_zero=True), dict(step1=s1)
    if t == "ATE":
        mm = re.match(r"ATE=P\(([A-Z])=(\d)\|do\(([A-Z])=(\d)\)\)-P\(\1=\2\|do\(\3=(\d)\)\)", s4)
        y, yv, xx, a, b = mm.group(1), int(mm.group(2)), mm.group(3), int(mm.group(4)), int(mm.group(5))
        return t, dict(x=xx, y=y, yv=yv, a=a, b=b), {}
    if t == "CDE":
        mm = re.match(r"CDE=P\(([A-Z])=(\d)\|do\((%s)\)\)-P\(\1=\2\|do\((%s)\)\)" % (ASSIGN, ASSIGN), s4)
        return t, dict(x=X, y=mm.group(1), yv=int(mm.group(2)), do_a=_assign(mm.group(3)),
                       do_b=_assign(mm.group(4))), {}
    if t == "ETT":
        mm = re.match(r"ETT=E\[([A-Z])_\{([A-Z])=(\d)\}-\1_\{\2=(\d)\}\|\2=(\d)\]=P\(\1=(\d)\|", s4)
        return t, dict(x=mm.group(2), y=mm.group(1), yv=int(mm.group(6)), a=int(mm.group(3)), b=int(mm.group(4)),
                       c=int(mm.group(5))), {}
    sym = _symbolic(s4, t)
    ym = re.search(r"P\(([A-Z])=(\d)\|", sym)
    y, yv = ym.group(1), int(ym.group(2))
    vals = [int(v) for v in re.findall(r"\b%s=(\d)" % X, sym)]
    med_note = re.search(r"mediator set: (.*?)\.", reason.get("Step 2", ""))
    notes = dict(stated_mediators=med_note.group(1) if med_note else None, symbolic=sym)
    if t == "NDE":
        if len(vals) == 2:  # no mediator: P(y|x=a,..) - P(y|x=b,..)
            a, b = vals
            return t, dict(x=X, y=y, yv=yv, a=a, b=b, m=b), notes
        a, b, mv = vals[:3]
        return t, dict(x=X, y=y, yv=yv, a=a, b=b, m=mv), notes
    if t == "NIE":
        h, a, b = vals[:3]
        return t, dict(x=X, y=y, yv=yv, h=h, a=a, b=b), notes
    raise ValueError(f"unknown type {t}")


def estimand(g, kind, q):
    if q.get("structural_zero"):
        x, y = q["x"], q["y"]
        if kind == "CDE":  # every mediator held: no path is left without the edge
            med = {m: 0 for m in g.mediators(x, y)}
            return G.cde(g, y, 1, {x: 1, **med}, {x: 0, **med})
        if kind == "NIE":
            return G.nie(g, y, 1, x, 1, 0, 1)
        if kind == "NDE":
            return G.nde(g, y, 1, x, 1, 0, 0)
        if kind == "ETT":
            return G.ett(g, y, 1, x, 1, 0, 1)
        return G.ate(g, y, 1, x, 1, 0)
    if kind == "ATE":
        return G.ate(g, q["y"], q["yv"], q["x"], q["a"], q["b"])
    if kind == "CDE":
        return G.cde(g, q["y"], q["yv"], q["do_a"], q["do_b"])
    if kind == "ETT":
        return G.ett(g, q["y"], q["yv"], q["x"], q["a"], q["b"], q["c"])
    if kind == "NDE":
        return G.nde(g, q["y"], q["yv"], q["x"], q["a"], q["b"], q["m"])
    return G.nie(g, q["y"], q["yv"], q["x"], q["h"], q["a"], q["b"])


# ------------------------------------------------------------------- the independent check (frozen Model class)
def _model(g, theta):
    m = Model(list(g.order), dict(g.parents), {})
    m.cpt = {v: None for v in g.order}
    return m.with_flat(theta)


def _p(m, target, cond=None):
    cond = cond or {}
    den = m.prob(**cond)
    return m.prob(**{**cond, **target}) / den


def _nested_model(g, theta, x, xa, xb, y):
    """The model with x split in two sources: mediators read x = xb, every other child reads x = xa."""
    m = _model(g, theta)
    med = set(g.mediators(x, y))
    order = [f"{x}__a", f"{x}__b"] + [v for v in m.order if v != x]
    parents = {f"{x}__a": (), f"{x}__b": ()}
    cpt = {f"{x}__a": np.asarray(float(xa)).reshape(()), f"{x}__b": np.asarray(float(xb)).reshape(())}
    for v in m.order:
        if v == x:
            continue
        parents[v] = tuple((f"{x}__b" if v in med else f"{x}__a") if p == x else p for p in m.parents[v])
        cpt[v] = m.cpt[v]
    return Model(order, parents, cpt)


def independent_effect(g, theta, kind, q):
    m = _model(g, theta)
    if q.get("structural_zero"):
        return float(estimand(g, kind, q)(np.asarray(theta)))  # zero by structure; no second path needed
    y, yv = q["y"], q["yv"]
    if kind == "ATE":
        return _p(m.do(**{q["x"]: q["a"]}), {y: yv}) - _p(m.do(**{q["x"]: q["b"]}), {y: yv})
    if kind == "CDE":
        return _p(m.do(**q["do_a"]), {y: yv}) - _p(m.do(**q["do_b"]), {y: yv})
    if kind == "ETT":
        x = q["x"]

        def cf(a):
            pa = m.parents[x]
            if not pa:
                return _p(m.do(**{x: a}), {y: yv})
            md = m.do(**{x: a})
            tot = 0.0
            for z in np.ndindex(*(2,) * len(pa)):
                zd = dict(zip(pa, map(int, z)))
                tot += _p(md, {y: yv}, zd) * _p(m, zd, {x: q["c"]})
            return tot
        return cf(q["a"]) - cf(q["b"])
    x = q["x"]

    def nest(xa, xb):
        return _nested_model(g, theta, x, xa, xb, y).prob(**{y: yv})
    if kind == "NDE":
        return nest(q["a"], q["m"]) - nest(q["b"], q["m"])
    return nest(q["h"], q["a"]) - nest(q["h"], q["b"])


def make_verify(g, printed, kind, q):
    def verify(theta, slack):
        m = _model(g, theta)
        r = max((abs(_p(m, p.target, p.cond) - p.value) for p in printed), default=0.0)
        return r, independent_effect(g, theta, kind, q)
    return verify


# ------------------------------------------------------------------------------------------------------ run
def check_item(x, seed=0):
    rec = dict(index=x.get("index"), type=x["Type"], mode=x.get("Mode"), gt_answer=x.get("gt_answer"))
    t0 = time.process_time()
    try:
        g = parse_graph(x["Background"]["graph"])
        printed = parse_printed(x["Background"].get("data_info_math"))
        kind, q, notes = parse_query(x)
        rec.update(n_nodes=len(g.nodes), n_edges=len(g.edges), n_printed=len(printed), query=q, notes=notes,
                   mediators=g.mediators(q["x"], q["y"]))
        f = estimand(g, kind, q)
        res = G.analyse(g, f, printed, seed=seed, verify=make_verify(g, printed, kind, q))
        res.pop("witnesses", None) if res.get("status") not in ("C1", "C3") else None
        rec.update(res)
    except Exception as e:  # noqa: BLE001 - recorded and counted, never dropped
        rec.update(status="error", error=f"{type(e).__name__}: {e}"[:300])
    rec["cpu_s"] = time.process_time() - t0
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    n = 0
    with open(a.file, encoding="utf-8") as fh, open(a.out, "w", encoding="utf-8") as out:
        for line in fh:
            if not line.strip():
                continue
            x = json.loads(line)
            out.write(json.dumps(check_item(x, a.seed)) + "\n")
            out.flush()
            n += 1
            if a.limit and n >= a.limit:
                break
    print(f"{n} items -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
