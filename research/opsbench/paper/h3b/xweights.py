"""H3b, E3 analysis 1: the X weights of PREREG-H3A 6.4. Per version, the composition-weighted prevalence of X and of
each indicator H3a 5.4 and 5.6 name, its variance, and the paired difference between the versions with the exact
McNemar test.

Standard library only. ``../h3a/klists.py`` is loaded by path after its SHA-256 matches the pinned value, for the
template counts, the half-strata and the versions; nothing else of it runs.

Subcommands:

    estimate --records ROOT [--records ROOT ...] [--klists KLISTS-H3A.json --klists-sha256 HEX] [--out OUT.json]
             ROOT/<version>/<F>_<G>/k<k>/a<attempt>/census.json as ``census_x.py run`` writes them, and the k with
             no clean draw from ROOT/<version>/timing.jsonl, where ``census_x.py run`` logs them (pairing.jsonl,
             which gets its 'ok' rows, is read as a second source). Several roots are merged; a draw found twice is
             refused. The k guard works on folder names, before anything inside a k folder is listed or opened:
             without --klists, a census k below 10000 is refused; with --klists, whose SHA-256 must equal
             --klists-sha256 (as H3a 3.3.5 checks it) and whose E3-X lists must hold only k of the E3 block and of
             their own template, only the k of each template's E3-X list are opened and enter the weighted estimate
             (6.3), and the subsample-only census X jobs never do (6.5.9); every other k folder is skipped unopened.
             The logs are read line by line; only their 'no clean draw' rows of admitted k are kept. Never run on
             sealed outputs before unsealing (7.7).
    selftest [--tmp DIR]

The rules, in the record's words:
1. P = sum over the 42 templates h of (1/42) x ybar_h (6.4.1). In a split template (F1 by k mod 2, the F3 ambiguous
   templates by (k // 8) mod 2; klists.substratum) ybar_h is the mean of the two halves' shares.
2. Var(P) = sum_h (1/42)^2 x s2_h / n_h, with s2_h / n_h replaced by (s2_h0 / n_h0 + s2_h1 / n_h1) / 4 in a split
   template; no finite-population correction (6.4.2). s2 is the sample variance (divisor n - 1), so a stratum or
   half with fewer than 2 draws has no variance term, and Var(P) is then not given (the templates are listed).
3. The interval beside P is P +/- 1.96 x SE (normal; clipped to [0, 1]). H3a fixes no interval; it is labelled so.
4. A census error draw (summary.errors not empty) leaves its stratum's denominator; P is also given with every error
   counted as X and with none (5.9.1). A k with no clean draw leaves the stratum's n and is listed (5.9.2); a k
   with both a draw and a 'no clean draw' row is refused.
5. The paired difference is HEAD (6613304) minus 0bc65c2, estimated by rules 1-2 on d = y(HEAD) - y(0bc65c2) over
   the k with a usable draw at both versions. The difference of the two P is shown beside it.
6. McNemar: b = draws X at 0bc65c2 only, c = X at HEAD only, over the same pairs; two-sided exact p =
   min(1, 2 x P(Bin(b + c, 1/2) <= min(b, c))). Unweighted: it counts pairs, not composition shares.
7. Indicators (5.4, 5.6): X (summary.X > 0, checked against the findings), X without the frozen-command-tag row, each
   X row (channel, kind) on its own, X-literal (X or a standing class marked with a dagger in 5.6), and each standing
   class and each other declared class as a prevalence row. Pairs whose plant fields (archetype, control, drive)
   differ between the versions, or whose attempts differ, are listed (5.9.3).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
H3A_KLISTS = os.path.normpath(os.path.join(HERE, os.pardir, "h3a", "klists.py"))
H3A_KLISTS_SHA256 = "7ca044a68494c11eb1ea990a75eac2900fccaf0cb723067e242d699198cdc7fc"  # FREEZE-H3A.sha256


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def load_h3a(path: str = H3A_KLISTS, want: str = H3A_KLISTS_SHA256) -> types.ModuleType:
    """klists.py as a module, from the very bytes whose SHA-256 was checked."""
    with open(path, "rb") as fh:
        raw = fh.read()
    got = hashlib.sha256(raw).hexdigest()
    if got != want:
        raise ValueError(f"{path}: SHA-256 {got} is not the pinned H3a value {want}")
    mod = types.ModuleType("h3a_klists")
    mod.__file__ = path
    exec(compile(raw, path, "exec"), mod.__dict__)
    return mod


K = load_h3a()
OLD, HEAD = K.VERSIONS  # "0bc65c2", "6613304"
Z95 = 1.959963984540054
DEV_K_MIN = 10000  # development census k start here (PREREG-H3A 3.3.1)

# the X rows of 5.4.2 as census_x.py names them (the D2 channel is "contradiction" in the code: the certified pump
# with an as-built nuisance and its reverse, a certificate claimed but absent, plus a missing certificate file)
X_ROWS = (("input_boundary", "no_source"), ("input_boundary", "value_mismatch"),
          ("input_boundary", "convention_mismatch"), ("input_boundary", "outside_documented_tolerance"),
          ("input_boundary", "outside_declared_range"), ("input_boundary", "frozen_tag_truth_moves"),
          ("plant_inp", "not_documented_reference"), ("gold_rule", "rule_unstated"),
          ("contradiction", "certified_pump_with_asbuilt_nuisance"),
          ("contradiction", "certificate_claimed_but_absent"), ("contradiction", "certificate_file_missing"),
          ("leak", "hidden_input_changes_document"), ("leak", "exact_logged_value_in_document"))
FROZEN_TAG_KIND = "frozen_tag_truth_moves"  # 5.4.3: X is also reported without this row
# the nine standing classes of 5.6 (matched by kind in summary.declared); DAGGER: the X-literal ones
STANDING = ("uv_sleeve_fouling", "sensor_drift_unstated", "stopped_pump_loss", "station_compliance",
            "leak_exponent_unstated", "reference_clearwell_level", "f4_second_point_coarse_print", "precision_leak",
            "grading_convention_unstated")
DAGGER = ("uv_sleeve_fouling", "sensor_drift_unstated", "stopped_pump_loss", "station_compliance",
          "leak_exponent_unstated", "grading_convention_unstated")
PLANT_KEYS = ("archetype", "control", "drive")


# ------------------------------------------------------------------------------------------- one draw's indicators


def indicators(rec: dict) -> dict:
    """{indicator: 0 or 1} of one census.json, plus 'error' (bool). Refuses a record whose summary disagrees with its
    findings (an X finding without summary.X, or the reverse)."""
    s = rec["summary"]
    fs = rec.get("findings") or []
    xs = [f for f in fs if f.get("cls") == "X"]
    if (int(s.get("X", 0)) > 0) != bool(xs):
        raise ValueError(f"{rec.get('cell')} k {rec.get('k')}: summary.X = {s.get('X')} but {len(xs)} X findings")
    out = {"X": int(int(s["X"]) > 0), "X_without_frozen_tag": int(any(f["kind"] != FROZEN_TAG_KIND for f in xs))}
    rows = {(f["channel"], f["kind"]) for f in xs}
    for ch, kd in X_ROWS:
        out[f"row:{ch}:{kd}"] = int((ch, kd) in rows)
    for ch, kd in sorted(rows - set(X_ROWS)):
        out[f"row:other:{ch}:{kd}"] = 1  # a row 5.4.2 does not name: shown, never dropped
    declared = {d.split(":", 1)[1] if ":" in d else d for d in (s.get("declared") or [])}
    for c in STANDING:
        out[f"standing:{c}"] = int(c in declared)
    for c in sorted(declared - set(STANDING)):
        out[f"declared:{c}"] = 1
    out["X_literal"] = int(out["X"] or any(c in declared for c in DAGGER))
    out["error"] = bool(s.get("errors"))
    return out


# --------------------------------------------------------------------------------------------- the estimator


def template_of(cell: str, k: int):
    j = k % K.CELL_N[cell]
    return (cell, j), K.substratum(cell, j, k)


def _mean_var(ys: list):
    """(mean, s2 / n) of one stratum or half; s2 / n is None below 2 draws."""
    n = len(ys)
    m = sum(ys) / n
    if n < 2:
        return m, None
    s2 = sum((y - m) ** 2 for y in ys) / (n - 1)
    return m, s2 / n


def template_term(by_half: dict):
    """(ybar_h, the variance term of 6.4.2, flags) from {half: [values]} (half None for an unsplit template)."""
    halves = {s: v for s, v in by_half.items() if v}
    if None in halves:
        m, v = _mean_var(halves[None])
        return m, v, []
    parts = {s: _mean_var(v) for s, v in sorted(halves.items())}
    flags = [] if len(parts) == 2 else ["half_empty"]
    ybar = sum(m for m, _ in parts.values()) / len(parts)
    if len(parts) == 2 and all(v is not None for _, v in parts.values()):
        return ybar, (parts[0][1] + parts[1][1]) / 4.0, flags
    return ybar, None, flags


def weighted(values: dict) -> dict:
    """values: {(cell, j): {half: [y or d, ...]}} -> P, Var, SE, the normal interval and what is missing."""
    templates = [(c, j) for c, n in K.CELL_N.items() for j in range(n)]
    w = 1.0 / K.N_SLOTS
    p, var = 0.0, 0.0
    missing, no_var, flags = [], [], {}
    for t in templates:
        bh = values.get(t)
        if not bh or not any(bh.values()):
            missing.append(K.stratum_name(*t))
            continue
        m, v, fl = template_term(bh)
        p += w * m
        if v is None:
            no_var.append(K.stratum_name(*t))
        else:
            var += w * w * v
        if fl:
            flags[K.stratum_name(*t)] = fl
    if missing:
        return dict(P=None, why="templates with no usable draw", templates_missing=missing, var=None, se=None,
                    ci95_normal=None, templates_without_variance=no_var, flags=flags)
    out = dict(P=p, templates_missing=[], templates_without_variance=no_var, flags=flags)
    if no_var:
        out.update(var=None, se=None, ci95_normal=None)
    else:
        se = math.sqrt(var)
        out.update(var=var, se=se, ci95_normal=[max(-1.0, p - Z95 * se), min(1.0, p + Z95 * se)])
    return out


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p: twice the binomial(b + c, 1/2) tail at min(b, c), capped at 1."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2.0 * tail)


def _clip01(r: dict) -> dict:
    if r.get("ci95_normal"):
        lo, hi = r["ci95_normal"]
        r["ci95_normal"] = [max(0.0, lo), min(1.0, hi)]
    return r


def estimate(draws: list, no_clean: list = (), versions=(OLD, HEAD)) -> dict:
    """draws: [{version, cell, k, attempt, plant, ind}] (one per version, cell and k). Returns the per-version
    estimates, the per-stratum and per-cell counts (6.4.4) and the paired comparison."""
    names = sorted({n for d in draws for n in d["ind"] if n != "error"})
    by = {}
    for d in draws:
        key = (d["version"], d["cell"], d["k"])
        if key in by:
            raise ValueError(f"draw {key} appears twice")
        by[key] = d
    res = dict(versions=list(versions), indicators=names, per_version={}, paired={})
    for v in versions:
        ds = [d for d in draws if d["version"] == v]
        usable = [d for d in ds if not d["ind"]["error"]]
        errs = [d for d in ds if d["ind"]["error"]]
        pv = dict(n_draws=len(ds), n_errors=len(errs), errors=[[d["cell"], d["k"]] for d in errs],
                  no_clean_draw=sorted([c, k] for vv, c, k in no_clean if vv == v), estimates={},
                  per_stratum={}, per_cell={})
        for n in names:
            def vals(src, fill=None):
                out = {}
                for d in src:
                    t, s = template_of(d["cell"], d["k"])
                    y = d["ind"].get(n, 0) if fill is None or not d["ind"]["error"] else fill
                    out.setdefault(t, {}).setdefault(s, []).append(y)
                return out
            e = _clip01(weighted(vals(usable)))
            e["y"] = sum(d["ind"].get(n, 0) for d in usable)
            e["n"] = len(usable)
            e["P_errors_as_X"] = weighted(vals(ds, 1))["P"] if errs else e["P"]
            e["P_errors_as_not_X"] = weighted(vals(ds, 0))["P"] if errs else e["P"]
            pv["estimates"][n] = e
        for d in ds:
            t, _ = template_of(d["cell"], d["k"])
            for key, tbl in ((K.stratum_name(*t), pv["per_stratum"]), (d["cell"], pv["per_cell"])):
                row = tbl.setdefault(key, dict(n=0, errors=0, X=0, X_without_frozen_tag=0))
                row["n"] += 1
                if d["ind"]["error"]:
                    row["errors"] += 1
                else:
                    row["X"] += d["ind"]["X"]
                    row["X_without_frozen_tag"] += d["ind"]["X_without_frozen_tag"]
        res["per_version"][v] = pv
    a, b = versions
    pairs = sorted({(c, k) for vv, c, k in by if vv == a} & {(c, k) for vv, c, k in by if vv == b})
    usable_pairs = [(c, k) for c, k in pairs if not by[(a, c, k)]["ind"]["error"] and not by[(b, c, k)]["ind"]["error"]]
    res["pairs"] = dict(
        n_pairs=len(pairs), n_usable=len(usable_pairs),
        unpaired=sorted([vv, c, k] for vv, c, k in by if (c, k) not in set(pairs)),
        with_error=sorted([c, k] for c, k in pairs if (c, k) not in set(usable_pairs)),
        plant_differs=sorted([c, k] for c, k in pairs if by[(a, c, k)]["plant"] != by[(b, c, k)]["plant"]),
        attempt_differs=sorted([c, k, by[(a, c, k)]["attempt"], by[(b, c, k)]["attempt"]] for c, k in pairs
                               if by[(a, c, k)]["attempt"] != by[(b, c, k)]["attempt"]))
    for n in names:
        dv, bb, cc = {}, 0, 0
        for c, k in usable_pairs:
            ya, yb = by[(a, c, k)]["ind"].get(n, 0), by[(b, c, k)]["ind"].get(n, 0)
            t, s = template_of(c, k)
            dv.setdefault(t, {}).setdefault(s, []).append(yb - ya)
            bb += int(ya == 1 and yb == 0)
            cc += int(ya == 0 and yb == 1)
        e = weighted(dv)
        pa, pb = res["per_version"][a]["estimates"][n]["P"], res["per_version"][b]["estimates"][n]["P"]
        e["P_difference_of_versions"] = None if pa is None or pb is None else pb - pa
        e["mcnemar"] = dict(n_pairs=len(usable_pairs), b_old_only=bb, c_head_only=cc, p_exact=mcnemar_exact(bb, cc))
        res["paired"][n] = e
    return res


# --------------------------------------------------------------------------------------------- reading the records

CELL_DIR = re.compile(r"^(F\d)_(G-\w+)$")
K_DIR = re.compile(r"^k(\d+)$")
A_DIR = re.compile(r"^a(\d+)$")
NO_CLEAN = "no clean draw"
# census_x.py run logs a k with no clean draw through its _log, into the version folder's timing.jsonl; pairing.jsonl
# gets only its 'ok' rows there (census_x.py draw writes 'no clean draw' rows to a pairing file), so it is a second
# source
NO_CLEAN_LOGS = ("timing.jsonl", "pairing.jsonl")


def scan_root(root: str, versions=(OLD, HEAD)) -> list:
    """The k folders of one records root as [(version, cell, k, folder)], from folder names only: nothing inside a
    k folder is listed or opened here, so the k guard can refuse or skip a k before any of its files is touched."""
    out = []
    for v in versions:
        vd = os.path.join(root, v)
        if not os.path.isdir(vd):
            continue
        for cd in sorted(os.listdir(vd)):
            m = CELL_DIR.match(cd)
            if not m or not os.path.isdir(os.path.join(vd, cd)):
                continue
            cell = f"{m.group(1)}/{m.group(2)}"
            if cell not in K.CELL_N:
                raise ValueError(f"{cd}: not a cell of the test set")
            for kd in sorted(os.listdir(os.path.join(vd, cd))):
                mk = K_DIR.match(kd)
                if mk:
                    out.append((v, cell, int(mk.group(1)), os.path.join(vd, cd, kd)))
    return out


def read_draw(v: str, cell: str, k: int, kdir: str) -> dict:
    """One draw of an admitted k folder: its single attempt folder's census.json, checked against the folder names."""
    ads = [x for x in sorted(os.listdir(kdir)) if A_DIR.match(x)]
    if len(ads) != 1:
        raise ValueError(f"{v}/{cell} k {k}: {len(ads)} attempt folders (one first clean attempt expected)")
    p = os.path.join(kdir, ads[0], "census.json")
    with open(p, encoding="utf-8") as fh:
        rec = json.load(fh)
    if rec.get("cell") != cell or int(rec.get("k", -1)) != k:
        raise ValueError(f"{p}: record names {rec.get('cell')} k {rec.get('k')}")
    if not str(rec.get("version", "")).startswith(v):
        raise ValueError(f"{p}: record version {rec.get('version')} is not {v}")
    return dict(version=v, cell=cell, k=k, attempt=int(A_DIR.match(ads[0]).group(1)),
                plant={x: rec.get(x) for x in PLANT_KEYS}, ind=indicators(rec))


