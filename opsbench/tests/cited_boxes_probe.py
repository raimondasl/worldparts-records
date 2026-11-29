"""Helper of tests/test_cited_labeller.py, run there in a subprocess per source root; pytest does not collect it.

It builds the boxes of the documented setting on real draws, under the frozen labeller (package e42b29f80a85) and under
the cited labeller (research/cited/labeller.py), for addendum 9 item 6's first and third tests (addendum 14 sets the
third's coverage). It builds boxes only: no simulation, membership test, projection, search, recheck or certificate
runs, under any option. Each draw's pickle is opened read-only, unpickled once and stripped by each labeller's own
strip_record. Both labellers are compiled and run in memory, so nothing is written beside them.

    python -B -P tests/cited_boxes_probe.py <frozen labeller.py> <its sha256> <cited labeller.py> <draws.json>

PYTHONPATH must be the draws' source root. draws.json: [{"name": ..., "pickle": ..., "sha256": ...}]. The last line
of stdout is one JSON object: {"opsim": <file>, "frozen": {draw: {option: {reading: boxes}}}, "cited": ...}. The
options are A(a), exact and widest for both labellers, and cited_narrow and cited_wide for the cited one. The readings
are the stage runs' and the rechecks': 0.05 Hz with the slip at print, 0.5 Hz at print, and 0.5 Hz with IEC slip.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pickle
import sys
import types

READINGS = ((0.05, "print"), (0.5, "print"), (0.5, "iec"))
FROZEN_OPTIONS = (None, "exact", "widest")
CITED_OPTIONS = ("cited_narrow", "cited_wide")


def load(path, name, want_sha=None):
    """A labeller compiled from its bytes and run in memory, with __file__ at its own path (its HERE, so it reads
    the rule files beside it); no bytecode is written."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if want_sha is not None and hashlib.sha256(raw).hexdigest() != want_sha:
        raise SystemExit(f"{path}: sha256 is not {want_sha}")
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader=None))
    mod.__file__ = path
    sys.modules[name] = mod
    exec(compile(raw, path, "exec"), mod.__dict__)
    return mod


def reading_key(band, slip):
    return f"{band:g}/{slip}"


def boxes(M, st, b, fam_doc):
    """Every box a run of this setting builds on this draw: each hidden leaf as leaf_box returns it (every pipe and
    every K, the main-pipe cap included), each pump's as-built box (small-pump widening included), each motor's slip
    box, each sensor's drift bounds and bias half-width (Metric's own methods on a stand-in holding only the setting),
    and the setting's band, row 4 and 2B reading."""
    from opsim.sensors import KINDS

    s = M.Setting("documented", fam_doc)
    arch = "f4" if st.family == "F4" else "f3"
    stub = types.SimpleNamespace(setting=s)
    drift, bias = {}, {}
    for sp in st.sensors:
        info = dict(k=KINDS[sp.kind], spec=sp)
        bias[sp.tag] = float(M.Metric.bias_halfwidth(stub, info))
        real = st.sensor_reals.get(sp.tag)
        if real is not None:
            db = M.Metric.drift_bounds(stub, info, real)
            drift[sp.tag] = None if db is None else [float(v) for v in db]
    return dict(
        setting=fam_doc["settings"]["documented"], documented=fam_doc["documented"],
        leak_beta=[float(v) for v in s.s["leak_beta"]],
        leaves={M._path_str(p): [float(v) for v in M.leaf_box(s, kind, arch, p)] for p, kind, _ in b.leaf_list},
        asbuilt={u: {k: [float(x) for x in v] for k, v in M.asbuilt_box(s, M._get(st.plant, p).pump).items()}
                 for u, p in b.units.items()},
        slip={u: [float(v) for v in M.slip_box(s, b.motor(u))] for u in b.units},
        drift=drift, bias=bias, dol_band=s.s["dol_frequency_half_width_hz"],
        monotone_required=s.s.get("monotone_required", True), iso_bars=s.s.get("iso_bars", "either"))


def main(argv):
    frozen_path, frozen_sha, cited_path, draws_path = argv
    mods = dict(frozen=load(frozen_path, "labeller_frozen_probe", frozen_sha),
                cited=load(cited_path, "labeller_cited_probe"))
    with open(draws_path, encoding="utf-8") as fh:
        draws = json.load(fh)
    import opsim

    out = dict(opsim=opsim.__file__.replace("\\", "/"), frozen={}, cited={})
    for dr in draws:
        with open(dr["pickle"], "rb") as fh:
            raw = fh.read()
        if hashlib.sha256(raw).hexdigest() != dr["sha256"]:
            raise SystemExit(f"{dr['pickle']}: sha256 differs from the list")
        task = pickle.loads(raw)
        for key, M in mods.items():
            st = M.strip_record(task)
            b = M.Builder(st)
            fam, doc = M.load_families(), M.load_documented()
            dsha = M.sha256_file(M.DOCUMENTED_PATH)
            per = out[key].setdefault(dr["name"], {})
            for opt in FROZEN_OPTIONS + (CITED_OPTIONS if key == "cited" else ()):
                for band, slip in READINGS:
                    ov = dict(dol_band=band, slip=slip)
                    if opt is not None:
                        ov["open_rows"] = opt
                    f = M.documented_fam(fam, doc, ov, dsha)
                    per.setdefault(opt or "A(a)", {})[reading_key(band, slip)] = boxes(M, st, b, f)
        del task
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
