"""Cited boxes for the documented-only study (addendum 9 items 3 and 4).

Computes, per draw, the narrow (intersection) and wide (hull) cited box of
every element that has an eligible source, and writes cited_boxes.json.

Eligibility was settled without code (CITED-ROWS note, stage 1). Only one
element has an eligible source besides S18: row 8, the leak exponent beta,
from L8. No row-6 element is eligible, so item 3's Colebrook-White
conversion is not needed and no opsim function is called. The script still
puts each draw's own opsim package on sys.path (and only that package), as
the brief requires, and records which package that is.

Run: python -B -P cited_boxes.py
"""

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DRAWS_DIR = os.path.join(HERE, "inputs", "draws")

# Draw -> opsim package of its source root (BRIEF.md).
OPSIM_VERSION = {
    "D1": "0bc65c2",
    "D3": "0bc65c2",
    "D3-H1": "0bc65c2",
    "k10022-clean": "d877b26",
    "k13064": "d877b26",
}

# Ranges each source gives an element after item 3's rule "as printed".
# Row 8: S18 as the frozen design reads it (item 4), and L8.
ROW8_SOURCES = [
    {
        "source": "S18",
        "range": [0.5, 2.79],
        "where": "design section 2.2 row 8 (frozen reading, 'typically')",
        "rule": "item 4: S18 as the design reads it counts as one source",
    },
    {
        "source": "L8",
        "range": [0.50, 2.50],
        "where": "manuscript p. 12 (range of the leak exponent, reported from field data)",
        "rule": "item 3 'as printed'; ranges by leak type taken as their hull",
    },
]

# The generator-tied lower edge of row 8 (item 4).
ROW8_G_LOWER_EDGE = 0.5

# In-scope rows with no eligible source: each element keeps its G box.
ROWS_KEEPING_G = {
    "3": "as-built shape terms s_h, f_l, s_l: no eligible source",
    "4": "installed head curve strictly falling: no eligible source",
    "6": "pipe roughness ratio, every pipe of every draw: no eligible source",
    "7": "minor-loss multiplier, every K: no eligible source",
    "10": "drift of AT-001 and AIT-201: no eligible source",
}


def opsim_path(version):
    return os.path.join(HERE, "inputs", "opsim-" + version)


def use_opsim(version):
    """Put exactly one opsim package on sys.path; return where it resolves."""
    for v in set(OPSIM_VERSION.values()):
        p = opsim_path(v)
        while p in sys.path:
            sys.path.remove(p)
    sys.path.insert(0, opsim_path(version))
    sys.path_importer_cache.clear()
    spec = importlib.util.find_spec("opsim")
    if spec is None or spec.origin is None:
        raise RuntimeError("opsim not found for version " + version)
    return os.path.relpath(spec.origin, HERE).replace(os.sep, "/")


def draw_has_leak_fault(draw):
    """Row 8 applies only where the task defines a leak fault (task.md)."""
    with open(os.path.join(DRAWS_DIR, draw, "task.md"), encoding="utf-8") as f:
        return any(line.startswith("| leak |") for line in f)


def hull(ranges):
    return [min(r[0] for r in ranges), max(r[1] for r in ranges)]


def intersection(ranges):
    lo = max(r[0] for r in ranges)
    hi = min(r[1] for r in ranges)
    return [lo, hi] if lo <= hi else None


def row8_boxes():
    ranges = [s["range"] for s in ROW8_SOURCES]
    narrow = intersection(ranges)
    wide = hull(ranges)
    if narrow is None:
        return {"status": "sources disagree", "narrow": "G", "wide": "G"}
    return {
        "status": "cited",
        "narrow": narrow,
        "wide": wide,
        "wide_lower_edge_is_G": wide[0] == ROW8_G_LOWER_EDGE,
        "narrow_lower_edge_is_G": narrow[0] == ROW8_G_LOWER_EDGE,
        "sources": ROW8_SOURCES,
    }


def main():
    out = {"draws": {}, "rows_keeping_G": ROWS_KEEPING_G}
    for draw in sorted(OPSIM_VERSION):
        version = OPSIM_VERSION[draw]
        entry = {
            "opsim_version": version,
            "opsim_resolved": use_opsim(version),
            "elements": {},
        }
        if draw_has_leak_fault(draw):
            entry["elements"]["row8.beta"] = row8_boxes()
        else:
            entry["elements"]["row8.beta"] = {"status": "no leak fault in task.md"}
        out["draws"][draw] = entry

    with open(os.path.join(HERE, "cited_boxes.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    for draw, entry in out["draws"].items():
        b = entry["elements"]["row8.beta"]
        print(draw, entry["opsim_resolved"], "row8.beta narrow", b.get("narrow"),
              "wide", b.get("wide"))


if __name__ == "__main__":
    main()