def read_no_clean(root: str, admit, versions=(OLD, HEAD)) -> set:
    """{(version, cell, k)} that a version folder's logs record with no clean draw; admit(cell, k) is the k guard
    (it refuses, or returns False to skip the row). Rows of other statuses are passed over."""
    out = set()
    for v in versions:
        for name in NO_CLEAN_LOGS:
            p = os.path.join(root, v, name)
            if not os.path.exists(p):
                continue
            with open(p, encoding="utf-8") as fh:
                for ln in fh:
                    if not ln.strip():
                        continue
                    r = json.loads(ln)
                    if r.get("status") != NO_CLEAN:
                        continue
                    cell, k = r["cell"], int(r["k"])
                    if cell not in K.CELL_N:
                        raise ValueError(f"{p}: {cell} is not a cell of the test set")
                    if admit(cell, k):
                        out.add((v, cell, k))
    return out


def read_klists(path: str, want_sha256, e3_block=None):
    """The H3a k-list file, after its SHA-256 equals the value passed in (H3a 3.3.5) and every E3-X list names a
    template of the test set and holds only distinct k of the E3 block and of that template. e3_block is for the
    self-test only. Refusals name counts, never a k."""
    if not want_sha256:
        raise ValueError("--klists needs --klists-sha256, the value the jobs files carry (H3a 3.3.5)")
    raw = read_bytes(path)
    got = hashlib.sha256(raw).hexdigest()
    if got != str(want_sha256).lower():
        raise ValueError(f"{path}: SHA-256 {got} is not --klists-sha256 {want_sha256}")
    kl = json.loads(raw)
    lo, hi = K.E3_BLOCK if e3_block is None else e3_block
    templates = {K.stratum_name(c, j): (c, j) for c, n in K.CELL_N.items() for j in range(n)}
    lists = kl.get("e3_x")
    if not isinstance(lists, dict) or not lists:
        raise ValueError(f"{path}: no e3_x lists")
    for name, ks in lists.items():
        if name not in templates:
            raise ValueError(f"{path}: e3_x list {name!r} is not a template of the test set")
        c, j = templates[name]
        bad = sum(1 for k in ks if type(k) is not int or not lo <= k <= hi or k % K.CELL_N[c] != j)
        if bad:
            raise ValueError(f"{path}: e3_x {name}: {bad} k outside the E3 block or not of this template")
        if len(set(ks)) != len(ks):
            raise ValueError(f"{path}: e3_x {name}: a k listed twice")
    return kl, dict(path=os.path.abspath(path), sha256=got, digest=kl.get("digest"))


