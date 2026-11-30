"""AV-min calibration tool (AVMIN.md section 15). DEVELOPMENT ONLY; it sets no threshold (H3 fixes them on a
dedicated calibration block). It runs AV-min (through the harness) on a list of clean draws and reports the fit-check
statistic's distribution, the nearest different-class delta chi2, the best class against the gold, sigma_est /
sigma_gen per tag (harness-only: the generator's noise law, which AV-min never sees), mask counts and costs.

Sources: in-scope dev bundles ('dev'); run 1's admitted clean twins ('run1'); census F3/G-ind development draws
('new:13062-13121'), drawn through the generator API (census_slot + draw_task on the census stream, never the command
line, never the test stream), in-scope slots only (skipped slots are listed). A k already drawn (13000-13121) is read
again from its pickle; a new draw is made only in k 13122-13499 (avmin_harness.check_k). Every k of a new: source is
checked so before anything is drawn or written (check_new_source).

    $PY -P research/avmin_calibrate.py --name calib-first-look --sources dev,run1,new:13122-13129

The calibration (H3b; PREREG-H3A 3.1, O11; H3b work plan A5): --calibration-from K --calibration-n N walks the
calibration block 13500-13999 in increasing k from K over k mod 8 in {0, 2, 3, 6}, draws each k (first clean attempt)
and records its plant fields in SCOPE-H3A's form (slots.jsonl). It counts the supported draws (stations and
direct-on-line trains), lists the k with no clean draw and the drive-train slots (R0 in this build, section 18)
without counting or running them, and stops at the N-th supported draw. The k it counts follow from plant types
alone, and they are fixed (slots.jsonl) before AV-min runs on any of them. Nothing else uses the block. A run folder
holds one walk, which only grows (another start or a smaller N is refused), and no other source.

    $PY -P research/avmin_calibrate.py --name <run> --calibration-from 13500 --calibration-n 30

Build 5 (a): before each AV-min run the gold of a new census draw takes the original gate's own tol when a finished
gate run of the same draw has one (avmin_harness.with_gate_tol; --gate-run <run> names one, --no-gate-tol keeps the
floor).
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import pickle  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avmin_harness as H  # noqa: E402

RUN1_CLEAN = (10002, 10022, 10042, 10046, 10050, 10054)
# k mod 8 of the harness's in-scope F3/G-ind templates (G-ind, not ambiguous, not filtration; generators/cells.py
# F3_TEMPLATES): j0 a single fault on a station, j2 a single fault on a train, j3 a double fault on a station, j6 a
# no-fault train (PREREG-H3A 6.5.1)
IN_SCOPE_J = (0, 2, 3, 6)
CAL_FOLDER = H.CAL_FOLDER  # the calibration's draws (<data>/avmin-cal/draws) and bundles (<data>/bundles/avmin-cal)
# the reading whose best world gives each row's chi2_nu: decide's primary reading (decide/pipeline.py: rec["best"] is
# readings[rec["primary"]["reading"]]["best"]). Since H3b's A2 (owner decision OD1 (b), 2026-10-17) it is the
# documented reading; build 5's runs decided on wide/ticket. report() checks it against every row's readings, so a row
# decided on another reading is listed (chi2_nu_reading_mismatch) and avmin_tfit_rule refuses the calibration.
CHI2_NU_READING = "documented/ticket"
# a plant record's keys, as SCOPE-H3A.jsonl has them (census_reported.PAIRING_KEYS)
PLANT_KEYS = ("cell", "k", "attempt", "status", "archetype", "control", "drive", "version", "n_redraws")


def in_scope(slot):
    return slot.stratum != "ambiguous" and slot.archetype != "filtration"


def check_new_source(lo, hi, out_dir):
    """Every k of a new:LO-HI source, before anything is drawn or written: check_k on the whole range first (k < 10000
    and the calibration block refuse it whole, before any slot is built), then draw_new's rule per in-scope k (a k
    with no pickle in out_dir is a new draw: 13122-13499 only)."""
    from generators.mutation import census_slot

    ks = [H.check_k(k) for k in range(lo, hi + 1)]
    for k in ks:
        if in_scope(census_slot(H.CELL, k)):
            H.check_k(k, new=not os.path.isfile(os.path.join(out_dir, f"k{k}.pkl")))


def draw_new(k, out_dir, max_attempts=10):
    """A census F3/G-ind development draw, pickled under out_dir; None when the slot is out of scope. A k whose
    pickle is there is read again; a draw is made only for a new k (13122-13499: check_k)."""
    from generators.cells import PUBLIC_SEED
    from generators.draws import Redraw, draw_task
    from generators.mutation import census_slot

    H.check_k(k)
    slot = census_slot(H.CELL, k)
    if not in_scope(slot):
        return None, f"slot out of scope: stratum {slot.stratum}, archetype {slot.archetype}"
    pkl = os.path.join(out_dir, f"k{k}.pkl")
    if os.path.isfile(pkl):
        return pkl, None
    H.check_k(k, new=True)
    for att in range(max_attempts):
        try:
            task = draw_task(slot, PUBLIC_SEED, "census", att)
            break
        except Redraw:
            continue
    else:
        return None, "no draw within the attempts"
    os.makedirs(out_dir, exist_ok=True)
    with open(pkl + ".tmp", "wb") as fh:
        pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(pkl + ".tmp", pkl)
    return pkl, None


# ------------------------------------------------------------------------------------------------- the calibration


def plant_fields(task):
    """A draw's plant fields as SCOPE-H3A.jsonl has them (census_x.pairing_record): archetype; control (a train's
    'fixed', 'valve_flow' or 'vfd_flow'; None on a station); drive, one flag per unit (True: the unit is on a drive)."""
    plant = task.plant
    drive = [u.drive is not None for u in getattr(plant, "units", ())] or (
        [plant.unit.drive is not None] if hasattr(plant, "unit") else [])
    return dict(archetype=task.archetype, control=getattr(plant, "control", None), drive=drive)


def supported(p):
    """PREREG-H3A 6.5.2: a station, with or without a drive, or a train with no unit on a drive and a control other
    than vfd_flow (RESULTS-AVMIN-FRESH2 1.3: "stations and direct-on-line trains"). Other trains are R0 in this build
    (section 18). The in-scope templates hold no other archetype, so one is an error."""
    if p["archetype"] == "station":
        return True
    if p["archetype"] == "train":
        return not any(p["drive"]) and p["control"] != "vfd_flow"
    raise ValueError(f"k{p.get('k')}: archetype {p['archetype']!r} on an in-scope template")


def unsupported_why(p):
    return "a train on a drive" if any(p["drive"]) else f"a {p['control']} train"


def _write_json(path, obj):
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=1)
    os.replace(path + ".tmp", path)


def draw_calibration(k, out_dir, max_attempts=10):
    """A calibration draw (k 13500-13999 only): the first clean attempt on the census stream, made as draw_new makes
    it, pickled under out_dir with its plant record beside it (k<k>.plant.json: PLANT_KEYS and the redraw reasons). A
    k with a plant record is read again, never drawn twice. Returns the plant record, with 'pkl' (None when the k has
    no clean draw: status 'no clean draw')."""
    from generators.cells import PUBLIC_SEED
    from generators.draws import Redraw, draw_task
    from generators.mutation import census_slot

    H.check_k(k, new=True, calibration=True)
    if k % 8 not in IN_SCOPE_J:
        raise ValueError(f"k{k}: k mod 8 = {k % 8} is not an in-scope template {IN_SCOPE_J}")
    slot = census_slot(H.CELL, k)
    if slot.generator != "G-ind" or slot.stratum == "ambiguous" or slot.archetype == "filtration":
        raise RuntimeError(f"k{k}: an in-scope template gave an out-of-scope slot (stratum {slot.stratum}, "
                           f"archetype {slot.archetype})")
    pkl = os.path.join(out_dir, f"k{k}.pkl")
    pp = os.path.join(out_dir, f"k{k}.plant.json")
    if os.path.isfile(pp):
        with open(pp, encoding="utf-8") as fh:
            rec = json.load(fh)
        ok = rec.get("status") == "ok"
        if ok and not os.path.isfile(pkl):
            raise RuntimeError(f"k{k}: a plant record without its pickle ({pkl})")
        return dict(rec, pkl=pkl if ok else None)
    task, att, redraws = None, None, []
    for a in range(max_attempts):
        try:
            task, att = draw_task(slot, PUBLIC_SEED, "census", a), a
            break
        except Redraw as e:
            redraws.append(f"a{a}: {e}")
    rec = dict(cell="/".join(H.CELL), k=k, attempt=att, status="ok" if task is not None else "no clean draw",
               archetype=None, control=None, drive=None, version=H.git_head(), n_redraws=len(redraws))
    os.makedirs(out_dir, exist_ok=True)
    if task is not None:
        rec.update(plant_fields(task))
        with open(pkl + ".tmp", "wb") as fh:
            pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(pkl + ".tmp", pkl)
    rec["redraws"] = redraws
    _write_json(pp, rec)  # last: a k without its plant record is drawn again (the same draw)
    return dict(rec, pkl=pkl if task is not None else None)


def calibration_walk(start, n, draws_dir):
    """The calibration's counting rule (H3b work plan A5; owner decision OD8 fixes N): from k = start, in increasing
    k over k mod 8 in IN_SCOPE_J, inside 13500-13999. Each k is drawn (or read again) and its plant record kept. A
    supported draw is counted. A k with no clean draw, and an unsupported slot (a drive train, R0 in this build), are
    listed and not counted. A record with any other status stops the walk (an error, never a skip). The walk stops at
    the N-th supported draw, or at the block's end (complete false). Which k count follows from plant types alone,
    never from an AV-min result."""
    H.check_k(start, calibration=True)
    if int(n) < 1:
        raise ValueError(f"--calibration-n must be at least 1 (got {n})")
    slots, counted = [], []
    for k in range(int(start), H.CAL_K[1] + 1):
        if len(counted) >= n:
            break
        if k % 8 not in IN_SCOPE_J:
            continue
        rec = draw_calibration(k, draws_dir)
        if rec.get("status") == "ok":
            sup = supported(rec)
        elif rec.get("status") == "no clean draw":
            sup = None
        else:
            raise RuntimeError(f"k{k}: plant record status {rec.get('status')!r}: the walk stops")
        rec = dict(rec, supported=sup, counted=None)
        if sup:
            counted.append(k)
            rec["counted"] = len(counted)
        slots.append(rec)
    return dict(rule="increasing k from start over k mod 8 in {0, 2, 3, 6} inside 13500-13999; supported draws "
                     "counted; no clean draw and unsupported (drive-train, R0) slots listed, not counted; stop at the "
                     "N-th supported draw",
                start=int(start), n=int(n), block=list(H.CAL_K), templates=list(IN_SCOPE_J), counted=counted,
                ids=[f"cal/k{k}" for k in counted], complete=len(counted) == n,
                k_last=slots[-1]["k"] if slots else None, slots=slots)


def walk_summary(walk):
    """calibration.json's record of the walk: the rule, the counted k, and the slots listed but not counted."""
    plant = ("archetype", "control", "drive")
    return {**{k: v for k, v in walk.items() if k != "slots"},
            "unsupported": [dict({f: s[f] for f in ("k",) + plant}, why=unsupported_why(s))
                            for s in walk["slots"] if s["supported"] is False],
            "no_clean_draw": [dict(k=s["k"], redraws=s.get("redraws")) for s in walk["slots"]
                              if s["supported"] is None],
            "n_slots": len(walk["slots"])}


