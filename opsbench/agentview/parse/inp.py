"""plant.inp (EPANET 2.2 text) as section -> rows of fields. Imported only by ``agentview.model.leakcheck`` (the
diagnostic leak check); the decision never reads plant.inp."""

from __future__ import annotations


def parse_inp(text: str) -> dict:
    out = {}
    cur = None
    for raw in text.splitlines():
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            cur = line[1:-1].upper()
            out.setdefault(cur, [])
            continue
        if cur is not None:
            out[cur].append(line.split())
    return out
