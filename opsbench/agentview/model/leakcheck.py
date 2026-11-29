"""Leak check (AVMIN.md section 11): plant.inp against the documents. A diagnostic only; it never changes the
decision (validity is judged on the intended information). The only importer of ``agentview.parse.inp``."""

from __future__ import annotations

import re

import numpy as np

from ..parse.files import BundleFiles
from ..parse.inp import parse_inp

C_KV = 1.0e5 / (1000.0 * 9.80665)
G = 9.80665


def _sig(s):
    m = re.fullmatch(r"-?(\d+)\.?(\d*)", s.strip())
    if not m:
        return 0
    digits = (m.group(1).lstrip("0") + m.group(2)) if m.group(1).strip("0") else m.group(2).lstrip("0")
    return len(digits)


def leakcheck(folder, b):
    files = BundleFiles(folder)
    if not files.exists("plant.inp"):
        return dict(status="absent", flags=[])
    inp = parse_inp(files.read_text("plant.inp"))
    flags, notes = [], {}
    doc = b.doc
    res = {r[0]: float(r[1]) for r in inp.get("RESERVOIRS", []) if len(r) >= 2}
    ref = doc.ref
    if b.archetype == "train":
        for node, key in (("SRC", "z_src"), ("CW", "z_cw")):
            if node in res and key in ref and abs(res[node] - ref[key]) > 0.005 + 1e-9:
                flags.append("inp_levels_not_reference")
                notes[node] = dict(inp=res[node], reference=ref[key])
        valves = {r[0]: r for r in inp.get("VALVES", [])}
        if "V1" in valves:
            K = float(valves["V1"][5])
            d = float(valves["V1"][3]) / 1000.0
            A = 0.25 * np.pi * d * d
            kv = np.sqrt(C_KV * 3600.0 ** 2 * 2.0 * G * A * A / K) if K > 0 else np.inf
            from opsim.hydraulics import Valve

            v = Valve(kv_max=doc.valve.kv_max, rangeability=doc.valve.rangeability)
            x = float(v.position_for_kv(kv))
            x_doc = ref.get("u_valve", doc.valve.x_nom)
            notes["V1_position"] = dict(inp=x, documented=x_doc)
            if abs(x - x_doc) > 0.005:
                flags.append("inp_v1_not_reference")
        for name, row in valves.items():
            if any(_sig(f) > 9 for f in row[3:]):
                flags.append("inp_precision")
                notes.setdefault("precision", []).append(name)
    else:
        for node, key in (("SRC", "z_src"), ("RES", "z_res")):
            if node in res and key in ref and abs(res[node] - ref[key]) > 0.005 + 1e-9:
                flags.append("inp_levels_not_reference")
                notes[node] = dict(inp=res[node], reference=ref[key])
    pipes = {r[0]: r for r in inp.get("PIPES", [])}
    lens = sorted(float(r[3]) for r in pipes.values())
    doc_lens = sorted(p.length for p in b.pipes)
    if not all(any(abs(a - c) < 0.05 for c in doc_lens) for a in lens):
        flags.append("inp_pipes_differ")
    return dict(status="read", flags=sorted(set(flags)), notes=notes, sha256=files.sha256.get("plant.inp"))