def load(roots: list, klists_path=None, klists_sha256=None, dev_k_min: int = DEV_K_MIN, e3_block=None):
    """The draws and the no-clean-draw k of the roots, with the k guard applied to folder names before anything of a
    k is opened. Without a k-list file a k below dev_k_min is refused; with one, only the k of each template's E3-X
    list (6.3) are opened, and every other k folder is counted, never opened."""
    info = dict(roots=[os.path.abspath(r) for r in roots], klists=None)
    lists = None
    if klists_path is not None:
        kl, info["klists"] = read_klists(klists_path, klists_sha256, e3_block)
        lists = {name: set(ks) for name, ks in kl["e3_x"].items()}
    elif klists_sha256 is not None:
        raise ValueError("--klists-sha256 without --klists")

    def admit(cell: str, k: int) -> bool:
        if lists is None:
            if k < dev_k_min:
                raise ValueError(f"a census k below {dev_k_min}: reported records need --klists and --klists-sha256 "
                                 f"(6.3, 6.5.9, 3.3.5); nothing of that k was opened")
            return True
        return k in lists.get(K.stratum_name(*template_of(cell, k)[0]), ())

    found = [x for r in roots for x in scan_root(r)]
    if lists is None:
        low = sum(1 for x in found if x[2] < dev_k_min)
        if low:
            raise ValueError(f"{low} k folders below {dev_k_min}: reported records need --klists and --klists-sha256 "
                             f"(6.3, 6.5.9, 3.3.5); nothing in them was listed or opened")
    keep = [x for x in found if admit(x[1], x[2])]
    seen = set()
    for v, c, k, _ in keep:
        if (v, c, k) in seen:
            raise ValueError(f"draw {(v, c, k)} found in two roots")
        seen.add((v, c, k))
    draws = [read_draw(*x) for x in keep]
    no_clean = set()
    for r in roots:
        no_clean |= read_no_clean(r, admit)
    both = seen & no_clean
    if both:
        raise ValueError(f"{len(both)} k with both a draw and a 'no clean draw' row, first {min(both)}")
    no_clean = sorted(no_clean)
    if lists is not None:
        have = seen | set(no_clean)
        missing = sorted([v, name.split("|")[0], k] for name, ks in kl["e3_x"].items() for v in K.VERSIONS
                         for k in ks if (v, name.split("|")[0], k) not in have)
        info.update(not_in_lists=len(found) - len(keep), missing_from_lists=missing)
    return draws, no_clean, info


