"""H3b E3c: the eight E3 analyses on the paired subsample (work plan E3c; PREREG-H3B 7.3-7.5; H3a 1.2 item 5).

Standard library only. It reads records and writes only its --out files; it runs nothing. Never run it on sealed
outputs before unsealing (PREREG-H3A 7.7). xweights.py (beside it) is analysis 1 and gives McNemar; outcomes.py gives
the readings of Y, W and Z, AV-min's decision at T_fit 1.25, plant_type and cp().

Two steps.

    assemble  builds E3-DRAWS.jsonl, one row per (version, k), from the sources below. Every source row must name its
              k (and, for labeller records, its version), and every k must be a subsample k or a replacement.
    analyse   runs analyses 2-8 on E3-DRAWS.jsonl, and analysis 1 when census roots and the H3a k-list file are given.

Sources of assemble (schemas assumed from H3a sections 5, 6 and 10, the work plan and the existing scripts; each is
to be confirmed when the real files exist):
    --subsample SUBSAMPLE-H3A.json --subsample-sha256 HEX
                       klists.py subsample's record: 'sub' (the 23 k in order) and 'full_gate_k'. Its SHA-256 must
                       equal the value passed in (as H3a 3.3.5 checks the k lists).
    --scope SCOPE-H3A.jsonl   HEAD's plant fields per k (klists.py scope-extract): k, status, archetype, control,
                       drive, attempt. The only plant fields that decide a drop (6.5.8).
    --replacements R.json     optional: {"replacements": [{"k": K, "replaces": K0}, ...]}, the O21 replacements H3b
                       names (work plan E3d).
    --pairing V=PAIRING.jsonl the census pairing records of version V (5.9.3): k, attempt, status, archetype, control,
                       drive. Repeatable, one per version.
    --census-root ROOT the census layout ROOT/<version>/F3_G-ind/k<k>/a<attempt>/census.json (as xweights.py reads
                       it); only subsample and replacement k folders are opened. Repeatable.
    --screens V=SCREENS.jsonl the screen rows of version V: k (or a path naming k<k>), accepted, rejections,
                       fitcheck_proxy (6.6.1). Repeatable.
    --full V=FULL.jsonl       the full-gate verdicts of version V: k, as_built and corrected, each one of accept,
                       reject, cap, undecided or null (6.6.2-6.6.4). Repeatable.
    --labeller RECORDS.jsonl  labeller records (labeller-record/1; version from draw.version, k from draw.id).
    --avmin V=RESULTS.jsonl   AV-min harness rows of version V (one row per k), each results.jsonl in the job folder
                       avmin_reported.py wrote it to, beside the rows' decision.json folders. Repeatable; v1 has HEAD
                       only (W at 0bc65c2 is stage 2, REPLAN-2026-10-19 item 5).
    --avmin-regrade FILE      avmin_regrade.py's regrade.jsonl over those jobs (--t-fit 1.25 --no-gate-lookup, with
                       --gate-run where a finished full gate gives the tol: PREREG-H3B 6.7). Repeatable; the files'
                       names are not read.
    --avmin-own-t-fit  development only: keep an AV-min row that has no regrade line, at the decide's own T_fit (as
                       e2_analysis.py collect --avmin-own-t-fit).

W is read at T_fit 1.25 (PREREG-H3B 6.4 and 7.2 item 2) by outcomes.at_t_fit, the rule e2_analysis.py's collect and
e4_analysis.py use: a regrade line at 1.25 that reproduces its record gives the decision, its reasons, its tol source
and floor reading; a record with no readings keeps its own decision; OUT_OF_SCOPE stands as written. A row with no
line is awaiting the regrade, and a line at another T_fit, or one that does not reproduce its record, holds the row:
either way the draw's w is null (pending), never the decide's own decision, and w_left says why.

E3-DRAWS.jsonl row: version, k, pos (1-23 in the subsample order, null for a replacement), replaces (k or null),
type (plant_type of the scope fields), kept (type in KEPT_TYPES), scope_plant, pair_plant, pair_attempt, x
(xweights.indicators of census.json, or null), z (outcomes.z_reading, or null), y (outcomes.y_reading, or null), w
(outcomes.w_reading at T_fit 1.25, or null), w_left (why an AV-min row was left out, or null), full ({as_built,
corrected}, or null), full_gate (k on the full-gate list).

The draw sets. "subsample": the 23 k as H3a fixed them, every plant type. "kept": the subsample k of the kept plant
types (OD29) plus the O21 replacements. OD29's exclusions bind AV-min's own measurements only (OWNER-1, approved
2026-10-19; PREREG-H3B 6.6 item 5 and 7.1 item 3): a drop leaves the W analyses only, and dropped k stay in the X, Y
and Z tables. So W is analysed on "kept"; X, Y and Z on "subsample", with Y on "kept" beside it. PRIMARY_SET says which
set is primary for each indicator.

The analyses (rules are drafts until the H3b freeze):
1. X per version with H3a 6.4's weights: xweights.py estimate on the census roots and the H3a k-list file.
2. Exact McNemar for Y, Z and W on the paired draws: b = 1 at 0bc65c2 only, c = 1 at HEAD only, two-sided exact p
   (xweights.mcnemar_exact). Y is interior; Y pooled with the boundary cases is given beside, labelled as pooling. A
   pair with an unknown side (no record, a void Y, a W that is not ACCEPT or REJECT) is listed, not counted.
3. Y by Z per version (Y's groups by accept, reject, pending), and the Y-and-Z count: Y interior and the screen
   accepts (OD24: Z is the screen). Beside it, on the full-gate draws, Y interior and the full gate accepts, as built
   and corrected.
4. Prevalence per version with cp() intervals: Y interior among all usable draws and among screen-accepted draws;
   the boundary row; the pooled row (labelled); bounds with void counted as Y and as not Y (as H3a 5.9.1 bounds
   census errors); rescued_by_leak and budget-bound counts (Y is a lower bound where the budget binds, OD25). Also
   Z's acceptance share and W's REJECT share (BAND_DEPENDENT and MARGIN_DEPENDENT apart).
5. X by Y per version: census X (and X without the frozen-command-tag row) by Y's groups.
6. W against Y per version: AV-min's outcome by Y's groups; W's REJECT share among Y interior (sensitivity) and
   among not Y (false rejection), each with cp(); the boundary row; the reading without R2b-only rejections (OD22);
   the k whose AV-min row awaits the regrade at T_fit 1.25 or is held (pending in the table).
7. The screen against the full gate per version, on the full-gate draws: Z by the as-built verdict and Z by the
   corrected verdict (6.6.2), with agreement counts; caps and undecided verdicts listed.
8. The pairing check of 5.9.3: pairs whose plant differs between the versions' pairing records, k whose 0bc65c2
   plant differs from HEAD's scope record, HEAD pairing records that differ from the scope record, attempts that
   differ, and k with a version missing.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"h3b_{name}", os.path.join(HERE, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OC = _load("outcomes")
XW = _load("xweights")

OLD, HEAD = OC.VERSIONS
CELL = "F3/G-ind"  # H3a 6.5.1: the subsample frame
SETS = ("kept", "subsample")
PRIMARY_SET = {"Y": "subsample", "W": "kept", "Z": "subsample", "X": "subsample"}  # OWNER-1: Y on all 23 k
PLANT_KEYS = ("archetype", "control", "drive")
FULL_VERDICTS = ("accept", "reject", "cap", "undecided")
Y_GROUPS = ("Y", "boundary", "not_Y", "void", "pending")


# ---------------------------------------------------------------------------------------------------- assemble


def _sha(path: str) -> tuple:
    with open(path, "rb") as fh:
        raw = fh.read()
    return raw, hashlib.sha256(raw).hexdigest()


def read_subsample(path: str, want_sha256: str) -> dict:
    if not want_sha256:
        raise ValueError("--subsample needs --subsample-sha256")
    raw, got = _sha(path)
    if got != str(want_sha256).lower():
        raise ValueError(f"{path}: SHA-256 {got} is not --subsample-sha256 {want_sha256}")
    s = json.loads(raw)
    if s.get("status") != "ok" or not isinstance(s.get("sub"), list) or not s["sub"]:
        raise ValueError(f"{path}: not a complete subsample record (status {s.get('status')!r})")
    if len(set(s["sub"])) != len(s["sub"]) or any(k not in s["sub"] for k in s.get("full_gate_k") or []):
        raise ValueError(f"{path}: a k listed twice, or a full-gate k outside the subsample")
    return {"sub": [int(k) for k in s["sub"]], "full_gate_k": [int(k) for k in s.get("full_gate_k") or []],
            "sha256": got, "path": os.path.abspath(path)}


def _by_version(specs) -> dict:
    """{version: [path, ...]} from V=PATH arguments; V must be one of the two versions."""
    out = {}
    for s in specs or ():
        v, _, p = s.partition("=")
        if v not in OC.VERSIONS or not p:
            raise ValueError(f"{s!r}: expected VERSION=PATH with VERSION one of {OC.VERSIONS}")
        out.setdefault(v, []).append(p)
    return out


def _row_k(r: dict):
    return int(r["k"]) if r.get("k") is not None else OC.k_of(r.get("path") or r.get("id"))


def _put(store: dict, key, val, what: str) -> None:
    if key in store:
        raise ValueError(f"{what}: two rows for {key[0]} k{key[1]}")
    store[key] = val


def _full_verdict(v):
    if v is None:
        return None
    s = str(v).lower()
    s = "cap" if "cap" in s else s
    if s not in FULL_VERDICTS:
        raise ValueError(f"full-gate verdict {v!r} is not one of {FULL_VERDICTS} or null")
    return s


def assemble(sub: dict, scope_rows: list, replacements=(), pairing=None, census_roots=(), screens=None, full=None,
             lab_records=(), avmin=None, avmin_regrade=(), avmin_own_t_fit: bool = False) -> list:
    pairing, screens, full, avmin = pairing or {}, screens or {}, full or {}, avmin or {}
    reps = {int(r["k"]): int(r["replaces"]) for r in replacements}
    if set(reps) & set(sub["sub"]) or any(k0 not in sub["sub"] for k0 in reps.values()):
        raise ValueError("a replacement k is a subsample k, or replaces a k outside the subsample")
    ks = list(sub["sub"]) + list(reps)
    want = set(ks)
    scope = {}
    for r in scope_rows:
        if r.get("cell", CELL) == CELL and int(r["k"]) in want:
            _put(scope, ("scope", int(r["k"])), {x: r.get(x) for x in PLANT_KEYS + ("status", "attempt")}, "scope")
    missing = [k for k in ks if ("scope", k) not in scope]
    if missing:
        raise ValueError(f"{len(missing)} subsample or replacement k have no scope record")

    def keep(k, what):
        if k is None or k not in want:
            raise ValueError(f"{what}: a row whose k is not a subsample or replacement k")
        return k

    pair, scr, fv, ys, ws = {}, {}, {}, {}, {}
    for v, paths in pairing.items():
        for p in paths:
            for r in OC.read_jsonl(p):
                if r.get("cell", CELL) == CELL and int(r["k"]) in want:
                    _put(pair, (v, int(r["k"])), r, "pairing")
    for v, paths in screens.items():
        for p in paths:
            for r in OC.read_jsonl(p):
                _put(scr, (v, keep(_row_k(r), "screens")), OC.z_reading(r), "screens")
    for v, paths in full.items():
        for p in paths:
            for r in OC.read_jsonl(p):
                _put(fv, (v, keep(_row_k(r), "full gate")), {"as_built": _full_verdict(r.get("as_built")),
                                                             "corrected": _full_verdict(r.get("corrected"))}, "full")
    for rec in lab_records:
        y = OC.y_reading(rec)
        if y["version"] not in OC.VERSIONS:
            raise ValueError(f"labeller record {y['id']}: version {y['version']!r} is neither E3 version")
        _put(ys, (y["version"], keep(y["k"], "labeller")), y, "labeller")
    wl = {}  # (version, k): why the AV-min row was left out (not at T_fit 1.25)
    for v, paths in avmin.items():
        rows_v, left_v, _ = OC.read_avmin(paths, avmin_regrade, avmin_own_t_fit)
        for r in rows_v:
            w = OC.w_reading(r)
            key = (v, keep(w["k"], "AV-min"))
            if key in wl:
                raise ValueError(f"AV-min: two rows for {v} k{key[1]}")
            _put(ws, key, w, "AV-min")
        for x in left_v:
            key = (v, keep(x["k"], "AV-min"))
            if key in ws:
                raise ValueError(f"AV-min: two rows for {v} k{key[1]}")
            _put(wl, key, x["why"], "AV-min")
    xs = {}
    for root in census_roots:
        for v, cell, k, kdir in XW.scan_root(root):  # folder names only; nothing of another k is opened
            if cell != CELL or k not in want:
                continue
            d = XW.read_draw(v, cell, k, kdir)
            _put(xs, (v, k), d, "census")
    rows = []
    for k in ks:
        sp = scope[("scope", k)]
        t = OC.plant_type(sp) if sp.get("status") == "ok" else None
        for v in OC.VERSIONS:
            pr = pair.get((v, k))
            xd = xs.get((v, k))
            rows.append({"version": v, "k": k, "pos": sub["sub"].index(k) + 1 if k in sub["sub"] else None,
                         "replaces": reps.get(k), "type": t, "kept": t in OC.KEPT_TYPES,
                         "scope_plant": {x: sp.get(x) for x in PLANT_KEYS}, "scope_attempt": sp.get("attempt"),
                         "pair_plant": None if pr is None else {x: pr.get(x) for x in PLANT_KEYS},
                         "pair_attempt": None if pr is None else pr.get("attempt"),
                         "x": None if xd is None else xd["ind"], "x_attempt": None if xd is None else xd["attempt"],
                         "z": scr.get((v, k)), "y": ys.get((v, k)), "w": ws.get((v, k)), "w_left": wl.get((v, k)),
                         "full": fv.get((v, k)), "full_gate": k in sub["full_gate_k"]})
    return rows


# ---------------------------------------------------------------------------------------------------- indicators


def ind_z(r):
    return None if r["z"] is None else r["z"]["z"]


def ind_y(r):
    return None if r["y"] is None or r["y"]["group"] == "void" else int(r["y"]["group"] == "Y")


def ind_y_pooled(r):
    return None if r["y"] is None or r["y"]["group"] == "void" else int(r["y"]["group"] in ("Y", "boundary"))


def ind_w(r):
    return None if r["w"] is None else r["w"]["w"]


def ind_w_r2b_free(r):
    return None if r["w"] is None or r["w"]["w"] is None else int(r["w"]["w"] == 1 and not r["w"]["r2b_only"])


def ind_x(r):
    return None if r["x"] is None or r["x"]["error"] else r["x"]["X"]


def y_group(r) -> str:
    return "pending" if r["y"] is None else r["y"]["group"]


def in_set(r, s: str) -> bool:
    return r["pos"] is not None if s == "subsample" else r["kept"] or r["replaces"] is not None


# ----------------------------------------------------------------------------------------------- the analyses


def mcnemar(rows: list, ind, s: str) -> dict:
    by = {(r["version"], r["k"]): r for r in rows if in_set(r, s)}
    ks = sorted({k for _, k in by})
    b = c = n11 = n00 = 0
    missing = []
    for k in ks:
        a, h = by.get((OLD, k)), by.get((HEAD, k))
        va, vh = (None if a is None else ind(a)), (None if h is None else ind(h))
        if va is None or vh is None:
            missing.append(k)
            continue
        b += int(va == 1 and vh == 0)
        c += int(va == 0 and vh == 1)
        n11 += int(va == vh == 1)
        n00 += int(va == vh == 0)
    return {"set": s, "n_pairs": b + c + n11 + n00, "both_1": n11, "both_0": n00, "b_old_only": b, "c_head_only": c,
            "p_exact": XW.mcnemar_exact(b, c), "not_paired": missing}


def a2_mcnemar(rows: list) -> dict:
    out = {}
    for name, ind, sets in (("Y", ind_y, SETS), ("Y_pooled_with_boundary (pooling)", ind_y_pooled, SETS),
                            ("Z", ind_z, SETS), ("W", ind_w, ("kept",)),
                            ("W_without_R2b_only", ind_w_r2b_free, ("kept",))):
        out[name] = {s: mcnemar(rows, ind, s) for s in sets}
    w = out["W"]["kept"]
    if w["n_pairs"] == 0:
        w["note"] = "no pair: W at 0bc65c2 is stage 2 (REPLAN-2026-10-19 item 5)"
    return out


def _table(rows: list, row_of, col_of, rows_keys, cols_keys) -> dict:
    t = {a: {b: 0 for b in cols_keys} for a in rows_keys}
    for r in rows:
        t[row_of(r)][col_of(r)] += 1
    return t


def _z_col(r) -> str:
    return "pending" if r["z"] is None else ("accept" if r["z"]["z"] else "reject")


def a3_y_by_z(rows: list) -> dict:
    out = {}
    for s in SETS:
        for v in OC.VERSIONS:
            rs = [r for r in rows if r["version"] == v and in_set(r, s)]
            fg = [r for r in rs if r["full_gate"] and r["full"] is not None]
            out[f"{s}/{v}"] = {
                "table": _table(rs, y_group, _z_col, Y_GROUPS, ("accept", "reject", "pending")),
                "Y_and_Z": sum(1 for r in rs if y_group(r) == "Y" and ind_z(r) == 1),
                "boundary_and_Z": sum(1 for r in rs if y_group(r) == "boundary" and ind_z(r) == 1),
                "full_gate_draws": len(fg),
                "Y_and_full_as_built_accept": sum(1 for r in fg if y_group(r) == "Y" and r["full"]["as_built"] ==
                                                  "accept"),
                "Y_and_full_corrected_accept": sum(1 for r in fg if y_group(r) == "Y" and r["full"]["corrected"] ==
                                                   "accept")}
    return out


def _prev(rs: list) -> dict:
    g = {x: sum(1 for r in rs if y_group(r) == x) for x in Y_GROUPS}
    n = g["Y"] + g["boundary"] + g["not_Y"]
    out = {"groups": g, "Y": OC.rate(g["Y"], n), "boundary": OC.rate(g["boundary"], n),
           "pooled_Y_or_boundary (pooling)": OC.rate(g["Y"] + g["boundary"], n),
           "bound_void_as_Y": OC.rate(g["Y"] + g["void"], n + g["void"]) if g["void"] else None,
           "bound_void_as_not_Y": OC.rate(g["Y"], n + g["void"]) if g["void"] else None,
           "rescued_by_leak": sum(1 for r in rs if r["y"] is not None and r["y"]["rescued_by_leak"]),
           "budget_bound_not_Y": sum(1 for r in rs if r["y"] is not None and r["y"]["budget_bound"]
                                     and r["y"]["group"] != "Y")}
    return out


def a4_prevalence(rows: list) -> dict:
    out = {}
    for s in SETS:
        for v in OC.VERSIONS:
            rs = [r for r in rows if r["version"] == v and in_set(r, s)]
            zs = [r for r in rs if ind_z(r) is not None]
            wd = {d: sum(1 for r in rs if r["w"] is not None and r["w"]["decision"] == d) for d in OC.W_DECISIONS}
            wn = sum(wd[d] for d in ("ACCEPT", "REJECT") + OC.W_APART)
            out[f"{s}/{v}"] = {"all_draws": _prev(rs), "screen_accepted": _prev([r for r in zs if ind_z(r) == 1]),
                               "Z_accept": OC.rate(sum(ind_z(r) for r in zs), len(zs)),
                               "W": {"decisions": wd, "reject": OC.rate(wd["REJECT"], wn),
                                     "pending": sum(1 for r in rs if r["w"] is None)}}
    return out


def _x_row(r) -> str:
    if r["x"] is None:
        return "pending"
    return "error" if r["x"]["error"] else ("X" if r["x"]["X"] else "not X")


def _x_row_nft(r) -> str:
    if r["x"] is None or r["x"]["error"]:
        return _x_row(r)
    return "X" if r["x"]["X_without_frozen_tag"] else "not X"


def a5_x_by_y(rows: list) -> dict:
    out = {}
    for s in SETS:
        for v in OC.VERSIONS:
            rs = [r for r in rows if r["version"] == v and in_set(r, s)]
            keys = ("X", "not X", "error", "pending")
            out[f"{s}/{v}"] = {"X": _table(rs, _x_row, y_group, keys, Y_GROUPS),
                               "X_without_frozen_tag": _table(rs, _x_row_nft, y_group, keys, Y_GROUPS)}
    return out


def a6_w_against_y(rows: list) -> dict:
    out = {}
    for v in OC.VERSIONS:
        rs = [r for r in rows if r["version"] == v and in_set(r, "kept")]
        dec = ("pending",) + OC.W_DECISIONS
        tab = _table(rs, lambda r: "pending" if r["w"] is None else r["w"]["decision"], y_group, dec, Y_GROUPS)

        def share(group, ind, rs=rs):
            xs = [ind(r) for r in rs if y_group(r) == group and ind(r) is not None]
            return OC.rate(sum(xs), len(xs))
        out[v] = {"table": tab, "reject_among_Y (sensitivity)": share("Y", ind_w),
                  "reject_among_not_Y (false rejection)": share("not_Y", ind_w),
                  "reject_among_boundary": share("boundary", ind_w),
                  "without_R2b_only": {"among_Y": share("Y", ind_w_r2b_free),
                                       "among_not_Y": share("not_Y", ind_w_r2b_free)},
                  "provisional_R2b": sum(1 for r in rs if r["w"] is not None and r["w"]["provisional_R2b"]),
                  "accepted_under_grader_tol": sum(1 for r in rs if r["w"] is not None
                                                   and r["w"]["accepted_under_grader_tol"]),
                  "awaiting_regrade": sorted(r["k"] for r in rs if r.get("w_left") == OC.AWAITING),
                  "held": [[r["k"], r["w_left"]] for r in sorted(rs, key=lambda r: r["k"])
                           if r.get("w_left") not in (None, OC.AWAITING)]}
        if not any(r["w"] is not None for r in rs):
            out[v]["note"] = ("no W at T_fit 1.25 yet: every AV-min row awaits the regrade or is held"
                              if any(r.get("w_left") for r in rs) else
                              "no W record" + (": stage 2 (REPLAN-2026-10-19 item 5)" if v == OLD else ""))
    return out


def a7_screen_vs_full(rows: list) -> dict:
    out = {}
    cols = ("accept", "reject", "cap", "undecided", "pending")
    for v in OC.VERSIONS:
        fg = [r for r in rows if r["version"] == v and r["full_gate"]]
        res = {"full_gate_draws": len(fg)}
        for which in ("as_built", "corrected"):
            def col(r, which=which):
                return "pending" if r["full"] is None or r["full"][which] is None else r["full"][which]
            tab = _table(fg, _z_col, col, ("accept", "reject", "pending"), cols)
            agree = tab["accept"]["accept"] + tab["reject"]["reject"]
            decided = sum(tab[a][b] for a in ("accept", "reject") for b in ("accept", "reject"))
            res[which] = {"table": tab, "agree": agree, "decided": decided,
                          "screen_accepts_gate_rejects": tab["accept"]["reject"],
                          "screen_rejects_gate_accepts": tab["reject"]["accept"],
                          "no_verdict": [r["k"] for r in fg if col(r) in ("cap", "undecided")]}
        out[v] = res
    return out


def a8_pairing(rows: list) -> dict:
    by = {(r["version"], r["k"]): r for r in rows}
    ks = sorted({k for _, k in by})
    out = {"plant_differs_between_versions": [], "old_plant_differs_from_scope": [],
           "head_pairing_differs_from_scope": [], "attempt_differs": [], "pairing_missing": [],
           "census_attempt_differs_from_pairing": []}
    for k in ks:
        a, h = by[(OLD, k)], by[(HEAD, k)]
        if a["pair_plant"] is None or h["pair_plant"] is None:
            out["pairing_missing"].append([v for v, r in ((OLD, a), (HEAD, h)) if r["pair_plant"] is None] + [k])
        if a["pair_plant"] is not None and h["pair_plant"] is not None and a["pair_plant"] != h["pair_plant"]:
            out["plant_differs_between_versions"].append(k)
        if a["pair_plant"] is not None and a["pair_plant"] != a["scope_plant"]:
            out["old_plant_differs_from_scope"].append(k)
        if h["pair_plant"] is not None and h["pair_plant"] != h["scope_plant"]:
            out["head_pairing_differs_from_scope"].append(k)
        if None not in (a["pair_attempt"], h["pair_attempt"]) and a["pair_attempt"] != h["pair_attempt"]:
            out["attempt_differs"].append([k, a["pair_attempt"], h["pair_attempt"]])
        for r in (a, h):
            if None not in (r["x_attempt"], r["pair_attempt"]) and r["x_attempt"] != r["pair_attempt"]:
                out["census_attempt_differs_from_pairing"].append([r["version"], k])
    out["n_k"] = len(ks)
    return out


def a1_x_weights(census_roots, klists, klists_sha256) -> dict:
    if not census_roots:
        return {"note": "no census roots given"}
    draws, no_clean, info = XW.load(list(census_roots), klists, klists_sha256)
    res = XW.estimate(draws, no_clean)
    res["inputs"] = info
    return res


def analyse(rows: list, census_roots=(), klists=None, klists_sha256=None) -> dict:
    seen = set()
    for r in rows:
        key = (r["version"], r["k"])
        if key in seen or r["version"] not in OC.VERSIONS:
            raise ValueError(f"E3 rows: {key} twice, or a version that is not an E3 version")
        seen.add(key)
    return {"primary_set": PRIMARY_SET,
            "sets": {s: sorted({r["k"] for r in rows if in_set(r, s)}) for s in SETS},
            "dropped": sorted({r["k"] for r in rows if r["pos"] is not None and not r["kept"]}),
            "1_x_weights": a1_x_weights(census_roots, klists, klists_sha256),
            "2_mcnemar": a2_mcnemar(rows), "3_y_by_z": a3_y_by_z(rows), "4_prevalence": a4_prevalence(rows),
            "5_x_by_y": a5_x_by_y(rows), "6_w_against_y": a6_w_against_y(rows),
            "7_screen_vs_full_gate": a7_screen_vs_full(rows), "8_pairing": a8_pairing(rows)}


def _r(x) -> str:
    if x is None or x["share"] is None:
        return "-"
    return f"{x['k']}/{x['n']} [{100 * x['ci95_cp'][0]:.1f}, {100 * x['ci95_cp'][1]:.1f}] %"


def summary_text(res: dict) -> str:
    out = [f"E3: sets {({s: len(v) for s, v in res['sets'].items()})}; dropped {res['dropped']}"]
    for name, by in res["2_mcnemar"].items():
        for s, m in by.items():
            out.append(f"  McNemar {name} ({s}): {m['n_pairs']} pairs, b {m['b_old_only']}, c {m['c_head_only']}, "
                       f"p {m['p_exact']:.3g}; not paired {len(m['not_paired'])}")
    for key, p in res["4_prevalence"].items():
        out.append(f"  {key}: Y {_r(p['all_draws']['Y'])}; among screen-accepted {_r(p['screen_accepted']['Y'])}; "
                   f"boundary {_r(p['all_draws']['boundary'])}; Y and Z {res['3_y_by_z'][key]['Y_and_Z']}")
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------- selftest


def _lab(v, k, row):
    vi = "non_identifiable" if row in OC.LABELS else row
    s = {"documented": {"overrides": dict(OC.Y_OVERRIDES), "open_rows": OC.Y_OPEN_ROWS},
         "class_V_int": {"power_0.10": "absorbed" if row == "void" else vi},
         "class": {"power_0.10": "void" if row == "void" else vi},
         "labels": {"primary/power_0.10:hi": row} if row in OC.LABELS else {},
         "budget": {"exhausted": row == "absorbed"}}
    return {"schema": "labeller-record/1", "draw": {"id": f"{v}/e3/census_f3_g-ind_k{k}_a000", "version": v},
            "settings": {"documented": s}}


def selftest(tmp=None) -> int:
    import shutil
    import tempfile

    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    def refuses(fn, why):
        try:
            fn()
            ok(False, f"must refuse: {why}")
        except (ValueError, OC.Refused):
            pass

    base = tmp or tempfile.mkdtemp(prefix="e3-selftest-")
    if os.path.exists(os.path.join(base, "e3")):
        shutil.rmtree(os.path.join(base, "e3"))
    d = os.path.join(base, "e3")
    os.makedirs(d)

    def wj(name, obj):
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf-8") as fh:
            if isinstance(obj, list):
                fh.writelines(json.dumps(x) + "\n" for x in obj)
            else:
                json.dump(obj, fh)
        return p

    # fake subsample (development k only): 8 k; types: 11000 all-drive station (kept), 11002 DOL vf train (kept),
    # 11003 mixed station (dropped), 11006 DOL fixed train (dropped), 11008, 11010, 11011, 11016 kept
    plants = {11000: ("station", None, [True, True]), 11002: ("train", "valve_flow", [False]),
              11003: ("station", None, [True, False]), 11006: ("train", "fixed", [False]),
              11008: ("station", None, [True]), 11010: ("train", "valve_flow", [False]),
              11011: ("station", None, [True, True]), 11016: ("station", None, [True]),
              11024: ("station", None, [True, True]), 11026: ("train", "valve_flow", [False])}
    sub_k = [11000, 11002, 11003, 11006, 11008, 11010, 11011, 11016]
    sp = wj("SUBSAMPLE.json", {"status": "ok", "sub": sub_k, "full_gate_k": [11000, 11002, 11008, 11010, 11016]})
    _, ssha = _sha(sp)
    scope = [{"cell": CELL, "k": k, "attempt": 0, "status": "ok", "archetype": a, "control": c, "drive": dr}
             for k, (a, c, dr) in plants.items()]
    reps = [{"k": 11024, "replaces": 11003}, {"k": 11026, "replaces": 11006}]
    pairing = {v: [dict(r) for r in scope] for v in OC.VERSIONS}
    pairing[OLD][4] = dict(pairing[OLD][4], drive=[False])  # k11008 drew another plant at 0bc65c2
    pairing[OLD][5] = dict(pairing[OLD][5], attempt=1)  # k11010: another attempt at 0bc65c2
    # census X: X at 0bc65c2 on 11000, 11002, 11008; at HEAD on 11002 (frozen-tag only)
    tag = ("input_boundary", "frozen_tag_truth_moves")
    croot = os.path.join(d, "census")
    for v in OC.VERSIONS:
        for k in plants:
            x = []
            if v == OLD and k in (11000, 11002, 11008):
                x = [("plant_inp", "not_documented_reference")]
            if v == HEAD and k == 11002:
                x = [tag]
            att = pairing[v][list(plants).index(k)]["attempt"]
            kd = os.path.join(croot, v, "F3_G-ind", f"k{k:05d}", f"a{att:03d}")
            os.makedirs(kd)
            with open(os.path.join(kd, "census.json"), "w", encoding="utf-8") as fh:
                json.dump(XW._rec(CELL, k, v, x, errors=["e"] if (v, k) == (HEAD, 11016) else ()), fh)
    # screens: 0bc65c2 accepts all but 11003; HEAD accepts 11000, 11002, 11003, 11024
    scr = {OLD: [{"k": k, "accepted": k != 11003, "rejections": []} for k in plants],
           HEAD: [{"path": f"x\\k{k}\\a000", "accepted": k in (11000, 11002, 11003, 11024), "rejections": []}
                  for k in plants]}
    full = {OLD: [{"k": 11000, "as_built": "accept", "corrected": "accept"},
                  {"k": 11002, "as_built": "reject", "corrected": "accept"},
                  {"k": 11008, "as_built": "accept", "corrected": None},
                  {"k": 11010, "as_built": "no verdict (cap)", "corrected": None}],
            HEAD: [{"k": 11000, "as_built": "accept", "corrected": "accept"},
                   {"k": 11002, "as_built": "reject", "corrected": "reject"}]}
    # Y: 0bc65c2 interior on 11000, 11002, 11008, 11010, threshold tie on 11011, void on 11016;
    #    HEAD interior on 11002, absorbed elsewhere; 11024 and 11026 HEAD only; 11003 at both
    lab = [_lab(OLD, k, "interior") for k in (11000, 11002, 11008, 11010)] + [
        _lab(OLD, 11011, "threshold_tie"), _lab(OLD, 11016, "void"), _lab(OLD, 11003, "interior"),
        _lab(OLD, 11006, "absorbed")]
    lab += [_lab(HEAD, k, "interior" if k == 11002 else "absorbed") for k in plants]
    lab += [_lab(OLD, 11024, "absorbed")]
    av = [{"id": f"cal/k{k}", "k": k, "decision": dec, "reasons": rs} for k, dec, rs in (
        (11000, "REJECT", [{"rule": "R2b"}]), (11002, "REJECT", [{"rule": "R2m"}]), (11008, "ACCEPT", []),
        (11010, "BAND_DEPENDENT", [{"rule": "R2b"}]), (11011, "ACCEPT", []), (11016, "REJECT", [{"rule": "R3"}]),
        (11024, "ACCEPT", []), (11026, "REJECT", [{"rule": "R2m", "borderline": True}]))]
    paths = {"pair": {v: [wj(f"pair-{v}.jsonl", pairing[v])] for v in OC.VERSIONS},
             "scr": {v: [wj(f"scr-{v}.jsonl", scr[v])] for v in OC.VERSIONS},
             "full": {v: [wj(f"full-{v}.jsonl", full[v])] for v in OC.VERSIONS},
             "av": {HEAD: [wj("av-head.jsonl", av)]}}

    def rgl(r, applied=1.25, rep=True, dec=None, reasons=None):
        return {"id": r["id"], "k": r["k"], "decision_json": OC.decision_json(d, r), "reproduces": rep,
                "t_fit": {"record": 1.5, "applied": applied}, "tol": {"source": "record"},
                "regraded": {"decision": dec or r["decision"], "reasons": r["reasons"] if reasons is None else reasons}}
    # W at T_fit 1.25: every row's regrade line reproduces it and keeps its decision
    regrade = wj("regrade.jsonl", [rgl(r) for r in av])
    sub = read_subsample(sp, ssha)
    rows = assemble(sub, scope, reps, paths["pair"], [croot], paths["scr"], paths["full"], lab, paths["av"],
                    [regrade])
    ok(len(rows) == 20, f"assembled rows: {len(rows)}")
    ok({r["w"]["t_fit_source"] for r in rows if r["w"] is not None} == {"regrade at T_fit 1.25"}
       and not any(r["w_left"] for r in rows), "W read at T_fit 1.25 from the regrade lines")
    res = analyse(rows)
    ok(res["primary_set"] == {"Y": "subsample", "W": "kept", "Z": "subsample", "X": "subsample"},
       f"primary sets (OWNER-1: Y on all 23 k, W on the kept types): {res['primary_set']}")
    ok(res["sets"]["kept"] == [11000, 11002, 11008, 11010, 11011, 11016, 11024, 11026]
       and res["sets"]["subsample"] == sub_k and res["dropped"] == [11003, 11006], f"sets {res['sets']}")
    m = res["2_mcnemar"]
    # Y on kept (beside the primary subsample): pairs (old, head): 11000 (1,0) 11002 (1,1) 11008 (1,0) 11010 (1,0)
    # 11011 (0,0) 11016 void -> not paired; 11024 (0, 0); 11026 old missing -> not paired
    y = m["Y"]["kept"]
    ok((y["n_pairs"], y["b_old_only"], y["c_head_only"], y["both_1"]) == (6, 3, 0, 1) and y["not_paired"] == [
        11016, 11026], f"McNemar Y kept {y}")
    ok(abs(y["p_exact"] - 0.25) < 1e-12, "McNemar 3:0 gives p 0.25")
    ok(m["Y_pooled_with_boundary (pooling)"]["kept"]["b_old_only"] == 4, "pooled Y: the threshold tie joins")
    ys = m["Y"]["subsample"]
    ok(ys["n_pairs"] == 7 and ys["b_old_only"] == 4, f"McNemar Y on the subsample (primary) {ys}")
    z = m["Z"]["subsample"]
    ok((z["b_old_only"], z["c_head_only"], z["both_1"]) == (5, 1, 2), f"McNemar Z {z}")
    ok(m["W"]["kept"]["n_pairs"] == 0 and "stage 2" in m["W"]["kept"]["note"], "W at 0bc65c2 is stage 2")
    yz = res["3_y_by_z"]
    ok(yz[f"subsample/{OLD}"]["Y_and_Z"] == 4 and yz[f"subsample/{HEAD}"]["Y_and_Z"] == 1, "the Y-and-Z count")
    ok(yz[f"kept/{OLD}"]["boundary_and_Z"] == 1, "a boundary case with Z, apart")
    ok(yz[f"subsample/{OLD}"]["Y_and_full_as_built_accept"] == 2
       and yz[f"subsample/{OLD}"]["Y_and_full_corrected_accept"] == 2, "Y with the full gate's verdicts")
    ok(yz[f"subsample/{OLD}"]["table"]["Y"] == {"accept": 4, "reject": 1, "pending": 0}, "the Y by Z table")
    pv = res["4_prevalence"][f"kept/{OLD}"]
    ok(pv["all_draws"]["Y"]["k"] == 4 and pv["all_draws"]["Y"]["n"] == 6 and pv["all_draws"]["groups"]["void"] == 1
       and pv["all_draws"]["groups"]["pending"] == 1, f"prevalence {pv['all_draws']}")
    ok(pv["all_draws"]["bound_void_as_Y"]["k"] == 5 and pv["all_draws"]["bound_void_as_Y"]["n"] == 7, "void bounds")
    ok(pv["all_draws"]["Y"]["ci95_cp"] == OC.cp(4, 6), "cp interval")
    ph = res["4_prevalence"][f"kept/{HEAD}"]
    ok(ph["screen_accepted"]["Y"]["k"] == 1 and ph["screen_accepted"]["Y"]["n"] == 3, "Y among screen-accepted")
    ok(ph["W"]["reject"]["k"] == 4 and ph["W"]["reject"]["n"] == 8 and ph["W"]["decisions"]["BAND_DEPENDENT"] == 1,
       f"W shares {ph['W']}")
    ok(ph["all_draws"]["budget_bound_not_Y"] == 7, "budget-bound draws that are not Y")
    xy = res["5_x_by_y"][f"subsample/{OLD}"]["X"]
    ok(xy["X"]["Y"] == 3 and xy["not X"]["Y"] == 2 and xy["not X"]["void"] == 1, f"X by Y {xy}")
    ok(res["5_x_by_y"][f"subsample/{HEAD}"]["X_without_frozen_tag"]["X"]["Y"] == 0
       and res["5_x_by_y"][f"subsample/{HEAD}"]["X"]["X"]["Y"] == 1
       and res["5_x_by_y"][f"subsample/{HEAD}"]["X"]["error"]["not_Y"] == 1, "X without the frozen tag; an error")
    wy = res["6_w_against_y"][HEAD]
    ok(wy["reject_among_Y (sensitivity)"]["k"] == 1 and wy["reject_among_Y (sensitivity)"]["n"] == 1
       and wy["reject_among_not_Y (false rejection)"]["k"] == 3
       and wy["reject_among_not_Y (false rejection)"]["n"] == 6, f"W against Y {wy}")
    ok(wy["without_R2b_only"]["among_not_Y"]["k"] == 2, "W without R2b-only rejections")
    ok("note" in res["6_w_against_y"][OLD], "no W at 0bc65c2 in v1")
    ok(wy["awaiting_regrade"] == [] and wy["held"] == [], "nothing awaiting or held")
    # W at T_fit 1.25, other lines: k11008's ACCEPT is a REJECT at 1.25; k11011's line is at 1.5 and k11016's does
    # not reproduce (held); k11024 has no line (awaiting); k11026's record has no readings (its own decision stands)
    by = {r["k"]: r for r in av}
    rg2 = wj("regrade2.jsonl", [rgl(by[11000]), rgl(by[11002]), rgl(by[11008], dec="REJECT", reasons=[{"rule": "R1"}]),
                                rgl(by[11010]), rgl(by[11011], applied=1.5), rgl(by[11016], rep=False),
                                rgl(by[11026], rep=None)])
    rows2 = assemble(sub, scope, reps, paths["pair"], [croot], paths["scr"], paths["full"], lab, paths["av"], [rg2])
    h2 = {r["k"]: r for r in rows2 if r["version"] == HEAD}
    ok(h2[11008]["w"]["decision"] == "REJECT" and h2[11008]["w"]["rules"] == ["R1"]
       and h2[11026]["w"]["decision"] == "REJECT" and h2[11026]["w"]["t_fit_source"].startswith("not regradable")
       and [h2[k]["w"] for k in (11011, 11016, 11024)] == [None] * 3
       and h2[11024]["w_left"] == OC.AWAITING and "T_fit 1.5" in h2[11011]["w_left"]
       and "reproduce" in h2[11016]["w_left"], f"W at T_fit 1.25: {[(k, h2[k]['w_left']) for k in sorted(h2)]}")
    w2 = analyse(rows2)["6_w_against_y"][HEAD]
    p2 = analyse(rows2)["4_prevalence"][f"kept/{HEAD}"]["W"]
    ok(w2["awaiting_regrade"] == [11024] and [x[0] for x in w2["held"]] == [11011, 11016]
       and p2["pending"] == 3 and p2["reject"]["k"] == 4 and p2["reject"]["n"] == 5,
       f"held and awaiting W are pending, never the decide's own: {p2}")
    own = assemble(sub, scope, reps, paths["pair"], [croot], paths["scr"], paths["full"], lab, paths["av"], (), True)
    ok(all(r["w"] is not None for r in own if r["version"] == HEAD and in_set(r, "kept"))
       and {r["w"]["t_fit_source"] for r in own if r["w"] is not None} == {
           "the decide's own T_fit (development: no regrade line)"}, "--avmin-own-t-fit (development)")
    none = assemble(sub, scope, reps, paths["pair"], [croot], paths["scr"], paths["full"], lab, paths["av"])
    ok(analyse(none)["6_w_against_y"][HEAD]["note"].startswith("no W at T_fit 1.25"),
       "without a regrade file no W is counted")
    refuses(lambda: assemble(sub, scope, avmin=paths["av"], avmin_regrade=[regrade, regrade]),
            "two regrade lines for one decision.json")
    refuses(lambda: assemble(sub, scope, avmin={HEAD: paths["av"][HEAD] * 2}, avmin_regrade=[rg2]),
            "the same AV-min rows twice")
    sf = res["7_screen_vs_full_gate"]
    ok(sf[OLD]["as_built"]["agree"] == 2 and sf[OLD]["as_built"]["screen_accepts_gate_rejects"] == 1
       and sf[OLD]["as_built"]["no_verdict"] == [11010], f"screen vs full gate {sf[OLD]['as_built']}")
    ok(sf[OLD]["corrected"]["agree"] == 2 and sf[OLD]["corrected"]["table"]["accept"]["pending"] == 3,
       "corrected verdicts")
    ok(sf[HEAD]["as_built"]["screen_rejects_gate_accepts"] == 0 and sf[HEAD]["as_built"]["table"]["accept"]["reject"]
       == 1 and sf[HEAD]["as_built"]["table"]["reject"]["pending"] == 3, f"HEAD {sf[HEAD]['as_built']}")
    pr = res["8_pairing"]
    ok(pr["plant_differs_between_versions"] == [11008] and pr["old_plant_differs_from_scope"] == [11008]
       and pr["head_pairing_differs_from_scope"] == [] and pr["attempt_differs"] == [[11010, 1, 0]]
       and pr["n_k"] == 10, f"pairing {pr}")
    ok(pr["census_attempt_differs_from_pairing"] == [], "census attempts follow the pairing records")
    ok(res["1_x_weights"] == {"note": "no census roots given"}, "analysis 1 needs census roots")
    a1 = a1_x_weights([croot], None, None)
    ok(a1["per_version"][OLD]["estimates"]["X"]["y"] == 3 and a1["per_version"][HEAD]["n_errors"] == 1,
       "analysis 1 runs xweights.py on the census roots")
    # refusals
    refuses(lambda: read_subsample(sp, "0" * 64), "a subsample file whose SHA-256 differs")
    refuses(lambda: read_subsample(sp, None), "--subsample without its SHA-256")
    refuses(lambda: assemble(sub, scope, [{"k": 11000, "replaces": 11003}]), "a replacement that is a subsample k")
    refuses(lambda: assemble(sub, scope[1:]), "a subsample k without a scope record")
    refuses(lambda: assemble(sub, scope, lab_records=lab + lab[:1]), "two labeller records for one draw")
    refuses(lambda: assemble(sub, scope, lab_records=[_lab("d877b26", 11000, "absorbed")]), "another version")
    refuses(lambda: assemble(sub, scope, screens={OLD: [wj("bad.jsonl", [{"k": 11099, "accepted": True}])]}),
            "a screen row of a k outside the subsample")
    refuses(lambda: assemble(sub, scope, full={OLD: [wj("bad2.jsonl", [{"k": 11000, "as_built": "maybe"}])]}),
            "an unknown full-gate verdict")
    refuses(lambda: _by_version(["HEAD=x"]), "a version name that is not a commit")
    refuses(lambda: analyse(rows + rows[:1]), "a draw twice")

    if not tmp:
        shutil.rmtree(base, ignore_errors=True)
    if fails:
        print(f"e3_analyses selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print("e3_analyses selftest: OK (assemble and analyses 1-8 on fake inputs, W at T_fit 1.25, development k only)")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("assemble")
    a.add_argument("--subsample", required=True)
    a.add_argument("--subsample-sha256", required=True)
    a.add_argument("--scope", required=True)
    a.add_argument("--replacements", default=None)
    a.add_argument("--pairing", action="append", default=[])
    a.add_argument("--census-root", action="append", default=[])
    a.add_argument("--screens", action="append", default=[])
    a.add_argument("--full", action="append", default=[])
    a.add_argument("--labeller", action="append", default=[])
    a.add_argument("--avmin", action="append", default=[])
    a.add_argument("--avmin-regrade", action="append", default=[])
    a.add_argument("--avmin-own-t-fit", action="store_true",
                   help="development only: keep AV-min rows with no regrade line, at the decide's own T_fit")
    a.add_argument("--out", required=True)
    a = sp.add_parser("analyse")
    a.add_argument("--draws", required=True)
    a.add_argument("--census-root", action="append", default=[])
    a.add_argument("--klists", default=None, help="H3a's KLISTS-H3A.json, for analysis 1")
    a.add_argument("--klists-sha256", default=None)
    a.add_argument("--out", default=None)
    a = sp.add_parser("selftest")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return selftest(a.tmp)
    if os.path.exists(a.out or ""):
        raise SystemExit(f"{a.out} exists: nothing is overwritten")
    if a.cmd == "assemble":
        sub = read_subsample(a.subsample, a.subsample_sha256)
        reps = []
        if a.replacements:
            with open(a.replacements, encoding="utf-8") as fh:
                reps = json.load(fh).get("replacements") or []
        rows = assemble(sub, OC.read_jsonl(a.scope), reps, _by_version(a.pairing), a.census_root,
                        _by_version(a.screens), _by_version(a.full),
                        [r for p in a.labeller for r in OC.read_jsonl(p)], _by_version(a.avmin), a.avmin_regrade,
                        a.avmin_own_t_fit)
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.writelines(json.dumps(r, sort_keys=True) + "\n" for r in rows)
        left = sum(1 for r in rows if r["w_left"])
        print(f"assembled {len(rows)} rows ({len(rows) // 2} k at both versions); subsample SHA-256 {sub['sha256']}; "
              f"AV-min rows not at T_fit 1.25 (awaiting the regrade or held): {left}"
              + ("; development: rows without a regrade line at the decide's own T_fit" if a.avmin_own_t_fit else ""))
        return 0
    res = analyse(OC.read_jsonl(a.draws), a.census_root, a.klists, a.klists_sha256)
    print(summary_text(res))
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(res, fh, indent=1, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
