"""AV-min (agentview) tests: import lint (static and run time), identifier lint, bundle-only reads in an empty
temp folder, parsers on a real bundle, synthetic decision cases, and the harness's seed-block refusal.

The slow tests run AV-min end to end (a few minutes each, one process): pytest -m slow tests/test_avmin.py
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "agentview")


def _world_dir():
    """The folder that holds opsbench-bundles: the checkout's parent, or further up for a worktree under _work."""
    d = os.path.dirname(ROOT)
    while not os.path.isdir(os.path.join(d, "opsbench-bundles")) and os.path.dirname(d) != d:
        d = os.path.dirname(d)
    return d if os.path.isdir(os.path.join(d, "opsbench-bundles")) else os.path.dirname(ROOT)


WORLD = _world_dir()
DEV = os.path.join(WORLD, "opsbench-bundles", "dev")
SCRATCH = "D:/worldparts-data/avmin/tmp"
FORBIDDEN_TOP = ("generators", "validation", "research")
THIRD_PARTY = ("numpy", "scipy", "pandas", "wntr")
# opsim modules and the names AV-min may take from them (AVMIN.md sections 1 and 13)
OPSIM_ALLOW = {
    "opsim.train": {"TrainCondition", "TrainDrivers", "TreatmentTrain", "simulate_train"},
    "opsim.station": {"StationCondition", "StationDrivers", "PumpStation", "simulate_station"},
    "opsim.pump": {"AsBuilt", "Catalogue", "Drive", "Motor", "PumpModel", "fit_catalogue", "passes_iso9906",
                   "is_monotone", "wear_deficit_pp"},
    "opsim.pumpunit": {"PumpUnit", "UnitCondition"},
    "opsim.hydraulics": {"Pipe", "Valve", "positioner_play", "leak_flow"},
    "opsim.treatment": {"MediaFilter", "UVReactor", "sleeve_factor"},
    "opsim.water": {"G", "viscosity", "density", "water_state"},
    "opsim.faults": {"clean_bed_ratio", "clog_factor"},
}
# opsim internals that one AV-min file may take on top of OPSIM_ALLOW: agentview/model/stationbatch.py, the stacked
# station solve of speed-up A (AVMIN.md section 17f), re-runs simulate_station's own steps on stacked cases, so it
# needs the station's private set-up and assembly, the root solver and the pump-curve constants. It lives in agentview/
# rather than opsim/ so that opsim/, generators/ and validation/ stay byte-identical (the benchmark's content hash and
# the labeller's source pins cover every .py file there). No other AV-min file may take these names.
OPSIM_ALLOW_FILE = {
    "agentview/model/stationbatch.py": {
        "opsim.core": {"Ctx", "bcast"},
        "opsim.roots": {"ConvergenceError", "rtsafe"},
        "opsim.station": {"CLOSED_SCALE", "COARSE_MIN", "_assemble", "_main_ctx"},
        "opsim.hydraulics": {"friction_factor", "minor_loss"},
        "opsim.pump": {"AIR_K_H", "AIR_K_P", "CAV_DROP", "CAV_ONSET", "KAPPA_E", "REV_C_H", "REV_C_P", "REV_C_Q"},
        "opsim.water": {"atmospheric_pressure"},
    },
}
FORBIDDEN_IDENTIFIERS = ("VOCABULARY", "ASBUILT_PRIOR", "ROUGH_PRIOR", "U_MINOR", "KINDS", "stratum", "task.pkl",
                         "truth", "checkpoints")
PY = sys.executable


def py_files():
    for root, _, files in os.walk(PKG):
        if "__pycache__" in root:
            continue
        for f in files:
            if f.endswith(".py"):
                yield os.path.join(root, f)


def module_name(path):
    rel = os.path.relpath(path, ROOT).replace("\\", "/")[:-3]
    return rel.replace("/", ".").replace(".__init__", "")


def resolve(path, node):
    mod = module_name(path)
    pkg = mod if path.endswith("__init__.py") else mod.rsplit(".", 1)[0]
    if node.level:
        base = pkg.split(".")
        base = base[: len(base) - (node.level - 1)]
        return ".".join(base + ([node.module] if node.module else []))
    return node.module


# ---------------------------------------------------------------------------------------------------- lint


def test_static_import_lint():
    stdlib = set(sys.stdlib_module_names)
    bad = []
    inp_importers = []
    for p in py_files():
        tree = ast.parse(open(p, encoding="utf-8").read(), p)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    top = a.name.split(".")[0]
                    if top in FORBIDDEN_TOP or (top not in stdlib and top not in THIRD_PARTY and top != "agentview"):
                        if not (top == "opsim" and a.name in OPSIM_ALLOW):
                            bad.append((p, a.name))
                        elif top == "opsim":
                            bad.append((p, f"import {a.name} (use from-imports of allow-listed names)"))
            elif isinstance(node, ast.ImportFrom):
                m = resolve(p, node)
                top = m.split(".")[0]
                if top in FORBIDDEN_TOP:
                    bad.append((p, m))
                elif top == "opsim":
                    allowed = OPSIM_ALLOW.get(m)
                    extra = OPSIM_ALLOW_FILE.get(os.path.relpath(p, ROOT).replace("\\", "/"), {}).get(m)
                    if extra is not None:
                        allowed = (allowed or set()) | extra
                    names = {a.name for a in node.names}
                    if allowed is None or not names <= allowed:
                        bad.append((p, f"from {m} import {sorted(names - (allowed or set()))}"))
                elif top not in stdlib and top not in THIRD_PARTY and top != "agentview":
                    bad.append((p, m))
                if m == "agentview.parse.inp":
                    inp_importers.append(module_name(p))
            elif isinstance(node, ast.Call):
                f = node.func
                name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
                if name in ("__import__", "import_module"):
                    bad.append((p, f"dynamic import {name}"))
    assert not bad, bad
    assert inp_importers == ["agentview.model.leakcheck"], inp_importers


def test_identifier_lint():
    hits = []
    for p in py_files():
        src = open(p, encoding="utf-8").read()
        for ident in FORBIDDEN_IDENTIFIERS:
            for i, line in enumerate(src.splitlines(), 1):
                if ident in line:
                    hits.append((os.path.relpath(p, ROOT), i, ident, line.strip()[:80]))
    # allowed: the one place that refuses to open task.json / task.pkl (parse/files.py NEVER_OPEN)
    hits = [h for h in hits if not (h[0].replace("\\", "/") == "agentview/parse/files.py" and h[2] == "task.pkl")]
    assert not hits, hits
    js = {os.path.relpath(p, ROOT).replace("\\", "/") for p in py_files()
          if "task.json" in open(p, encoding="utf-8").read()}
    # task.json is named only where AV-min refuses to open it (and in a docstring that says so)
    assert js <= {"agentview/parse/files.py", "agentview/parse/bundle.py"}, js


def test_allow_listed_opsim_pulls_no_generator_side_modules():
    code = ("import sys\nimport opsim.train, opsim.station, opsim.pump, opsim.pumpunit, opsim.hydraulics, "
            "opsim.treatment, opsim.water, opsim.faults\n"
            "print('\\n'.join(sorted(sys.modules)))")
    out = subprocess.run([PY, "-P", "-c", code], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True,
                         text=True, check=True).stdout.split()
    assert not [m for m in out if m.split(".")[0] in FORBIDDEN_TOP]


def test_avmin_loads_no_opsim_module_beyond_the_simulator_package():
    """AV-min's own code lives in agentview/ only. The benchmark's content hash (validation.seqval) and the labeller's
    source pins cover every .py file under opsim/, generators/ and validation/, so a module added under opsim/ for
    AV-min changes how the generator side treats its checkpoints and makes the labeller refuse the source root (review
    of build 3: opsim/batch.py). So every opsim module AV-min loads, importing every agentview module, is one that
    ``import opsim`` loads itself."""
    code = ("import importlib, json, pkgutil, sys\nimport opsim\nimport agentview\n"
            "base = sorted(m for m in sys.modules if m.startswith('opsim'))\n"
            "for m in pkgutil.walk_packages(agentview.__path__, 'agentview.'):\n"
            "    importlib.import_module(m.name)\n"
            "print(json.dumps([base, sorted(m for m in sys.modules if m.startswith('opsim'))]))")
    out = subprocess.run([PY, "-P", "-c", code], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True,
                         text=True, check=True).stdout
    base, after = json.loads(out.strip().splitlines()[-1])
    assert "opsim.station" in base and sorted(set(after) - set(base)) == []


def test_stationbatch_alone_takes_its_stated_opsim_internals():
    """agentview/model/stationbatch.py (speed-up A) may take the opsim internals of OPSIM_ALLOW_FILE on top of
    OPSIM_ALLOW, and no other AV-min file may (test_static_import_lint). The stated set is exactly what it uses, so a
    new internal needs a deliberate change here. Its identifiers are checked by test_identifier_lint like every other
    AV-min file's."""
    rel = "agentview/model/stationbatch.py"
    assert set(OPSIM_ALLOW_FILE) == {rel}
    p = os.path.join(ROOT, *rel.split("/"))
    assert p in set(py_files())
    used = {}
    for node in ast.walk(ast.parse(open(p, encoding="utf-8").read(), p)):
        if isinstance(node, ast.ImportFrom) and resolve(p, node).split(".")[0] == "opsim":
            used.setdefault(resolve(p, node), set()).update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            assert not [a.name for a in node.names if a.name.split(".")[0] == "opsim"]
    extra = {m: n - OPSIM_ALLOW.get(m, set()) for m, n in used.items()}
    assert {m: n for m, n in extra.items() if n} == OPSIM_ALLOW_FILE[rel]


def test_agentview_hash_covers_the_stacked_station_solve(monkeypatch, tmp_path):
    """decision.json's agentview_hash (and the harness's dirty check of agentview/) must cover the code of speed-up A,
    which decides every station Jacobian when the switch is on (review of build 3: under opsim/ it was outside both)."""
    import agentview.decide.pipeline as pl

    cp = tmp_path / "agentview"
    shutil.copytree(PKG, cp, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.setattr(pl, "HERE", str(cp))
    h0 = pl.agentview_hash()
    f = cp / "model" / "stationbatch.py"
    f.write_bytes(f.read_bytes() + b"\n# an edit\n")
    assert pl.agentview_hash() != h0


# ------------------------------------------------------------------------------------------------- parsers


def test_parsers_on_dev_bundle():
    from agentview.parse.bundle import read_bundle

    b = read_bundle(os.path.join(DEV, "ops-f3-002", "r1"))
    assert b.archetype == "train" and b.doc.control == "fixed" and b.doc.meter == "up"
    assert b.ticket.pairs_allowed and not b.ticket.parsimony
    assert "check_valve_passing" in b.ticket.excluded and "pump_running_slow" in b.ticket.excluded
    assert set(b.ticket.allowed) >= {"worn_pump", "throttled_valve", "uv_lamp_degraded", "flow_sensor_fault"}
    assert b.hist.t.size == 2880 and abs(b.ticket.days - 2.0) < 1e-9
    assert len(b.hist.tags) == 12 and b.hist.duplicates == 0
    assert b.doc.ref["u_valve"] == pytest.approx(0.7) and b.doc.ref["z_src"] == pytest.approx(4.13)
    assert [e.kind for e in b.events][:2] == ["backwash end", "state at record start"]
    assert b.instrument("PT-101").z_mount == pytest.approx(-0.76)
    assert b.instrument("AIT-201").acc_basis == "new_reading" and b.instrument("AIT-201").i_new == pytest.approx(195.1)
    assert "task.json" not in b.files.sha256 and "plant.inp" not in b.files.sha256


def test_parsers_station_and_scope():
    from agentview.errors import OutOfScope
    from agentview.parse.bundle import read_bundle

    b = read_bundle(os.path.join(DEV, "ops-f3-003", "r1"))
    assert b.archetype == "station" and b.doc.held == {"src": 4.6} and b.doc.duty == ("P1",)
    assert b.pump_sets[0].drive == "VFD" and b.instrument("SC-510").acc_basis == "exact"
    with pytest.raises(OutOfScope):
        read_bundle(os.path.join(DEV, "ops-f3-006", "r1"))  # filtration
    with pytest.raises(OutOfScope):
        read_bundle(os.path.join(DEV, "ops-f4-001", "r1"))  # F4 keys


def test_unknown_event_is_not_representable(tmp_path):
    from agentview.errors import NotRepresentable
    from agentview.parse.bundle import read_bundle

    d = tmp_path / "b"
    shutil.copytree(os.path.join(DEV, "ops-f3-002", "r1"), d, ignore=shutil.ignore_patterns("task.json"))
    ev = (d / "events.csv").read_text(encoding="utf-8")
    (d / "events.csv").write_text(ev + "2025-07-15 13:00:00,drive frequency command,TP1 drive,48,Hz,operator\n",
                                  encoding="utf-8")
    with pytest.raises(NotRepresentable):
        read_bundle(str(d))


# ------------------------------------------------------------------- historian timestamps and daylight saving


def _historian_export(tz, start_utc, values, jitter, drop=()):
    """A historian.csv frame as plant.md documents the export: 1-minute values labelled with the interval start in
    local time (``tz``, daylight-saving changes included). As in the bundles, each label carries a few seconds of
    scan jitter and the rows are in label order (timestamp, then tag). ``drop``: (tag, minute) pairs left out."""
    import pandas as pd

    rows = []
    for tag, v in values.items():
        t = pd.Timestamp(start_utc).tz_convert("UTC") + pd.to_timedelta(np.arange(len(v)) * 60.0
                                                                        + np.asarray(jitter[tag]), unit="s")
        lab = t.tz_convert(tz).tz_localize(None).strftime("%Y-%m-%d %H:%M:%S")
        rows += [(lab[i], tag, float(v[i]), "Good") for i in range(len(v)) if (tag, i) not in drop]
    df = pd.DataFrame(rows, columns=["timestamp", "tag", "value", "quality"])
    return df.sort_values(["timestamp", "tag"], kind="stable").reset_index(drop=True)


def _expected_grid(values, drop=()):
    tags = sorted(values)
    n = len(values[tags[0]])
    g = np.full((n, len(tags)), np.nan)
    for j, tag in enumerate(tags):
        for i in range(n):
            if (tag, i) not in drop:
                g[i, j] = values[tag][i]
    return g


@pytest.mark.parametrize("tz, change_utc", [("America/Chicago", "2025-03-09 08:00"),
                                            ("Europe/Berlin", "2025-03-30 01:00")])
def test_historian_spring_forward_night(tz, change_utc):
    """Local clocks jump from 02:00 to 03:00. Readings of the first interval after the change can carry labels of
    01:59:55-01:59:59 local (k13014): rounding those to 02:00 first gives a local time that does not exist."""
    import pandas as pd

    from agentview.errors import NotRepresentable
    from agentview.parse.historian import parse_historian

    start = pd.Timestamp(change_utc, tz="UTC") - pd.Timedelta(hours=2)
    n, c = 240, 120  # c: the first interval after the change
    vals = {"FT-101": 130.0 + 0.01 * np.arange(n), "LT-001": 4.5 + 0.001 * np.arange(n),
            "PT-101": 0.5 + 0.0001 * np.arange(n)}
    rng = np.random.default_rng(7)
    jit = {t: rng.integers(-5, 6, n) for t in vals}
    jit["FT-101"][c], jit["LT-001"][c], jit["PT-101"][c] = -5, -1, -3
    df = _historian_export(tz, start, vals, jit)
    day = start.tz_convert(tz).strftime("%Y-%m-%d")
    assert {f"{day} 01:59:55", f"{day} 01:59:59", f"{day} 01:59:57"} <= set(df["timestamp"])
    assert not df["timestamp"].str.startswith(f"{day} 02:").any()  # the record jumps from 01:59:59 to 03:00:00

    h = parse_historian(df, tz)
    assert h.t0_utc == start
    assert h.values.shape == (n, 3) and h.duplicates == 0 and not h.fold_rows.any()
    np.testing.assert_array_equal(h.values, _expected_grid(vals))

    # a label inside the gap itself does not exist in that zone
    bad = pd.concat([df, pd.DataFrame([[f"{day} 02:30:00", "FT-101", 1.0, "Good"]], columns=df.columns)],
                    ignore_index=True)
    with pytest.raises(NotRepresentable):
        parse_historian(bad, tz)


@pytest.mark.parametrize("tz, change_utc", [("America/Chicago", "2025-11-02 07:00"),
                                            ("Europe/Vilnius", "2025-10-26 01:00")])
def test_historian_fall_back_night(tz, change_utc):
    """Local clocks fall back by an hour, so one local hour is labelled twice. The export is in label order, so the
    two passes of that hour interleave in the file; each reading must still land on its own UTC minute, and every
    minute a repeated-hour reading could belong to is flagged in fold_rows."""
    import pandas as pd

    from agentview.parse.historian import parse_historian

    start = pd.Timestamp(change_utc, tz="UTC") - pd.Timedelta(hours=3)
    n, c = 360, 180  # c: the first interval of the second pass; the first pass is [c - 60, c)
    vals = {"LT-001": 2.0 + 0.01 * np.arange(n), "FT-101": 300.0 - 0.2 * np.arange(n), "SC-510": np.full(n, 50.0)}
    rng = np.random.default_rng(11)
    jit = {t: rng.integers(-5, 6, n) for t in vals}
    lt, ft = jit["LT-001"], jit["FT-101"]
    lt[c - 60], ft[c - 60] = 4, -3  # first minute of the first pass: a repeated label, and one just before the hour
    lt[c], ft[c] = -3, 2  # first interval of the second pass labelled in the first pass (hh:59:57) / second (hh:00:02)
    lt[c + 60], ft[c + 60] = -2, 1  # first interval after the hour: a repeated label (hh:59:58), and one after it
    lt[c - 50], lt[c + 10], ft[c - 50], ft[c + 10] = 1, 1, 1, 1  # the very same label in both passes
    lt[c - 40], lt[c + 20] = 4, -4  # the second pass's label sorts first in the file
    drop = {("LT-001", c + 30), ("FT-101", c - 20)}  # one pass of a minute missing
    df = _historian_export(tz, start, vals, jit, drop)

    h = parse_historian(df, tz)
    assert h.t0_utc == start
    assert h.values.shape == (n, 3) and h.duplicates == 0
    np.testing.assert_array_equal(h.values, _expected_grid(vals, drop))
    expect_fold = np.zeros(n, bool)
    expect_fold[c - 60: c + 61] = True
    np.testing.assert_array_equal(h.fold_rows, expect_fold)
    # the record length (task.md) changes nothing when the repeated hour lies inside the record
    h2 = parse_historian(df, tz, minutes=n)
    np.testing.assert_array_equal(h2.values, h.values)
    np.testing.assert_array_equal(h2.fold_rows, h.fold_rows)


@pytest.mark.parametrize("tz, change_utc", [("America/Chicago", "2025-11-02 07:00"),
                                            ("Europe/Berlin", "2025-10-26 01:00")])
@pytest.mark.parametrize("edge", ["ends with the first pass", "starts with the second pass"])
def test_historian_record_edge_inside_a_repeated_hour(tz, change_utc, edge):
    """Records start and end on whole UTC hours, so a record can end exactly where the first pass of a repeated hour
    ends, or start exactly where the second pass begins. The hour's labels then occur once per tag and belong to the
    one pass inside the record. The record's length (task.md, "the attached N days") bounds the passes. Without the
    bound the first case put readings past the record's end (the grid grew by 60 rows: R0 in read_bundle) and the
    second put them before its start."""
    import pandas as pd

    from agentview.errors import NotRepresentable
    from agentview.parse.historian import parse_historian

    change = pd.Timestamp(change_utc, tz="UTC")  # the first minute of the second pass
    n = 1440
    ends = edge.startswith("ends")
    start = change - pd.Timedelta(minutes=n) if ends else change
    rng = np.random.default_rng(5)
    t = np.arange(n)
    vals = {"FT-101": np.round(300.0 + 0.6 * rng.standard_normal(n), 2),
            "LT-001": np.round(3.0 + 0.002 * t + 0.002 * rng.standard_normal(n), 3),
            "PT-102": np.round(3.2 + 0.02 * np.sin(t / 40.0) + 0.004 * rng.standard_normal(n), 3)}
    jit = {k: rng.integers(-5, 6, n) for k in vals}
    drop = {("FT-101", n - 30 if ends else 30)}
    df = _historian_export(tz, start, vals, jit, drop)

    h = parse_historian(df, tz, minutes=n)
    assert h.t0_utc == start
    assert h.values.shape == (n, 3) and h.duplicates == 0
    np.testing.assert_array_equal(h.values, _expected_grid(vals, drop))
    if ends:  # the first pass, the last 60 minutes of the record, stays masked
        assert h.fold_rows[n - 60:].all() and not h.fold_rows[: n - 60].any()
    else:  # the second pass, the first 60 minutes (and a jittered label of the minute after)
        assert h.fold_rows[:60].all() and not h.fold_rows[61:].any()
    # without the record's length an edge inside a repeated hour cannot be placed: not representable
    with pytest.raises(NotRepresentable):
        parse_historian(df, tz)


def _brute_force_passes(groups, k0, k1, v, no1, no2, before, after):
    """The documented cost of every assignment, by enumeration: (minutes held twice or barred, sum of squared steps
    along each pass, from ``before`` into the first and from the last reading into ``after``)."""
    import itertools

    best = None
    for ch in itertools.product((0, 1), repeat=len(groups)):
        clash, s, l1, l2 = 0, 0.0, before, None
        for g, c in zip(groups, ch, strict=True):
            if g.size == 1:
                a, b = (g[0], None) if c == 0 else (None, g[0])
            else:
                a, b = (g[0], g[1]) if c == 0 else (g[1], g[0])
            if a is not None:
                clash += int(k0[a]) in no1
                s += 0.0 if l1 is None else (v[a] - l1) ** 2
                l1 = v[a]
            if b is not None:
                clash += int(k1[b]) in no2
                s += 0.0 if l2 is None else (v[b] - l2) ** 2
                l2 = v[b]
        last = l2 if l2 is not None else l1
        s += (after - last) ** 2 if (after is not None and last is not None) else 0.0
        if best is None or (clash, s) < best:
            best = (clash, s)
    return best


def test_historian_pass_assignment_is_the_exact_minimum():
    """The pass assignment must minimise the documented cost. A minute with one reading (the other pass dropped out)
    leaves the other pass's last value to the path taken, so a DP over the options of one minute alone can discard
    the cheapest assignment (review of build 2): here it returned 10 where 5 is reachable."""
    from agentview.parse.historian import _viterbi

    k0 = np.array([0, 0, 1, 2, 2])
    v = np.array([0.0, 1.0, 0.0, 0.0, 3.0])
    groups = [np.array([0, 1]), np.array([2]), np.array([3, 4])]
    cost, fold = _viterbi(groups, k0, k0 + 60, v, set(), set(), 0.0, 0.0)
    assert cost == (0, 5.0)
    assert fold.tolist() == [True, False, True, True, False]  # first pass 1, 3; second pass 0, 0, 0
    # random small cases against enumeration, with dropouts, barred minutes and missing anchors
    rng = np.random.default_rng(0)
    for _ in range(400):
        sizes = rng.integers(1, 3, int(rng.integers(1, 7)))
        k0 = np.repeat(np.arange(sizes.size), sizes)
        groups = [np.flatnonzero(k0 == m) for m in range(sizes.size)]
        v = rng.choice([0.0, 1.0, 2.5, 3.0], k0.size)
        no1 = {int(m) for m in range(sizes.size) if rng.random() < 0.15}
        no2 = {int(m) + 60 for m in range(sizes.size) if rng.random() < 0.15}
        before = None if rng.random() < 0.2 else float(rng.choice([0.0, 3.0]))
        after = None if rng.random() < 0.2 else float(rng.choice([0.0, 3.0]))
        cost, fold = _viterbi(groups, k0, k0 + 60, v, no1, no2, before, after)
        ref = _brute_force_passes(groups, k0, k0 + 60, v, no1, no2, before, after)
        assert cost[0] == ref[0] and cost[1] == pytest.approx(ref[1], abs=1e-12)
    # ties go to file order: with equal values the earlier row of each minute is the first pass
    v = np.full(5, 2.0)
    groups = [np.array([0, 1]), np.array([2]), np.array([3, 4])]
    _, fold = _viterbi(groups, np.array([0, 0, 1, 2, 2]), np.array([60, 60, 61, 62, 62]), v, set(), set(), 2.0, 2.0)
    assert fold.tolist() == [False, True, False, False, True]


@pytest.mark.parametrize("first_pass", [True, False])
def test_historian_pump_stop_inside_one_pass_stays_inside_the_masked_rows(first_pass):
    """A step that starts and ends inside one pass of the repeated hour (a pump stop, a drive or valve step) has no
    anchor in the values: before the hour, the first pass, the second pass and after the hour all read the running
    level, so the stop fits either pass about equally well and the parser may put it in the other one (review of
    build 2: a first-pass stop went to the right pass in 14 of 120 seeds). AV-min does not claim to place it. What it
    guarantees: every reading of the hour lands once on a minute of the masked fold rows, and every reading outside
    the hour is on its own minute."""
    import pandas as pd

    from agentview.parse.historian import parse_historian

    tz = "America/Chicago"
    start = pd.Timestamp("2025-11-02 00:00", tz="UTC")  # first pass 06:00-06:59 UTC, second 07:00-07:59
    n = 720
    a = 380 if first_pass else 440  # a 20-minute stop: 01:20-01:39 local in one pass
    t = np.arange(n)
    rng = np.random.default_rng(0)
    on = (t < a) | (t >= a + 20)
    vals = {"FT-101": np.round(np.where(on, 300.0 + 2.0 * np.sin(t / 50.0), 0.0) + 0.6 * rng.standard_normal(n), 2)}
    jit = {"FT-101": rng.integers(-5, 6, n)}
    df = _historian_export(tz, start, vals, jit)

    h = parse_historian(df, tz, minutes=n)
    assert h.t0_utc == start and h.values.shape == (n, 1) and h.duplicates == 0
    expect_fold = np.zeros(n, bool)
    expect_fold[360:481] = True
    np.testing.assert_array_equal(h.fold_rows, expect_fold)
    got, want = h.values[:, 0], vals["FT-101"]
    np.testing.assert_array_equal(got[~h.fold_rows], want[~h.fold_rows])
    # the 121 readings of the fold minutes (the two passes and the minute after) sit on 121 distinct fold minutes,
    # each once; which pass the stop lands in is not determined
    assert np.isfinite(got[h.fold_rows]).all()
    np.testing.assert_array_equal(np.sort(got[h.fold_rows]), np.sort(want[360:481]))


def test_events_record_starting_with_the_second_pass():
    """A record that starts where the second pass of a repeated hour begins: its 'state at record start' row carries
    a label of the repeated hour with no step back before it. It is at the record start, so it is in the second pass,
    and so are the later events of that hour. A pre-record 'backwash end' (the one event kind logged before the
    record starts) keeps the pass before the record start."""
    import pandas as pd

    from agentview.parse.historian import parse_events

    cols = ["timestamp", "event", "object", "value", "unit", "note"]
    df = pd.DataFrame([["2025-11-02 01:40:00", "backwash end", "F1", "", "", "pre-record"],
                       ["2025-11-02 01:00:00", "state at record start", "P1", "running", "", ""],
                       ["2025-11-02 01:30:00", "valve command", "V-1 control valve", "50", "% travel", "operator"],
                       ["2025-11-02 02:10:00", "pump stop", "P1", "", "", ""]], columns=cols)
    t0 = pd.Timestamp("2025-11-02 07:00", tz="UTC")  # 01:00 CST, the second pass
    ev = parse_events(df, "America/Chicago", t0)
    assert [e.t for e in ev] == [-20 * 60.0, 0.0, 30 * 60.0, 70 * 60.0]
    df2 = df.iloc[1:].reset_index(drop=True)  # no pre-record row
    assert [e.t for e in parse_events(df2, "America/Chicago", t0)] == [0.0, 30 * 60.0, 70 * 60.0]


def _shift_bundle(src, dst, end_utc):
    """A copy of bundle ``src`` whose clock labels (historian and events) are moved by whole hours so that the record
    ends at ``end_utc``; values, jitter seconds and the export's row order rules are kept."""
    import pandas as pd

    from agentview.parse.bundle import read_bundle

    b = read_bundle(src)
    tz = b.doc.tz
    end0 = b.hist.t0_utc + pd.Timedelta(minutes=b.hist.values.shape[0])
    shift = pd.Timestamp(end_utc, tz="UTC") - end0
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("task.json"))

    def move(lab):
        utc = pd.DatetimeIndex(pd.to_datetime(lab, format="%Y-%m-%d %H:%M:%S")).tz_localize(tz).tz_convert("UTC")
        return (utc + shift).tz_convert(tz).tz_localize(None).strftime("%Y-%m-%d %H:%M:%S")

    h = pd.read_csv(os.path.join(src, "data", "historian.csv"), dtype=str, keep_default_na=False)
    h["timestamp"] = move(h["timestamp"])
    h.sort_values(["timestamp", "tag"], kind="stable").to_csv(os.path.join(dst, "data", "historian.csv"), index=False)
    e = pd.read_csv(os.path.join(src, "events.csv"), dtype=str, keep_default_na=False)
    e["timestamp"] = move(e["timestamp"])
    e.to_csv(os.path.join(dst, "events.csv"), index=False)
    return b, shift


@pytest.mark.parametrize("end_utc, one_pass", [("2025-10-26 01:00", True), ("2025-10-26 02:00", False),
                                               ("2025-10-27 13:00", True), ("2025-10-27 14:00", True)])
def test_bundle_whose_record_edge_meets_a_repeated_hour(tmp_path, end_utc, one_pass):
    """dev ops-f3-003 (Europe/Vilnius, 1.5 days) moved so that its record ends where the first pass of the 2025-10-26
    repeated hour ends (01:00 UTC) or where the second ends (02:00), or starts where the second pass begins (01:00 UTC
    + 1.5 days = a 10-27 13:00 end) or at the minute after the hour (02:00 start, 14:00 end). Before the fix the 01:00
    end and the 01:00 and 02:00 starts were R0 ('record of 1.542 days'), and the 02:00 end put one reading past the
    record's end (2,161 rows). The bundle must read as the original: the same grid length, events and values outside
    the masked fold rows; inside them each reading once. Where one pass of the hour lies inside the record, its labels
    are not ambiguous given the record's extent, and the grid equals the original exactly. Where both do, flat noisy
    stretches of the two passes are interchangeable under continuity (module docstring), so readings may swap passes
    inside the masked rows."""
    src = os.path.join(DEV, "ops-f3-003", "r1")
    if not os.path.isdir(src):
        pytest.skip("dev bundles not present")
    from agentview.parse.bundle import read_bundle

    b0, shift = _shift_bundle(src, str(tmp_path / "b"), end_utc)
    b = read_bundle(str(tmp_path / "b"))
    assert b.hist.t0_utc == b0.hist.t0_utc + shift
    assert b.hist.tags == b0.hist.tags and b.hist.duplicates == 0
    assert b.hist.values.shape == b0.hist.values.shape
    assert [(e.t, e.kind, e.obj, e.value) for e in b.events] == [(e.t, e.kind, e.obj, e.value) for e in b0.events]
    f = b.hist.fold_rows
    assert 0 < int(f.sum()) <= 121
    np.testing.assert_array_equal(b.hist.values[~f], b0.hist.values[~f])
    for j in range(len(b.hist.tags)):
        got, want = b.hist.values[f, j], b0.hist.values[f, j]
        np.testing.assert_array_equal(np.sort(got[np.isfinite(got)]), np.sort(want[np.isfinite(want)]))
    if one_pass:
        np.testing.assert_array_equal(b.hist.values, b0.hist.values)


def test_historian_ordinary_day():
    """No daylight-saving change: every label is rounded to its minute and placed at a fixed UTC offset; a second
    row for the same (minute, tag) is counted and the first in file order kept."""
    import pandas as pd

    from agentview.parse.historian import parse_historian

    start = pd.Timestamp("2025-07-15 12:00", tz="UTC")
    n = 180
    vals = {"FT-101": 130.0 + 0.01 * np.arange(n), "PT-101": 0.5 + 0.0001 * np.arange(n)}
    rng = np.random.default_rng(3)
    jit = {t: rng.integers(-5, 6, n) for t in vals}
    jit["FT-101"][10] = -2
    drop = {("PT-101", 50)}
    df = _historian_export("America/Chicago", start, vals, jit, drop)
    extra = pd.DataFrame([["2025-07-15 07:10:02", "FT-101", 999.0, "Good"]], columns=df.columns)  # 12:10 UTC
    df = pd.concat([df, extra], ignore_index=True).sort_values(["timestamp", "tag"], kind="stable")
    df = df.reset_index(drop=True)

    h = parse_historian(df, "America/Chicago")
    assert h.t0_utc == start
    assert h.values.shape == (n, 2) and h.duplicates == 1 and not h.fold_rows.any()
    np.testing.assert_array_equal(h.values, _expected_grid(vals, drop))
    assert h.counts == {"rows": 2 * n, "grid": n, "fold_rows": 0}


def test_command_reconstruction():
    from agentview.model.world import reconstruct_command

    t = np.arange(400.0)
    f = 46.0 + 3.0 * np.sin(2 * np.pi * t / 300.0)
    db = 0.06
    held = np.empty_like(f)
    last = f[0]
    for k, v in enumerate(f):
        if abs(v - last) > db:
            last = v
        held[k] = last
    rec = reconstruct_command(held, db)
    assert np.sqrt(np.mean((rec - f) ** 2)) < np.sqrt(np.mean((held - f) ** 2))
    assert np.max(np.abs(rec - f)) < 2 * db


# ------------------------------------------------------------------ export artefacts (fresh run k13002-13061)


def _one_tag_hist(tag, y):
    import pandas as pd

    from agentview.parse.historian import Historian

    y = np.asarray(y, float)
    return Historian(t0_utc=pd.Timestamp("2025-01-01", tz="UTC"), t=60.0 * np.arange(y.size), tags=[tag],
                     values=y[:, None], fold_rows=np.zeros(y.size, bool))


FC_INS = dict(tag="FC-001", measurement="valve travel command (flow controller output)",
              location="flow controller output to control valve V-1", unit="%", lo=0.0, hi=100.0,
              accuracy="exact (commanded value)", z_mount=None, decimals=2, kind="command", acc_basis="exact")
PT_INS = dict(tag="PT-212", measurement="pressure (gauge)", location="pump P1 discharge (upstream of its check valve)",
              unit="bar", lo=0.0, hi=10.0, accuracy="+-0.25 % of span", z_mount=-1.15, decimals=4, kind="pressure",
              acc_basis="span", acc_value=0.25)


@pytest.mark.parametrize("gap", [-1, 1])
def test_command_floor_spike_beside_a_dropout_is_masked(gap):
    """k13046: FC-001 read 0.00 for one minute (a 4-20 mA under-range spike) next to a dropout. The floor-singleton
    rule compared the spike with the rows on either side, so the missing row hid it, and that one row (-1,981 sigma)
    made the clean train's no-fault chi2_nu 268. The neighbours are now the nearest logged rows."""
    from agentview.fit.noise import build_masks
    from agentview.parse.tables import Instrument

    y = np.full(40, 57.22)
    y[20] = 0.0
    y[20 + gap] = np.nan
    valid, _, counts, _, _ = build_masks(_one_tag_hist("FC-001", y), [Instrument(**FC_INS)], [], np.arange(40))
    assert not valid[20, 0] and counts["floor"]["FC-001"] == 1
    keep = np.isfinite(y)
    keep[20] = False
    assert valid[keep, 0].all()


def test_command_held_at_its_range_floor_is_not_a_singleton():
    """A command that really sits at 0 % for several minutes (a valve shut on purpose) is kept, dropout or not."""
    from agentview.fit.noise import build_masks
    from agentview.parse.tables import Instrument

    y = np.full(40, 57.22)
    y[18:25] = 0.0
    y[17] = np.nan
    y[21] = np.nan
    valid, _, counts, _, _ = build_masks(_one_tag_hist("FC-001", y), [Instrument(**FC_INS)], [], np.arange(40))
    assert counts["floor"]["FC-001"] == 0 and valid[np.isfinite(y), 0].all()


def _deadband_export(f, db, decimals=2):
    held = np.empty_like(f)
    last = f[0]
    for k, v in enumerate(f):
        if abs(v - last) > db:
            last = v
        held[k] = last
    return np.round(held, decimals)


def test_frozen_drive_command_ending_in_an_unexplained_jump():
    """k13019, k13043, k13048: the export of the drive command SC-510 froze for 8-36 minutes while the command moved
    on (ST-410 shows the speed falling), then resumed with a jump of 6.7-48 deadbands. The runs were shorter than
    L_CMD drive-own rows, so they were kept and the frozen value drove the model: 92 %, 18 % and 73 % of the best
    world's chi2. A constant run of L_MEAS rows or more that ends in a change of more than two deadbands, with no
    pump starting or stopping within the event mask, is now read as a frozen export and its rows are masked."""
    from agentview.fit.noise import L_MEAS, frozen_command_runs

    db = 0.06
    t = np.arange(400.0)
    f = 46.0 - 0.01 * t  # the command drifts down by one deadband every 6 minutes
    f[250:300] = 50.0  # a direct-on-line pump runs beside the drive: one speed (an explained step at 250 and 300)
    f[330:] = f[329] + 2e-4 * ((t[330:] - 365.0) ** 2 - 35.0 ** 2)  # a flat minimum: the stored value rests longer
    y = _deadband_export(f, db)
    steps = np.zeros(t.size, bool)
    steps[[250, 300]] = True
    knots = np.concatenate([[0], np.flatnonzero(np.diff(y) != 0) + 1, [t.size]])
    rests = [(a, z) for a, z in zip(knots[:-1], knots[1:], strict=True) if z - a >= L_MEAS and z < t.size]
    assert any(abs(y[z] - y[a]) <= 2 * db for a, z in rests)  # long genuine rests that end in a deadband crossing
    assert not frozen_command_runs(y, np.ones(t.size, bool), db, steps).any()
    # the export freezes for 30 rows at the value it held at row 119
    y[120:150] = y[119]
    a = int(np.flatnonzero(y[:120] != y[119])[-1]) + 1  # the run's first row (a genuine stored value)
    assert 150 - a >= L_MEAS and abs(y[150] - y[119]) > 2 * db
    bad = frozen_command_runs(y, np.ones(t.size, bool), db, steps)
    assert np.array_equal(np.flatnonzero(bad), np.arange(a + 1, 150))
    # dropouts inside or at the end of the run do not change that; a pump step at the jump explains it
    ok = np.ones(t.size, bool)
    ok[[130, 150]] = False
    y2 = np.where(ok, y, np.nan)
    assert np.array_equal(np.flatnonzero(frozen_command_runs(y2, ok, db, steps)), np.arange(a + 1, 151))
    steps2 = steps.copy()
    steps2[151] = True
    assert not frozen_command_runs(y2, ok, db, steps2).any()


CALIB = "D:/worldparts-data/avmin/bundles/calib"


@pytest.mark.skipif(not os.path.isdir(os.path.join(CALIB, "k13019", "r1")), reason="fresh-run bundles not present")
@pytest.mark.parametrize("k, first, last", [(13019, 766, 774), (13043, 822, 843), (13048, 850, 885)])
def test_station_masks_the_frozen_drive_command_runs(k, first, last):
    """The three stations' frozen SC-510 runs (agent view only: r1 of the development bundles) are masked for every
    tag where the drive runs on its own command; the rest of the record keeps its rows. On k13019 the run began while
    P2 (direct on line) ran beside the drive at the held 49.96 Hz, within two deadbands of the grid's 50 Hz: those
    rows are right as logged (plant.md: parallel pumps run at one speed) and are kept."""
    from agentview.decide.context import Context
    from agentview.parse.bundle import read_bundle

    ctx = Context(read_bundle(os.path.join(CALIB, f"k{k}", "r1")), settings=("wide",))
    w = ctx.world["wide"]
    held = w.frozen_cmd_step_mask
    assert held[first:last + 1].all() and not held[first - 1] and not held[last + 1]
    assert w.all_bad[first:last + 1].all()
    assert ctx.counts["frozen_cmd_step_rows"] >= last - first + 1


@pytest.mark.skipif(not os.path.isdir(os.path.join(CALIB, "k13027", "r1")), reason="fresh-run bundles not present")
def test_a_frozen_command_of_a_drive_beside_the_grid_or_stopped_masks_nothing():
    """k13027: P2's SC-520 read 50.0 Hz from P2's start (01:16, beside P1 on the grid) until 05:42, 94 minutes after
    P2 stopped, then 0.0. The run ends in an unexplained jump, but no row of it needs the held value: while P2 ran it
    ran at P1's grid speed (plant.md: parallel pumps run at one speed; direct-on-line pumps at 50 Hz), which the held
    50.0 matches, and once stopped its frequency does not enter the model. Masking it removed 265 rows."""
    from agentview.decide.context import Context
    from agentview.parse.bundle import read_bundle

    ctx = Context(read_bundle(os.path.join(CALIB, "k13027", "r1")), settings=("wide",))
    assert not ctx.world["wide"].frozen_cmd_step_mask.any() and ctx.counts["frozen_cmd_step_rows"] == 0


def test_a_frozen_run_right_after_another_loses_its_first_row():
    """k13043: PT-212 froze at 6.616 bar for two hours and the next row began a second frozen run, at 4.8535 bar, a
    value held from earlier (the export's frozen runs overlapped). The first value of a run counts as genuine, but this
    one had no live row before it and its neighbours were masked, so the outlier rule could not see it: 58 sigma, 16 %
    of the best world's chi2. A run that starts where another ends now loses its first row too."""
    from agentview.fit.noise import build_masks
    from agentview.parse.tables import Instrument

    rng = np.random.default_rng(1)
    y = np.round(6.6 + 0.004 * rng.standard_normal(120), 4)
    y[41:61] = y[40]  # first run, after live data: its first row (40) is genuine
    y[61:80] = 4.8535  # second run, starting where the first ends
    valid, _, _, _, _ = build_masks(_one_tag_hist("PT-212", y), [Instrument(**PT_INS)], [], np.arange(120))
    assert valid[:41, 0].all() and not valid[41:80, 0].any() and valid[80:, 0].all()


# ------------------------------------------------------------------------------------------- synthetic cases


GOLD_THR = dict(
    label="identified", faults=["throttled_valve"], magnitudes={"throttled_valve": dict(value=37.1, tol=5.0)})


def _cand(names, chi2, mags=None, n=1000, k=10, uv=""):
    from agentview.fit.classes import Cand
    from agentview.fit.search import HFit
    from agentview.model.faults import FaultInst, Hyp

    hyp = Hyp(tuple(FaultInst(nm) for nm in names))
    hf = HFit(hyp=hyp, mode="full", setting="wide", p={}, chi2=chi2, n=n, k=k, converged=True, stop="converged",
              nsim=1, njac=1, cpu=0.0)
    return Cand(hyd=hf, uv=uv, chi2=chi2, n=n, k=k, names=tuple(sorted(names)), mags=mags or {}, n_faults=len(names),
                n_fit=len(names), labeller_ok=True)


def test_grading_rules():
    from agentview.decide.grade import disjoint, grade

    gold = GOLD_THR
    assert grade(("throttled_valve",), {"throttled_valve": 40.0}, gold)["correct"]
    assert grade(("throttled_valve",), {"throttled_valve": 43.0}, gold)["kind"] == "R2b"
    assert grade(("throttled_valve", "wrong_impeller_or_trim"), {}, gold)["kind"] == "R2a"
    assert grade(("no_fault",), {}, dict(label="no_fault", faults=[], magnitudes={}))["correct"]
    assert grade(("pipe_scaling",), {}, dict(label="no_fault", faults=[], magnitudes={}))["kind"] == "R2a"
    assert disjoint(("a",), {}, ("b",), {}, gold)
    tv = ("throttled_valve",)
    assert disjoint(tv, {"throttled_valve": 30.0}, tv, {"throttled_valve": 41.0}, gold)
    assert not disjoint(tv, {"throttled_valve": 30.0}, tv, {"throttled_valve": 35.0}, gold)


def test_synthetic_decision_rules():
    """A D1-like case: the pair (trim + throttle) fits at the noise level, the gold single misfits -> R2a; a near tie
    between two classes -> R3; a clean fit with a distant competitor -> ACCEPT; a misfit best world -> R1."""
    from agentview.decide.pipeline import rules

    class S:  # minimal search stand-in
        class ctx:
            counts = {}

            class world(dict):
                pass
    gold1 = GOLD_THR

    def decide(cands, gold):
        rec = {}
        s = type("Srch", (), {})()
        s.ctx = type("C", (), {"counts": {}, "world": {"wide": type("W", (), {"nuisance": lambda self: []})()}})()
        rules(rec, s, {"wide": cands}, gold)
        return rec

    pair = _cand(["wrong_impeller_or_trim", "throttled_valve"], 1000.0, {"wrong_impeller_or_trim": 4.1,
                                                                        "throttled_valve": 37.1})
    single = _cand(["throttled_valve"], 5000.0, {"throttled_valve": 37.0})
    r = decide([pair, single], gold1)
    assert r["decision"] == "REJECT" and [x["rule"] for x in r["reasons"]] == ["R2a"]
    tie = _cand(["pipe_scaling"], 1001.0, {"pipe_scaling": 9.0})
    good = _cand(["throttled_valve"], 1000.0, {"throttled_valve": 36.0})
    r = decide([good, tie], gold1)
    assert r["decision"] == "REJECT" and [x["rule"] for x in r["reasons"]] == ["R3"]
    far = _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})
    r = decide([good, far], gold1)
    assert r["decision"] == "ACCEPT"
    bad = _cand(["throttled_valve"], 3000.0, {"throttled_valve": 36.0})
    r = decide([bad, _cand(["pipe_scaling"], 3500.0)], gold1)
    assert [x["rule"] for x in r["reasons"]] == ["R1"]


def test_threshold_twins_cross_the_minimum():
    """A world clamped at a fault's minimum (or a free fit within 10 % of it) gets one evaluation just across the
    minimum, with every other parameter unchanged; a fault far from its minimum gets none (review of build 1)."""
    from agentview.fit.classes import threshold_twins
    from agentview.fit.search import HFit
    from agentview.model.faults import FaultInst, Hyp

    class V:
        def __init__(self, m_min, hi):
            self.m_min, self.hi, self.rel_min_x_acc = m_min, hi, None

    calls = []

    class FakeSearch:
        class ctx:
            class ticket:
                vocab = {"wrong_impeller_or_trim": V(4.0, 15.0), "throttled_valve": V(5.0, 80.0)}
            world = {"wide": type("W", (), {"obs_by": {}})()}

        def check_budget(self, stage):
            pass

        def log(self, msg):
            pass

        def evaluate_at(self, hf, fault_bounds=None, sensor_bounds=None, constraint="free", note=""):
            calls.append((hf.hyp.id, dict(fault_bounds), constraint))
            return HFit(hyp=hf.hyp, mode=hf.mode, setting="wide", p={}, chi2=hf.chi2, n=hf.n, k=hf.k,
                        converged=False, stop="twin", nsim=1, njac=0, cpu=0.0, constraint=constraint)

    trim = FaultInst("wrong_impeller_or_trim", "TP1")
    thr = FaultInst("throttled_valve")

    def hf(faults, mags, constraint="free"):
        return HFit(hyp=Hyp(faults), mode="full", setting="wide", p={}, chi2=100.0, n=1000, k=10, converged=True,
                    stop="converged", nsim=1, njac=1, cpu=0.0, mags=mags, constraint=constraint)

    at_min = hf((trim,), {trim.id: 4.0000000000000036}, "present:wrong_impeller_or_trim")
    below = hf((trim,), {trim.id: 3.7})
    far = hf((thr, trim), {thr.id: 38.3, trim.id: 9.0})
    out = threshold_twins(FakeSearch(), [at_min, below, far])
    assert len(out) == 2 and all(h.stop == "twin" for h in out)
    pn = trim.pname()
    (h1, fb1, c1), (h2, fb2, c2) = calls
    assert c1.startswith("twin-sub:wrong_impeller_or_trim") and fb1[pn][0] > 0.96 and fb1[pn][1] == 1.0
    assert c2 == "twin-present:wrong_impeller_or_trim" and abs(fb2[pn][1] - 0.96) < 1e-12


def test_dchi2_kind_and_flags():
    """An unconverged or twin competitor makes the observed delta chi2 an upper bound, and an ACCEPT with such a
    competitor within ln 10 is flagged (never decisive in build 1)."""
    from agentview.decide.pipeline import dchi2_kind, rules

    gold = GOLD_THR
    good = _cand(["throttled_valve"], 1000.0, {"throttled_valve": 36.0})
    comp = _cand(["pipe_scaling"], 1003.0, {"pipe_scaling": 8.0})
    assert dchi2_kind(good, comp) == "exact"
    comp.hyd.converged, comp.hyd.stop = False, "budget"
    assert dchi2_kind(good, comp).startswith("an upper bound")
    rec = {}
    s = type("Srch", (), {})()
    s.ctx = type("C", (), {"counts": {}, "world": {"wide": type("W", (), {"nuisance": lambda self: []})()}})()
    rules(rec, s, {"wide": [good, comp]}, gold)
    assert rec["decision"] == "ACCEPT" and any("hidden R3" in f for f in rec["flags"])


# ------------------------------------------------------------------- a low level read from the logged sump level
# Fresh run k13002-13061 (RESULTS-AVMIN-FRESH-2026-10-08 section 3.1): on stations with a logged sump level below the
# minimum operating level, the pair rule counted fitted faults while the candidate filter also counted the low level
# read from the data, so with pairs off every "one fitted fault + logged low level" world was dropped (k13011 and
# k13051 lost the gold's world; k13016 and k13056 were accepted with no other class tested).

LOW_VOCAB = dict(low_suction_level=(0.5, 0.0, 3.0), blocked_suction_strainer=(0.3, 0.0, 3.0),
                 throttled_valve=(20.0, 0.0, 80.0))
Z_MIN_OP = 3.70


def _to_nat(name, m):
    return 1.0 - m / 100.0 if name == "throttled_valve" else m


def _from_nat(name, x):
    return 100.0 * (1.0 - x) if name == "throttled_valve" else x


def _low_level_search(low_m, worlds, n=10000, parsimony=True):
    """A real Search (its pair rule, totals and slack) on a stand-in station whose logged sump level lies low_m below
    the minimum operating level, with simulated fits. worlds: hypothesis id ('none', or one fault id) -> (chi2 at the
    optimum, {fault id: (best magnitude, chi2 per magnitude unit squared)}). A fit puts each fault at its best
    magnitude clipped into the fit's bounds."""
    import time
    from types import SimpleNamespace

    from agentview.fit.search import HFit, Search
    from agentview.model.faults import NONE, FaultInst, Hyp
    from agentview.parse.ticket import VocabRow

    vocab = {k: VocabRow(k, "", a, lo, hi, "") for k, (a, lo, hi) in LOW_VOCAB.items()}
    ranges = {k: (lo, hi) for k, (_, lo, hi) in LOW_VOCAB.items()}

    class World:
        archetype, stride, obs_by = "station", 1, {}

        def __init__(self):
            self.lt1 = Z_MIN_OP - low_m + np.linspace(-0.05, 0.05, 101)
            self.b = SimpleNamespace(doc=SimpleNamespace(z_min_op=Z_MIN_OP))
            self.rows = {"full": {"n": n}, "search": {"n": n}}

        def nuisance(self):
            return []

    def model(hyp, setting, fb, sb, constraint, stop="converged"):
        base, spec = worlds[hyp.id]
        p, mags, chi2 = {"b_lt_src": 0.0}, {}, base
        for fi in hyp.faults:
            m0, curv = spec[fi.id]
            lo, hi = sorted(_to_nat(fi.name, v) for v in ranges[fi.name])
            a, z = fb.get(fi.pname(), (lo, hi))
            x = min(max(_to_nat(fi.name, m0), a), z)
            p[fi.pname()] = x
            mags[fi.id] = _from_nat(fi.name, x)
            chi2 += curv * (mags[fi.id] - m0) ** 2
        return HFit(hyp=hyp, mode="search", setting=setting, p=p, chi2=chi2, n=n, k=10, converged=stop != "twin",
                    stop=stop, nsim=1, njac=1, cpu=0.0, mags=mags, constraint=constraint, bounds=(dict(fb), dict(sb)))

    class FakeSearch(Search):
        def __init__(self):
            self.ctx = SimpleNamespace(ticket=SimpleNamespace(vocab=vocab, allowed=list(vocab), pairs_allowed=True,
                                                              parsimony=parsimony),
                                       world={"wide": World(), "narrow": World()}, counts={})
            self.uv, self.fits, self.calls, self.budget, self.t0 = {}, [], [], 1e9, time.process_time()
            self.log = lambda msg: None
            self.none = self.fit(NONE)
            hyps = [Hyp((FaultInst(*h.split("@")),)) for h in worlds if h != "none" and "+" not in h]
            self.singles = {h.id: self.fit(h) for h in hyps}
            self.pairs = {}
            self.pair_rule = self.pair_policy()

        def fit(self, hyp, mode="search", setting="wide", start=None, max_jac=12, fault_bounds=None,
                sensor_bounds=None, nuisance_bounds=None, constraint="free", J0=None):
            self.calls.append((hyp.id, setting, constraint))
            hf = model(hyp, setting, fault_bounds or {}, sensor_bounds or {}, constraint)
            self.fits.append(hf)
            return hf

        def evaluate_at(self, hf, fault_bounds=None, sensor_bounds=None, constraint="free", note=""):
            return model(hf.hyp, hf.setting, fault_bounds or {}, sensor_bounds or {}, constraint, stop="twin")

    return FakeSearch()


def _decide_low_level(s, gold):
    from agentview.decide.pipeline import class_stage, full_pass, rules

    cands, S = class_stage(s)
    full = full_pass(s, cands, S, ("wide", "narrow"))
    rec = {}
    rules(rec, s, full, gold)
    return cands, full, rec


LOW = "low_suction_level"
BSS = "blocked_suction_strainer"


def test_logged_low_level_keeps_a_passing_single():
    """k13051-like: a strainer single passes the fit check, so the parsimony sentence switches pairs off; the strainer
    world, whose class also carries the low level read from the logged sump level, must stay a candidate, get its
    boundary refit and reach the full pass. Before the fix only the no-fitted-fault world was left (R1 + R2a)."""
    n = 10000
    s = _low_level_search(0.92, {"none": (127.4 * n, {}),
                                 f"{BSS}@P1": (0.99 * n, {f"{BSS}@P1": (0.95, 4.0e4)}),
                                 "throttled_valve": (127.4 * n, {"throttled_valve": (0.0, 1.0)})})
    assert s.pair_rule["fit_pairs"] is False
    gold = dict(label="identified", faults=[BSS, LOW],
                magnitudes={BSS: dict(value=0.979, tol=0.196), LOW: dict(value=0.916, tol=0.1)})
    cands, full, rec = _decide_low_level(s, gold)
    # the pair rule and the candidate filter count the same way: the world that switched pairs off is a candidate
    kept = {c.hyd.hyp.id for c in cands}
    assert f"{BSS}@P1" in kept, kept
    assert s.pair_rule["passed"] == [f"{BSS}@P1"] and set(s.pair_rule["passed"]) <= kept
    strainer = [c for c in cands if c.hyd.hyp.id == f"{BSS}@P1" and c.hyd.constraint == "free"]
    assert strainer and strainer[0].cls == (BSS, LOW)
    assert (f"{BSS}@P1", "wide", f"sub:{BSS}") in s.calls  # its boundary refit ran: the world with the strainer
    sub = [c for c in cands if c.hyd.constraint == f"sub:{BSS}"]  # below its minimum has the low level's class
    assert sub and sub[0].cls == (LOW,)
    assert any(c.hyd.hyp.id == f"{BSS}@P1" for c in full["wide"])  # and it reached the full pass
    assert any(c.hyd.hyp.id == f"{BSS}@P1" for c in full["narrow"])
    assert rec["best"]["cls"] == [BSS, LOW] and rec["decision"] == "ACCEPT", rec["reasons"]


@pytest.mark.parametrize("tie", [False, True])
def test_logged_low_level_alone_still_tests_single_fault_competitors(tie):
    """k13016-like: the low level read from the logged sump level is the answer and the no-fitted-fault world passes
    the fit check (pairs off). Every single-fault world must still compete in the class table, with boundary refits
    and the full pass, as the singles do on a draw without a low level. Before the fix the class table had one row and
    no other class was tested. With a strainer that ties at its minimum the gate must find the tie (R3)."""
    n = 10000
    curv = 10.0 if tie else 4.0e4
    s = _low_level_search(0.72, {"none": (1.0 * n, {}),
                                 f"{BSS}@P2": (1.0 * n - 48.0, {f"{BSS}@P2": (0.008, curv)}),
                                 "throttled_valve": (1.0 * n + 30.0, {"throttled_valve": (25.0, 1.0)})})
    assert s.pair_rule["fit_pairs"] is False
    gold = dict(label="identified", faults=[LOW], magnitudes={LOW: dict(value=0.715, tol=0.1)})
    cands, full, rec = _decide_low_level(s, gold)
    assert {c.hyd.hyp.id for c in cands} >= {"none", f"{BSS}@P2", "throttled_valve"}
    # boundary refits: the strainer (fitted below its minimum) on the present side, the throttle on the sub side
    assert (f"{BSS}@P2", "wide", f"present:{BSS}") in s.calls
    assert ("throttled_valve", "wide", "sub:throttled_valve") in s.calls
    assert {c.cls for c in cands} >= {(LOW,), (BSS, LOW), (LOW, "throttled_valve")}
    # the full pass: the single-fault worlds within ln 10 + S of the best (the far strainer refit stays out)
    assert any(c.hyd.hyp.id == "throttled_valve" for c in full["wide"])
    classes = {tuple(c["cls"]) for c in rec["class_table"]}
    assert classes >= {(LOW,), (LOW, "throttled_valve")} and ((BSS, LOW) in classes) == tie, classes
    assert rec["best"]["cls"] == [LOW] and rec["best"]["id"] == f"{BSS}@P2"
    assert rec["readings"]["wide/ticket"]["dchi2"] is not None
    if tie:
        assert [r["rule"] for r in rec["reasons"]] == ["R3"]
        assert rec["readings"]["wide/ticket"]["competitor"]["cls"] == [BSS, LOW]
    else:
        assert rec["decision"] == "ACCEPT", rec["reasons"]
        assert rec["readings"]["wide/ticket"]["competitor"]["cls"] == [LOW, "throttled_valve"]


def test_answer_cap_and_parsimony_count_with_a_logged_low_level():
    """make_cands: a world's fitted faults (the pair rule's count) and its faults including the low level read from the
    logged level (at most two make an answer). One fitted fault + the logged low level is a candidate with pairs off;
    a fitted pair + the logged low level is never an answer; below its minimum the low level adds no name."""
    from agentview.fit.classes import make_cands, within_parsimony
    from agentview.model.faults import FaultInst, Hyp

    n = 1000
    s = _low_level_search(0.92, {"none": (5.0 * n, {}), f"{BSS}@P1": (1.0 * n, {f"{BSS}@P1": (0.95, 1.0)}),
                                 "throttled_valve": (2.0 * n, {"throttled_valve": (30.0, 1.0)}),
                                 f"{BSS}@P1+throttled_valve": (0.9 * n, {f"{BSS}@P1": (0.95, 1.0),
                                                                         "throttled_valve": (30.0, 1.0)})}, n=n)
    pair = s.fit(Hyp((FaultInst(BSS, "P1"), FaultInst("throttled_valve"))))
    cands = make_cands(s, "wide", [s.none, s.singles[f"{BSS}@P1"], pair])
    by = {c.hyd.hyp.id: c for c in cands}
    assert by["none"].cls == (LOW,) and (by["none"].n_fit, by["none"].n_faults) == (0, 1)
    assert by[f"{BSS}@P1"].cls == (BSS, LOW) and (by[f"{BSS}@P1"].n_fit, by[f"{BSS}@P1"].n_faults) == (1, 2)
    assert pair.hyp.id not in by  # three faults are not an answer
    assert {c.hyd.hyp.id for c in within_parsimony(cands, False)} == {"none", f"{BSS}@P1"}
    # a level only 0.3 m low: no low_suction_level name, and the single is an ordinary one-fault world
    s2 = _low_level_search(0.3, {"none": (5.0 * n, {}), f"{BSS}@P1": (1.0 * n, {f"{BSS}@P1": (0.95, 1.0)})}, n=n)
    c2 = {c.hyd.hyp.id: c for c in make_cands(s2, "wide", [s2.none, s2.singles[f"{BSS}@P1"]])}
    assert c2["none"].cls == ("no_fault",) and c2[f"{BSS}@P1"].cls == (BSS,)
    assert (c2[f"{BSS}@P1"].n_fit, c2[f"{BSS}@P1"].n_faults) == (1, 1)


# ------------------------------------------------------------------------------------------- check valve

CV = "check_valve_passing"


def _station_ctx(name="ops-f3-004"):
    """A dev station bundle with a standby pump (P1 duty and running at the reference point, P2 standby)."""
    from agentview.decide.context import Context
    from agentview.parse.bundle import read_bundle

    ctx = Context(read_bundle(os.path.join(DEV, name, "r1")), settings=("wide",))
    return ctx, ctx.world["wide"]


def _cv_world_magnitude(w, fi, p0):
    from agentview.model.faults import Hyp

    hyp = Hyp((fi,))
    return lambda c: w.convert(dict(p0, **{fi.pname(): c}), hyp, {})[fi.id]


def test_check_valve_world_at_12_percent_fits_inside_its_range():
    """A passing check valve at 12 % of duty flow (inside the ticket's plausible range, 0 to 20) is representable and
    fitted without stopping at the parameter bound. The fresh run (k13003, k13032, k13040) stopped every free
    check-valve fit at 4.3-4.9 % at the bound: the range was 0.05 q_s / sqrt(guaranteed head), about 4.5 %."""
    from agentview.fit.lm import lm
    from agentview.fit.problem import Problem
    from agentview.model.faults import FaultInst, Hyp

    ctx, w = _station_ctx()
    voc = ctx.ticket.vocab
    fi = FaultInst(CV, "P2")
    hyp = Hyp((fi,))
    pn = fi.pname()
    (par,) = w.fault_params(fi, voc)
    p0 = {q.name: q.x0 for q in w.nuisance()}
    mag = _cv_world_magnitude(w, fi, p0)
    # the range reaches the ticket's plausible maximum at the documented centre
    assert mag(par.hi) >= voc[CV].hi
    # the conductance of a 12 % backflow (ratio iteration on the world's own converter) is inside the range
    c12 = 0.5 * par.hi
    for _ in range(40):
        c12 *= 12.0 / mag(c12)
    assert mag(c12) == pytest.approx(12.0, rel=1e-6)
    assert par.lo < c12 < par.hi
    # a record made of the world's own predictions at 12 % (nuisances at their centre) is fitted back to 12 %, inside
    # the bounds, from the fault-free start
    pt = dict(p0, **{pn: c12})
    yhat = w.readings(w.simulate(pt, hyp, "search"), pt, "search")
    rows = w.rows["search"]
    for o in w.obs:
        g = rows["sim"][rows["pos"][o.tag]]
        o.y = o.y.copy()
        o.y[g] = yhat[o.tag]
    pr = Problem(w, hyp, voc, "search", fixed=p0)
    assert pr.names == [pn] and pr.x0[0] == 0.0
    res = lm(pr, pr.x0, pr.lo, pr.hi, pr.typ, max_jac=12)
    assert pr.lo[0] < res.x[0] < pr.hi[0]
    assert mag(res.x[0]) == pytest.approx(12.0, abs=0.01)


def test_check_valve_present_side_refit_spans_the_free_range():
    """The boundary refit that puts a sub-threshold check valve above its minimum spans [minimum, the free range's
    end], not a fixed 3x the minimum's conductance (which stopped short of the ticket's 20 %)."""
    from types import SimpleNamespace

    from agentview.fit.classes import boundary_bounds
    from agentview.model.faults import FaultInst

    ctx, w = _station_ctx()
    voc = ctx.ticket.vocab
    fi = FaultInst(CV, "P2")
    pn = fi.pname()
    (par,) = w.fault_params(fi, voc)
    p0 = {q.name: q.x0 for q in w.nuisance()}
    mag = _cv_world_magnitude(w, fi, p0)
    c = 0.05 * par.hi
    hf = SimpleNamespace(mags={fi.id: mag(c)}, p=dict(p0, **{pn: c}))
    assert hf.mags[fi.id] < voc[CV].m_min
    fb, sb = boundary_bounds(SimpleNamespace(ctx=ctx), hf, fi, "present")
    vmin, top = fb[pn]
    assert sb == {} and top == pytest.approx(par.hi)
    assert mag(vmin) == pytest.approx(voc[CV].m_min, rel=0.05)


def test_converted_magnitude_outside_the_ticket_range_is_flagged():
    """Some natural-parameter ranges reach past the ticket's plausible maximum on purpose (AV-min's own 1.25 margin:
    worn_pump, leak, check_valve_passing), so a fitted world can convert to a magnitude outside the ticket's range.
    AV-min does not refit with that bound active (not built); the fit is kept and flagged in decision.json
    (``out_of_range``, per fit and per candidate). Review of build 2: a check-valve fit could return about 24 % against
    the ticket's 20 % with no flag."""
    from agentview.decide.pipeline import hyp_table
    from agentview.fit.lm import FitResult
    from agentview.fit.problem import Problem
    from agentview.fit.search import Search
    from agentview.model.faults import FaultInst, Hyp

    ctx, w = _station_ctx()
    voc = ctx.ticket.vocab
    fi = FaultInst(CV, "P2")
    hyp = Hyp((fi,))
    (par,) = w.fault_params(fi, voc)
    s = Search(ctx, log=lambda msg: None)
    pr = Problem(w, hyp, voc, "search")

    def finish_at(c):
        x = pr.x0.copy()
        x[pr.names.index(fi.pname())] = c
        res = FitResult(x=x, chi2=float("nan"), r=np.zeros(0), J=None, nsim=0, njac=0, converged=False, stop="twin",
                        cpu=0.0)
        hf = s._finish(pr, res, hyp, "search", "wide", "free")
        s.fits.append(hf)
        return hf

    top = finish_at(par.hi)
    assert top.mags[fi.id] > voc[CV].hi  # about 24 % at the range's end
    assert top.out_of_range == [fi.id]
    mid = finish_at(0.5 * par.hi)
    assert voc[CV].lo <= mid.mags[fi.id] <= voc[CV].hi and mid.out_of_range == []
    assert [h["out_of_range"] for h in hyp_table(s)] == [[fi.id], []]


def test_check_valve_only_on_a_pump_standing_by_at_the_reference_point():
    """The ticket defines check_valve_passing as the backflow through a standby pump's check valve at the reference
    operating point, and plant.md names the pumps running there. A check valve on a pump that runs at the reference
    point has no ticket magnitude: the hypothesis is dropped with that reason (it used to be converted to about
    -100 %, the pump's own forward flow, and counted by its absolute value)."""
    from types import SimpleNamespace

    from agentview.fit.hypotheses import null_effect_reason
    from agentview.model.faults import FaultInst, Hyp

    on = np.array([[True, False, False], [False, True, False]])  # P1 stands by beside P2 in the second row
    fake = SimpleNamespace(archetype="station", unames=["P1", "P2"], log=SimpleNamespace(on=on),
                           b=SimpleNamespace(doc=SimpleNamespace(ref={"on": ("P1",)})))
    why = null_effect_reason(fake, FaultInst(CV, "P1"))
    assert why and "reference operating point" in why
    assert null_effect_reason(fake, FaultInst(CV, "P2")) is None
    # the converter refuses a host that runs at the reference point instead of returning its forward flow
    ctx, w = _station_ctx()
    p0 = {q.name: q.x0 for q in w.nuisance()}
    fi = FaultInst(CV, "P1")
    with pytest.raises(ValueError, match="reference operating point"):
        w.convert(dict(p0, **{fi.pname(): 1e-4}), Hyp((fi,)), {})


# ------------------------------------------------------------------------- speed-ups that cannot change the output


def _count_station_solves(monkeypatch):
    import agentview.model.world as wm

    calls = []
    real = wm.simulate_station

    def counted(*a, **k):
        calls.append(1)
        return real(*a, **k)

    monkeypatch.setattr(wm, "simulate_station", counted)
    return calls


def test_a_repeated_point_reuses_its_simulation(monkeypatch):
    """An evaluation at exactly the parameters, hypothesis physics, rows and drive commands of a recent one reuses that
    simulation instead of solving it again (the search evaluates the same point several times: a scan end and the
    null-effect test, the best scan point and the fit's start, the fit's end and the final evaluation). Residuals are
    bit-identical; the evaluation count (the record's 'nsim') is unchanged."""
    from agentview.fit.problem import Problem
    from agentview.model.faults import NONE, FaultInst, Hyp

    ctx, w = _station_ctx()
    voc = ctx.ticket.vocab
    calls = _count_station_solves(monkeypatch)
    pr = Problem(w, NONE, voc, "search")
    x = pr.x0.copy()
    r1 = pr(x)
    r2 = pr(x.copy())
    assert len(calls) == 1 and r1.tobytes() == r2.tobytes() and pr.nsim == 2
    # a sensor fault does not change the hydraulics: the same simulation serves it, the projection differs
    tag = next(o.tag for o in w.obs if o.kind == "pressure")
    ps = Problem(w, Hyp((FaultInst("pressure_sensor_fault", tag, "offset", 0.5),)), voc, "search")
    assert ps.names == pr.names
    ps(x)
    assert len(calls) == 1
    # a different point, a different physical hypothesis: solved
    x2 = x.copy()
    x2[0] += 1e-6 * max(abs(x2[0]), 1.0)
    r3 = pr(x2)
    assert len(calls) == 2 and r3.tobytes() != r1.tobytes()
    fi = FaultInst("wrong_impeller_or_trim", "P1")
    pt = Problem(w, Hyp((fi,)), voc, "search")
    pt(np.array([x[pr.names.index(n)] if n in pr.names else 1.0 for n in pt.names]))
    assert len(calls) == 3
    # -0.0 and 0.0 are different inputs (a sign can reach a branch): never merged
    i0 = next(i for i, v in enumerate(x) if v == 0.0)
    xm = x.copy()
    xm[i0] = -0.0
    pr(xm)
    assert len(calls) == 4


def test_the_simulation_memo_follows_the_rows_and_the_drive_commands(monkeypatch):
    """The memo never serves a stale simulation: new rows (the frozen-command masks re-set them) or a changed drive
    command (the VFD input-variance step perturbs it) are solved again, and an unchanged state gives the same bits as a
    fresh world's solve."""
    from agentview.fit.problem import Problem
    from agentview.model.faults import NONE

    ctx, w = _station_ctx()
    voc = ctx.ticket.vocab
    pr = Problem(w, NONE, voc, "search")
    x = pr.x0.copy()
    calls = _count_station_solves(monkeypatch)
    r1 = pr(x)
    f0 = w.f_cmd.copy()
    w.f_cmd[:] = f0 + 0.25
    pr(x)
    w.f_cmd[:] = f0
    r3 = pr(x)
    assert len(calls) == 2 and r3.tobytes() == r1.tobytes()
    sim = w.rows["search"]["sim"]
    w.set_rows("search", sim[: sim.size // 2])
    pr(x)
    assert len(calls) == 3
    w.set_rows("search", sim)
    r4 = pr(x)
    assert r4.tobytes() == r1.tobytes()
    # a fresh world (no memo) gives the same bits
    ctx2, w2 = _station_ctx()
    r5 = Problem(w2, NONE, voc, "search")(x)
    assert r5.tobytes() == r1.tobytes()


def test_the_iso_penalty_is_computed_once_per_as_built_curve(monkeypatch):
    """The soft ISO 9906 2B penalty of a pump depends on its five as-built parameters only, so a Jacobian column or a
    step that leaves them unchanged reuses it (each value costs about a hundred scalar curve evaluations). The values
    are bit-identical to a direct computation."""
    import agentview.model.world as wm

    ctx, w = _station_ctx()
    calls = []
    real = wm.iso_violation

    def counted(*a):
        calls.append(1)
        return real(*a)

    monkeypatch.setattr(wm, "iso_violation", counted)
    p = {q.name: q.x0 for q in w.nuisance()}
    units = [u for u in w.cat_models if f"ab_f_q@{u}" in p]
    assert units
    p[f"ab_f_h@{units[0]}"] = 1.10  # outside 2B: a positive penalty
    v1 = w.penalty(p)
    assert len(calls) == len(units) and v1[0] > 0
    v2 = w.penalty(dict(p, rough=p["rough"] * 1.01, b_tt=0.1))
    assert len(calls) == len(units) and v2.tobytes() == v1.tobytes()
    p3 = dict(p, **{f"ab_f_q@{units[0]}": 1.03})
    v3 = w.penalty(p3)
    assert len(calls) == len(units) + 1
    direct = np.array([wm.PEN_W * real(m, *w.guar[u], w.p2[u]) for u, m in w.pump_models(p3).items() if u in units])
    assert v3.tobytes() == direct.tobytes()
    # -0.0 and 0.0 are kept apart
    w.penalty(dict(p3, **{f"ab_s_h@{units[0]}": -0.0}))
    assert len(calls) == len(units) + 2


def test_the_runout_coefficient_is_computed_once_per_curve(monkeypatch):
    """opsim's solves ask for a running pump's runout coefficient (PumpModel.x_runout, a 200-step scalar bisection)
    about three times per simulation, always for the same few curves. AV-min's pump models keep it per curve (the
    shape's and the as-built deviation's bits): a second simulation at the same as-built curve computes none, and the
    value is bit-identical to opsim's own."""
    from collections import OrderedDict
    from dataclasses import fields

    import agentview.model.build as build
    from agentview.fit.problem import Problem
    from agentview.model.faults import NONE
    from opsim.pump import AsBuilt, PumpModel

    monkeypatch.setattr(build, "_RUNOUT", OrderedDict())  # the memo is per process: start this test from an empty one
    ctx, w = _station_ctx()
    calls = []
    real = PumpModel.x_runout

    def counted(self):
        calls.append(1)
        return real(self)

    monkeypatch.setattr(PumpModel, "x_runout", counted)
    cm = next(iter(w.cat_models.values()))
    ab = dict(f_q=1.02, f_h=0.99, s_h=0.01, f_l=1.0, s_l=0.0)
    m1 = cm.with_asbuilt(AsBuilt(**ab))
    a = m1.x_runout()
    b = m1.x_runout()
    c = cm.with_asbuilt(AsBuilt(**ab)).x_runout()  # an equal curve, a new object
    assert len(calls) == 1
    plain = PumpModel(**{f.name: getattr(m1, f.name) for f in fields(PumpModel)})
    ref = real(plain)
    assert np.float64(a).tobytes() == np.float64(b).tobytes() == np.float64(c).tobytes() == np.float64(ref).tobytes()
    cm.with_asbuilt(AsBuilt(**dict(ab, f_q=1.03))).x_runout()
    assert len(calls) == 2
    # in the simulations: a second solve at the same as-built curves computes no runout
    voc = ctx.ticket.vocab
    pr = Problem(w, NONE, voc, "search")
    x = pr.x0.copy()
    calls.clear()
    pr(x)
    n1 = len(calls)
    assert 1 <= n1 <= len(w.cat_models)
    x2 = x.copy()
    x2[pr.names.index("rough")] *= 1.001
    pr(x2)
    assert len(calls) == n1


# ------------------------------------------------------------------------- speed-up A: batched Jacobians


def _fresh_memos(w):
    w._sim_memo.clear()
    w._pen_memo.clear()
    w.sim_count = dict(solved=0, reused=0)


def _column_points(pr, x):
    """The points fd_jacobian evaluates (its own step rule)."""
    from agentview.fit.lm import REL_STEP

    out = []
    for j in range(x.size):
        h = REL_STEP * max(abs(x[j]), pr.typ[j])
        if x[j] + h > pr.hi[j]:
            h = -h
        xp = x.copy()
        xp[j] += h
        out.append(xp)
    return out


def _spy_batches(monkeypatch):
    import agentview.model.world as wm

    calls = []
    real = wm.simulate_station_batch

    def spy(cases, **k):
        out = real(cases, **k)
        calls.append((len(cases), dict(k.get("stats") or {})))
        return out

    monkeypatch.setattr(wm, "simulate_station_batch", spy)
    return calls


@pytest.mark.parametrize("which", ["none", "leak", "pumps"])
def test_a_batched_jacobian_is_bit_identical_to_the_column_by_column_one(monkeypatch, which):
    """Speed-up A: a station's Jacobian columns are solved in one stacked call (model.stationbatch) instead of one call
    per column. Every column gets the bits of its own call, so the Jacobian is the same bits; the evaluation count
    (nsim) and the memo's solved/reused counts are the same too. Off, every column is its own simulate_station call
    (build 2's path); on, there is one stacked call and no single call."""
    from agentview.fit.lm import fd_jacobian
    from agentview.fit.problem import Problem
    from agentview.model.faults import NONE, FaultInst, Hyp

    ctx, w = _station_ctx()
    voc = ctx.ticket.vocab
    hyp = {"none": NONE, "leak": Hyp((FaultInst("leak"),)),
           "pumps": Hyp((FaultInst("worn_pump", "P1"), FaultInst("check_valve_passing", "P2")))}[which]
    batches = _spy_batches(monkeypatch)
    singles = _count_station_solves(monkeypatch)
    got = {}
    for on in (False, True):
        w.batch_jacobian = on
        _fresh_memos(w)
        pr = Problem(w, hyp, voc, "search")
        assert pr.batch_ok == on
        x = pr.x0.copy()
        for i, nm in enumerate(pr.names):  # a point with the faults present (a leak with its exponent off-centre)
            if nm.startswith("f:"):
                x[i] = pr.lo[i] + (0.37 if nm != "f:leak_beta" else 0.81) * (pr.hi[i] - pr.lo[i])
        r0 = pr(x)
        pr(_column_points(pr, x)[2])  # a column that repeats a recent point: served by the memo in both paths
        nb, ns = len(batches), len(singles)
        J = fd_jacobian(pr, x, r0, pr.lo, pr.hi, pr.typ)
        got[on] = (J, pr.nsim, dict(w.sim_count), len(batches) - nb, len(singles) - ns,
                   [s for _, s in batches[nb:]])
    J0, n0, c0, b0, s0, _ = got[False]
    J1, n1, c1, b1, s1, st1 = got[True]
    assert J0.shape[1] >= 10
    assert J1.tobytes() == J0.tobytes()
    assert n1 == n0 and c1 == c0 and c0["reused"] >= 1
    assert b0 == 0 and s0 == J0.shape[1] - 1
    assert b1 == 1 and s1 == 0 and st1[0]["batched"]


def test_a_failing_column_fails_alone_in_a_batched_jacobian(monkeypatch):
    """A column whose solve fails is a bad point (residuals 1e4), as in the column-by-column path: the same Jacobian
    bits, failure count, evaluation count and memo counts."""
    import agentview.model.world as wm
    from agentview.fit.lm import fd_jacobian
    from agentview.fit.problem import Problem
    from agentview.model.faults import NONE
    from opsim.roots import ConvergenceError

    ctx, w = _station_ctx()
    voc = ctx.ticket.vocab
    real_sim = wm.StationWorld.simulate
    real_batch = wm.simulate_station_batch
    got = {}
    for on in (False, True):
        w.batch_jacobian = on
        _fresh_memos(w)
        pr = Problem(w, NONE, voc, "search")
        x = pr.x0.copy()
        r0 = pr(x)
        bad = pr.pdict(_column_points(pr, x)[3])

        def sim(self, p, hyp, mode, bad=bad):
            if p == bad:
                raise ConvergenceError("a column that does not converge")
            return real_sim(self, p, hyp, mode)

        def batch(cases, *, bad_at=3, **k):
            out = real_batch(cases, **k)
            out[bad_at] = ConvergenceError("a column that does not converge")
            return out

        monkeypatch.setattr(wm.StationWorld, "simulate", sim)
        monkeypatch.setattr(wm, "simulate_station_batch", batch)
        J = fd_jacobian(pr, x, r0, pr.lo, pr.hi, pr.typ)
        got[on] = (J, pr.nsim, getattr(pr, "failures", 0), dict(w.sim_count))
        monkeypatch.undo()
        from agentview.fit.lm import REL_STEP

        h = REL_STEP * max(abs(x[3]), pr.typ[3])
        h = -h if x[3] + h > pr.hi[3] else h
        assert np.array_equal(J[:, 3], (np.full(r0.size, 1e4) - r0) / h)
    assert got[True][0].tobytes() == got[False][0].tobytes()
    assert got[True][1:] == got[False][1:]
    assert got[True][2] == 1


def test_the_memo_keeps_no_placeholder_when_a_stacked_call_raises(monkeypatch):
    """simulate_memo_many holds the places of the points still to solve with placeholders; if the solve raises, none
    stays in the memo (a later look-up would otherwise return a placeholder as a solve)."""
    import agentview.model.world as wm
    from agentview.fit.problem import Problem
    from agentview.model.faults import NONE

    ctx, w = _station_ctx()
    pr = Problem(w, NONE, ctx.ticket.vocab, "search")
    x = pr.x0.copy()
    pr(x)
    n0 = len(w._sim_memo)

    def boom(self, ps, hyp, mode):
        raise RuntimeError("stacked call failed")

    monkeypatch.setattr(wm.StationWorld, "simulate_many", boom)
    with pytest.raises(RuntimeError):
        w.simulate_memo_many([pr.pdict(p) for p in _column_points(pr, x)[:4]], NONE, "search")
    assert not any(isinstance(v, wm._Pending) for v in w._sim_memo.values())
    assert len(w._sim_memo) == n0


def test_the_speedup_switches_reach_the_worlds_and_decision_json(tmp_path):
    """decide --batch-jacobian on|off and --short-singles on|off (both default on) set the switches through the
    Context and are recorded in decision.json ('speedups'). Trains keep one simulation per column whatever the
    switch: a stacked train solve gave no gain (AVMIN.md section 17f)."""
    from agentview import speedups
    from agentview.__main__ import main
    from agentview.decide.context import Context
    from agentview.fit.problem import Problem
    from agentview.model.faults import NONE
    from agentview.model.world import StationWorld, TrainWorld
    from agentview.parse.bundle import read_bundle

    assert speedups.resolve() == {"batch_jacobian": True, "short_singles": True}
    assert speedups.resolve({"batch_jacobian": False}) == {"batch_jacobian": False, "short_singles": True}
    assert speedups.resolve({"short_singles": False}) == {"batch_jacobian": True, "short_singles": False}
    with pytest.raises(ValueError):
        speedups.resolve({"no_such_speedup": True})
    b = os.path.join(DEV, "ops-f3-004", "r1")
    for args, want in (([], (True, True)), (["--batch-jacobian", "off"], (False, True)),
                       (["--batch-jacobian", "on"], (True, True)), (["--short-singles", "off"], (True, False)),
                       (["--short-singles", "on", "--batch-jacobian", "off"], (False, True)),
                       (["--short-singles", "off", "--batch-jacobian", "off"], (False, False))):
        out = tmp_path / f"o{len(args)}{want}"
        rc = main(["decide", b, "--gold", str(tmp_path / "gold.json"), "--scope", "F1/x", "--out", str(out)] + args)
        rec = json.load(open(out / "decision.json", encoding="utf-8"))
        assert rc == 0 and rec["decision"] == "OUT_OF_SCOPE"
        assert rec["speedups"] == {"batch_jacobian": want[0], "short_singles": want[1]}
    ctx = Context(read_bundle(b), settings=("wide",), speedups={"batch_jacobian": False})
    w = ctx.world["wide"]
    assert ctx.speedups == {"batch_jacobian": False, "short_singles": True} and w.batch_jacobian is False
    assert not Problem(w, NONE, ctx.ticket.vocab, "search").batch_ok
    assert StationWorld.batch_capable and not TrainWorld.batch_capable
    # speed-up B reaches the search through the run's speed-ups; --pairs all reaches it from the decide call
    from agentview.fit.search import Search

    assert Search(ctx, log=lambda m: None).short_singles is True
    off = Context(read_bundle(b), settings=("wide",), speedups={"short_singles": False})
    assert Search(off, log=lambda m: None).short_singles is False
    assert Search(off, log=lambda m: None, pairs_all=True).pairs_all is True


# --------------------------------------------------------------- speed-up B: a shorter first round for the singles


def _lm_build2(fun, x0, lo, hi, typ, max_jac=12, max_sim=None, J0=None, lam0=1e-3):
    """Build 2's lm (agentview/fit/lm.py at 14a2efb), verbatim but for the names it takes from the module: the
    reference for the path with speed-up B off."""
    import time

    from agentview.fit.lm import CONV_DCHI2, FitResult, bounded_step, fd_jacobian

    c0 = time.process_time()
    lo = np.asarray(lo, float)
    hi = np.asarray(hi, float)
    typ = np.asarray(typ, float)
    x = np.clip(np.asarray(x0, float), lo, hi)
    n = x.size
    r = fun(x)
    nsim = 1
    c = float(r @ r)
    hist = [c]
    if n == 0:
        return FitResult(x, c, r, None, nsim, 0, True, "no free parameters", time.process_time() - c0, hist)
    if max_sim is None:
        max_sim = max_jac * (n + 4)
    if J0 is not None and J0.shape == (r.size, n):
        J = J0.copy()
        fresh = False
        njac = 0
    else:
        J = fd_jacobian(fun, x, r, lo, hi, typ)
        nsim += n
        fresh = True
        njac = 1
    lam = lam0
    fails = 0
    broyden_steps = 0
    converged = False
    stop = "budget"
    while True:
        H = J.T @ J
        g = J.T @ r
        if fresh:
            _, pred0 = bounded_step(H, g, 0.0, lo - x, hi - x)
            if -pred0 < CONV_DCHI2:
                converged, stop = True, "converged"
                break
        if nsim >= max_sim:
            stop = "budget"
            break
        d, pred = bounded_step(H, g, lam, lo - x, hi - x)
        xn = np.clip(x + d, lo, hi)
        step = xn - x
        accepted = False
        if np.any(step != 0):
            rn = fun(xn)
            nsim += 1
            cn = float(rn @ rn)
            if np.isfinite(cn) and cn < c:
                J = J + np.outer(rn - r - J @ step, step) / float(step @ step)
                ratio = (c - cn) / max(-pred, 1e-30)
                x, r, c = xn, rn, cn
                hist.append(c)
                lam = lam / 3.0 if ratio > 0.25 else lam
                lam = max(lam, 1e-9)
                fails = 0
                broyden_steps += 1
                fresh = False
                accepted = True
        if not accepted:
            fails += 1
            lam = min(lam * 4.0, 1e8)
        need = (not fresh) and (fails >= 2 or broyden_steps >= 3 or (not accepted and lam > 1e3))
        if need:
            if njac >= max_jac or nsim + n > max_sim:
                stop = "budget"
                break
            J = fd_jacobian(fun, x, r, lo, hi, typ)
            nsim += n
            njac += 1
            fresh = True
            fails = 0
            broyden_steps = 0
            lam = min(max(lam, 1e-4), 1e2)
        elif fresh and fails >= 8:
            stop = "no decrease at a fresh Jacobian"
            break
    return FitResult(x, c, r, J, nsim, njac, converged, stop, time.process_time() - c0, hist)


class _Curve:
    """A small bounded nonlinear least-squares problem that records the points it is evaluated at."""

    def __init__(self, seed, n_par):
        rng = np.random.default_rng(seed)
        self.t = np.linspace(0.0, 3.0, 40)
        self.n = n_par
        self.true = rng.uniform(0.3, 1.5, n_par)
        self.y = self.model(self.true) + 0.01 * rng.standard_normal(self.t.size)
        self.points = []

    def model(self, x):
        out = np.zeros(self.t.size)
        for k in range(0, self.n - 1, 2):
            out += x[k] * np.exp(-x[k + 1] * self.t * (k + 1))
        if self.n % 2:
            out += np.sin(x[-1] * self.t)
        return out

    def __call__(self, x):
        self.points.append(np.array(x, float).tobytes())
        return (self.model(x) - self.y) / 0.01


def _same_fit(a, b):
    assert a.x.tobytes() == b.x.tobytes() and a.r.tobytes() == b.r.tobytes()
    assert np.float64(a.chi2).tobytes() == np.float64(b.chi2).tobytes()
    assert (a.J is None) == (b.J is None) and (a.J is None or a.J.tobytes() == b.J.tobytes())
    assert (a.nsim, a.njac, a.converged, a.stop) == (b.nsim, b.njac, b.converged, b.stop)
    assert np.array(a.history).tobytes() == np.array(b.history).tobytes()


@pytest.mark.parametrize("seed,n_par,max_jac", [(1, 3, 6), (2, 4, 6), (3, 5, 3), (4, 6, 12), (5, 2, 6)])
def test_lm_without_a_pause_is_build_2s_lm(seed, n_par, max_jac):
    """With speed-up B off, the fits run build 2's LM: the same points, residuals, Jacobian, counts and stop."""
    from agentview.fit.lm import lm

    a, b = _Curve(seed, n_par), _Curve(seed, n_par)
    x0 = np.full(n_par, 1.0)
    lo, hi, typ = np.full(n_par, 0.05), np.full(n_par, 3.0), np.ones(n_par)
    ra = lm(a, x0, lo, hi, typ, max_jac=max_jac)
    rb = _lm_build2(b, x0, lo, hi, typ, max_jac=max_jac)
    _same_fit(ra, rb)
    assert a.points == b.points


@pytest.mark.parametrize("seed,n_par,max_jac,pause", [(1, 3, 6, 2), (2, 4, 6, 1), (3, 5, 6, 3), (4, 6, 12, 2),
                                                      (6, 5, 6, 5), (7, 4, 2, 1), (1, 3, 6, 5)])
def test_a_paused_lm_resumes_exactly_where_it_stopped(seed, n_par, max_jac, pause):
    """Speed-up B pauses a single's LM before its (pause + 1)-th Jacobian. Resumed, it runs on exactly as if it had
    never stopped: the same points in the same order, the same result, counts and stop. A fit that ends inside the
    short round is returned finished, never paused."""
    from agentview.fit.lm import FitResult, PausedLM, lm

    ref, cur = _Curve(seed, n_par), _Curve(seed, n_par)
    x0 = np.full(n_par, 1.0)
    lo, hi, typ = np.full(n_par, 0.05), np.full(n_par, 3.0), np.ones(n_par)
    want = lm(ref, x0, lo, hi, typ, max_jac=max_jac)
    got = lm(cur, x0, lo, hi, typ, max_jac=max_jac, pause_jac=pause)
    if want.njac <= pause:
        assert isinstance(got, FitResult)
        _same_fit(got, want)
        return
    assert isinstance(got, PausedLM)
    assert got.njac == pause and len(got.jac_chi2) == pause and not got.done
    assert got.chi2 == float(got.r @ got.r) and got.chi2 <= got.jac_chi2[-1] <= got.jac_chi2[0]
    assert cur.points == ref.points[: len(cur.points)] and got.nsim == len(cur.points)
    res = got.resume()
    assert got.done
    _same_fit(res, want)
    assert cur.points == ref.points


def test_a_paused_station_fit_resumes_bit_identically():
    """The same on a real station (dev ops-f3-004, every fourth row), with a pump fault and the batched Jacobian."""
    from agentview.fit.lm import PausedLM, lm
    from agentview.fit.problem import Problem
    from agentview.model.faults import FaultInst, Hyp

    ctx, w = _station_ctx()
    w.set_rows("search", w.rows["search"]["sim"][::4])
    hyp = Hyp((FaultInst("wrong_impeller_or_trim", "P1"),))
    out = {}
    for pause in (None, 1):
        _fresh_memos(w)
        pr = Problem(w, hyp, ctx.ticket.vocab, "search")
        x0 = pr.x0.copy()
        x0[pr.names.index("f:wrong_impeller_or_trim@P1")] = 0.93
        res = lm(pr, x0, pr.lo, pr.hi, pr.typ, max_jac=3, pause_jac=pause)
        if pause:
            assert isinstance(res, PausedLM) and res.njac == 1
            res = res.resume()
        out[pause] = (res, pr.nsim)
    _same_fit(out[1][0], out[None][0])
    assert out[1][1] == out[None][1] == out[None][0].nsim


def _rule_search(worlds, uv=None, n=10000, k=20):
    """A real Search's short-round rule on stand-in fits. worlds: id -> ('fit', chi2) for a finished single,
    ('paused', chi2, [chi2 at each Jacobian], chi2 of the LM at the pause) for a paused one, or None (dropped);
    'none' -> chi2."""
    import time
    from types import SimpleNamespace

    from agentview.fit.search import HFit, PausedSingle, Search
    from agentview.model.faults import NONE, FaultInst, Hyp

    class World:
        rows = {"full": {"n": n}, "search": {"n": n}}

    class FakeSearch(Search):
        def __init__(self):
            self.ctx = SimpleNamespace(world={"wide": World()}, ticket=SimpleNamespace(pairs_allowed=True,
                                                                                       parsimony=True))
            self.uv, self.fits, self.budget, self.t0 = uv or {}, [], 1e9, time.process_time()
            self.none = HFit(hyp=NONE, mode="search", setting="wide", p={}, chi2=worlds["none"], n=n, k=k,
                             converged=True, stop="converged", nsim=1, njac=1, cpu=0.0)
            self.singles = {}
            for hid, spec in worlds.items():
                if hid == "none":
                    continue
                hyp = Hyp((FaultInst(*hid.split("@")),))
                if spec is None:
                    self.singles[hid] = None
                elif spec[0] == "fit":
                    self.singles[hid] = HFit(hyp=hyp, mode="search", setting="wide", p={}, chi2=spec[1], n=n, k=k + 1,
                                             converged=True, stop="converged", nsim=1, njac=1, cpu=0.0)
                else:
                    self.singles[hid] = PausedSingle(hyp=hyp, pr=None, lm=None, chi2=spec[1], n=n, k=k + 1,
                                                     njac=len(spec[2]), jac_chi2=list(spec[2]), lm_chi2=spec[3])

    return FakeSearch()


def test_the_short_round_rule():
    """Speed-up B's rule (AVMIN.md section 17g): after the short round a paused single goes on to its full budget when
    its chi2 is within twice the pair screen of the best (ln 10 + S, S = 25 + 0.1 chi2_best, both from the short
    round), or when, at the rate of its last Jacobian round, kept up for twice its remaining Jacobians, it could reach
    that screen or pass the fit check. Otherwise it stops; a finished single needs no decision."""
    from agentview.fit.search import SHORT_JAC, SINGLE_JAC

    assert (SHORT_JAC, SINGLE_JAC) == (2, 6)
    s = _rule_search({"none": 90000.0,
                      "throttled_valve": ("paused", 30000.0, [90000.0, 50000.0], 30000.5),  # the best
                      "leak": ("paused", 36000.0, [40000.0, 36001.0], 36000.5),  # in the screen, not moving
                      "pipe_scaling": ("paused", 40000.0, [41000.0, 40001.0], 40000.5),  # outside, not moving
                      "worn_pump@P1": ("paused", 60000.0, [200000.0, 120000.0], 60000.5),  # outside, moving fast
                      "air_entrainment@P1": ("paused", 45000.0, [50000.0, 46000.0], 45000.5),  # outside, too slow
                      "wrong_impeller_or_trim@P1": ("fit", 31000.0),  # finished inside the short round
                      "blocked_suction_strainer@P1": None})
    dec, summ = s.short_round_decisions()
    assert summ["best"] == 30000.0 and summ["S"] == pytest.approx(3025.0)
    assert summ["screen"] == pytest.approx(30000.0 + 2 * (4.6051702 + 3025.0))
    assert set(dec) == {"throttled_valve", "leak", "pipe_scaling", "worn_pump@P1", "air_entrainment@P1"}
    go = {k for k, d in dec.items() if d["continue"]}
    assert go == {"throttled_valve", "leak", "worn_pump@P1"}, dec
    assert dec["throttled_valve"]["reasons"] == ["screen"] and dec["leak"]["reasons"] == ["screen"]
    assert dec["worn_pump@P1"]["reasons"] == ["moving"]
    assert dec["pipe_scaling"]["reasons"] == [] and dec["air_entrainment@P1"]["reasons"] == []
    rho = 45000.5 / 46000.0
    assert dec["air_entrainment@P1"]["projected"] == pytest.approx(45000.0 * rho ** (2 * (SINGLE_JAC - 2)))
    # a world near the fit check (chi2_nu <= 1.5) goes on even outside the screen; a plateau beyond it stops
    s = _rule_search({"none": 50000.0, "leak": ("paused", 10500.0, [20000.0, 11000.0], 10500.5),
                      "throttled_valve": ("paused", 14000.0, [14100.0, 14001.0], 14000.5),
                      "pipe_scaling": ("paused", 16000.0, [16100.0, 16001.0], 16000.5)})
    dec, summ = s.short_round_decisions()
    assert summ["screen"] < 14000.0 < 1.5 * (10000 - 21) < 16000.0
    assert dec["throttled_valve"]["continue"] and dec["throttled_valve"]["reasons"] == ["fit_check"]
    assert not dec["pipe_scaling"]["continue"]
    # a UV-block train: the block's no-fault chi2 is added to every hydraulic single and never extrapolated; the best
    # may be the no-fault world with the UV fault, which a hydraulic single cannot join (pairs off)
    uv = {"wide": {"none": dict(chi2=5000.0, n=1000, p=3), "free": dict(chi2=1000.0, n=1000, p=4)}}
    s = _rule_search({"none": 20000.0, "leak": ("paused", 20500.0, [80000.0, 41000.0], 20500.5),
                      "pipe_scaling": ("paused", 21000.0, [21100.0, 21001.0], 21000.5)}, uv=uv)
    dec, summ = s.short_round_decisions()
    assert summ["best"] == 21000.0
    assert dec["leak"]["total"] == 25500.0 and dec["leak"]["reasons"] == ["moving"]
    assert dec["leak"]["projected"] == pytest.approx(5000.0 + 20500.0 * (20500.5 / 41000.0) ** 8)
    assert not dec["pipe_scaling"]["continue"]


def _short_round_search(monkeypatch, on, which=("wrong_impeller_or_trim@P1", "throttled_valve", "leak")):
    """A Search on dev ops-f3-004 (every fourth row) with a quick no-fault fit and three singles, stage A cut to 3
    Jacobians and the short round to 1, so the test runs in seconds."""
    import agentview.fit.search as S
    from agentview.fit.hypotheses import physical_singles
    from agentview.model.faults import NONE

    monkeypatch.setattr(S, "SINGLE_JAC", 3)
    monkeypatch.setattr(S, "SHORT_JAC", 1)
    ctx, w = _station_ctx()
    ctx.speedups = dict(ctx.speedups, short_singles=on)
    w.set_rows("search", w.rows["search"]["sim"][::4])
    real = physical_singles

    def few(world, ticket):
        singles, special, dropped = real(world, ticket)
        return [fi for fi in singles if fi.id in which], [], dropped

    monkeypatch.setattr(S, "physical_singles", few)
    s = S.Search(ctx, log=lambda m: None)
    s.none = s.fit(NONE, max_jac=2)
    s.fits.remove(s.none)
    return s


def _hf_bits(h):
    return (h.hyp.id, h.mode, h.constraint, np.float64(h.chi2).tobytes(), h.x.tobytes(), sorted(h.p.items()), h.nsim,
            h.njac, h.converged, h.stop, h.note, json.dumps(h.mags, sort_keys=True, default=str), h.at_bound,
            h.member, None if h.J is None else h.J.tobytes())


def test_the_short_round_continues_and_stops_singles_on_a_station(monkeypatch):
    """Speed-up B on a real station: every single's fit pauses after the short round; a continued single is then the
    very fit the uninterrupted search makes (same bits, counts and note), a stopped one keeps its short-round point,
    marked 'short round' (converged False: its chi2 is an upper bound) with its decision recorded, and the record
    keeps the singles in the same order. Resuming a stopped single later (the pair stage needs every single) gives
    the uninterrupted fit too. With the switch off no fit is ever paused."""
    import agentview.fit.lm as L
    import agentview.fit.search as S

    pauses = []
    real_lm = L.lm

    def spy(*a, **k):
        pauses.append(k.get("pause_jac"))
        return real_lm(*a, **k)

    monkeypatch.setattr(S, "lm", spy)
    off = _short_round_search(monkeypatch, False)
    off.fit_singles()
    assert off.short_round is None and set(pauses) == {None}
    ref = {k: _hf_bits(h) for k, h in off.singles.items()}
    assert [h.hyp.id for h in off.fits] == list(off.singles)
    pauses.clear()
    on = _short_round_search(monkeypatch, True)
    keep = {"wrong_impeller_or_trim@P1"}
    monkeypatch.setattr(S.Search, "short_round_decisions",
                        lambda self: ({k: {"continue": k in keep, "reasons": ["test"]}
                                       for k, v in self.singles.items() if isinstance(v, S.PausedSingle)},
                                      dict(best=0.0, S=0.0, screen=0.0)))
    on.fit_singles()
    assert 1 in pauses
    assert [h.hyp.id for h in on.fits] == list(off.singles) == list(on.singles)
    paused = {k for k, h in on.singles.items() if h.short}
    assert keep <= paused and len(paused) >= 2, paused
    for k, h in on.singles.items():
        if k in keep or k not in paused:
            assert _hf_bits(h) == ref[k], k
        else:
            assert h.stop == S.SHORT_STOP and not h.converged and h.short["stopped"] is True
            assert h.njac == 1 and h.short["reasons"] == ["test"]
            assert k in on.stopped
    assert on.short_round["stopped"] == sorted(paused - keep)
    # decision.json: the short round's record and each single's decision; with the switch off neither appears
    from agentview.decide.pipeline import _jsonable, hyp_table

    rows = {r["id"]: r for r in json.loads(json.dumps(hyp_table(on)))}
    assert {k for k, r in rows.items() if "short_round" in r} == paused
    assert all(rows[k]["short_round"]["stopped"] is (k not in keep) for k in paused)
    assert json.loads(json.dumps(_jsonable(on.short_round)))["continued"] == sorted(keep)
    assert not any("short_round" in r for r in hyp_table(off))
    # the pair stage needs every single: the stopped ones are resumed to their full budget, in place
    on.resume_stopped("test")
    assert not on.stopped and [h.hyp.id for h in on.fits] == list(off.singles)
    for k, h in on.singles.items():
        assert _hf_bits(h) == ref[k], k
        assert on.fits[list(on.singles).index(k)] is h


def test_a_stopped_single_outside_iso_2b_is_projected_and_evaluated_once(monkeypatch):
    """A fit's as-built pumps must lie inside ISO 9906 2B; a fit that leaves it is projected onto 2B and refitted
    (Search._fit_done). A single stopped after its short round is projected the same way but evaluated once, not
    refitted: one evaluation for its record plus one at the projected point, and the paused fit is left as it was."""
    import agentview.fit.search as S
    from agentview.model.faults import FaultInst

    s = _short_round_search(monkeypatch, True)
    v = s.single(FaultInst("wrong_impeller_or_trim", "P1"))
    assert isinstance(v, S.PausedSingle)
    i = v.pr.names.index("ab_f_h@P1")
    v.lm.x[i] = 1.10  # the snapshot only: the suspended fit keeps its own point
    nsim0 = v.pr.nsim
    hf = s._stop_single(v)
    assert hf.stop == S.SHORT_STOP and not hf.converged and hf.J is None
    assert all(hf.member.values()) and "evaluated there" in hf.note and "effect at range end" in hf.note
    assert hf.nsim == nsim0 + 2 and v.pr.nsim == nsim0 and np.isfinite(hf.chi2)
    assert hf.p["ab_f_h@P1"] < 1.10 and not v.lm.done


def test_the_pair_stage_gets_every_single_back(monkeypatch):
    """When the pair stage will run (no world passes the fit check after the short round, no parsimony sentence, or
    --pairs all), every stopped single is resumed before stage B, so the refits, the pair rule and the pair screen see
    the uninterrupted search's singles. When a world passes, the stopped singles stay stopped."""
    import agentview.fit.search as S

    for passes, pairs_all, want in ((True, False, False), (False, False, True), (True, True, True)):
        s = S.Search.__new__(S.Search)
        s.ctx = type("C", (), {"ticket": type("T", (), {"pairs_allowed": True})})()
        s.pairs_all = pairs_all
        s.pair_policy = lambda passes=passes: dict(fit_pairs=not passes)
        assert s.pairs_need_every_single() is want
    s.ctx.ticket.pairs_allowed = False
    s.pairs_all = True
    assert s.pairs_need_every_single() is False


# --------------------------------------------------------------- build 4, F1: the pair screen's evaluated value

PAIR_WHICH = ("wrong_impeller_or_trim@P1", "throttled_valve", "leak", "blocked_suction_strainer@P1")


def _pair_screen_search(monkeypatch, which=PAIR_WHICH, sensor="pressure_sensor_fault"):
    """A Search on dev ops-f3-004 (every fourth row): a quick no-fault fit, then the singles of ``which`` and of one
    sensor-fault name (stage A cut to 3 Jacobians, speed-up B off), ready for the pair screen. Seconds."""
    import agentview.fit.search as S
    from agentview.fit.hypotheses import physical_singles
    from agentview.model.faults import NONE

    monkeypatch.setattr(S, "SINGLE_JAC", 3)
    ctx, w = _station_ctx()
    ctx.speedups = dict(ctx.speedups, short_singles=False)
    w.set_rows("search", w.rows["search"]["sim"][::4])
    real = physical_singles

    def few(world, ticket):
        singles, special, dropped = real(world, ticket)
        return [fi for fi in singles if fi.id in which], [n for n in special if n == sensor], dropped

    monkeypatch.setattr(S, "physical_singles", few)
    s = S.Search(ctx, log=lambda m: None)
    s.none = s.fit(NONE, max_jac=2)
    s.fits.remove(s.none)
    s.fit_singles()
    s.pairs = {}
    return s


def _record_pair_fits(monkeypatch, s):
    """Record each pair fit's hypothesis, start and budget instead of fitting it (the screen is under test)."""
    from agentview.fit.search import HFit

    got = []

    def fake(hyp, mode="search", setting="wide", start=None, max_jac=12, **k):
        got.append((hyp, dict(start), max_jac))
        return HFit(hyp=hyp, mode=mode, setting=setting, p=dict(start), chi2=0.0, n=1, k=0, converged=False,
                    stop="test", nsim=0, njac=0, cpu=0.0)

    monkeypatch.setattr(s, "fit", fake)
    return got


def _pair_key(names):
    return "+".join(sorted(names))


def test_the_pair_screen_value_is_an_evaluated_chi2(monkeypatch):
    """F1 (build 4; RESULTS-AVMIN-FRESH2-2026-10-10 section 6.1). Every pair's screen value is the lower of its
    Gauss-Newton prediction (build 3's) and a scan: the pair's chi2 evaluated at the better single's optimum, with the
    other fault's first natural parameter on the singles' own 7-point grid (one evaluation for a sensor fault). Each
    scan point is a world of the pair and the grid holds the other fault's no-fault value, so the screen value is never
    above the lower of the two singles' chi2. It equals the Gauss-Newton prediction whenever that is lower, and the
    pair's fit starts from the point that gave it. The threshold, the top K and 'screened' use it; 'screened' and the
    'pair_screen' record carry both numbers. On the fresh block's two R1 draws the Gauss-Newton step from the union of
    the singles' optima was 100-200 x too high and screened the gold pair out; here one prediction is spoiled the same
    way and one is set below every evaluated point."""
    import agentview.fit.search as S
    from agentview.decide.pipeline import _jsonable
    from agentview.fit.problem import Problem

    s = _pair_screen_search(monkeypatch)
    singles = {h.hyp.faults[0].name: h for h in s.singles.values() if h is not None}
    assert len(singles) == 5 and "pressure_sensor_fault" in singles
    best = min(singles.values(), key=lambda h: h.chi2)  # the best single, so its pairs' scans are within the threshold
    assert s.total(best) <= s.total(s.none)
    partner = next(n for n in sorted(singles)
                   if n != best.hyp.faults[0].name and not singles[n].hyp.faults[0].is_sensor)
    spoil = _pair_key((best.hyp.faults[0].name, partner))
    low = next(_pair_key((a, b)) for a in sorted(singles) for b in sorted(singles)
               if a < b and _pair_key((a, b)) != spoil and "pressure_sensor_fault" not in (a, b))
    real = s.predict_pair
    gn_start = {}

    def predict(a, b):
        d = real(a, b)
        key = _pair_key(d["names"])
        if key == spoil:
            d["pred_total"] = 150.0 * d["pred_total"]  # the union step gone wrong, as on k13075 and k13099
        elif key == low:
            d["pred_total"] = 1.0  # a prediction below every evaluated point
        gn_start[key] = dict(d["start"])
        return d

    monkeypatch.setattr(s, "predict_pair", predict)
    monkeypatch.setattr(s, "slack", lambda: 0.0)  # a narrow threshold, so that some pairs are screened
    got = _record_pair_fits(monkeypatch, s)
    s.pair_stage()
    ps = s.pair_screen
    rows = {_pair_key(r["names"]): r for r in ps["pairs"]}
    assert len(rows) == 10 and ps["K"] == S.K_PAIRS and ps["scan_points"] == S.SCAN_POINTS == 7
    assert ps["threshold"] == pytest.approx(ps["best"] + 4.6051702)
    assert [r["rank"] for r in ps["pairs"]] == list(range(1, 11))
    assert [r["screen"] for r in ps["pairs"]] == sorted(r["screen"] for r in ps["pairs"])
    gn_top = {_pair_key(r["names"]) for r in sorted(ps["pairs"], key=lambda r: r["gauss_newton"])[:S.K_PAIRS]}
    for key, r in rows.items():
        a, b = (singles[n] for n in r["names"])
        better, other = (a, b) if a.chi2 <= b.chi2 else (b, a)
        lower = min(s.total(a), s.total(b))
        assert r["scan_at"] == better.hyp.id and r["better_single"] == s.total(better)
        assert r["screen"] == min(r["gauss_newton"], r["scan"]), key
        assert r["scan"] <= lower + 1e-9 * abs(lower), key  # an evaluated world of the pair: never above the singles
        if other.hyp.faults[0].is_sensor:
            assert r["scan_points"] == 1 and r["scan_param"] is None and r["scan_value"] is None
        else:
            assert r["scan_points"] == 7 and r["scan_param"] == other.hyp.faults[0].pname()
        assert r["start"] == ("gauss-newton" if r["gauss_newton"] <= r["scan"] else "scan"), key
        why = []
        if r["screen"] <= ps["threshold"]:
            why.append("threshold")
        if r["rank"] <= S.K_PAIRS:
            why.append("top_k")
        if key in gn_top:  # build 3's top K, by prediction
            why.append("top_k_gauss_newton")
        assert [c for c in r["chosen_by"] if c != "best_singles"] == why, key
        assert r["fitted"] == bool(r["chosen_by"])
    # the spoiled prediction no longer screens the pair out: its value is the scan's, and it is within the threshold
    r = rows[spoil]
    assert r["gauss_newton"] > 100.0 * r["scan"] and r["screen"] == r["scan"] and r["start"] == "scan"
    assert r["scan"] <= s.total(best) + 1e-9 * s.total(best) and "threshold" in r["chosen_by"] and r["fitted"]
    # a prediction below every evaluated point is the screen value, and the fit starts from its point
    r = rows[low]
    assert r["screen"] == r["gauss_newton"] < r["scan"] and r["start"] == "gauss-newton" and r["fitted"]
    # each fit starts from the point that gave its screen value, with the pair budget, in the screen's order
    w = s.ctx.world["wide"]
    assert sorted(_pair_key(h.names) for h, _, _ in got) == sorted(k for k, r in rows.items() if r["fitted"])
    for hyp, start, max_jac in got:
        key = _pair_key(hyp.names)
        r = rows[key]
        assert max_jac == 8 and hyp.id in s.pairs
        if r["start"] == "gauss-newton":
            assert start == gn_start[key]
            continue
        pr = Problem(w, hyp, s.ctx.ticket.vocab, "search")
        x = np.array([start[n] for n in pr.names])
        assert np.array_equal(np.clip(x, pr.lo, pr.hi), x)
        rv = pr.evaluate(x, keep=True)
        assert float(np.sum(rv[: rv.size - pr.last["pen"].size] ** 2)) * s.scale() == r["scan"]
        if r["scan_param"] is not None:
            assert start[r["scan_param"]] == r["scan_value"]
    # 'screened' carries both numbers; every pair not fitted is in it, and no other
    scr = {e["hyp"]: e for e in s.screened}
    assert set(scr) == {r["hyp"] for r in ps["pairs"] if not r["fitted"]} and scr
    for r in ps["pairs"]:
        if not r["fitted"]:
            e = scr[r["hyp"]]
            assert (e["pred_chi2"], e["scan_chi2"], e["screen_chi2"], e["reason"]) == (
                r["gauss_newton"], r["scan"], r["screen"], "pair screen")
    assert ps["scan_evaluations"] == sum(r["scan_points"] for r in ps["pairs"])
    assert "min(Gauss-Newton prediction, scan)" in ps["rule"]
    back = json.loads(json.dumps(_jsonable(ps)))
    assert back["pairs"][0]["hyp"] == ps["pairs"][0]["hyp"]
    # a second run of the pair stage (decide --pairs all after the screened run) starts a fresh record
    s.pair_stage(all_pairs=True)
    assert s.screened == [] and all(r["fitted"] and "all_pairs" in r["chosen_by"] for r in s.pair_screen["pairs"])


def test_the_pair_scan_goes_through_the_stacked_solve_and_changes_no_number(monkeypatch):
    """F1's scan points are solved in one stacked station solve per pair when speed-up A is on (the entry point the
    Jacobians use, model.stationbatch; one evaluation alone needs no stack), and one simulate_station call per point
    when it is off. The screen's numbers, its choice and each fit's start are the same bits either way."""
    import agentview.fit.search as S
    from agentview.decide.pipeline import _jsonable

    s = _pair_screen_search(monkeypatch, which=("wrong_impeller_or_trim@P1", "leak"))
    w = s.ctx.world["wide"]
    batches = _spy_batches(monkeypatch)
    calls = _count_station_solves(monkeypatch)
    got = {}
    for on in (True, False):
        w.batch_jacobian = on
        _fresh_memos(w)
        nb, nc = len(batches), len(calls)
        chosen = s.screen_pairs()
        rec = {k: v for k, v in _jsonable(s.pair_screen).items() if k != "cpu_s"}
        got[on] = (json.dumps(rec, sort_keys=True), [(d["hyp"].id, sorted(d["start"].items())) for d in chosen],
                   [n for n, _ in batches[nb:]], len(calls) - nc)
    assert got[True][:2] == got[False][:2]
    multi = [r for r in s.pair_screen["pairs"] if r["scan_points"] > 1]
    assert multi and len(got[True][2]) == len(multi) and all(1 < n <= S.SCAN_POINTS for n in got[True][2])
    assert got[False][2] == []
    # the same solves either way: on, a pair's scan points are one stacked call (a point that repeats a recent solve,
    # such as the Gauss-Newton union point, is reused from the memo in both paths); off, one call each
    assert sum(got[True][2]) + got[True][3] == got[False][3]
    assert got[False][3] <= s.pair_screen["scan_evaluations"] + len(s.pair_screen["pairs"])


def test_the_pair_screen_still_fits_every_pair_build_3_fitted(monkeypatch):
    """F1 keeps build 3's top K by Gauss-Newton prediction as a route of its own (review of build 4). With the scan,
    every pair whose better single lies inside the threshold has a screen value inside it too, so the top K by screen
    value adds nothing once K pairs are inside; build 3's top K by prediction caught pairs predicted low but above the
    threshold (k13075: 3 such pairs, k13091: 1, k13099: 3). Here 14 of 15 pairs are inside the threshold by their scan,
    and the one outside it has the lowest prediction of all: it is still fitted ('top_k_gauss_newton'), from the point
    that gave its screen value. The chosen set holds build 3's (threshold by prediction, top K by prediction, the
    pairs of the 4 best singles)."""
    import agentview.fit.search as S
    from agentview.model.faults import Hyp

    tot = {"leak": 10000.0, "pipe_scaling": 10500.0, "throttled_valve": 11000.0, "worn_pump@P1": 11020.0,
           "air_entrainment@P1": 30000.0, "check_valve_passing@P2": 31000.0}
    s = _f2_search({"none": 200000.0, **{k: dict(traj=[(c, 1.0, "converged")]) for k, c in tot.items()}})
    lone = "air_entrainment+check_valve_passing"

    def predict(a, b):
        hyp = Hyp(tuple(sorted(a.hyp.faults + b.hyp.faults, key=lambda f: f.name)))
        key = "+".join(hyp.names)
        pt = 12000.0 if key == lone else 1.0e6 + s.total(a) + s.total(b)  # build 3's predictions: all far off but one
        return dict(hyp=hyp, names=hyp.names, pred=pt, pred_total=pt, union=0.0, start=dict(a.p, _from="gn"))

    def scan(better, other):
        t = s.total(better)  # the no-fault point of the other fault: the better single itself
        return dict(total=t, chi2=t, param=None, value=None, points=1, start=dict(better.p, _from="scan"))

    monkeypatch.setattr(s, "predict_pair", predict)
    monkeypatch.setattr(s, "scan_pair", scan)
    chosen = s.screen_pairs()
    ps = s.pair_screen
    rows = {"+".join(r["names"]): r for r in ps["pairs"]}
    assert len(rows) == 15 and ps["threshold"] == pytest.approx(10000.0 + 4.6051702 + 25.0 + 1000.0)
    assert sum(r["screen"] <= ps["threshold"] for r in rows.values()) == 14
    r = rows[lone]
    assert r["screen"] == 12000.0 > ps["threshold"] and r["rank"] == 15 and r["start"] == "gauss-newton"
    assert r["chosen_by"] == ["top_k_gauss_newton"] and r["fitted"]
    assert next(d for d in chosen if "+".join(d["names"]) == lone)["start"]["_from"] == "gn"
    # build 3's choice, from the same predictions, is inside the chosen set
    gn = sorted(rows.values(), key=lambda x: x["gauss_newton"])
    top4 = {"leak", "pipe_scaling", "throttled_valve", "worn_pump"}
    b3 = {x["hyp"] for x in gn if x["gauss_newton"] <= ps["threshold"]} | {x["hyp"] for x in gn[:S.K_PAIRS]}
    b3 |= {x["hyp"] for x in gn if set(x["names"]) <= top4}
    assert b3 <= {x["hyp"] for x in rows.values() if x["fitted"]}
    assert all(("top_k_gauss_newton" in x["chosen_by"]) == (x in gn[:S.K_PAIRS]) for x in rows.values())
    assert s.screened == [] and ps["chosen"] == 15


CALIB_R1_GOLD = [(13099, "blocked_suction_strainer@P1+wrong_impeller_or_trim@P1"), (13075, "leak+worn_pump@P1")]


@pytest.mark.slow
@pytest.mark.parametrize("k, gold", CALIB_R1_GOLD, ids=[f"k{k}" for k, _ in CALIB_R1_GOLD])
def test_the_pair_screen_keeps_the_gold_pair_on_the_fresh_r1_draws(monkeypatch, k, gold):
    """F1's regression check on the two fresh-block draws whose R1 came from the pair screen (RESULTS-AVMIN-FRESH2
    section 4.1; development draws). None and the singles run as decide runs them (both speed-ups on), then the pair
    screen alone; no pair is fitted. In build 3 the gold's pair was screened out (Gauss-Newton prediction 4,488,939,
    rank 7 of 66, on k13099; 2,318,276, rank 12 of 66, on k13075). Now it must be among the pairs to fit, with its
    screen value from the scan. The gold is named here only as the expected answer; AV-min reads the bundle only.
    CPU: about 100 s on k13099; about 500 s on k13075 (its singles alone took about 420 s)."""
    bdir = os.path.join(CALIB, f"k{k}", "r1")
    if not os.path.isdir(bdir):
        pytest.skip("fresh-block bundles not present")
    import agentview.fit.search as S
    from agentview.decide.context import Context
    from agentview.parse.bundle import read_bundle

    monkeypatch.setattr(S.Search, "fit_pairs", lambda self, chosen: None)
    ctx = Context(read_bundle(bdir), settings=("wide",))
    assert ctx.speedups == {"batch_jacobian": True, "short_singles": True}
    s = S.Search(ctx, log=lambda m: None)
    s.run()
    assert s.pair_rule["fit_pairs"] and s.pair_screen is not None
    rows = {r["hyp"]: r for r in s.pair_screen["pairs"]}
    r = rows[gold]
    ps = s.pair_screen
    print(f"\nk{k}: gold pair rank {r['rank']} of {len(rows)}; screen {r['screen']:.1f} from the {r['start']} "
          f"({r['scan_param']} = {r['scan_value']} at the {r['scan_at']} optimum); "
          f"Gauss-Newton {r['gauss_newton']:.1f}; "
          f"best single {ps['best']:.1f}, threshold {ps['threshold']:.1f}; {ps['chosen']} of {len(rows)} pairs to fit; "
          f"screen {ps['cpu_s']:.0f} CPU-s, {ps['scan_evaluations']} scan evaluations; search {s.cpu():.0f} CPU-s")
    for x in ps["pairs"][:15]:
        print(f"  {x['rank']:2d} {x['hyp']}: screen {x['screen']:.1f} (GN {x['gauss_newton']}, scan {x['scan']}) "
              f"{x['chosen_by']}")
    assert r["fitted"] and "threshold" in r["chosen_by"], r
    assert r["start"] == "scan" and r["screen"] == r["scan"] < r["gauss_newton"], r
    assert r["scan"] < min(x["better_single"] for x in rows.values())
    assert gold not in {e["hyp"] for e in s.screened}


# ------------------------------------------------- build 4, F2: a passing single is never dropped by the refinement
# screen. Fresh block k13064 (RESULTS-AVMIN-FRESH2-2026-10-10 section 4.2): the trim single passed the fit check
# (chi2_nu 1.095) but stopped on its stage-A budget 206 above stage B's screen, so it got no refinement, no second
# start and no boundary refit, and no trim world reached the class table. Continued to convergence it fits better than
# the best world of the run.

F2_VOCAB = dict(blocked_suction_strainer=(0.3, 0.0, 3.0), throttled_valve=(20.0, 0.0, 80.0),
                low_suction_level=(0.5, 0.0, 3.0))


def _f2_search(spec, n=10000, k=10, curv=1000.0, parsimony=True):
    """A real Search (its stage B, second starts, totals, slack, pair rule, class stage and full pass) on a stand-in
    station with simulated fits. spec: 'none' -> chi2; a fault id -> dict(traj=[(chi2, magnitude, stop), ...]) where
    traj[0] is the single's stage-A record and traj[i] what an 8-Jacobian refit started from traj[i - 1]'s point and
    Jacobian returns (stage B's pass, or F2's round i), and optionally second=(chi2, magnitude, stop) for its second
    start (default: 50 worse, stopped on its budget). A boundary refit or a full-pass refit starts from a world and puts
    the fault at the magnitude its bounds allow, at chi2 + curv x (shift)^2. Every fit is recorded in s.calls."""
    import time
    from types import SimpleNamespace

    from agentview.fit.search import HFit, Search
    from agentview.model.faults import NONE, FaultInst, Hyp
    from agentview.parse.ticket import VocabRow

    vocab = {k_: VocabRow(k_, "", a, lo, hi, "") for k_, (a, lo, hi) in F2_VOCAB.items()}

    def nat(name, m):
        return 1.0 - m / 100.0 if name == "throttled_valve" else m

    def mag(name, x):
        return 100.0 * (1.0 - x) if name == "throttled_valve" else x

    class World:
        archetype, stride, obs_by = "station", 1, {}
        rows = {"full": {"n": n}, "search": {"n": n}}

        def nuisance(self):
            return []

    def world(hyp, chi2, m, stop, r, setting="wide", constraint="free", bounds=({}, {})):
        p, mags = {"_r": r, "_chi2": chi2, "_m": m}, {}
        for fi in hyp.faults:
            p[fi.pname()] = nat(fi.name, m)
            mags[fi.id] = m
        return HFit(hyp=hyp, mode="search", setting=setting, p=p, chi2=chi2, n=n, k=k if not hyp.faults else k + 1,
                    converged=stop == "converged", stop=stop, nsim=1, njac=1, cpu=0.0, mags=mags,
                    J=np.full((3, 2), float(chi2)), constraint=constraint, bounds=(dict(bounds[0]), dict(bounds[1])))

    class FakeSearch(Search):
        def __init__(self):
            self.ctx = SimpleNamespace(ticket=SimpleNamespace(vocab=vocab, allowed=list(vocab), excluded={},
                                                              pairs_allowed=True, parsimony=parsimony),
                                       world={"wide": World(), "narrow": World()}, counts={})
            self.uv, self.fits, self.calls, self.budget, self.t0 = {}, [], [], 1e9, time.process_time()
            self.log, self.seed_bytes, self.dropped, self.screened = (lambda msg: None), b"f2", [], []
            self.passing, self.protected, self.pair_screen, self.short_round, self.stopped = None, [], None, None, {}
            self.none = world(NONE, spec["none"], 0.0, "converged", 0)
            self.fits.append(self.none)
            self.singles = {}
            for hid, sp in spec.items():
                if hid == "none":
                    continue
                c, m, stop = sp["traj"][0]
                self.singles[hid] = world(Hyp((FaultInst(*hid.split("@")),)), c, m, stop, 0)
                self.fits.append(self.singles[hid])

        def fit(self, hyp, mode="search", setting="wide", start=None, max_jac=12, fault_bounds=None,
                sensor_bounds=None, nuisance_bounds=None, constraint="free", J0=None):
            start = dict(start or {})
            self.calls.append(dict(id=hyp.id, constraint=constraint, max_jac=max_jac, setting=setting,
                                   start_round=start.get("_r"), J0=None if J0 is None else float(J0[0, 0])))
            fb = dict(fault_bounds or {})
            if constraint != "free" or max_jac == 4:  # a boundary refit, or a refit of the full pass
                fi = hyp.faults[0]
                a, z = fb.get(fi.pname(), (-np.inf, np.inf))
                m = mag(fi.name, min(max(start[fi.pname()], a), z))
                c = start["_chi2"] + curv * (m - start["_m"]) ** 2
                hf = world(hyp, c, m, "converged", -1, setting, constraint, (fb, sensor_bounds or {}))
            elif max_jac == 6:  # a second start
                c0, m0 = start["_chi2"], start["_m"]
                c, m, stop = spec[hyp.id].get("second", (c0 + 50.0, m0, "budget"))
                hf = world(hyp, c, m, stop, -2, setting)
            else:  # an 8-Jacobian refit from start: stage B's pass, or F2's next round
                assert max_jac == 8 and mode == "search", (hyp.id, max_jac, mode)
                r = start["_r"] + 1
                c, m, stop = spec[hyp.id]["traj"][r]
                hf = world(hyp, c, m, stop, r, setting)
            self.fits.append(hf)
            return hf

        def evaluate_at(self, hf, fault_bounds=None, sensor_bounds=None, constraint="free", note=""):
            fi = hf.hyp.faults[0]
            a, z = (fault_bounds or {}).get(fi.pname(), (-np.inf, np.inf))
            m = mag(fi.name, min(max(hf.p[fi.pname()], a), z))
            h2 = world(hf.hyp, hf.chi2, m, "twin", -3, hf.setting, constraint, (fault_bounds or {}, {}))
            h2.converged = False
            self.fits.append(h2)
            return h2

    return FakeSearch()


BSS1, BSS2, TV, LSL = ("blocked_suction_strainer@P1", "blocked_suction_strainer@P2", "throttled_valve",
                       "low_suction_level")


def _f2_calls(s, hid):
    return [c for c in s.calls if c["id"] == hid]


def test_a_passing_single_outside_the_refinement_screen_is_refined_and_gets_its_boundary_refit():
    """F2 (build 4; RESULTS-AVMIN-FRESH2-2026-10-10 section 6.1). A single whose stage-A record passes the fit check
    (chi2_nu <= T_fit) but lies outside stage B's screen (ln 10 + S above the best) is not dropped: it is refined in
    rounds of 8 Jacobians, each round starting where the last ended (its point and its last Jacobian, even when that
    round fitted worse, as on k13064), until a round stops for any reason other than its budget; its record keeps the
    lowest chi2. It then gets a second start, and its class its boundary refit, whatever its distance from the best.
    A single that fails the fit check outside the screen is left as build 3 left it. The full pass keeps its rule."""
    from agentview.decide.pipeline import _jsonable, class_stage, full_pass, hyp_table
    from agentview.fit.classes import class_table
    from agentview.fit.search import F2_JAC, F2_ROUNDS

    assert (F2_JAC, F2_ROUNDS) == (8, 4)
    s = _f2_search({"none": 200000.0,
                    TV: dict(traj=[(10000.0, 25.0, "budget"), (9990.0, 25.5, "converged")]),  # the best; stage B
                    BSS1: dict(traj=[(12000.0, 0.5, "budget"), (12500.0, 0.6, "budget"), (9950.0, 0.8, "budget"),
                                     (9900.0, 0.85, "converged")]),  # passes, outside: k13064's trim
                    BSS2: dict(traj=[(13000.0, 0.2, "converged")], second=(12900.0, 0.21, "budget")),  # passes, outside
                    LSL: dict(traj=[(150000.0, 1.0, "budget")])})  # fails the fit check, outside
    lim = 10000.0 + 4.6051702 + 25.0 + 0.1 * 10000.0
    assert s.total_nu(s.singles[BSS2]) <= 1.5 < s.total_nu(s.singles[LSL]) and 13000.0 > 12000.0 > lim
    s.refine_competitive()
    # stage B as in build 3: the in-screen single, one 8-Jacobian pass from its stage-A record
    assert [(c["max_jac"], c["start_round"]) for c in _f2_calls(s, TV)][:1] == [(8, 0)]
    # F2: three rounds, each from the last round's point and Jacobian (round 1 fitted worse than stage A), stopping
    # when a round converged; the record is the lowest of stage A and the rounds
    rounds = [c for c in _f2_calls(s, BSS1) if c["max_jac"] == 8]
    assert [(c["start_round"], c["J0"]) for c in rounds] == [(0, 12000.0), (1, 12500.0), (2, 9950.0)]
    h = s.singles[BSS1]
    assert (h.chi2, h.stop, h.converged, h.mags[BSS1]) == (9900.0, "converged", True, 0.85)
    assert "F2" in h.note and "3 rounds" in h.note
    assert [f.chi2 for f in s.fits if f.hyp.id == BSS1 and f.constraint == "free" and f.p["_r"] >= 0] == [9900.0]
    # a converged passing single outside the screen needs no round; both get a second start; the failing one nothing
    assert not [c for c in _f2_calls(s, BSS2) if c["max_jac"] == 8]
    assert [c["max_jac"] for c in _f2_calls(s, BSS2)] == [6] and s.singles[BSS2].chi2 == 12900.0
    assert [c["max_jac"] for c in _f2_calls(s, BSS1)].count(6) == 1  # its own (F2), although it is the best now
    assert _f2_calls(s, LSL) == []
    # the record (decision.json 'passing_singles')
    rec = json.loads(json.dumps(_jsonable(s.passing)))
    assert rec["screen"] == pytest.approx(lim) and rec["T_fit"] == 1.5 and "F2" in rec["rule"]
    assert {r["id"]: r["inside_screen"] for r in rec["passing"]} == {TV: True, BSS1: False, BSS2: False}
    ref = {r["id"]: r for r in rec["refined"]}
    assert list(ref) == [BSS1, BSS2] == s.protected
    assert [x["total"] for x in ref[BSS1]["rounds"]] == [12500.0, 9950.0, 9900.0]
    assert ref[BSS1]["kept"] == "round 3" and ref[BSS1]["stage_a"]["total"] == 12000.0
    assert ref[BSS1]["ended"] == "converged" and ref[BSS1]["second_start"]["by"] == "F2"
    assert ref[BSS2]["rounds"] == [] and ref[BSS2]["kept"] == "stage A"
    assert ref[BSS2]["second_start"]["by"] == "F2" and ref[BSS2]["second_start"]["improved"] is True
    # the class stage: the boundary refit of each protected single's class, whatever its distance from the best
    s.pair_rule = s.pair_policy()
    assert s.pair_rule["fit_pairs"] is False
    cands, S = class_stage(s)
    bnd = {(c["id"], c["constraint"]) for c in s.calls if c["constraint"] != "free"}
    assert (BSS1, "sub:blocked_suction_strainer") in bnd  # inside the screen anyway (now the best)
    assert (BSS2, "present:blocked_suction_strainer") in bnd  # 12,900, far outside: F2 alone
    assert not any(c["id"] == LSL for c in s.calls)
    far = [f for f in s.fits if f.hyp.id == BSS2 and f.constraint.startswith("present:")]
    assert far and "F2" in far[0].note and rec["refined"]
    assert s.passing["boundary_refits"] == [far[0].id]
    # the full pass keeps its own rule: the far protected world does not enter it
    full = full_pass(s, cands, S, ("wide",))
    assert not any(c.hyd is s.singles[BSS2] for c in full["wide"])
    assert ("blocked_suction_strainer",) in class_table(full["wide"], "ticket")
    rows = [r for r in hyp_table(s) if r["id"] == BSS1 and "F2" in r["note"]]  # the kept round and its second start
    assert [r["chi2"] for r in rows if "refined in" in r["note"]] == [9900.0]
    assert [r["note"] for r in rows if "refined in" not in r["note"]] == ["second start 1 (F2)"]


@pytest.mark.parametrize("case", ["cap", "other stop", "all worse", "stall"])
def test_f2_rounds_stop_at_convergence_another_stop_a_stall_or_the_cap(case):
    """F2's rounds end when a round stops for any reason other than its Jacobian budget (converged, or no decrease at
    a fresh Jacobian: a further round from the same point would repeat it), when a round changes the chi2 by less than
    the LM's own convergence threshold (0.02; on fresh-block k13072 the air single's as-built was projected back onto
    ISO 9906 2B to the same point every round, 24,650.610, .619, .620, .620), or after F2_ROUNDS rounds. When every
    round fits worse than stage A, the stage-A record stays, once, in the record and in the singles."""
    from agentview.fit.lm import CONV_DCHI2
    from agentview.fit.search import F2_ROUNDS

    traj = {"cap": [(12000.0 - 10.0 * i, 0.5, "budget") for i in range(F2_ROUNDS + 3)],
            "other stop": [(12000.0, 0.5, "budget"), (11900.0, 0.5, "no decrease at a fresh Jacobian"),
                           (11000.0, 0.5, "converged")],
            "all worse": [(12000.0, 0.5, "budget"), (12500.0, 0.5, "budget"), (12400.0, 0.5, "converged")],
            "stall": [(12000.0, 0.5, "budget"), (11994.86, 0.5, "budget"), (11994.86 + 0.5 * CONV_DCHI2, 0.5, "budget"),
                      (11000.0, 0.5, "converged")]}[case]
    s = _f2_search({"none": 200000.0, TV: dict(traj=[(10000.0, 25.0, "converged")]), BSS1: dict(traj=traj)})
    a = s.singles[BSS1]
    s.refine_competitive()
    n = [c["max_jac"] for c in _f2_calls(s, BSS1)].count(8)
    h = s.singles[BSS1]
    ref = s.passing["refined"][0]
    if case == "cap":
        assert n == F2_ROUNDS and h.chi2 == traj[F2_ROUNDS][0] and ref["ended"] == "budget"
        assert ref["kept"] == f"round {F2_ROUNDS}"
    elif case == "other stop":
        assert n == 1 and h.chi2 == 11900.0 and ref["ended"] == "no decrease at a fresh Jacobian"
        assert ref["stalled"] is False
    elif case == "stall":
        assert n == 2 and h.chi2 == 11994.86 and ref["kept"] == "round 1" and ref["stalled"] is True
        assert ref["ended"] == "budget"
    else:
        assert n == 2 and h is a and ref["kept"] == "stage A" and ref["ended"] == "converged"
        assert [f for f in s.fits if f is a] == [a]
        assert [f.chi2 for f in s.fits if f.hyp.id == BSS1 and f.constraint == "free" and f.p["_r"] >= 0] == [12000.0]


def test_f2_keeps_the_single_on_record_when_the_cpu_budget_runs_out():
    """When the CPU budget runs out between F2's rounds (R4), the single's lowest record so far stays in the record
    (decision.json 'hypotheses' is written from self.fits on R4) and in the singles, as stage B leaves its single."""
    from agentview.errors import BudgetExceeded

    s = _f2_search({"none": 200000.0, TV: dict(traj=[(10000.0, 25.0, "converged")]),
                    BSS1: dict(traj=[(12000.0, 0.5, "budget"), (11000.0, 0.5, "budget"), (10500.0, 0.5, "budget")])})
    real = s.check_budget

    def budget(stage):
        if "F2" in stage and len(s.passing["refined"][0]["rounds"]) == 1:
            raise BudgetExceeded("test")
        return real(stage)

    s.check_budget = budget
    with pytest.raises(BudgetExceeded):
        s.refine_competitive()
    h = s.singles[BSS1]
    assert h.chi2 == 11000.0 and [f for f in s.fits if f.hyp.id == BSS1] == [h]


F2_SPEC = {"none": 200000.0,
           TV: dict(traj=[(10000.0, 25.0, "budget"), (9990.0, 25.5, "converged")]),
           BSS1: dict(traj=[(12000.0, 0.5, "budget"), (12500.0, 0.6, "budget"), (9950.0, 0.8, "budget"),
                            (9900.0, 0.85, "converged")]),
           LSL: dict(traj=[(150000.0, 1.0, "budget")])}


def test_f2_and_the_pair_stage(monkeypatch):
    """F2 and F1. F2 acts only when a single passes the fit check; with a parsimony sentence that switches the pair
    stage off, so F1's pair screen and F2 never act on the same draw. Without a parsimony sentence (or with --pairs
    all) the pair stage runs after F2, and its screen takes each fault name's best single as it stands: F2's refined
    world (its point, chi2 and Jacobian), and the best of none and the singles that F2 lowered."""
    from agentview.model.faults import Hyp

    s = _f2_search(F2_SPEC)
    s.refine_competitive()
    assert s.protected == [BSS1] and s.pair_policy()["fit_pairs"] is False
    s = _f2_search(F2_SPEC, parsimony=False)
    s.refine_competitive()
    assert s.protected == [BSS1] and s.pair_policy()["fit_pairs"] is True
    refined = s.singles[BSS1]
    assert refined.chi2 == 9900.0 and "F2" in refined.note
    seen = []

    def predict(a, b):
        seen.append((a, b))
        hyp = Hyp(tuple(sorted(a.hyp.faults + b.hyp.faults, key=lambda f: f.name)))
        return dict(hyp=hyp, names=hyp.names, pred=0.0, pred_total=s.total(a) + s.total(b), union=0.0,
                    start=dict(a.p))

    monkeypatch.setattr(s, "predict_pair", predict)
    monkeypatch.setattr(s, "scan_pair", lambda better, other: None)
    s.screen_pairs()
    used = {id(h) for pair in seen for h in pair}
    assert id(refined) in used and s.pair_screen["best"] == 9900.0
    assert s.pair_screen["threshold"] == pytest.approx(9900.0 + 4.6051702 + 25.0 + 990.0)


def _refine_build3(self):
    """Build 3's Search.refine_competitive, verbatim (bc70aa3): the reference for F2's 'nothing changes' test."""
    from agentview.fit.search import MARGIN

    best = self.best_single_total()
    S = self.slack()
    for key, hf in list(self.singles.items()):
        if hf is None:
            continue
        if self.total(hf) <= best + MARGIN["ln10"] + S and not hf.converged:
            self.check_budget("refine")
            self.fits.remove(hf)
            h2 = self.fit(hf.hyp, start=hf.p, max_jac=8, J0=hf.J)
            if h2.chi2 > hf.chi2:
                self.fits.remove(h2)
                self.fits.append(hf)
                h2 = hf
            self.singles[key] = h2
            self.log(f"  refine {h2.hyp.id}: chi2 {h2.chi2:.1f} ({h2.stop})")
    # second starts (Latin hypercube on the nuisances, seeded by the bundle bytes and the hypothesis id)
    best = self.best_single_total()
    comp = sorted([h for h in self.singles.values()
                   if h is not None and self.total(h) <= best + MARGIN["ln10"] + S], key=lambda h: h.chi2)[:3]
    for hf in comp:
        self.check_budget("second starts")
        for j, st in enumerate(self.lhs_starts(hf, 1)):
            h2 = self.fit(hf.hyp, start=st, max_jac=6)
            h2.note = f"second start {j + 1}"
            if h2.chi2 < hf.chi2 - 1e-6:
                self.log(f"  second start improved {hf.hyp.id}: {hf.chi2:.1f} -> {h2.chi2:.1f}")
                self.singles[hf.hyp.id] = h2
                hf = h2


def test_without_a_passing_single_outside_the_screen_the_search_is_build_3s():
    """F2 changes nothing unless a passing single lies outside stage B's screen: with passing singles inside it only,
    and failing ones outside, every fit (order, starts, budgets, Jacobians), every record and the class stage are
    build 3's. The new 'passing_singles' record lists the passing singles and refines none."""
    from agentview.decide.pipeline import class_stage, full_pass

    spec = {"none": 200000.0,
            TV: dict(traj=[(10000.0, 25.0, "budget"), (9990.0, 25.5, "converged")]),
            BSS1: dict(traj=[(10500.0, 0.5, "budget"), (10400.0, 0.55, "budget")], second=(10300.0, 0.56, "budget")),
            BSS2: dict(traj=[(16000.0, 0.2, "budget")]),  # outside, fails the fit check (16,000 > 1.5 x 9,989)
            LSL: dict(traj=[(150000.0, 1.0, "budget")])}
    out = []
    for build3 in (True, False):
        s = _f2_search(spec)
        if build3:
            _refine_build3(s)
        else:
            s.refine_competitive()
        s.pair_rule = s.pair_policy()
        cands, S = class_stage(s)
        full_pass(s, cands, S, ("wide",))
        out.append((s.calls, [(f.id, f.chi2, f.stop, f.note, f.p.get("_r")) for f in s.fits],
                    {k: (h.chi2, h.note) for k, h in s.singles.items()}))
        if not build3:
            assert s.protected == [] and s.passing["refined"] == []
            assert [r["id"] for r in s.passing["passing"]] == [TV, BSS1]
            assert all(r["inside_screen"] for r in s.passing["passing"])
    assert out[0] == out[1]


def test_f2_leaves_the_other_singles_second_starts_as_build_3_chose_them():
    """When F2's rounds lower the best (k13064: from the air single's 22,247.7 to the trim's 21,959.0), the three best
    singles for the second starts are still chosen as build 3 chose them: after stage B, before F2's rounds (review of
    build 4). So a refined single never takes one of their places, and a single near the old screen's edge keeps the
    second start build 3 gave it; the refined single gets its own (F2). Every fit of the other singles is build 3's."""
    BSS3_ = "blocked_suction_strainer@P3"
    spec = {"none": 200000.0,
            TV: dict(traj=[(10000.0, 25.0, "budget"), (9990.0, 25.5, "converged")]),
            BSS1: dict(traj=[(12000.0, 0.5, "budget"), (12500.0, 0.6, "budget"), (9950.0, 0.8, "budget"),
                             (9500.0, 0.85, "converged")]),  # k13064's trim: refined to the best
            BSS3_: dict(traj=[(10950.0, 0.5, "converged")]),  # inside build 3's screen (11,019.6), not F2's (10,529.6)
            LSL: dict(traj=[(150000.0, 1.0, "budget")])}
    out = {}
    for build3 in (True, False):
        s = _f2_search(spec)
        if build3:
            _refine_build3(s)
        else:
            s.refine_competitive()
        out[build3] = s
    s3, s4 = out[True], out[False]
    assert s4.protected == [BSS1] and s4.singles[BSS1].chi2 == 9500.0
    seconds = {build3: [c["id"] for c in s.calls if c["max_jac"] == 6] for build3, s in out.items()}
    assert seconds[True] == [TV, BSS3_]  # build 3: the three best within the screen (only two there)
    assert seconds[False] == [TV, BSS3_, BSS1]  # the same, then F2's own
    others = [c for c in s4.calls if c["id"] != BSS1]
    assert others == s3.calls
    assert s4.passing["refined"][0]["second_start"]["by"] == "F2"


def test_the_short_round_never_stops_a_single_that_passes_the_fit_check():
    """A property check of speed-up B's rule (Search.short_round_decisions, unchanged since build 3): a paused single
    whose short-round chi2 already passes the fit check always goes on, because its extrapolation can only be lower.
    It follows from the rule's algebra, so it cannot fail through F2 and is not evidence about F2 (review of build 4).
    The direction that matters for F2's list, a single that B stops because its projection misses but that would pass
    by the end of its stage A, is B's known risk; no test covers it (AVMIN.md section 17h, F2, 'The speed-ups')."""
    rng = np.random.default_rng(13064)
    n, k = 10000, 20
    limit = 1.5 * (n - (k + 1))
    for _ in range(200):
        worlds = {"none": 400000.0}
        for name in ("leak", "pipe_scaling", "throttled_valve", "worn_pump@P1", "air_entrainment@P1"):
            c = float(rng.uniform(0.3, 1.0) * limit) if rng.random() < 0.5 else float(rng.uniform(1.0, 30.0) * limit)
            first = c * float(rng.uniform(1.0, 50.0))
            worlds[name] = ("paused", c, [first, c * float(rng.uniform(1.0, 1.5))], c + 0.5)
        s = _rule_search(worlds, n=n, k=k)
        dec, _ = s.short_round_decisions()
        for key, d in dec.items():
            if d["total"] / (n - (k + 1)) <= 1.5:
                assert d["continue"] and d["reasons"], (key, d)


def test_f2_rounds_on_a_station_follow_the_last_round(monkeypatch):
    """F2 with real fits on dev ops-f3-004 (every fourth row; short budgets so it runs in seconds). With the screen
    narrowed to ln 10 around the best and every single counted as passing, the singles outside the screen are F2's:
    the first round starts at the stage-A record with its Jacobian, each later round at the last round's point with
    the last round's Jacobian, the record keeps the lowest chi2, and the rounds end as the rule says. The two Jacobian
    paths (speed-up A on and off) give the same bits."""
    import copy

    import agentview.fit.search as S

    monkeypatch.setattr(S, "F2_JAC", 2)
    monkeypatch.setattr(S, "F2_ROUNDS", 2)
    monkeypatch.setattr(S, "T_FIT", 1e12)  # every single passes (speed-up B is off in this search)
    s = _pair_screen_search(monkeypatch, which=("wrong_impeller_or_trim@P1", "throttled_valve", "leak"), sensor=None)
    monkeypatch.setattr(s, "lhs_starts", lambda hf, k: [])  # second starts are build 3's fits; not tested here
    monkeypatch.setattr(s, "slack", lambda: 0.0)
    best = min(s.singles.values(), key=lambda h: h.chi2)
    best.converged = True  # stage B (build 3's, not under test here) skips the best single: the test stays short
    after_singles = copy.deepcopy((s.singles, s.fits))  # one copy, so each single is still the same object in both
    got = {}
    for batch in (True, False):
        s.singles, s.fits = copy.deepcopy(after_singles)
        s.ctx.world["wide"].batch_jacobian = batch
        _fresh_memos(s.ctx.world["wide"])
        stage_a = {k: (h.chi2, dict(h.p), None if h.J is None else h.J.copy()) for k, h in s.singles.items() if h}
        calls, outs = [], []
        real = S.Search.fit.__get__(s)

        def spy(hyp, real=real, calls=calls, outs=outs, **kw):
            hf = real(hyp, **kw)
            if kw.get("max_jac") == 2:
                calls.append((hyp.id, dict(kw["start"]), None if kw.get("J0") is None else kw["J0"].copy()))
                outs.append(hf)
            return hf

        monkeypatch.setattr(s, "fit", spy)
        s.refine_competitive()
        assert s.protected, s.passing
        for key in s.protected:
            ref = next(r for r in s.passing["refined"] if r["id"] == key)
            a_chi2, a_p, a_J = stage_a[key]
            assert ref["stage_a"]["chi2"] == a_chi2
            mine = [(st, j) for hid, st, j in calls if hid == key]
            done = [h for h in outs if h.hyp.id == key]
            assert len(mine) == len(done) == len(ref["rounds"]) <= 2
            if not mine:
                assert ref["stage_a"]["converged"]
                continue
            assert mine[0][0] == a_p and (a_J is None and mine[0][1] is None or np.array_equal(mine[0][1], a_J))
            for (st, j), prev in zip(mine[1:], done[:-1], strict=True):
                assert st == prev.p and np.array_equal(j, prev.J)
            assert [x["chi2"] for x in ref["rounds"]] == [h.chi2 for h in done]
            assert all(x["stop"] == "budget" for x in ref["rounds"][:-1])
            assert s.singles[key].chi2 == min([a_chi2] + [h.chi2 for h in done])
        got[batch] = ({k: (np.float64(h.chi2).tobytes(), h.x.tobytes(), h.stop, h.njac, h.nsim)
                       for k, h in s.singles.items() if h},
                      [(r["id"], [(np.float64(x["chi2"]).tobytes(), x["stop"]) for x in r["rounds"]], r["kept"])
                       for r in s.passing["refined"]])
    assert got[True] == got[False]


@pytest.mark.slow
def test_f2_brings_the_trim_class_into_the_class_table_on_k13064(monkeypatch):
    """F2's regression check on fresh-block k13064 (RESULTS-AVMIN-FRESH2 section 4.2; a development draw). In build 3
    the trim single on P1 passed the fit check (chi2 24,707.9, chi2_nu 1.095) but stopped on its stage-A budget 206
    above stage B's screen (22,247.7 + ln 10 + 2,249.8), so no trim world reached the class table and the best world,
    air entrainment below its minimum, was graded no fault (R2a, then labelled 'interior witness', now 'sub-minimum
    excluded'). The reviewer's continuation (8 Jacobians at a time, agent-visible inputs only) gave 25,969.5,
    21,994.9, then a converged 21,959.0 at 4.156 %.

    Both speed-ups on, as decide runs. To stay well inside the 10 CPU-minute limit only the two singles that pass the
    fit check are fitted (wrong_impeller_or_trim@P1, air_entrainment@P1): build 3's record has every other single at
    chi2 >= 3.36 million, far outside every screen, so they change neither the best, S, a screen, the pair rule nor
    the class stage. No gold is read. CPU: about 250-300 s."""
    bdir = os.path.join(CALIB, "k13064", "r1")
    if not os.path.isdir(bdir):
        pytest.skip("fresh-block bundles not present")
    import agentview.fit.search as S
    from agentview.decide.context import Context
    from agentview.decide.pipeline import class_stage, full_pass
    from agentview.fit.classes import class_table
    from agentview.fit.hypotheses import physical_singles
    from agentview.parse.bundle import read_bundle

    trim, air = "wrong_impeller_or_trim@P1", "air_entrainment@P1"
    real = physical_singles

    def two(world, ticket):
        singles, special, dropped = real(world, ticket)
        return [fi for fi in singles if fi.id in (trim, air)], [], dropped

    monkeypatch.setattr(S, "physical_singles", two)
    ctx = Context(read_bundle(bdir), settings=("wide",))
    assert ctx.speedups == {"batch_jacobian": True, "short_singles": True}
    lines = []
    s = S.Search(ctx, log=lines.append)
    s.run()
    cands, Sl = class_stage(s)
    full = full_pass(s, cands, Sl, ("wide",))
    tab = class_table(full["wide"], "ticket")
    ps = s.passing
    print("\n" + "\n".join(x for x in lines if "F2" in x or "refine" in x or "second start" in x or "boundary" in x
                           or "full " in x or "twin" in x))
    print(f"passing_singles: screen {ps['screen']:.1f}; "
          f"{[(r['id'], round(r['total'], 1), r['inside_screen']) for r in ps['passing']]}")
    for r in ps["refined"]:
        print(f"  {r['id']}: stage A {r['stage_a']['total']:.1f} ({r['stage_a']['stop']}); rounds "
              f"{[(round(x['total'], 1), x['stop'], round(x['mags'][r['id']], 3)) for x in r['rounds']]}; kept "
              f"{r['kept']}; second start {r.get('second_start')}; {r['cpu_s']:.0f} CPU-s")
    best = min(tab.values(), key=lambda c: c.chi2)
    for cls, c in sorted(tab.items(), key=lambda kv: kv[1].chi2):
        print(f"  class {cls}: {c.id} chi2 {c.chi2:.1f} (+{c.chi2 - best.chi2:.3f}) mags {c.mags} {c.hyd.stop}")
    print(f"search {s.cpu():.0f} CPU-s; stage CPU {s.stage_cpu}")
    # build 3's stage A, reproduced; the trim single passes and lies outside stage B's screen
    p = {r["id"]: r for r in ps["passing"]}
    assert set(p) == {trim, air} and p[trim]["inside_screen"] is False and p[air]["inside_screen"] is True
    assert ps["screen"] == pytest.approx(24502.1, abs=0.1)
    r = ps["refined"][0]
    assert r["id"] == trim and r["stage_a"]["total"] == pytest.approx(24707.9, abs=0.05)
    assert r["stage_a"]["stop"] == "budget" and r["stage_a"]["chi2_nu"] == pytest.approx(1.095, abs=5e-4)
    # F2: refined until it converged, now below the air world
    assert r["rounds"] and r["ended"] == "converged"
    assert s.singles[trim].chi2 < s.singles[air].chi2
    # its boundary refit ran, and the trim's class is in the class table
    assert any(f.id == f"{trim}[sub:wrong_impeller_or_trim]" for f in s.fits)
    assert ("wrong_impeller_or_trim",) in tab


# ------------------------------------------- build 4, F3: narrow refits from two starts, in rounds, and a narrow
# reading that is not graded when an unresolved refit could change it. Fresh block (RESULTS-AVMIN-FRESH2-2026-10-10
# sections 4.5 and 6.1): build 3 refitted each world of the full pass inside the narrow boxes from the wide world
# clipped into the narrow box, with 4 Jacobians. Where the wide world sits on wide-only values that start is poor, and
# the narrow best lay far above narrow worlds that exist: k13104 28,887 against 10,011.5; on k13083 the gold class's
# world stopped at 49,256, so the wrong class won the narrow reading.


class _ToyObs:
    tag, nseg, bias, hw = "Y", 1, None, 0.0


class _ToyWorld:
    """A stand-in world, cheap and analytic, for the real Search.fit, Problem and LM. Three residuals: K q(u) with
    q(u) = (u - 0.95)(u - 1.15)(u - 1.3), K2 (df + 0.5) and K3 (x - x*(u)) with x*(u) = 0.3 + 2 (u - 1); u is u_main,
    df the DOL frequency term, x the fault's natural parameter. Wide box: u_main 0.7-1.3, df -0.5 to 0.5. Narrow box:
    u_main 0.9-1.1, df fixed at 0 (the DOL convention). The wide optimum sits on wide-only values (u_main 1.3, df -0.5,
    x 0.9; chi2 0). The narrow optimum is u_main 0.95, x 0.2 (chi2 1, from the df term). The clipped start (u_main
    1.1, x 0.9) lies past the hump of |q| (near u_main 1.045): the fit runs into the box edge and converges there
    (x 0.5, chi2 37). From the narrow box's centre (u_main 1.0) it reaches the optimum. Magnitude: 10 x."""

    archetype, stride, batch_capable, batch_jacobian, cat_models = "station", 1, False, False, {}
    K, K2, K3 = 4000.0, 2.0, 10.0

    def __init__(self, setting):
        from types import SimpleNamespace

        self.setting, self.t, self.N, self.b = setting, np.arange(3) * 60.0, 3, None
        self.log, self.obs = SimpleNamespace(recal={}), [_ToyObs()]
        self.rows = {m: {"n": 3, "sim": np.arange(3)} for m in ("search", "full")}

    @property
    def obs_by(self):
        return {o.tag: o for o in self.obs}

    def nuisance(self):
        from agentview.model.nuisance import Param

        if self.setting == "narrow":
            return [Param("u_main", 0.9, 1.1, 1.0), Param("df", 0.0, 0.0, 0.0)]
        return [Param("u_main", 0.7, 1.3, 1.0), Param("df", -0.5, 0.5, 0.0)]

    def fault_params(self, fi, vocab):
        from agentview.model.nuisance import Param

        return [Param(fi.pname(), 0.0, 1.0, 0.0, "", "fault")]

    def simulate_memo(self, p, hyp, mode):
        return None

    def readings(self, res, p, mode):
        u, df = p["u_main"], p["df"]
        x = next(v for k, v in p.items() if k.startswith("f:"))
        q = (u - 0.95) * (u - 1.15) * (u - 1.3)
        return {"Y": -np.array([self.K * q, self.K2 * (df + 0.5), self.K3 * (x - 0.3 - 2.0 * (u - 1.0))])}

    def obs_data(self, mode, tag):
        return np.arange(3), np.zeros(3), np.ones(3), np.zeros(3, int)

    def penalty(self, p):
        return np.zeros(0)

    def aux(self, res, p):
        return {}

    def convert(self, p, hyp, aux):
        return {fi.id: 10.0 * p[fi.pname()] for fi in hyp.physical}


def _toy_search():
    from types import SimpleNamespace

    from agentview.fit.search import Search
    from agentview.parse.ticket import VocabRow

    name = "wrong_impeller_or_trim"
    ticket = SimpleNamespace(vocab={name: VocabRow(name, "", 1.0, 0.0, 15.0, "")}, allowed=[name])
    ctx = SimpleNamespace(world={s: _ToyWorld(s) for s in ("wide", "narrow")}, ticket=ticket, speedups={},
                          seed_bytes=b"toy")
    return Search(ctx, log=lambda m: None)


def _spy_fits(monkeypatch, s):
    import agentview.fit.search as S

    calls = []
    real = S.Search.fit.__get__(s)

    def spy(hyp, **kw):
        calls.append(dict(kw))
        return real(hyp, **kw)

    monkeypatch.setattr(s, "fit", spy)
    return calls


def test_f3_the_narrow_refit_also_starts_from_the_narrow_box_centre(monkeypatch):
    """F3 (build 4; RESULTS-AVMIN-FRESH2-2026-10-10 section 6.1). On a fixture whose wide optimum sits on wide-only
    values (DOL frequency -0.5, u_main 1.3), build 3's narrow refit (from the wide optimum clipped into the narrow box,
    4 Jacobians) converges at the box edge, far above its wide world. The refit from the narrow box's documented
    centre, with the wide world's fault parameters, reaches the narrow optimum, and F3 keeps it. A world whose build-3
    refit ends within ln 10 of its wide world is left exactly as build 3 left it, and no other fit is made. Real
    Search.fit, Problem and LM."""
    import agentview.fit.search as S
    from agentview.decide.pipeline import _jsonable
    from agentview.model.faults import FaultInst, Hyp

    assert (S.NARROW_JAC, S.NARROW_ROUNDS, S.NARROW_FAR) == (4, 4, S.MARGIN["ln10"])
    s = _toy_search()
    hyp = Hyp((FaultInst("wrong_impeller_or_trim", "P1"),))
    fid, pn = hyp.faults[0].id, hyp.faults[0].pname()
    wide = s.fit(hyp, start={"u_main": 1.3, "df": -0.5, pn: 0.9}, max_jac=4)
    assert wide.converged and wide.chi2 < 1e-12 and set(wide.at_bound) == {"u_main", "df"}
    b3 = s.fit(hyp, setting="narrow", start=wide.p, max_jac=4)  # build 3's narrow refit
    assert b3.converged and b3.p["u_main"] == 1.1 and b3.chi2 == pytest.approx(37.0, abs=1e-6)
    calls = _spy_fits(monkeypatch, s)
    s.fits = [wide]
    (h,) = s.narrow_pass([wide])
    # build 3's refit first, then the centre start: every nuisance at the narrow box's centre, the wide fault value
    assert [(c["setting"], c["max_jac"], c.get("J0")) for c in calls] == [("narrow", 4, None), ("narrow", 4, None)]
    assert calls[0]["start"] == wide.p and calls[1]["start"] == {"u_main": 1.0, "df": 0.0, pn: 0.9}
    assert h.converged and h.chi2 == pytest.approx(1.0, abs=0.01)
    assert h.p["u_main"] == pytest.approx(0.95, abs=1e-3) and h.mags[fid] == pytest.approx(2.0, abs=0.01)
    ent = s.narrow["worlds"][0]
    assert ent["build3"]["chi2"] == b3.chi2 and ent["build3"]["converged"] and ent["acted"] is True
    assert ent["centre"]["chi2"] == h.chi2 and ent["went_on"] == "centre" and ent["kept"] == "centre, round 1"
    assert ent["rounds"] == [] and ent["unresolved"] is False and ent["gap"] == pytest.approx(1.0, abs=0.01)
    assert ent["wide_chi2"] == wide.chi2 and ent["converged"] is True
    assert s.fits == [wide, h] and "F3" in h.note  # only the kept narrow world is on record
    rec = json.loads(json.dumps(_jsonable(s.narrow)))
    assert "F3" in rec["rule"] and rec["jacobians_per_round"] == 4 and rec["rounds_max"] == 4
    # not triggered: the wide optimum inside the narrow box but for df; build 3's refit ends within ln 10 of it
    s2 = _toy_search()
    w2 = s2.fit(hyp, start={"u_main": 0.95, "df": -0.5, pn: 0.2}, max_jac=4)
    ref = s2.fit(hyp, setting="narrow", start=w2.p, max_jac=4)
    calls2 = _spy_fits(monkeypatch, s2)
    s2.fits = [w2]
    (h2,) = s2.narrow_pass([w2])
    assert len(calls2) == 1 and s2.fits == [w2, h2]
    assert (np.float64(h2.chi2).tobytes(), h2.x.tobytes(), h2.stop, h2.njac, h2.note, h2.mags) == \
        (np.float64(ref.chi2).tobytes(), ref.x.tobytes(), ref.stop, ref.njac, ref.note, ref.mags)
    e2 = s2.narrow["worlds"][0]
    assert e2["acted"] is False and "within ln 10" in e2["why"] and e2["unresolved"] is False


F3_VOCAB = dict(blocked_suction_strainer=(0.3, 0.0, 3.0), throttled_valve=(20.0, 0.0, 80.0),
                low_suction_level=(0.5, 0.0, 3.0))


def _f3_search(spec, n=10000, k=10):
    """A real Search (its narrow pass, the full pass and the rules) on a stand-in station with scripted narrow refits.
    spec: {fault id: dict(wide=chi2, m=magnitude, clip=[(chi2, m, stop), ...], centre=[(chi2, m, stop), ...])}. Each
    wide world is a converged single. A narrow fit from the wide world's point is the clipped start's round 1; from a
    point without the wide world's marker, the centre start's round 1; from a narrow round's point (with its
    Jacobian), that start's next round. Every fit is recorded in s.calls."""
    import time
    from types import SimpleNamespace

    from agentview.fit.search import HFit, Search
    from agentview.model.faults import NONE, FaultInst, Hyp
    from agentview.model.nuisance import Param
    from agentview.parse.ticket import VocabRow

    vocab = {k_: VocabRow(k_, "", a, lo, hi, "") for k_, (a, lo, hi) in F3_VOCAB.items()}

    def nat(name, m):
        return 1.0 - m / 100.0 if name == "throttled_valve" else m

    def mag(name, x):
        return 100.0 * (1.0 - x) if name == "throttled_valve" else x

    class World:
        archetype, stride, obs_by = "station", 1, {}
        rows = {"full": {"n": n}, "search": {"n": n}}

        def __init__(self, setting):
            self.setting = setting

        def nuisance(self):
            if self.setting == "narrow":
                return [Param("u_main", 0.9, 1.1, 1.0), Param("df", 0.0, 0.0, 0.0)]
            return [Param("u_main", 0.7, 1.3, 1.0), Param("df", -0.5, 0.5, 0.0)]

    def world(hyp, chi2, m, stop, setting, marks):
        p = dict(marks, u_main=1.3 if setting == "wide" else 1.05, df=-0.5 if setting == "wide" else 0.0)
        mags = {}
        for fi in hyp.faults:
            p[fi.pname()] = nat(fi.name, m)
            mags[fi.id] = m
        return HFit(hyp=hyp, mode="search", setting=setting, p=p, chi2=chi2, n=n, k=k + len(hyp.faults),
                    converged=stop == "converged", stop=stop, nsim=1, njac=1, cpu=0.0, mags=mags,
                    J=np.full((3, 2), float(chi2)))

    class FakeSearch(Search):
        def __init__(self):
            self.ctx = SimpleNamespace(ticket=SimpleNamespace(vocab=vocab, allowed=list(vocab), excluded={},
                                                              pairs_allowed=True, parsimony=True),
                                       world={"wide": World("wide"), "narrow": World("narrow")}, counts={})
            self.uv, self.calls, self.budget, self.t0 = {}, [], 1e9, time.process_time()
            self.log, self.seed_bytes, self.dropped, self.screened = (lambda msg: None), b"f3", [], []
            self.passing, self.protected, self.pair_screen, self.short_round, self.stopped = None, [], None, None, {}
            self.narrow, self.pair_rule = None, dict(fit_pairs=False)
            self.none = world(NONE, 500000.0, 0.0, "converged", "wide", {"_wide": "none"})
            self.singles = {hid: world(Hyp((FaultInst(*hid.split("@")),)), sp["wide"], sp["m"], "converged", "wide",
                                       {"_wide": hid}) for hid, sp in spec.items()}
            self.fits = [self.none] + list(self.singles.values())

        def fit(self, hyp, mode="search", setting="wide", start=None, max_jac=12, fault_bounds=None,
                sensor_bounds=None, nuisance_bounds=None, constraint="free", J0=None):
            assert setting == "narrow" and max_jac == 4 and mode == "search", (hyp.id, setting, max_jac, mode)
            start = dict(start)
            if "_s" in start:  # a round: from the last round's point and Jacobian
                s_, r = start["_s"], start["_r"] + 1
                assert J0 is not None and float(J0[0, 0]) == start["_chi2"]
            else:
                s_, r = ("clip" if "_wide" in start else "centre"), 0
                assert J0 is None
            self.calls.append(dict(id=hyp.id, start=s_, round=r + 1, point=start))
            c, m, stop = spec[hyp.id][s_][r]
            hf = world(hyp, c, m, stop, "narrow", {"_s": s_, "_r": r, "_chi2": c})
            self.fits.append(hf)
            return hf

        def evaluate_at(self, hf, fault_bounds=None, sensor_bounds=None, constraint="free", note=""):
            fi = hf.hyp.faults[0]
            a, z = (fault_bounds or {}).get(fi.pname(), (-np.inf, np.inf))
            h2 = world(hf.hyp, hf.chi2, mag(fi.name, min(max(hf.p[fi.pname()], a), z)), "twin", hf.setting, {})
            h2.converged, h2.constraint = False, constraint
            self.fits.append(h2)
            return h2

    return FakeSearch()


TV3, BSS3, LSL3 = "throttled_valve", "blocked_suction_strainer@P1", "low_suction_level"


def _f3_decide(s):
    from agentview.decide.pipeline import full_pass, rules
    from agentview.fit.classes import make_cands, within_parsimony

    cands = within_parsimony(make_cands(s, "wide", [s.none] + list(s.singles.values())), False)
    full = full_pass(s, cands, s.slack(), ("wide", "narrow"))
    rec = {}
    rules(rec, s, full, GOLD_THR)
    return rec, full


def test_f3_rounds_records_and_a_narrow_reading_that_is_not_graded(tmp_path):
    """F3 inside the full pass and the rules (stand-in station, scripted narrow refits). Build 3's narrow refit is
    made for every world. A refit more than ln 10 above its wide world, of a world that could change a narrow reading
    (lowered by that gap, one of its candidates would come within ln 10 of the reading's best), gets the centre start;
    the lower of the two goes on in rounds of 4 Jacobians, each from the last round's point and Jacobian, here to the
    cap; the record keeps the lowest, in the place of build 3's record. A refit within ln 10 of its wide world, and a
    far world that cannot matter, are left alone. The narrow world that stays more than ln 10 above its wide world
    without converging is unresolved; lowered by its gap it would come within ln 10 of the narrow best, so the narrow
    readings are not graded, with a flag; its threshold twin carries its gap. The primary (wide) reading is
    untouched."""
    from agentview.decide.pipeline import _jsonable, hyp_table
    from agentview.decide.report import write_report

    s = _f3_search({TV3: dict(wide=10000.0, m=40.0, clip=[(10500.0, 40.0, "budget"), (10450.0, 30.0, "budget"),
                                                          (10300.0, 25.0, "budget"), (10200.0, 21.0, "budget")],
                              centre=[(10900.0, 39.0, "budget")]),
                    BSS3: dict(wide=10003.0, m=1.0, clip=[(10004.0, 1.0, "budget")]),
                    LSL3: dict(wide=10900.0, m=1.0, clip=[(11500.0, 1.0, "budget")])})
    rec, full = _f3_decide(s)
    calls = [(c["id"], c["start"], c["round"]) for c in s.calls]
    assert calls == [(TV3, "clip", 1), (BSS3, "clip", 1), (LSL3, "clip", 1), (TV3, "centre", 1), (TV3, "clip", 2),
                     (TV3, "clip", 3), (TV3, "clip", 4)]
    tv_wide = s.singles[TV3]
    assert s.calls[0]["point"] == tv_wide.p
    assert s.calls[3]["point"] == {"u_main": 1.0, "df": 0.0, "f:throttled_valve": 0.6}
    ent = {e["id"]: e for e in s.narrow["worlds"]}
    e = ent[TV3]
    assert e["build3"]["chi2"] == 10500.0 and e["acted"] is True and e["centre"]["chi2"] == 10900.0
    assert e["went_on"] == "clip" and [x["chi2"] for x in e["rounds"]] == [10450.0, 10300.0, 10200.0]
    assert e["kept"] == "clip, round 4" and e["ended"] == "budget" and e["stalled"] is False
    assert e["unresolved"] is True and e["gap"] == 200.0 and e["chi2"] == 10200.0 and e["converged"] is False
    assert ent[BSS3]["acted"] is False and "within ln 10" in ent[BSS3]["why"] and ent[BSS3]["unresolved"] is False
    assert ent[LSL3]["acted"] is False and "cannot matter" in ent[LSL3]["why"] and ent[LSL3]["unresolved"] is True
    # one narrow record per world, the kept one in build 3's place
    nar = [h for h in s.fits if h.setting == "narrow" and h.stop != "twin"]
    assert [(h.hyp.id, h.chi2) for h in nar] == [(TV3, 10200.0), (BSS3, 10004.0), (LSL3, 11500.0)]
    assert "F3" in nar[0].note and len([r for r in hyp_table(s) if r["setting"] == "narrow"]) == 4  # and the twin
    # the readings: the primary is untouched; the narrow ones are not graded
    assert rec["decision"] == "ACCEPT" and rec["readings"]["wide/ticket"]["best"]["id"] == TV3
    for key in ("narrow/ticket", "narrow/labeller"):
        r = rec["readings"][key]
        assert r["graded"] is False and r["grade"]["correct"] is None, (key, r["grade"])
        assert r["best"]["id"] == BSS3 and r["refit"]["unresolved"] is False
    un = rec["readings"]["narrow/ticket"]["unresolved"]
    assert [u["id"] for u in un] == [TV3, f"{TV3}[twin-sub:throttled_valve]"]
    assert all(u["gap"] == 200.0 for u in un)
    assert any("narrow/ticket" in f and "not graded" in f for f in rec["flags"])
    assert not any("narrow" in f for f in [r["detail"] for r in rec["reasons"]])
    json.loads(json.dumps(_jsonable(rec)))
    json.loads(json.dumps(_jsonable(s.narrow)))
    write_report(rec, str(tmp_path))
    assert "not graded" in open(os.path.join(tmp_path, "decision.md"), encoding="utf-8").read()


@pytest.mark.parametrize("case", ["centre resolves", "stall", "other stop", "converged far"])
def test_f3_rounds_stop_and_resolved_readings_are_graded(case):
    """F3's rounds stop when a round ends within ln 10 of its wide world, stops for any reason other than its budget,
    or stalls (changes the chi2 by less than the LM's own 0.02). A converged refit far above its wide world gets the
    centre start (a converged fit can sit at a box edge) but is not unresolved, so the reading is graded."""
    from agentview.fit.lm import CONV_DCHI2

    tv = {"centre resolves": dict(clip=[(10500.0, 40.0, "budget")],
                                  centre=[(10300.0, 39.0, "budget"), (10003.0, 39.5, "budget")]),
          "stall": dict(clip=[(10500.0, 40.0, "budget"), (10300.0, 40.0, "budget"),
                              (10300.0 + 0.5 * CONV_DCHI2, 40.0, "budget")], centre=[(10900.0, 39.0, "budget")]),
          "other stop": dict(clip=[(10500.0, 40.0, "budget"), (10400.0, 40.0, "no decrease at a fresh Jacobian")],
                             centre=[(10900.0, 39.0, "budget")]),
          "converged far": dict(clip=[(10500.0, 40.0, "converged")], centre=[(10900.0, 39.0, "budget")])}[case]
    s = _f3_search({TV3: dict(wide=10000.0, m=40.0, **tv),
                    BSS3: dict(wide=10003.0, m=1.0, clip=[(10004.0, 1.0, "budget")])})
    rec, _ = _f3_decide(s)
    e = next(x for x in s.narrow["worlds"] if x["id"] == TV3)
    tv_calls = [(c["start"], c["round"]) for c in s.calls if c["id"] == TV3]
    r = rec["readings"]["narrow/ticket"]
    if case == "centre resolves":
        assert tv_calls == [("clip", 1), ("centre", 1), ("centre", 2)]
        assert e["went_on"] == "centre" and e["kept"] == "centre, round 2" and e["unresolved"] is False
        assert e["gap"] == 3.0 and r["graded"] is True and r["best"]["id"] == TV3 and r["grade"]["correct"] is True
        assert r["unresolved"] == [] and not any("not graded" in f for f in rec["flags"])
    elif case == "stall":
        assert tv_calls == [("clip", 1), ("centre", 1), ("clip", 2), ("clip", 3)]
        assert e["stalled"] is True and e["kept"] == "clip, round 2" and e["unresolved"] is True
        assert r["graded"] is False
    elif case == "other stop":
        assert tv_calls == [("clip", 1), ("centre", 1), ("clip", 2)]
        assert e["ended"] == "no decrease at a fresh Jacobian" and e["kept"] == "clip, round 2"
        assert e["unresolved"] is True and r["graded"] is False
    else:
        assert tv_calls == [("clip", 1), ("centre", 1)] and e["kept"] == "clip, round 1"
        assert e["acted"] is True and e["converged"] is True and e["unresolved"] is False
        assert r["graded"] is True and r["best"]["id"] == BSS3 and r["grade"]["kind"] == "R2a"
        tv_nar = [h for h in s.fits if h.setting == "narrow" and h.hyp.id == TV3]
        assert len(tv_nar) == 1 and tv_nar[0].chi2 == 10500.0 and "F3" in tv_nar[0].note


def test_f3_acts_on_a_world_that_matters_to_the_labeller_reading_only():
    """A world can be far from the ticket reading's best and still be the labeller reading's best, which leaves out
    worlds with a fault below its minimum (fresh-block k13062: the no-fault world, 35 above its wide world, was the
    labeller reading's best behind a sub-threshold sensor world). F3 judges 'could change a narrow reading' per reading,
    so it acts on such a world too."""
    s = _f3_search({TV3: dict(wide=10100.0, m=40.0, clip=[(10140.0, 40.0, "budget"), (10120.0, 40.0, "budget"),
                                                          (10104.0, 40.0, "budget")],
                              centre=[(10200.0, 39.0, "budget")]),
                    BSS3: dict(wide=10003.0, m=0.2, clip=[(10004.0, 0.2, "budget")])})  # below its 0.3 minimum
    rec, _ = _f3_decide(s)
    e = next(x for x in s.narrow["worlds"] if x["id"] == TV3)
    assert e["acted"] is True and e["kept"] == "clip, round 3" and e["unresolved"] is False and e["gap"] == 4.0
    assert rec["readings"]["narrow/ticket"]["best"]["id"] == BSS3 and rec["readings"]["narrow/ticket"]["graded"]
    lab = rec["readings"]["narrow/labeller"]
    assert lab["best"]["id"] == TV3 and lab["graded"] is True and lab["grade"]["correct"] is True


@pytest.mark.parametrize("case", ["twin below its source", "present-side twin in the labeller reading"])
def test_f3_judges_a_world_by_its_threshold_twins_too(case):
    """F3 acts on a world exactly when the not-graded rule could hold a reading back because of it (review of build
    4). A narrow threshold twin carries the gap of the world it was made from, and decide.pipeline.narrow_unresolved
    tests it as one of that world's candidates. So F3's own test ('could change a narrow reading') takes the world's
    threshold twins too, evaluated from it off the record: (a) a twin that fits below its unconverged source (here 5
    below; the source stopped 90 above its wide world), (b) the present-side twin of a world whose fault lies just
    below its minimum: the world itself is outside the labeller reading, its twin is inside it. Before, F3 called both
    worlds 'cannot matter' and made no fit, yet the reading was then not graded because of them. Now F3 acts, the
    centre start resolves the world, and the reading is graded. The twins F3 evaluates for its test leave no record."""
    if case == "twin below its source":
        spec = {TV3: dict(wide=10000.0, m=40.0, clip=[(10002.0, 40.0, "converged")]),
                LSL3: dict(wide=10010.0, m=0.52, clip=[(10100.0, 0.52, "budget")],
                           centre=[(10012.0, 0.52, "converged")])}
        lower = 5.0
    else:
        spec = {TV3: dict(wide=10000.0, m=40.0, clip=[(10002.0, 40.0, "converged")]),
                BSS3: dict(wide=9948.0, m=0.2, clip=[(9950.0, 0.2, "converged")]),  # below its minimum: no labeller
                LSL3: dict(wide=10005.0, m=0.6, clip=[(10095.0, 0.48, "budget")],  # the narrow world: below its minimum
                           centre=[(10006.0, 0.48, "converged")])}
        lower = 0.0
    s = _f3_search(spec)
    real = s.evaluate_at

    def ev(hf, real=real, **kw):
        h = real(hf, **kw)
        if hf.setting == "narrow":
            h.chi2 = hf.chi2 - lower
        return h

    s.evaluate_at = ev
    rec, full = _f3_decide(s)
    e = next(x for x in s.narrow["worlds"] if x["id"] == LSL3)
    assert e["acted"] is True and e["matters_by"] == "threshold twin", e
    assert [(t["id"], t["chi2"]) for t in e["twin_check"]] == [
        (f"{LSL3}[twin-{'sub' if lower else 'present'}:low_suction_level]", e["build3"]["chi2"] - lower)]
    assert [(c["id"], c["start"]) for c in s.calls if c["id"] == LSL3] == [(LSL3, "clip"), (LSL3, "centre")]
    assert e["kept"] == "centre, round 1" and e["unresolved"] is False
    for key in ("narrow/ticket", "narrow/labeller"):
        r = rec["readings"][key]
        assert r["graded"] is True and r["unresolved"] == [], (key, r["unresolved"])
    assert not any("not graded" in f for f in rec["flags"])
    # only the final twins are on record: one per narrow world with a fault near its minimum, made from the kept world
    tw = [h for h in s.fits if h.setting == "narrow" and h.stop == "twin" and h.hyp.id == LSL3]
    assert len(tw) == 1 and tw[0].twin_of.chi2 == spec[LSL3]["centre"][0][0]


def test_f3_keeps_the_narrow_world_on_record_when_the_cpu_budget_runs_out():
    """When the CPU budget runs out during F3's rounds (R4), the lowest narrow world so far stays on record, in the
    place of build 3's record, and the record says how far the rounds got."""
    from agentview.errors import BudgetExceeded

    s = _f3_search({TV3: dict(wide=10000.0, m=40.0, clip=[(10500.0, 40.0, "budget"), (10450.0, 40.0, "budget"),
                                                          (10400.0, 40.0, "budget")],
                              centre=[(10900.0, 39.0, "budget")])})
    real = s.check_budget

    def budget(stage):
        if "F3" in stage and len([c for c in s.calls if c["id"] == TV3]) == 3:
            raise BudgetExceeded("test")
        return real(stage)

    s.check_budget = budget
    wide = s.singles[TV3]
    with pytest.raises(BudgetExceeded):
        s.narrow_pass([wide])
    nar = [h for h in s.fits if h.setting == "narrow"]
    assert [h.chi2 for h in nar] == [10450.0] and s.narrow["worlds"][0]["kept"] == "clip, round 2"


def test_f3_narrow_rounds_on_a_station_are_the_same_with_speed_up_a_on_and_off(monkeypatch):
    """F3 with real fits on dev ops-f3-004 (every fourth row; short budgets so it runs in seconds). The wide world's
    chi2 is lowered by 10^6 so that F3 acts on the narrow refit of a real trim single: build 3's refit, the centre
    start and a round run as real station fits. The two Jacobian paths (speed-up A on and off) give the same calls,
    records and bits."""
    import agentview.fit.search as S
    from agentview.decide.context import Context
    from agentview.model.faults import NONE, FaultInst, Hyp
    from agentview.parse.bundle import read_bundle

    monkeypatch.setattr(S, "NARROW_JAC", 2)
    monkeypatch.setattr(S, "NARROW_ROUNDS", 2)
    ctx = Context(read_bundle(os.path.join(DEV, "ops-f3-004", "r1")), settings=("wide", "narrow"))
    for w in ctx.world.values():
        w.set_rows("search", w.rows["search"]["sim"][::4])
    s = S.Search(ctx, log=lambda m: None)
    none = s.fit(NONE, max_jac=2)
    trim = s.fit(Hyp((FaultInst("wrong_impeller_or_trim", "P1"),)), start=none.p, max_jac=2)
    trim.chi2 -= 1e6  # every narrow refit now lies far above its wide world
    got = {}
    for batch in (True, False):
        for w in ctx.world.values():
            w.batch_jacobian = batch
            _fresh_memos(w)
        s.fits = [trim]
        calls = _spy_fits(monkeypatch, s)
        (h,) = s.narrow_pass([trim])
        e = s.narrow["worlds"][0]
        assert e["acted"] and len(calls) >= 2 and calls[1]["start"]["ab_f_q@P1"] == 1.0
        got[batch] = ([(c.get("max_jac"), None if c.get("J0") is None else c["J0"].tobytes()) for c in calls],
                      np.float64(h.chi2).tobytes(), h.x.tobytes(), h.stop, h.njac, h.nsim, e["kept"],
                      [np.float64(x["chi2"]).tobytes() for x in e["rounds"]], np.float64(e["centre"]["chi2"]).tobytes())
    assert got[True] == got[False]


F3_CALIB = (13104, 13083)


def _saved_wide_world(s, wd, mode):
    """A wide world of a saved decision.json reading (AV-min's own output: 'nuisance' and 'fault_params'), evaluated
    once in this run's wide world; its stop and converged flag as saved."""
    from types import SimpleNamespace

    from agentview.model.faults import FaultInst, Hyp

    faults = tuple(sorted((FaultInst(*part.split("@")) for part in wd["id"].split("[")[0].split("+")),
                          key=lambda f: f.name))
    stub = SimpleNamespace(hyp=Hyp(faults), setting="wide", mode=mode, p={**wd["nuisance"], **wd["fault_params"]})
    h = s.evaluate_at(stub)
    h.converged, h.stop, h.note = wd["converged"], wd["stop"], ""
    return h


@pytest.mark.slow
@pytest.mark.parametrize("k", F3_CALIB, ids=[f"k{k}" for k in F3_CALIB])
def test_f3_narrow_refits_of_the_saved_wide_worlds_on_the_fresh_block(k):
    """F3's regression check (RESULTS-AVMIN-FRESH2 sections 4.5 and 6.1; development draws). From the wide worlds
    saved by build 3's run (decision.json 'readings': the best world and the nearest other class, with their
    parameters), the narrow pass runs as decide runs it (both speed-ups on). No gold is read.
    - k13104: build 3's narrow refit stopped at 28,886.7 (chi2_nu 2.91); a narrow world at 10,011.5 exists (found
      from a start at the truth). Now the narrow world must end within ln 10 of 10,011.5, or be unresolved, so that
      the narrow reading is not graded.
    - k13083: the narrow refit of the best world (pipe_scaling + trim, the gold's class) stopped at 49,255.8, so the
      narrow reading's best was the wrong class (throttled_valve + trim, 10,698.3). Now that world must end below
      the other one.
    CPU: about 90 s each."""
    bdir = os.path.join(CALIB, f"k{k}", "r1")
    dpath = f"D:/worldparts-data/avmin/runs/calib-fresh2-20261010-k{k}/new__k{k}/decision.json"
    if not (os.path.isdir(bdir) and os.path.isfile(dpath)):
        pytest.skip("fresh-block bundles or build-3 records not present")
    import agentview.fit.search as S
    from agentview.decide.context import Context
    from agentview.model.faults import NONE
    from agentview.parse.bundle import read_bundle

    with open(dpath, encoding="utf-8") as fh:
        rd = json.load(fh)["readings"]["wide/ticket"]
    ctx = Context(read_bundle(bdir), settings=("wide", "narrow"))
    assert ctx.speedups == {"batch_jacobian": True, "short_singles": True}
    s = S.Search(ctx, log=lambda m: None)
    w = ctx.world["wide"]
    if any(o.ins.acc_basis == "exact" for o in w.obs) or (w.archetype == "station" and getattr(w, "vfd", [])):
        first = s.fit(NONE, max_jac=8)  # as Search.run: the model-based masks and the VFD input variance
        s._frozen_command_check(first)
        s.vfd_input_variance(first)
    mode = "full" if w.stride > 1 else "search"
    worlds = [_saved_wide_world(s, wd, mode) for wd in (rd["best"], rd["competitor"]) if wd]
    for h, wd in zip(worlds, (rd["best"], rd["competitor"]), strict=False):
        assert h.chi2 == pytest.approx(wd["hyd_chi2"], rel=1e-9)
    s.fits = list(worlds)
    nar = s.narrow_pass(worlds)
    for e in s.narrow["worlds"]:
        print(f"\nk{k} {e['id']}: wide {e['wide_chi2']:.1f}; build 3 {e['build3']['chi2']:.1f} "
              f"({e['build3']['stop']}); centre {e.get('centre', {}).get('chi2')}; went on {e.get('went_on')}; rounds "
              f"{[round(x['chi2'], 1) for x in e['rounds']]}; kept {e['kept']} {e['chi2']:.1f} ({e['stop']}); "
              f"unresolved {e['unresolved']}; {e['cpu_s']:.0f} CPU-s")
    if k == 13104:
        e = s.narrow["worlds"][0]
        assert e["build3"]["chi2"] == pytest.approx(28886.7, abs=0.1) and e["acted"]
        assert nar[0].chi2 <= 10011.5 + S.MARGIN["ln10"] or e["unresolved"]
    else:
        e = {x["id"]: x for x in s.narrow["worlds"]}
        ps, tv = "pipe_scaling+wrong_impeller_or_trim@P1", "throttled_valve+wrong_impeller_or_trim@P1"
        assert e[ps]["build3"]["chi2"] == pytest.approx(49255.8, abs=0.1) and e[ps]["acted"]
        assert nar[0].chi2 < nar[1].chi2 and nar[0].hyp.id == ps and nar[1].hyp.id == tv


# --------------------------------------------- build 4, F4: an R2b reason carries the best world's stop


def test_f4_an_r2b_reason_carries_the_best_worlds_stop():
    """F4 (build 4; RESULTS-AVMIN-FRESH2-2026-10-10 section 6.1): 14 of 20 best worlds of the fresh block stopped on
    their budget, so their magnitudes are where the fit stopped. The R2b reason now carries the best world's stop, as
    dchi2_kind does for the delta chi2: best_stop, best_converged and magnitude_kind ('exact' for a converged best,
    'indeterminate (best stop: ...)' otherwise). Every reading carries magnitude_kind, and a flag repeats a
    non-exact R2b. No decision changes, and other reasons keep their fields."""
    from agentview.decide.pipeline import _jsonable, rules

    def decide(cands):
        rec = {}
        s = type("Srch", (), {})()
        s.ctx = type("C", (), {"counts": {}, "world": {"wide": type("W", (), {"nuisance": lambda self: []})()}})()
        rules(rec, s, {"wide": cands}, GOLD_THR)
        return json.loads(json.dumps(_jsonable(rec)))

    far = _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})
    off = _cand(["throttled_valve"], 1000.0, {"throttled_valve": 45.0})  # gold 37.1 +- 5: R2b
    off.hyd.converged, off.hyd.stop = False, "budget"
    rec = decide([off, far])
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["reasons"]] == ["R2b"]
    r = rec["reasons"][0]
    assert r["best_stop"] == "budget" and r["best_converged"] is False
    kind = "indeterminate (best stop: budget)"
    assert r["magnitude_kind"] == kind == rec["readings"]["wide/ticket"]["magnitude_kind"]
    assert r["detail"] == "throttled_valve: fitted 45 vs gold 37.1 +- 5"
    assert any("R2b" in f and "budget" in f for f in rec["flags"])
    off2 = _cand(["throttled_valve"], 1000.0, {"throttled_valve": 45.0})  # converged
    rec = decide([off2, far])
    r = rec["reasons"][0]
    assert (r["best_stop"], r["best_converged"], r["magnitude_kind"]) == ("converged", True, "exact")
    assert not any("R2b" in f for f in rec["flags"])
    good = _cand(["throttled_valve"], 1000.0, {"throttled_valve": 36.0})
    good.hyd.converged, good.hyd.stop = False, "budget"
    rec = decide([good, far])
    assert rec["decision"] == "ACCEPT" and rec["readings"]["wide/ticket"]["magnitude_kind"].startswith("indeterminate")
    assert not any("R2b" in f for f in rec["flags"])
    wrong = _cand(["pipe_scaling"], 1000.0, {"pipe_scaling": 9.0})
    wrong.hyd.converged, wrong.hyd.stop = False, "budget"
    rec = decide([wrong, _cand(["throttled_valve"], 1200.0, {"throttled_valve": 36.0})])
    assert [set(r) for r in rec["reasons"]] == [{"rule", "detail"}]


# ----------------------------------------------------------------------------------------------- harness


def test_harness_seed_block_refusal():
    sys.path.insert(0, os.path.join(ROOT, "research"))
    import avmin_harness as h

    with pytest.raises(h.SeedRefused):
        h.check_k(9999)
    with pytest.raises(h.SeedRefused):
        h.check_k(12000, new=True)
    assert h.check_k(13122, new=True) == 13122 and h.check_k(10022) == 10022
    with pytest.raises(RuntimeError):
        h.check_out(os.path.join(WORLD, "opsbench-bundles", "x"))
    with pytest.raises(RuntimeError):
        h.check_out("C:/temp/x")
    sys.path.pop(0)


def test_harness_gold_floors_use_the_gates_rule():
    """Every vocabulary fault has the gate's A5.1 floor (validation.spec.floor_for), a sensor fault's from its host's
    stated accuracy (the old string parse gave 0.5 bar for '0.5 x stated accuracy')."""
    from opsim.faults import VOCABULARY
    from validation.spec import floor_for

    extra = {"accuracy": 0.01, "rated_dp_bar": 0.2}
    for name in VOCABULARY:
        if name in ("none", "reverse_rotation"):
            continue
        assert floor_for(name, 10.0, extra) > 0, name
    assert floor_for("pressure_sensor_fault", 0.03, {"accuracy": 0.01}) == pytest.approx(0.005)
    assert floor_for("clogged_filter", 1.5, {"rated_dp_bar": 0.2}) == pytest.approx(0.05)
    pk = "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws"
    if os.path.isdir(pk):
        sys.path.insert(0, os.path.join(ROOT, "research"))
        import pickle

        import avmin_harness as h

        for k, name, tol in (("k10002", "worn_pump", 1.0), ("k10042", "uv_lamp_degraded", 3.0)):
            with open(os.path.join(pk, k, "clean.pkl"), "rb") as fh:
                g = h.gold_from_task(pickle.load(fh))
            assert g["magnitudes"][name]["tol"] == pytest.approx(tol) and g["tol_source"] == "harness_tol_floor"
        sys.path.pop(0)


def test_harness_original_gate_and_neutral_out(monkeypatch, tmp_path):
    """The original gate's stand-in is the screen plus the proxy band (k10042 M1b at 2 Hz: accepted by the screen,
    proxy 772, so likely REJECT); the AV-min command line names no item."""
    sys.path.insert(0, os.path.join(ROOT, "research"))
    import avmin_harness as h

    assert h.original_gate(dict(accepted=True, fitcheck_proxy=771.5))["decision"] == "REJECT"
    assert h.original_gate(dict(accepted=True, fitcheck_proxy=1.09))["decision"] == "ACCEPT"
    assert h.original_gate(dict(accepted=False, fitcheck_proxy=1.0))["decision"] == "REJECT"
    assert h.original_gate(None) is None
    assert h.dev_used("run1/k10042/M1b_2") and h.dev_used("dev/ops-f3-003") and not h.dev_used("run1/k10046/clean")
    seen = {}

    class P:
        stdout, stderr, returncode = "", "", 0

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        return P()

    monkeypatch.setattr(h.subprocess, "run", fake_run)
    monkeypatch.setattr(h, "code_provenance", lambda: dict(commit="x", agentview_dirty=False, agentview_hash="y"))
    r1 = tmp_path / "r1"
    r1.mkdir()
    (r1 / "task.md").write_text("x")
    item = dict(id="run1/k10022/M1_2", r1=str(r1), gold=dict(label="no_fault", faults=[]))
    out = os.path.join(h.DATA, "tmp", "test-neutral-out")
    h.run_avmin(item, out)
    line = " ".join(seen["cmd"])
    assert "k10022" not in line and "M1_2" not in line and "run1" not in line
    shutil.rmtree(out, ignore_errors=True)
    sys.path.pop(0)


def test_harness_passes_and_records_the_speedup_switches(monkeypatch, tmp_path):
    """harness run --batch-jacobian on|off and --short-singles on|off reach decide's command line (left out: decide's
    defaults, on). The switches decide.json records reach run_provenance.json and the results.jsonl row, so a mixed
    run, or the both-off check against build 2, can be launched and told apart (review of build 3)."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as h

    monkeypatch.setattr(h, "DATA", str(tmp_path).replace("\\", "/"))
    ap = h.build_parser()
    assert h.decide_extra(ap.parse_args(["run", "--name", "x"])) == []
    assert h.decide_extra(ap.parse_args(["run", "--name", "x", "--batch-jacobian", "off"])) == \
        ["--batch-jacobian", "off"]
    assert h.decide_extra(ap.parse_args(["run", "--name", "x", "--pairs-all", "--short-singles", "off",
                                         "--batch-jacobian", "on"])) == \
        ["--pairs", "all", "--batch-jacobian", "on", "--short-singles", "off"]
    with pytest.raises(SystemExit):
        ap.parse_args(["run", "--name", "x", "--short-singles", "maybe"])

    sp = {"batch_jacobian": False, "short_singles": True}
    seen = {}

    class P:
        stdout, stderr, returncode = "", "", 0

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        o = cmd[cmd.index("--out") + 1]
        os.makedirs(o, exist_ok=True)
        with open(os.path.join(o, "decision.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(decision="ACCEPT", reasons=[], agentview_hash="y", speedups=sp, cost=dict(cpu_s=1.0)), fh)
        return P()

    monkeypatch.setattr(h.subprocess, "run", fake_run)
    monkeypatch.setattr(h, "code_provenance", lambda: dict(commit="x", agentview_dirty=False, agentview_hash="y"))
    r1 = tmp_path / "r1"
    r1.mkdir()
    (r1 / "task.md").write_text("x")
    item = dict(id="dev/x", r1=str(r1), gold=dict(label="no_fault", faults=[]), scope=dict(in_scope=True))
    out = tmp_path / "out"
    rec, wall, cmd, rc = h.run_avmin(item, str(out), ["--batch-jacobian", "off"])
    assert seen["cmd"][-2:] == ["--batch-jacobian", "off"]
    prov = json.loads((out / "run_provenance.json").read_text(encoding="utf-8"))
    assert prov["speedups"] == sp and prov["hash_matches_decision"]
    assert h.summarize(item, rec, wall, cmd)["speedups"] == sp


def test_harness_marks_a_narrow_reading_that_is_not_graded(monkeypatch, tmp_path):
    """Build 4 (F3): a narrow reading that is not graded has grade.correct None and kind None. The harness row and
    summary.md say 'not graded' for it, not 'ok' (review of build 4: `kind or "ok"` read it as correct), and carry
    'graded' and F4's 'magnitude_kind'. A graded reading keeps 'ok' or its rule."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import argparse

    import avmin_harness as h

    monkeypatch.setattr(h, "DATA", str(tmp_path).replace("\\", "/"))

    def reading(cls, correct, kind, graded=None):
        r = dict(best=dict(cls=cls, id=cls[0]), grade=dict(correct=correct, names_only=correct, kind=kind, reason=""),
                 competitor=None, dchi2=None, dchi2_kind=None, chi2_nu=1.0, R3={"ln3": False},
                 magnitude_kind="indeterminate (best stop: budget)")
        if graded is not None:
            r["graded"] = graded
        return r

    rec = dict(decision="ACCEPT", reasons=[], flags=["narrow/ticket reading not graded: x (F3)"], cost=dict(cpu_s=1.0),
               best=dict(id="trim", cls=["wrong_impeller_or_trim"], mags={}, nu=1.0),
               readings={"wide/ticket": reading(["wrong_impeller_or_trim"], True, None),
                         "wide/labeller": reading(["no_fault"], False, "R2a"),
                         "narrow/ticket": reading(["wrong_impeller_or_trim"], None, None, graded=False),
                         "narrow/labeller": reading(["wrong_impeller_or_trim"], True, None, graded=True)})
    item = dict(id="new/k13104", gold=dict(label="wrong_impeller_or_trim", faults=[]), scope=dict(in_scope=True))
    row = h.summarize(item, rec, 1.0, "cmd")
    rd = row["readings"]
    assert rd["narrow/ticket"]["grade"] == "not graded" and rd["narrow/ticket"]["graded"] is False
    assert rd["narrow/labeller"]["grade"] == "ok" and rd["narrow/labeller"]["graded"] is True
    assert rd["wide/ticket"]["grade"] == "ok" and rd["wide/labeller"]["grade"] == "R2a"
    assert rd["wide/ticket"]["graded"] is None  # a wide reading has no 'graded' field
    assert rd["narrow/ticket"]["magnitude_kind"] == "indeterminate (best stop: budget)"
    out = tmp_path / "runs" / "t-narrow"
    out.mkdir(parents=True)
    (out / "results.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    h.cmd_report(argparse.Namespace(name="t-narrow", merge=""))
    line = next(x for x in (out / "summary.md").read_text(encoding="utf-8").splitlines() if "new/k13104" in x)
    assert "['wrong_impeller_or_trim'] not graded |" in line and " ok |" not in line


def _calibrate(monkeypatch, tmp_path):
    """avmin_calibrate with the harness's data root moved to tmp_path (no AV-min run, no draw, no render)."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_calibrate as c
    import avmin_harness as h

    monkeypatch.setattr(h, "DATA", str(tmp_path).replace("\\", "/"))
    return c, h


def _fresh_drawn(tmp_path, *ks):
    """Stand-ins for fresh-block draws made before H3b (13000-13121): a file at <data>/calib/draws/k<k>.pkl, so that
    a new: source reads the k again (check_new_source refuses an in-scope k with no pickle outside 13122-13499)."""
    d = tmp_path / "calib" / "draws"
    d.mkdir(parents=True, exist_ok=True)
    for k in ks:
        (d / f"k{k}.pkl").write_bytes(b"a pickle drawn before H3b")


def test_calibrate_skips_non_numeric_sigma(monkeypatch, tmp_path):
    """decision.json writes sigma = "nan" for a tag with no usable samples (n = 0): the record is still written, the
    tag has no sigma_est / sigma_gen ratio (calib-fresh-20261008 k 13003, 13016, 13027, 13040 raised TypeError)."""
    c, h = _calibrate(monkeypatch, tmp_path)
    _fresh_drawn(tmp_path, 13003)
    sigma = {"FT-001": dict(sigma=0.0102, exact=False, sigma_over_stated_accuracy=0.3),
             "JT-330": dict(sigma="nan", n=0, exact=False), "ST-430": dict(sigma="inf", exact=False),
             "PT-101": dict(sigma=None, exact=False), "LT-001": dict(sigma=0.002, exact=True),
             "TT-001": dict(sigma=0.01, exact=False), "AT-001": dict(sigma=0.5, exact=False)}
    sg = {"FT-001": ("relative", 0.01), "JT-330": ("relative", 0.003), "ST-430": ("relative", 0.003),
          "PT-101": ("absolute", 0.01), "LT-001": ("absolute", 0.002), "AT-001": ("absolute", 0.0)}
    gold = dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={})
    scope = dict(generator="G-ind", stratum="single", archetype="train", cell="F3/G-ind", in_scope=True)
    best = dict(id="w0", cls=["no_fault"], mags={}, nu=1.0, per_tag_nu={"FT-001": 1.0})
    decision = dict(decision="ACCEPT", reasons=[], sigma=sigma, best=best, readings={}, cost=dict(cpu_s=1.0))
    monkeypatch.setattr(c, "draw_new", lambda k, out_dir: (os.path.join(out_dir, f"k{k}.pkl"), None))
    monkeypatch.setattr(h, "render_pickle", lambda pkl, k, bdir, check_determinism=False: dict(gold=gold, scope=scope))
    monkeypatch.setattr(h, "run_avmin", lambda item, out, extra=(): (json.loads(json.dumps(decision)), 2.0, "cmd", 0))
    monkeypatch.setattr(c, "sigma_gen", lambda pkl: sg)
    c.main(["--name", "t-nan", "--sources", "new:13003-13003"])
    out = tmp_path / "runs" / "t-nan"
    recs = [json.loads(x) for x in (out / "results.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    assert [r["id"] for r in recs] == ["new/k13003"] and recs[0]["decision"] == "ACCEPT"
    assert recs[0]["sigma_est_over_gen"] == {"FT-001": pytest.approx(1.02), "AT-001": None}
    assert recs[0]["sigma_over_stated"]["JT-330"] is None and recs[0]["sigma_over_stated"]["FT-001"] == 0.3
    cal = json.loads((out / "calibration.json").read_text(encoding="utf-8"))
    assert cal["n"] == 1 and cal["sigma_est_over_gen"]["FT"]["n"] == 1 and cal["skipped"] == []
    assert c.sigma_ratios(sigma, sg) == {"FT-001": pytest.approx(1.02), "AT-001": None}
    assert c.sigma_ratios(None, sg) == {}
    assert [c.finite(x) for x in (1, 0.5, "nan", "1.0", None, True, float("nan"), float("inf"))] == \
        [1.0, 0.5, None, None, None, None, None, None]


def test_calibrate_report_with_every_slot_skipped(monkeypatch, tmp_path):
    """Every source slot out of scope: no results.jsonl is written, and the report still writes 0 draws and lists
    the skipped slots (it raised FileNotFoundError)."""
    c, h = _calibrate(monkeypatch, tmp_path)
    why = "slot out of scope: stratum ambiguous, archetype station"
    monkeypatch.setattr(c, "draw_new", lambda k, out_dir: (None, why))
    c.main(["--name", "t-skipped", "--sources", "new:13004-13005"])
    out = tmp_path / "runs" / "t-skipped"
    assert not (out / "results.jsonl").exists()
    cal = json.loads((out / "calibration.json").read_text(encoding="utf-8"))
    assert cal["n"] == 0 and cal["decisions"] == {} and cal["chi2_nu"] == {}
    assert cal["skipped"] == [dict(k=13004, reason=why), dict(k=13005, reason=why)]
    assert "Draws: 0" in (out / "calibration.md").read_text(encoding="utf-8")
    empty = tmp_path / "empty"
    empty.mkdir()
    c.report(str(empty), [])
    assert json.loads((empty / "calibration.json").read_text(encoding="utf-8"))["n"] == 0


def test_calibrate_passes_and_records_the_speedup_switches(monkeypatch, tmp_path):
    """avmin_calibrate --batch-jacobian on|off and --short-singles on|off reach decide's command line through the
    harness (left out: decide's defaults, on), and each results.jsonl row carries the switches decision.json recorded,
    so the development reruns can be made with either speed-up off (review of build 3)."""
    c, h = _calibrate(monkeypatch, tmp_path)
    _fresh_drawn(tmp_path, 13003)
    gold = dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={})
    scope = dict(generator="G-ind", stratum="single", archetype="station", cell="F3/G-ind", in_scope=True)
    sp = {"batch_jacobian": False, "short_singles": False}
    decision = dict(decision="ACCEPT", reasons=[], speedups=sp, cost=dict(cpu_s=1.0))
    seen = []

    def run(item, out, extra=()):
        seen.append(list(extra))
        return json.loads(json.dumps(decision)), 2.0, "cmd", 0

    monkeypatch.setattr(c, "draw_new", lambda k, out_dir: (os.path.join(out_dir, f"k{k}.pkl"), None))
    monkeypatch.setattr(h, "render_pickle", lambda pkl, k, bdir, check_determinism=False: dict(gold=gold, scope=scope))
    monkeypatch.setattr(h, "run_avmin", run)
    monkeypatch.setattr(c, "sigma_gen", lambda pkl: {})
    c.main(["--name", "t-sw", "--sources", "new:13003-13003", "--batch-jacobian", "off", "--short-singles", "off"])
    assert seen == [["--batch-jacobian", "off", "--short-singles", "off"]]
    rows = [json.loads(x) for x in (tmp_path / "runs" / "t-sw" / "results.jsonl").read_text(encoding="utf-8")
            .splitlines() if x.strip()]
    assert [r["speedups"] for r in rows] == [sp]
    c.main(["--name", "t-sw-default", "--sources", "new:13003-13003"])
    assert seen[-1] == []


# ---------------------------------------------- H3b: the narrowed seed guards, the calibration walk, the T_fit rule
# PREREG-H3A 3.1 and 3.3.6: new AV-min development draws only from 13122-13499 (13000-13121 hold the fresh blocks, all
# drawn), and the calibration block 13500-13999 for the calibration only. H3b work plan A4 and A5.


def test_harness_seed_guards_are_narrowed_to_the_h3b_sub_blocks():
    """check_k: a new development draw only in 13122-13499; a k drawn already (13000-13121) is read again, never
    drawn; the calibration block only with calibration=True, to read a draw too, and the calibration nowhere else;
    render_pickle refuses a calibration k before it reads anything."""
    sys.path.insert(0, os.path.join(ROOT, "research"))
    import avmin_harness as h

    assert h.NEW_K == (13122, 13499) and h.CAL_K == (13500, 13999)
    for k in (10022, 12000, 13000, 13062, 13121, 13500, 13999, 14000):
        with pytest.raises(h.SeedRefused):
            h.check_k(k, new=True)
    assert [h.check_k(k, new=True) for k in (13122, 13300, 13499)] == [13122, 13300, 13499]
    assert [h.check_k(k) for k in (10022, 12006, 13000, 13062, 13121, 13499, 14000)] == \
        [10022, 12006, 13000, 13062, 13121, 13499, 14000]
    for k in (13500, 13750, 13999):
        with pytest.raises(h.SeedRefused, match="calibration only"):
            h.check_k(k)
        assert h.check_k(k, calibration=True) == k and h.check_k(k, new=True, calibration=True) == k
    for k in (10022, 13122, 13499, 14000):
        with pytest.raises(h.SeedRefused):
            h.check_k(k, new=True, calibration=True)
    with pytest.raises(h.SeedRefused):
        h.check_k(13499, calibration=True)
    with pytest.raises(h.SeedRefused):  # the guard comes first: the (absent) pickle is never opened
        h.render_pickle("D:/worldparts-data/avmin/tmp/no-such.pkl", 13500, "D:/worldparts-data/avmin/tmp/no-such")
    with pytest.raises(h.SeedRefused):
        h.render_pickle("D:/worldparts-data/avmin/tmp/no-such.pkl", 13499, "D:/worldparts-data/avmin/tmp/no-such",
                        calibration=True)
    sys.path.pop(0)


def test_render_pickle_renders_only_the_labels_own_pickle(monkeypatch, tmp_path):
    """Review of the H3b guards: the k label is not enough. render_pickle takes k<k>.pkl (or run 1's pickles of k),
    a pickle under <data>/avmin-cal only for the calibration and the calibration's only from there, and refuses a
    task whose id is not census_slot's for k, before anything is written."""
    import pickle
    from types import SimpleNamespace as NS

    c, h = _calibrate(monkeypatch, tmp_path)
    D = str(tmp_path).replace("\\", "/")
    assert h.check_pickle(f"{D}/calib/draws/k13122.pkl", 13122) == 13122
    assert h.check_pickle(f"{h.PILOT}/draws/k10022/clean.pkl", 10022) == 10022
    assert h.check_pickle(f"{h.PILOT}/draws/k10022/M1b_0.25.pkl", 10022) == 10022
    assert h.check_pickle(f"{D}/avmin-cal/draws/k13504.pkl", 13504, calibration=True) == 13504
    for pkl, k, cal in ((f"{D}/calib/draws/k13504.pkl", 13122, False),  # another k's pickle
                        (f"{D}/calib/draws/task.pkl", 13122, False),
                        (f"{D}/calib/draws/k10022/clean.pkl", 10022, False),  # not run 1's folder
                        (f"{h.PILOT}/draws/k10042/clean.pkl", 10022, False),  # run 1's pickle of another k
                        (f"{D}/avmin-cal/draws/k13122.pkl", 13122, False),  # the calibration's folder
                        (f"{D}/calib/draws/k13504.pkl", 13504, True)):  # a calibration k from another folder
        with pytest.raises(h.SeedRefused):
            h.check_pickle(pkl, k, calibration=cal)
    d = tmp_path / "calib" / "draws"
    d.mkdir(parents=True)
    out = tmp_path / "bundles" / "calib" / "k13122"
    with pytest.raises(h.SeedRefused):  # the path is refused before the (absent) file is opened
        h.render_pickle(str(d / "k13504.pkl"), 13122, str(out))
    (d / "k13122.pkl").write_bytes(pickle.dumps(NS(task_id="ops-f3-c13504")))  # another k's task under k13122.pkl
    with pytest.raises(h.SeedRefused, match="holds task 'ops-f3-c13504', not 'ops-f3-c13122'"):
        h.render_pickle(str(d / "k13122.pkl"), 13122, str(out))
    assert not out.exists()


def _fake_task(k, archetype, control=None, drives=(None,)):
    """A stand-in task with the plant fields plant_fields reads (a station's units, a train's unit and control)."""
    from types import SimpleNamespace as NS

    units = tuple(NS(drive=d) for d in drives)
    plant = NS(units=units) if archetype == "station" else NS(unit=units[0], control=control)
    return NS(archetype=archetype, plant=plant, k=k)


def test_calibrate_reads_drawn_k_again_and_draws_only_new_k(monkeypatch, tmp_path):
    """avmin_calibrate's development source: a k whose pickle is there (the fresh blocks, 13000-13121) is read again
    and not drawn; a k drawn nowhere is drawn only in 13122-13499; a new: range that touches the calibration block, or
    holds an in-scope k with no pickle outside 13122-13499, is refused before anything is drawn or written."""
    import generators.draws as gd

    c, h = _calibrate(monkeypatch, tmp_path)
    drawn = []

    def fake_draw(slot, seed, stream, att):
        drawn.append(slot.cell_slot)
        return _fake_task(slot.cell_slot, "train", "fixed")

    monkeypatch.setattr(gd, "draw_task", fake_draw)
    d = tmp_path / "calib" / "draws"
    d.mkdir(parents=True)
    (d / "k13120.pkl").write_bytes(b"a pickle drawn before H3b")
    assert c.draw_new(13120, str(d)) == (str(d / "k13120.pkl"), None) and drawn == []
    with pytest.raises(h.SeedRefused, match="13122-13499"):
        c.draw_new(13104, str(d))  # in scope (k mod 8 = 0) with no pickle: a new draw outside 13122-13499
    pkl, why = c.draw_new(13122, str(d))
    assert why is None and os.path.isfile(pkl) and drawn == [13122]
    assert c.draw_new(13121, str(d))[0] is None and drawn == [13122]  # out of scope (k mod 8 = 1): not drawn
    with pytest.raises(h.SeedRefused):
        c.draw_new(13500, str(d))
    calls = []
    monkeypatch.setattr(c, "draw_new", lambda k, out_dir: calls.append(k) or (None, "x"))
    for src in ("new:13498-13501", "new:13500-13500", "dev,new:13990-13995",
                "new:13122-13130,new:14000-14001",  # 14000 (k mod 8 = 0) has no pickle: a new draw outside 13122-13499
                "dev,new:13104-13104"):  # in scope, no pickle here
        with pytest.raises(h.SeedRefused):
            c.main(["--name", "t-guard", "--sources", src])
    assert calls == [] and not (tmp_path / "runs" / "t-guard").exists()
    # 13120 and 13122 are read again, 13121 is out of scope, 13123 is a new k: the range passes and is walked
    c.main(["--name", "t-new", "--sources", "new:13120-13123"])
    assert calls == [13120, 13121, 13122, 13123]


def test_the_calibration_templates_are_the_harness_in_scope_slots():
    """IN_SCOPE_J is k mod 8 of the F3/G-ind templates the harness sends to AV-min (G-ind, not ambiguous, not
    filtration), and census_slot picks the template k mod 8."""
    sys.path.insert(0, os.path.join(ROOT, "research"))
    import avmin_calibrate as c

    from generators.cells import COUNTS, F3_TEMPLATES
    from generators.mutation import census_slot

    assert COUNTS["test"][("F3", "G-ind")] == 8
    tmpl = F3_TEMPLATES[("test", "G-ind")]
    assert c.IN_SCOPE_J == tuple(j for j, (st, arch, _) in enumerate(tmpl) if st != "ambiguous"
                                 and arch != "filtration")
    assert c.IN_SCOPE_J == (0, 2, 3, 6)
    for k in range(13500, 13516):  # 13500 is k mod 8 = 4: the walk from 13500 starts at 13502
        s = census_slot(("F3", "G-ind"), k)
        assert (s.stratum, s.archetype) == tmpl[k % 8][:2] and s.cell_slot == k
    sys.path.pop(0)


def test_plant_fields_and_supported_follow_scope_h3a():
    """plant_fields gives SCOPE-H3A's archetype, control and drive per unit (census_x.pairing_record's rule), and
    supported is PREREG-H3A 6.5.2: every station; a train with no drive and a control other than vfd_flow."""
    sys.path.insert(0, os.path.join(ROOT, "research"))
    import avmin_calibrate as c

    st = c.plant_fields(_fake_task(1, "station", drives=(None, "VFD")))
    assert st == dict(archetype="station", control=None, drive=[False, True]) and c.supported(st)
    dol = c.plant_fields(_fake_task(2, "train", "fixed"))
    assert dol == dict(archetype="train", control="fixed", drive=[False]) and c.supported(dol)
    assert c.supported(c.plant_fields(_fake_task(3, "train", "valve_flow")))
    vfd = c.plant_fields(_fake_task(4, "train", "vfd_flow"))
    assert not c.supported(vfd) and c.unsupported_why(vfd) == "a vfd_flow train"
    drv = c.plant_fields(_fake_task(5, "train", "fixed", drives=("VFD",)))
    assert drv["drive"] == [True] and not c.supported(drv) and c.unsupported_why(drv) == "a train on a drive"
    with pytest.raises(ValueError):
        c.supported(dict(archetype="filtration", control=None, drive=[]))
    sys.path.pop(0)


@pytest.mark.parametrize("k", [13062, 13064])
def test_plant_fields_equal_census_x_pairing_record_on_a_saved_draw(k):
    """On a saved fresh-block pickle (k13062 a no-fault train, k13064 a single-fault station; skipped when absent),
    plant_fields gives the fields census_x.pairing_record writes into SCOPE-H3A's records."""
    pkl = f"D:/worldparts-data/avmin/calib/draws/k{k}.pkl"
    if not os.path.isfile(pkl):
        pytest.skip(f"{pkl} absent")
    import pickle

    sys.path.insert(0, os.path.join(ROOT, "research"))
    import avmin_calibrate as c
    import census_x as cx

    with open(pkl, "rb") as fh:
        task = pickle.load(fh)
    p = cx.pairing_record(task, "F3/G-ind", k, 0, [])
    assert c.plant_fields(task) == {f: p[f] for f in ("archetype", "control", "drive")}
    assert c.plant_fields(task)["archetype"] == ("train" if k % 8 == 6 else "station")
    sys.path.pop(0)


# the stand-in calibration block (k mod 8: 13500 is 4, so the walk from 13500 meets 13502 (j6), 13504 (j0), 13506
# (j2), 13507 (j3), 13510 (j6), 13512 (j0), ...): each k's plant, or 'redraw' for a k with no clean draw in 10 attempts
CAL_PLANTS = {13502: ("train", "vfd_flow", ("VFD",)), 13504: ("station", None, (None, "VFD")), 13506: "redraw",
              13507: ("station", None, (None,)), 13510: ("train", "valve_flow", (None,)),
              13512: ("station", None, (None,)), 13514: ("train", "fixed", (None,))}


def _fake_calibration(monkeypatch, tmp_path):
    """avmin_calibrate in tmp_path with the stand-in block: draw_task, the render and AV-min are faked. seen['events']
    logs every draw, render and AV-min run in order; an AV-min run checks that the walk is on disk already."""
    import generators.draws as gd
    from generators.station import Redraw

    c, h = _calibrate(monkeypatch, tmp_path)
    seen = dict(draws=[], rendered=[], avmin=[], events=[])
    first_redraw = {13507}  # its first attempt is redrawn: attempt 1, n_redraws 1

    def fake_draw(slot, seed, stream, att):
        k = slot.cell_slot
        seen["draws"].append((k, att))
        seen["events"].append("draw")
        if CAL_PLANTS[k] == "redraw" or (k in first_redraw and att == 0):
            raise Redraw("plant constraint")
        arch, ctl, drives = CAL_PLANTS[k]
        return _fake_task(k, arch, ctl, drives)

    def fake_render(pkl, k, bdir, check_determinism=False, calibration=False):
        assert calibration and os.path.isfile(pkl)
        seen["rendered"].append(k)
        seen["events"].append("render")
        return dict(gold=dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={}),
                    scope=dict(generator="G-ind", in_scope=True), prov=dict(pickle_sha256="s" * 64))

    def fake_run(item, out, extra=()):
        run_dir = os.path.dirname(out)
        assert all(os.path.isfile(os.path.join(run_dir, f)) for f in ("slots.jsonl", "walk.json"))
        seen["avmin"].append(item["id"])
        seen["events"].append("avmin")
        nu = {"cal/k13504": 1.139, "cal/k13507": 1.082, "cal/k13510": 0.97, "cal/k13512": 1.01}[item["id"]]
        best = dict(id="w", cls=["no_fault"], mags={}, nu=nu)
        wt = dict(best=best, grade=dict(kind=None), competitor=None, dchi2=None, chi2_nu=nu, R3={})
        return dict(decision="ACCEPT", reasons=[], best=best, readings={"documented/ticket": wt},
                    primary=dict(setting="documented", reading="documented/ticket", rules="h3b"),
                    cost=dict(cpu_s=5.0)), 1.0, "cmd", 0

    monkeypatch.setattr(gd, "draw_task", fake_draw)
    monkeypatch.setattr(h, "render_pickle", fake_render)
    monkeypatch.setattr(h, "run_avmin", fake_run)
    monkeypatch.setattr(h, "git_head", lambda: "abc1234")
    monkeypatch.setattr(c, "sigma_gen", lambda pkl: {})
    return c, h, seen


def test_calibration_walk_counts_supported_draws_lists_drive_trains_and_stops_at_n(monkeypatch, tmp_path):
    """--calibration-from 13500 --calibration-n 3: increasing k over k mod 8 in {0, 2, 3, 6}; the drive train (13502)
    and the k with no clean draw (13506) are listed, not counted, not run; the walk stops at the third supported draw
    (13510), and 13512 is not drawn. slots.jsonl holds SCOPE-H3A's keys for every k walked; the walk is fixed before
    AV-min runs; AV-min runs on the counted draws only; the plant fields reach the rows and calibration.json."""
    c, h, seen = _fake_calibration(monkeypatch, tmp_path)
    c.main(["--name", "t-cal", "--calibration-from", "13500", "--calibration-n", "3"])
    out = tmp_path / "runs" / "t-cal"
    assert sorted({k for k, _ in seen["draws"]}) == [13502, 13504, 13506, 13507, 13510]
    assert [a for k, a in seen["draws"] if k == 13506] == list(range(10))
    slots = [json.loads(x) for x in (out / "slots.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [s["k"] for s in slots] == [13502, 13504, 13506, 13507, 13510]
    assert all(list(s) == list(c.PLANT_KEYS) + ["supported", "counted"] for s in slots)
    by_k = {s["k"]: s for s in slots}
    assert by_k[13502] == dict(cell="F3/G-ind", k=13502, attempt=0, status="ok", archetype="train", control="vfd_flow",
                               drive=[True], version="abc1234", n_redraws=0, supported=False, counted=None)
    assert by_k[13504]["drive"] == [False, True] and by_k[13504]["counted"] == 1 and by_k[13504]["control"] is None
    assert by_k[13506]["status"] == "no clean draw" and by_k[13506]["supported"] is None
    assert by_k[13506]["n_redraws"] == 10 and by_k[13506]["attempt"] is None
    assert by_k[13507]["attempt"] == 1 and by_k[13507]["n_redraws"] == 1 and by_k[13507]["counted"] == 2
    assert by_k[13510]["counted"] == 3 and by_k[13510]["control"] == "valve_flow"
    assert seen["rendered"] == [13504, 13507, 13510]
    assert seen["avmin"] == ["cal/k13504", "cal/k13507", "cal/k13510"]
    # the walk is fixed before AV-min runs: every draw comes before the first render and the first AV-min run
    ev = seen["events"]
    assert ev.count("draw") == len(seen["draws"]) and "draw" not in ev[ev.index("render"):]
    assert ev.index("render") < ev.index("avmin")
    for k in (13502, 13504, 13507, 13510):
        assert (tmp_path / "avmin-cal" / "draws" / f"k{k}.pkl").is_file()
    assert not (tmp_path / "avmin-cal" / "draws" / "k13506.pkl").exists()
    assert json.loads((tmp_path / "avmin-cal" / "draws" / "k13506.plant.json").read_text())["status"] == "no clean draw"
    rows = [json.loads(x) for x in (out / "results.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    assert rows[2]["plant"] == dict(archetype="train", control="valve_flow", drive=[False])
    cal = json.loads((out / "calibration.json").read_text(encoding="utf-8"))
    w = cal["walk"]
    assert w["counted"] == [13504, 13507, 13510] and w["ids"] == ["cal/k13504", "cal/k13507", "cal/k13510"]
    assert w["complete"] and w["k_last"] == 13510 and w["n_slots"] == 5 and w["start"] == 13500 and w["n"] == 3
    assert w["unsupported"] == [dict(k=13502, archetype="train", control="vfd_flow", drive=[True],
                                     why="a train on a drive")]
    assert [x["k"] for x in w["no_clean_draw"]] == [13506]
    assert json.loads((out / "walk.json").read_text(encoding="utf-8")) == w
    assert cal["n"] == 3 and cal["decisions"]["cal/k13507"]["plant"]["archetype"] == "station"
    assert cal["chi2_nu_reading"] == "documented/ticket" and cal["chi2_nu_reading_mismatch"] == []
    assert [s["k"] for s in cal["skipped"]] == [13502, 13506]
    md = (out / "calibration.md").read_text(encoding="utf-8")
    assert "Walk: from k13500, N = 3: 3 supported draws counted" in md and "train, valve_flow, [False] |" in md

    # resumed: nothing is drawn again and no AV-min run is repeated
    n_draws = len(seen["draws"])
    c.main(["--name", "t-cal", "--calibration-from", "13500", "--calibration-n", "3"])
    assert len(seen["draws"]) == n_draws and seen["avmin"] == ["cal/k13504", "cal/k13507", "cal/k13510"]
    # a larger N continues the same walk: 13512 is drawn and run, nothing else
    c.main(["--name", "t-cal", "--calibration-from", "13500", "--calibration-n", "4"])
    assert [k for k, _ in seen["draws"][n_draws:]] == [13512] and seen["avmin"][-1] == "cal/k13512"
    cal = json.loads((out / "calibration.json").read_text(encoding="utf-8"))
    assert cal["walk"]["counted"] == [13504, 13507, 13510, 13512] and cal["n"] == 4
    # a smaller N is refused: the recorded walk only grows
    before = {f: (out / f).read_bytes() for f in ("walk.json", "slots.jsonl", "calibration.json", "results.jsonl")}
    with pytest.raises(SystemExit, match="smaller N"):
        c.main(["--name", "t-cal", "--calibration-from", "13500", "--calibration-n", "2"])
    assert {f: (out / f).read_bytes() for f in before} == before
    # the folder holds a walk: a run of other sources into it is refused before anything is read or written
    with pytest.raises(SystemExit, match="holds a calibration walk"):
        c.main(["--name", "t-cal", "--sources", "new:13122-13122"])
    assert {f: (out / f).read_bytes() for f in before} == before


def test_calibration_walk_refusals(monkeypatch, tmp_path):
    """The calibration starts inside 13500-13999 only, takes no --sources, needs both options, keeps one walk per run
    folder, does not write into a run folder that is not a calibration, and stops at a plant record of another
    status (an error, never a skip). The block's end stops the walk short (complete false)."""
    c, h, seen = _fake_calibration(monkeypatch, tmp_path)
    for argv in (["--calibration-from", "13499", "--calibration-n", "3"],
                 ["--calibration-from", "14000", "--calibration-n", "3"],
                 ["--calibration-from", "13122", "--calibration-n", "3"]):
        with pytest.raises(h.SeedRefused):
            c.main(["--name", "t-ref"] + argv)
    assert not (tmp_path / "runs" / "t-ref").exists() and seen["draws"] == []
    for argv in (["--calibration-from", "13500"], ["--calibration-n", "3"],
                 ["--calibration-from", "13500", "--calibration-n", "3", "--sources", "dev"]):
        with pytest.raises(SystemExit):
            c.main(["--name", "t-ref"] + argv)
    with pytest.raises(ValueError):
        c.calibration_walk(13500, 0, str(tmp_path / "d"))
    assert seen["draws"] == []
    c.main(["--name", "t-ref2", "--calibration-from", "13500", "--calibration-n", "1"])
    with pytest.raises(SystemExit, match="another start"):
        c.main(["--name", "t-ref2", "--calibration-from", "13502", "--calibration-n", "1"])
    other = tmp_path / "runs" / "t-dev"
    other.mkdir(parents=True)
    (other / "results.jsonl").write_text('{"id": "new/k13122"}\n', encoding="utf-8")
    with pytest.raises(SystemExit, match="not a calibration"):
        c.main(["--name", "t-dev", "--calibration-from", "13500", "--calibration-n", "1"])
    (tmp_path / "avmin-cal" / "draws" / "k13502.plant.json").write_text('{"k": 13502, "status": "error"}')
    with pytest.raises(RuntimeError, match="the walk stops"):
        c.calibration_walk(13500, 3, str(tmp_path / "avmin-cal" / "draws"))
    monkeypatch.setitem(CAL_PLANTS, 13995, ("station", None, (None,)))  # k mod 8 = 3; 13999 is 7, not in scope
    monkeypatch.setitem(CAL_PLANTS, 13998, ("train", "fixed", ("VFD",)))
    w = c.calibration_walk(13995, 5, str(tmp_path / "avmin-cal" / "draws"))
    assert w["counted"] == [13995] and not w["complete"] and w["k_last"] == 13998
    assert [(s["k"], s["supported"]) for s in w["slots"]] == [(13995, True), (13998, False)]


def test_calibration_report_names_the_chi2_nu_reading(monkeypatch, tmp_path):
    """calibration.json names the reading behind each row's chi2_nu (decide's primary reading: documented/ticket
    since A2) and lists the rows whose chi2_nu is not that reading's best world (a row decided on another reading:
    build 5's wide/ticket, say)."""
    c, h = _calibrate(monkeypatch, tmp_path)
    out = tmp_path / "runs" / "t-rep"
    out.mkdir(parents=True)
    doc = "documented/ticket"
    rows = [dict(id="a", chi2_nu=1.0, readings={"wide/ticket": dict(chi2_nu=1.0)}),
            dict(id="b", chi2_nu=1.2, readings={"wide/ticket": dict(chi2_nu=1.1), doc: dict(chi2_nu=1.2)}),
            dict(id="c", chi2_nu=0.9, readings={doc: dict(chi2_nu=0.9)}),
            dict(id="d", decision="REJECT", reasons=[dict(rule="R4")], readings={})]  # no best world, no chi2_nu
    (out / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    c.report(str(out), [])
    cal = json.loads((out / "calibration.json").read_text(encoding="utf-8"))
    assert cal["chi2_nu_reading"] == c.CHI2_NU_READING == "documented/ticket"
    assert cal["chi2_nu_reading_mismatch"] == ["a"]


def _tfit(monkeypatch):
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_tfit_rule as t

    return t


def _cal_json(path, nus, walk=True, dev=(), extra=None, top=None):
    """A stand-in calibration.json: one decision per chi2_nu (ids cal/k<13500+i>), with a complete walk from 13500
    (N = the number of draws); ``top`` adds top-level fields."""
    ids = [f"cal/k{13500 + i}" for i in range(len(nus))]
    dec = {i: dict(decision="ACCEPT", chi2_nu=v, development_item=("tuned on it" if i in dev else None))
           for i, v in zip(ids, nus, strict=True)}
    dec.update(extra or {})
    cal = dict(n=len(ids), decisions=dec, **(top or {}))
    if walk:
        cal["walk"] = dict(start=13500, n=len(ids), ids=ids, complete=True, k_last=13500 + len(ids))
    path.write_text(json.dumps(cal), encoding="utf-8")
    return str(path)


FRESH_NU = [1.139, 1.082] + [0.9 + 0.008 * i for i in range(18)]  # the fresh block's top two (AVMIN.md section 19)


def _expect(n):
    """The walk the stand-in rules fix: from 13500, N = n."""
    return dict(expect_start=13500, expect_n=n)


def test_tfit_rule_on_stand_in_calibrations(monkeypatch, tmp_path):
    """The T_fit rule on fake calibration.json files only: the smallest grid value with at most floor(0.05 n) draws
    above it; the floor; the cap and the draws it sends to the precondition check; a 0.05 grid; draws without a
    chi2_nu; the walk's counted draws only; the reading the chi2_nu comes from."""
    t = _tfit(monkeypatch)
    grid = "1.25,1.5,2,3"
    r = t.run(_cal_json(tmp_path / "a.json", FRESH_NU), grid, **_expect(20))
    assert r["T_fit"] == 1.25 and r["T_rule"] == 1.25 and r["n"] == 20 and r["allowed_above"] == 1
    assert not r["floor_binds"] and not r["cap_binds"] and r["above_T_fit"] == [] and r["draws_from"] == "walk"
    assert [row["above"] for row in r["table"]] == [0, 0, 0, 0] and r["chi2_nu_ranked"][0]["chi2_nu"] == 1.139
    assert r["input_sha256"] == hashlib.sha256((tmp_path / "a.json").read_bytes()).hexdigest()
    assert r["walk"] == dict(start=13500, n=20, k_last=13520) and r["chi2_nu_reading"] == t.NOT_RECORDED
    assert "as built" in r["reads_as"]
    r = t.run(str(tmp_path / "a.json"), grid, floor=1.5, **_expect(20))
    assert r["T_fit"] == 1.5 and r["T_rule"] == 1.25 and r["floor_binds"]
    # a 0.05 grid: with one draw allowed above, T_fit covers the second largest (1.082 -> 1.1); with none, the largest
    r = t.run(str(tmp_path / "a.json"), "step:0.05", cap=3, **_expect(20))
    assert r["T_fit"] == 1.1 and r["above_T_fit"] == ["cal/k13500"] and r["allowed_above"] == 1
    r = t.run(_cal_json(tmp_path / "b.json", FRESH_NU[:19]), "step:0.05", cap=3, **_expect(19))
    assert r["n"] == 19 and r["allowed_above"] == 0 and r["T_fit"] == 1.15
    # the cap binds: two draws above 3 when one is allowed
    nus = [3.5, 3.2, 2.5] + [1.0] * 17
    r = t.run(_cal_json(tmp_path / "c.json", nus), grid, **_expect(20))
    assert r["T_fit"] == 3.0 and r["T_rule"] is None and r["cap_binds"]
    assert r["to_precondition_check"] == ["cal/k13500", "cal/k13501"] and r["n_above_T_fit"] == 2
    assert [row["above"] for row in r["table"]] == [3, 3, 3, 2]
    r = t.run(str(tmp_path / "c.json"), grid, cap=2, **_expect(20))
    assert r["T_fit"] == 2.0 and r["cap_binds"] and r["rule"]["grid"] == [1.25, 1.5, 2.0] and r["n_above_T_fit"] == 3
    # one draw allowed above at n = 20, two at n = 40: 2.5 then 3.2 are covered
    r = t.run(_cal_json(tmp_path / "d.json", [3.2, 2.5] + [1.0] * 18), grid, **_expect(20))
    assert r["T_fit"] == 3.0 and not r["cap_binds"] and r["above_T_fit"] == ["cal/k13500"]
    r = t.run(_cal_json(tmp_path / "e.json", [3.5, 3.2, 2.5] + [1.0] * 37), grid, **_expect(40))
    assert r["allowed_above"] == 2 and r["T_fit"] == 3.0 and not r["cap_binds"]
    # draws without a finite chi2_nu (R0, R4, no record): left out of n, or counted above every value
    nus = [1.139, None, "nan"] + [1.0] * 17
    r = t.run(_cal_json(tmp_path / "f.json", nus), grid, **_expect(20))
    assert r["n"] == 18 and r["allowed_above"] == 0 and r["T_fit"] == 1.25
    assert r["without_chi2_nu"] == ["cal/k13501", "cal/k13502"]
    r = t.run(str(tmp_path / "f.json"), grid, missing="above", **_expect(20))
    assert r["n"] == 20 and r["allowed_above"] == 1 and r["cap_binds"] and r["T_fit"] == 3.0
    assert r["n_above_T_fit"] == 2
    # the walk's counted draws only; without a walk (--no-walk) every draw but the development items
    extra = {"cal/k13999": dict(decision="REJECT", chi2_nu=9.0)}
    top = dict(chi2_nu_reading="wide/ticket", chi2_nu_reading_mismatch=[])
    r = t.run(_cal_json(tmp_path / "g.json", FRESH_NU, extra=extra, top=top), grid, **_expect(20))
    assert r["n"] == 20 and r["T_fit"] == 1.25 and r["chi2_nu_reading"] == "wide/ticket"
    r = t.run(_cal_json(tmp_path / "h.json", FRESH_NU, walk=False, dev=("cal/k13500",), extra=extra), grid,
              no_walk=True)
    assert r["draws_from"] == "every draw (no walk)" and r["n"] == 20 and r["T_fit"] == 1.25
    assert r["above_T_fit"] == ["cal/k13999"] and r["walk"] is None
    assert r["left_out"] == [dict(id="cal/k13500", why="development item: tuned on it")]


def test_tfit_rule_refusals_and_command_line(monkeypatch, tmp_path, capsys):
    """Bad grids, an incomplete walk, a walk draw without a decision, a walk other than the expected one (or no
    expectation), a calibration.json without a walk unless --no-walk, a chi2_nu from another reading, no draws and a
    floor above the cap are refused; the command line prints the result, and --out writes it under the AV-min data
    folder only."""
    t = _tfit(monkeypatch)
    import avmin_harness as h

    assert t.parse_grid("3, 1.5,2,1.25") == ((1.25, 1.5, 2.0, 3.0), 3.0)
    assert t.parse_grid("step:0.25", cap=1.0) == ((0.25, 0.5, 0.75, 1.0), 1.0)
    assert t.parse_grid("step:0.05", cap=1.2)[0][-3:] == (1.1, 1.15, 1.2)
    for text, cap in (("", None), ("1.5,-1", None), ("1.5,x", None), ("step:0.05", None), ("step:0", 3),
                      ("1.5,2", 1.0)):
        with pytest.raises(ValueError):
            t.parse_grid(text, cap)
    grid = "1.25,1.5,2,3"
    # the walk the rules fix: start and N both required, both checked; --no-walk is for a run without a walk
    p = _cal_json(tmp_path / "x.json", FRESH_NU)
    for kw, msg in ((dict(), "needs --expect-start"), (dict(expect_start=13500), "needs --expect-start"),
                    (dict(expect_start=13502, expect_n=20), "not the expected"),
                    (dict(expect_start=13500, expect_n=25), "not the expected"),
                    (dict(no_walk=True, **_expect(20)), "holds a walk")):
        with pytest.raises(ValueError, match=msg):
            t.run(p, grid, **kw)
    q = _cal_json(tmp_path / "y.json", FRESH_NU, walk=False)
    for kw, msg in ((dict(), "holds no walk"), (dict(no_walk=True, **_expect(20)), "holds none")):
        with pytest.raises(ValueError, match=msg):
            t.run(q, grid, **kw)
    s = _cal_json(tmp_path / "z.json", FRESH_NU, top=dict(chi2_nu_reading="wide/ticket",
                                                          chi2_nu_reading_mismatch=["cal/k13501"]))
    with pytest.raises(ValueError, match="not the wide/ticket reading"):
        t.run(s, grid, **_expect(20))
    p = tmp_path / "w.json"
    _cal_json(p, FRESH_NU)
    cal = json.loads(p.read_text(encoding="utf-8"))
    cal["walk"]["complete"] = False
    p.write_text(json.dumps(cal), encoding="utf-8")
    with pytest.raises(ValueError, match="not complete"):
        t.run(str(p), grid, **_expect(20))
    cal["walk"]["complete"] = True
    del cal["decisions"]["cal/k13504"]
    p.write_text(json.dumps(cal), encoding="utf-8")
    with pytest.raises(ValueError, match="no decision"):
        t.run(str(p), grid, **_expect(20))
    with pytest.raises(ValueError):
        t.run(_cal_json(tmp_path / "n.json", [None, None]), grid, **_expect(2))
    with pytest.raises(ValueError):
        t.apply_rule([("a", 1.0)], (1.25, 1.5), 1.5, floor=2.0)
    with pytest.raises(ValueError):
        t.apply_rule([("a", 1.0)], (1.25, 1.5), 1.5, missing="drop")
    walk = ["--expect-start", "13500", "--expect-n", "20"]
    with pytest.raises(SystemExit):
        t.main([str(p), "--grid", grid, *walk])
    monkeypatch.setattr(h, "DATA", str(tmp_path).replace("\\", "/"))
    run = tmp_path / "runs" / "t-cal"
    run.mkdir(parents=True)
    _cal_json(run / "calibration.json", FRESH_NU)
    with pytest.raises(SystemExit, match="needs --expect-start"):
        t.main([str(run), "--grid", grid])
    res = t.main([str(run), "--grid", grid, *walk, "--out", str(tmp_path / "tfit" / "tfit.json")])
    assert res["T_fit"] == 1.25 and json.loads(capsys.readouterr().out)["T_fit"] == 1.25
    assert json.loads((tmp_path / "tfit" / "tfit.json").read_text(encoding="utf-8"))["T_fit"] == 1.25
    with pytest.raises(RuntimeError):
        t.main([str(run), "--grid", grid, *walk, "--out", "C:/temp/tfit.json"])
    assert t.main([q, "--grid", grid, "--no-walk"])["draws_from"] == "every draw (no walk)"


# ------------------------------------------- build 5 (a): grading with the gate's own tolerance, and the regrade tool
# RESULTS-AVMIN-B4-GATE-2026-10-10: on census draws the harness graded magnitudes against the gate's A5.1 floor
# (harness_tol_floor). On k13104 the gate's tol is 2.42 against a floor of 1.0, so AV-min's R2b (miss 2.29) was false.

GATE_GOLD = dict(kind="diagnosis", label="identified", faults=["wrong_impeller_or_trim"],
                 magnitudes={"wrong_impeller_or_trim": dict(value=10.21, tol=1.0)}, tol_source="harness_tol_floor",
                 source="harness: task.faults (signed sensor magnitudes); tol = the gate's A5.1 floor")
R1_FILES = {"task.md": "ticket\n", "data/historian.csv": "t,v\n0,1\n", "plant.inp": "[TITLE]\n"}
RUNS = "D:/worldparts-data/avmin/runs"
GATE = "D:/worldparts-data/avmin/gate"


def _r1(root, files=R1_FILES):
    """A bundle's r1 folder with these files and a task.json (which AV-min never reads)."""
    for rel, text in dict(files, **{"task.json": '{"generator": "G-ind"}'}).items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    return root


def _gate_run(root, name, k=13999, stage="full", tol=2.42, accepted=True, rejections=(), screen_rejections=(),
              done=True, checks_ok=True, files=R1_FILES, gold=GATE_GOLD, ended="2026-10-10 21:14:18",
              pickle_sha="p" * 64):
    """A gate run folder as D:/worldparts-data/avmin/gate/gate_run.py writes it (summary.json, DONE.json last,
    bundle/r1), with the fields the harness reads. tol None: the gate gave no tolerance."""
    d = os.path.join(root, name)
    _r1(os.path.join(d, "bundle", "r1"), files)
    mags = gold.get("magnitudes", {})
    truth = {f: dict(value=m["value"], tol=tol) for f, m in mags.items()}
    stats = {f: dict(sd=tol / 3.0, W=0.19, half95=1.45, determinable=True, tol=tol, floor=m["tol"],
                     range=[0.0, 15.0]) for f, m in mags.items()} if tol is not None else None
    if stage == "full" and screen_rejections:
        result = dict(stage="full", stage_reached="screen", accepted=False,
                      rejections=[list(r) for r in screen_rejections])
    elif stage == "full":
        result = dict(stage="full", stage_reached="validation", accepted=accepted,
                      rejections=[list(r) for r in rejections], n_real=75, magnitude_stats=stats,
                      magnitude_truth=truth if tol is not None else {})
    elif screen_rejections:
        result = dict(stage="tol", screen_rejections=[list(r) for r in screen_rejections],
                      verdict="screen rejects: the gate would not admit this draw, so it has no tolerance")
    else:
        result = dict(stage="tol", screen_rejections=[], n_oracle=50, tol_ok=True, magnitude_stats=stats,
                      key_rejections=[list(r) for r in rejections],
                      truth=dict(magnitudes=truth) if tol is not None else {}, verdict="tolerance computed")
    summary = dict(run=name, stage=stage, k=k, draw=dict(pickle_sha256=pickle_sha),
                   provenance=dict(commit_short="bc70aa3", seqval_code_hash_full="d8" * 32),
                   checks=dict(k=k, ok=checks_ok, gold=dict(fresh=gold, equal=checks_ok)), result=result,
                   ended=ended, cpu_s=100.0)
    with open(os.path.join(d, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh)
    if done:
        with open(os.path.join(d, "DONE.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(ended=ended), fh)
    return d


def _harness(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as h

    monkeypatch.setattr(h, "DATA", str(tmp_path).replace("\\", "/"))
    return h


TRIM = "wrong_impeller_or_trim"


def test_gate_tol_lookup_takes_a_finished_gate_run_of_the_same_draw(monkeypatch, tmp_path):
    """A finished gate run (DONE.json) on the same draw gives the gold its tol: tol_source 'gate', the run recorded
    with its stage, verdict and floors. A full run is preferred to a tol-stage run (more oracle realisations, and the
    gate's own answer key); a run in progress, or of another draw, is not read. Switched off, the gold is the floor."""
    h = _harness(monkeypatch, tmp_path)
    groot = h.gate_root()
    assert groot.replace("\\", "/") == str(tmp_path / "gate").replace("\\", "/")
    _gate_run(groot, "tol-a-k13999", stage="tol", tol=2.40, ended="2026-10-10 20:00:00")
    _gate_run(groot, "full-a-k13999", tol=2.42)
    _gate_run(groot, "full-b-k13999", tol=9.0, done=False, ended="2026-10-11 09:00:00")  # in progress
    _gate_run(groot, "full-c-k13998", k=13998, tol=7.0)  # another draw
    r1 = _r1(str(tmp_path / "item" / "r1"))
    bsha = h.bundle_sha_of(r1)
    assert set(bsha) == set(R1_FILES)  # task.json is not compared
    floor = json.loads(json.dumps(GATE_GOLD))
    gold, info = h.with_gate_tol(floor, 13999, bsha, pickle_sha="p" * 64)
    assert gold["tol_source"] == "gate" and gold["magnitudes"][TRIM] == dict(value=10.21, tol=2.42)
    g = gold["gate"]
    assert (g["run"], g["stage"], g["admitted"], g["how"]) == ("full-a-k13999", "full", True, "lookup")
    assert g["tol"] == {TRIM: 2.42} and g["floor"] == {TRIM: 1.0} and g["commit"] == "bc70aa3"
    assert "gate run full-a-k13999" in gold["source"]
    assert info["mode"] == "auto" and info["chosen"] == "full-a-k13999"
    assert info["considered"] == ["full-a-k13999", "tol-a-k13999"] and info["skipped"] == []
    assert floor == GATE_GOLD  # the gold handed in is not changed
    # the tol stage alone gives its tol (50 oracle realisations); it does not decide admission
    shutil.rmtree(os.path.join(groot, "full-a-k13999"))
    gold, info = h.with_gate_tol(floor, 13999, bsha)
    assert gold["magnitudes"][TRIM]["tol"] == 2.40 and gold["gate"]["stage"] == "tol"
    assert gold["gate"]["admitted"] is None
    # switched off: the floor, and no gate run read
    gold, info = h.with_gate_tol(floor, 13999, bsha, lookup=False)
    assert gold == GATE_GOLD and info == dict(mode="off", chosen=None, considered=[], skipped=[])
    # no gate run of this draw
    gold, info = h.with_gate_tol(floor, 13997, bsha)
    assert gold == GATE_GOLD and info["mode"] == "auto" and info["chosen"] is None


def test_gate_tol_needs_the_same_draw_and_an_explicit_run_must_be_it(monkeypatch, tmp_path):
    """A gate run is used only when its own identity checks passed and its bundle (every file AV-min reads), its gold's
    names and values and, when known, its pickle are the draw's. Others are skipped, with the reason. An explicit run
    applies to its own draw whether or not the lookup is on; one that is not finished or not the draw stops the run."""
    h = _harness(monkeypatch, tmp_path)
    groot = h.gate_root()
    _gate_run(groot, "full-x-k13999", tol=3.0, files=dict(R1_FILES, **{"data/historian.csv": "t,v\n0,2\n"}))
    _gate_run(groot, "full-y-k13999", tol=3.1, checks_ok=False)
    _gate_run(groot, "full-z-k13999", tol=3.2, gold=dict(GATE_GOLD, magnitudes={TRIM: dict(value=9.515, tol=1.0)}))
    _gate_run(groot, "tol-w-k13999", stage="tol", tol=2.4)
    bsha = h.bundle_sha_of(_r1(str(tmp_path / "item" / "r1")))
    gold, info = h.with_gate_tol(GATE_GOLD, 13999, bsha)
    assert info["chosen"] == "tol-w-k13999" and gold["magnitudes"][TRIM]["tol"] == 2.4
    why = {s["run"]: " ".join(s["why"]) for s in info["skipped"]}
    assert set(why) == {"full-x-k13999", "full-y-k13999", "full-z-k13999"}
    assert "data/historian.csv" in why["full-x-k13999"] and "identity checks" in why["full-y-k13999"]
    assert "value" in why["full-z-k13999"]
    gold, info = h.with_gate_tol(GATE_GOLD, 13999, bsha, pickle_sha="q" * 64)  # another pickle
    assert info["chosen"] is None and gold == GATE_GOLD and len(info["skipped"]) == 4
    gold, info = h.with_gate_tol(GATE_GOLD, 13999, bsha, runs=["tol-w-k13999"], lookup=False)
    assert info["mode"] == "explicit" and gold["tol_source"] == "gate" and gold["gate"]["how"] == "explicit"
    with pytest.raises(h.GateMismatch, match="historian"):
        h.with_gate_tol(GATE_GOLD, 13999, bsha, runs=[os.path.join(groot, "full-x-k13999")])
    _gate_run(groot, "full-v-k13999", done=False)
    with pytest.raises(h.GateMismatch, match="not finished"):
        h.with_gate_tol(GATE_GOLD, 13999, bsha, runs=["full-v-k13999"])
    _gate_run(groot, "full-u-k13998", k=13998)  # an explicit run of another draw does not apply here
    gold, info = h.with_gate_tol(GATE_GOLD, 13999, bsha, runs=["full-u-k13998"], lookup=False)
    assert info["mode"] == "off" and gold == GATE_GOLD


def test_a_draw_the_gate_does_not_admit_keeps_the_floor_with_the_gates_verdict(monkeypatch, tmp_path):
    """k13112's case: the gate's screen rejects the draw (W > 0.2), so it has no tolerance. The gold keeps the floor
    (tol_source harness_tol_floor) and records the gate's verdict. A full gate that rejects after computing its tol
    (here an estimator rule) still gives the gate's own tol, with the verdict. A no-fault gold only gains the
    verdict."""
    h = _harness(monkeypatch, tmp_path)
    groot = h.gate_root()
    bsha = h.bundle_sha_of(_r1(str(tmp_path / "item" / "r1")))
    rej = ("magnitude_W", "oracle", f"{TRIM}: W = 0.322 > 0.2 (95 % interval [7.129, 11.96])")
    _gate_run(groot, "tol-r-k13999", stage="tol", tol=None, screen_rejections=[rej])
    gold, info = h.with_gate_tol(GATE_GOLD, 13999, bsha)
    assert gold["tol_source"] == "harness_tol_floor" and gold["magnitudes"] == GATE_GOLD["magnitudes"]
    g = gold["gate"]
    assert (g["run"], g["admitted"], g["tol"]) == ("tol-r-k13999", False, None)
    assert g["rejections"] == [list(rej)] and "no tol" in g["note"] and info["chosen"] == "tol-r-k13999"
    _gate_run(groot, "full-s-k13999", tol=None, screen_rejections=[rej])  # the full gate stops at the same screen
    gold, _ = h.with_gate_tol(GATE_GOLD, 13999, bsha)
    assert gold["gate"]["run"] == "full-s-k13999" and gold["gate"]["admitted"] is False
    assert gold["tol_source"] == "harness_tol_floor"
    shutil.rmtree(os.path.join(groot, "full-s-k13999"))
    _gate_run(groot, "full-r-k13999", tol=2.5, accepted=False, rejections=[("naive_fail", "naive", "fails")])
    gold, _ = h.with_gate_tol(GATE_GOLD, 13999, bsha)
    assert gold["tol_source"] == "gate" and gold["magnitudes"][TRIM]["tol"] == 2.5
    assert gold["gate"]["admitted"] is False and gold["gate"]["rejections"][0][0] == "naive_fail"
    nf = dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={}, source="harness: task.faults empty")
    _gate_run(groot, "full-n-k13996", k=13996, gold=nf, tol=None)
    gold, _ = h.with_gate_tol(nf, 13996, bsha)
    assert "tol_source" not in gold and gold["gate"]["run"] == "full-n-k13996" and gold["gate"]["admitted"] is True


def test_calibrate_and_harness_hand_avmin_the_gate_tol_and_record_it(monkeypatch, tmp_path):
    """avmin_calibrate (the census path) looks up the gate run before each AV-min run: the gold AV-min is handed
    carries the gate's tol, and the results.jsonl row records tol_source, the gate run, the lookup, and that the R2b
    is no longer provisional. --no-gate-tol keeps the floor; --gate-run names a run. The harness's run command takes
    the same options; a gold from a truth file (dev bundles) is never changed."""
    c, h = _calibrate(monkeypatch, tmp_path)
    _fresh_drawn(tmp_path, 13003)
    _gate_run(h.gate_root(), "full-a-k13003", k=13003, tol=2.42)
    scope = dict(generator="G-ind", stratum="single", archetype="station", cell="F3/G-ind", in_scope=True)

    def render(pkl, k, bdir, check_determinism=False):
        _r1(os.path.join(bdir, "r1"))
        return dict(gold=json.loads(json.dumps(GATE_GOLD)), scope=scope, prov=dict(pickle_sha256="p" * 64))

    seen = []
    best = dict(id=f"{TRIM}@P1", cls=[TRIM], mags={TRIM: 7.92}, nu=1.0)
    decision = dict(decision="REJECT", reasons=[dict(rule="R2b", detail="x")], best=best, readings={},
                    cost=dict(cpu_s=1.0))

    def run(item, out, extra=()):
        seen.append(json.loads(json.dumps(item["gold"])))
        return json.loads(json.dumps(decision)), 2.0, "cmd", 0

    monkeypatch.setattr(c, "draw_new", lambda k, out_dir: (os.path.join(out_dir, f"k{k}.pkl"), None))
    monkeypatch.setattr(h, "render_pickle", render)
    monkeypatch.setattr(h, "run_avmin", run)
    monkeypatch.setattr(c, "sigma_gen", lambda pkl: {})

    def row(name):
        p = tmp_path / "runs" / name / "results.jsonl"
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()][0]

    c.main(["--name", "t-gate", "--sources", "new:13003-13003"])
    g = seen[-1]
    assert g["tol_source"] == "gate" and g["magnitudes"][TRIM]["tol"] == 2.42 and g["gate"]["run"] == "full-a-k13003"
    r = row("t-gate")
    assert r["tol_source"] == "gate" and r["gate"]["run"] == "full-a-k13003" and r["gate_lookup"]["mode"] == "auto"
    assert r["provisional_R2b"] is False and r["gold"]["magnitudes"][TRIM]["tol"] == 2.42
    c.main(["--name", "t-gate-off", "--sources", "new:13003-13003", "--no-gate-tol"])
    assert seen[-1] == GATE_GOLD
    r = row("t-gate-off")
    assert r["tol_source"] == "harness_tol_floor" and r["provisional_R2b"] is True and r["gate_lookup"]["mode"] == "off"
    c.main(["--name", "t-gate-x", "--sources", "new:13003-13003", "--no-gate-tol", "--gate-run", "full-a-k13003"])
    assert seen[-1]["tol_source"] == "gate" and row("t-gate-x")["gate_lookup"]["mode"] == "explicit"
    a = h.build_parser().parse_args(["run", "--name", "x", "--gate-run", "a", "--gate-run", "b", "--no-gate-tol"])
    assert a.gate_run == ["a", "b"] and a.no_gate_tol is True
    a = h.build_parser().parse_args(["run", "--name", "x"])
    assert a.gate_run == [] and a.no_gate_tol is False
    dev = dict(id="dev/ops-f3-002", r1=str(tmp_path / "nowhere"), gold=dict(GATE_GOLD, source="truth/dev/x"))
    assert h.apply_gate_tol(dev)["gold"] == dev["gold"] and dev["gate_lookup"]["mode"] == "n/a"


def test_avmin_is_handed_a_gold_without_the_gate_record(monkeypatch, tmp_path):
    """Review of build 5: the gold AV-min opens holds only what the grading reads, the tol among it. The gate run's
    record (its name and folder, which name the draw, its verdict and its screen's rejection text, the gate's own
    answer to R2m's question) stays with the harness: the results.jsonl row and run_provenance.json. A floor gold,
    with or without a gate verdict beside it, is handed exactly as build 4 handed it."""
    h = _harness(monkeypatch, tmp_path)
    groot = h.gate_root()
    _gate_run(groot, "full-a-k13999", tol=2.42)
    rej = ("magnitude_W", "oracle", f"{TRIM}: W = 0.322 > 0.2 (95 % interval [7.129, 11.96])")
    _gate_run(groot, "tol-r-k13998", k=13998, stage="tol", tol=None, screen_rejections=[rej])
    r1 = _r1(str(tmp_path / "item" / "r1"))
    handed = []

    class P:
        stdout, stderr, returncode = "", "", 0

    def fake_run(cmd, **kw):
        with open(cmd[cmd.index("--gold") + 1], encoding="utf-8") as fh:
            handed.append(json.load(fh))
        o = cmd[cmd.index("--out") + 1]
        os.makedirs(o, exist_ok=True)
        with open(os.path.join(o, "decision.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(decision="ACCEPT", reasons=[], agentview_hash="y", cost=dict(cpu_s=1.0)), fh)
        return P()

    monkeypatch.setattr(h.subprocess, "run", fake_run)
    monkeypatch.setattr(h, "code_provenance", lambda: dict(commit="x", agentview_dirty=False, agentview_hash="y"))
    for k, run, src in ((13999, "full-a-k13999", "gate"), (13998, "tol-r-k13998", "harness_tol_floor")):
        item = dict(id=f"new/k{k}", r1=r1, gold=json.loads(json.dumps(GATE_GOLD)), k=k, scope=dict(in_scope=True),
                    pickle_sha256="p" * 64)
        h.apply_gate_tol(item)
        assert item["gold"]["gate"]["run"] == run and item["gold"].get("tol_source") == src
        out = tmp_path / f"out{k}"
        rec, wall, cmd, rc = h.run_avmin(item, str(out))
        g = handed[-1]
        assert "gate" not in g and run not in json.dumps(g) and f"k{k}" not in json.dumps(g)
        assert set(g) <= {"kind", "label", "faults", "magnitudes", "tol_source", "source"}
        assert g["magnitudes"] == item["gold"]["magnitudes"] and g["tol_source"] == src
        if src != "gate":
            assert g == GATE_GOLD  # build 4's gold, unchanged
        prov = json.loads((out / "run_provenance.json").read_text(encoding="utf-8"))
        assert prov["gate"]["run"] == run and prov["gate_lookup"]["chosen"] == run and prov["tol_source"] == src
        row = h.summarize(item, rec, wall, cmd)
        assert row["gate"]["run"] == run and row["gold"]["gate"]["run"] == run


def test_calibration_records_the_bounds_of_w_not_only_its_estimate(monkeypatch, tmp_path):
    """Review of build 5: with the early stop, a 'bounded' interval's W sits just above DET_W by construction (k13104:
    W 0.2017, the search stopped at W_inner 0.2012), so W alone would bias a calibration of DET_W downwards. The
    results.jsonl row and calibration.json carry, per magnitude, W with its kind, W_inner, W_outer, outer_certified
    and ref_certified, and the stage's early_stop."""
    c, h = _calibrate(monkeypatch, tmp_path)
    mags = {TRIM: dict(W=0.2017, W_inner=0.2012, W_outer=None, outer_certified=False, ref_certified=True,
                       determinable=False, kind="bounded", lo=7.74, hi=10.77)}
    rec = dict(decision="REJECT", reasons=[dict(rule="R2m", detail="x")], cost=dict(cpu_s=1.0),
               magnitude_interval=dict(on=True, settings=["wide"], early_stop=True, cpu_s=146.0),
               readings={"wide/ticket": dict(best=dict(cls=[TRIM], id="t"), grade=dict(kind="R2m"), competitor=None,
                                             dchi2=None, chi2_nu=1.0, R3={"ln3": False},
                                             magnitude_intervals=dict(world="t", magnitudes=mags))})
    item = dict(id="new/k13104", gold=GATE_GOLD, scope=dict(in_scope=True))
    row = h.summarize(item, rec, 1.0, "cmd")
    w = row["magnitude_interval"]["W"][TRIM]
    assert row["magnitude_interval"]["early_stop"] is True
    assert {k: w[k] for k in ("W", "W_inner", "W_outer", "outer_certified", "ref_certified", "kind")} == {
        k: mags[TRIM][k] for k in ("W", "W_inner", "W_outer", "outer_certified", "ref_certified", "kind")}
    out = tmp_path / "runs" / "t-w"
    out.mkdir(parents=True)
    (out / "results.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    c.report(str(out), [])
    cal = json.loads((out / "calibration.json").read_text(encoding="utf-8"))
    d = cal["decisions"]["new/k13104"]
    assert d["magnitude_W"][TRIM]["W_inner"] == 0.2012 and d["magnitude_W"][TRIM]["kind"] == "bounded"
    assert d["magnitude_interval_early_stop"] is True


@pytest.mark.skipif(not os.path.isfile(os.path.join(GATE, "full-20261010-k13104", "DONE.json"))
                    or not os.path.isfile(os.path.join(GATE, "tol-20261010-k13112", "DONE.json"))
                    or not os.path.isdir(os.path.join(CALIB, "k13104", "r1")), reason="gate runs or bundles absent")
def test_gate_tol_from_the_real_gate_runs_on_k13104_and_k13112(monkeypatch):
    """The two finished gate runs of RESULTS-AVMIN-B4-GATE-2026-10-10 on the census bundles AV-min read: k13104 gets
    the full gate's tol 2.42 (accepted); k13112 keeps the floor, with the screen's W rejection recorded."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as h

    out = {}
    for k, run in ((13104, "full-20261010-k13104"), (13112, "tol-20261010-k13112")):
        b = os.path.join(CALIB, f"k{k}")
        gold = json.load(open(os.path.join(b, "gold.json"), encoding="utf-8"))
        psha = json.load(open(os.path.join(b, "provenance.json"), encoding="utf-8"))["pickle_sha256"]
        out[k] = h.with_gate_tol(gold, k, h.bundle_sha_of(os.path.join(b, "r1")), psha, runs=[run], lookup=False)
    g, info = out[13104]
    assert g["tol_source"] == "gate" and g["magnitudes"][TRIM]["tol"] == pytest.approx(2.422814587609318, abs=1e-12)
    assert g["gate"]["admitted"] is True and g["gate"]["floor"] == {TRIM: 1.0} and info["mode"] == "explicit"
    g, info = out[13112]
    assert g["tol_source"] == "harness_tol_floor" and g["magnitudes"][TRIM]["tol"] == 1.0
    assert g["gate"]["admitted"] is False and g["gate"]["rejections"][0][0] == "magnitude_W"


def _rules_json(cands, gold, full=None, search=None, t_fit=None):
    """decision.json's outcome fields from the real rules() on stand-in candidates, with the gold, as written (R1 at
    ``t_fit``, OD8b; None: decide's default)."""
    from agentview.decide.pipeline import _jsonable, rules

    rec = {}
    s = search
    if s is None:
        s = type("Srch", (), {})()
        s.ctx = type("C", (), {"counts": {}, "world": {"wide": type("W", (), {"nuisance": lambda self: []})()}})()
    rules(rec, s, full if full is not None else {"wide": cands}, gold, t_fit=t_fit)
    rec["gold"] = gold
    return json.loads(json.dumps(_jsonable(rec)))


def _gold_tv(tol):
    return dict(label="identified", faults=["throttled_valve"],
                magnitudes={"throttled_valve": dict(value=37.1, tol=tol)})


def _gold_pair(tol):
    return dict(label="identified", faults=["throttled_valve", TRIM],
                magnitudes={"throttled_valve": dict(value=37.1, tol=tol), TRIM: dict(value=6.0, tol=1.0)})


def test_regrade_is_the_rules_under_another_tol(monkeypatch):
    """research/avmin_regrade.py recomputes, from a saved decision.json alone, what the rules give under another gold
    tol: every reading's grade, the reasons (R1 and R3 kept, R2 regraded with F4's fields), the decision, the flags and
    the unlogged-input reading. Given the record's own gold it reproduces the record exactly; given another tol it
    gives exactly what rules() gives with that tol."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    def stopped(cand):
        cand.hyd.converged, cand.hyd.stop = False, "budget"
        return cand

    tv = "throttled_valve"
    cases = {
        "R2b, stopped, an unconverged competitor near": (
            [stopped(_cand([tv], 1000.0, {tv: 45.0})), stopped(_cand(["pipe_scaling"], 1003.0, {"pipe_scaling": 8.0}))],
            _gold_tv),
        "R2b, converged": ([_cand([tv], 1000.0, {tv: 45.0}), _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})],
                           _gold_tv),
        "R1 and R2b": ([_cand([tv], 3000.0, {tv: 45.0}), _cand(["pipe_scaling"], 3500.0)], _gold_tv),
        "R2b and R3": ([_cand([tv], 1000.0, {tv: 45.0}), _cand(["pipe_scaling"], 1001.0, {"pipe_scaling": 9.0})],
                       _gold_tv),
        "R2a": ([_cand(["pipe_scaling"], 1000.0, {"pipe_scaling": 9.0}), _cand([tv], 1200.0, {tv: 36.0})], _gold_tv),
        "a pair, one magnitude off": (
            [_cand([tv, TRIM], 1000.0, {tv: 45.0, TRIM: 6.5}), _cand([tv], 1200.0, {tv: 36.0})], _gold_pair),
    }
    tols = (1.0, 5.0, 8.0, 12.0)
    for name, (cands, gold_of) in cases.items():
        recs = {t: _rules_json(cands, gold_of(t)) for t in tols}
        for t0 in tols:
            assert rg.differences(recs[t0], rg.regrade_record(recs[t0], recs[t0]["gold"])) == [], (name, t0)
            for t1 in tols:
                assert rg.differences(recs[t1], rg.regrade_record(recs[t0], gold_of(t1))) == [], (name, t0, t1)
    # what the tool is for: the R2b becomes correct, the REJECT an ACCEPT, and an ACCEPT's flag appears
    cands = cases["R2b, stopped, an unconverged competitor near"][0]
    r5 = _rules_json(cands, _gold_tv(5.0))
    r12 = rg.regrade_record(r5, _gold_tv(12.0))
    assert [r["rule"] for r in r5["reasons"]] == ["R2b"] and any(f.startswith("R2b from") for f in r5["flags"])
    assert r12["decision"] == "ACCEPT" and r12["reasons"] == [] and r12["readings"]["wide/ticket"]["grade"]["correct"]
    assert any("hidden R3" in f for f in r12["flags"]) and not any(f.startswith("R2b") for f in r12["flags"])
    assert r12["unlogged_input_reading"]["decision"] == "ACCEPT"
    assert rg.differences(r5, r12) != []
    assert rg.regrade_record(dict(decision="REJECT", reasons=[dict(rule="R4", detail="budget")]), _gold_tv(5.0)) is None


def test_regrade_leaves_a_narrow_reading_that_is_not_graded(monkeypatch):
    """F3's stand-in station: the narrow readings are not graded (an unresolved narrow world could change them). The
    regrade keeps them so under any tol, and still equals rules() under the other tol, flags included."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    from agentview.decide.pipeline import full_pass
    from agentview.fit.classes import make_cands, within_parsimony

    s = _f3_search({TV3: dict(wide=10000.0, m=40.0, clip=[(10500.0, 40.0, "budget"), (10450.0, 30.0, "budget"),
                                                          (10300.0, 25.0, "budget"), (10200.0, 21.0, "budget")],
                              centre=[(10900.0, 39.0, "budget")]),
                    BSS3: dict(wide=10003.0, m=1.0, clip=[(10004.0, 1.0, "budget")]),
                    LSL3: dict(wide=10900.0, m=1.0, clip=[(11500.0, 1.0, "budget")])})
    cands = within_parsimony(make_cands(s, "wide", [s.none] + list(s.singles.values())), False)
    full = full_pass(s, cands, s.slack(), ("wide", "narrow"))
    recs = {t: _rules_json(None, _gold_tv(t), full=full, search=s) for t in (1.0, 5.0)}
    assert recs[5.0]["decision"] == "ACCEPT" and [r["rule"] for r in recs[1.0]["reasons"]] == ["R2b"]
    for t in (1.0, 5.0):
        for key in ("narrow/ticket", "narrow/labeller"):
            assert recs[t]["readings"][key]["graded"] is False
    assert rg.differences(recs[1.0], rg.regrade_record(recs[5.0], _gold_tv(1.0))) == []
    assert rg.differences(recs[5.0], rg.regrade_record(recs[1.0], _gold_tv(5.0))) == []
    out = rg.regrade_record(recs[5.0], _gold_tv(0.5))
    assert out["readings"]["narrow/ticket"]["grade"]["correct"] is None


def _b4_records():
    import glob

    return sorted(glob.glob(os.path.join(RUNS, "b4-fresh2-20261010-k*", "new__k*", "decision.json")))


@pytest.mark.skipif(len(_b4_records()) != 20, reason="the build-4 fresh-block records are absent")
def test_regrade_reproduces_the_saved_build4_records_and_flips_k13104_with_the_gates_tol(monkeypatch):
    """Every saved build-4 decision of the fresh block, regraded with its own gold, is reproduced exactly (grades,
    reasons, decision, flags, unlogged-input reading). k13104 regraded with the full gate's tol 2.42 (gate run
    full-20261010-k13104) is correct: its R2b (trim 7.92 against 10.21) goes, and the decision is ACCEPT."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    for p in _b4_records():
        with open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
        assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == [], p
    p = next(x for x in _b4_records() if "k13104" in x)
    with open(p, encoding="utf-8") as fh:
        rec = json.load(fh)
    gold = json.loads(json.dumps(rec["gold"]))
    gold["magnitudes"][TRIM]["tol"] = 2.422814587609318
    out = rg.regrade_record(rec, gold)
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["reasons"]] == ["R2b"]
    assert out["decision"] == "ACCEPT" and out["reasons"] == [] and out["readings"]["wide/ticket"]["grade"]["correct"]
    assert out["readings"]["narrow/ticket"]["graded"] is False and not any(f.startswith("R2b") for f in out["flags"])


def test_regrade_writes_a_json_line_per_draw(monkeypatch, tmp_path, capsys):
    """avmin_regrade --runs <glob> reads each run's results.jsonl and decision.json, takes the new tol from a gate run
    (named, or looked up as the harness does, with the same identity checks against decision.json's bundle_sha256)
    or from --tol, and writes one JSON line per draw: whether the record is reproduced, the tol used and its source,
    each magnitude's miss against both tols, the record's and the regraded decision. AV-min is not run."""
    h = _harness(monkeypatch, tmp_path)
    import avmin_regrade as rg

    tv = "throttled_valve"
    cands = [_cand([tv], 1000.0, {tv: 45.0}), _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})]
    bsha = h.bundle_sha_of(_r1(str(tmp_path / "item" / "r1")))
    for k in (13998, 13999):
        gold = dict(_gold_tv(5.0), kind="diagnosis", tol_source="harness_tol_floor", source="harness: x")
        rec = dict(_rules_json(cands, gold), bundle_sha256=bsha, agentview_hash="a" * 64)
        d = tmp_path / "runs" / f"t-k{k}" / f"new__k{k}"
        d.mkdir(parents=True)
        (d / "decision.json").write_text(json.dumps(rec), encoding="utf-8")
        (d.parent / "results.jsonl").write_text(json.dumps(dict(id=f"new/k{k}", k=k)) + "\n", encoding="utf-8")
    _gate_run(h.gate_root(), "full-a-k13999", k=13999, tol=12.0, gold=dict(_gold_tv(5.0), kind="diagnosis"))
    runs = str(tmp_path / "runs" / "t-k*")
    rg.main(["--name", "t-rg", "--runs", runs, "--gate-run", "full-a-k13999", "--no-gate-lookup"])
    lines = [json.loads(x) for x in (tmp_path / "regrade" / "t-rg" / "regrade.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert [ln["k"] for ln in lines] == [13998, 13999] and all(ln["reproduces"] for ln in lines)
    a, b = lines
    assert a["tol"]["source"] == "record" and not a["changed"] and a["regraded"]["decision"] == "REJECT"
    assert b["tol"]["source"] == "gate" and b["tol"]["gate"]["run"] == "full-a-k13999" and b["changed"]
    assert (b["record"]["decision"], b["regraded"]["decision"]) == ("REJECT", "ACCEPT")
    m = b["misses"][tv]
    assert (m["fitted"], m["gold"], m["tol_record"], m["tol_new"]) == (45.0, 37.1, 5.0, 12.0)
    assert m["miss"] == pytest.approx(7.9) and (m["within_record"], m["within_new"]) == (False, True)
    assert "R2b -> correct" in b["change"] and "REJECT -> ACCEPT" in b["change"]
    assert len([x for x in capsys.readouterr().out.splitlines() if x.startswith("{")]) == 2
    rg.main(["--name", "t-rg2", "--runs", runs, "--no-gate-lookup", "--tol", f"13998:{tv}=8.5"])
    a, b = [json.loads(x) for x in (tmp_path / "regrade" / "t-rg2" / "regrade.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert a["tol"]["source"] == "explicit" and a["regraded"]["decision"] == "ACCEPT" and b["tol"]["source"] == "record"
    rg.main(["--name", "t-rg3", "--runs", runs])  # the lookup on: it finds the gate run of k13999
    b = [json.loads(x) for x in (tmp_path / "regrade" / "t-rg3" / "regrade.jsonl").read_text(
        encoding="utf-8").splitlines()][1]
    assert b["tol"]["source"] == "gate" and b["tol"]["lookup"]["mode"] == "auto"


# --------------------------------------------------------------------------------- isolation (slow, end to end)

AUDIT_RUNNER = r"""
import sys, os, json
log = []
def hook(ev, args):
    if ev == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        p = os.fsdecode(args[0])
        mode = args[1] if len(args) > 1 else "r"
        log.append([os.path.abspath(p), str(mode)])
sys.addaudithook(hook)
from agentview.__main__ import main
rc = main(sys.argv[1:-1])
import agentview, pkgutil, importlib
mods = sorted(m for m in sys.modules)
with open(sys.argv[-1], "w", encoding="utf-8") as fh:
    json.dump(dict(opens=log, modules=mods, rc=rc), fh)
"""


def _isolated_run(tag, mutate=None, gold=None, budget=None):
    h = hashlib.sha256(tag.encode()).hexdigest()[:12]
    base = os.path.join(SCRATCH, "test-" + h)
    shutil.rmtree(base, ignore_errors=True)
    b = os.path.join(base, "b")
    shutil.copytree(os.path.join(DEV, "ops-f3-003", "r1"), b, ignore=shutil.ignore_patterns("task.json"))
    os.makedirs(os.path.join(base, "g"))
    os.makedirs(os.path.join(base, "cwd"))
    gp = os.path.join(base, "g", "gold.json")
    g = gold or json.load(open(os.path.join(ROOT, "truth", "dev", "ops-f3-003.truth.json"),
                                encoding="utf-8"))["keys"]["diagnosis"]
    json.dump(g, open(gp, "w", encoding="utf-8"))
    if mutate:
        mutate(b)
    out = os.path.join(base, "out")
    audit = os.path.join(base, "audit.json")
    args = ["decide", b, "--gold", gp, "--scope", "F3/G-ind", "--out", out]
    if budget:
        args += ["--budget-cpu-s", str(budget)]
    env = dict(os.environ, PYTHONPATH=ROOT, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    subprocess.run([PY, "-P", "-c", AUDIT_RUNNER] + args + [audit], cwd=os.path.join(base, "cwd"), env=env, check=True,
                   capture_output=True, text=True)
    return base, b, gp, json.load(open(os.path.join(out, "decision.json"), encoding="utf-8")), json.load(open(audit))


def _no_cpu(x):
    """A record without its CPU-time fields (they differ between runs)."""
    if isinstance(x, dict):
        return {k: _no_cpu(v) for k, v in x.items() if k not in ("cpu_s", "cpu")}
    if isinstance(x, list):
        return [_no_cpu(v) for v in x]
    return x


def _strip(rec):
    keep = {}
    for k in ("decision", "reasons", "class_table", "best", "readings"):
        keep[k] = rec.get(k)
    keep["hypotheses"] = [{k: v for k, v in h.items() if k not in ("cpu_s",)} for h in rec.get("hypotheses", [])]
    return json.dumps(keep, sort_keys=True, default=str)


@pytest.mark.slow
def test_empty_folder_isolation_and_runtime_imports():
    base, b, gp, rec, audit = _isolated_run("plain")
    # runtime imports: nothing from the generator side; opsim only inside the package's own closure
    mods = audit["modules"]
    bad_mods = [m for m in mods if m.split(".")[0] in FORBIDDEN_TOP]
    assert not bad_mods, bad_mods
    allowed_opsim = set(subprocess.run([PY, "-P", "-c", "import sys, opsim; print(' '.join(m for m in sys.modules if "
                                        "m.startswith('opsim')))"], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT),
                                       capture_output=True, text=True, check=True).stdout.split())
    assert {m for m in mods if m.startswith("opsim")} <= allowed_opsim | {"opsim"}
    # every opened data file is inside the bundle copy, the gold file, the output folder or Python's own files
    out = os.path.join(base, "out")
    bad = _audit_bad_opens(audit["opens"], base, b, gp, out)
    assert not bad, bad[:10]
    opened = [p.replace("\\", "/") for p, _ in audit["opens"]]
    assert not [p for p in opened if p.endswith("/task.json")]
    assert rec["gold_read_at"] == 8


def _audit_bad_opens(opens, base, b, gp, out):
    """Opened files outside the bundle copy ``b``, the gold file ``gp``, the output folder ``out`` and Python's own
    files (the empty-folder audit). In the checkout only code and agentview/families.json (an exact path) may be
    opened; a truth file is flagged wherever it lies."""
    root = ROOT.replace("\\", "/").lower()
    families = os.path.join(ROOT, "agentview", "families.json").replace("\\", "/").lower()
    bad = []
    for p, _mode in opens:
        pl = p.replace("\\", "/").lower()
        if "/truth/" in pl or pl.endswith(".truth.json"):
            bad.append(p)
            continue
        if pl == families:
            continue
        if pl.endswith((".py", ".pyc", ".pyd", ".dll", ".pth", ".so", ".zip")) and (
                "site-packages" in pl or "/python" in pl or pl.startswith(root)):
            continue
        if pl.endswith(".json") and ("site-packages" in pl or "/python" in pl) and not pl.startswith(root):
            continue
        norm = [os.path.abspath(x).replace("\\", "/").lower() for x in (b, gp, out)]
        if pl.startswith(norm[0]) or pl == norm[1] or pl.startswith(norm[2]):
            continue
        if pl == os.path.join(base, "audit.json").replace("\\", "/").lower():
            continue  # the audit runner's own record, written after the decision
        if "zoneinfo" in pl or "tzdata" in pl or pl.startswith("nul") or "\\\\.\\" in pl:
            continue
        bad.append(p)
    return bad


def test_isolation_audit_flags_truth_files_in_the_checkout():
    """The empty-folder audit must flag every opened file outside the bundle copy, the gold file, the output folder
    and Python's own files. It skipped every .json under the checkout root, which tracks truth/dev/*.truth.json (the
    very bundle the slow test runs has one), so a read of a truth file went unflagged; only the identifier lint's
    ban on the string 'truth' guarded it (review of build 2). Only agentview/families.json may be read there."""
    base = os.path.join(SCRATCH, "test-audit")
    b, gp, out = os.path.join(base, "b"), os.path.join(base, "g", "gold.json"), os.path.join(base, "out")
    allowed = [os.path.join(ROOT, "agentview", "families.json"), os.path.join(ROOT, "agentview", "parse", "files.py"),
               os.path.join(b, "task.md"), os.path.join(b, "data", "historian.csv"), gp,
               os.path.join(out, "decision.json"), os.path.join(base, "audit.json")]
    forbidden = [os.path.join(ROOT, "truth", "dev", "ops-f3-003.truth.json"),
                 os.path.join(ROOT, "truth", "dev", "ops-f3-003.meta.json"),
                 os.path.join(ROOT, "research", "labeller_families.json"),
                 os.path.join(os.path.dirname(b), "gold-other.json")]
    bad = _audit_bad_opens([(p, "r") for p in allowed + forbidden], base, b, gp, out)
    assert bad == forbidden


@pytest.mark.slow
def test_same_output_without_task_json_or_plant_inp_and_gold_blind():
    _, _, _, a, _ = _isolated_run("plain")
    _, _, _, c, _ = _isolated_run("no-inp", mutate=lambda b: os.remove(os.path.join(b, "plant.inp")))
    assert _strip(a) == _strip(c)

    def garble(b):
        p = os.path.join(b, "plant.inp")
        s = open(p, encoding="ascii").read()
        open(p, "w", encoding="ascii").write("".join("7" if ch.isdigit() else ch for ch in s))

    _, _, _, d, _ = _isolated_run("garbled-inp", mutate=garble)
    assert _strip(a) == _strip(d)
    other = dict(kind="diagnosis", label="identified", faults=["leak"], magnitudes={"leak": dict(value=5.0, tol=1.0)})
    _, _, _, e, _ = _isolated_run("other-gold", gold=other)
    ha = json.dumps([{k: v for k, v in h.items() if k != "cpu_s"} for h in a["hypotheses"]], sort_keys=True)
    he = json.dumps([{k: v for k, v in h.items() if k != "cpu_s"} for h in e["hypotheses"]], sort_keys=True)
    assert ha == he  # the fits do not depend on the gold (P10), and repeat bit-identically (no-truth starts)
    assert json.dumps(a["class_table"], sort_keys=True) == json.dumps(e["class_table"], sort_keys=True)
    # build 5 (b): the magnitude intervals are made before the gold is read, so they do not depend on it either
    assert json.dumps(_no_cpu(a.get("magnitude_interval")), sort_keys=True) == json.dumps(
        _no_cpu(e.get("magnitude_interval")), sort_keys=True)
    # H3b (review of the H3b build): the expected delta chi2 and the censor record come before the gold too; the band
    # check of a rejection comes after it (a stated departure from P10, AVMIN.md section 17k)
    assert a.get("continued_fits") is not None and e.get("continued_fits") is not None  # (B): the stage ran
    for key in ("expected_dchi2", "censor", "continued_fits"):  # (B): before the gold
        assert json.dumps(_no_cpu(a.get(key)), sort_keys=True) == json.dumps(_no_cpu(e.get(key)), sort_keys=True), key
    # owner decision (a), final review of the H3b freeze (docs-tests F2): the world R2 grades on each reading of the
    # primary setting is chosen without the gold (the regrade tool reuses it under any gold)
    for k in ("documented/ticket", "documented/labeller"):
        ga, ge = (json.dumps(_no_cpu(x["readings"][k]["graded_world"]), sort_keys=True) for x in (a, e))
        assert ga == ge and ga != "null", k
    # 48e2046's intent: the gold changes the grade only. Under the other gold (a leak, a fault the best world does not
    # name) the task is rejected on its grade, R2a, and under its own gold it is not: the decisions differ. (A6 note,
    # D6: written 'e == REJECT and a != e or e == REJECT', the assertion reduced to e == REJECT by precedence.)
    rules_a, rules_e = {r["rule"] for r in a["reasons"]}, {r["rule"] for r in e["reasons"]}
    assert e["decision"] == "REJECT" and "R2a" in rules_e
    assert a["decision"] != e["decision"] and "R2a" not in rules_a


# ------------------------------------------------------------------------------------- converters (harness side)

PILOT = "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws"


@pytest.mark.skipif(not os.path.isdir(PILOT), reason="run 1 pickles not present")
@pytest.mark.parametrize("k", ["k10002", "k10042", "k10050"])
def test_converters_reproduce_generator_magnitudes(k):
    """AV-min's converters applied to the generator's own condition (harness side: the test may read the pickle)
    reproduce task.faults' magnitudes to tol/10 (worn_pump: 0.1 pp; uv_lamp_degraded: 0.3 pp)."""
    import pickle

    from agentview.model.build import catalogue_model  # noqa: F401  (import check only)
    from opsim.pump import wear_deficit_pp

    task = pickle.load(open(os.path.join(PILOT, k, "clean.pkl"), "rb"))
    for f in task.faults:
        if f.name == "worn_pump":
            unit = task.plant.unit
            w = float(np.asarray(task.cond.unit.w).ravel()[-1])
            cat = unit.pump.with_asbuilt(__import__("opsim.pump", fromlist=["AsBuilt"]).AsBuilt())
            m = wear_deficit_pp(unit.pump, w, cat)
            assert abs(m - f.magnitude) < 0.1, (m, f.magnitude)
        elif f.name == "uv_lamp_degraded":
            tr = task.plant
            run = np.asarray(task.drivers.on, bool) & np.asarray(task.drivers.in_service, bool)
            hours_end = float(task.drivers.lamp_hours0 + np.sum(run[:-1]) * 60.0 / 3600.0)
            lamp_k = float(np.asarray(task.cond.lamp_k).ravel()[-1])
            m = 100.0 * (1.0 - float(tr.uv.lamp_output(hours_end, lamp_k)))
            assert abs(m - f.magnitude) < 0.3, (m, f.magnitude)


LABELLER_FAMILIES = os.path.join(ROOT, "research", "labeller_families.json")


@pytest.mark.skipif(not os.path.isfile(LABELLER_FAMILIES), reason="labeller families file not present")
def test_families_match_the_labeller():
    """AV-min's W_D boxes with a labeller counterpart equal the labeller's (they do not disagree by construction)."""
    lab = json.load(open(LABELLER_FAMILIES, encoding="utf-8"))
    av = json.load(open(os.path.join(PKG, "families.json"), encoding="utf-8"))
    for s in ("narrow", "wide"):
        L, A = lab["settings"][s], av["settings"][s]
        assert L["asbuilt"]["box"] == A["asbuilt"]["box"]
        assert L["asbuilt"].get("small_pump_widen") == A["asbuilt"].get("small_pump_widen")
        assert L["roughness_ratio"] == A["roughness_ratio"] and L["u_minor"] == A["u_minor"]
        assert L["leak_beta"] == A["leak_beta"]
        hw = L["dol_frequency_half_width_hz"]
        assert [-hw, hw] == [abs(x) * (1 if i else -1) for i, x in enumerate(A["dol_df_hz"])]
    assert lab["margins"]["thresholds"] == {k: v for k, v in av["margins"]["kl"].items()}


RUN1_BUNDLES = "D:/worldparts-data/avmin/bundles/run1"


@pytest.mark.skipif(not os.path.isdir(os.path.join(RUN1_BUNDLES, "k10022_clean")), reason="harness renders not present")
@pytest.mark.parametrize("name", ["k10022_clean", "k10042_clean"])
def test_round_trip_documented_leaves(name):
    """Harness side: the train AV-min builds from a rendered bundle equals the draw's plant in every documented leaf
    (hidden leaves - as-built, realised roughness, u multipliers, filter internals - excepted)."""
    import pickle
    from dataclasses import fields

    from agentview.model.build import build_train
    from agentview.parse.bundle import read_bundle

    b = read_bundle(os.path.join(RUN1_BUNDLES, name, "r1"))
    k = name.split("_")[0]
    task = pickle.load(open(os.path.join(PILOT, k, "clean.pkl"), "rb"))
    B = build_train(b)
    hidden = {"asbuilt", "roughness", "u_minor", "u_strainer", "u_check", "z_intake_min", "r_kc", "k_u", "a_dep",
              "b_dep", "capture", "f_irr", "u_branch", "u_loss", "c_tss"}
    diffs = []

    def cmp(a, t, path):
        for f in fields(t):
            if f.name in hidden:
                continue
            va, vt = getattr(a, f.name), getattr(t, f.name)
            if hasattr(vt, "__dataclass_fields__"):
                cmp(va, vt, path + "." + f.name)
            elif isinstance(vt, (int, float)) and not isinstance(vt, bool):
                if abs(float(va) - float(vt)) > 1e-9 * max(1.0, abs(float(vt))):
                    diffs.append((path + "." + f.name, va, vt))
            elif isinstance(vt, (str, bool)) and va != vt and f.name != "name":
                diffs.append((path + "." + f.name, va, vt))

    cmp(B["tr"], task.plant, "train")
    assert not diffs, diffs
    assert abs(B["lamp_hours0"] - task.drivers.lamp_hours0) < 0.01


# ------------------------------------------------- build 5, part b: a magnitude the agent's view cannot pin down
# RESULTS-AVMIN-B4-GATE-2026-10-10 section 1: the gate does not admit k13112 (the trim's exact 95 % profile interval
# spans W = 0.322 > DET_W = 0.2 of its plausible range); AV-min rejected it as R2b, a label that does not say why.
# Build 5 (b) gives AV-min the gate's interval from its own model, and a reason of its own, R2m, checked before R2b.

BSS = "blocked_suction_strainer"


def _quad(g0, s_lo, s_hi=None, chi=100.0, flat=(0.0, 0.0)):
    """A profile chi2(c): flat at chi on [g0 - flat[0], g0 + flat[1]], then ((distance) / s)^2 above it."""
    s_hi = s_lo if s_hi is None else s_hi

    def f(c):
        if c < g0 - flat[0]:
            return chi + ((g0 - flat[0] - c) / s_lo) ** 2
        if c > g0 + flat[1]:
            return chi + ((c - g0 - flat[1]) / s_hi) ** 2
        return chi
    return f


def _solver(fun, calls):
    def solve(c, state, thr=None, prev=None):
        calls.append(c)
        return fun(c), dict(c=c), dict(mag=10.0 * c, stop="converged", converged=True)
    return solve


def test_profile_search_finds_the_gates_95_interval():
    """fit.interval.profile_1d: the ends solve sqrt(dchi2) = sqrt(3.841) (the chi2(1) 95 % quantile, the gate's
    PROFILE_95) relative to the lowest chi2 seen, by a step from the best point, a secant outwards until bracketed,
    then regula falsi, as the gate's profile_exact; within the box [m_min, m_max]; at most SIDE_EVALS refits a side."""
    import agentview.fit.interval as I

    assert I.LEVEL == pytest.approx(3.841458820694124, abs=1e-12) and I.DET_W == 0.2
    root = np.sqrt(I.LEVEL)
    # a quadratic profile, no first guess: both ends within the gate's root tolerance, few refits
    calls = []
    r = I.profile_1d(_solver(_quad(2.0, 0.5), calls), 2.0, 100.0, None, (0.0, 10.0))
    assert r["lo"] == pytest.approx(2.0 - 0.5 * root, abs=0.02) and r["hi"] == pytest.approx(2.0 + 0.5 * root, abs=0.02)
    assert r["ends"]["lo"]["kind"] in ("root", "bracket") and r["ends"]["hi"]["kind"] in ("root", "bracket")
    assert r["evals"]["lo"] <= 4 and r["evals"]["hi"] <= 4 and r["ref"] == 100.0 and r["lowered"] == 0.0
    # with the linearised widths as the first guess, one refit a side lands on the root
    calls = []
    r = I.profile_1d(_solver(_quad(2.0, 0.5), calls), 2.0, 100.0, None, (0.0, 10.0), guess=(0.5 * root, 0.5 * root))
    assert len(calls) == 2 and r["ends"]["lo"]["kind"] == r["ends"]["hi"]["kind"] == "root"
    # asymmetric, and a flat bottom
    r = I.profile_1d(_solver(_quad(2.0, 0.2, 0.5), []), 2.0, 100.0, None, (0.0, 10.0))
    assert r["lo"] == pytest.approx(2.0 - 0.2 * root, abs=0.01) and r["hi"] == pytest.approx(2.0 + 0.5 * root, abs=0.02)
    r = I.profile_1d(_solver(_quad(2.0, 0.1, flat=(0.5, 0.5)), []), 2.0, 100.0, None, (0.0, 10.0))
    assert r["lo"] == pytest.approx(1.5 - 0.1 * root, abs=0.01) and r["hi"] == pytest.approx(2.5 + 0.1 * root, abs=0.01)
    # a profile that stays within the level to the box's edge: the interval ends there
    r = I.profile_1d(_solver(_quad(2.0, 5.0), []), 2.0, 100.0, None, (1.0, 3.0))
    assert (r["lo"], r["hi"]) == (1.0, 3.0) and r["ends"]["lo"]["kind"] == r["ends"]["hi"]["kind"] == "edge"
    # the best point is not the profile's minimum (a best world that stopped short): it is refitted first, the
    # reference falls to the lowest chi2 seen and the ends are read against it
    r = I.profile_1d(_solver(_quad(2.3, 0.5, chi=99.0), []), 2.0, 100.0, None, (0.0, 10.0), refit_best=True)
    assert r["points"][1]["at"] == "best refit" and r["evals"]["best"] == 1
    assert r["ref"] < 100.0 and r["lowered"] == pytest.approx(100.0 - r["ref"])
    assert r["lo"] == pytest.approx(2.3 - 0.5 * root, abs=0.08) and r["hi"] == pytest.approx(2.3 + 0.5 * root, abs=0.08)
    # a best world far above the profile (110 where the profile is 101): its own point is superseded by its refit at
    # the same value, so it is neither the reference nor a point outside. The ends are read against the lowest chi2
    # seen (at most 101; the minimum is 100 at 2.5), so the interval is that reference's
    r = I.profile_1d(_solver(_quad(2.5, 0.5), []), 2.0, 110.0, None, (0.0, 10.0), refit_best=True)
    wr = 0.5 * np.sqrt(r["ref"] - 100.0 + I.LEVEL)
    assert 100.0 <= r["ref"] <= 101.0 and r["lowered"] >= 9.0 and r["points"][0]["resolved"] is False
    assert r["lo"] == pytest.approx(2.5 - wr, abs=0.02) and r["hi"] == pytest.approx(2.5 + wr, abs=0.02)
    # out of refits before the side is bracketed: the side is open at its outermost point inside
    r = I.profile_1d(_solver(_quad(2.0, 5.0), []), 2.0, 100.0, None, (0.0, 100.0), guess=(1.0, 1.0), evals=1)
    assert r["ends"]["hi"]["kind"] == "open" and r["hi"] == 3.0 and r["ends"]["hi"]["outer"] is None
    assert I.interval_kind(r) == "open" and r["outer_mag"] is None and r["inner_mag"] == [10.0, 30.0]
    # a wall (flat while the nuisances absorb the parameter, then steep): bisection, not steps hugging the inside end
    r = I.profile_1d(_solver(_quad(2.0, 0.002, flat=(0.4, 0.4)), []), 2.0, 100.0, None, (0.0, 10.0))
    assert r["lo"] == pytest.approx(1.6, abs=0.1) and r["hi"] == pytest.approx(2.4, abs=0.1)
    assert r["ends"]["lo"]["kind"] in ("root", "bracket") and r["ends"]["hi"]["kind"] in ("root", "bracket")
    # the early stop on W's bounds: settled as soon as the points inside span more than the threshold
    # (after at least MIN_SIDE_EVALS refits a side): here the points inside span 300 to 600 after 3 refits, 300 to
    # 700 after 4 when each side must have had 2
    assert I.MIN_SIDE_EVALS == 1
    for m, want in ((1, [40.0, 60.0, 30.0]), (2, [40.0, 60.0, 30.0, 70.0])):
        calls = []
        r = I.profile_1d(_solver(_quad(50.0, 20.0), calls), 50.0, 100.0, None, (0.0, 100.0), min_evals=m,
                         guess=(10.0, 10.0),
                         settled=lambda inner, outer: "inner" if inner[1] - inner[0] > 250.0 else None)
        assert calls == want and r["inner_mag"] == [300.0, 10.0 * max(want)] and I.interval_kind(r) == "open"
        assert r["ref_certified"] is True  # the best point is a converged fit, and no reference fit was needed
    # a point outside whose refit did not resolve (stopped short: it may lie inside) does not certify W's outer bound
    def unresolved(c, state, thr=None, prev=None):
        return _quad(2.0, 0.5)(c), None, dict(mag=10.0 * c, resolved=c < 2.5)
    seen = []
    r = I.profile_1d(unresolved, 2.0, 100.0, None, (0.0, 10.0),
                     settled=lambda inner, outer: seen.append(outer) or ("outer" if outer is not None else None))
    assert r["outer_certified"] is False and all(o is None for o in seen)
    # every refit is a point of the record, with the solver's fields, and none carries the solver's state
    assert all("state" not in p and {"c", "chi2", "inside", "mag"} <= set(p) for p in r["points"])


def _valley(calls, over, resolved=False):
    """A flat profile (chi2 100 on [3, 7], walls outside) whose pinned refits stop short: each overstates it by
    ``over`` and is not resolved (the refits on k13104's and k13112's flat trim profiles ended 'inside' after one or two
    rounds)."""
    true = _quad(5.0, 0.05, flat=(2.0, 2.0))

    def solve(c, state, thr=None, prev=None):
        calls.append(c)
        return true(c) + over, dict(c=c), dict(mag=10.0 * c, resolved=resolved, converged=resolved)
    return solve


def _ref_fit(refs, chi2, converged, c=5.0):
    """A stand-in reference fit (the fault free): it ends at ``c`` with ``chi2``, converged or not."""
    def fit(state):
        refs.append(state["c"])
        return chi2, dict(c=c), dict(c=c, mag=10.0 * c, resolved=converged, converged=converged, free=True)
    return fit


def _wide_inner(inner, outer):
    """W's bounds against a threshold of 15 magnitude units (the valley spans 40)."""
    if inner[1] - inner[0] > 15.0:
        return "inner"
    return "outer" if outer is not None and outer[1] - outer[0] <= 15.0 else None


def test_not_determinable_needs_a_converged_reference():
    """Review of build 5 (b): a point counts as inside against the lowest chi2 seen. When that reference is a refit
    that stopped short (its chi2 an upper bound), the true minimum may lie lower, and points read as inside may lie
    outside, so W_inner bounds W only against a converged reference. Before the search stops on W_inner > DET_W (or
    ends) with a reference that is not a converged fit of the world with the fault free (the best world converged, or
    a reference fit), the world is refitted with the fault free from the reference point (ref_fit), once a reference
    point; only a converged reference settles 'not determinable'. W_outer needs no such fit: when the reference falls,
    points outside stay outside."""
    import agentview.fit.interval as I

    # (a) the reference fit converges a little lower: the points inside still span the valley; settled, certified
    calls, refs = [], []
    r = I.profile_1d(_valley(calls, 1.0), 5.0, 101.0, dict(c=5.0), (0.0, 10.0), refit_best=True,
                     settled=_wide_inner, ref_fit=_ref_fit(refs, 100.0, True))
    assert refs == [5.0] and r["evals"]["ref"] == 1 and r["ref"] == 100.0 and r["ref_certified"] is True
    assert r["inner_mag"][1] - r["inner_mag"][0] > 15.0 and I.interval_kind(r) == "open"
    pt = next(p for p in r["points"] if p["at"] == "reference fit")
    assert pt["free"] is True and pt["resolved"] is True and pt["dchi2"] == 0.0
    n_a = len(calls)
    # (b) the reference fit finds the true minimum 5 below the refits: the valley's points lie outside it, so the
    # points inside no longer settle the rule and the search goes on (its points outside did not converge, so the
    # outer bound is not certified either)
    calls, refs = [], []
    r = I.profile_1d(_valley(calls, 5.0), 5.0, 105.0, dict(c=5.0), (0.0, 10.0), refit_best=True,
                     settled=_wide_inner, ref_fit=_ref_fit(refs, 100.0, True))
    assert refs == [5.0] and r["ref_certified"] is True and r["ref"] == 100.0
    assert r["inner_mag"][1] - r["inner_mag"][0] < 15.0 and len(calls) > n_a and r["outer_certified"] is False
    # (c) the reference fit does not converge: the reference stays uncertified, so the points inside bound nothing and
    # the interval will be 'undecided' (its estimate decides). The search stops there all the same: W_outer >= W_inner
    # > the threshold, so going on could not settle 'determinable', and it would only stretch the estimate (on k13112's
    # whole decide it cost 99 CPU-s). One reference fit only (not again from a reference fit's own point)
    calls, refs = [], []
    r = I.profile_1d(_valley(calls, 1.0), 5.0, 101.0, dict(c=5.0), (0.0, 10.0), refit_best=True,
                     settled=_wide_inner, ref_fit=_ref_fit(refs, 100.5, False))
    assert refs == [5.0] and r["evals"]["ref"] == 1 and r["ref_certified"] is False and len(calls) == n_a
    assert r["inner_mag"][1] - r["inner_mag"][0] > 15.0 and r["ref_at"] == "reference fit"
    # ... and it goes on when the reference fit lowered the reference so that the points inside no longer settle it
    # (case (b) above), or when no reference fit can be made (its rounds ran out: then the inner bound settles nothing)
    # (c') the reference fit converges where it started, at the same chi2 (k13112: the pinned refit at trim 8.27 was
    # already at the profile's minimum): of two points with the lowest chi2 the certified one is the reference
    calls, refs = [], []
    r = I.profile_1d(_valley(calls, 1.0), 5.0, 101.0, dict(c=5.0), (0.0, 10.0), refit_best=True,
                     settled=_wide_inner, ref_fit=_ref_fit(refs, 101.0, True))
    assert refs == [5.0] and r["ref_certified"] is True and r["ref"] == 101.0 and r["ref_at"] == "reference fit"
    assert len(calls) == n_a  # and the search stops there, as in (a)
    # (d) a converged best world that stays the lowest point is a certified reference: no reference fit
    calls, refs = [], []
    r = I.profile_1d(_valley(calls, 1.0), 5.0, 100.0, dict(c=5.0), (0.0, 10.0), settled=_wide_inner,
                     ref_fit=_ref_fit(refs, 99.0, True))
    assert refs == [] and r["ref_certified"] is True and r["ref"] == 100.0 and "ref" not in r["evals"]
    # (e) without a reference fit (the UV block: its refits are exact), a resolved reference is certified
    r = I.profile_1d(_solver(_quad(5.0, 0.05, flat=(2.0, 2.0)), []), 5.0, 100.0, None, (0.0, 10.0),
                     settled=_wide_inner)
    assert r["ref_certified"] is True and r["inner_mag"][1] - r["inner_mag"][0] > 15.0


def test_the_interval_entry_reads_w_inner_only_against_a_certified_reference():
    """fit.interval._finish_entry: 'not determinable' from W_inner > DET_W only when the reference is certified
    (kind 'bounded'); otherwise the estimate decides and the interval is 'undecided', flagged with the reason. A
    certified W_outer <= DET_W settles 'determinable' whatever the reference."""
    import agentview.fit.interval as I

    def r(inner, outer, cert, ref_ok, ends=("open", "open")):
        return dict(mag_lo=inner[0] - 0.5, mag_hi=inner[1] + 0.5, inner_mag=list(inner), outer_mag=outer,
                    outer_certified=cert, ref_certified=ref_ok, lo=0.9, hi=0.8, ref=100.0, lowered=0.5,
                    ends={"lo": dict(kind=ends[0], c=0.9), "hi": dict(kind=ends[1], c=0.8)}, evals={}, points=[])

    e = I._finish_entry({}, r((7.7, 10.76), None, False, True), 0.0, 15.0)
    assert e["determinable"] is False and e["kind"] == "bounded" and e["ref_certified"] is True
    e = I._finish_entry({}, r((7.7, 10.76), None, False, False), 0.0, 15.0)
    assert e["determinable"] is False and e["kind"] == "undecided" and e["ref_certified"] is False
    flags = I.interval_flags({"trim": e})
    assert any("undecided" in f and "reference" in f and "not a converged fit" in f for f in flags)
    e = I._finish_entry({}, r((7.7, 9.0), [7.5, 9.5], True, False), 0.0, 15.0)
    assert e["determinable"] is True and e["kind"] == "bounded"
    e = I._finish_entry({}, r((7.7, 10.76), [7.5, 11.0], True, False, ("root", "root")), 0.0, 15.0)
    assert e["kind"] == "undecided"  # both ends solved, but against a reference that is not certified
    e = I._finish_entry({}, r((7.7, 10.76), [7.5, 11.0], True, True, ("root", "root")), 0.0, 15.0)
    assert e["kind"] == "exact" and e["determinable"] is False


class _ProfileWorld(_ToyWorld):
    """A stand-in station with an exact profile: chi2 = K^2 (x - X0 - A (u - 1))^2 + ((u - 1) / SU)^2 + (K2 df)^2,
    x the strainer's natural parameter (its magnitude, m), u = u_main in [0.7, 1.3], df in [-0.5, 0.5]. The profile
    of x, u re-optimised: dchi2 = (x - X0)^2 / (1 / K^2 + A^2 SU^2), while u stays inside its box."""

    X0, A, SU = 1.5, 1.5, 0.12
    K = 100.0

    def fault_params(self, fi, vocab):
        from agentview.model.nuisance import Param

        return [Param(fi.pname(), 0.0, 3.0, 0.0, "", "fault")]

    def readings(self, res, p, mode):
        u, df = p["u_main"], p["df"]
        x = next((v for k, v in p.items() if k.startswith("f:")), 0.0)
        return {"Y": -np.array([self.K * (x - self.X0 - self.A * (u - 1.0)), (u - 1.0) / self.SU, self.K2 * df])}

    def convert(self, p, hyp, aux):
        return {fi.id: float(p[fi.pname()]) for fi in hyp.physical}


def _profile_search(x0=1.5, su=0.12):
    from types import SimpleNamespace

    from agentview.fit.search import Search
    from agentview.model.faults import FaultInst, Hyp
    from agentview.parse.ticket import VocabRow

    ticket = SimpleNamespace(vocab={BSS: VocabRow(BSS, "", 0.3, 0.0, 3.0, "")}, allowed=[BSS])
    worlds = {}
    for s in ("wide", "narrow"):
        worlds[s] = _ProfileWorld(s)
        worlds[s].X0, worlds[s].SU = x0, su
    ctx = SimpleNamespace(world=worlds, ticket=ticket, speedups={}, seed_bytes=b"toy", uv={}, counts={})
    s = Search(ctx, log=lambda m: None)
    hyp = Hyp((FaultInst(BSS, "P1"),))
    hf = s.fit(hyp, start={"u_main": 1.0, "df": 0.0, hyp.faults[0].pname(): x0}, max_jac=6)
    hf.full = True
    return s, hf, hyp.faults[0]


def test_the_magnitude_interval_pins_the_fault_and_refits_everything_else():
    """fit.interval on a stand-in station (real Search.fit, Problem and LM): the strainer's natural parameter is pinned
    at each trial value (Problem's fixed set) and every other parameter is refitted, so the interval is the analytic
    profile's, x0 +- sqrt(3.841 (1/K^2 + A^2 SU^2)); W is its width over the ticket's plausible range (0 to 3 m). On
    this exact profile each side takes at most three refits. With decide's early stop the rule is settled by W's bounds.
    Nothing is added to the search's fits, and the record keeps every profile point."""
    import agentview.fit.interval as I
    from agentview.fit.classes import make_cands

    for su, det in ((0.12, False), (0.05, True)):
        s, hf, fi = _profile_search(su=su)
        assert hf.converged and hf.chi2 < 1e-9
        n_fits = list(s.fits)
        cand = make_cands(s, "wide", [hf], full=True)[0]
        e = I.hyd_interval(s, cand, fi, settle=False)
        half = np.sqrt(I.LEVEL * (1.0 / 100.0 ** 2 + 1.5 ** 2 * su ** 2))
        assert e["lo"] == pytest.approx(1.5 - half, rel=0.01) and e["hi"] == pytest.approx(1.5 + half, rel=0.01)
        assert e["W"] == pytest.approx(2.0 * half / 3.0, rel=0.02) and e["plausible"] == [0.0, 3.0]
        assert e["determinable"] is det and e["kind"] == "exact" and e["value"] == pytest.approx(1.5, abs=1e-6)
        assert e["box"] == [0.3, 3.0] and e["evals"]["lo"] <= 3 and e["evals"]["hi"] <= 3
        assert e["outer_certified"] is True and e["W_inner"] <= e["W"] <= e["W_outer"]
        assert s.fits == n_fits  # the profile's refits are not worlds of the search
        pts = e["points"]
        assert pts[0]["at"] == "best" and all(p["stop"] for p in pts[1:]) and e["cpu_s"] >= 0.0
        # a refit holds the parameter where it was pinned (not free), and refits u; each refit converged here
        assert all(abs(p["mag"] - p["c"]) < 1e-12 for p in pts[1:])
        assert all(p["ended"] in ("converged", "inside") and p["rounds"] >= 1 for p in pts[1:])
        # with the early stop (decide's way), the rule is settled by W's bounds in fewer or as many refits
        s2, hf2, fi2 = _profile_search(su=su)
        e2 = I.hyd_interval(s2, make_cands(s2, "wide", [hf2], full=True)[0], fi2)
        assert e2["determinable"] is det and e2["kind"] in ("exact", "bounded")
        assert sum(e2["evals"].values()) <= sum(e["evals"].values())
        assert (e2["W_inner"] > I.DET_W) if not det else (e2["outer_certified"] and e2["W_outer"] <= I.DET_W)
    # the interval reaches the box's lower edge (m_min = 0.3): the end is the edge
    s, hf, fi = _profile_search(x0=0.4)
    cand = make_cands(s, "wide", [hf], full=True)[0]
    e = I.hyd_interval(s, cand, fi, settle=False)
    half = np.sqrt(I.LEVEL * (1.0 / 100.0 ** 2 + 1.5 ** 2 * 0.12 ** 2))
    assert e["lo"] == pytest.approx(0.3) and e["ends"]["lo"]["kind"] == "edge"
    assert e["hi"] == pytest.approx(0.4 + half, rel=0.01) and e["W"] == pytest.approx((0.1 + half) / 3.0, rel=0.02)


def test_the_reference_fit_frees_the_fault_from_the_lowest_point():
    """Review of build 5 (b): a best world that stopped short of its optimum (here 0.1 below it in the strainer's
    parameter, as k13104's trim stopped on its budget) is no certified reference, and neither is a pinned refit,
    converged or not (its optimum holds only at its own value). Before the search stops, the world is refitted with the
    fault free, from the lowest point seen, inside the fault's present side (the 'reference fit', with the search's own
    fit, Problem and LM). It converges at the true optimum, so the interval is the analytic one around it and the
    reference is certified. The reference fit is not a world of the search either."""
    import agentview.fit.interval as I
    from agentview.fit.classes import make_cands

    s, hf, fi = _profile_search()
    pn = fi.pname()
    hf.p = dict(hf.p, **{pn: 1.4})  # stopped short of the optimum (1.5), the other parameters where they were
    hf.mags = dict(hf.mags, **{fi.id: 1.4})
    hf.chi2, hf.converged, hf.stop = 100.0 ** 2 * 0.1 ** 2, False, "budget"
    n_fits = list(s.fits)
    cand = make_cands(s, "wide", [hf], full=True)[0]
    e = I.hyd_interval(s, cand, fi, settle=False)
    half = np.sqrt(I.LEVEL * (1.0 / 100.0 ** 2 + 1.5 ** 2 * 0.12 ** 2))
    ref = [p for p in e["points"] if p["at"] == "reference fit"]
    assert len(ref) == 1 and ref[0]["free"] is True and ref[0]["converged"] is True and ref[0]["resolved"] is True
    assert ref[0]["c"] == pytest.approx(1.5, abs=1e-3) and ref[0]["mag"] == pytest.approx(1.5, abs=1e-3)
    assert e["ref_certified"] is True and e["ref_chi2"] < 1e-3 and e["lowered"] == pytest.approx(100.0, abs=1e-3)
    assert e["evals"]["ref"] == 1 and e["evals"]["best"] == 1
    assert e["lo"] == pytest.approx(1.5 - half, rel=0.01) and e["hi"] == pytest.approx(1.5 + half, rel=0.01)
    assert e["kind"] == "exact" and e["determinable"] is False
    assert s.fits == n_fits


@pytest.mark.parametrize("seq, ended, rounds", [
    ([(1000.0, False), (999.5, False)], "far", 2),
    ([(50.0, False), (49.99, False)], "stalled", 2),
    ([(50.0, False), (3.0, False)], "inside", 2),
    ([(50.0, False), (40.0, True)], "converged", 2),
    ([(60.0, False), (45.0, False), (30.0, False), (20.0, False), (12.0, False), (8.0, False)], "round cap", 6),
    ([(20.0, False), (19.9, False), (19.85, False), (3.0, False)], "inside", 4),
    ([(50.0, False), (60.0, True)], "converged", 2),
    ([(50.0, False), (50.01, True)], "converged", 2)],
    ids=["far", "stalled", "inside", "converged", "round cap", "slow, not far", "converged above its lowest",
         "converged at its lowest"])
def test_a_profile_refit_runs_in_rounds_until_inside_converged_stalled_or_far(monkeypatch, seq, ended, rounds):
    """A profile refit runs in rounds of REFIT_JAC Jacobians (a refit that stops short overstates chi2: on k13112's
    flat trim profile one round did by up to 15). It ends inside the level, converged, stalled (a round lowers its
    lowest chi2 by less than 0.02), far (more than FAR_LEVELS levels above the level, and its last round's decrease,
    kept up for FAR_RATE times the rounds left, cannot bring it there) or at REFIT_ROUNDS. A slow point near the level
    is not far: on k13104 the refit at trim 8.47 fell by 0.7 in its third round in one run, by 16 in another. Only a
    converged refit resolves a point outside, so only it can certify W's outer bound; and the point is its lowest
    round, so it is resolved only when its converged round lies within the LM's own tolerance (0.02) of that lowest
    round (review of build 5: a round can end higher than an earlier one, as on k13104 at trim 7.64, and a
    convergence far above the lowest says nothing of it; on ops-f3-003 a fourth round converged at the third round's
    chi2, 6470.86, to two decimals). Stand-in station; each refit's chi2 scripted per round."""
    import agentview.fit.interval as I
    from agentview.fit.classes import make_cands

    assert (I.REFIT_JAC, I.REFIT_ROUNDS, I.FAR_RATE, I.FAR_LEVELS, I.MAG_ROUNDS) == (4, 6, 2.0, 100.0, 30)
    s, hf, fi = _profile_search(su=0.05)
    cand = make_cands(s, "wide", [hf], full=True)[0]
    real, count = s._fit_done, {}

    def scripted(pr, res, *a, **k):
        h = real(pr, res, *a, **k)
        c = h.p[fi.pname()]
        i = count.get(c, 0)
        count[c] = i + 1
        h.chi2, h.converged = seq[min(i, len(seq) - 1)]
        return h

    monkeypatch.setattr(s, "_fit_done", scripted)
    e = I.hyd_interval(s, cand, fi)
    pts = e["points"][1:]
    assert pts and all(p["ended"] == ended and p["rounds"] == rounds for p in pts)
    lowest = min(x for x, _ in seq[:rounds])
    resolved = ended == "converged" and seq[rounds - 1][0] <= lowest + 0.02
    assert all(p["resolved"] is resolved for p in pts)
    assert all(p["converged"] is (ended == "converged" and seq[rounds - 1][0] == lowest) for p in pts)
    assert e["rounds"] == sum(p["rounds"] for p in pts) <= I.MAG_ROUNDS
    if not resolved:
        assert e["outer_certified"] is False and e["kind"] in ("undecided", "bounded")


def test_the_interval_stage_runs_on_the_readings_best_worlds_and_records_them():
    """fit.interval.interval_stage after the full pass, before the gold: the best world of each wide reading (ticket
    and labeller; here the same world, profiled once), every counted magnitude; the record (decision.json
    'magnitude_interval') holds the rule, the constants, per reading the compact intervals and per world the points."""
    import agentview.fit.interval as I
    from agentview.decide.pipeline import _jsonable
    from agentview.fit.classes import make_cands

    s, hf, fi = _profile_search()
    full = {"wide": make_cands(s, "wide", [hf], full=True)}
    rec = I.interval_stage(s, full)
    assert rec["on"] is True and rec["det_w"] == 0.2 and rec["level"] == pytest.approx(3.8414588)
    assert "R2m" in rec["rule"]
    assert set(rec["readings"]) == {"wide/ticket", "wide/labeller"} and rec["settings"] == ["wide"]
    rt = rec["readings"]["wide/ticket"]
    assert rt["world"] == hf.id and set(rt["magnitudes"]) == {BSS}
    m = rt["magnitudes"][BSS]
    assert m["determinable"] is False and m["W"] > 0.2 and m["fault"] == fi.id and "points" not in m
    assert rec["readings"]["wide/labeller"] == rt and len(rec["worlds"]) == 1  # one world, profiled once
    assert rec["worlds"][0]["magnitudes"][BSS]["points"] and rec["cpu_s"] >= 0.0
    # the readings carry no CPU time (review of build 5): they must repeat bit-identically between runs, as the
    # gold-blind isolation test compares them; the CPU is in the world's record and the stage's
    assert "cpu_s" not in m and rec["worlds"][0]["magnitudes"][BSS]["cpu_s"] >= 0.0
    assert set(m) <= set(I.COMPACT) and not any("cpu" in k for k in I.COMPACT)
    assert rec["early_stop"] is True
    json.dumps(_jsonable(rec))
    # decide --interval-early-stop off: both ends are searched (an exact interval here), and the record says so
    rec = I.interval_stage(s, full, settle=False)
    m = rec["readings"]["wide/ticket"]["magnitudes"][BSS]
    assert rec["early_stop"] is False and m["kind"] == "exact" and m["determinable"] is False


def test_a_profile_out_of_cpu_budget_is_an_error_not_r4(monkeypatch):
    """Review of build 5 (b): the decide's CPU budget running out inside the magnitude intervals, after the
    full-resolution pass finished, does not turn the draw into R4: the magnitude has no interval ('error', with the
    budget's message), is graded against the tol as in build 4 and flagged; the stage goes on to the next magnitude."""
    import agentview.fit.interval as I
    from agentview.errors import BudgetExceeded
    from agentview.fit.classes import make_cands

    s, hf, fi = _profile_search()
    full = {"wide": make_cands(s, "wide", [hf], full=True)}

    def over(stage):
        raise BudgetExceeded(f"CPU budget 1 s exceeded during {stage}")

    monkeypatch.setattr(s, "check_budget", over)
    rec = I.interval_stage(s, full)
    m = rec["readings"]["wide/ticket"]["magnitudes"][BSS]
    assert m["kind"] == "error" and m["determinable"] is None and m["W"] is None
    assert m["budget"] is True and "CPU budget 1 s exceeded during magnitude intervals" in m["error"]
    assert any(f.startswith(f"{BSS}: no magnitude interval (BudgetExceeded") for f in I.interval_flags(
        rec["readings"]["wide/ticket"]["magnitudes"]))
    from agentview.decide.pipeline import undetermined_of

    assert undetermined_of(rec["readings"]["wide/ticket"]) == {}  # graded against the tol, as in build 4


def test_a_pinned_sensor_coefficient_is_not_fitted():
    """A sensor fault's magnitude is a projected coefficient (section 9.2): the profile pins it with equal bounds, and
    the projection then subtracts the pinned column and fits only the biases; the coefficient is reported last, as
    Search._finish reads it."""
    from agentview.fit.project import project

    rng = np.random.default_rng(3)
    n = 50
    col = (np.arange(n) >= 20).astype(float)
    y = 0.3 + 0.05 * col + rng.normal(0.0, 0.01, n)
    sig = np.full(n, 0.01)
    seg = np.zeros(n, int)
    r_free, c_free, nc_free = project(y, np.zeros(n), sig, seg, 1, "offset", 1.0, (col, -1.0, 1.0))
    assert nc_free == 2 and c_free[-1] == pytest.approx(0.05, abs=0.01)
    r_pin, c_pin, nc_pin = project(y, np.zeros(n), sig, seg, 1, "offset", 1.0, (col, 0.02, 0.02))
    assert nc_pin == 1 and c_pin[-1] == 0.02 and float(r_pin @ r_pin) > float(r_free @ r_free)
    b = (y - 0.02 * col) / sig
    assert np.allclose(r_pin, b - b.mean())  # the bias alone is fitted to what the pinned column leaves


def test_uv_interval_profiles_the_lamp_inside_the_uv_block():
    """uv_lamp_degraded is fitted in the UV block (section 9.1), independent of the hydraulic block: its interval is
    the UV block's own profile, lamp_k pinned and the block's nuisances refitted, read in ticket units."""
    import agentview.fit.interval as I
    from agentview.parse.ticket import VocabRow

    class UB:
        def lamp_k_box(self, m_lo=0.0, m_hi=60.0):
            return (1.0 - m_hi / 100.0, 1.0 - m_lo / 100.0)

        def magnitude(self, k):
            return 100.0 * (1.0 - k)

        def fit(self, with_k=False, k_box=None):
            k = k_box[0]
            return dict(chi2=500.0 + ((k - 0.7) / 0.02) ** 2, magnitude=self.magnitude(k))

    row = VocabRow("uv_lamp_degraded", "", 20.0, 0.0, 60.0, "")
    fit0 = dict(chi2=500.0, x={"f:uv_lamp_degraded": 0.7}, magnitude=30.0)
    e = I.uv_interval(UB(), fit0, row)
    half = 2.0 * np.sqrt(I.LEVEL)  # 0.02 in lamp_k is 2 pp
    assert e["lo"] == pytest.approx(30.0 - half, abs=0.1) and e["hi"] == pytest.approx(30.0 + half, abs=0.1)
    assert e["W"] == pytest.approx(2.0 * half / 60.0, rel=0.02) and e["determinable"] is True


GOLD_TRIM = dict(label="identified", faults=[TRIM], magnitudes={TRIM: dict(value=9.515, tol=1.0)})


def _iv(world, **mags):
    """A stand-in interval record of one reading: {name: (W, lo, hi)} or {name: None} (no interval)."""
    out = {}
    for name, v in mags.items():
        if v is None:
            out[name] = dict(fault=name, value=None, lo=None, hi=None, W=None, determinable=None, kind="error",
                             error="ValueError: no solve", plausible=[0.0, 15.0])
        else:
            W, lo, hi = v
            out[name] = dict(fault=name, value=0.5 * (lo + hi), lo=lo, hi=hi, W=W, determinable=W <= 0.2,
                             kind="exact", plausible=[0.0, 15.0], lowered=0.0)
    return dict(world=world, magnitudes=out)


def _rules_iv(cands, gold, ivs):
    """rules() with the interval stage's record (by reading) beside the class tables."""
    full = {"wide": cands, "intervals": dict(on=True, readings=ivs)}
    return _rules_json(cands, gold, full=full)


def test_r2m_is_checked_before_r2b():
    """R2m (build 5, part b): the best world's names match the gold, but a graded magnitude's 95 % profile interval
    spans more than DET_W = 0.2 of the plausible range. Checked before R2b: that magnitude is not graded against tol
    (k13112: the gate's own screen rejects the task for this). The R2m reason carries the interval and F4's fields;
    a determinable magnitude off tol beside it still gives R2b; R2a stays R2a; a magnitude with no interval is graded
    as before, with a flag."""
    trim_far = _cand([TRIM], 1000.0, {TRIM: 7.17})  # gold 9.515 +- 1: off tol
    other = _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})
    wide_iv = {"wide/ticket": _iv(trim_far.id, **{TRIM: (0.322, 7.13, 11.96)})}
    rec = _rules_iv([trim_far, other], GOLD_TRIM, wide_iv)
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["reasons"]] == ["R2m"]
    r = rec["reasons"][0]
    assert "W = 0.322" in r["detail"] and "> 0.2" in r["detail"] and r["intervals"][TRIM]["W"] == 0.322
    assert (r["best_stop"], r["best_converged"], r["magnitude_kind"]) == ("converged", True, "exact")
    g = rec["readings"]["wide/ticket"]["grade"]
    assert g["kind"] == "R2m" and g["correct"] is False and g["not_determinable"] == [TRIM] and g["off_tol"] == []
    assert rec["readings"]["wide/ticket"]["magnitude_intervals"] == wide_iv["wide/ticket"]
    # within tol, but not determinable: still R2m (the gate drops such a task whatever the answer)
    near = _cand([TRIM], 1000.0, {TRIM: 9.6})
    rec = _rules_iv([near, other], GOLD_TRIM, {"wide/ticket": _iv(near.id, **{TRIM: (0.25, 7.0, 10.75)})})
    assert [r["rule"] for r in rec["reasons"]] == ["R2m"]
    # determinable: graded against tol as before (R2b, then ACCEPT)
    rec = _rules_iv([trim_far, other], GOLD_TRIM, {"wide/ticket": _iv(trim_far.id, **{TRIM: (0.15, 6.0, 8.25)})})
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"] and rec["readings"]["wide/ticket"]["grade"]["off_tol"]
    rec = _rules_iv([near, other], GOLD_TRIM, {"wide/ticket": _iv(near.id, **{TRIM: (0.15, 8.5, 10.75)})})
    assert rec["decision"] == "ACCEPT" and rec["readings"]["wide/ticket"]["grade"]["not_determinable"] == []
    # a pair: one magnitude not determinable, the other off tol -> R2m and R2b
    pair = _cand(["throttled_valve", TRIM], 1000.0, {"throttled_valve": 45.0, TRIM: 6.0})
    gold = _gold_pair(5.0)  # throttled 37.1 +- 5 (off: 45), trim 6.0 +- 1 (in)
    rec = _rules_iv([pair, other], gold, {"wide/ticket": _iv(pair.id, **{"throttled_valve": (0.1, 40.0, 48.0),
                                                                          TRIM: (0.3, 4.0, 8.5)})})
    assert [r["rule"] for r in rec["reasons"]] == ["R2m", "R2b"]
    assert TRIM in rec["reasons"][0]["detail"] and "throttled_valve" in rec["reasons"][1]["detail"]
    # names differ: R2a only
    wrong = _cand(["pipe_scaling"], 900.0, {"pipe_scaling": 9.0})
    rec = _rules_iv([wrong, trim_far], GOLD_TRIM, {"wide/ticket": _iv(wrong.id, pipe_scaling=(0.5, 1.0, 26.0))})
    assert [r["rule"] for r in rec["reasons"]] == ["R2a"]
    # no interval for the magnitude (the profile failed): graded against tol as before, and flagged
    rec = _rules_iv([trim_far, other], GOLD_TRIM, {"wide/ticket": _iv(trim_far.id, **{TRIM: None})})
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"]
    assert any(f.startswith(f"{TRIM}: no magnitude interval") for f in rec["flags"])
    # an interval record of another world (not the reading's best) is not used
    rec = _rules_iv([trim_far, other], GOLD_TRIM, {"wide/ticket": _iv("elsewhere", **{TRIM: (0.322, 7.13, 11.96)})})
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"]
    assert "magnitude_intervals" not in rec["readings"]["wide/ticket"]


def test_borderline_magnitude_intervals_are_labelled():
    """Owner decision B (2026-10-11): an R2m whose W lies within BORDER_W = 0.02 of DET_W still fires but carries
    borderline = True, so results can report it apart (as twin ties are); a determinable magnitude within the
    same band is flagged borderline (reported, never decisive). Clear cases, undecided ones far from the line
    included, are not labelled. The decision never changes."""
    import agentview.fit.interval as I

    trim = _cand([TRIM], 1000.0, {TRIM: 9.6})  # gold 9.515 +- 1: within tol
    other = _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})
    rec = _rules_iv([trim, other], GOLD_TRIM, {"wide/ticket": _iv(trim.id, **{TRIM: (0.2016, 7.74, 10.76)})})
    assert [r["rule"] for r in rec["reasons"]] == ["R2m"] and rec["reasons"][0]["borderline"] is True
    assert any(f.startswith(f"{TRIM}: borderline magnitude interval") for f in rec["flags"])
    rec = _rules_iv([trim, other], GOLD_TRIM, {"wide/ticket": _iv(trim.id, **{TRIM: (0.322, 7.13, 11.96)})})
    assert [r["rule"] for r in rec["reasons"]] == ["R2m"] and rec["reasons"][0]["borderline"] is False
    assert not any("borderline" in f for f in rec["flags"])
    rec = _rules_iv([trim, other], GOLD_TRIM, {"wide/ticket": _iv(trim.id, **{TRIM: (0.19, 8.0, 10.85)})})
    assert rec["decision"] == "ACCEPT" and any(f.startswith(f"{TRIM}: borderline magnitude interval")
                                               for f in rec["flags"])
    rec = _rules_iv([trim, other], GOLD_TRIM, {"wide/ticket": _iv(trim.id, **{TRIM: (0.12, 8.5, 10.3)})})
    assert rec["decision"] == "ACCEPT" and not any("borderline" in f for f in rec["flags"])
    assert I.BORDER_W == 0.02
    assert I.borderline({"W": 0.30, "kind": "undecided", "determinable": False}) is False
    assert I.borderline({"W": 0.048, "kind": "undecided", "determinable": True}) is False
    assert I.borderline({"W": 0.211, "kind": "undecided", "determinable": False}) is True
    assert I.borderline({"W": 0.30, "kind": "bounded", "determinable": False}) is False
    assert I.borderline({"determinable": None}) is False


def test_with_the_rule_off_the_outcome_is_build_4s():
    """decide --magnitude-interval off: the class tables, grades, reasons, flags and readings are build 4's; the
    grade has build 4's four fields and no reading carries magnitude_intervals."""
    from agentview.decide.grade import grade

    trim_far = _cand([TRIM], 1000.0, {TRIM: 7.17})
    other = _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})
    rec = _rules_json([trim_far, other], GOLD_TRIM)
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"] and set(rec["reasons"][0]) == {
        "rule", "detail", "best_stop", "best_converged", "magnitude_kind"}
    for v in rec["readings"].values():
        assert set(v["grade"]) == {"correct", "names_only", "kind", "reason"} and "magnitude_intervals" not in v
    assert grade((TRIM,), {TRIM: 7.17}, GOLD_TRIM) == grade((TRIM,), {TRIM: 7.17}, GOLD_TRIM, undetermined=None)
    assert set(grade((TRIM,), {TRIM: 7.17}, GOLD_TRIM, undetermined={})) == {
        "correct", "names_only", "kind", "reason", "not_determinable", "off_tol", "undetermined"}


def test_regrade_keeps_r2m_and_regrades_the_rest(monkeypatch):
    """The regrade tool (build 5, part a) reproduces records with R2m under their own gold, and under another tol
    gives what rules() gives: R2m does not depend on the tol (W is gold-free), R2b on the determinable magnitudes
    does."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    pair = _cand(["throttled_valve", TRIM], 1000.0, {"throttled_valve": 45.0, TRIM: 6.0})
    other = _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})
    ivs = {"wide/ticket": _iv(pair.id, **{"throttled_valve": (0.1, 40.0, 48.0), TRIM: (0.3, 4.0, 8.5)})}
    tols = (1.0, 5.0, 8.0, 12.0)
    recs = {t: _rules_iv([pair, other], _gold_pair(t), ivs) for t in tols}
    assert [r["rule"] for r in recs[5.0]["reasons"]] == ["R2m", "R2b"]
    assert [r["rule"] for r in recs[12.0]["reasons"]] == ["R2m"]
    for t0 in tols:
        assert rg.differences(recs[t0], rg.regrade_record(recs[t0], recs[t0]["gold"])) == [], t0
        for t1 in tols:
            assert rg.differences(recs[t1], rg.regrade_record(recs[t0], _gold_pair(t1))) == [], (t0, t1)


def test_the_magnitude_interval_switch_reaches_decide_and_the_harness(tmp_path, monkeypatch):
    """decide --magnitude-interval on|off|both (default on: the primary readings, documented since H3b; both: the
    other settings' readings too, when they run: since 2026-10-17 wide and narrow need --refit-readings on) is
    recorded in decision.json ('magnitude_interval': on, settings), as the speed-up switches are; the harness and the
    calibration tool pass it when given. --setting both is build 5's run (wide primary)."""
    from agentview.__main__ import main

    b = os.path.join(DEV, "ops-f3-004", "r1")
    doc = ["documented"]
    for i, (args, want, early, margin) in enumerate((
            ([], doc, True, True), (["--magnitude-interval", "off"], [], None, None),
            (["--magnitude-interval", "on"], doc, True, True),
            (["--magnitude-interval", "both"], doc, True, True),  # the default runs no wide or narrow reading
            (["--magnitude-interval", "both", "--refit-readings", "on"], ["documented", "wide", "narrow"], True, True),
            (["--magnitude-interval", "both", "--setting", "both"], ["wide", "narrow"], True, True),
            (["--magnitude-interval", "on", "--setting", "both"], ["wide"], True, True),
            (["--magnitude-interval", "both", "--setting", "wide"], ["wide"], True, True),
            (["--interval-early-stop", "off"], doc, False, False),
            (["--interval-margin-stop", "off"], doc, True, False),  # owner decision 2026-10-13: the margin stop
            (["--magnitude-interval", "off", "--interval-early-stop", "off"], [], None, None))):
        out = tmp_path / f"o{i}"
        rc = main(["decide", b, "--gold", str(tmp_path / "gold.json"), "--scope", "F1/x", "--out", str(out)] + args)
        rec = json.load(open(out / "decision.json", encoding="utf-8"))
        assert rc == 0 and rec["decision"] == "OUT_OF_SCOPE"
        # off: build 4's record but for this field; on: also whether the profile search stops early (review of
        # build 5: an early stop cuts a not-determinable W just above DET_W, so a calibration of DET_W turns it off)
        assert rec["magnitude_interval"] == ({"on": True, "settings": want, "early_stop": early, "margin_stop": margin}
                                             if want else {"on": False, "settings": []})
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as H

    a = H.build_parser().parse_args(["run", "--name", "x", "--magnitude-interval", "off"])
    assert H.decide_extra(a) == ["--magnitude-interval", "off"]
    assert H.decide_extra(H.build_parser().parse_args(["run", "--name", "x"])) == []
    a = H.build_parser().parse_args(["run", "--name", "x", "--interval-early-stop", "off"])
    assert H.decide_extra(a) == ["--interval-early-stop", "off"]
    a = H.build_parser().parse_args(["run", "--name", "x", "--interval-margin-stop", "off"])
    assert H.decide_extra(a) == ["--interval-margin-stop", "off"]


CALIB_R2M = ((13112, False), (13104, None))


@pytest.mark.slow
@pytest.mark.parametrize("k, determinable", CALIB_R2M, ids=[f"k{k}" for k, _ in CALIB_R2M])
def test_the_trim_interval_on_the_saved_best_worlds_of_k13112_and_k13104(k, determinable):
    """Part (b)'s measurement (RESULTS-AVMIN-B4-GATE section 1; development draws). From the best world build 4 saved
    (decision.json 'readings', wide/ticket: its parameters), evaluated once in this run's wide world, the interval
    stage profiles the trim as decide does. No gold is read. The gate's oracle interval: k13112 [7.13, 11.96]
    (W 0.322, not admitted); k13104 [8.62, 11.53] (W 0.194, admitted). Measured from AV-min's wide view (section
    17i, after the review's reference fit): k13112 not determinable (points inside from 7.17 to 10.47, W at least
    0.220, against a converged reference fit at 8.27: 'bounded'); k13104 'undecided' (its reference fit from 10.94
    stalled, so the points inside, 7.92 to 10.94, bound nothing; the estimate W 0.201 decides). Stage CPU: about 68
    and 96 s."""
    bdir = os.path.join(CALIB, f"k{k}", "r1")
    dpath = os.path.join(RUNS, f"b4-fresh2-20261010-k{k}", f"new__k{k}", "decision.json")
    if not (os.path.isdir(bdir) and os.path.isfile(dpath)):
        pytest.skip("fresh-block bundles or build-4 records not present")
    import agentview.fit.interval as I
    import agentview.fit.search as S
    from agentview.decide.context import Context
    from agentview.fit.classes import make_cands
    from agentview.model.faults import NONE
    from agentview.parse.bundle import read_bundle

    with open(dpath, encoding="utf-8") as fh:
        rd = json.load(fh)["readings"]["wide/ticket"]
    ctx = Context(read_bundle(bdir), settings=("wide",))
    s = S.Search(ctx, log=lambda m: None)
    w = ctx.world["wide"]
    if any(o.ins.acc_basis == "exact" for o in w.obs) or (w.archetype == "station" and getattr(w, "vfd", [])):
        first = s.fit(NONE, max_jac=8)  # as Search.run: the model-based masks and the VFD input variance
        s._frozen_command_check(first)
        s.vfd_input_variance(first)
    best = _saved_wide_world(s, rd["best"], "full" if w.stride > 1 else "search")
    assert best.chi2 == pytest.approx(rd["best"]["hyd_chi2"], rel=1e-9)
    s.fits = [best]
    rec = I.interval_stage(s, {"wide": make_cands(s, "wide", [best], full=True)})
    m = rec["readings"]["wide/ticket"]["magnitudes"][TRIM]
    print(f"\nk{k}: trim {m['value']:.3f}, interval [{m['lo']:.3f}, {m['hi']:.3f}], W {m['W']:.3f} (points inside "
          f"{m['W_inner']:.3f}, outer {m['W_outer']}, {m['kind']}, reference certified {m['ref_certified']} at "
          f"{m['ref_at']}), lowered {m['lowered']:.2f}, refits {m['evals']}, rounds {m['rounds']}, "
          f"{rec['cpu_s']:.0f} CPU-s")
    assert m["kind"] in ("exact", "bounded", "undecided") and m["lo"] < m["hi"] and m["W_inner"] <= m["W"]
    if determinable is not None:  # k13112: the points inside span more than DET_W against a certified reference
        assert m["determinable"] is determinable and m["W_inner"] > I.DET_W and m["ref_certified"] is True
        assert m["kind"] in ("exact", "bounded")


def _gate_gold_tv(tol, floor):
    g = _gold_tv(tol)
    g.update(tol_source="gate",
             gate=dict(run="full-test", floor={"throttled_valve": floor}, tol={"throttled_valve": tol}))
    return g


def test_floor_reading_labels_an_accept_that_holds_only_under_the_gates_tol(monkeypatch):
    """Owner decision 2026-10-12 (AVMIN.md section 19): where the gold's tol is the gate's, the harness reports the
    decision the gate's A5.1 floor alone gives, and labels an ACCEPT that the floor alone would reject
    (accepted_under_grader_tol). A gold whose tol is not the gate's, or whose gate run gives no floor, gets none."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as h

    tv = "throttled_valve"
    cands = [_cand([tv], 1000.0, {tv: 45.0}), _cand(["pipe_scaling"], 1200.0, {"pipe_scaling": 9.0})]
    rec = _rules_json(cands, _gold_tv(12.0))  # 45.0 against 37.1: inside 12, outside 5
    assert rec["decision"] == "ACCEPT"
    out = h.floor_reading(_gate_gold_tv(12.0, 5.0), rec)
    assert out["floor_reading"]["decision"] == "REJECT"
    assert [r["rule"] for r in out["floor_reading"]["reasons"]] == ["R2b"]
    assert out["accepted_under_grader_tol"] is True
    out = h.floor_reading(_gate_gold_tv(12.0, 9.0), rec)  # the floor alone accepts as well: no label
    assert out["floor_reading"]["decision"] == "ACCEPT" and out["accepted_under_grader_tol"] is False
    floor_only = _gold_tv(12.0)
    floor_only["tol_source"] = "harness_tol_floor"
    assert h.floor_reading(floor_only, rec) == {}
    no_floor = _gate_gold_tv(12.0, 5.0)
    no_floor["gate"]["floor"] = {}
    assert h.floor_gold(no_floor) is None and h.floor_reading(no_floor, rec) == {}
    rej = _rules_json(cands, _gold_tv(5.0))  # rejected under the gate's tol too: never labelled
    out = h.floor_reading(_gate_gold_tv(5.0, 5.0), rej)
    assert out["floor_reading"]["decision"] == "REJECT" and out["accepted_under_grader_tol"] is False
    assert h.floor_reading(_gate_gold_tv(12.0, 5.0), dict(decision="REJECT", reasons=[dict(rule="R4")])) == dict(
        floor_reading=None, accepted_under_grader_tol=False)


_K13082 = os.path.join(RUNS, "b5-fresh2-20261011-k13082")


@pytest.mark.skipif(not os.path.exists(os.path.join(_K13082, "results.jsonl")),
                    reason="the build-5 k13082 run is absent")
def test_floor_reading_on_the_saved_build5_k13082(monkeypatch):
    """k13082 under build 5: ACCEPT with the gate's tol 2.67 for the worn pump; the floor 1.0 alone gives R2b, so the
    harness labels it accepted_under_grader_tol (the one case on the fresh block, RESULTS-AVMIN-B5-GATE)."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as h

    with open(os.path.join(_K13082, "results.jsonl"), encoding="utf-8") as fh:
        row = json.loads(fh.readline())
    with open(os.path.join(_K13082, "new__k13082", "decision.json"), encoding="utf-8") as fh:
        rec = json.load(fh)
    assert row["gold"]["tol_source"] == "gate" and rec["decision"] == "ACCEPT"
    out = h.floor_reading(row["gold"], rec)
    assert out["floor_reading"]["decision"] == "REJECT"
    assert [r["rule"] for r in out["floor_reading"]["reasons"]] == ["R2b"]
    assert out["accepted_under_grader_tol"] is True


def test_the_margin_stop_rule():
    """Owner decision 2026-10-13 (research PR #82): w_margin stops a profile once the outer range spans less than
    DET_W - MARGIN_W of the plausible range; never within the margin, never above the line."""
    import agentview.fit.interval as I

    assert I.MARGIN_W == 0.05 and I.DET_W == 0.2
    stop = I.w_margin(0.0, 100.0)
    assert stop(10.0, 20.0) is True  # 0.10: far below
    assert stop(10.0, 24.9) is True and stop(10.0, 25.1) is False  # the line at 0.15
    assert stop(10.0, 30.0) is False and stop(10.0, 40.0) is False  # within the margin, and above the line


def _outer_unresolved(fun, calls, over=20.0):
    """Refits that resolve inside the 95 % level but stop short outside it, overstating chi2 by ``over`` (an outer
    bound never certified), as on most of build 5's 'undecided' intervals."""
    def solve(c, state, thr=None, prev=None):
        calls.append(c)
        chi2 = fun(c)
        inside = thr is None or chi2 <= thr
        return (chi2 if inside else chi2 + over), dict(c=c), dict(mag=10.0 * c, resolved=inside)
    return solve


def test_the_margin_stop_ends_a_profile_far_below_the_line_with_the_full_searchs_verdict():
    """A flat profile between walls (as the trims' profiles), whose refits outside stop short: W_outer is never
    certified, so build 5's stop cannot settle the rule and the search runs on. The margin stop ends it once the outer
    range is below DET_W - MARGIN_W: fewer refits, and the full search's estimate lies within that range, so the
    verdict is the same. Near the line it never acts, and there the search is exactly build 5's."""
    import agentview.fit.interval as I

    def run(L, U, margin):
        calls = []
        r = I.profile_1d(_outer_unresolved(_quad(2.0, 0.05, flat=(0.8, 0.8)), calls), 2.0, 100.0, None,
                         (0.0, 10.0), settled=I.w_settled(L, U), estimate_stop=I.w_margin(L, U) if margin else None)
        return r, calls, (r["mag_hi"] - r["mag_lo"]) / (U - L)

    r0, c0, w0 = run(0.0, 400.0, False)  # the interval spans about 18 magnitude units: W about 0.045
    r1, c1, w1 = run(0.0, 400.0, True)
    assert r0["stopped_on_margin"] is False and r1["stopped_on_margin"] is True and len(c1) < len(c0)
    lo, hi = r1["margin_outer"]
    assert (hi - lo) / 400.0 < I.DET_W - I.MARGIN_W
    assert lo - 1e-9 <= r0["mag_lo"] and r0["mag_hi"] <= hi + 1e-9  # the full search's estimate lies within it
    assert w0 <= I.DET_W and w1 <= I.DET_W  # the same verdict: determinable
    r2, c2, w2 = run(0.0, 90.0, False)  # the same profile against (0, 90): W about 0.198, near the line
    r3, c3, w3 = run(0.0, 90.0, True)
    assert r3["stopped_on_margin"] is False and c3 == c2 and w3 == w2


# ------------------------------------------------------------------------------------------------------------------
# H3b (AVMIN.md section 17k): the expected delta chi2 (A3), the documented setting (A2, owner decision OD1 (b)), the
# per-claim margin rule (A3, OD2 (c)), the band check and the censor mark, and the A5 follow-up.

TRIM = "wrong_impeller_or_trim"
THR = "throttled_valve"


def test_the_expected_delta_chi2_is_twice_the_kl_divergence_on_a_hand_built_pair():
    """A hand-built pair of noise-free predictions with the same per-row noise: the expected delta chi2 (the chi2 of
    world b against world a's noise-free data) is 2 x KL(N(mu_a, s^2) || N(mu_b, s^2)), the KL taken here by numerical
    integration of the two Gaussian densities, row by row; the closed form agrees, and so does the per-tag form."""
    from scipy import integrate, stats

    from agentview.fit.expected import expected_dchi2, gaussian_kl

    mu_a = np.array([10.0, 10.3, 9.8, 11.2, 10.9])
    mu_b = np.array([10.1, 10.1, 9.9, 11.0, 11.4])
    s = np.array([0.2, 0.25, 0.1, 0.3, 0.5])
    kl_num = 0.0
    for a, b, si in zip(mu_a, mu_b, s, strict=True):
        pa, pb = stats.norm(a, si), stats.norm(b, si)
        f = lambda y, pa=pa, pb=pb: pa.pdf(y) * (pa.logpdf(y) - pb.logpdf(y))  # noqa: E731
        kl_num += integrate.quad(f, a - 12 * si, a + 12 * si, epsabs=1e-13, epsrel=1e-11)[0]
    d = expected_dchi2(mu_a, mu_b, s)
    assert abs(gaussian_kl(mu_a, mu_b, s) - kl_num) < 1e-9 * max(1.0, kl_num)
    assert abs(d - 2.0 * kl_num) < 1e-8 * max(1.0, d)
    assert abs(d - float(np.sum(((mu_a - mu_b) / s) ** 2))) < 1e-12
    assert expected_dchi2(mu_a, mu_a, s) == 0.0
    split = expected_dchi2({"A": mu_a[:2], "B": mu_a[2:]}, {"A": mu_b[:2], "B": mu_b[2:], "C": mu_b}, {"A": s[:2],
                                                                                                    "B": s[2:]})
    assert abs(split - d) < 1e-12


class _LinObs:
    def __init__(self, tag, bias=None, hw=0.0):
        self.tag, self.nseg, self.bias, self.hw, self.sensor_fault, self.kind = tag, 1, bias, hw, None, "flow"


class _LinWorld:
    """A linear stand-in station for the real Problem, LM and Search: Y = a u + b m and Z = c u (+ an offset bias
    profiled within +-0.3), m = 100 (1 - trim) the trim's ticket magnitude; per-row sigma fixed."""

    archetype, stride, batch_capable, batch_jacobian, cat_models = "station", 1, False, False, {}

    def __init__(self, setting, n=40):
        from types import SimpleNamespace

        x = np.linspace(0.0, 1.0, n)
        self.setting, self.n, self.N, self.b = setting, n, n, None
        self.a, self.bb, self.c = 1.0 + x, 0.5 * np.cos(3.0 * x), 2.0 - x
        self.s = 0.2 + 0.1 * x
        self.t = np.arange(n) * 60.0
        self.log = SimpleNamespace(recal={})
        self.obs = [_LinObs("Y"), _LinObs("Z", "offset", 0.3)]
        self.rows = {m: {"n": 2 * n, "sim": np.arange(n)} for m in ("search", "full")}
        self.data = {"Y": np.zeros(n), "Z": 0.1 + np.zeros(n)}

    @property
    def obs_by(self):
        return {o.tag: o for o in self.obs}

    def nuisance(self):
        from agentview.model.nuisance import Param

        return [Param("u_main", -2.0, 2.0, 0.0)]

    def fault_params(self, fi, vocab):
        from agentview.model.nuisance import Param

        return [Param(fi.pname(), 0.85, 1.0, 1.0, "trim ratio", "fault")]

    def simulate_memo(self, p, hyp, mode):
        return None

    def readings(self, res, p, mode):
        u = p["u_main"]
        x = next((v for k, v in p.items() if k.startswith("f:")), 1.0)
        return {"Y": self.a * u + self.bb * 100.0 * (1.0 - x), "Z": self.c * u}

    def obs_data(self, mode, tag):
        return np.arange(self.n), self.data[tag], self.s, np.zeros(self.n, int)

    def penalty(self, p):
        return np.zeros(0)

    def aux(self, res, p):
        return {}

    def convert(self, p, hyp, aux):
        return {fi.id: 100.0 * (1.0 - p[fi.pname()]) for fi in hyp.physical}


def _lin_search():
    from types import SimpleNamespace

    from agentview.fit.search import Search
    from agentview.parse.ticket import VocabRow

    ticket = SimpleNamespace(vocab={TRIM: VocabRow(TRIM, "", 4.0, 0.0, 15.0, "")}, allowed=[TRIM])
    ctx = SimpleNamespace(world={"documented": _LinWorld("documented")}, ticket=ticket, speedups={},
                          seed_bytes=b"lin", primary="documented", uv={})
    return Search(ctx, log=lambda m: None)


def _lin_cands(s, u_best=0.7, u_c=0.6, m_c=10.0):
    from agentview.fit.classes import make_cands
    from agentview.fit.search import HFit
    from agentview.model.faults import NONE, FaultInst, Hyp

    def hf(hyp, p, chi2):
        return HFit(hyp=hyp, mode="full", setting="documented", p=p, chi2=chi2, n=80, k=2, converged=True,
                    stop="converged", nsim=1, njac=1, cpu=0.0, mags=s.ctx.world["documented"].convert(p, hyp, {}))

    fi = FaultInst(TRIM, "P1")
    best = make_cands(s, "documented", [hf(NONE, {"u_main": u_best}, 100.0)], full=True)[0]
    comp = make_cands(s, "documented", [hf(Hyp((fi,)), {"u_main": u_c, fi.pname(): 1.0 - m_c / 100.0}, 103.0)],
                      full=True)[0]
    return best, comp, fi


def test_the_expected_delta_chi2_refits_the_other_class_to_the_noise_free_prediction():
    """fit.expected on a linear stand-in, through the real Problem, LM and Search: the target is the best world's
    readings plus its projected bias (y - r sigma), so the best world fits its own target exactly; the competitor
    class (a counted trim, held at m >= 4 on its own side of the minimum) refitted to the target reaches the least
    squares minimum, which equals 2 x KL between the target and the refit's prediction; its own point (fitted to the
    noisy record) lies above it."""
    from agentview.fit.expected import TargetProblem, expected_one, expected_table, gaussian_kl, noise_free
    from agentview.fit.problem import Problem

    s = _lin_search()
    w = s.ctx.world["documented"]
    best, comp, fi = _lin_cands(s)
    assert comp.cls == (TRIM,) and best.cls == ("no_fault",)
    target, sig = noise_free(s, best.hyd)
    assert np.allclose(target["Y"], w.a * 0.7, atol=1e-12)
    bias = float(np.clip(np.sum((0.1 - w.c * 0.7) / w.s ** 2) / np.sum(1.0 / w.s ** 2), -0.3, 0.3))
    assert np.allclose(target["Z"], w.c * 0.7 + bias, atol=1e-10)  # the projected offset is part of the prediction
    pr = TargetProblem(w, best.hyd.hyp, s.ctx.ticket.vocab, "full", target)
    assert float(pr(np.array([0.7])) @ pr(np.array([0.7]))) < 1e-20  # the best world fits its own target exactly
    assert Problem(w, best.hyd.hyp, s.ctx.ticket.vocab, "full").data("Y")[1] is w.data["Y"]  # the record otherwise
    e = expected_one(s, best, comp, target)
    # the analytic minimum: a bounded linear least squares in (u, m, Z's offset), m in [4, 15], the offset +-0.3
    from scipy.optimize import lsq_linear

    ws = 1.0 / w.s ** 2
    n = w.n
    A = np.zeros((2 * n, 3))
    A[:n, 0], A[:n, 1], A[n:, 0], A[n:, 2] = w.a, w.bb, w.c, 1.0
    sw = np.concatenate([1.0 / w.s, 1.0 / w.s])
    sol = lsq_linear(A * sw[:, None], np.concatenate([target["Y"], target["Z"]]) * sw,
                     bounds=([-2.0, 4.0, -0.3], [2.0, 15.0, 0.3]), method="bvls", tol=1e-14)
    best_val = float(np.sum((A @ sol.x * sw - np.concatenate([target["Y"], target["Z"]]) * sw) ** 2))
    assert e["kind"] == "converged" and e["converged"]
    assert abs(e["dchi2"] - best_val) < 1e-4 * max(1.0, best_val) + 1e-6, (e, best_val)
    u, m, zb = sol.x
    pred = np.concatenate([w.a * u + w.bb * m, w.c * u + zb])
    tgt = np.concatenate([target["Y"], target["Z"]])
    assert abs(2.0 * gaussian_kl(tgt, pred, np.concatenate([w.s, w.s])) - best_val) < 1e-9 * max(1.0, best_val)
    own = float(np.sum(((target["Y"] - w.a * 0.6 - w.bb * 10.0) / w.s) ** 2))
    zres = target["Z"] - w.c * 0.6
    zb0 = float(np.clip(np.sum(zres * ws) / np.sum(ws), -0.3, 0.3))
    own += float(np.sum(((zres - zb0) / w.s) ** 2))
    assert abs(e["unrefit"] - own) < 1e-8 * max(1.0, own) and e["dchi2"] <= e["unrefit"]
    assert e["dchi2_observed"] == 3.0 and e["setting"] == "documented"
    # the table: within the window the class is refitted; outside it is listed, not computed
    tab = {best.cls: best, comp.cls: comp}
    rec = expected_table(s, tab, best)
    assert [x["id"] for x in rec["entries"]] == [comp.id] and rec["outside_window"] == []
    comp.chi2 = best.chi2 + 20.0
    rec = expected_table(s, tab, best)
    assert rec["entries"] == [] and rec["outside_window"][0]["id"] == comp.id


def test_the_expected_delta_chi2_falls_back_to_the_observed_one_with_a_flag(monkeypatch):
    """A comparison that fails, or one the decide's CPU budget leaves out, gets the observed delta chi2 (kind
    'observed', with why); the margin record then says so (OD2's fallback)."""
    import agentview.fit.expected as E
    from agentview.decide.pipeline import margin_verdict
    from agentview.errors import BudgetExceeded

    s = _lin_search()
    best, comp, _ = _lin_cands(s)
    tab = {best.cls: best, comp.cls: comp}
    monkeypatch.setattr(E, "expected_one", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no solve")))
    rec = E.expected_table(s, tab, best)
    (e,) = rec["entries"]
    assert e["kind"] == "observed" and e["dchi2"] == 3.0 and "no solve" in e["note"]
    m = margin_verdict(rec)
    assert m["verdict"] == "clear" and m["kind"] == "observed" and any("OD2's fallback" in f for f in m["flags"])
    monkeypatch.setattr(E, "expected_one", lambda *a, **k: (_ for _ in ()).throw(BudgetExceeded("over")))
    rec = E.expected_table(s, tab, best)
    assert rec["budget"] and rec["entries"][0]["kind"] == "observed" and "CPU budget" in rec["entries"][0]["note"]


def test_the_margin_rule_is_per_claim():
    """OD2 (c): R3 when the nearest other class lies within power 0.10, an ACCEPT only beyond ln 3, margin-dependent
    between; on the expected delta chi2, nearest by that value (not by the observed one). An upper bound (an
    unconverged refit) at or below ln 10 cannot show an ACCEPT's margin: the verdict is margin-dependent, reason
    'upper bound' (review of the H3b build: k13102's 3.03 upper bound had given an ACCEPT); one above ln 10 does not
    block it, an upper bound within power 0.10 still shows R3, and the observed fallback (OD2's) decides with its flag.
    Without an expected record the observed delta chi2 decides, flagged."""
    from agentview.decide.pipeline import margin_verdict

    def ent(i, d, kind="converged", obs=1.0):
        return dict(cls=[f"c{i}"], id=f"w{i}", dchi2=d, dchi2_observed=obs, kind=kind, df=0.0)

    assert margin_verdict(dict(entries=[ent(1, 0.05)]))["verdict"] == "R3"
    assert margin_verdict(dict(entries=[ent(1, 0.1319884)]))["verdict"] == "R3"
    assert margin_verdict(dict(entries=[ent(1, 0.14)]))["verdict"] == "margin-dependent"
    assert margin_verdict(dict(entries=[ent(1, 2.1972246)]))["verdict"] == "margin-dependent"
    m = margin_verdict(dict(entries=[ent(1, 2.3), ent(2, 9.0, obs=0.5)]))
    assert m["verdict"] == "clear" and m["competitor"]["id"] == "w1" and m["flags"] == []
    m = margin_verdict(dict(entries=[ent(1, 1.0, obs=9.0), ent(2, 3.0, obs=0.2)]))  # nearest by the expected value
    assert m["verdict"] == "margin-dependent" and m["competitor"]["id"] == "w1" and m["kind"] == "expected"
    m = margin_verdict(dict(entries=[ent(1, 3.0, kind="upper bound")]))
    assert m["verdict"] == "margin-dependent" and m["reason"] == "upper bound" and m["unresolved"] == ["w1"]
    assert any("margin-dependent on an upper bound" in f for f in m["flags"])
    m = margin_verdict(dict(entries=[ent(1, 2.5), ent(2, 4.0, kind="upper bound")]))  # the nearest is resolved
    assert m["verdict"] == "margin-dependent" and m["reason"] == "upper bound" and m["competitor"]["id"] == "w2"
    m = margin_verdict(dict(entries=[ent(1, 2.5), ent(2, 4.7, kind="upper bound")]))  # beyond ln 10: decides nothing
    assert m["verdict"] == "clear" and m["reason"] == "nearest" and m["unresolved"] == []
    assert margin_verdict(dict(entries=[ent(1, 0.1, kind="upper bound")]))["verdict"] == "R3"
    m = margin_verdict(dict(entries=[ent(1, 3.0, kind="observed")]))  # OD2's fallback: allowed, flagged elsewhere
    assert m["verdict"] == "clear" and m["kind"] == "observed"
    m = margin_verdict(dict(entries=[ent(1, 1.0, kind="upper bound")]))
    assert m["verdict"] == "margin-dependent" and m["reason"] == "nearest" and any("may lie nearer" in f
                                                                                    for f in m["flags"])
    assert margin_verdict(dict(entries=[]))["verdict"] == "clear"
    prim = dict(competitor=dict(cls=["x"], id="wx", nuisance={"df": 0.2}), dchi2=0.1)
    m = margin_verdict(None, prim)
    assert m["verdict"] == "R3" and m["kind"] == "observed" and m["competitor"]["df"] == 0.2
    assert any("not computed" in f for f in m["flags"])


# ---------------------------------------------------------------------------------- the documented setting (A2)

LABELLER_DOCUMENTED = os.path.join(ROOT, "research", "labeller_documented.json")


def test_the_documented_setting_copies_the_labellers_documented_table():
    """agentview/families.json's documented setting has the labeller's documented numbers (labeller-documented/1,
    never imported): as-built boxes, roughness, minor losses, the leak exponent 0.5-2.79, the slip factors, the two
    bands (EN 50160 +-0.5 Hz with IEC slip for absence claims, the grid code's +-0.05 Hz at print for second
    answers), the bias and drift rules. Every row AV-min fits carries a basis code; the generator-tied rows are G.
    The labeller's files keep their hashes."""
    from agentview.model.nuisance import basis_of, setting_family

    lab = json.load(open(LABELLER_DOCUMENTED, encoding="utf-8"))
    L = lab["setting"]
    av = json.load(open(os.path.join(PKG, "families.json"), encoding="utf-8"))
    A = av["settings"]["documented"]
    assert A["asbuilt"]["box"] == L["asbuilt"]["box"] and A["asbuilt"]["small_pump_widen"] == L["asbuilt"][
        "small_pump_widen"]
    assert A["roughness_ratio"] == L["roughness_ratio"] and A["u_minor"] == L["u_minor"]
    assert A["leak_beta"] == L["leak_beta"] == [0.5, 2.79]
    assert A["slip_factor"] == L["slip_factor"] and A["slip_factor_small"] == L["slip_factor_small"]
    assert A["slip_small_p_rated_w"] == L["slip_small_p_rated_w"]
    hw = lab["bands"]["absence"]["dol_band"]
    assert A["bands"]["absence"]["dol_df_hz"] == [-hw, hw] == A["dol_df_hz"] and A["slip"] == "iec"
    assert lab["bands"]["absence"]["slip"] == A["bands"]["absence"]["slip"] == "iec"
    hw2 = lab["bands"]["second_answers"]["dol_band"]
    assert A["bands"]["second_answers"]["dol_df_hz"] == [-hw2, hw2] and A["bands"]["second_answers"]["slip"] == "print"
    assert L["bias_rule"] == A["bias"]["rule"] == "stated"
    for key in ("monotone_required", "iso_bars", "sensor_fault_x_accuracy"):  # review of the H3b build
        assert A[key] == L[key], key
    assert L["drift_rule"] == "double" and A["uv_window_drift_pct_30d"] == av["settings"]["wide"][
        "uv_window_drift_pct_30d"]
    # basis codes (design section 2.2 and section 6 item 5)
    want = {"asbuilt.f_q": "J", "asbuilt.f_h": "J", "asbuilt.s_h": "G", "asbuilt.f_l": "G", "asbuilt.s_l": "G",
            "roughness": "G", "u_minor": "G", "deposit": "G", "drift": "G", "leak_beta": "C", "held_level": "D",
            "bias": "D", "filter_share": "J", "f_irr": "G", "sleeve": "J", "dol_df": "D+C", "slip": "D+C"}
    assert {k: basis_of(A, k) for k in want} == want
    assert A["leak_beta_lo_basis"] == "G" and A["asbuilt"]["monotone_basis"] == "G" and av["fixed"]["basis"] == "G"
    assert A["f_irr_lo_basis"] == "J"  # A6 fixes (D5): f_irr's lower edge 0 is a physical limit, not tied (G)
    # the AV-min-only rows keep AV-min's own wide numbers (no number from the generator side)
    for key in ("filter_share", "a_dep", "b_dep", "f_irr", "sleeve_rate_per_day", "sleeve0", "held_level_m"):
        assert A[key] == av["settings"]["wide"][key], key
    T = setting_family("tight")
    assert T["dol_df_hz"] == [-0.05, 0.05] and T["slip"] == "print"
    assert {k: v for k, v in T.items() if k not in ("dol_df_hz", "slip", "label", "dol_df_label", "derived_from",
                                                     "band")} == {k: v for k, v in A.items()
                                                                  if k not in ("dol_df_hz", "slip", "label",
                                                                               "dol_df_label")}
    assert av["margins"]["primary"] == "per_claim" and av["margins"]["per_claim"]["reject"] == "power_0.10"
    assert hashlib.sha256(open(LABELLER_DOCUMENTED, "rb").read()).hexdigest().startswith("16c2f49f")
    assert hashlib.sha256(open(LABELLER_FAMILIES, "rb").read()).hexdigest().startswith("5c0666fc")


def test_the_documented_worlds_on_a_dev_station():
    """A documented Context also builds the second-answer band's world ('tight'). The documented world frees each
    running motor's slip factor (k_s 0.8-1.2: IEC 60034-1) and keeps the EN 50160 band; tight and wide have no slip
    leaf, tight the grid code's +-0.05 Hz. At k_s = 1 a documented world's readings are the wide world's, bit for
    bit; a slip factor below 1 raises a DOL pump's speed (less slip). The bias boxes are the wide (stated) ones."""
    from agentview.decide.context import Context
    from agentview.model.faults import NONE
    from agentview.parse.bundle import read_bundle

    ctx = Context(read_bundle(os.path.join(DEV, "ops-f3-004", "r1")), settings=("documented", "wide", "narrow"))
    assert ctx.primary == "documented" and ctx.settings == ("documented", "wide", "narrow", "tight")
    d, w = ctx.world["documented"], ctx.world["wide"]
    assert ctx.world["tight"].fam["dol_df_hz"] == [-0.05, 0.05]
    names = {s: {q.name: (q.lo, q.hi) for q in ctx.world[s].nuisance()} for s in ctx.settings}
    assert {k for k in names["documented"] if k.startswith("ks@")} == {f"ks@{u}" for u in d.running_units}
    assert not any(k.startswith("ks@") for s in ("wide", "narrow", "tight") for k in names[s])
    assert names["documented"]["df"] == (-0.5, 0.5) and names["tight"]["df"] == (-0.05, 0.05)
    assert names["documented"]["ks@P1"] == (0.8, 1.2)
    p = {q.name: q.x0 for q in w.nuisance()}
    pd = dict(p, **{f"ks@{u}": 1.0 for u in d.running_units})
    ya = w.readings(w.simulate(p, NONE, "full"), p, "full")
    yb = d.readings(d.simulate(pd, NONE, "full"), pd, "full")
    assert set(ya) == set(yb) and all(np.array_equal(ya[k], yb[k]) for k in ya)
    dol = next(u for u in d.running_units if d.units[u].drive is None)
    m = d.motor_at(d.units[dol], {f"ks@{dol}": 0.8})
    m0 = d.units[dol].motor
    assert abs((m.n_sync(m.f_nom) - m.n_fl) - 0.8 * (m0.n_sync(m0.f_nom) - m0.n_fl)) < 1e-9
    assert d.motor_at(d.units[dol], {f"ks@{dol}": 1.0}) is m0
    pk = dict(pd, **{f"ks@{dol}": 0.8})
    yk = d.readings(d.simulate(pk, NONE, "full"), pk, "full")
    sp = [o.tag for o in d.obs if o.signal == f"{dol}.n"]
    if sp:
        assert np.nanmedian(yk[sp[0]] - yb[sp[0]]) > 0.0
    assert any(not np.array_equal(yk[k], yb[k]) for k in yk)
    assert [o.hw for o in d.obs] == [o.hw for o in w.obs]
    assert ctx.uv == {}  # a station has no UV block


def test_the_binding_rows_carry_their_basis_codes():
    """BaseWorld.binding_rows (fit.censor's test): a free parameter at an end of its box, with the row's basis code;
    the leak exponent's lower edge is G (it equals the generator's), its upper edge C. A6 fixes (D5, 2026-10-17):
    the irreversible fraction's lower edge 0 is J (a fraction cannot be negative: the row's own basis, design section
    6 item 5), its upper edge 0.1 G (twice the narrow setting's generator prior); both were G (k13082's mark)."""
    from agentview.model.nuisance import Param, setting_family
    from agentview.model.world import BaseWorld

    class W:
        cat_models = {}
        fam = setting_family("documented")
        binding_rows = BaseWorld.binding_rows

        def nuisance(self):
            return [Param("rough", 0.25, 4.0, 1.0), Param("share", 0.05, 0.5, 0.2), Param("df", -0.5, 0.5, 0.0),
                    Param("ks@P1", 0.8, 1.2, 1.0), Param("u_main", 0.7, 1.3, 1.0), Param("f_irr", 0.0, 0.1, 0.0)]

    rows = W().binding_rows({"rough": 4.0, "share": 0.5, "df": 0.1, "ks@P1": 0.8, "u_main": 1.0,
                             "f:leak_beta": 0.5})
    got = {r["param"]: (r["row"], r["side"], r["basis"]) for r in rows}
    assert got == {"rough": ("roughness", "hi", "G"), "share": ("filter_share", "hi", "J"),
                   "ks@P1": ("slip", "lo", "D+C"), "f:leak_beta": ("leak_beta", "lo", "G")}
    rows = W().binding_rows({"rough": 1.0, "f:leak_beta": 2.79})
    assert [(r["param"], r["basis"]) for r in rows] == [("f:leak_beta", "C")]
    assert [(r["row"], r["side"], r["basis"]) for r in W().binding_rows({"f_irr": 0.0})] == [("f_irr", "lo", "J")]
    assert [(r["row"], r["side"], r["basis"]) for r in W().binding_rows({"f_irr": 0.1})] == [("f_irr", "hi", "G")]


# ---------------------------------------------------------------------------------- the rules (stand-in search)

H3B_VOCAB = {TRIM: (4.0, 0.0, 15.0), THR: (20.0, 0.0, 80.0)}
GOLD_THR3 = dict(label="identified", faults=[THR], magnitudes={THR: dict(value=37.1, tol=5.0)})


def _h3b_search():
    """A real Search on stand-in worlds (documented and tight) with no simulation: the band check's refits and the
    expected delta chi2 are scripted by the tests (monkeypatch)."""
    import time
    from types import SimpleNamespace

    from agentview.fit.search import Search
    from agentview.model.nuisance import Param
    from agentview.parse.ticket import VocabRow

    vocab = {k: VocabRow(k, "", a, lo, hi, "") for k, (a, lo, hi) in H3B_VOCAB.items()}

    class World:
        archetype, stride, obs_by, cat_models = "station", 1, {}, {}
        rows = {"full": {"n": 10000}, "search": {"n": 10000}}

        def __init__(self, setting):
            self.setting = setting

        def nuisance(self):
            return [Param("df", -0.5, 0.5, 0.0)] if self.setting == "documented" else [Param("df", -0.05, 0.05, 0.0)]

    class FakeSearch(Search):
        def __init__(self):
            self.ctx = SimpleNamespace(ticket=SimpleNamespace(vocab=vocab, allowed=list(vocab), pairs_allowed=True,
                                                              parsimony=True),
                                       world={"documented": World("documented"), "tight": World("tight")},
                                       counts={}, primary="documented", uv={})
            self.uv, self.fits, self.budget, self.t0 = {}, [], 1e9, time.process_time()
            self.log, self.pair_rule, self.refit_records = (lambda m: None), dict(fit_pairs=False), {}

    return FakeSearch()


def _h3b_world(name, m, chi2, df=0.0, ks=1.0, setting="documented"):
    from agentview.fit.search import HFit
    from agentview.model.faults import FaultInst, Hyp

    fi = FaultInst(name, "P1") if name == TRIM else FaultInst(name)
    p = {"df": df, fi.pname(): 1.0 - m / 100.0}
    if setting == "documented":
        p["ks@P1"] = ks
    return HFit(hyp=Hyp((fi,)), mode="full", setting=setting, p=p, chi2=chi2, n=10000, k=10, converged=True,
                stop="converged", nsim=1, njac=1, cpu=0.0, mags={fi.id: m})


def _h3b_cands(s, worlds):
    from agentview.fit.classes import make_cands

    return make_cands(s, "documented", worlds, full=True)


def _script_band(monkeypatch, refit, expected):
    """band check stand-ins: refit(hf) -> (chi2, df) of its tight refit, or an exception; expected(best_cand, table)
    -> [(class name, D)] for the tight table's margin; the tight interval stage gives no interval."""
    import agentview.decide.band as B
    import agentview.fit.interval as I

    calls = []

    def fake_refit(search, hf, log=None):
        calls.append(hf.id)
        r = refit(hf)
        if isinstance(r, BaseException):
            raise r
        chi2, df = r
        name = hf.hyp.faults[0].name
        h = _h3b_world(name, hf.mags[hf.hyp.faults[0].id], chi2, df=df, setting="tight")
        return h, dict(id=hf.id, source_chi2=hf.chi2, chi2=chi2, gap=chi2 - hf.chi2, df=df, converged=True,
                       stop="converged", rounds=[])

    def fake_expected(search, tab, best, setting=None):
        ents = [dict(cls=list(c.cls), id=c.id, dchi2=d, dchi2_observed=c.chi2 - best.chi2, kind="converged",
                     df=c.hyd.p.get("df"), refit_setting=setting, refit_df=c.hyd.p.get("df"), refit_ks={})
                for c in tab.values() if c.cls != best.cls for nm, d in expected(best, tab) if c.cls == (nm,)]
        return dict(entries=sorted(ents, key=lambda e: e["dchi2"]), outside_window=[])

    monkeypatch.setattr(B, "refit_tight", fake_refit)
    monkeypatch.setattr(B, "expected_table", fake_expected)
    monkeypatch.setattr(I, "interval_stage", lambda search, full, settings=(), **k: dict(
        readings={"tight/ticket": dict(world=min(full["tight"], key=lambda c: c.chi2).id, magnitudes={})}))
    return calls


def _h3b_decide(s, cands, gold, exp_entries, censor=None, refit=None, t_fit=None, intervals=None, cont=None):
    """decision.json's outcome fields from the real rules() on the documented stand-ins, written as JSON. ``refit``:
    fields of the world each expected entry rests on (refit_df, refit_ks; the class-best world's df otherwise).
    ``t_fit``: R1's T_fit (OD8b; None: decide's default). ``intervals``: the primary reading's magnitude-interval
    record (step 7, as interval_stage writes it: _main_profile), or none."""
    from agentview.decide.pipeline import _jsonable, rules

    best = min(cands, key=lambda c: c.chi2)
    exp = dict(entries=[dict(dict(cls=list(c.cls), id=c.id, dchi2=d, dchi2_observed=c.chi2 - best.chi2,
                                  kind="converged", df=c.hyd.p.get("df")), **(refit or {})) for c, d in exp_entries],
               outside_window=[])
    full = {"documented": cands, "primary": "documented", "expected": exp,
            "censor": censor or dict(binding=[], censors=False)}
    rec = {"censor": _jsonable(full["censor"])}
    if intervals is not None:
        full["intervals"] = intervals
        rec["magnitude_interval"] = _jsonable(intervals)
    if cont is not None:  # owner decision (B): decision.json 'continued_fits', as _decide records it
        rec["continued_fits"] = _jsonable(cont)
    rules(rec, s, full, gold, t_fit=t_fit)
    rec["gold"] = gold
    return json.loads(json.dumps(_jsonable(rec)))


def test_a_rejection_that_does_not_survive_the_tight_band_is_band_dependent(monkeypatch):
    """OD1 (b) on a synthetic case. The documented best world (a trim, graded wrong against a throttled-valve gold:
    R2a) needs a DOL frequency offset of 0.3 Hz. At the second-answer band (every class-best world within the window
    refitted inside +-0.05 Hz with the slip at print; review of the H3b build: the in-band throttle too) the trim loses
    10 in chi2 and the throttle 0.2, so the gold's class fits best there with nothing within ln 3 of it: the rejection
    does not survive, and the outcome is BAND_DEPENDENT (reported apart). Losing only 1, the trim still fits best: the
    rejection survives (REJECT). A best world inside the band at print needs no check (REJECT). One inside the band by
    delta f but with a slip factor off print (k_s 0.85) is checked under the default trigger (df+slip); under OD1's
    literal trigger (df) it is not refitted, so the rejection is slip-dependent: BAND_DEPENDENT. A check the CPU budget
    stops, or one that fails, is band-dependent too."""
    import agentview.decide.band as B
    from agentview.errors import BudgetExceeded

    s = _h3b_search()
    trim = _h3b_world(TRIM, 10.0, 1000.0, df=0.3)
    thr = _h3b_world(THR, 37.0, 1003.0, df=0.01)
    cands = _h3b_cands(s, [trim, thr])
    c_trim, c_thr = cands

    def at_band(trim_chi2):
        return lambda hf: (trim_chi2, 0.05) if hf.hyp.faults[0].name == TRIM else (hf.chi2 + 0.2, 0.01)

    calls = _script_band(monkeypatch, at_band(1010.0), lambda b, t: [(TRIM, 7.0), (THR, 7.0)])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_thr, 3.5)])
    assert [r["rule"] for r in rec["reasons"]] == ["R2a"] and rec["decision"] == "BAND_DEPENDENT"
    bc = rec["band_check"]
    assert bc["status"] == "done" and bc["survives"] is False and bc["tight_outcome"] == "ACCEPT"
    assert calls == [trim.id, thr.id]  # both class-best worlds within the window are refitted inside the band
    assert {r["setting"] for r in bc["table"]} == {"tight"} and bc["need"]["off_band"] == [c_trim.id]
    assert bc["best"]["cls"] == [THR] and "band-dependent" in rec["outcome_detail"]
    assert rec["primary"]["reading"] == "documented/ticket" and rec["margin"]["verdict"] == "clear"
    _script_band(monkeypatch, at_band(1001.0), lambda b, t: [(THR, 7.0)])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_thr, 3.5)])
    assert rec["decision"] == "REJECT" and rec["band_check"]["survives"] is True
    assert [r["rule"] for r in rec["band_check"]["tight_reasons"]] == ["R2a"]
    calls = _script_band(monkeypatch, at_band(1010.0), lambda b, t: [])
    trim_print = _h3b_world(TRIM, 10.0, 1000.0, df=0.02, ks=1.0)
    rec = _h3b_decide(s, _h3b_cands(s, [trim_print, thr]), GOLD_THR3, [(c_thr, 3.5)])
    assert rec["decision"] == "REJECT" and rec["band_check"]["status"] == "not needed" and calls == []
    trim_in = _h3b_world(TRIM, 10.0, 1000.0, df=0.02, ks=0.85)
    cin = _h3b_cands(s, [trim_in, thr])
    calls = _script_band(monkeypatch, at_band(1000.5), lambda b, t: [(THR, 7.0)])
    rec = _h3b_decide(s, cin, GOLD_THR3, [(cin[1], 3.5)])
    bc = rec["band_check"]
    assert bc["trigger"] == "df+slip" and bc["need"]["off_band"] == [] and bc["need"]["off_print"] == [cin[0].id]
    assert bc["status"] == "done" and rec["decision"] == "REJECT" and trim_in.id in calls
    monkeypatch.setattr(B, "BAND_TRIGGER", "df")  # OD1's literal trigger
    calls = _script_band(monkeypatch, at_band(1000.5), lambda b, t: [(THR, 7.0)])
    rec = _h3b_decide(s, cin, GOLD_THR3, [(cin[1], 3.5)])
    assert rec["band_check"]["status"] == "slip-dependent" and calls == [] and rec["decision"] == "BAND_DEPENDENT"
    assert rec["band_check"]["slip_dependent"] == [cin[0].id] and "slip-dependent" in rec["outcome_detail"]
    assert any("slip-dependent rejection" in f for f in rec["flags"])
    monkeypatch.setattr(B, "BAND_TRIGGER", "df+slip")
    _script_band(monkeypatch, lambda hf: BudgetExceeded("CPU budget 2700 s exceeded during band check"),
                 lambda b, t: [])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_thr, 3.5)])
    assert rec["decision"] == "BAND_DEPENDENT" and rec["band_check"]["status"] == "incomplete"
    assert rec["band_check"]["survives"] is None and "did not finish" in rec["outcome_detail"]
    _script_band(monkeypatch, lambda hf: RuntimeError("no solve"), lambda b, t: [])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_thr, 3.5)])  # any failure: recorded, band-dependent (not ERROR)
    assert rec["decision"] == "BAND_DEPENDENT" and rec["band_check"]["status"] == "incomplete"
    assert rec["band_check"]["why"] == "RuntimeError: no solve"


def test_an_r3_rejection_is_checked_at_the_band_and_r1_is_not(monkeypatch):
    """R3 (the trim within power 0.10 of a correct best world) rests on two worlds: the best, and the world the trim's
    expected delta chi2 rests on, here at 0.3 Hz. At the second-answer band (both refitted inside it) the trim lies at
    D = 2.0: margin-dependent there, so the rejection does not survive (BAND_DEPENDENT, its tight outcome
    MARGIN_DEPENDENT); within power 0.10 it survives. The trigger reads the world R3's delta chi2 rests on, not the
    class-best world (review of the H3b build): a trim whose class-best world lies inside the band but whose refit to
    the best world's prediction needs 0.3 Hz is checked. With R1 the rejection stands and nothing is refitted."""
    s = _h3b_search()
    thr = _h3b_world(THR, 37.0, 1000.0, df=0.0)
    trim = _h3b_world(TRIM, 10.0, 1000.05, df=0.3)
    cands = _h3b_cands(s, [thr, trim])
    c_thr, c_trim = cands

    def at_band(hf):
        return (1000.5, 0.0) if hf.hyp.faults[0].name == THR else (1002.0, 0.05)

    calls = _script_band(monkeypatch, at_band, lambda b, t: [(TRIM, 2.0)])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_trim, 0.05)])
    assert [r["rule"] for r in rec["reasons"]] == ["R3"] and "power 0.10" in rec["reasons"][0]["detail"]
    assert rec["decision"] == "BAND_DEPENDENT" and rec["band_check"]["tight_outcome"] == "MARGIN_DEPENDENT"
    assert sorted(calls) == sorted([thr.id, trim.id])
    calls = _script_band(monkeypatch, at_band, lambda b, t: [(TRIM, 0.02)])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_trim, 0.05)])
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["band_check"]["tight_reasons"]] == ["R3"]
    trim_in = _h3b_world(TRIM, 10.0, 1000.05, df=0.02, ks=1.0)
    cin = _h3b_cands(s, [thr, trim_in])
    calls = _script_band(monkeypatch, at_band, lambda b, t: [(TRIM, 2.0)])
    rec = _h3b_decide(s, cin, GOLD_THR3, [(cin[1], 0.05)])  # its refit inside the band too: no check
    assert rec["band_check"]["status"] == "not needed" and rec["decision"] == "REJECT" and calls == []
    rec = _h3b_decide(s, cin, GOLD_THR3, [(cin[1], 0.05)], refit=dict(refit_df=0.3, refit_ks={}))
    bc = rec["band_check"]
    assert bc["need"]["off_band"] == [cin[1].id] and bc["status"] == "done" and rec["decision"] == "BAND_DEPENDENT"
    assert rec["margin"]["competitor"]["refit_df"] == 0.3 and rec["margin"]["competitor"]["df"] == 0.02
    misfit = _h3b_cands(s, [_h3b_world(THR, 37.0, 20000.0, df=0.3), _h3b_world(TRIM, 10.0, 20000.05, df=0.3)])
    calls = _script_band(monkeypatch, at_band, lambda b, t: [])
    rec = _h3b_decide(s, misfit, GOLD_THR3, [(misfit[1], 0.05)])  # chi2_nu 2.0 > T_fit: R1, and R3
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["reasons"]] == ["R1", "R3"] and calls == []
    assert rec["band_check"]["status"] == "not run"


def test_margin_dependent_outcomes_are_reported_apart(monkeypatch):
    """OD2 (c): with the best world correct and no rule fired, a class at D between power 0.10 and ln 3 makes the
    outcome MARGIN_DEPENDENT (no reason, the margin record says why); beyond ln 3 it is an ACCEPT; within power 0.10
    it is R3. The decision follows the expected delta chi2, not the observed one."""
    s = _h3b_search()
    _script_band(monkeypatch, lambda hf: (1.0, 0.0), lambda b, t: [])
    thr = _h3b_world(THR, 37.0, 1000.0)
    trim = _h3b_world(TRIM, 10.0, 1000.05)  # observed 0.05: R3 at power 0.10 on the observed value
    cands = _h3b_cands(s, [thr, trim])
    c_trim = cands[1]
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_trim, 1.0)])
    assert rec["decision"] == "MARGIN_DEPENDENT" and rec["reasons"] == []
    assert rec["margin"]["verdict"] == "margin-dependent" and "margin-dependent" in rec["outcome_detail"]
    assert rec["readings"]["documented/ticket"]["margin"]["dchi2"] == 1.0
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_trim, 2.5)])
    assert rec["decision"] == "ACCEPT" and rec["censored"] is False
    rec = _h3b_decide(s, cands, GOLD_THR3, [(c_trim, 0.1)])
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["reasons"]] == ["R3"]
    rec = _h3b_decide(s, cands, dict(GOLD_THR3, magnitudes={THR: dict(value=37.1, tol=0.01)}), [(c_trim, 1.0)])
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["reasons"]] == ["R2b"]  # R2 rejects whatever the
    # margin


def test_an_accept_a_g_row_binds_is_censored(monkeypatch):
    """OD1 (b), framework section 6: an ACCEPT whose worlds press on a G box (here the competitor's roughness ratio
    at 4, row 6) is marked censored: decision ACCEPT, 'censored' true, a flag, never evidence of validity. A J box at
    its edge (the filter share) does not censor; nor does a G row bind a rejection's mark."""
    from agentview.fit.censor import censor_record
    from agentview.model.nuisance import Param, setting_family
    from agentview.model.world import BaseWorld

    class W:
        archetype, cat_models, stride, obs_by = "station", {}, 1, {}
        rows = {"full": {"n": 10000}, "search": {"n": 10000}}
        fam = setting_family("documented")
        binding_rows = BaseWorld.binding_rows

        def nuisance(self):
            return [Param("rough", 0.25, 4.0, 1.0), Param("share", 0.05, 0.5, 0.2), Param("df", -0.5, 0.5, 0.0)]

    s = _h3b_search()
    s.ctx.world["documented"] = W()
    _script_band(monkeypatch, lambda hf: (1.0, 0.0), lambda b, t: [])
    thr = _h3b_world(THR, 37.0, 1000.0)
    thr.p.update(rough=1.0, share=0.5)
    trim = _h3b_world(TRIM, 10.0, 1010.0)
    trim.p.update(rough=4.0, share=0.2)
    cands = _h3b_cands(s, [thr, trim])
    cen = censor_record(s, cands)
    assert cen["censors"] and [b["world"] for b in cen["binding"]] == [trim.id]
    assert cen["binding"][0]["g_rows"] == ["roughness"] and cen["worlds"][0]["g_rows"] == []
    rec = _h3b_decide(s, cands, GOLD_THR3, [(cands[1], 9.0)], censor=cen)
    assert rec["decision"] == "ACCEPT" and rec["censored"] is True
    assert any(f.startswith("censored ACCEPT") for f in rec["flags"]) and "censored" in rec["outcome_detail"]
    trim.p["rough"] = 2.0
    cen = censor_record(s, cands)
    assert not cen["censors"] and cen["worlds"][0]["rows"][0]["basis"] == "J"
    rec = _h3b_decide(s, cands, GOLD_THR3, [(cands[1], 9.0)], censor=cen)
    assert rec["decision"] == "ACCEPT" and rec["censored"] is False
    # review of the H3b build: a world the margin's expected delta chi2 rests on (the competitor refitted to the best
    # world's prediction) that presses on a G box censors, though no class-best world does
    exp = dict(entries=[dict(cls=[TRIM], id=cands[1].id, dchi2=9.0, dchi2_observed=10.0, kind="converged",
                             refit_source="the refit", refit_rows=[dict(param="u_main", row="u_minor", side="hi",
                                                                         value=1.3, basis="G")])])
    cen = censor_record(s, cands, exp=exp)
    assert cen["censors"] and [x["world"] for x in cen["binding"]] == [f"{cands[1].id} (refit)"]
    assert cen["binding"][0]["g_rows"] == ["u_minor"] and "expected delta chi2 rests on" in cen["binding"][0]["source"]
    exp["entries"][0]["refit_rows"] = None  # the observed fallback: its world is the class-best world, checked already
    assert not censor_record(s, cands, exp=exp)["censors"]
    # a class far outside the expected delta chi2's window still censors: freeing a box can move a class a long way
    # (k13102: the slip leaf took pipe scaling from 55.2 to 2.36)
    far = _h3b_world(TRIM, 10.0, 1500.0)
    far.p.update(rough=4.0, share=0.2)
    cen = censor_record(s, _h3b_cands(s, [thr, far]))
    assert cen["censors"] and cen["binding"][0]["dchi2"] == 500.0
    trim.p["rough"] = 4.0
    rec = _h3b_decide(s, cands, dict(GOLD_THR3, faults=[TRIM], magnitudes={TRIM: dict(value=10.0, tol=1.0)}),
                      [(cands[1], 9.0)], censor=censor_record(s, cands))
    assert rec["decision"] == "REJECT" and rec["censored"] is False


def test_the_regrade_applies_the_h3b_rules_to_a_documented_record(monkeypatch):
    """research/avmin_regrade.py on a documented record: under its own gold it reproduces decision, reasons, flags,
    the outcome's detail, the censor mark and the band check's verdict; a recorded band check is regraded from the
    record (its tight table is gold-blind). The need for a check is recomputed from the regraded reasons (review of the
    H3b build). A regrade that needs a check the decide did not run, or intervals at the band the record does not hold
    (the decide profiled the tight best only when its names matched the record's gold), gives NEEDS_RERUN, never a
    REJECT; a regrade whose worlds all lie inside the band needs no check."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    s = _h3b_search()
    trim = _h3b_world(TRIM, 10.0, 1000.0, df=0.3)
    thr = _h3b_world(THR, 37.0, 1003.0, df=0.01)
    cands = _h3b_cands(s, [trim, thr])

    def at_band(hf):
        return (1010.0, 0.05) if hf.hyp.faults[0].name == TRIM else (1003.2, 0.01)

    _script_band(monkeypatch, at_band, lambda b, t: [(TRIM, 7.0)])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(cands[1], 3.5)])
    assert rec["decision"] == "BAND_DEPENDENT"
    same = rg.regrade_record(rec, rec["gold"])
    assert rg.differences(rec, same) == [] and same["decision"] == "BAND_DEPENDENT"
    tight_tol = dict(GOLD_THR3, magnitudes={THR: dict(value=37.1, tol=0.01)})
    again = rg.regrade_record(rec, tight_tol)  # at the band the throttle (37.0) misses a tol of 0.01: it survives
    assert again["decision"] == "REJECT" and again["band_check"]["survives"] is True
    assert [r["rule"] for r in again["band_check"]["tight_reasons"]] == ["R2b"]
    # a check done under a gold whose names did not match the tight best, regraded under one whose names do: R2m at
    # the band cannot be read (the record holds no intervals there), so NEEDS_RERUN
    nofault = dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={})
    rec0 = _h3b_decide(s, cands, nofault, [(cands[1], 3.5)])
    assert rec0["band_check"]["status"] == "done" and "best_profiled" not in rec0["band_check"]
    assert rg.differences(rec0, rg.regrade_record(rec0, nofault)) == []
    r = rg.regrade_record(rec0, GOLD_THR3)
    assert r["decision"] == "NEEDS_RERUN" and r["needs_rerun"] and r["band_check"]["needs_rerun"]
    # an ACCEPT: no band check ran; a regrade to R2b needs one only when the best world lies off the band
    thr0 = _h3b_world(THR, 37.0, 1000.0, df=0.01)
    trim2 = _h3b_world(TRIM, 10.0, 1010.0, df=0.3)
    acc = _h3b_decide(s, _h3b_cands(s, [thr0, trim2]), GOLD_THR3, [(_h3b_cands(s, [trim2])[0], 9.0)])
    assert acc["decision"] == "ACCEPT" and acc["band_check"]["status"] == "not run"
    assert rg.differences(acc, rg.regrade_record(acc, acc["gold"])) == []
    r = rg.regrade_record(acc, tight_tol)
    assert r["decision"] == "REJECT" and r["band_check"]["status"] == "not needed" and not r["needs_rerun"]
    thr_off = _h3b_world(THR, 37.0, 1000.0, df=0.2)
    acc = _h3b_decide(s, _h3b_cands(s, [thr_off, trim2]), GOLD_THR3, [(_h3b_cands(s, [trim2])[0], 9.0)])
    r = rg.regrade_record(acc, tight_tol)
    assert r["needs_rerun"] and r["band_check"]["status"] == "not in the record" and r["decision"] == "NEEDS_RERUN"
    assert "rerun" in rg.describe_change(acc, r) and any("rerun" in f for f in r["flags"])
    thr_ks = _h3b_world(THR, 37.0, 1000.0, df=0.01, ks=1.15)  # inside the band by delta f, off print
    acc = _h3b_decide(s, _h3b_cands(s, [thr_ks, trim2]), GOLD_THR3, [(_h3b_cands(s, [trim2])[0], 9.0)])
    r = rg.regrade_record(acc, tight_tol)
    assert r["decision"] == "NEEDS_RERUN" and r["band_check"]["off_print"] == [acc["best"]["id"]]


# ---------------------------------------------------------------------------------- the A5 follow-up


def test_the_calibration_reads_decides_primary_reading(monkeypatch):
    """avmin_calibrate.CHI2_NU_READING follows decide's primary reading (documented/ticket since A2), and the harness
    names each row's reading from its record."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_calibrate as C
    import avmin_harness as H

    from agentview.decide.pipeline import DEFAULT_SETTINGS

    assert C.CHI2_NU_READING == f"{DEFAULT_SETTINGS[0]}/ticket" == "documented/ticket"
    assert H.primary_reading({"primary": {"reading": "documented/ticket"}}) == "documented/ticket"
    assert H.primary_reading({}) == "wide/ticket"  # build 5's records


def test_the_tfit_rule_takes_the_documented_calibrations_rows(monkeypatch, tmp_path):
    """avmin_tfit_rule.py on a calibration of the documented build: rows whose outcome is MARGIN_DEPENDENT or
    BAND_DEPENDENT are read like any other (R1 reads chi2_nu alone) and counted by decision; --expect-reading refuses
    a calibration of another reading; a decision no AV-min run gives is refused."""
    t = _tfit(monkeypatch)
    nus = list(FRESH_NU)
    extra = {"cal/k13501": dict(decision="MARGIN_DEPENDENT", chi2_nu=nus[1]),
             "cal/k13502": dict(decision="BAND_DEPENDENT", chi2_nu=nus[2])}
    p = _cal_json(tmp_path / "c.json", nus, extra=extra, top=dict(chi2_nu_reading="documented/ticket"))
    r = t.run(p, "1.25,1.5,2,3", expect_reading="documented/ticket", **_expect(20))
    assert r["T_fit"] == 1.25 and r["chi2_nu_reading"] == "documented/ticket"
    assert r["decisions"] == {"ACCEPT": 18, "BAND_DEPENDENT": 1, "MARGIN_DEPENDENT": 1}
    with pytest.raises(ValueError, match="not the expected documented/ticket"):
        t.run(_cal_json(tmp_path / "w.json", nus, top=dict(chi2_nu_reading="wide/ticket")), "1.25,1.5,2,3",
              expect_reading="documented/ticket", **_expect(20))
    with pytest.raises(ValueError, match="not decisions"):
        t.run(_cal_json(tmp_path / "o.json", nus, extra={"cal/k13503": dict(decision="MAYBE", chi2_nu=1.0)}),
              "1.25,1.5,2,3", **_expect(20))
    with pytest.raises(SystemExit):
        t.main([p, "--grid", "1.25,1.5,2,3", "--expect-start", "13500", "--expect-n", "20", "--expect-reading",
                "wide/ticket"])


def test_a_band_refit_stays_inside_the_second_answer_band_and_off_the_record():
    """decide.band.refit_tight on a linear stand-in with a DOL frequency term (Y gains 3 df): a documented world at
    df 0.3 is refitted inside +-0.05 Hz from its own point; the refit is not a world of the search (search.fits is
    unchanged), its gap to its source is recorded, and it converges on the linear problem."""
    from types import SimpleNamespace

    from agentview.decide.band import refit_tight
    from agentview.fit.search import HFit, Search
    from agentview.model.faults import NONE
    from agentview.model.nuisance import Param
    from agentview.parse.ticket import VocabRow

    class DfWorld(_LinWorld):
        def nuisance(self):
            hw = 0.05 if self.setting == "tight" else 0.5
            return [Param("u_main", -2.0, 2.0, 0.0), Param("df", -hw, hw, 0.0)]

        def readings(self, res, p, mode):
            y = super().readings(res, p, mode)
            y["Y"] = y["Y"] + 3.0 * p["df"]
            return y

    worlds = {k: DfWorld(k) for k in ("documented", "tight")}
    for w in worlds.values():
        w.data = {"Y": w.a * 0.5 + 0.9, "Z": w.c * 0.5}
    ticket = SimpleNamespace(vocab={TRIM: VocabRow(TRIM, "", 4.0, 0.0, 15.0, "")}, allowed=[TRIM])
    s = Search(SimpleNamespace(world=worlds, ticket=ticket, speedups={}, seed_bytes=b"df", primary="documented",
                               uv={}), log=lambda m: None)
    src = s.fit(NONE, mode="full", start={"u_main": 0.5, "df": 0.3}, max_jac=8)
    assert src.setting == "documented" and abs(src.p["df"] - 0.3) < 1e-6 and src.chi2 < 1e-8
    n0 = list(s.fits)
    h, rec = refit_tight(s, src)
    assert s.fits == n0 and h.setting == "tight" and abs(h.p["df"]) <= 0.05 + 1e-12
    assert rec["gap"] > 0.0 and rec["converged"] and rec["source_df"] == src.p["df"]
    assert isinstance(h, HFit) and h.chi2 == rec["chi2"]
    assert rec["second_start"] is None and len(rec["rounds"]) == 1 and rec["kept"] == "its own point, round 1"


# ------------------------------------------------------------- A6 fixes (2026-10-17): the band check's defect D1-D3


def _scripted_band_fits(s, script):
    """Search.fit's stand-in for refit_tight: each call takes the next (chi2, stop, converged, projected) of
    ``script`` and returns a band world, left in search.fits as Search.fit leaves it. Its point carries the call's
    number ('call'); a projected one also the projected point Search._fit_done records (HFit.projected). Returns the
    calls' starts, Jacobians and settings."""
    calls = []

    def fit(hyp, mode="search", setting=None, start=None, max_jac=12, fault_bounds=None, sensor_bounds=None,
            nuisance_bounds=None, constraint="free", J0=None):
        chi2, stop, conv, proj = script[len(calls)]
        calls.append(dict(start=dict(start or {}), J0=J0, setting=setting, max_jac=max_jac, mode=mode))
        h = _h3b_world(TRIM, 9.0, chi2, df=0.05, setting="tight")
        h.stop, h.converged, h.J = stop, conv, np.full((2, 2), float(len(calls)))
        h.p = dict(h.p, call=len(calls))
        if proj:
            h.projected = dict(pumps=["P1"], point=dict(h.p, projected_by=len(calls)))
        s.fits.append(h)
        return h

    s.fit = fit
    return calls


def test_a6_the_band_refit_goes_on_after_a_2b_projection_and_after_an_unconverged_stop():
    """A6 fixes (D1; RESULTS-AVMIN-H3B-A6 sections 4.1, 4.3, 5 and 10): refit_tight ended on any stop but its budget,
    from one start. Stand-ins of the two failures, on scripted fits:
    * k13104: the first round's as-built left ISO 9906 2B, was projected and refitted inside the shrunk box, and
      stopped there ('no decrease at a fresh Jacobian') at 17,284. The next round now fits in the whole band box from
      the projected point, with a fresh Jacobian, and reaches the band world near 10,012.5 (AVMIN.md section 19's
      not-built row, built for the band refits). The old code kept 17,284;
    * k13088: one round stopped unconverged on 'no decrease at a fresh Jacobian' (8,294.6). A second start, the band
      box's centre with the world's fault parameters (F3's second start), now goes on in rounds (from the last
      round's point and Jacobian after a budget stop) and is kept where it fits lower.
    A budget stop goes on from its point and Jacobian until a round stalls; a stalled budget stop takes no second
    start. No fit stays in search.fits."""
    from agentview.decide.band import CENTRE_START, FROM_LAST, FROM_PROJECTION, OWN_START, refit_tight

    s = _h3b_search()
    src = _h3b_world(TRIM, 7.81, 10012.87, df=-0.4998, ks=1.2)
    s.fits.append(src)
    n0 = list(s.fits)
    calls = _scripted_band_fits(s, [(17284.3, "no decrease at a fresh Jacobian", False, True),
                                    (10012.5, "converged", True, False)])
    h, rec = refit_tight(s, src)
    assert s.fits == n0 and h.chi2 == 10012.5 == rec["chi2"] and rec["converged"] and rec["second_start"] is None
    assert calls[0]["start"] == src.p and calls[0]["J0"] is None and calls[0]["setting"] == "tight"
    assert calls[1]["start"] == dict(_h3b_world(TRIM, 9.0, 1.0, df=0.05, setting="tight").p, call=1, projected_by=1)
    assert calls[1]["J0"] is None  # a fresh Jacobian: the whole band box, not the shrunk one
    assert [(r["start"], r["came_from"], r["projected"]) for r in rec["rounds"]] == [
        (OWN_START, OWN_START, ["P1"]), (OWN_START, FROM_PROJECTION, None)]
    assert rec["kept"] == f"{OWN_START}, round 2" and rec["gap"] == 10012.5 - 10012.87

    calls = _scripted_band_fits(s, [(8294.64, "no decrease at a fresh Jacobian", False, False),
                                    (8292.0, "budget", False, False), (8291.2, "converged", True, False)])
    h, rec = refit_tight(s, src)
    assert s.fits == n0 and h.chi2 == 8291.2 and rec["kept"] == f"{CENTRE_START}, round 3"
    assert calls[1]["start"] == s.narrow_centre(src, "tight") == {"df": 0.0, "f:wrong_impeller_or_trim@P1": src.p[
        "f:wrong_impeller_or_trim@P1"]} and calls[1]["J0"] is None
    assert calls[2]["start"]["call"] == 2 and float(calls[2]["J0"][0, 0]) == 2.0  # from the last round's point and J
    assert [(r["start"], r["came_from"]) for r in rec["rounds"]] == [
        (OWN_START, OWN_START), (CENTRE_START, CENTRE_START), (CENTRE_START, FROM_LAST)]
    assert "no decrease at a fresh Jacobian" in rec["second_start"]["why"] and rec["second_start"]["converged"]
    assert rec["second_start"]["round"] == 3 and rec["second_start"]["last_stop"] == "converged"

    # review of the A6 fixes: the second start's record gives its lowest round's chi2, stop and converged together,
    # and how its last round ended apart (it had paired the lowest round's chi2 with the last round's stop)
    calls = _scripted_band_fits(s, [(8294.64, "no decrease at a fresh Jacobian", False, False),
                                    (8292.0, "budget", False, False),
                                    (8295.0, "no decrease at a fresh Jacobian", False, False)])
    h, rec = refit_tight(s, src)
    ss = rec["second_start"]
    assert h.chi2 == 8292.0 and rec["kept"] == f"{CENTRE_START}, round 2" and len(calls) == 3
    assert (ss["chi2"], ss["stop"], ss["converged"], ss["round"]) == (8292.0, "budget", False, 2)
    assert (ss["last_stop"], ss["last_converged"]) == ("no decrease at a fresh Jacobian", False)

    calls = _scripted_band_fits(s, [(8294.64, "no decrease at a fresh Jacobian", False, False),
                                    (8300.0, "converged", True, False)])
    h, rec = refit_tight(s, src)  # the second start fits worse: the first start's world is kept
    assert h.chi2 == 8294.64 and rec["kept"] == f"{OWN_START}, round 1" and len(calls) == 2

    calls = _scripted_band_fits(s, [(9000.0, "budget", False, False), (8999.99, "budget", False, False)])
    h, rec = refit_tight(s, src)  # a stall ends the start; a budget stop takes no second start
    assert len(calls) == 2 and rec["rounds"][1]["stalled"] and rec["second_start"] is None and h.chi2 == 8999.99
    assert s.fits == n0


def _band_stub(monkeypatch, tight, profile=None, expected=lambda b, t: []):
    """band check stand-ins: ``tight``(hf) -> (magnitude or {name: magnitude}, chi2, converged, stop) of its band
    refit; ``profile``: {name: dict(points=[(at, magnitude, chi2, converged, stop[, extra])], W=..., determinable=...,
    budget=...)} for the tight best's magnitude profile at the band (None: no interval); ``expected`` as
    _script_band's."""
    import agentview.decide.band as B
    import agentview.fit.interval as I

    _script_band(monkeypatch, lambda hf: (1.0, 0.0), expected)

    def fake_refit(search, hf, log=None):
        m, chi2, conv, stop = tight(hf)
        if hf.hyp.faults[0].name == TRIM and len(hf.hyp.faults) == 1:
            h = _h3b_world(TRIM, m, chi2, df=0.05, setting="tight")
        else:
            h = _h3b_pair(m[TRIM], m[THR], chi2, df=0.05, setting="tight") if len(hf.hyp.faults) == 2 else \
                _h3b_world(hf.hyp.faults[0].name, m, chi2, df=0.05, setting="tight")
        h.converged, h.stop = conv, stop
        return h, dict(id=hf.id, source_chi2=hf.chi2, chi2=chi2, gap=chi2 - hf.chi2, df=0.05, converged=conv,
                       stop=stop, rounds=[dict(round=1, chi2=chi2, stop=stop, converged=conv)])

    def stage(search, full, settings=(), **k):
        best = min(full["tight"], key=lambda c: c.chi2)
        mags, worlds = {}, dict(world=best.id, setting="tight", readings=["tight/ticket"], magnitudes={})
        for name, pr in (profile or {}).items():
            pts = [dict(c=0.0, chi2=best.hyd.chi2, at="best", mag=best.mags[name], resolved=False, free=True,
                        inside=True, dchi2=0.0)]
            # a point's optional sixth field: what hyd_interval records since the review of the A6 fixes (its
            # world's 'mags' and 'answer'); without it, a record made at cb6bfa8 or before
            pts += [dict(mag=m, stop=st, converged=cv, c=0.0, chi2=c2, at=at, inside=True, dchi2=0.0, **(more[0] if
                                                                                                          more else {}))
                    for at, m, c2, cv, st, *more in pr.get("points") or []]
            ent = dict(fault=name, world=best.id, setting="tight", value=best.mags[name], plausible=[0.0, 15.0],
                       best_chi2=best.hyd.chi2, lo=min(p["mag"] for p in pts), hi=max(p["mag"] for p in pts),
                       W=pr.get("W", 0.13), determinable=pr.get("determinable", True), kind="undecided",
                       lowered=best.hyd.chi2 - min(p["chi2"] for p in pts), points=pts)
            if pr.get("budget"):  # the decide's CPU budget ran out in this profile (hyd_interval's record)
                ent.update(lo=None, hi=None, W=None, determinable=None, kind="error", budget=True,
                           error="BudgetExceeded: CPU budget exceeded during magnitude intervals")
            worlds["magnitudes"][name] = ent
            mags[name] = {k: v for k, v in ent.items() if k != "points"}
        return dict(readings={"tight/ticket": dict(world=best.id, magnitudes=mags)},
                    worlds=[worlds] if profile else [])

    monkeypatch.setattr(B, "refit_tight", fake_refit)
    monkeypatch.setattr(I, "interval_stage", stage)


def _h3b_pair(m_trim, m_thr, chi2, df=0.0, ks=1.0, setting="documented"):
    """A two-fault stand-in world (a trim on P1 and a throttled valve), as _h3b_world's singles."""
    from agentview.fit.search import HFit
    from agentview.model.faults import FaultInst, Hyp

    a, b = FaultInst(TRIM, "P1"), FaultInst(THR)
    p = {"df": df, a.pname(): 1.0 - m_trim / 100.0, b.pname(): 1.0 - m_thr / 100.0}
    if setting == "documented":
        p["ks@P1"] = ks
    return HFit(hyp=Hyp((a, b)), mode="full", setting=setting, p=p, chi2=chi2, n=10000, k=12, converged=True,
                stop="converged", nsim=1, njac=1, cpu=0.0, mags={a.id: m_trim, b.id: m_thr})


def _gold_trim(v, tol):
    return dict(label="identified", faults=[TRIM], magnitudes={TRIM: dict(value=v, tol=tol)})


def test_a6_the_band_check_grades_the_lowest_band_world_of_the_class_it_found(monkeypatch):
    """A6 fixes (D1, D2): the band check never grades a tight best world that its own record shows is not the band's
    lowest world of that class. Stand-in of k13088 (RESULTS-AVMIN-H3B-A6 section 4.1): the documented best world, a
    trim at 4.381, is graded R2b against 6.442 +- 1. Its band refit stopped unconverged at 8,294.64 with the trim at
    4.377, and the check's own profile at the band then found the reference fit 2.99 lower, at trim 6.344, inside the
    tol. The check now grades that world: no R2 at the band, so the rejection does not survive (BAND_DEPENDENT, there
    ACCEPT), where the old code graded the tight best and kept the REJECT. The record says which world was graded,
    and the decision's flags carry the tight best's stop, the graded world and the tight intervals' flags (D2).
    * k13114's pattern: the lower world's magnitude lies outside the tol too; the rejection survives on it (R2b).
    * A pair whose lower world's record gives its trim only: when the trim grades correct and the throttle is
      graded, the check is incomplete (BAND_DEPENDENT, saying why); when the throttle is not determinable at the band
      (R2m), the rejection survives whatever its value (k13115's pattern).
    * An R3 at the band that rests on the tight best, when the check found a lower band world of its class: incomplete.
    A regrade at the record's own gold and T_fit gives every record back byte for byte."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    s = _h3b_search()
    doc = _h3b_world(TRIM, 4.381, 8260.28, df=0.5, ks=0.862)
    cands = _h3b_cands(s, [doc])
    refit = lambda hf: (4.377, 8294.64, False, "no decrease at a fresh Jacobian")  # noqa: E731
    prof = {TRIM: dict(points=[("best refit", 4.377, 8294.38, False, "budget"),
                               ("lo", 6.3436, 8291.6576, False, "no decrease at a fresh Jacobian"),
                               ("reference fit", 6.34366, 8291.6514, False, "budget")], W=0.131)}
    _band_stub(monkeypatch, refit, prof)
    gold = _gold_trim(6.442, 1.0)
    rec = _h3b_decide(s, cands, gold, [])
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"] and rec["decision"] == "BAND_DEPENDENT"
    bc = rec["band_check"]
    assert bc["status"] == bc["fits_status"] == "done" and bc["survives"] is False and bc["tight_outcome"] == "ACCEPT"
    gw = bc["graded"]
    assert gw["id"] == f"{doc.id}:{TRIM}:3" and gw["mags"] == {TRIM: 6.34366} and gw["unknown"] == []
    assert abs(gw["below"] - (8294.64 - 8291.6514)) < 1e-9 and gw["grade"]["correct"] and bc["incomplete"] == []
    assert bc["best"]["mags"] == {TRIM: 4.377}  # the tight table's best is still recorded as such
    assert "graded: " in rec["outcome_detail"] and "below the tight best" in rec["outcome_detail"]
    assert any("did not converge" in f and "no decrease at a fresh Jacobian" in f for f in rec["flags"])
    assert any("graded the lowest band world" in f for f in rec["flags"])
    assert any(f.startswith("at the second-answer band: ") and "below the best world's" in f for f in rec["flags"])
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []

    # k13114's pattern: the lower band world misses the tol too, so the rejection survives on it
    rec = _h3b_decide(s, cands, _gold_trim(8.2, 1.0), [])
    bc = rec["band_check"]
    assert rec["decision"] == "REJECT" and bc["survives"] is True and bc["graded"]["at"].startswith(f"{TRIM}'s")
    assert [r["rule"] for r in bc["tight_reasons"]] == ["R2b"] and "6.344" in bc["tight_reasons"][0]["detail"]
    assert "survives the second-answer band: there R2b; graded: " in rec["outcome_detail"]
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []

    # no lower world: the tight best is graded, as before
    _band_stub(monkeypatch, refit, {TRIM: dict(points=[("lo", 5.0, 8296.0, True, "converged")])})
    rec = _h3b_decide(s, cands, gold, [])
    assert rec["decision"] == "REJECT" and rec["band_check"]["graded"]["at"] == "the tight best"
    assert rec["band_check"]["graded"]["below"] == 0.0

    # a pair: the lower world's record gives its trim, not its throttle
    s.pair_rule = dict(fit_pairs=True)
    pair = _h3b_pair(4.381, 37.0, 8260.28, df=0.5, ks=0.862)
    pc = _h3b_cands(s, [pair])
    gp = dict(label="identified", faults=[TRIM, THR], magnitudes={TRIM: dict(value=6.442, tol=1.0),
                                                                    THR: dict(value=37.1, tol=5.0)})
    refit2 = lambda hf: ({TRIM: 4.377, THR: 37.0}, 8294.64, False, "no decrease at a fresh Jacobian")  # noqa: E731
    _band_stub(monkeypatch, refit2, dict(prof, **{THR: dict(points=[], W=0.05)}))
    rec = _h3b_decide(s, pc, gp, [])
    bc = rec["band_check"]
    assert rec["decision"] == "BAND_DEPENDENT" and bc["status"] == "incomplete" and bc["fits_status"] == "done"
    assert bc["survives"] is None and bc["graded"]["unknown"] == [THR] and "not in the record" in bc["incomplete"][0]
    assert "its band check is incomplete (" in rec["outcome_detail"]
    assert any(f.startswith("band check incomplete: ") for f in rec["flags"])
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []
    _band_stub(monkeypatch, refit2, dict(prof, **{THR: dict(points=[], W=0.3, determinable=False)}))
    rec = _h3b_decide(s, pc, gp, [])  # the throttle not determinable at the band: R2m, whatever its value
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["band_check"]["tight_reasons"]] == ["R2m"]
    s.pair_rule = dict(fit_pairs=False)

    # R3 at the band resting on the tight best, below which the check found a band world of its class
    best = _h3b_world(TRIM, 4.4, 1000.0, df=0.3)
    thr = _h3b_world(THR, 37.0, 1000.05, df=0.3)
    c3 = _h3b_cands(s, [best, thr])
    tight3 = lambda hf: (4.4, 1000.5, True, "converged") if hf.hyp.faults[0].name == TRIM else (  # noqa: E731
        37.0, 1000.6, True, "converged")
    _band_stub(monkeypatch, tight3, {TRIM: dict(points=[("reference fit", 4.5, 999.0, True, "converged")])},
               expected=lambda b, t: [(THR, 0.05)])
    rec = _h3b_decide(s, c3, _gold_trim(4.4, 1.0), [(c3[1], 0.05)])
    bc = rec["band_check"]
    assert [r["rule"] for r in rec["reasons"]] == ["R3"] and rec["decision"] == "BAND_DEPENDENT"
    assert bc["status"] == "incomplete" and "R3 at the band rests on the tight best" in bc["incomplete"][0]
    _band_stub(monkeypatch, tight3, {TRIM: dict(points=[("lo", 4.6, 1001.0, True, "converged")])},
               expected=lambda b, t: [(THR, 0.05)])
    rec = _h3b_decide(s, c3, _gold_trim(4.4, 1.0), [(c3[1], 0.05)])
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["band_check"]["tight_reasons"]] == ["R3"]


def test_a6_a_band_refit_above_t_fit_is_a_failed_refit_and_the_check_incomplete(monkeypatch):
    """A6 fixes (D1, D2): stand-in of k13104 (RESULTS-AVMIN-H3B-A6 section 4.3). The documented best world (chi2_nu
    1.002) is rejected (R2b here). Its band refit stopped unconverged at chi2 17,284 (chi2_nu 1.730 > T_fit 1.5), far
    above the band world near 10,011 that the check's own profile then found. A tight best world whose chi2_nu is
    above T_fit while the documented best world's is not is a failed refit: the check is incomplete, the outcome
    BAND_DEPENDENT, and outcome_detail and the flags say why (the old code graded the failed world). The verdict is
    read from the record (decide.pipeline.band_outcome), so the regrade gives the record back at its own T_fit, and
    at a T_fit above 1.730 regrades the check as complete: graded on the lowest band world it found, whose trim
    misses the tol, so the rejection survives."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    s = _h3b_search()
    doc = _h3b_world(TRIM, 7.81, 10012.87, df=-0.4998, ks=1.2)
    cands = _h3b_cands(s, [doc])
    _band_stub(monkeypatch, lambda hf: (9.159, 17284.33, False, "no decrease at a fresh Jacobian"),
               {TRIM: dict(points=[("best refit", 9.159, 10019.75, False, "budget"),
                                   ("lo", 11.909, 10010.81, True, "converged"),
                                   ("reference fit", 11.9087, 10010.767, False, "budget")], W=0.191)})
    gold = _gold_trim(10.21, 1.0)
    rec = _h3b_decide(s, cands, gold, [])
    bc = rec["band_check"]
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"] and rec["decision"] == "BAND_DEPENDENT"
    assert bc["status"] == "incomplete" and bc["fits_status"] == "done" and bc["survives"] is None
    assert bc["primary_chi2_nu"] == cands[0].nu and abs(bc["best"]["nu"] - 17284.33 / 9990) < 1e-12
    assert len(bc["incomplete"]) == 1 and "chi2_nu 1.730 > T_fit 1.5" in bc["incomplete"][0]
    assert "failed band refit" in rec["outcome_detail"] and "its band check is incomplete" in rec["outcome_detail"]
    assert any("band check incomplete: the tight best world" in f for f in rec["flags"])
    assert bc["graded"]["at"].startswith(f"{TRIM}'s profile point 3 (reference fit")
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []
    # review of the A6 fixes: a check recorded before them has no primary_chi2_nu; the regrade's reason then gives
    # the primary reading's chi2_nu (it printed '-')
    old = json.loads(json.dumps(rec))
    del old["band_check"]["primary_chi2_nu"]
    ob = rg.regrade_record(old, old["gold"])["band_check"]
    assert ob["status"] == "incomplete" and f"documented best world's is {cands[0].nu:.3f}" in ob["incomplete"][0]
    rg2 = rg.regrade_record(rec, rec["gold"], t_fit=2.0)  # R1 does not fire on the documented best (1.002) either
    assert rg2["decision"] == "REJECT" and rg2["band_check"]["status"] == "done" and rg2["band_check"]["survives"]
    assert "11.91" in rg2["band_check"]["tight_reasons"][0]["detail"]
    rec2 = _h3b_decide(s, cands, gold, [], t_fit=2.0)  # a decide at 2.0 gives what the regrade gives
    assert rec2["decision"] == "REJECT" and _no_cpu(rec2["band_check"]) == _no_cpu(rg2["band_check"])


def test_a6_review_a_profile_point_records_every_magnitude_and_the_answer_of_its_world(monkeypatch):
    """Review of the A6 fixes (point 1): a profile point's record gave its profiled magnitude only, so a lower band
    world found in one magnitude's profile left the others 'unknown'. hyd_interval now records each point's world's
    magnitudes and answer names (fit.classes.world_answer), as make_cands gives a candidate's: every fitted fault's
    magnitude, counted or not, and a low level read from the logged source level when it counts. Real Search, Problem
    and LM on the stand-in station."""
    import agentview.fit.classes as K
    import agentview.fit.interval as I
    from agentview.fit.classes import make_cands, world_answer
    from agentview.parse.ticket import VocabRow

    s, hf, fi = _profile_search(su=0.05)
    cand = make_cands(s, "wide", [hf], full=True)[0]
    assert world_answer(s, "wide", hf) == (list(cand.names), cand.mags) == ([BSS], {BSS: hf.mags[fi.id]})
    e = I.hyd_interval(s, cand, fi)
    pts = e["points"][1:]
    assert pts and all(p["answer"] == [BSS] and p["mags"] == {BSS: p["mag"]} for p in pts)
    assert all(p["rows"] == [] for p in pts)  # the stand-in world reads no rows (no binding_rows)
    # owner decision of 2026-10-17, (a): a point records the rows its world presses on (fit.censor.point_rows)
    s.ctx.world["wide"].binding_rows = lambda p: [dict(param="u_main", row="u_minor", side="hi", value=p["u_main"],
                                                       box=[0.5, 2.0], basis="G")]
    pts = I.hyd_interval(s, cand, fi)["points"][1:]
    assert pts and all(len(p["rows"]) == 1 and p["rows"][0]["basis"] == "G" and "box" not in p["rows"][0]
                       for p in pts)
    # final review of the H3b freeze (docs-tests F3): the rows are those of the point's own world, not the best
    # world's (u_main differs from point to point; the strainer's parameter is the point's own c)
    assert len({round(p["rows"][0]["value"], 6) for p in pts}) > 1
    s.ctx.world["wide"].binding_rows = lambda p: [dict(param=fi.pname(), row="x", side="hi", value=p[fi.pname()],
                                                       basis="G")]
    pts = I.hyd_interval(s, cand, fi)["points"][1:]
    assert all(p["rows"][0]["value"] == pytest.approx(p["c"], abs=1e-9) for p in pts)
    assert len({round(p["c"], 6) for p in pts}) > 1
    del s.ctx.world["wide"].binding_rows
    hf.mags = dict(hf.mags, **{fi.id: 0.2})  # below the strainer's minimum (0.3): in mags, not in the answer
    c2 = make_cands(s, "wide", [hf], full=True)[0]
    assert world_answer(s, "wide", hf) == (list(c2.names), c2.mags) == ([], {BSS: 0.2})
    s.ctx.ticket.vocab[LOW] = VocabRow(LOW, "", 0.5, 0.0, 5.0, "")
    s.ctx.ticket.allowed = [BSS, LOW]
    hf.mags = dict(hf.mags, **{fi.id: 1.5})
    for low, counts in ((0.7, True), (0.3, False)):  # a low level read from the logged level: named when it counts
        monkeypatch.setattr(K, "derived_low_level", lambda world, h, vocab, v=low: v)
        c3 = make_cands(s, "wide", [hf], full=True)[0]
        names, mags = world_answer(s, "wide", hf)
        assert (names, mags) == (list(c3.names), c3.mags) and (LOW in names) is counts and (LOW in mags) is counts


def test_a6_review_a_lower_band_world_is_graded_on_every_magnitude_its_point_records(monkeypatch):
    """Review of the A6 fixes (point 1; k13075's A6 record): the tight best, a pair, grades R2b on its second
    magnitude. Each magnitude's profile at the band has a best-refit point a little below it: the throttle's 0.0174
    below, the trim's 0.0175. With a record that gives a point's profiled magnitude only (cb6bfa8), the trim's point is
    the lowest band world, its trim grades correct and its throttle is 'unknown', so the check is incomplete: a move
    of 0.0001 turned the REJECT into BAND_DEPENDENT (k13075 has it 0.0003 below; the review moved it). A point now
    records every magnitude of its world: the throttle at the trim's point (30.5) still misses the tol, and the
    rejection survives on R2b. A lower point whose answer is not the tight best's is not a world of its class and is
    not taken. Each regrade at the record's own gold gives the record back."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    s = _h3b_search()
    s.pair_rule = dict(fit_pairs=True)
    pc = _h3b_cands(s, [_h3b_pair(6.4, 30.0, 8260.28, df=0.5, ks=0.862)])
    gp = dict(label="identified", faults=[TRIM, THR], magnitudes={TRIM: dict(value=6.442, tol=1.0),
                                                                    THR: dict(value=37.1, tol=5.0)})
    base = 8294.64
    refit = lambda hf: ({TRIM: 6.4, THR: 30.0}, base, False, "budget")  # noqa: E731
    ans = sorted([TRIM, THR])

    def prof(trim_pts=(), trim_extra=(), thr_extra=()):
        return {TRIM: dict(points=[("best refit", 6.4, base - 0.0175, False, "budget", *trim_extra), *trim_pts]),
                THR: dict(points=[("best refit", 30.0, base - 0.0174, False, "budget", *thr_extra)])}

    _band_stub(monkeypatch, refit, prof())  # a record made at cb6bfa8: the profiled magnitude only
    rec = _h3b_decide(s, pc, gp, [])
    bc = rec["band_check"]
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"] and rec["decision"] == "BAND_DEPENDENT"
    assert bc["status"] == "incomplete" and bc["graded"]["unknown"] == [THR] and bc["graded"]["mags"] == {TRIM: 6.4}
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []

    pts = (dict(mags={TRIM: 6.4, THR: 30.5}, answer=ans),)
    _band_stub(monkeypatch, refit, prof(trim_extra=pts, thr_extra=(dict(mags={TRIM: 6.41, THR: 30.0}, answer=ans),)))
    rec = _h3b_decide(s, pc, gp, [])
    bc = rec["band_check"]
    assert rec["decision"] == "REJECT" and bc["status"] == "done" and bc["survives"] is True
    gw = bc["graded"]
    assert gw["id"].endswith(f":{TRIM}:1") and gw["mags"] == {TRIM: 6.4, THR: 30.5} and gw["unknown"] == []
    assert [r["rule"] for r in bc["tight_reasons"]] == ["R2b"] and "30.5" in bc["tight_reasons"][0]["detail"]
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []

    # a point 1.0 below whose answer lacks the throttle (another class): not taken, though it would grade correct
    other = ("lo", 7.0, base - 1.0, True, "converged", dict(mags={TRIM: 7.0, THR: 39.0}, answer=[TRIM]))
    _band_stub(monkeypatch, refit, prof(trim_pts=(other,), trim_extra=pts,
                                        thr_extra=(dict(mags={TRIM: 6.41, THR: 30.0}, answer=ans),)))
    rec = _h3b_decide(s, pc, gp, [])
    assert rec["decision"] == "REJECT" and rec["band_check"]["graded"]["id"].endswith(f":{TRIM}:1")
    s.pair_rule = dict(fit_pairs=False)


def test_a6_review_a_cpu_budget_stop_in_the_band_profile_or_margin_leaves_the_check_incomplete(monkeypatch):
    """Review of the A6 fixes (point 2): the band check's profile and its expected delta chi2 catch the CPU budget's
    stop, so the check recorded its fits 'done' and graded the tight best with no lower band world searched for. The
    module's rule says a check the budget stops is incomplete: now a magnitude profile at the band that the budget cut
    makes the check incomplete (a k13088-like R2b no longer survives on it), and so does an expected delta chi2 at the
    band that the budget cut, when no R2 at the band rejects (the margin then decides). Where R2 at the band rejects,
    a cut margin changes nothing."""
    import agentview.decide.band as B

    s = _h3b_search()
    cands = _h3b_cands(s, [_h3b_world(TRIM, 4.381, 8260.28, df=0.5, ks=0.862)])
    gold = _gold_trim(6.442, 1.0)
    at = lambda m: (lambda hf: (m, 8294.64, True, "converged"))  # noqa: E731
    _band_stub(monkeypatch, at(4.377), {TRIM: dict(points=[], budget=True)})
    rec = _h3b_decide(s, cands, gold, [])
    bc = rec["band_check"]
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"] and rec["decision"] == "BAND_DEPENDENT"
    assert bc["status"] == "incomplete" and bc["fits_status"] == "done" and bc["survives"] is None
    assert len(bc["incomplete"]) == 1 and "stopped on the CPU budget" in bc["incomplete"][0]
    assert any(f.startswith("band check incomplete: the magnitude profile of") for f in rec["flags"])

    for m, decision, status in ((6.0, "BAND_DEPENDENT", "incomplete"), (4.377, "REJECT", "done")):
        _band_stub(monkeypatch, at(m), {TRIM: dict(points=[])})
        fe = B.expected_table
        monkeypatch.setattr(B, "expected_table", lambda *a, _fe=fe, **k: dict(_fe(*a, **k), budget=True))
        rec = _h3b_decide(s, cands, gold, [])
        bc = rec["band_check"]
        assert rec["decision"] == decision and bc["status"] == status and bc["fits_status"] == "done"
        assert ("the expected delta chi2 at the band stopped on the CPU budget" in " ".join(bc["incomplete"])) is (
            status == "incomplete")
    _band_stub(monkeypatch, at(6.0), {TRIM: dict(points=[])})  # no budget stop: the margin is read, there ACCEPT
    rec = _h3b_decide(s, cands, gold, [])
    assert rec["decision"] == "BAND_DEPENDENT" and rec["band_check"]["status"] == "done"
    assert rec["band_check"]["tight_outcome"] == "ACCEPT"


def test_a6_calibration_md_labels_a_censored_accept_and_shows_the_margin(monkeypatch, tmp_path):
    """A6 fixes (D4; RESULTS-AVMIN-H3B-A6 section 6): calibration.md showed a censored ACCEPT as 'ACCEPT' and the
    observed delta chi2 only, so A8's report would not report censored ACCEPTs apart. It now labels it 'ACCEPT
    (censored)', as summary.md does, and shows the margin's verdict, the expected delta chi2 and its kind beside the
    observed value (k13102: pipe scaling at observed 2.362, expected 2.618, converged, clear)."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_calibrate as C

    def row(k, decision, censored, rules, margin, dchi2):
        return dict(id=f"new/k{k}", decision=decision, censored=censored, reasons=[dict(rule=r) for r in rules],
                    chi2_nu=1.04, best_class=["no_fault"], primary_reading="documented/ticket", t_fit=1.5,
                    t_fit_source="default", cpu_s=600.0, margin=margin,
                    readings={"documented/ticket": dict(chi2_nu=1.04, dchi2=dchi2, competitor=["pipe_scaling"],
                                                        dchi2_kind="indeterminate (best stop: budget)")})

    rows = [row(13102, "ACCEPT", True, [], dict(verdict="clear", dchi2=2.618, kind="expected", reason="nearest",
                                                competitor=dict(cls=["pipe_scaling"], id="pipe"),
                                                competitor_kind="converged"), 2.362),
            row(13062, "ACCEPT", False, [], dict(verdict="clear", dchi2=None, kind="none", reason="nearest"), None),
            row(13088, "REJECT", False, ["R2b"], dict(verdict="clear", dchi2=None, kind="none"), None),
            # review of the A6 fixes: the margin's class is named when it is not the observed column's
            row(13083, "MARGIN_DEPENDENT", False, [], dict(verdict="margin-dependent", dchi2=0.5113, kind="expected",
                                                           reason="nearest", competitor=dict(cls=[THR, TRIM], id="x"),
                                                           competitor_kind="upper bound"), 4.24)]
    (tmp_path / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    C.report(str(tmp_path), [])
    md = (tmp_path / "calibration.md").read_text(encoding="utf-8")
    assert "margin: verdict, [class,] D (kind)" in md and "competitor, observed dchi2 (kind)" in md
    assert ("| new/k13102 | ACCEPT (censored) | [] | ['no_fault'] | 1.04 | ['pipe_scaling'], 2.362 (indeterminate "
            "(best stop: budget)) | clear, 2.618 (converged) | 600.0 |") in md  # D as the record gives it (review)
    assert "| new/k13062 | ACCEPT | [] |" in md and "| new/k13088 | REJECT | ['R2b'] |" in md
    assert f"| ['pipe_scaling'], 4.24 (indeterminate (best stop: budget)) | margin-dependent, {[THR, TRIM]}, 0.5113 " \
           "(upper bound) |" in md
    cal = json.loads((tmp_path / "calibration.json").read_text(encoding="utf-8"))
    assert cal["decisions"]["new/k13102"]["censored"] is True and cal["decisions"]["new/k13102"]["margin_kind"] == (
        "converged") and cal["decisions"]["new/k13102"]["margin_dchi2"] == 2.618


def test_a6_the_margin_record_keeps_its_target_worlds_stop(monkeypatch):
    """A6 fixes (D3; k13083, RESULTS-AVMIN-H3B-A6 section 4.4): build 5 flagged 'delta chi2 ... indeterminate (best
    stop: budget)'; the margin record on the expected delta chi2 dropped it. It now keeps the world its delta chi2 is
    measured from ('target': id, converged, stop) and flags a target that did not converge, beside a competitor."""
    from agentview.decide.pipeline import margin_verdict

    ent = dict(cls=[THR], id="thr", dchi2=0.511, dchi2_observed=4.24, kind="upper bound")
    prim = dict(best=dict(id="best", converged=False, stop="budget"))
    m = margin_verdict(dict(entries=[ent]), prim)
    assert m["target"] == dict(id="best", converged=False, stop="budget") and m["verdict"] == "margin-dependent"
    assert any("best stop: budget" in f for f in m["flags"])
    m = margin_verdict(dict(entries=[]), prim)  # no other class: nothing to flag
    assert m["target"]["stop"] == "budget" and not any("best stop" in f for f in m["flags"])
    m = margin_verdict(dict(entries=[ent]), prim, target=dict(id="tight", converged=True, stop="converged"))
    assert m["target"]["id"] == "tight" and not any("best stop" in f for f in m["flags"])
    s = _h3b_search()
    _script_band(monkeypatch, lambda hf: (1.0, 0.0), lambda b, t: [])
    thr = _h3b_world(THR, 37.0, 1000.0)
    thr.converged, thr.stop = False, "budget"
    trim = _h3b_world(TRIM, 10.0, 1004.0)
    cands = _h3b_cands(s, [thr, trim])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(cands[1], 4.0)])
    assert rec["decision"] == "ACCEPT" and rec["margin"]["target"] == dict(id=thr.id, converged=False, stop="budget")
    assert any("best stop: budget" in f for f in rec["flags"])


def test_decision_md_names_the_primary_reading_the_margin_and_the_band_check(monkeypatch, tmp_path):
    """decision.md (decide.report) of a documented decide: the reading decided on, the outcome's detail, the margin
    verdict, the band check's status, trigger and verdict, and the censor mark of an ACCEPT (in its title too)."""
    from agentview.decide.report import write_report

    s = _h3b_search()
    trim = _h3b_world(TRIM, 10.0, 1000.0, df=0.3)
    thr = _h3b_world(THR, 37.0, 1003.0, df=0.01)
    cands = _h3b_cands(s, [trim, thr])
    _script_band(monkeypatch, lambda hf: (1010.0, 0.05) if hf.hyp.faults[0].name == TRIM else (1003.2, 0.01),
                 lambda b, t: [(TRIM, 7.0)])
    rec = _h3b_decide(s, cands, GOLD_THR3, [(cands[1], 3.5)])
    write_report(rec, str(tmp_path))
    md = (tmp_path / "decision.md").read_text(encoding="utf-8")
    assert "# AV-min decision: BAND_DEPENDENT" in md and "primary reading: documented/ticket" in md
    assert "margin (OD2 (c)): clear" in md
    assert "band check (OD1 (b)): done (trigger df+slip); the rejection survives: False" in md
    assert "at the second-answer band: ACCEPT" in md and "| documented/ticket |" in md
    write_report(dict(rec, decision="ACCEPT", censored=True), str(tmp_path))
    md = (tmp_path / "decision.md").read_text(encoding="utf-8")
    assert md.startswith("# AV-min decision: ACCEPT (censored)")


def test_an_expected_refit_that_leaves_iso_2b_is_projected_and_refitted(monkeypatch):
    """fit.expected: a competitor's refit to the target that takes its as-built pump outside ISO 9906 2B is projected
    onto it and refitted inside the shrunk box, as every fit is (Search._fit_done); the entry counts the projection,
    and D is the constrained minimum. Stand-in: one as-built factor f (Y gains 5 (f - 1)); 'in 2B' means f <= 1.02;
    the target is met exactly at f = 1.05 (u 0.7, m 4), so D > 0 comes from 2B alone."""
    import agentview.fit.search as S
    from agentview.fit.expected import expected_one
    from agentview.model.nuisance import Param

    class PumpWorld(_LinWorld):
        cat_models, guar, p2 = {"P1": None}, {"P1": (0.0, 0.0, 0.0)}, {"P1": 0.0}

        def nuisance(self):
            return [Param("u_main", -2.0, 2.0, 0.0), Param("ab_f_q@P1", 0.9, 1.1, 1.0)]

        def pump_models(self, p):
            return {"P1": dict(p)}

        def readings(self, res, p, mode):
            y = super().readings(res, p, mode)
            y["Y"] = y["Y"] + 5.0 * (p["ab_f_q@P1"] - 1.0)
            return y

    monkeypatch.setattr(S, "iso_member", lambda model, *a: model["ab_f_q@P1"] <= 1.02 + 1e-12)
    s = _lin_search()
    w = PumpWorld("documented")
    s.ctx.world["documented"] = w
    monkeypatch.setattr(s, "_member_box", lambda w_, h, bad, nb: ({"ab_f_q@P1": (1.0, 1.02)},
                                                                  dict(h.p, **{"ab_f_q@P1": 1.02})))
    best, comp, fi = _lin_cands(s)
    best.hyd.p["ab_f_q@P1"] = 1.05
    comp.hyd.p["ab_f_q@P1"] = 1.0
    target = {"Y": w.a * 0.7 + w.bb * 4.0 + 5.0 * 0.05, "Z": w.c * 0.7 - 0.3}  # met exactly at f = 1.05, m = 4
    e = expected_one(s, best, comp, target)
    assert e.get("projected", 0) >= 1 and e["kind"] == "converged", json.dumps(e, default=str)
    from scipy.optimize import lsq_linear

    n = w.n
    A = np.zeros((2 * n, 4))
    A[:n, 0], A[:n, 1], A[:n, 3], A[n:, 0], A[n:, 2] = w.a, w.bb, 5.0, w.c, 1.0
    sw = np.concatenate([1.0 / w.s, 1.0 / w.s])
    yv = np.concatenate([target["Y"] + 5.0, target["Z"]])  # 5 (f - 1) = 5 f - 5
    sol = lsq_linear(A * sw[:, None], yv * sw, bounds=([-2.0, 4.0, -0.3, 1.0], [2.0, 15.0, 0.3, 1.02]),
                     method="bvls", tol=1e-14)
    want = float(np.sum((A @ sol.x * sw - yv * sw) ** 2))
    assert want > 1.0 and abs(e["dchi2"] - want) < 1e-4 * max(1.0, want) + 1e-6, (e["dchi2"], want)


# ------------------------------------------------------------------------------------------------------------------
# Review of the H3b build (2026-10-17, AVMIN.md section 17k): the world the expected delta chi2 rests on, the band
# check's refits inside the band, an unresolved upper bound, the censor mark's refit worlds, the UV boxes, the slip leaf
# in the stacked station solve, and the reports.


class _BandObs:
    def __init__(self, tag):
        self.tag, self.nseg, self.bias, self.hw, self.sensor_fault, self.kind = tag, 1, None, 0.0, None, "flow"


class _BandWorld:
    """A linear stand-in with a DOL frequency term (the reviewer's demo world): Y = a u - 0.05 m + 3 df (a trim of m %
    lowers Y; a supply offset raises it), Z = c u, on noise-free data from u = 0.7, df = 0. A counted trim (m >= 4)
    reproduces the data exactly only with df = 0.05 m / 3 >= 0.067, outside the second-answer band. The df box is
    the setting's: +-0.5 Hz (documented, wide), +-0.05 (tight), +-0.01 (narrow)."""

    archetype, stride, batch_capable, batch_jacobian, cat_models = "station", 1, False, False, {}
    HW = {"documented": 0.5, "wide": 0.5, "tight": 0.05, "narrow": 0.01}

    def __init__(self, setting, n=40):
        from types import SimpleNamespace

        x = np.linspace(0.0, 1.0, n)
        self.setting, self.n, self.N, self.b = setting, n, n, None
        self.a, self.c = 1.0 + x, 2.0 - x
        self.s = 0.2 + 0.1 * x
        self.t = np.arange(n) * 60.0
        self.log = SimpleNamespace(recal={})
        self.obs = [_BandObs("Y"), _BandObs("Z")]
        self.rows = {m: {"n": 2 * n, "sim": np.arange(n)} for m in ("search", "full")}
        self.data = {"Y": self.a * 0.7, "Z": self.c * 0.7}

    @property
    def obs_by(self):
        return {o.tag: o for o in self.obs}

    def nuisance(self):
        from agentview.model.nuisance import Param

        hw = self.HW[self.setting]
        return [Param("u_main", -2.0, 2.0, 0.0), Param("df", -hw, hw, 0.0)]

    def fault_params(self, fi, vocab):
        from agentview.model.nuisance import Param

        return [Param(fi.pname(), 0.85, 1.0, 1.0, "trim ratio", "fault")]

    def simulate_memo(self, p, hyp, mode):
        return None

    def readings(self, res, p, mode):
        x = next((v for k, v in p.items() if k.startswith("f:")), 1.0)
        return {"Y": self.a * p["u_main"] - 0.05 * 100.0 * (1.0 - x) + 3.0 * p["df"], "Z": self.c * p["u_main"]}

    def obs_data(self, mode, tag):
        return np.arange(self.n), self.data[tag], self.s, np.zeros(self.n, int)

    def penalty(self, p):
        return np.zeros(0)

    def aux(self, res, p):
        return {}

    def convert(self, p, hyp, aux):
        return {fi.id: 100.0 * (1.0 - p[fi.pname()]) for fi in hyp.physical}


def _band_search(settings=("documented", "tight")):
    from types import SimpleNamespace

    from agentview.fit.search import Search
    from agentview.parse.ticket import VocabRow

    ticket = SimpleNamespace(vocab={TRIM: VocabRow(TRIM, "", 4.0, 0.0, 15.0, "")}, allowed=[TRIM], pairs_allowed=False,
                             parsimony=False)
    ctx = SimpleNamespace(world={k: _BandWorld(k) for k in settings}, ticket=ticket, speedups={}, seed_bytes=b"band",
                          primary="documented", uv={}, counts={})
    s = Search(ctx, log=lambda m: None)
    s.pair_rule = dict(fit_pairs=False, reason="stand-in")
    return s


def _band_cands(s, m=4.0, df=0.04):
    """The no-fault best world (fitted: chi2 0) and a trim held on its counted side (m >= 4), evaluated at its own
    point (delta f inside the band) as a boundary refit would leave it."""
    from agentview.fit.classes import make_cands
    from agentview.model.faults import NONE, FaultInst, Hyp

    best = s.fit(NONE, mode="full", start={"u_main": 0.7, "df": 0.0}, max_jac=8)
    fi = FaultInst(TRIM, "P1")
    fb = {fi.pname(): (0.85, 0.96)}
    comp = s.evaluate_at(_band_fit(Hyp((fi,)), {"u_main": 0.7, "df": df, fi.pname(): 1.0 - m / 100.0}),
                         fault_bounds=fb, constraint=f"present:{TRIM}")
    cb = make_cands(s, "documented", [best], full=True)[0]
    cc = make_cands(s, "documented", [comp], full=True)[0]
    return cb, cc


def _band_fit(hyp, p, setting="documented"):  # a stand-in fit for Search.evaluate_at
    from types import SimpleNamespace

    return SimpleNamespace(hyp=hyp, setting=setting, mode="full", p=p)


def test_the_expected_delta_chi2_records_the_world_it_rests_on_and_refits_inside_the_band():
    """Review of the H3b build (B1): the world D rests on is recorded. A counted trim whose own point lies inside the
    second-answer band (delta f 0.04) reproduces the no-fault world's prediction exactly in the documented setting,
    at delta f 0.0667 (outside the band): D = 0, its refit_df outside +-0.05, while df records the class-best world's
    0.04. Refitted in the 'tight' setting (the band check's), the refit stays inside +-0.05 Hz, presses on the band's
    edge (a row recorded with its basis code) and cannot reach the prediction: D above power 0.10."""
    from agentview.fit.expected import expected_one, noise_free
    from agentview.fit.search import MARGIN
    from agentview.model.nuisance import setting_family
    from agentview.model.world import BaseWorld

    s = _band_search()
    for k, w in s.ctx.world.items():  # the rows a world presses on, with the documented setting's basis codes
        w.fam = setting_family(k)
        w.binding_rows = BaseWorld.binding_rows.__get__(w)
    best, comp = _band_cands(s)
    assert best.cls == ("no_fault",) and comp.cls == (TRIM,) and abs(comp.hyd.p["df"] - 0.04) < 1e-12
    assert 0.0 < comp.chi2 - best.chi2 < 14.0
    target = noise_free(s, best.hyd)[0]
    e = expected_one(s, best, comp, target)
    assert e["dchi2"] < 1e-6 and e["kind"] == "converged" and e["refit_source"] == "the refit"
    assert e["df"] == 0.04 and abs(e["refit_df"]) > 0.05 + 1e-6 and e["refit_setting"] == "documented"
    t = expected_one(s, best, comp, target, setting="tight")
    assert t["setting"] == "tight" and t["source_setting"] == "documented" and abs(t["refit_df"]) <= 0.05 + 1e-12
    assert t["dchi2"] > MARGIN["power_0.10"] and t["refit_setting"] == "tight"
    assert any(r["param"] == "df" and r["basis"] == "D+C" for r in t["refit_rows"])


def test_the_band_check_refits_the_competitor_inside_the_band(monkeypatch):
    """Review of the H3b build (B1, M1, test gap 10): the band check with the real refits and the real expected delta
    chi2 on the linear stand-in. In the documented setting the trim reproduces the no-fault world's prediction (D = 0:
    R3 at power 0.10), but only at delta f 0.0667: its class-best world lies inside the band (0.04), the world R3
    rests on outside it. The check runs (it reads the world R3 rests on), refits both class-best worlds inside
    +-0.05 Hz, and refits the competitor to the tight best's prediction inside the band too: D there is above power
    0.10, so the rejection does not survive. BAND_DEPENDENT, not the REJECT the class-best world's delta f alone would
    have given."""
    from agentview.decide.pipeline import _jsonable, primary_expected, rules
    from agentview.fit.censor import censor_record

    s = _band_search()
    best, comp = _band_cands(s)
    cands = [best, comp]
    full = {"documented": cands, "primary": "documented"}
    full["expected"] = primary_expected(s, full)
    (e,) = full["expected"]["entries"]
    assert e["dchi2"] < 1e-6 and abs(e["refit_df"]) > 0.05
    full["censor"] = censor_record(s, cands, exp=full["expected"])
    gold = dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={})
    rec = {"censor": _jsonable(full["censor"])}
    n_fits = len(s.fits)
    rules(rec, s, full, gold)
    rec = json.loads(json.dumps(_jsonable(rec)))
    assert [r["rule"] for r in rec["reasons"]] == ["R3"] and rec["margin"]["verdict"] == "R3"
    bc = rec["band_check"]
    assert bc["need"]["off_band"] == [comp.id] and [w["df"] for w in bc["behind"]][0] == best.hyd.p["df"]
    assert bc["status"] == "done" and len(bc["refits"]) == 2 and {r["setting"] for r in bc["table"]} == {"tight"}
    (te,) = bc["expected_dchi2"]["entries"]
    assert te["refit_setting"] == "tight" and abs(te["refit_df"]) <= 0.05 + 1e-12 and te["dchi2"] > 0.1319884
    assert bc["margin"]["verdict"] in ("margin-dependent", "clear") and bc["survives"] is False
    assert rec["decision"] == "BAND_DEPENDENT" and len(s.fits) == n_fits  # the band's fits are off the record


def test_an_unconverged_expected_refit_goes_on_while_its_value_decides_the_margin():
    """Review of the H3b build (B2): a refit that stops on its budget after EXP_ROUNDS rounds goes on, up to
    EXP_ROUNDS_MAX, while its D lies between power 0.10 and ln 10 (where an upper bound decides nothing), and stops
    at EXP_ROUNDS when its D lies above ln 10. One Jacobian a round here, so the rounds are short."""
    from agentview.fit.expected import EXP_RESOLVE, expected_one, noise_free

    s = _band_search()
    best, comp = _band_cands(s)
    target = noise_free(s, best.hyd)[0]
    e = expected_one(s, best, comp, target, setting="tight", max_jac=1, rounds=1, rounds_max=6)
    assert 0.1319884 < e["dchi2"] <= EXP_RESOLVE
    assert e["kind"] == "converged" or e["rounds"] == 6
    assert e["rounds"] > 1 and e["went_on"]
    s2 = _lin_search()
    b2, c2, _ = _lin_cands(s2)
    t2 = noise_free(s2, b2.hyd)[0]
    f = expected_one(s2, b2, c2, t2, max_jac=1, rounds=1, rounds_max=6)
    assert f["dchi2"] > EXP_RESOLVE and (f["rounds"] == 1 or f["kind"] == "converged") and not f["went_on"]


def test_the_uv_boxes_keep_a_fit_on_its_side_and_the_sleeve_rate_edges_carry_their_basis():
    """Review of the H3b build (m3, minor 5): a 'free' UV fit (its class holds uv_lamp_degraded when its magnitude is
    at least m_min) is refitted on the side its magnitude is on, inside the free fit's own box; and the UV block's
    sleeve-rate box is J at its lower end (the sleeve rate's own bound), G at its upper end (the window drift)."""
    from types import SimpleNamespace

    from agentview.fit.expected import _uv_box
    from agentview.model.nuisance import setting_family
    from agentview.model.uvblock import UVBlock

    class UB:
        def lamp_k_box(self, m_lo=0.0, m_hi=60.0):
            return (m_lo, m_hi)  # in magnitude units, for the test

    voc = SimpleNamespace(m_min=10.0, hi=40.0)
    assert _uv_box(UB(), voc, "free", dict(magnitude=12.0)) == (10.0, 60.0)
    assert _uv_box(UB(), voc, "free", dict(magnitude=3.0)) == (0.0, 10.0 - 1e-6)
    assert _uv_box(UB(), voc, "present") == (10.0, 40.0) and _uv_box(UB(), voc, "sub") == (0.0, 10.0 - 1e-6)
    ub = SimpleNamespace(rate_box=(0.0, 0.0533), s0_box=(0.0, 0.1), uvt_box=(-1.0, 1.0),
                         fam=setting_family("documented"))
    rows = UVBlock.binding_rows(ub, dict(x={"uv_rate": 0.0, "uv_sleeve0": 0.05, "b_uvt": 0.0}))
    assert [(r["row"], r["side"], r["basis"]) for r in rows] == [("sleeve", "lo", "J")]
    rows = UVBlock.binding_rows(ub, dict(x={"uv_rate": 0.0533, "uv_sleeve0": 0.05, "b_uvt": 0.0}))
    assert [(r["row"], r["side"], r["basis"]) for r in rows] == [("drift", "hi", "G")]


def test_a_documented_full_pass_and_rules_on_stand_ins(monkeypatch):
    """Review of the H3b build (test gap 10): full_pass and rules() with the documented setting primary on the linear
    stand-in, through the real search: the documented worlds decide; wide and narrow are refitted from them (their
    records name the source setting) and reported, graded or not; the expected delta chi2, the censor record and the
    band check are on the documented reading. A 'wide' hard-coded back into the full pass or the rules fails here."""
    from agentview.decide.pipeline import _jsonable, full_pass, primary_expected, rules
    from agentview.fit.censor import censor_record

    s = _band_search(("documented", "wide", "narrow", "tight"))
    best, comp = _band_cands(s)
    full = full_pass(s, [best, comp], 0.0, ("documented", "wide", "narrow"))
    assert full["primary"] == "documented" and set(full["refit_status"]) == {"wide", "narrow"}
    assert all(c.setting == "documented" for c in full["documented"])
    assert all(c.setting == "wide" for c in full["wide"]) and all(c.setting == "narrow" for c in full["narrow"])
    assert s.refit_records["wide"]["source_setting"] == "documented" and s.narrow["source_setting"] == "documented"
    full["expected"] = primary_expected(s, full)
    assert full["expected"]["setting"] == "documented"
    full["censor"] = censor_record(s, full["documented"], exp=full["expected"])
    gold = dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={})
    rec = {"censor": _jsonable(full["censor"])}
    rules(rec, s, full, gold)
    rec = json.loads(json.dumps(_jsonable(rec)))
    assert rec["primary"]["setting"] == "documented" and rec["primary"]["reading"] == "documented/ticket"
    assert {"documented/ticket", "wide/ticket", "narrow/ticket"} <= set(rec["readings"])
    assert rec["best"]["setting"] == "documented" and "margin" in rec["readings"]["documented/ticket"]
    assert "refit" in rec["readings"]["wide/ticket"] and "refit" in rec["readings"]["narrow/ticket"]
    assert rec["band_check"]["status"] in ("done", "not needed", "incomplete")
    assert rec["decision"] in ("ACCEPT", "REJECT", "MARGIN_DEPENDENT", "BAND_DEPENDENT")
    assert rec["unlogged_input_reading"]["profiled"] == ["DOL frequency (one constant offset within EN 50160's "
                                                          "+-0.5 Hz)"]


def test_the_station_batch_stacks_a_slip_factor_column_on_a_dev_station():
    """Review of the H3b build (major 2): a Jacobian of a documented station world perturbs a motor's slip factor,
    which moves that motor's full-load speed. The stacked solve now carries each motor's n_fl per element, so such
    a batch is stacked (it fell back to single calls), with every case the bits of its own call (dev ops-f3-004:
    three cases in search mode, no fit)."""
    from agentview.decide.context import Context
    from agentview.model.faults import NONE
    from agentview.parse.bundle import read_bundle

    ctx = Context(read_bundle(os.path.join(DEV, "ops-f3-004", "r1")), settings=("documented", "wide", "narrow"))
    d = ctx.world["documented"]
    p = {q.name: q.x0 for q in d.nuisance()}
    dol = next(u for u in d.running_units if d.units[u].drive is None)
    ks = [k for k in p if k.startswith("ks@")]
    ps = [dict(p), dict(p, **{f"ks@{dol}": 1.0 + 1e-4}), dict(p, **{k: 0.9 for k in ks})]
    before = dict(d.batch_count)
    out = d.simulate_many(ps, NONE, "search")
    assert d.batch_count["stacked"] - before["stacked"] == len(ps) and not d.batch_count.get("fallback")
    for q, r in zip(ps, out, strict=True):
        ya = d.readings(r, q, "search")
        yb = d.readings(d.simulate(q, NONE, "search"), q, "search")
        assert set(ya) == set(yb) and all(np.asarray(ya[k]).tobytes() == np.asarray(yb[k]).tobytes() for k in ya)


def test_the_reports_label_a_censored_accept_and_show_the_margin_and_the_band_check(monkeypatch, capsys):
    """Review of the H3b build (minor 5, major 3): summary.md and avmin_compare_runs label a censored ACCEPT
    'ACCEPT (censored)', the summary shows the margin (verdict, D, kind) and the band check, and compare_runs names
    where each reading came from (search, or a refit of the primary setting's worlds), listing a reading whose source
    changed between the two runs. Final review of the H3b freeze (tools F1-F3): compare_runs says which owner decision
    acts in the new run ((a): a world graded below the best world; (B): a continued world with a nonzero gap), counts
    the draws by it, lists go condition 2's draws (neither acts, the decision changed) and condition 3's changes with
    their continued and graded worlds, and gives the band checks' graded worlds and the budget's cuts (conditions 1 and
    5); a DIFFERENT line is not cut. A decide that stopped before its readings (an ERROR, an R4) is counted apart from
    the records made before (a) or (B), and condition 5 lists the ERROR next to the R4 (review of those fixes)."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_compare_runs as cr
    import avmin_harness as h

    row = dict(decision="ACCEPT", censored=True, margin=dict(verdict="margin-dependent", dchi2=3.0, kind="expected",
                                                             reason="upper bound", competitor_kind="upper bound"),
               band_check=dict(status="not run"))
    assert h.decision_label(row) == "ACCEPT (censored)" and h.decision_label(dict(decision="REJECT")) == "REJECT"
    assert h.margin_cell(row) == "margin-dependent, 3 (upper bound; unresolved)" and h.margin_cell({}) == "-"
    assert h.band_cell(dict(band_check=dict(status="done", survives=False, tight_outcome="ACCEPT"))) == (
        "done, survives False, there ACCEPT")
    b5 = dict(decision="ACCEPT", readings={"wide/ticket": {}, "narrow/ticket": {}})
    b6 = dict(decision="ACCEPT", censored=True, primary=dict(setting="documented", reading="documented/ticket"),
              readings={"documented/ticket": {}, "wide/ticket": {}, "narrow/ticket": {}})
    assert cr._sources(b5) == {"wide": "search", "narrow": "refit from wide"}
    assert cr._sources(b6) == {"documented": "search", "wide": "refit from documented",
                               "narrow": "refit from documented"}
    (line,) = cr.compare({"k1": b5}, {"k1": b6})
    assert line["decision"] == ("ACCEPT", "ACCEPT (censored)") and not line["decision_same"]
    assert line["source_changed"] == ["narrow", "wide"]
    # final review of the H3b freeze (tools F1-F3): which owner decision acts in the new run, for the A6b rerun's go
    # conditions 2 and 3, and the band checks and the budget's cuts (1 and 5). Records made before (a) and (B) (no
    # graded_world, no continued_fits) still compare, and nothing acts there.
    assert line["continued"] is None and not line["acts_a"] and not line["acts_B"] and line["budget_cut"] == ([], [])
    assert line["band_graded"] == (None, None) and line["band_incomplete"] == (None, None)
    old = dict(decision="REJECT", reasons=[dict(rule="R2b")], primary=b6["primary"], best=dict(id="w", chi2=100.0),
               band_check=dict(status="done"))

    def new(gap, below, decision, band, **more):
        gw = dict(at="the best world" if not below else "trim's profile point 1", below=below)
        cf = dict(worlds=[dict(id="v", gap=gap, ended="converged", converged=gap == 0.0, crossed=[])], not_reached=[],
                  skipped=None, allowance_ran_out=False, cpu_s=5.0)
        return dict(old, decision=decision, reasons=[] if decision == "ACCEPT" else old["reasons"], band_check=band,
                    readings={"documented/ticket": dict(graded_world=gw)}, continued_fits=cf, **more)

    cut = dict(worlds=[dict(world="w", setting="documented", magnitudes={TRIM: dict(budget=True, kind="error")})])
    news = {"k1": new(0.0, 0.0, "ACCEPT", dict(status="not run")),  # neither acts, and the decision changed
            "k2": new(-4.2, 0.0, "ACCEPT", dict(status="not run")),  # (B) only: a competitor's continued world
            "k3": new(-0.011, 0.74, "REJECT", dict(status="done", incomplete=[], graded=dict(
                id="w:trim:9", at="trim's profile point 9", below=2.9, converged=False, rows=[]))),
            "k4": new(0.0, 2.0, "REJECT", dict(status="incomplete", why="fits failed"), magnitude_interval=cut)}
    olds = {k: old for k in news}
    ln = {x["k"]: x for x in cr.compare(olds, news)}
    assert [(ln[k]["acts_a"], ln[k]["acts_B"], ln[k]["decision_same"]) for k in news] == [
        (False, False, False), (False, True, False), (True, True, True), (True, False, True)]
    assert {kk: v for kk, v in ln["k1"].items() if kk != "k"} != {kk: v for kk, v in ln["k2"].items() if kk != "k"}
    assert ln["k2"]["continued"] == [dict(id="v", gap=-4.2, ended="converged", converged=False, crossed=0)]
    assert ln["k2"]["small_gaps"] == 0 and ln["k3"]["small_gaps"] == 1 and ln["k1"]["continued_cpu"] == 5.0
    assert ln["k3"]["band_graded"][1] == dict(id="w:trim:9", at="trim's profile point 9", below=2.9, converged=False)
    assert ln["k4"]["band_incomplete"] == (None, ["fits failed"]) and ln["k3"]["band_incomplete"] == (None, [])
    assert ln["k4"]["budget_cut"] == ([], [f"w documented {TRIM}"]) and ln["k1"]["not_reached"] == []
    monkeypatch.setattr(cr, "_records", lambda prefix: {"old": olds, "new": news, "b5": {"k1": b5}, "b6": {"k1": b6}}[
        prefix])
    capsys.readouterr()
    assert cr.main(["b5", "b6"]) == 0  # old records: the summary says so
    assert ("without 'continued_fits' (made before (B), or wide primary): 1 of 1; without 'graded_world' (made before "
            "(a)): 1 of 1") in capsys.readouterr().out
    assert cr.main(["old", "new"]) == 0
    out = capsys.readouterr().out
    assert ("neither 1 (decision and rules kept: 0); (a) only 1 (decision and rules kept: 1); (B) only 1 (decision "
            "and rules kept: 0); both 1 (decision and rules kept: 1)") in out
    assert "a continued fit (B) in step 7, or a change before step 7, moves it): 4 of 4" in out
    assert ("go condition 2, draws where neither acts whose decision or reason rules changed: 1\n"
            "  k1: REJECT ['R2b'] -> ACCEPT [] (best world the same: True)\n") in out
    c3 = out.split("go condition 3, the other draws whose decision or reason rules changed: 1\n")[1].splitlines()[0]
    assert c3.startswith("  k2: REJECT ['R2b'] -> ACCEPT []; graded ") and '"gap": -4.2' in c3
    assert "of the gaps under 0.02 (the LM's tolerance): 1 (draws where (B) acts through such gaps only: ['k3'])" in out
    assert "band checks run in the new run: 2; grade a world: 1; report themselves incomplete: 1; neither: []" in out
    assert (f"cut on the CPU budget ('budget' true) on 1 draws of the new run, 0 of the old\n"
            f"  k4: ['w documented {TRIM}'] (old run: [])") in out
    diff = [json.loads(s[len("DIFFERENT: "):]) for s in out.splitlines() if s.startswith("DIFFERENT: ")]
    assert [d["k"] for d in diff] == ["k1", "k2"] and all(list(d) == list(cr.SHOW) for d in diff)
    assert diff[1]["graded"][1] == dict(at="the best world", below=0.0) and diff[1]["continued"][0]["gap"] == -4.2
    # review of the final review's fixes: a decide that stopped before its readings is counted apart from the records
    # made before (a) or (B), and condition 5's line lists an ERROR next to an R4 (an exception inside a continued fit
    # ends the decide as an ERROR before 'continued_fits' is written; an R4 keeps the stage's record)
    err = dict(decision="ERROR", reasons=[dict(rule="ERROR", detail="ValueError: x")], primary=b6["primary"],
               traceback='Traceback:\n  File "pipeline.py", line 560, in continue_fits\nValueError: x\n')
    r4 = dict(new(-2.0, 0.0, "REJECT", dict(status="not run")), reasons=[dict(rule="R4", detail="CPU budget")],
              readings={})
    stops = {"k1": err, "k2": r4}
    sl = {x["k"]: x for x in cr.compare({k: old for k in stops}, stops)}
    assert sl["k1"]["stopped"] == dict(decision="ERROR", rules=["ERROR"], error="ValueError: x", in_continue_fits=True)
    assert sl["k2"]["stopped"] == dict(decision="REJECT", rules=["R4"]) and sl["k2"]["acts_B"]
    assert ln["k1"]["stopped"] is None and ln["k4"]["stopped"] is None
    monkeypatch.setattr(cr, "_records", lambda prefix: {"old": {k: old for k in stops}, "stop": stops}[prefix])
    capsys.readouterr()
    assert cr.main(["old", "stop"]) == 0
    out = capsys.readouterr().out
    assert "without 'continued_fits'" not in out  # neither record was made before (a) or (B)
    assert ("new records whose decide stopped before its readings (OUT_OF_SCOPE, R0, R4 or ERROR: no 'graded_world', "
            "and 'continued_fits' only when the stage had finished; counted apart from those): 2 of 2: k1 ERROR "
            "['ERROR']; k2 REJECT ['R4']\n") in out
    assert ("  k1: REJECT ['R2b'] -> ERROR ['ERROR'] (best world the same: False); the decide stopped before its "
            "readings (condition 5)\n") in out
    assert ("go condition 5: R4 in the new run on ['k2']; ERROR in the new run on ['k1'] (traceback through "
            "continue_fits: ['k1']); magnitudes cut") in out
    assert "\n  k1: ERROR ValueError: x (traceback through continue_fits: True)\n" in out


def test_the_floor_reading_carries_a_needed_rerun(monkeypatch):
    """Review of the H3b build (minor 8 b): the harness's floor reading of a documented ACCEPT can need a band check
    the record does not hold (the floor's tol turns it into an R2b whose best world lies off the band): its decision
    is NEEDS_RERUN, needs_rerun is carried, and the ACCEPT is labelled accepted_under_grader_tol (the floor alone
    does not accept it)."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as h

    s = _h3b_search()
    thr_off = _h3b_world(THR, 37.0, 1000.0, df=0.2)
    trim2 = _h3b_world(TRIM, 10.0, 1010.0, df=0.3)
    _script_band(monkeypatch, lambda hf: (1.0, 0.0), lambda b, t: [])
    acc = _h3b_decide(s, _h3b_cands(s, [thr_off, trim2]), _gate_gold_tv(5.0, 0.01),
                      [(_h3b_cands(s, [trim2])[0], 9.0)])
    assert acc["decision"] == "ACCEPT"
    out = h.floor_reading(_gate_gold_tv(5.0, 0.01), acc)
    assert out["floor_reading"]["decision"] == "NEEDS_RERUN" and out["floor_reading"]["needs_rerun"] is True
    assert out["accepted_under_grader_tol"] is True


# ------------------------------------------- 2026-10-17: T_fit as a grading setting (OD8b), the refit readings optional

T_KEYS = ("decision", "reasons", "flags", "outcome_detail", "censored", "unlogged_input_reading", "band_check",
          "fit_check", "readings")
C_MID = 13500.0  # n 10000, k 10: chi2_nu 1.3514, between T_fit 1.25 and 1.5


def _bytes(rec, keys=T_KEYS):
    """A record's outcome fields as the bytes json writes them (key order kept)."""
    return {k: json.dumps(rec.get(k)) for k in keys}


def _tfit_band(monkeypatch):
    """The band check's stand-ins for _tfit_cases: at the band the trim loses 10 and the throttle 0.2."""
    return _script_band(monkeypatch, lambda hf: (C_MID + 10.0, 0.05) if hf.hyp.faults[0].name == TRIM else (
        hf.chi2 + 0.2, 0.01), lambda b, t: [(TRIM, 7.0)])


def _tfit_cases(s):
    """Documented stand-ins whose best world's chi2_nu (1.3514) lies between T_fit 1.25 and 1.5. At 1.5: an ACCEPT,
    a BAND_DEPENDENT (the trim, R2a, off the band; at the band the throttle fits best), a MARGIN_DEPENDENT and a
    REJECT whose best world lies inside the band at print (no check needed)."""
    acc = _h3b_cands(s, [_h3b_world(THR, 37.0, C_MID, df=0.01), _h3b_world(TRIM, 10.0, C_MID + 10.0, df=0.3)])
    bd = _h3b_cands(s, [_h3b_world(TRIM, 10.0, C_MID, df=0.3), _h3b_world(THR, 37.0, C_MID + 3.0, df=0.01)])
    md = _h3b_cands(s, [_h3b_world(THR, 37.0, C_MID), _h3b_world(TRIM, 10.0, C_MID + 0.05)])
    nn = _h3b_cands(s, [_h3b_world(TRIM, 10.0, C_MID, df=0.02), _h3b_world(THR, 37.0, C_MID + 3.0, df=0.01)])
    return {"ACCEPT": (acc, [(acc[1], 9.0)]), "BAND_DEPENDENT": (bd, [(bd[1], 3.5)]),
            "MARGIN_DEPENDENT": (md, [(md[1], 1.0)]), "REJECT": (nn, [(nn[1], 3.5)])}


def test_t_fit_is_a_grading_setting_the_regrade_reapplies_from_the_record(monkeypatch):
    """Owner decision OD8b: R1's T_fit is a setting applied when decisions are graded. decide records the statistic
    R1 reads (the primary reading's chi2_nu) and the T_fit it applied ('fit_check'). On stand-in decides graded at
    T_fit 1.5, the regrade at 1.25 (avmin_regrade.regrade_record, no refit) equals, byte for byte, a decide at 1.25:
    R1 fires, so no band check runs ('not run'), and the outcome, flags, fit check and readings follow. A regrade at a
    record's own T_fit is byte-identical to the record and to the regrade without a T_fit. Back up from 1.25 to 1.5,
    R1 goes: an ACCEPT or MARGIN_DEPENDENT is the decide's again; a rejection whose worlds lie inside the band needs no
    check (REJECT), and its band check is decide's but for cpu_s (review of the follow-up, m1); one whose check the
    record does not hold is NEEDS_RERUN, never a REJECT, and its 'why' names R1 at the record's T_fit."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    s = _h3b_search()
    calls = _tfit_band(monkeypatch)
    for want, (cands, exp) in _tfit_cases(s).items():
        del calls[:]
        r15 = _h3b_decide(s, cands, GOLD_THR3, exp)
        assert r15["decision"] == want, want
        fc = r15["fit_check"]
        assert (fc["T_fit"], fc["R1"], fc["statistic"], fc["reading"], fc["search_T_fit"]) == (
            1.5, False, "chi2_nu", "documented/ticket", 1.5)
        assert abs(fc["chi2_nu"] - C_MID / 9990.0) < 1e-12
        n15 = len(calls)
        r125 = _h3b_decide(s, cands, GOLD_THR3, exp, t_fit=1.25)
        assert len(calls) == n15  # R1 fires: the band check does not run
        assert r125["decision"] == "REJECT" and r125["reasons"][0]["rule"] == "R1", want
        assert r125["reasons"][0]["detail"].endswith("chi2_nu 1.351 > 1.25")
        assert r125["band_check"] == dict(status="not run", why="no R2 or R3 rejection without R1")
        assert (r125["fit_check"]["T_fit"], r125["fit_check"]["R1"]) == (1.25, True)
        down = rg.regrade_record(r15, r15["gold"], t_fit=1.25)
        assert _bytes(down) == _bytes(r125), want
        assert rg.differences(r125, down) == []
        for rec, t in ((r15, 1.5), (r125, 1.25)):  # the record's own T_fit: byte for byte
            own = rg.regrade_record(rec, rec["gold"], t_fit=t)
            assert _bytes(own) == _bytes(rec), (want, t)
            assert json.dumps(own) == json.dumps(rg.regrade_record(rec, rec["gold"]))
        up = rg.regrade_record(r125, r125["gold"], t_fit=1.5)
        if want in ("ACCEPT", "MARGIN_DEPENDENT"):
            assert _bytes(up) == _bytes(r15), want
        elif want == "REJECT":  # the best world inside the band at print: no check needed, the rejection stands
            keys = ("decision", "reasons", "flags", "outcome_detail", "censored", "unlogged_input_reading",
                    "fit_check", "readings")
            assert _bytes(up, keys) == _bytes(r15, keys)
            assert up["band_check"]["status"] == "not needed" and up["band_check"]["survives"] is True
            # review of the follow-up (m1): decide's own record of these worlds (band_unneeded), but for its cpu_s
            bc_up, bc_15 = dict(up["band_check"]), dict(r15["band_check"])
            assert bc_up.pop("cpu_s") == 0.0 and isinstance(bc_15.pop("cpu_s"), float)
            assert json.dumps(bc_up) == json.dumps(bc_15) and "rule" in bc_up and "why" not in bc_up
        else:  # the decide at 1.5 ran a check the record at 1.25 does not hold
            assert up["decision"] == "NEEDS_RERUN" and up["band_check"]["status"] == "not in the record"
            assert [r["rule"] for r in up["reasons"]] == ["R2a"] and up["needs_rerun"]
            assert "(R1 fired at the record's T_fit 1.25)" in up["band_check"]["why"]  # review of the follow-up, m1


def test_a_regrade_at_the_records_own_t_fit_keeps_its_band_check_byte_for_byte(monkeypatch):
    """The regrade keeps a recorded band check of status 'not needed' or 'slip-dependent' when the regraded rejection
    rests on the same worlds, so a regrade at the record's own gold and T_fit gives it byte for byte (before
    2026-10-17 it wrote a new one); a check the regraded reasons do not call for is decide's 'not run'."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    import agentview.decide.band as B

    s = _h3b_search()
    _script_band(monkeypatch, lambda hf: (1000.5, 0.05), lambda b, t: [(THR, 7.0)])
    thr = _h3b_world(THR, 37.0, 1003.0, df=0.01)
    cin = _h3b_cands(s, [_h3b_world(TRIM, 10.0, 1000.0, df=0.02, ks=0.85), thr])
    monkeypatch.setattr(B, "BAND_TRIGGER", "df")
    sd = _h3b_decide(s, cin, GOLD_THR3, [(cin[1], 3.5)])
    monkeypatch.setattr(B, "BAND_TRIGGER", "df+slip")
    assert sd["band_check"]["status"] == "slip-dependent" and sd["decision"] == "BAND_DEPENDENT"
    assert _bytes(rg.regrade_record(sd, sd["gold"])) == _bytes(sd)
    nn = _h3b_cands(s, [_h3b_world(TRIM, 10.0, 1000.0, df=0.02), thr])
    rec = _h3b_decide(s, nn, GOLD_THR3, [(nn[1], 3.5)])
    assert rec["band_check"]["status"] == "not needed" and "rule" in rec["band_check"]
    assert _bytes(rg.regrade_record(rec, rec["gold"])) == _bytes(rec)
    trim_gold = dict(GOLD_THR3, faults=[TRIM], magnitudes={TRIM: dict(value=10.0, tol=1.0)})
    acc = rg.regrade_record(rec, trim_gold)  # the trim is the gold: no rejection, so no check (decide's record)
    assert acc["decision"] == "ACCEPT"
    assert acc["band_check"] == dict(status="not run", why="no R2 or R3 rejection without R1")


def test_t_fit_in_build_5s_rules_and_the_regrade_of_a_wide_record(monkeypatch):
    """--setting both (build 5's rules, wide primary) applies R1 at the T_fit given too; the regrade of such a record
    keeps its recorded R1 without --t-fit and re-applies decide's own R1 with one, byte for byte as rules() gives it;
    at the record's own T_fit (1.5) it is the regrade without one."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    tv = "throttled_valve"
    cands = [_cand([tv], 1300.0, {tv: 37.0}), _cand(["pipe_scaling"], 1400.0, {"pipe_scaling": 9.0})]
    r15 = _rules_json(cands, _gold_tv(5.0))
    r125 = _rules_json(cands, _gold_tv(5.0), t_fit=1.25)
    assert "primary" not in r15 and r15["decision"] == "ACCEPT" and r15["fit_check"]["T_fit"] == 1.5
    assert [r["rule"] for r in r125["reasons"]] == ["R1"] and r125["reasons"][0]["detail"].endswith("1.313 > 1.25")
    down = rg.regrade_record(r15, r15["gold"], t_fit=1.25)
    assert rg.differences(r125, down) == [] and json.dumps(down["reasons"]) == json.dumps(r125["reasons"])
    assert json.dumps(down["fit_check"]) == json.dumps(r125["fit_check"])
    up = rg.regrade_record(r125, r125["gold"], t_fit=1.5)
    assert rg.differences(r15, up) == [] and up["decision"] == "ACCEPT"
    assert json.dumps(rg.regrade_record(r15, r15["gold"], t_fit=1.5)) == json.dumps(
        rg.regrade_record(r15, r15["gold"]))


def _b6m_records():
    import glob

    return sorted(glob.glob(os.path.join(RUNS, "b6m-fresh2-20261013-k*", "new__k*", "decision.json")))


@pytest.mark.skipif(len(_b6m_records()) != 20, reason="build 5's fresh-block records (b6m) are absent")
def test_r1_as_a_grading_setting_reproduces_build_5s_saved_records(monkeypatch):
    """On the 20 saved build-5 records of the fresh block (b6m-fresh2-20261013): decide's R1 (r1_reasons at the
    record's T_fit, 1.5) gives each recorded R1 reason byte for byte, and its fit check the recorded statistic; each
    record is reproduced by the regrade at its own T_fit, given or not; at T_fit 1.25 R1 fires exactly where chi2_nu
    exceeds 1.25."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    from agentview.decide.pipeline import fit_check_record, r1_reasons

    n = 0
    for p in _b6m_records():
        with open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
        prim = (rec.get("readings") or {}).get("wide/ticket")
        if prim is None:
            continue
        n += 1
        assert rec["fit_check"]["T_fit"] == 1.5 and rg.record_t_fit(rec) == 1.5
        r1 = [r for r in rec["reasons"] if r["rule"] == "R1"]
        assert json.dumps(r1_reasons(prim, 1.5)) == json.dumps(r1), p
        assert fit_check_record(prim, "wide/ticket", 1.5)["chi2_nu"] == rec["fit_check"]["chi2_nu"]
        for t in (None, 1.5):
            assert rg.differences(rec, rg.regrade_record(rec, rec["gold"], t_fit=t)) == [], (p, t)
        low = rg.regrade_record(rec, rec["gold"], t_fit=1.25)
        assert ("R1" in [r["rule"] for r in low["reasons"]]) == (rg._num(prim["chi2_nu"]) > 1.25), p
    assert n > 0


def test_decide_records_its_t_fit_and_the_tools_pass_it(monkeypatch, tmp_path, capsys):
    """decide --t-fit T (OD8b) is recorded ('t_fit': applied, default, source; the search's own T_FIT beside it);
    the default is the search's constant; a T_fit that is not positive is refused. The harness and the calibration
    tool pass --t-fit and --refit-readings to decide, and their rows and calibration.json carry the T_fit applied and
    the readings refitted. avmin_regrade.py --t-fit regrades every record at T and names it; at a record's own T_fit
    its lines are byte for byte the lines without the option."""
    from agentview.__main__ import main
    from agentview.decide.pipeline import T_FIT_RULE

    b = os.path.join(DEV, "ops-f3-004", "r1")
    inf = float("inf")
    for i, (args, t, src) in enumerate((([], 1.5, "default"), (["--t-fit", "1.25"], 1.25, "setting"),
                                        (["--t-fit", "inf"], inf, "setting"))):
        out = tmp_path / f"o{i}"
        assert main(["decide", b, "--gold", str(tmp_path / "gold.json"), "--scope", "F1/x", "--out", str(out)]
                    + args) == 0
        rec = json.load(open(out / "decision.json", encoding="utf-8"))
        assert rec["t_fit"]["applied"] == ("inf" if t == inf else t)
        assert (rec["t_fit"]["default"], rec["t_fit"]["search_T_fit"], rec["t_fit"]["source"]) == (1.5, 1.5, src)
        assert rec["t_fit"]["rule"] == T_FIT_RULE and "no refit" in T_FIT_RULE
    for bad in ("0", "-1", "nan"):
        with pytest.raises(SystemExit):
            main(["decide", b, "--gold", "g.json", "--scope", "F1/x", "--out", str(tmp_path / "bad"), "--t-fit", bad])
    capsys.readouterr()
    # the harness and the calibration tool pass both options through
    c, h = _calibrate(monkeypatch, tmp_path)
    a = h.build_parser().parse_args(["run", "--name", "x", "--refit-readings", "on", "--t-fit", "1.25"])
    assert h.decide_extra(a) == ["--refit-readings", "on", "--t-fit", "1.25"]
    _fresh_drawn(tmp_path, 13003)
    gold = dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={})
    scope = dict(generator="G-ind", stratum="single", archetype="station", cell="F3/G-ind", in_scope=True)
    decision = dict(decision="ACCEPT", reasons=[], cost=dict(cpu_s=1.0), fit_check=dict(T_fit=1.25, R1=False),
                    t_fit=dict(applied=1.25, source="setting"),
                    readings_run=dict(primary="documented", requested=["wide", "narrow"], refitted=["wide", "narrow"],
                                      not_run=[]))
    seen = []

    def run(item, out, extra=()):
        seen.append(list(extra))
        return json.loads(json.dumps(decision)), 2.0, "cmd", 0

    monkeypatch.setattr(c, "draw_new", lambda k, out_dir: (os.path.join(out_dir, f"k{k}.pkl"), None))
    monkeypatch.setattr(h, "render_pickle", lambda pkl, k, bdir, check_determinism=False: dict(gold=gold, scope=scope))
    monkeypatch.setattr(h, "run_avmin", run)
    monkeypatch.setattr(c, "sigma_gen", lambda pkl: {})
    c.main(["--name", "t-tf", "--sources", "new:13003-13003", "--t-fit", "1.25", "--refit-readings", "on"])
    assert seen == [["--refit-readings", "on", "--t-fit", "1.25"]]
    row = json.loads((tmp_path / "runs" / "t-tf" / "results.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["t_fit"] == 1.25 and row["readings_run"]["refitted"] == ["wide", "narrow"]
    assert row["t_fit_source"] == "setting"  # review of the follow-up (m5): summary.md names a default T_fit
    cal = json.loads((tmp_path / "runs" / "t-tf" / "calibration.json").read_text(encoding="utf-8"))
    assert cal["t_fit_applied"] == ["1.25"] and cal["decisions"]["new/k13003"]["t_fit"] == 1.25
    assert cal["decisions"]["new/k13003"]["refitted_readings"] == ["wide", "narrow"]
    cmd = (tmp_path / "runs" / "t-tf" / "calibration.md").read_text(encoding="utf-8")
    assert "R1 at T_fit (OD8b): 1.25 (--t-fit)." in cmd and "avmin_regrade.py --t-fit T" in cmd
    capsys.readouterr()
    # the regrade tool's --t-fit on two documented records (chi2_nu 1.351), graded at 1.5
    import avmin_regrade as rg

    s = _h3b_search()
    _tfit_band(monkeypatch)
    cases = _tfit_cases(s)
    for k, want in ((13998, "ACCEPT"), (13999, "MARGIN_DEPENDENT")):
        cands, exp = cases[want]
        rec = dict(_h3b_decide(s, cands, GOLD_THR3, exp), bundle_sha256={}, agentview_hash="a" * 64)
        d = tmp_path / "runs" / f"tf-k{k}" / f"new__k{k}"
        d.mkdir(parents=True)
        (d / "decision.json").write_text(json.dumps(rec), encoding="utf-8")
        (d.parent / "results.jsonl").write_text(json.dumps(dict(id=f"new/k{k}", k=k)) + "\n", encoding="utf-8")
    runs = str(tmp_path / "runs" / "tf-k*")
    texts = {}
    for name, extra in (("none", []), ("own", ["--t-fit", "1.5"]), ("low", ["--t-fit", "1.25"])):
        rg.main(["--name", f"tf-{name}", "--runs", runs, "--no-gate-lookup"] + extra)
        texts[name] = (tmp_path / "regrade" / f"tf-{name}" / "regrade.jsonl").read_text(encoding="utf-8")
    assert texts["own"] == texts["none"]
    lines = [json.loads(x) for x in texts["low"].splitlines()]
    assert all(ln["reproduces"] and ln["t_fit"] == dict(record=1.5, applied=1.25) for ln in lines)
    assert [(ln["record"]["decision"], ln["regraded"]["decision"]) for ln in lines] == [
        ("ACCEPT", "REJECT"), ("MARGIN_DEPENDENT", "REJECT")]
    assert all(ln["regraded"]["R1"] is True and ln["changed"] for ln in lines)
    md = (tmp_path / "regrade" / "tf-low" / "summary.md").read_text(encoding="utf-8")
    assert "R1 at T_fit 1.25" in md
    with pytest.raises(SystemExit):
        rg.main(["--name", "tf-bad", "--runs", runs, "--t-fit", "0"])


def test_the_default_decide_runs_no_wide_or_narrow_refit_and_the_option_restores_them(monkeypatch, tmp_path):
    """2026-10-17: decide's default runs the documented readings alone. Its full pass makes no wide or narrow refit
    (Search.narrow_pass is not called), its record holds no wide or narrow reading, and its Context builds no wide or
    narrow world. --refit-readings on (REFIT_SETTINGS, a stage-2 sensitivity run) restores both refit passes and
    readings. The record says which readings ran ('readings_run'); --setting both is build 5's run (wide primary,
    narrow refitted), and --refit-readings on goes with --setting documented only."""
    from agentview.__main__ import main
    from agentview.decide.context import Context
    from agentview.decide.pipeline import (
        DEFAULT_SETTINGS,
        REFIT_SETTINGS,
        _jsonable,
        full_pass,
        primary_expected,
        rules,
    )
    from agentview.fit.censor import censor_record
    from agentview.fit.search import Search
    from agentview.parse.bundle import read_bundle

    assert DEFAULT_SETTINGS == ("documented",) and REFIT_SETTINGS == ("documented", "wide", "narrow")
    calls = []
    real = Search.narrow_pass

    def spy(self, worlds, setting="narrow"):
        calls.append(setting)
        return real(self, worlds, setting)

    monkeypatch.setattr(Search, "narrow_pass", spy)
    gold = dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={})
    for settings, worlds in ((DEFAULT_SETTINGS, ("documented", "tight")),
                             (REFIT_SETTINGS, ("documented", "wide", "narrow", "tight"))):
        del calls[:]
        s = _band_search(worlds)
        best, comp = _band_cands(s)
        full = full_pass(s, [best, comp], 0.0, settings)
        refits = list(calls)
        full["expected"] = primary_expected(s, full)
        full["censor"] = censor_record(s, full["documented"], exp=full["expected"])
        rec = {"censor": _jsonable(full["censor"])}
        rules(rec, s, full, gold)
        rec = json.loads(json.dumps(_jsonable(rec)))
        if settings == DEFAULT_SETTINGS:
            assert refits == [] and full["refit_status"] == {} and not {"wide", "narrow"} & set(full)
            assert s.narrow is None and s.refit_records == {}
            assert rec["readings"] and all(k.startswith("documented/") for k in rec["readings"])
            assert not any("reading not graded" in f for f in rec["flags"])
        else:
            assert refits == ["wide", "narrow"] and set(full["refit_status"]) == {"wide", "narrow"}
            assert {"wide/ticket", "narrow/ticket"} <= set(rec["readings"])
        assert rec["primary"]["reading"] == "documented/ticket"
    b = os.path.join(DEV, "ops-f3-004", "r1")
    ctx = Context(read_bundle(b), settings=DEFAULT_SETTINGS)
    assert set(ctx.world) == {"documented", "tight"}
    for i, (args, settings, requested, not_run) in enumerate((
            ([], ["documented"], [], ["wide", "narrow"]),
            (["--refit-readings", "on"], ["documented", "wide", "narrow"], ["wide", "narrow"], []),
            (["--setting", "both"], ["wide", "narrow"], ["narrow"], ["documented"]),
            (["--setting", "wide"], ["wide"], [], ["documented", "narrow"]))):
        o = tmp_path / f"o{i}"
        assert main(["decide", b, "--gold", str(tmp_path / "gold.json"), "--scope", "F1/x", "--out", str(o)]
                    + args) == 0
        rec = json.load(open(o / "decision.json", encoding="utf-8"))
        rr = rec["readings_run"]
        assert rec["settings"] == settings and (rr["primary"], rr["requested"], rr["not_run"]) == (
            settings[0], requested, not_run), args
        # review of the follow-up (m4): OUT_OF_SCOPE at step 0, so no refit pass finished, and 'stopped' says so
        assert rr["refitted"] == [] and ("stopped" in rr) == bool(requested), args
        if requested:
            assert rr["stopped"]["decision"] == "OUT_OF_SCOPE" and rr["stopped"]["not_finished"] == requested
            assert rr["stopped"]["partial"] == [] and rr["stopped"]["rules"] == ["SCOPE"]
        if settings[0] == "documented":
            assert "--refit-readings on" in rr["option"] and ("default" in rr["option"]) == (not requested)
    with pytest.raises(SystemExit):
        main(["decide", b, "--gold", "g.json", "--scope", "F1/x", "--out", str(tmp_path / "x"), "--setting", "both",
              "--refit-readings", "on"])


def test_setting_both_still_runs_build_5s_narrow_refits_and_rules():
    """--setting both (wide primary, ('wide', 'narrow')) is build 5's run: the full pass refits narrow from the wide
    worlds (build 4's F3, Search.narrow_pass) and rules() applies build 5's rules (rules_wide: no 'primary', no
    margin or band check, R1 at the search's T_fit 1.5)."""
    s = _f3_search({TV3: dict(wide=10000.0, m=40.0, clip=[(10001.0, 40.0, "converged")]),
                    BSS3: dict(wide=10003.0, m=1.0, clip=[(10004.0, 1.0, "converged")])})
    rec, full = _f3_decide(s)
    assert [c["id"] for c in s.calls] == [TV3, BSS3] and s.narrow is not None
    assert set(full["refit_status"]) == {"narrow"} and "wide" in full and "documented" not in full
    assert "primary" not in rec and "band_check" not in rec and "margin" not in rec
    assert rec["decision"] == "ACCEPT" and rec["fit_check"]["T_fit"] == 1.5 and rec["fit_check"]["R1"] is False
    assert rec["readings"]["narrow/ticket"]["graded"] is True


# ------------------------------------------------------------ 2026-10-17: review of the follow-up (M1, m2, m4, m5)


def test_the_regrade_lines_floor_reading_follows_t_fit(monkeypatch, tmp_path):
    """Review of the follow-up (M1): on a line with a gate tol, avmin_regrade.py --t-fit grades the floor reading at
    the T_fit it applies (avmin_harness.floor_reading(gold, rec, t_fit)), so the line's floor_reading and
    accepted_under_grader_tol are those the harness gives a decide at that T_fit. A documented stand-in (chi2_nu
    1.351; the gate's tol 5, its floor 0.01): at 1.5 an ACCEPT whose floor reading is an R2b off the band
    (NEEDS_RERUN, labelled); at 1.25 R1 rejects under either tol. Both ways; at the record's own T_fit the line is the
    one without --t-fit."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as h
    import avmin_regrade as rg

    s = _h3b_search()
    thr_off = _h3b_world(THR, 37.0, C_MID, df=0.2)
    trim2 = _h3b_world(TRIM, 10.0, C_MID + 10.0, df=0.3)
    _script_band(monkeypatch, lambda hf: (1.0, 0.0), lambda b, t: [])
    gold = _gate_gold_tv(5.0, 0.01)
    exp = [(_h3b_cands(s, [trim2])[0], 9.0)]
    recs = {t: _h3b_decide(s, _h3b_cands(s, [thr_off, trim2]), gold, exp, t_fit=t) for t in (1.5, 1.25)}
    assert recs[1.5]["decision"] == "ACCEPT" and recs[1.25]["decision"] == "REJECT"
    harness = {t: h.floor_reading(gold, r) for t, r in recs.items()}  # a decide at t, read by the harness
    assert harness[1.5]["floor_reading"]["decision"] == "NEEDS_RERUN" and harness[1.5]["accepted_under_grader_tol"]
    assert [x["rule"] for x in harness[1.25]["floor_reading"]["reasons"]] == ["R1", "R2b"]
    assert harness[1.25]["floor_reading"]["needs_rerun"] is False
    assert harness[1.25]["accepted_under_grader_tol"] is False

    def line(t_rec, t_fit):
        p = tmp_path / f"r{t_rec}" / "decision.json"
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(dict(recs[t_rec], bundle_sha256={})), encoding="utf-8")
        return rg.regrade_line(str(p), "new/k13998", 13998, "x", {}, [], False, t_fit)

    for t_rec, t_new in ((1.5, 1.25), (1.25, 1.5)):
        ln = line(t_rec, t_new)
        assert ln["reproduces"] and ln["tol"]["source"] == "gate", (t_rec, t_new)
        assert ln["regraded"]["decision"] == recs[t_new]["decision"], (t_rec, t_new)
        assert json.dumps(ln["floor_reading"]) == json.dumps(harness[t_new]["floor_reading"]), (t_rec, t_new)
        assert ln["accepted_under_grader_tol"] == harness[t_new]["accepted_under_grader_tol"], (t_rec, t_new)
        own = line(t_rec, None)
        assert json.dumps(line(t_rec, t_rec)) == json.dumps(own)  # the record's own T_fit: the line unchanged
        assert json.dumps(own["floor_reading"]) == json.dumps(harness[t_rec]["floor_reading"])


def _stub_decide(monkeypatch, seen, full_pass=None):
    """decide's stages after the parse stubbed (no fit): the Context, the Search, the class stage, the full pass (its
    refit passes all finish unless ``full_pass`` is given), the expected delta chi2, the intervals, the censor mark
    and the leak check. rules() appends the T_fit it is given to ``seen`` and accepts."""
    from types import SimpleNamespace

    import agentview.decide.context as C
    import agentview.decide.pipeline as P
    import agentview.fit.censor as CE
    import agentview.model.leakcheck as LK

    class Ctx:
        def __init__(self, b, settings=(), speedups=None):
            self.world = {x: SimpleNamespace() for x in settings}
            self.primary, self.counts, self.noise, self.assumptions = settings[0], {}, {}, []

    class Srch:
        def __init__(self, ctx, log=None, budget_s=0.0, pairs_all=False):
            self.ctx, self.primary, self.pair_rule = ctx, ctx.primary, dict(fit_pairs=False, reason="stub")
            self.stage_cpu, self.refit_records, self.dropped, self.screened, self.sensor_screen = {}, {}, [], [], {}
            self.short_round = self.pair_screen = self.passing = self.narrow = self.uv = None

        def run(self):
            pass

    def rules(rec, search, full, gold, t_fit=None):
        seen.append(t_fit)
        rec["decision"], rec["reasons"] = "ACCEPT", []

    def fp(search, cands, S, settings):
        return {settings[0]: [], "primary": settings[0], "refit_status": {x: {} for x in settings[1:]}}

    monkeypatch.setattr(C, "Context", Ctx)
    for name, f in (("Search", Srch), ("class_stage", lambda search: ([], 0.0)), ("full_pass", full_pass or fp),
                    ("primary_expected", lambda search, full: {}), ("interval_stage", lambda search, full, **k: {}),
                    ("hyp_table", lambda search: []), ("cost_table", lambda search: {}), ("rules", rules)):
        monkeypatch.setattr(P, name, f)
    monkeypatch.setattr(CE, "censor_record",
                        lambda search, cands, exp=None, graded=None: dict(binding=[], censors=False))
    monkeypatch.setattr(LK, "leakcheck", lambda bundle_dir, b: {})


def test_decide_passes_its_t_fit_to_the_rules_and_records_the_refit_passes_that_finished(monkeypatch, tmp_path):
    """Review of the follow-up (m2, m4), with decide's stages after the parse of dev ops-f3-004 stubbed: the T_fit given
    to decide() and to `agentview decide --t-fit` reaches rules() (the search's T_FIT when none is given).
    readings_run lists the refit passes asked for ('requested') and those that finished ('refitted', set after the
    full pass). When the CPU budget runs out inside the wide refits (R4), none finished, and 'stopped' says so, with
    the wide pass begun ('partial'); rules() is not reached."""
    from agentview.__main__ import main
    from agentview.decide.pipeline import REFIT_SETTINGS, decide
    from agentview.errors import BudgetExceeded

    b = os.path.join(DEV, "ops-f3-004", "r1")
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(dict(label="no_fault", faults=[])), encoding="utf-8")
    seen = []
    _stub_decide(monkeypatch, seen)
    inf = float("inf")
    for i, t in enumerate((None, 1.25, inf)):
        rec = decide(b, str(gold), "F3/G-ind", str(tmp_path / f"d{i}"), t_fit=t)
        assert rec["decision"] == "ACCEPT" and rec["gold_read_at"] == 8 and "stopped" not in rec["readings_run"]
    assert seen == [1.5, 1.25, inf]
    del seen[:]
    for i, (args, requested) in enumerate(((["--t-fit", "1.25"], []), ([], []),
                                           (["--refit-readings", "on", "--t-fit", "2"], ["wide", "narrow"]),
                                           (["--setting", "both", "--t-fit", "3"], ["narrow"]))):
        out = tmp_path / f"m{i}"
        assert main(["decide", b, "--gold", str(gold), "--scope", "F3/G-ind", "--out", str(out)] + args) == 0
        rec = json.load(open(out / "decision.json", encoding="utf-8"))
        rr = rec["readings_run"]
        assert (rr["requested"], rr["refitted"], "stopped" in rr) == (requested, requested, False), args
        assert "readings run" in (out / "decision.md").read_text(encoding="utf-8")
    assert seen == [1.25, 1.5, 2.0, 3.0]

    def r4(search, cands, S, settings):
        search.refit_records = {"wide": dict(worlds=[], setting="wide")}  # the wide pass begun, then the budget
        raise BudgetExceeded("CPU budget exceeded in the wide refits")

    del seen[:]
    _stub_decide(monkeypatch, seen, full_pass=r4)
    rec = decide(b, str(gold), "F3/G-ind", str(tmp_path / "r4"), settings=REFIT_SETTINGS, t_fit=1.25)
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["reasons"]] == ["R4"] and seen == []
    rr = rec["readings_run"]
    assert (rr["requested"], rr["refitted"]) == (["wide", "narrow"], []) and "wide_refits" in rec
    st = rr["stopped"]
    assert (st["decision"], st["rules"], st["not_finished"], st["partial"]) == (
        "REJECT", ["R4"], ["wide", "narrow"], ["wide"])
    assert "requested but not finished (REJECT ['R4']): wide, narrow" in (
        tmp_path / "r4" / "decision.md").read_text(encoding="utf-8")


def test_the_tools_check_t_fit_up_front_and_name_a_default_t_fit(monkeypatch):
    """Review of the follow-up (m5): the harness's run and avmin_calibrate refuse a T_fit that is not positive before
    anything starts (as decide and the regrade tool do; inf turns R1 off), and summary.md names a T_fit that was the
    default."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_calibrate as c
    import avmin_harness as h

    for bad in ("0", "-1", "nan", "x"):
        with pytest.raises(SystemExit):
            h.build_parser().parse_args(["run", "--name", "x", "--t-fit", bad])
        with pytest.raises(SystemExit):
            c.main(["--name", "x", "--sources", "new:13003-13003", "--t-fit", bad])
    assert h.build_parser().parse_args(["run", "--name", "x", "--t-fit", "inf"]).t_fit == float("inf")
    assert h.t_fit_label(dict(t_fit=1.5, t_fit_source="default")) == "1.5 (the default: no --t-fit given)"
    assert h.t_fit_label(dict(t_fit=1.25, t_fit_source="setting")) == "1.25 (--t-fit)"
    assert h.t_fit_label(dict(t_fit=1.5)) == "1.5"


# ------------------------------------------------------------------ owner decision (a), 2026-10-17: the world R2 grades


def _main_profile(cands, profile, setting="documented"):
    """The primary reading's magnitude-interval record as interval_stage writes it, for its best world: ``profile``
    {name: dict(points=[(at, magnitude, chi2, converged, stop, extra)], W=..., determinable=...)}; a point's extra
    holds what hyd_interval records ('answer', 'mags', 'df', 'ks', 'rows'); without 'mags', a record made before the
    review of the A6 fixes."""
    best = min(cands, key=lambda c: c.chi2)
    mags, wrec = {}, dict(world=best.id, setting=setting, readings=[f"{setting}/ticket"], magnitudes={})
    for name, pr in profile.items():
        pts = [dict(c=0.0, chi2=best.hyd.chi2, at="best", mag=best.mags[name], resolved=False, free=True, inside=True,
                    dchi2=0.0)]
        pts += [dict(dict(mag=m, stop=st, converged=cv, c=0.0, chi2=c2, at=at, inside=True, dchi2=0.0), **more)
                for at, m, c2, cv, st, more in pr["points"]]
        ent = dict(fault=name, world=best.id, setting=setting, value=best.mags[name], plausible=[0.0, 15.0],
                   best_chi2=best.hyd.chi2, lo=min(p["mag"] for p in pts), hi=max(p["mag"] for p in pts),
                   W=pr.get("W", 0.1), determinable=pr.get("determinable", True), kind="undecided", points=pts)
        wrec["magnitudes"][name] = ent
        mags[name] = {k: v for k, v in ent.items() if k != "points"}
    return dict(on=True, readings={f"{setting}/ticket": dict(world=best.id, magnitudes=mags)}, worlds=[wrec])


def test_a_main_reading_r2_grades_the_lowest_world_of_its_class_the_decide_found(monkeypatch):
    """Owner decision of 2026-10-17, (a) (RESULTS-AVMIN-H3B-A6 section 9): on the primary reading R2 grades the lowest
    world of the best world's class that the decide found, the band check's rule since D1. Stand-in of k13075's
    pattern: the documented best world (a trim at 4.381) stopped on its budget, and its own magnitude profile then
    found the reference fit 12.99 below it at trim 6.344, inside the tol (6.442 +- 1). R2 grades that world: no R2b,
    and the task is an ACCEPT (it was a REJECT on R2b, a best world that did not converge). The record says which
    world was graded and why; R1 and the margin read the best world.
    * Under a gold the lower world misses too, R2b fires there, and its detail and fields name the world graded, with
      F4's flag of that world (it did not converge).
    * The reverse: a best world inside the tol, a lower world of its class outside it: R2b. The world graded lies off
      the second-answer band (delta f 0.3 Hz) while the best world lies inside it at print: the band check runs, on
      the world graded.
    * Without a profile below the best world (none, a point above it, a point of another class, or a point of a
      record that gives its profiled magnitude only) the best world is graded, as before, with no flag.
    A regrade at the record's own gold gives each record back byte for byte; one under another gold grades the world
    the record graded."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    s = _h3b_search()
    doc = _h3b_world(TRIM, 4.381, 8260.28, df=0.01)
    doc.converged, doc.stop = False, "budget"
    cands = _h3b_cands(s, [doc])
    low = dict(answer=[TRIM], mags={TRIM: 6.344}, df=0.02, rows=[])
    iv = _main_profile(cands, {TRIM: dict(points=[("lo", 5.1, 8262.0, False, "budget", dict(low, mags={TRIM: 5.1})),
                                                  ("reference fit", 6.344, 8247.29, False, "budget", low)])})
    gold = _gold_trim(6.442, 1.0)
    rec = _h3b_decide(s, cands, gold, [], intervals=iv)
    pr = rec["readings"]["documented/ticket"]
    gw = pr["graded_world"]
    assert rec["decision"] == "ACCEPT" and rec["reasons"] == [] and pr["grade"]["correct"] is True
    assert gw["id"] == f"{doc.id}:{TRIM}:2" and gw["mags"] == {TRIM: 6.344} and abs(gw["below"] - 12.99) < 1e-9
    assert gw["at"].startswith(f"{TRIM}'s profile point 2 (reference fit") and gw["converged"] is False
    assert gw["rule"].startswith("the world R2 grades (owner decision of 2026-10-17, (a)")
    assert any(f.startswith(f"R2 graded the lowest world of [{TRIM!r}] the decide found") and "12.99 below" in f
               for f in rec["flags"])
    assert rec["band_check"]["status"] == "not run"
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []
    before = _h3b_decide(s, cands, gold, [])  # no profile: the best world is graded, as before
    assert before["decision"] == "REJECT" and [r["rule"] for r in before["reasons"]] == ["R2b"]
    assert before["readings"]["documented/ticket"]["graded_world"]["at"] == "the best world"
    assert any(f.startswith("R2b from a best world that did not converge") for f in before["flags"])

    # the lower world misses the tol too: R2b there, naming it
    rec = _h3b_decide(s, cands, _gold_trim(8.2, 1.0), [], intervals=iv)
    r2 = rec["reasons"]
    assert rec["decision"] == "REJECT" and [r["rule"] for r in r2] == ["R2b"] and "6.344" in r2[0]["detail"]
    assert "the lowest world of its class the decide found, 12.99 below the best world)" in r2[0]["detail"]
    assert r2[0]["graded_world_id"] == gw["id"] and r2[0]["graded_converged"] is False
    assert r2[0]["graded_below"] == gw["below"] and r2[0]["graded_stop"] == "budget" and r2[0]["best_stop"] == "budget"
    assert r2[0]["graded_magnitude_kind"] == "indeterminate (graded stop: budget)"
    assert rec["readings"]["documented/ticket"]["best_world_grade"]["kind"] == "R2b"
    assert any(f.startswith(f"R2b from {TRIM}'s profile point 2") and "did not converge (stop: budget)" in f
               for f in rec["flags"])
    assert not any(f.startswith("R2b from a best world") for f in rec["flags"])
    assert rec["band_check"]["status"] == "not needed"  # both worlds lie inside the band at print
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []
    rg1 = rg.regrade_record(rec, gold)  # the regrade under the first gold grades the world the record graded
    assert rg1["decision"] == "ACCEPT" and rg1["readings"]["documented/ticket"]["grade"]["correct"] is True

    # the reverse, off the band: the best world inside the tol, the world graded outside it and off the band
    good = _h3b_world(TRIM, 6.4, 1000.0, df=0.01)
    c2 = _h3b_cands(s, [good])
    off = _main_profile(c2, {TRIM: dict(points=[("reference fit", 4.0, 999.5, True, "converged",
                                                 dict(answer=[TRIM], mags={TRIM: 4.0}, df=0.3, ks={"ks@P1": 1.0},
                                                      rows=[]))])})
    _script_band(monkeypatch, lambda hf: (1000.2, 0.05), lambda b, t: [])
    rec = _h3b_decide(s, c2, gold, [], intervals=off)
    bc = rec["band_check"]
    assert [r["rule"] for r in rec["reasons"]] == ["R2b"] and bc["status"] != "not needed"
    assert [w["role"] for w in bc["behind"]] == ["best world", f"R2b: the world graded, {TRIM}'s profile point 1 "
                                                                "(reference fit, 4)"]
    assert bc["need"]["off_band"] == [f"{good.id}:{TRIM}:1"]
    assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []
    rec = _h3b_decide(s, c2, gold, [])  # without the profile: an ACCEPT on the best world
    assert rec["decision"] == "ACCEPT"

    # no world below the best world: a point above it, a point of another class, a point recording one magnitude
    for pts in ([("lo", 5.0, 8261.0, False, "budget", low)],
                [("reference fit", 6.344, 8247.29, False, "budget", dict(low, answer=[THR]))],
                [("reference fit", 6.344, 8247.29, False, "budget", dict(df=0.02))]):
        rec = _h3b_decide(s, cands, gold, [], intervals=_main_profile(cands, {TRIM: dict(points=pts)}))
        gw = rec["readings"]["documented/ticket"]["graded_world"]
        assert rec["decision"] == "REJECT" and gw["at"] == "the best world" and gw["below"] == 0.0, pts
        assert not any(f.startswith("R2 graded the lowest world") for f in rec["flags"])
        assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []


def test_a_main_reading_world_graded_below_the_best_is_read_by_the_censor_mark():
    """Owner decision of 2026-10-17, (a): an ACCEPT whose R2 grades a point of the best world's own profile rests on
    that world too, so the censor mark reads the rows its point recorded (fit.interval.hyd_interval: point_rows). A G
    row there censors; a J row does not; a point with no rows recorded is taken as binding. A graded world that is the
    best world adds nothing (its rows are the best world's entry)."""
    from agentview.decide.pipeline import _jsonable, cand_json, graded_world
    from agentview.fit.censor import censor_record

    s = _h3b_search()
    doc = _h3b_world(TRIM, 4.381, 8260.28, df=0.01)
    cands = _h3b_cands(s, [doc])
    best = min(cands, key=lambda c: c.chi2)
    g_row = dict(param="u_main", row="u_minor", side="hi", value=1.3, basis="G")
    j_row = dict(param="u_main", row="u_minor", side="hi", value=1.3, basis="J")
    for rows, censors in (([g_row], True), ([j_row], False), (None, True)):
        extra = dict(answer=[TRIM], mags={TRIM: 6.344})
        if rows is not None:
            extra["rows"] = rows
        iv = _jsonable(_main_profile(cands, {TRIM: dict(points=[("reference fit", 6.344, 8247.29, False, "budget",
                                                                 extra)])}))
        gw = graded_world(_jsonable(cand_json(best)), iv, "documented")
        assert gw["below"] > 0.0 and gw["rows"] == rows
        out = censor_record(s, cands, graded=gw)
        assert out["censors"] is censors, rows
        ent = out["worlds"][-1]
        assert ent["world"] == gw["id"] and ent["source"].startswith("the world the reading's R2 grades")
        assert ent["dchi2"] == -gw["below"]
    gw = graded_world(_jsonable(cand_json(best)), None, "documented")
    assert gw["at"] == "the best world" and gw["below"] == 0.0
    out = censor_record(s, cands, graded=gw)
    assert out["censors"] is False and [w["world"] for w in out["worlds"]] == [best.id]


def test_a_main_reading_review_of_the_rule_records_and_cases(monkeypatch, tmp_path):
    """Review of the rule (2026-10-17): what the record keeps, and the cases the first tests left out.
    * An ACCEPT graded at a lower world keeps the best world's own grade ('best_world_grade', the old rule's) and the
      labeller reading, whose best world is the same world, is graded the same way. 'profiled' names the magnitudes
      whose points were read; 'cut' those a CPU-budget stop left without points.
    * An R2b graded at the best world (no lower world) gives graded_* fields too, with graded_below 0.
    * R2m before R2b: a pair whose trim is not determinable and whose throttle is outside the tol at the best world
      but inside it at the lower world gives R2m alone (the old rule: R2m and R2b).
    * R3 rests on the best world's prediction: with a lower world of its class it still rejects (flagged), and the
      band check is not needed for worlds inside the band (at the band the same case is incomplete).
    * A record with no 'graded_world' (made before the rule) is regraded at its best world.
    * decision.md has the 'World R2 graded' line and the harness row its 'graded_world'.
    * graded_world is pure on dicts: a point with the best world's chi2 is not taken (strictly lower only); the UV
      lamp's magnitude is the best world's. The censor ignores a graded world of another world.
    * decide passes the world R2 will grade to the censor mark before the gold (primary_graded_world), the same world
      the rules then record."""
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_harness as h
    import avmin_regrade as rg

    from agentview.decide.pipeline import _jsonable, cand_json, graded_world, primary_graded_world
    from agentview.decide.report import write_report
    from agentview.fit.censor import censor_record
    from agentview.fit.classes import UV

    s = _h3b_search()
    doc = _h3b_world(TRIM, 4.381, 8260.28, df=0.01)
    doc.converged, doc.stop = False, "budget"
    cands = _h3b_cands(s, [doc])
    low = dict(answer=[TRIM], mags={TRIM: 6.344}, df=0.02, rows=[])
    iv = _main_profile(cands, {TRIM: dict(points=[("reference fit", 6.344, 8247.29, False, "budget", low)])})
    gold = _gold_trim(6.442, 1.0)
    rec = _h3b_decide(s, cands, gold, [], intervals=iv)
    pt, pl = rec["readings"]["documented/ticket"], rec["readings"]["documented/labeller"]
    assert rec["decision"] == "ACCEPT" and pt["best_world_grade"]["kind"] == "R2b" and pt["grade"]["correct"]
    assert pl["best"]["id"] == pt["best"]["id"] and pl["graded_world"]["id"] == pt["graded_world"]["id"]
    # the same world, graded the same way (the stand-in gives the labeller reading no intervals, hence no R2m fields)
    assert (pl["grade"]["correct"], pl["best_world_grade"]["kind"]) == (True, "R2b")
    assert pt["graded_world"]["profiled"] == [TRIM] and pt["graded_world"]["cut"] == []
    # the record's choice is decide's before the gold
    pre = primary_graded_world({"documented": cands}, _jsonable(iv), "documented")
    assert {k: v for k, v in pt["graded_world"].items() if k != "rule"} == json.loads(json.dumps(_jsonable(pre)))
    # an older record: no graded_world, graded at its best world
    old = json.loads(json.dumps(rec))
    for k in ("documented/ticket", "documented/labeller"):
        old["readings"][k].pop("graded_world")
    og = rg.regrade_record(old, old["gold"])
    assert og["decision"] == "REJECT" and [r["rule"] for r in og["reasons"]] == ["R2b"]
    assert "best_world_grade" not in og["readings"]["documented/ticket"]
    # decision.md and the harness row
    write_report(rec, str(tmp_path))
    md = (tmp_path / "decision.md").read_text(encoding="utf-8")
    assert f"\n\nWorld R2 graded: `{pt['graded_world']['id']}`, {TRIM}'s profile point 1" in md
    assert "12.99 below the best world (stop: budget)" in md
    row = h.summarize(dict(id="new/k13075", gold=gold, scope="F3/G-ind"), rec, 1.0, "cmd")
    assert row["graded_world"]["id"] == pt["graded_world"]["id"]
    assert abs(row["graded_world"]["below"] - 12.99) < 1e-9 and row["graded_world"]["profiled"] == [TRIM]

    # a profile the CPU budget cut: no points there, recorded as cut; the best world graded
    cut = _main_profile(cands, {TRIM: dict(points=[])})
    cut["worlds"][0]["magnitudes"][TRIM].update(points=[], budget=True, kind="error", lo=None, hi=None, W=None,
                                                determinable=None)
    rec = _h3b_decide(s, cands, gold, [], intervals=cut)
    gw = rec["readings"]["documented/ticket"]["graded_world"]
    assert gw["below"] == 0.0 and gw["cut"] == [TRIM] and gw["profiled"] == []
    r2 = rec["reasons"]
    assert [r["rule"] for r in r2] == ["R2b"]
    assert r2[0]["graded_world_id"] == cands[0].id
    assert any(f.startswith("R2b graded the lowest world of") and f"profile of ['{TRIM}'] has no points" in f
               for f in rec["flags"])
    assert r2[0]["graded_below"] == 0.0 and r2[0]["graded_magnitude_kind"] == "indeterminate (graded stop: budget)"
    assert "the lowest world of its class" not in r2[0]["detail"]
    assert "best_world_grade" not in rec["readings"]["documented/ticket"]

    # R2m before R2b: the trim not determinable, the throttle inside the tol only at the lower world
    s.pair_rule = dict(fit_pairs=True)
    pair = _h3b_pair(4.381, 30.0, 8260.28, df=0.01)
    pc = _h3b_cands(s, [pair])
    gp = dict(label="identified", faults=[TRIM, THR], magnitudes={TRIM: dict(value=6.442, tol=1.0),
                                                                    THR: dict(value=37.1, tol=5.0)})
    ans = sorted([TRIM, THR])
    for chi2, rules_ in ((8250.0, ["R2m"]), (8270.0, ["R2m", "R2b"])):  # a point below, a point above
        pp = _main_profile(pc, {TRIM: dict(W=0.3, determinable=False,
                                           points=[("reference fit", 6.3, chi2, True, "converged",
                                                    dict(answer=ans, mags={TRIM: 6.3, THR: 36.0}, rows=[]))]),
                                THR: dict(points=[])})
        rec = _h3b_decide(s, pc, gp, [], intervals=pp)
        assert [r["rule"] for r in rec["reasons"]] == rules_, (chi2, rec["reasons"])
        assert rg.differences(rec, rg.regrade_record(rec, rec["gold"])) == []
    s.pair_rule = dict(fit_pairs=False)

    # R3 on the best world's prediction, with a lower world of its class: still R3, flagged
    best = _h3b_world(TRIM, 6.4, 1000.0, df=0.01)
    thr = _h3b_world(THR, 37.0, 1000.05, df=0.01)
    c3 = _h3b_cands(s, [best, thr])
    p3 = _main_profile(c3, {TRIM: dict(points=[("reference fit", 6.5, 999.0, True, "converged",
                                                dict(answer=[TRIM], mags={TRIM: 6.5}, df=0.01, rows=[]))])})
    rec = _h3b_decide(s, c3, _gold_trim(6.4, 1.0), [(c3[1], 0.05)], intervals=p3)
    assert rec["decision"] == "REJECT" and [r["rule"] for r in rec["reasons"]] == ["R3"]
    assert rec["band_check"]["status"] == "not needed"
    assert any(f.startswith("R2 graded the lowest world") and "R1 and the margin read the best world" in f
               for f in rec["flags"])

    # graded_world on dicts: strictly lower only; the UV lamp's magnitude kept
    bj = dict(id="w", cls=[TRIM, UV], hyd_chi2=100.0, mags={TRIM: 4.0, UV: 0.3}, nuisance={"df": 0.0},
              converged=True, stop="converged")
    pts = lambda c: [dict(world="w", setting="documented", magnitudes={TRIM: dict(points=[  # noqa: E731
        dict(chi2=c, mag=5.0, at="lo", answer=[TRIM], mags={TRIM: 5.0}, converged=True, stop="converged")])})]
    assert graded_world(bj, dict(worlds=pts(100.0)), "documented")["at"] == "the best world"
    g2 = graded_world(bj, dict(worlds=pts(99.0)), "documented")
    assert g2["mags"] == {UV: 0.3, TRIM: 5.0} and g2["of"] == "w" and g2["below"] == 1.0
    assert graded_world(bj, dict(worlds=pts(99.0)), "wide")["below"] == 0.0  # another setting's profile

    # the censor reads a graded world of the best world only
    other = dict(g2, of="another world", rows=[dict(param="u_main", row="u_minor", side="hi", value=1.3, basis="G")])
    out = censor_record(s, cands, graded=other)
    assert out["censors"] is False and [w["world"] for w in out["worlds"]] == [cands[0].id]
    err = censor_record(s, cands, graded=dict(g2, of=cands[0].id, rows=None))
    assert err["censors"] is True and err["worlds"][-1]["rows"][0]["note"] == "ValueError: the point recorded no rows"
    assert cand_json  # imported for the record's shape above


def test_decide_hands_the_censor_mark_the_world_r2_will_grade(monkeypatch, tmp_path):
    """Owner decision of 2026-10-17, (a), at decide's level (the stages after the parse of dev ops-f3-004 stubbed):
    before the gold, decide hands censor_record the world the primary reading's R2 will grade, from the step-7
    intervals, so an ACCEPT that rests on a profile point is censored on that point's rows."""
    import agentview.decide.pipeline as P
    import agentview.fit.censor as CE
    from agentview.decide.pipeline import decide

    s = _h3b_search()
    doc = _h3b_world(TRIM, 4.381, 8260.28, df=0.01)
    cands = _h3b_cands(s, [doc])
    iv = _main_profile(cands, {TRIM: dict(points=[("reference fit", 6.344, 8247.29, False, "budget",
                                                   dict(answer=[TRIM], mags={TRIM: 6.344}, rows=[]))])})
    seen, got = [], []
    _stub_decide(monkeypatch, seen,
                 full_pass=lambda search, c, S, settings: {"documented": cands, "primary": "documented",
                                                          "refit_status": {}})
    monkeypatch.setattr(P, "interval_stage", lambda search, full, **k: iv)
    monkeypatch.setattr(CE, "censor_record",
                        lambda search, c, exp=None, graded=None: got.append(graded) or dict(binding=[], censors=False))
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(dict(label="no_fault", faults=[])), encoding="utf-8")
    rec = decide(os.path.join(DEV, "ops-f3-004", "r1"), str(gold), "F3/G-ind", str(tmp_path / "d"))
    assert rec["decision"] == "ACCEPT" and len(got) == 1
    assert got[0]["id"] == f"{doc.id}:{TRIM}:1" and abs(got[0]["below"] - 12.99) < 1e-9 and got[0]["of"] == doc.id


def test_a_main_reading_labeller_of_a_uv_train_reads_the_profile_of_its_hydraulic_world():
    """Verification of the rule's review (2026-10-17): interval_stage profiles a hydraulic world once, under the first
    reading's best world (the ticket's). On a UV train the ticket best can be the hydraulic world with a sub-threshold
    lamp (H+uv[sub]), while the labeller excludes it and takes H itself (uv none): the same hydraulic world, the same
    class. The labeller reading then reads the ticket best's profile records (profile_owner), so both readings grade
    the same lower world. 'profiled' and 'cut' name hydraulic magnitudes only (the UV lamp's profile is never searched
    for a lower world), and 'cut' only a profile left without points. A profile of another world is not read."""
    import dataclasses

    from agentview.decide.pipeline import _jsonable, cand_json, graded_world, profile_owner
    from agentview.fit.classes import UV

    s = _h3b_search()
    doc = _h3b_world(TRIM, 4.381, 8260.28, df=0.01)
    doc.converged, doc.stop = False, "budget"
    c0 = _h3b_cands(s, [doc])[0]
    c_sub = dataclasses.replace(c0, uv="sub", labeller_ok=False, chi2=c0.chi2 - 1.0)
    c_none = dataclasses.replace(c0, uv="none")
    cands = [c_sub, c_none]
    assert c_sub.id != c_none.id and c_sub.cls == c_none.cls
    assert profile_owner(cands, "ticket") == profile_owner(cands, "labeller") == c_sub.id
    iv = _main_profile(cands, {TRIM: dict(points=[("reference fit", 6.344, 8247.29, False, "budget",
                                                   dict(answer=[TRIM], mags={TRIM: 6.344}, rows=[]))])})
    assert iv["worlds"][0]["world"] == c_sub.id
    rec = _h3b_decide(s, cands, _gold_trim(6.442, 1.0), [], intervals=iv)
    pt, pl = rec["readings"]["documented/ticket"], rec["readings"]["documented/labeller"]
    assert pt["best"]["id"] == c_sub.id and pl["best"]["id"] == c_none.id
    assert pt["graded_world"]["id"] == pl["graded_world"]["id"] == f"{c_sub.id}:{TRIM}:1"
    assert pl["graded_world"]["of"] == c_none.id and pl["grade"]["correct"] and pl["best_world_grade"]["kind"] == "R2b"
    # without the owner, the labeller's own id has no profile records: its best world
    alone = graded_world(_jsonable(cand_json(c_none)), _jsonable(iv), "documented")
    assert alone["at"] == "the best world" and alone["profiled"] == []

    # 'profiled' and 'cut': hydraulic magnitudes only; 'cut' only without points
    bj = dict(id="w", cls=[TRIM, UV], hyd_chi2=100.0, mags={TRIM: 4.0, UV: 0.3}, nuisance={}, converged=True,
              stop="converged")
    pt1 = dict(chi2=101.0, mag=5.0, at="lo", answer=[TRIM], mags={TRIM: 5.0}, converged=True, stop="converged")
    mi = dict(worlds=[dict(world="w", setting="documented", magnitudes={
        TRIM: dict(points=[pt1], kind="error"), UV: dict(fault=UV, points=[], kind="error")})])
    g = graded_world(bj, mi, "documented")
    assert g["profiled"] == [TRIM] and g["cut"] == [] and g["below"] == 0.0
    mi["worlds"][0]["magnitudes"][TRIM] = dict(points=[], budget=True, kind="error")
    assert graded_world(bj, mi, "documented")["cut"] == [TRIM]
    # a lower point recorded under another world is not read
    other = dict(worlds=[dict(world="v", setting="documented", magnitudes={TRIM: dict(points=[dict(pt1, chi2=90.0)])})])
    assert graded_world(bj, other, "documented")["below"] == 0.0


def test_a_main_reading_labeller_whose_best_is_another_hydraulic_world_reads_its_own_profile():
    """Final review of the H3b freeze (docs-tests F4): profile_owner's other branch. The ticket best (a trim at P1,
    outside the labeller reading) and the labeller best (a trim at P2) are two hydraulic worlds of one class. Each
    reading then reads its own world's profile records: a point recorded under the ticket best only, below both, is
    the world the ticket reading grades, while the labeller reading grades its own best world (it never takes the
    ticket best's profile points, whose answer is its class too)."""
    import dataclasses

    from agentview.decide.pipeline import profile_owner
    from agentview.model.faults import FaultInst, Hyp

    s = _h3b_search()
    doc = _h3b_world(TRIM, 4.381, 8260.28, df=0.01)
    doc.converged, doc.stop = False, "budget"
    fi2 = FaultInst(TRIM, "P2")
    w2 = dataclasses.replace(_h3b_world(TRIM, 4.6, 8262.0, df=0.02), hyp=Hyp((fi2,)), mags={fi2.id: 4.6},
                             p={"df": 0.02, fi2.pname(): 1.0 - 4.6 / 100.0, "ks@P1": 1.0})
    c_t = dataclasses.replace(_h3b_cands(s, [doc])[0], labeller_ok=False)
    c_l = _h3b_cands(s, [w2])[0]
    cands = [c_t, c_l]
    assert c_t.id != c_l.id and c_t.cls == c_l.cls == (TRIM,) and c_t.hyd is not c_l.hyd
    iv = _main_profile(cands, {TRIM: dict(points=[("reference fit", 6.344, 8247.29, False, "budget",
                                                   dict(answer=[TRIM], mags={TRIM: 6.344}, rows=[]))])})
    assert iv["worlds"][0]["world"] == c_t.id
    rec = _h3b_decide(s, cands, _gold_trim(6.442, 1.0), [], intervals=iv)
    pt, pl = rec["readings"]["documented/ticket"], rec["readings"]["documented/labeller"]
    assert pt["best"]["id"] == c_t.id and pl["best"]["id"] == c_l.id
    assert pt["graded_world"]["id"] == f"{c_t.id}:{TRIM}:1" and pt["graded_world"]["below"] > 0.0
    assert pl["graded_world"]["at"] == "the best world" and pl["graded_world"]["below"] == 0.0
    assert pl["graded_world"]["id"] == c_l.id and pl["graded_world"]["profiled"] == []
    assert profile_owner(cands, "ticket") == c_t.id and profile_owner(cands, "labeller") == c_l.id


# --------------------------------------------- owner decision (B), 2026-10-17: the decide continues budget-stopped fits


def _scripted_doc_fits(s, script):
    """Search.fit's stand-in for continue_fits: each call takes the next (chi2, stop, converged, projected[,
    magnitude]) of ``script`` and returns a documented trim world (its magnitude 6.0 + call / 10 unless given), left in
    search.fits as Search.fit leaves it. Its point carries the call's number ('call'); a projected one also the
    projected point (HFit.projected), with P1's as-built terms. Returns the calls' starts, Jacobians, settings, modes,
    Jacobian caps, bounds, nuisance bounds and constraints."""
    calls = []

    def fit(hyp, mode="search", setting=None, start=None, max_jac=12, fault_bounds=None, sensor_bounds=None,
            nuisance_bounds=None, constraint="free", J0=None):
        chi2, stop, conv, proj, *mag = script[len(calls)]
        calls.append(dict(start=dict(start or {}), J0=J0, setting=setting, max_jac=max_jac, mode=mode,
                          bounds=(fault_bounds, sensor_bounds), constraint=constraint, nb=nuisance_bounds))
        h = _h3b_world(TRIM, mag[0] if mag else 6.0 + len(calls) / 10.0, chi2, df=0.01)
        h.stop, h.converged, h.J = stop, conv, np.full((2, 2), float(len(calls)))
        h.p = dict(h.p, call=len(calls))
        h.bounds = (dict(fault_bounds or {}), dict(sensor_bounds or {}))
        if proj:
            h.projected = dict(pumps=["P1"], point=dict(h.p, projected_by=len(calls), **{"ab_f_q@P1": 0.97,
                                                                                         "ab_s_h@P1": 0.02}))
        s.fits.append(h)
        return h

    s.fit = fit
    return calls


def test_the_decide_continues_a_world_that_stopped_on_its_budget(monkeypatch):
    """Owner decision (B) of 2026-10-17 (known issue 2 of the A6 note: 6 of A6's 7 REJECTs rested on best worlds that
    stopped on their Jacobian budget, after 3 or 4 Jacobians). continue_fits, on scripted fits:
    * a budget-stopped world goes on in rounds of CONT_JAC Jacobians from the last round's point and Jacobian, in its
      own setting, mode, bounds and constraint, until a round converges; the lowest round takes its place;
    * a converged world, and one that stopped on 'no decrease at a fresh Jacobian', are not continued;
    * a round that stalls (less than 0.02) ends it; so do CONT_ROUNDS rounds;
    * reviews of (B): after a round whose as-built left ISO 9906 2B (refitted inside the shrunk box by Search.fit),
      the next round starts from that refit's point and Jacobian in the world's own box, as the main search's later
      fits do, and a projected round whose refit converged ends the world; a later round that fits worse is not kept;
      a converged round at the same chi2, or within 0.02 above an unconverged one, is kept; the full pass's set-aside
      refit is round 1, not repeated; a round that crosses into another class ends the world and is not kept;
    * when the stage's allowance runs out the world keeps its lowest round and the worlds not reached stay as they
      were; it never raises; the later stages keep the CPU budget they had;
    * the record says, per world, its source fit, every round, which was kept and why it ended."""
    import agentview.decide.pipeline as P
    from agentview.decide.pipeline import CONT_JAC, CONT_ROUNDS, continue_fits

    s = _h3b_search()
    s.stage_cpu = {}
    src = _h3b_world(TRIM, 4.381, 8260.28, df=0.01)
    src.converged, src.stop, src.J = False, "budget", np.zeros((2, 2))
    src.bounds = ({"f:x": (0.0, 1.0)}, {})
    src.constraint = "free"
    calls = _scripted_doc_fits(s, [(8250.0, "budget", False, False), (8247.6, "budget", False, False),
                                   (8247.29, "converged", True, False)])
    out, rec = continue_fits(s, [src], "documented")
    assert len(calls) == 3 and out[0].chi2 == 8247.29 and out[0].converged and out[0].full
    assert all(c["max_jac"] == CONT_JAC and c["setting"] == "documented" and c["mode"] == src.mode for c in calls)
    assert calls[0]["J0"] is src.J and calls[1]["start"]["call"] == 1 and calls[1]["J0"][0, 0] == 1.0
    assert all(c["bounds"] == src.bounds and c["constraint"] == "free" for c in calls)
    w = rec["worlds"][0]
    assert (w["id"], w["source_stop"], w["ended"], w["kept"], len(w["rounds"])) == (src.id, "budget", "converged",
                                                                                  "round 3", 3)
    assert abs(w["gap"] - (8247.29 - 8260.28)) < 1e-9 and rec["allowance_ran_out"] is False
    assert json.loads(json.dumps(P._jsonable(rec)))["worlds"][0]["chi2"] == 8247.29

    conv = _h3b_world(THR, 37.0, 9000.0)
    stuck = _h3b_world(THR, 30.0, 9100.0)
    stuck.converged, stuck.stop = False, "no decrease at a fresh Jacobian"
    calls = _scripted_doc_fits(s, [])
    out, rec = continue_fits(s, [conv, stuck], "documented")
    assert out == [conv, stuck] and calls == [] and rec["worlds"] == []

    calls = _scripted_doc_fits(s, [(8250.0, "budget", False, False), (8249.99, "budget", False, False)])
    out, rec = continue_fits(s, [src], "documented")
    assert rec["worlds"][0]["ended"] == "stalled" and out[0].chi2 == 8249.99
    assert rec["worlds"][0]["rounds"][1]["stalled"]

    calls = _scripted_doc_fits(s, [(8260.0 - i, "budget", False, False) for i in range(1, CONT_ROUNDS + 2)])
    out, rec = continue_fits(s, [src], "documented")
    assert len(calls) == CONT_ROUNDS and rec["worlds"][0]["ended"] == "rounds" and out[0].chi2 == 8260.0 - CONT_ROUNDS

    # reviews of (B): after a projected round (its refit inside the shrunk box, by Search.fit) the next round goes on
    # from that refit's point and Jacobian in the world's own box (no box kept); a later worse round is not kept
    calls = _scripted_doc_fits(s, [(8255.0, "budget", False, True), (8240.0, "budget", False, False),
                                   (8245.0, "no decrease at a fresh Jacobian", False, False)])
    out, rec = continue_fits(s, [src], "documented")
    w = rec["worlds"][0]
    assert all(c["nb"] is None for c in calls) and calls[1]["start"]["call"] == 1 and calls[1]["J0"][0, 0] == 1.0
    assert w["rounds"][0]["projected"] == ["P1"]
    assert w["rounds"][1]["came_from"] == "the last round's point and Jacobian"
    assert w["ended"] == "no decrease at a fresh Jacobian" and out[0].chi2 == 8240.0 and w["kept"] == "round 2"
    calls = _scripted_doc_fits(s, [(8250.0, "converged", True, True)])  # a projected round whose refit converged
    out, rec = continue_fits(s, [src], "documented")
    assert out[0].converged and rec["worlds"][0]["ended"] == "converged" and len(calls) == 1
    # a converged round at the same chi2 is kept (it was dropped as a stall), and ends the world as converged
    calls = _scripted_doc_fits(s, [(8260.28, "converged", True, False)])
    out, rec = continue_fits(s, [src], "documented")
    w = rec["worlds"][0]
    assert out[0].converged and w["kept"] == "round 1" and w["ended"] == "converged"
    calls = _scripted_doc_fits(s, [(8260.29, "converged", True, False)])  # within 0.02 above: kept as converged
    out, rec = continue_fits(s, [src], "documented")
    assert out[0].converged and rec["worlds"][0]["kept"] == "round 1"
    # the full pass's own refit, set aside because it fitted worse, is round 1: not repeated
    aside = _h3b_world(TRIM, 4.4, 8261.0, df=0.01)
    aside.converged, aside.stop, aside.J = False, "budget", np.full((2, 2), 7.0)
    aside.p = dict(aside.p, call="aside")
    calls = _scripted_doc_fits(s, [(8250.0, "converged", True, False)])
    out, rec = continue_fits(s, [src], "documented", prior={id(src): aside})
    w = rec["worlds"][0]
    assert len(calls) == 1 and calls[0]["start"]["call"] == "aside" and calls[0]["J0"][0, 0] == 7.0
    assert w["rounds"][0]["came_from"].startswith("the full pass's own refit") and w["kept"] == "round 2"
    # a converged round that is not kept (more than 0.02 above the lowest) ends the world and says so
    aside.converged, aside.stop = True, "converged"
    calls = _scripted_doc_fits(s, [])
    out, rec = continue_fits(s, [src], "documented", prior={id(src): aside})
    w = rec["worlds"][0]
    assert calls == [] and out[0] is src and w["ended"] == "converged, not kept (above the lowest round)"
    assert w["converged"] is False
    # a round that crosses into another class (the trim below its minimum, 4.0) is recorded, not kept: the world's
    # class keeps its lowest world of its own class
    calls = _scripted_doc_fits(s, [(8255.0, "budget", False, False, 4.2), (8240.0, "converged", True, False, 3.1),
                                   (8230.0, "budget", False, False, 3.0)])
    out, rec = continue_fits(s, [src], "documented")
    w = rec["worlds"][0]
    assert out[0].chi2 == 8255.0 and w["kept"] == "round 1" and w["ended"] == "crossed" and len(calls) == 2
    assert w["crossed"] == [dict(round=2, answer=[], chi2=8240.0, below=15.0)]
    assert w["rounds"][1]["answer"] == [] and w["rounds"][0]["answer"] == [TRIM]

    # the allowance runs out: nothing raised; the world keeps the full pass's fit; the next world is not reached
    monkeypatch.setattr(P, "CONT_BUDGET_S", -1.0)
    other = _h3b_world(THR, 30.0, 9100.0)
    other.converged, other.stop = False, "budget"
    s.budget = 1e9  # the decide's budget is far away: the stage's own allowance (here -1 CPU-s) stops it
    calls = _scripted_doc_fits(s, [])
    out, rec = continue_fits(s, [src, other], "documented")
    assert out == [src, other] and calls == [] and rec["allowance_ran_out"] and rec["not_reached"] == [other.id]
    assert rec["worlds"][0]["ended"] == "allowance" and rec["worlds"][0]["kept"] == "the full pass's fit"
    assert abs(s.budget - (1e9 + rec["cpu_s"])) < 1e-6  # the later stages keep their budget
    # review of (B): the allowance is CONT_BUDGET_S from the stage's start, not the decide's remaining budget too
    monkeypatch.setattr(P, "CONT_BUDGET_S", 1200.0)
    seen = []
    real_check = s.check_budget
    s.check_budget = lambda stage: seen.append(s.budget - s.cpu()) or real_check(stage)
    calls = _scripted_doc_fits(s, [(8250.0, "converged", True, False)])
    continue_fits(s, [src], "documented")
    assert 1199.0 < seen[0] <= 1200.0
    del s.check_budget
    # a decide already over its budget: the stage is skipped, recorded
    s.budget = -1.0
    calls = _scripted_doc_fits(s, [])
    out, rec = continue_fits(s, [src], "documented")
    assert out == [src] and calls == [] and rec["skipped"] and rec["worlds"] == []


def test_the_full_pass_continues_its_worlds_only_with_the_documented_setting_primary(monkeypatch):
    """Owner decision (B) of 2026-10-17: full_pass continues the budget-stopped worlds before the threshold twins
    are made, with the documented setting primary, and records the stage (search.continuation, decision.json
    'continued_fits'); a wide-primary run (decide --setting both, build 5's) does not."""
    import agentview.decide.pipeline as P

    s = _h3b_search()
    s.stage_cpu, s.pair_rule = {}, dict(fit_pairs=False)
    src = _h3b_world(TRIM, 4.381, 8260.28, df=0.01)
    src.converged, src.stop, src.J, src.mode = False, "budget", np.zeros((2, 2)), "search"
    cands = _h3b_cands(s, [src])
    seen = []
    monkeypatch.setattr(P, "threshold_twins", lambda search, hs, setting: [])
    # the full pass's own refit of an unconverged world, then the continuation's rounds
    _scripted_doc_fits(s, [(8261.0, "budget", False, False), (8250.0, "converged", True, False)])
    real = P.continue_fits
    monkeypatch.setattr(P, "continue_fits", lambda search, ws, setting, prior=None: seen.append(setting) or real(
        search, ws, setting, prior=prior))
    full = P.full_pass(s, cands, 0.0, ("documented",))
    assert seen == ["documented"] and s.continuation["worlds"][0]["chi2"] == 8250.0
    rounds = s.continuation["worlds"][0]["rounds"]
    assert [r["chi2"] for r in rounds] == [8261.0, 8250.0] and rounds[0]["came_from"].startswith("the full pass's")
    assert min(c.chi2 for c in full["documented"]) == 8250.0
    s.ctx.primary = "wide"
    s.ctx.world["wide"] = s.ctx.world["documented"]
    del s.continuation
    seen.clear()
    wc = _h3b_cands(s, [src])
    for c in wc:
        c.setting = "wide"
    _scripted_doc_fits(s, [(8261.0, "budget", False, False)])
    P.full_pass(s, wc, 0.0, ("wide",))
    assert seen == [] and not hasattr(s, "continuation")


def test_continued_fits_reach_the_flags_and_an_r4_record(monkeypatch, tmp_path):
    """Review of (B) (2026-10-17): a continued fit that crossed into another class is flagged on the decision (decide
    and the regrade tool pass the record's 'continued_fits' to documented_flags), and an R4 raised after the stage
    (the decide stubbed after the parse of dev ops-f3-004) keeps its record. Final review of the H3b freeze: so does a
    normal run, where the record is written after the full pass."""
    from agentview.decide.pipeline import decide, documented_flags
    from agentview.errors import BudgetExceeded

    s = _h3b_search()
    cands = _h3b_cands(s, [_h3b_world(TRIM, 6.4, 1000.0, df=0.01)])
    rec = _h3b_decide(s, cands, _gold_trim(6.4, 1.0), [])
    cont = dict(worlds=[dict(id="w", crossed=[dict(round=2, answer=[], chi2=990.5)])])
    flags = documented_flags(rec["readings"], "documented/ticket", rec["margin"], rec["band_check"], rec["decision"],
                             rec["reasons"], "documented", rec["censor"], cont)
    assert any(f.startswith("continued fit of w crossed into the answer [] at chi2 990.50 (round 2)") for f in flags)
    # through the rules and the regrade tool: decide's own flag, and the regrade at the record's gold reproduces it
    monkeypatch.syspath_prepend(os.path.join(ROOT, "research"))
    import avmin_regrade as rg

    cont2 = dict(worlds=[dict(id="w", crossed=[dict(round=2, answer=[], chi2=990.5, below=9.5)])])
    rec2 = _h3b_decide(s, cands, _gold_trim(6.4, 1.0), [], cont=cont2)
    assert any("(round 2, 9.50 below the world kept)" in f for f in rec2["flags"])
    assert rg.differences(rec2, rg.regrade_record(rec2, rec2["gold"])) == []

    def r4(search, c, S, settings):
        search.continuation = dict(worlds=[dict(id="w", ended="allowance")], allowance_ran_out=True)
        raise BudgetExceeded("CPU budget exceeded during threshold twins")

    seen = []
    _stub_decide(monkeypatch, seen, full_pass=r4)
    gold = tmp_path / "gold.json"
    gold.write_text(json.dumps(dict(label="no_fault", faults=[])), encoding="utf-8")
    out = decide(os.path.join(DEV, "ops-f3-004", "r1"), str(gold), "F3/G-ind", str(tmp_path / "d"))
    assert [r["rule"] for r in out["reasons"]] == ["R4"] and out["continued_fits"]["worlds"][0]["ended"] == "allowance"
    # final review of the H3b freeze (docs-tests F5): a normal run (no R4) records the stage after the full pass too
    cont3 = dict(worlds=[dict(id="w", gap=-3.0, ended="converged", converged=True)])

    def fp(search, c, S, settings):
        search.continuation = cont3
        return {settings[0]: [], "primary": settings[0], "refit_status": {x: {} for x in settings[1:]}}

    _stub_decide(monkeypatch, seen, full_pass=fp)
    out = decide(os.path.join(DEV, "ops-f3-004", "r1"), str(gold), "F3/G-ind", str(tmp_path / "d2"))
    assert out["decision"] == "ACCEPT" and out.get("continued_fits") == cont3