def summary_text(res: dict, info: dict) -> str:
    out = []
    for v in res["versions"]:
        pv = res["per_version"][v]
        out.append(f"{v}: {pv['n_draws']} draws, {pv['n_errors']} census errors, {len(pv['no_clean_draw'])} k with "
                   f"no clean draw")
        for n in ("X", "X_without_frozen_tag", "X_literal"):
            e = pv["estimates"][n]
            se = "-" if e.get("se") is None else f"{e['se']:.4f}"
            p = "-" if e["P"] is None else f"{e['P']:.4f}"
            out.append(f"  {n}: {e['y']}/{e['n']} draws; weighted P {p}, SE {se}"
                       + (f" (no variance in {len(e['templates_without_variance'])} templates)"
                          if e.get("templates_without_variance") else ""))
    pr = res["pairs"]
    out.append(f"pairs: {pr['n_pairs']} ({pr['n_usable']} usable); plant differs {len(pr['plant_differs'])}; attempt "
               f"differs {len(pr['attempt_differs'])}; unpaired {len(pr['unpaired'])}")
    for n in ("X", "X_without_frozen_tag"):
        e = res["paired"][n]
        mc = e["mcnemar"]
        d = "-" if e["P"] is None else f"{e['P']:+.4f}"
        out.append(f"  {n}: paired difference {res['versions'][1]} - {res['versions'][0]} {d}; "
                   f"McNemar b {mc['b_old_only']}, c {mc['c_head_only']}, exact p {mc['p_exact']:.3g}")
    if info.get("klists"):
        out.append(f"k lists {info['klists']['sha256'][:16]}: {info['not_in_lists']} draws outside the lists left out;"
                   f" {len(info['missing_from_lists'])} listed draws missing")
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------- selftest