def calibration_items(a, outdir):
    """The calibration's items (AV-min runs on the counted draws only) and the slots listed but not counted. The walk
    is written to slots.jsonl and walk.json before any AV-min run. A run folder holds one walk, which only grows:
    another start, a smaller N (it would drop the recorded walk's later draws), or results without a walk stop the
    run."""
    wp = os.path.join(outdir, "walk.json")
    if os.path.isfile(wp):
        with open(wp, encoding="utf-8") as fh:
            old = json.load(fh)
        if old.get("start") != a.calibration_from:
            raise SystemExit(f"{outdir} holds the walk from k{old.get('start')}: another start needs another --name")
        if a.calibration_n < old.get("n", 0):
            raise SystemExit(f"{outdir} holds the walk to N = {old.get('n')}: a smaller N would drop its record "
                             "(another N needs another --name)")
    elif os.path.isfile(os.path.join(outdir, "results.jsonl")):
        raise SystemExit(f"{outdir} holds results of a run that is not a calibration: use another --name")
    walk = calibration_walk(a.calibration_from, a.calibration_n, os.path.join(H.DATA, CAL_FOLDER, "draws"))
    with open(os.path.join(outdir, "slots.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for s in walk["slots"]:
            fh.write(json.dumps({**{key: s[key] for key in PLANT_KEYS}, "supported": s["supported"],
                                 "counted": s["counted"]}) + "\n")
    _write_json(wp, walk_summary(walk))
    items, skipped = [], []
    for s in walk["slots"]:
        if not s["supported"]:
            skipped.append(dict(k=s["k"], reason="no clean draw" if s["supported"] is None else
                                f"unsupported: {unsupported_why(s)} (R0 in this build), not counted"))
            continue
        k = s["k"]
        bdir = os.path.join(H.DATA, "bundles", CAL_FOLDER, f"k{k}")
        info = H.render_pickle(s["pkl"], k, bdir, check_determinism=False, calibration=True)
        if not info["scope"]["in_scope"]:
            raise RuntimeError(f"k{k}: the harness's scope {info['scope']} on a supported calibration draw")
        items.append(dict(id=f"cal/k{k}", r1=os.path.join(bdir, "r1"), gold=info["gold"], scope=info["scope"],
                          variant="clean", k=k, pkl=s["pkl"],
                          pickle_sha256=(info.get("prov") or {}).get("pickle_sha256"),
                          plant={f: s[f] for f in ("archetype", "control", "drive")}))
    return items, skipped, walk_summary(walk)


def sigma_gen(pkl):
    """{tag: generator noise sigma of a 1-minute average} (relative for reading-based kinds) - harness only."""
    from opsim.sensors import KINDS

    with open(pkl, "rb") as fh:
        task = pickle.load(fh)
    out = {}
    for s in task.sensors:
        k = KINDS[s.kind]
        if k["nbasis"] == "reading":
            out[s.tag] = ("relative", k["sigma"] / 100.0)
        elif k["nbasis"] == "span":
            out[s.tag] = ("absolute", k["sigma"] / 100.0 * s.span_width)
        elif k["nbasis"] == "abs":
            out[s.tag] = ("absolute", k["sigma"])
    return out


def finite(x):
    """x as a float when it is a finite number, else None. decision.json writes a non-finite float as a string
    ("nan" for a tag with no usable samples, n = 0; "inf", "-inf")."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    x = float(x)
    return x if math.isfinite(x) else None


def sigma_ratios(sigma, sg):
    """{tag: sigma_est / sigma_gen} over decision.json's sigma block, for the estimated (not exact) tags the generator
    has; a tag whose sigma is not a finite number has no estimate and is skipped."""
    ratio = {}
    for t, d in (sigma or {}).items():
        s = finite(d.get("sigma"))
        if s is None or t not in sg or d.get("exact"):
            continue
        ratio[t] = s / sg[t][1] if sg[t][1] else None
    return ratio


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--sources", default=None, help="dev, run1, new:LO-HI (default dev,run1; not with the calibration)")
    ap.add_argument("--calibration-from", type=int, default=None, metavar="K",
                    help="the calibration: walk 13500-13999 from k K (with --calibration-n)")
    ap.add_argument("--calibration-n", type=int, default=None, metavar="N",
                    help="the calibration: stop at the N-th supported draw")
    ap.add_argument("--batch-jacobian", choices=("on", "off"), default=None,
                    help="speed-up A, passed to decide (default: not passed; decide's default is on)")
    ap.add_argument("--short-singles", choices=("on", "off"), default=None,
                    help="speed-up B, passed to decide (default: not passed; decide's default is on)")
    H.add_magnitude_interval_option(ap)  # build 5 (b)
    H.add_grading_options(ap)  # 2026-10-17: --refit-readings, --t-fit (OD8b), passed to decide
    H.add_gate_options(ap)  # build 5 (a): the gate's own tol when a gate run of the draw exists
    a = ap.parse_args(argv)
    cal = a.calibration_from is not None or a.calibration_n is not None
    if cal and (a.calibration_from is None or a.calibration_n is None):
        ap.error("--calibration-from and --calibration-n go together")
    if cal and a.sources is not None:
        ap.error("the calibration takes no --sources: its draws are the block's own")
    sources = [] if cal else (a.sources or "dev,run1").split(",")
    if cal:
        H.check_k(a.calibration_from, calibration=True)  # refused before anything is drawn or written
    for src in sources:  # every k of a new: source too
        if src.startswith("new:"):
            lo, hi = (int(x) for x in src[4:].split("-"))
            check_new_source(lo, hi, os.path.join(H.DATA, "calib", "draws"))
    extra = H.decide_extra(a)
    outdir = H.check_out(os.path.join(H.DATA, "runs", a.name))
    if not cal and os.path.isfile(os.path.join(outdir, "walk.json")):
        raise SystemExit(f"{outdir} holds a calibration walk: other sources need another --name")
    os.makedirs(outdir, exist_ok=True)
    items, skipped, walk = [], [], None
    if cal:
        items, skipped, walk = calibration_items(a, outdir)
    for src in sources:
        if src == "dev":
            items += [i for i in H.items_dev() if i["scope"]["in_scope"]]
        elif src == "run1":
            have = {it["id"] for it in items}
            for it in H.items_run1(render=True, which=[(f"k{k}", "clean", None) for k in RUN1_CLEAN]):
                if it["id"] not in have:
                    items.append(it)
        elif src.startswith("new:"):
            lo, hi = (int(x) for x in src[4:].split("-"))
            for k in range(lo, hi + 1):
                pkl, why = draw_new(k, os.path.join(H.DATA, "calib", "draws"))
                if pkl is None:
                    skipped.append(dict(k=k, reason=why))
                    continue
                bdir = os.path.join(H.DATA, "bundles", "calib", f"k{k}")
                info = H.render_pickle(pkl, k, bdir, check_determinism=False)
                if not info["scope"]["in_scope"]:
                    skipped.append(dict(k=k, reason=f"scope {info['scope']}"))
                    continue
                items.append(dict(id=f"new/k{k}", r1=os.path.join(bdir, "r1"), gold=info["gold"], scope=info["scope"],
                                  variant="clean", k=k, pkl=pkl,
                                  pickle_sha256=(info.get("prov") or {}).get("pickle_sha256")))
    res_path = os.path.join(outdir, "results.jsonl")
    done = ({json.loads(x)["id"] for x in open(res_path, encoding="utf-8") if x.strip()}
            if os.path.isfile(res_path) else set())
    for it in items:
        if it["id"] in done:
            continue
        print(time.strftime("%H:%M:%S"), "calibration item", it["id"], flush=True)
        out = os.path.join(outdir, it["id"].replace("/", "__"))
        os.makedirs(out, exist_ok=True)
        H.apply_gate_tol(it, a.gate_run, not a.no_gate_tol)
        r, wall, cmd, rc = H.run_avmin(it, out, extra)
        rec = H.summarize(it, r, wall, cmd)
        rec["development_item"] = H.dev_used(it["id"])
        if it.get("plant"):
            rec["plant"] = it["plant"]  # the calibration: SCOPE-H3A's plant fields
        pkl = it.get("pkl") or (os.path.join(H.PILOT, "draws", f"k{it['k']}", "clean.pkl") if it.get("k") else None)
        if pkl and r:
            rec["sigma_est_over_gen"] = sigma_ratios(r.get("sigma"), sigma_gen(pkl))
        rec["sigma_over_stated"] = {t: d.get("sigma_over_stated_accuracy")
                                    for t, d in ((r or {}).get("sigma") or {}).items()}
        with open(res_path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, default=str) + "\n")
    report(outdir, skipped, walk)


def _wt(r):
    """A row's primary reading (CHI2_NU_READING; the row's own when it names one)."""
    return (r.get("readings") or {}).get(r.get("primary_reading") or CHI2_NU_READING) or {}


def margin_cell(r, observed=None):
    """calibration.md's margin cell (A6 fixes, D4; review of the A6 fixes, 2026-10-17): OD2's verdict, D as the record
    gives it (the observed column prints its value so; the harness's margin_cell, which summary.md uses, rounds to 3
    significant figures) and its kind, as the harness's words; the margin's competitor class is named when it is not
    the observed column's (``observed``): the margin takes the class with the lowest expected delta chi2, the observed
    column the class with the lowest observed one. '-' for build 5's rows."""
    m = r.get("margin") or {}
    if not m.get("verdict"):
        return "-"
    cls = (m.get("competitor") or {}).get("cls")
    other = f"{cls}, " if cls and (observed is None or sorted(cls) != sorted(observed)) else ""
    d = m.get("dchi2")
    why = "; unresolved" if m.get("reason") == "upper bound" else ""
    return f"{m['verdict']}, {other}{'-' if d is None else d} ({m.get('competitor_kind') or m.get('kind')}{why})"


def q(v):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if v.size == 0:
        return {}
    return dict(n=int(v.size), min=float(v.min()), q25=float(np.quantile(v, 0.25)), median=float(np.median(v)),
                q75=float(np.quantile(v, 0.75)), max=float(v.max()))


def report(outdir, skipped, walk=None):
    """calibration.json and calibration.md of outdir; no results.jsonl (every source slot skipped) reports 0 draws.
    The calibration (``walk``, walk_summary's record): only its counted draws, and the walk in calibration.json."""
    rp = os.path.join(outdir, "results.jsonl")
    res = [json.loads(x) for x in open(rp, encoding="utf-8") if x.strip()] if os.path.isfile(rp) else []
    if walk is not None:
        ids = walk["ids"]
        res = sorted((r for r in res if r["id"] in ids), key=lambda r: ids.index(r["id"]))
    nu = [r.get("chi2_nu") for r in res]
    # a row whose chi2_nu (its decision's best world) is not CHI2_NU_READING's: the name is stale (avmin_tfit_rule
    # refuses such a calibration.json)
    nu_off = [r["id"] for r in res if r.get("chi2_nu") is not None
              and ((r.get("readings") or {}).get(CHI2_NU_READING) or {}).get("chi2_nu") != r["chi2_nu"]]
    dchi = [_wt(r).get("dchi2") for r in res]
    tags = {}
    for r in res:
        for t, v in (r.get("per_tag_nu") or {}).items():
            kind = "".join(ch for ch in t.split("-")[0] if ch.isalpha())
            tags.setdefault(kind, []).append(v)
    ratios = {}
    for r in res:
        for t, v in (r.get("sigma_est_over_gen") or {}).items():
            ratios.setdefault("".join(ch for ch in t.split("-")[0] if ch.isalpha()), []).append(v)
    t_applied = sorted({str(r.get("t_fit")) for r in res})  # OD8b: the T_fit the run's R1 applied
    summary = dict(n=len(res), chi2_nu=q(nu), chi2_nu_reading=CHI2_NU_READING, chi2_nu_reading_mismatch=nu_off,
                   t_fit_applied=t_applied,
                   nearest_other_class_dchi2=q(dchi),
                   per_tag_kind_chi2_nu={k: q(v) for k, v in tags.items()},
                   sigma_est_over_gen={k: q(v) for k, v in ratios.items()},
                   decisions={r["id"]: dict(decision=r.get("decision"),
                                             reasons=[x["rule"] for x in r.get("reasons") or []],
                                             tol_source=r.get("tol_source"),
                                             provisional_R2b=r.get("provisional_R2b"),
                                             # owner decision 2026-10-12: the label and the floor's decision
                                             accepted_under_grader_tol=r.get("accepted_under_grader_tol"),
                                             floor_decision=(r.get("floor_reading") or {}).get("decision"),
                                             # W with its kind and bounds (a 'bounded' W is cut just above
                                             # DET_W by the early stop): what a calibration of DET_W reads
                                             magnitude_W={n: {k: e.get(k) for k in (
                                                 "W", "kind", "W_inner", "W_outer", "outer_certified",
                                                 "ref_certified", "determinable", "stopped_on_margin")} for n, e in
                                                 ((r.get("magnitude_interval") or {}).get("W") or {}).items()},
                                             magnitude_interval_early_stop=(r.get("magnitude_interval")
                                                                            or {}).get("early_stop"),
                                             magnitude_interval_margin_stop=(r.get("magnitude_interval")
                                                                             or {}).get("margin_stop"),
                                             gate_run=(r.get("gate") or {}).get("run"),
                                             gate_admitted=(r.get("gate") or {}).get("admitted"),
                                             best=r.get("best_class"), chi2_nu=r.get("chi2_nu"),
                                             dchi2=_wt(r).get("dchi2"), competitor=_wt(r).get("competitor"),
                                             dchi2_kind=_wt(r).get("dchi2_kind"),
                                             # H3b: the margin (OD2 (c)), the band check and the censor mark (OD1 (b))
                                             margin=(r.get("margin") or {}).get("verdict"),
                                             margin_dchi2=(r.get("margin") or {}).get("dchi2"),
                                             # A6 fixes (D4): the kind of the value the margin rests on
                                             margin_kind=((r.get("margin") or {}).get("competitor_kind")
                                                          or (r.get("margin") or {}).get("kind")),
                                             # owner decision of 2026-10-17, (a): the world R2 graded
                                             graded_at=(r.get("graded_world") or {}).get("at"),
                                             graded_below=(r.get("graded_world") or {}).get("below"),
                                             graded_converged=(r.get("graded_world") or {}).get("converged"),
                                             graded_stop=(r.get("graded_world") or {}).get("stop"),
                                             graded_cut=(r.get("graded_world") or {}).get("cut"),
                                             band_check=(r.get("band_check") or {}).get("status"),
                                             band_survives=(r.get("band_check") or {}).get("survives"),
                                             censored=r.get("censored"),
                                             primary_reading=r.get("primary_reading"),
                                             # 2026-10-17: the T_fit R1 applied in the run (OD8b: the calibration
                                             # sets T_fit afterwards, by avmin_regrade.py --t-fit) and the readings
                                             # refitted beside the primary one
                                             t_fit=r.get("t_fit"),
                                             refitted_readings=(r.get("readings_run") or {}).get("refitted"),
                                             development_item=r.get("development_item"),
                                             plant=r.get("plant"),  # the calibration's plant fields
                                             cpu_s=r.get("cpu_s")) for r in res},
                   cost=q([r.get("cpu_s") for r in res]), skipped=skipped,
                   note="no threshold is set here; H3 fixes T_fit, S, K and the masks on a dedicated calibration "
                        "block. T_fit (OD8b) is a grading setting: research/avmin_tfit_rule.py reads it from chi2_nu, "
                        "and research/avmin_regrade.py --t-fit applies it to the records, with no refit")
    if walk is not None:
        summary["walk"] = walk
    with open(os.path.join(outdir, "calibration.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(summary, fh, indent=1, default=str)
    L = [f"# AV-min calibration first look ({os.path.basename(outdir)}; development, no threshold set)", "",
         f"Draws: {len(res)}; skipped slots: {skipped}", ""]
    if walk is not None:
        done = len(res) == len(walk["ids"])
        L[0] = f"# AV-min calibration ({os.path.basename(outdir)}; no threshold set)"
        L += [f"Walk: from k{walk['start']}, N = {walk['n']}: {len(walk['counted'])} supported draws counted "
              f"(k{walk['counted'][0] if walk['counted'] else '-'}-k{walk['k_last']}; complete: {walk['complete']}); "
              f"AV-min records for {len(res)} of them{'' if done else ' (not finished)'}; "
              f"{len(walk['unsupported'])} unsupported slots and {len(walk['no_clean_draw'])} k without a clean draw "
              "listed, not counted", ""]
    L += [f"R1 at T_fit (OD8b): {', '.join(sorted({H.t_fit_label(r) for r in res})) or '-'}. No threshold is set "
          "here: research/avmin_tfit_rule.py gives T_fit from this file's chi2_nu, and research/avmin_regrade.py "
          "--t-fit T applies it to these records, with no refit.",
          f"chi2_nu (best world, {CHI2_NU_READING}): {summary['chi2_nu']}",
          f"nearest other class dchi2: {summary['nearest_other_class_dchi2']}",
          f"CPU-s per draw: {summary['cost']}", "",
          "Development items (some change was made or validated on them; not held out) are marked †.", "",
          # A6 fixes (D4, 2026-10-17): a censored ACCEPT is reported apart (never evidence that the task is valid),
          # and the margin OD2 (c) decides on (its verdict, the expected delta chi2 and that value's kind) stands
          # beside the observed delta chi2, as in summary.md
          "A censored ACCEPT (a G row binds it; never evidence that the task is valid) is shown 'ACCEPT (censored)'. "
          "'margin' is OD2's verdict on the expected delta chi2 (D, the competitor's kind); its competitor class is "
          "named when it is not the observed column's; '-' in build 5's records.",
          "",
          "| item | decision | reasons | best class | chi2_nu | competitor, observed dchi2 (kind) | "
          "margin: verdict, [class,] D (kind) | CPU-s |"
          + (" plant (archetype, control, drive) |" if walk is not None else ""),
          "|---|---|---|---|---|---|---|---|" + ("---|" if walk is not None else "")]
    rows = {r["id"]: r for r in res}
    for k, d in summary["decisions"].items():
        dag = " †" if d.get("development_item") else ""
        p = d.get("plant") or {}
        r = rows.get(k) or {}
        L.append(f"| {k}{dag} | {H.decision_label(r)} | {d['reasons']} | {d['best']} | {d['chi2_nu']} | "
                 f"{d['competitor']}, {d['dchi2']} ({d.get('dchi2_kind')}) | {margin_cell(r, d['competitor'])} | "
                 f"{d['cpu_s']} |"
                 + (f" {p.get('archetype')}, {p.get('control')}, {p.get('drive')} |" if walk is not None else ""))
    L += ["", "Per tag kind chi2/n: " + json.dumps(summary["per_tag_kind_chi2_nu"]),
          "sigma_est / sigma_gen: " + json.dumps(summary["sigma_est_over_gen"])]
    with open(os.path.join(outdir, "calibration.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