def _rec(cell, k, version, x_kinds=(), declared=(), errors=(), plant=("station", None, [False])):
    fs = [dict(check="t", channel=ch, cls="X", input=f"i{n}", kind=kd) for n, (ch, kd) in enumerate(x_kinds)]
    return dict(cell=cell, k=k, attempt=0, version=version + "0" * 33, archetype=plant[0], control=plant[1],
                drive=plant[2], findings=fs,
                summary=dict(X=len(fs), X_channels=sorted({ch for ch, _ in x_kinds}), X_inputs=[],
                             declared=list(declared), errors=list(errors)))


def selftest(tmp=None) -> int:
    import random
    import shutil
    import tempfile

    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    def near(a, b, tol=1e-12):
        return a is not None and b is not None and abs(a - b) <= tol

    def refuses(fn, why, exc=ValueError):
        try:
            fn()
            ok(False, f"must refuse: {why}")
        except exc:
            pass

    # 1. indicators
    tag = ("input_boundary", "frozen_tag_truth_moves")
    i1 = indicators(_rec("F4/G-epa", 11001, OLD, [tag], ["gold_rule:grading_convention_unstated"]))
    ok(i1["X"] == 1 and i1["X_without_frozen_tag"] == 0 and i1[f"row:{tag[0]}:{tag[1]}"] == 1, "frozen-tag-only draw")
    ok(i1["X_literal"] == 1 and i1["standing:grading_convention_unstated"] == 1, "X-literal and a standing class")
    i2 = indicators(_rec("F3/G-ind", 11002, HEAD, [], ["plant_inp:precision_leak", "f4_flip:gray_at_truth"]))
    ok(i2["X"] == 0 and i2["X_literal"] == 0 and i2["standing:precision_leak"] == 1, "precision_leak is no dagger")
    ok(i2["declared:gray_at_truth"] == 1, "the plan's declared classes get their own rows (5.7)")
    i3 = indicators(_rec("F3/G-ind", 11003, HEAD, [("leak", "exact_logged_value_in_document"), ("odd", "new_kind")]))
    ok(i3["X_without_frozen_tag"] == 1 and i3["row:other:odd:new_kind"] == 1, "a row 5.4.2 does not name is shown")
    ok(indicators(_rec("F2/G-ind", 11004, HEAD, errors=["leak:resimulation_failed:x"]))["error"], "census error")
    bad = _rec("F2/G-ind", 11004, HEAD)
    bad["summary"]["X"] = 2
    refuses(lambda: indicators(bad), "summary.X > 0 without an X finding")

    # 2. the weighted mean and variance against a hand calculation
    templates = [(c, j) for c, n in K.CELL_N.items() for j in range(n)]
    rng = random.Random(7)
    vals, hand_p, hand_v = {}, 0.0, 0.0
    for c, j in templates:
        split = K.substratum(c, j, j) is not None
        if split:
            h0 = [rng.randint(0, 1) for _ in range(5)]
            h1 = [rng.randint(0, 1) for _ in range(3)]
            vals[(c, j)] = {0: h0, 1: h1}
            m0, m1 = sum(h0) / 5, sum(h1) / 3
            v0 = sum((y - m0) ** 2 for y in h0) / 4 / 5
            v1 = sum((y - m1) ** 2 for y in h1) / 2 / 3
            hand_p += (m0 + m1) / 2 / 42
            hand_v += (v0 + v1) / 4 / 42 ** 2
        else:
            ys = [rng.randint(0, 1) for _ in range(4)]
            vals[(c, j)] = {None: ys}
            m = sum(ys) / 4
            hand_p += m / 42
            hand_v += sum((y - m) ** 2 for y in ys) / 3 / 4 / 42 ** 2
    w = weighted(vals)
    ok(near(w["P"], hand_p) and near(w["var"], hand_v), f"P and Var by hand: {w['P']} {hand_p}, {w['var']} {hand_v}")
    ok(near(w["ci95_normal"][1] - w["P"], Z95 * math.sqrt(hand_v)), "normal interval half-width")
    ok(len([t for t in templates if K.substratum(t[0], t[1], t[1]) is not None]) == 14, "14 split templates")
    eq = {t: {None: [1, 0, 0, 1]} for t in templates}
    ok(near(weighted(eq)["P"], 0.5), "self-weighting: equal shares give the share")
    one = dict(eq)
    one[("F1/G-ind", 0)] = {0: [1, 1, 1, 1], 1: [0, 0, 0, 0]}
    ok(near(weighted(one)["P"], 0.5), "split template: mean of the halves")
    one[("F1/G-ind", 0)] = {0: [1, 1, 1, 1, 1, 1], 1: [0, 0]}
    ok(near(weighted(one)["P"], 0.5), "split template: halves weigh equally whatever their n")
    gap = dict(eq)
    del gap[("F4/G-epa", 2)]
    ok(weighted(gap)["P"] is None and weighted(gap)["templates_missing"] == ["F4/G-epa|j2"], "a missing template")
    thin = dict(eq)
    thin[("F2/G-ind", 5)] = {None: [1]}
    ok(weighted(thin)["var"] is None and weighted(thin)["templates_without_variance"] == ["F2/G-ind|j5"],
       "fewer than 2 draws: no variance term")
    half = dict(eq)
    half[("F1/G-epa", 3)] = {1: [1, 0]}
    ok(weighted(half)["flags"] == {"F1/G-epa|j3": ["half_empty"]}, "an empty half is flagged")
    ok(K.substratum("F1/G-ind", 0, 11000) == 0 and K.substratum("F3/G-ind", 4, 11004) == 1, "halves as klists")

    # 3. exact McNemar
    ok(near(mcnemar_exact(6, 0), 2 / 64) and near(mcnemar_exact(0, 6), 2 / 64), "McNemar 6:0")
    ok(near(mcnemar_exact(5, 0), 2 / 32) and mcnemar_exact(3, 2) == 1.0 and mcnemar_exact(0, 0) == 1.0, "McNemar")
    ok(near(mcnemar_exact(10, 2), 2 * (1 + 12 + 66) / 4096), "McNemar 10:2")

    # 4. estimate: errors, bounds, pairs, plant and attempt differences
    draws = []
    for c, j in templates:
        n_c = K.CELL_N[c]
        for k in (11000 + j + n_c * i for i in range(4)):  # 11000 is 0 mod 5, 8 and 4; halves get 2 draws each
            for v in (OLD, HEAD):
                x = [("plant_inp", "not_documented_reference")] if v == OLD and k % 3 == 0 else []
                if v == HEAD and k % 7 == 0:
                    x = [tag]
                draws.append(dict(version=v, cell=c, k=k, attempt=0, plant=("station", None),
                                  ind=indicators(_rec(c, k, v, x))))
    ks = {(d["cell"], d["k"]) for d in draws}
    ok(len(ks) == 42 * 4, f"synthetic frame: {len(ks)} draws per version")
    e = estimate(draws)
    pa = e["per_version"][OLD]["estimates"]["X"]
    pb = e["per_version"][HEAD]["estimates"]["X"]
    ok(pa["n"] == pb["n"] == 168 and pa["P"] is not None and pa["var"] is not None, "both versions estimable")
    ok(near(e["paired"]["X"]["P"], pb["P"] - pa["P"], 1e-12), "paired difference = difference of P when all pair")
    b_true = sum(1 for c, k in ks if k % 3 == 0 and k % 7 != 0)
    c_true = sum(1 for c, k in ks if k % 7 == 0 and k % 3 != 0)
    mc = e["paired"]["X"]["mcnemar"]
    ok(mc["b_old_only"] == b_true and mc["c_head_only"] == c_true
       and near(mc["p_exact"], mcnemar_exact(b_true, c_true)), "McNemar counts")
    ok(e["paired"]["X_without_frozen_tag"]["mcnemar"]["c_head_only"] == 0, "HEAD's frozen-tag-only X drop out")
    d2 = [dict(d) for d in draws]
    first = next(i for i, d in enumerate(d2) if d["version"] == OLD)
    d2[first] = dict(d2[first], ind=dict(d2[first]["ind"], error=True))
    e2 = estimate(d2)
    ok(e2["per_version"][OLD]["n_errors"] == 1 and e2["per_version"][OLD]["estimates"]["X"]["n"] == 167,
       "an error draw leaves the denominator")
    ex = e2["per_version"][OLD]["estimates"]["X"]
    ok(near(ex["P_errors_as_X"] - ex["P_errors_as_not_X"], 1 / 168), "bounds: the error draw's weight, (1/42) / 4")
    ok(all(r["n"] == 2 for t in templates if K.substratum(t[0], t[1], t[1]) is not None
           for r in [dict(n=sum(1 for d in draws if d["version"] == OLD and d["cell"] == t[0] and
                                d["k"] % K.CELL_N[t[0]] == t[1] and K.substratum(t[0], t[1], d["k"]) == 0))]),
       "synthetic split templates: 2 draws in each half")
    ok(e2["pairs"]["n_usable"] == 167 and len(e2["pairs"]["with_error"]) == 1, "an error pair leaves the difference")
    d3 = [dict(d) for d in draws if not (d["version"] == HEAD and d["cell"] == "F2/G-ind" and d["k"] % 8 == 1)]
    k_old = [i for i, d in enumerate(d3) if d["version"] == OLD and d["cell"] == "F3/G-ind"][:1]
    d3[k_old[0]] = dict(d3[k_old[0]], plant=("train", "fixed"), attempt=1)
    e3 = estimate(d3)
    ok(len(e3["pairs"]["unpaired"]) == 4 and e3["per_version"][HEAD]["estimates"]["X"]["P"] is None,
       "unpaired draws listed; a version with an empty template has no P")
    ok(len(e3["pairs"]["plant_differs"]) == 1 and len(e3["pairs"]["attempt_differs"]) == 1, "plant and attempt")
    refuses(lambda: estimate(draws + draws[:1]), "a draw given twice")
    ok(set(e["per_version"][OLD]["per_cell"]) == set(K.CELL_N) and sum(
        r["n"] for r in e["per_version"][OLD]["per_stratum"].values()) == 168, "per-cell and per-stratum counts")

    # 5. reading the census layout (as census_x.py run writes it); the k guard on folder names, before any open; the
    #    k-list file's hash and contents; the k-list restriction. The floor and the E3 block are moved into the
    #    development blocks so that no test file carries a reported k
    base = tmp or tempfile.mkdtemp(prefix="xweights-selftest-")
    for sub in ("root", "wrong", "guard", "guardlog", "both"):
        if os.path.exists(os.path.join(base, sub)):
            shutil.rmtree(os.path.join(base, sub))
    root = os.path.join(base, "root")
    dev = [b for b in K.BLOCKS if b["name"] == "dev-census"][0]
    dev_block = (dev["lo"], dev["hi"])

    def put(r, v, cell, k, att, rec):
        d = os.path.join(r, v, cell.replace("/", "_"), f"k{k:05d}", f"a{att:03d}")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "census.json"), "w", encoding="utf-8") as fh:
            fh.write(rec if isinstance(rec, str) else json.dumps(rec))

    def log(r, v, name, rows):
        os.makedirs(os.path.join(r, v), exist_ok=True)
        with open(os.path.join(r, v, name), "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(x) + "\n" for x in rows)

    def klfile(name, lists):
        p = os.path.join(base, name)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(dict(digest="x", e3_x=lists), fh)
        return p, hashlib.sha256(read_bytes(p)).hexdigest()

    def guard_refusal(fn):
        """The k guard's own refusal, not an error from opening a planted file that is not JSON."""
        try:
            fn()
        except json.JSONDecodeError:
            return False
        except ValueError as e:
            return "nothing" in str(e)
        return False

    nc_row = dict(cell="F2/G-ind", k=11005, status=NO_CLEAN, redraws=[])
    for v in (OLD, HEAD):
        put(root, v, "F3/G-ind", 11002, 0, _rec("F3/G-ind", 11002, v, [("gold_rule", "rule_unstated")] if v == OLD
                                                 else []))
        put(root, v, "F1/G-ind", 11003, 0, _rec("F1/G-ind", 11003, v))
        # census_x.py run: 'ok' rows in pairing.jsonl; its log rows of the drawn k (no status) and the k with no
        # clean draw in timing.jsonl
        log(root, v, "pairing.jsonl", [dict(cell=c, k=k, attempt=0, status="ok", version=v)
                                       for c, k in (("F3/G-ind", 11002), ("F1/G-ind", 11003))])
        log(root, v, "timing.jsonl", [dict(cell="F3/G-ind", k=11002, attempt=0, X=1), nc_row,
                                      dict(cell="F1/G-ind", k=11003, attempt=0, X=0)])
    # the second source: a pairing.jsonl 'no clean draw' row, once a repeat of timing.jsonl's and once on its own
    log(root, OLD, "pairing.jsonl", [nc_row, dict(nc_row, k=11013)])
    dr, nc, _ = load([root])
    ok(len(dr) == 4 and {d["k"] for d in dr} == {11002, 11003}, "read the census layout")
    ok(nc == [(OLD, "F2/G-ind", 11005), (OLD, "F2/G-ind", 11013), (HEAD, "F2/G-ind", 11005)],
       f"no-clean-draw k from timing.jsonl, then pairing.jsonl, each once: {nc}")
    ok(sum(d["ind"]["X"] for d in dr) == 1, "indicators read from census.json")
    ok(estimate(dr, nc)["per_version"][OLD]["no_clean_draw"] == [["F2/G-ind", 11005], ["F2/G-ind", 11013]],
       "the no-clean-draw k listed per version (5.9.2)")
    refuses(lambda: load([root, root]), "a draw found in two roots")
    ok(guard_refusal(lambda: load([root], dev_k_min=11003)), "a k folder below the floor without --klists")
    wrong = os.path.join(base, "wrong")
    put(wrong, OLD, "F3/G-ind", 11010, 0, _rec("F3/G-ind", 11010, HEAD))
    refuses(lambda: load([wrong]), "a record whose version is not its folder's")
    both = os.path.join(base, "both")
    put(both, OLD, "F2/G-ind", 11005, 0, _rec("F2/G-ind", 11005, OLD))
    log(both, OLD, "timing.jsonl", [nc_row])
    refuses(lambda: load([both]), "a k with a draw and a 'no clean draw' row")

    # a refused or unlisted k is never opened: its census.json is not JSON, and opening it would raise
    guard = os.path.join(base, "guard")
    put(guard, OLD, "F3/G-ind", 11004, 0, _rec("F3/G-ind", 11004, OLD))
    put(guard, OLD, "F3/G-ind", 11001, 0, "{ not json")
    ok(guard_refusal(lambda: load([guard], dev_k_min=11003)), "a refused k folder: refused before its record opens")
    gp, gsha = klfile("klists-guard.json", {"F3/G-ind|j4": [11004]})
    try:
        gd, _, gi = load([guard], gp, gsha, e3_block=dev_block)
        ok([d["k"] for d in gd] == [11004] and gi["not_in_lists"] == 1, "an unlisted k folder is skipped unopened")
    except json.JSONDecodeError:
        ok(False, "an unlisted k folder was opened")
    guardlog = os.path.join(base, "guardlog")
    log(guardlog, HEAD, "timing.jsonl", [dict(nc_row, k=11001)])
    ok(guard_refusal(lambda: load([guardlog], dev_k_min=11003)), "a log row below the floor without --klists")

    # the k-list file: its SHA-256 as passed in, its k in the E3 block and of their own template
    klp, ksha = klfile("klists.json", {"F3/G-ind|j2": [11002, 11010], "F1/G-ind|j3": [], "F2/G-ind|j5": [11005]})
    dr2, nc2, info = load([root], klp, ksha, e3_block=dev_block)
    ok({(d["cell"], d["k"]) for d in dr2} == {("F3/G-ind", 11002)} and info["not_in_lists"] == 2, "k-list filter")
    ok(info["missing_from_lists"] == [[OLD, "F3/G-ind", 11010], [HEAD, "F3/G-ind", 11010]]
       and nc2 == [(OLD, "F2/G-ind", 11005), (HEAD, "F2/G-ind", 11005)],
       "listed draws missing, and only listed no-clean-draw k kept")
    ok(info["klists"]["sha256"] == ksha, "the k-list hash recorded")
    refuses(lambda: load([root], klp, e3_block=dev_block), "--klists without --klists-sha256")
    refuses(lambda: load([root], klp, "0" * 64, e3_block=dev_block), "a k-list file whose SHA-256 differs")
    refuses(lambda: load([root], klp, ksha), "listed k outside the E3 block (here: development k)")
    refuses(lambda: load([root], *klfile("kl-tpl.json", {"F3/G-ind|j2": [11003]}), e3_block=dev_block),
            "a listed k of another template")
    refuses(lambda: load([root], *klfile("kl-name.json", {"F3/G-ind|j9": [11001]}), e3_block=dev_block),
            "a list that names no template")
    refuses(lambda: load([root], *klfile("kl-twice.json", {"F3/G-ind|j2": [11002, 11002]}), e3_block=dev_block),
            "a k listed twice")
    refuses(lambda: load([root], klists_sha256=ksha), "--klists-sha256 without --klists")

    if fails:
        print(f"xweights selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"xweights selftest: OK (5 groups; klists.py pin {H3A_KLISTS_SHA256[:12]}; 42 templates, 14 split)")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("estimate")
    a.add_argument("--records", action="append", required=True)
    a.add_argument("--klists", default=None)
    a.add_argument("--klists-sha256", default=None, help="required with --klists: the k-list file's SHA-256")
    a.add_argument("--out", default=None)
    a = sp.add_parser("selftest")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "estimate":
        draws, no_clean, info = load(a.records, a.klists, a.klists_sha256)
        res = estimate(draws, no_clean)
        res["inputs"] = info
        print(summary_text(res, info))
        if a.out:
            if os.path.exists(a.out):
                raise SystemExit(f"{a.out} exists: nothing is overwritten")
            with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(res, fh, indent=1, sort_keys=True)
                fh.write("\n")
        return 0
    if a.cmd == "selftest":
        return selftest(a.tmp)
    return 2


if __name__ == "__main__":
    sys.exit(main())
