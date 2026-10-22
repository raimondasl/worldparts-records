"""Scorer of the documented-only predictions (LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md), stage DA.

Written before any stage-DA output exists (blind), from the frozen cells (cells-DA.json) and the output formats of the
labeller's documented tools (opsbench LABELLER.md section 7.14). It reads only the files named on the command line.

    python score_doconly.py --cells cells-DA.json
        --step0 <dir> [<dir> ...]          step-0 --recheck folders (recheck.jsonl, recheck-draws.jsonl,
                                           recheck-trades-verify.jsonl), one per source root
        --claim-trades <dir>               the --recheck folder of D1's claim certificate with --trade-to band:0.2
                                           --trade-to k:0.8 (CC-11)
        --band <dir> [<dir> ...]           the six PD-5 --band-refit folders only (band-refits.jsonl; each entry names
                                           its overrides)
        --band-extra <dir> [<dir> ...]     other --band-refit folders of the stage (trade-failure refits): read for
                                           CC-10 only
        --beta <dir> [<dir> ...]           --beta-refit folders (beta-refits.jsonl and run.json)
        --verify-json <file> [<file> ...]  stdout of `labeller.py --verify <every certificate written in DA>` run in a
                                           separate process (concatenated JSON objects)
        [--json-out <file>]

Scoring rule: the predictions file's section 2. Hits per confidence band (<= 0.6, 0.65-0.75, >= 0.8) and the Brier
score over scored cells; void cells with their reasons; construction checks apart (pass, fail, or trade failure).
The KL edges are the families file's margins (power 0.10 = 0.0659942, ln 10 = 2.3025851), which the frozen text
rounds to 0.0660 and 2.3026; a value between the two is flagged in the cell's detail.
"""

from __future__ import annotations

import argparse
import json
import os
import sys


def _norm(p):
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/")


def read_jsonl(path):
    """One object per line; a truncated last line (a killed process) is skipped and counted."""
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8-sig") as fh:
        for ln in fh:
            if ln.strip():
                try:
                    out.append(json.loads(ln))
                except json.JSONDecodeError:
                    out.append(dict(unreadable_line=ln[:200]))
    return out


def read_concat_json(path):
    """--verify's stdout: pretty-printed objects one after another, then a summary; text that is not JSON (a warning)
    is skipped to the next '{'."""
    dec = json.JSONDecoder()
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        txt = fh.read()
    i, out = 0, []
    while i < len(txt):
        j = txt.find("{", i)
        if j < 0:
            break
        try:
            obj, k = dec.raw_decode(txt, j)
        except json.JSONDecodeError:
            i = j + 1
            continue
        out.append(obj)
        i = k
    return [o for o in out if isinstance(o, dict) and "cert" in o]


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def band_of(conf):
    return "<=0.6" if conf <= 0.6 + 1e-9 else ("0.65-0.75" if conf <= 0.75 + 1e-9 else ">=0.8")


def is_deciding(r):
    """A step-0 entry's deciding flag; for an entry without it (a crash or a failed own verification), from the
    certificate itself."""
    if "deciding" in r:
        return bool(r["deciding"])
    c = load_json(r.get("cert", ""))
    if c is None:
        return None
    return bool(c.get("backs") or c.get("backs_labels") or c.get("backs_readings"))


def score(cells, step0, claim, bands, bands_extra, betas, verify):
    res, ccs = [], []
    ver = {_norm(v["cert"]): bool(v.get("ok")) for v in verify}
    margins = cells["margins"]
    claim_name = os.path.basename(_norm(cells["claim_certificate"]))
    rows = [r for d in step0 for r in read_jsonl(os.path.join(d, "recheck.jsonl")) if "cert" in r]
    draws = [r for d in step0 for r in read_jsonl(os.path.join(d, "recheck-draws.jsonl"))]
    tver = [r for d in step0 for r in read_jsonl(os.path.join(d, "recheck-trades-verify.jsonl"))]
    finished = [r for r in rows if (r.get("own_verify") or {}).get("ok") and "membership" in r]
    claim_rows = [r for r in rows if os.path.basename(_norm(r["cert"])) == claim_name]
    claim_tr = [e for e in (read_jsonl(os.path.join(claim, "recheck.jsonl")) if claim else []) if "cert" in e]
    band_entries = [e for d in bands for e in read_jsonl(os.path.join(d, "band-refits.jsonl"))]
    extra_entries = [e for d in bands_extra for e in read_jsonl(os.path.join(d, "band-refits.jsonl"))]

    def cell(c, status, why="", detail=None):
        res.append(dict(id=c["id"], stage=c["stage"], conf=c["conf"], status=status, why=why, detail=detail))

    for c in cells["cells"]:
        k = c["kind"]
        if k == "claim_both_bars":
            r = next((r for r in claim_rows if (r.get("own_verify") or {}).get("ok")), None)
            if r is None:
                cell(c, "void", "the claim certificate was not rechecked or failed its own verification")
                continue
            bars = (r.get("iso_bars") or {}).get(c["unit"])
            if not bars or bars.get("vertical") is None or bars.get("horizontal") is None:
                cell(c, "void", "no bar margins for " + c["unit"])
                continue
            # the cell's wording: both bars of the cross (the vertical and the horizontal); the efficiency bar and
            # the recorded iso_both_bars flag are reported beside it
            ok = float(bars["vertical"]) >= 0.0 and float(bars["horizontal"]) >= 0.0
            cell(c, "hit" if ok else "miss", detail=dict(iso_bars=bars, iso_both_bars=r.get("iso_both_bars")))
        elif k == "deciding_both_bars":
            flags = [(r, is_deciding(r)) for r in rows]
            unknown = [r["cert"] for r, f in flags if f is None]
            dec_all = [r for r, f in flags if f]
            n_all = len(dec_all)
            dec = [r for r in dec_all if r in finished]
            unfinished = [r["cert"] for r in dec_all if r not in finished]
            if n_all != c["expected_deciding"] or unknown:
                cell(c, "void", f"defect: {n_all} deciding certificates at step 0, not {c['expected_deciding']}"
                     + (f"; {len(unknown)} unreadable" if unknown else ""), dict(unfinished=unfinished,
                                                                                unknown=unknown))
                continue
            if not dec:
                cell(c, "void", "no deciding certificate finished")
                continue
            fails, missing = [], []
            for r in dec:
                for u in r.get("running_units") or []:
                    v = (r.get("iso_both_bars") or {}).get(u)
                    if v is None:
                        missing.append([r["cert"], u])
                    elif not v:
                        fails.append([r["cert"], u])
            if fails:
                cell(c, "miss", detail=dict(n=len(dec), fails=fails, missing=missing, unfinished=unfinished))
            elif missing:
                cell(c, "void", "a both-bar value was not computed", dict(missing=missing, unfinished=unfinished))
            else:
                cell(c, "hit", detail=dict(n=len(dec), unfinished=unfinished))
        elif k == "band_refit":
            ent = [e for e in band_entries
                   if abs(float((e.get("overrides") or {}).get("dol_band", -1)) - c["dol_band"]) < 1e-12
                   and (e.get("overrides") or {}).get("slip") == c["slip"]
                   and os.path.basename(_norm(e.get("cert", ""))) == claim_name]
            if len(ent) != 1 or ent[0].get("error"):
                cell(c, "void", f"{len(ent)} refit entries" + (f": {ent[0].get('error')}" if ent else ""))
                continue
            e = ent[0]
            if not e.get("starts"):
                cell(c, "void", "the refit failed to finish (no start)")
                continue
            certs = e.get("certificate") or []
            if not certs:
                cell(c, "miss", "no certificate written (no member interior at hi within ln 10)",
                     dict(starts=e.get("starts")))
                continue
            cp = certs[0]
            cj = load_json(cp)
            if cj is None:
                cell(c, "void", "the written certificate is missing")
                continue
            kl = float(cj["metric"]["kl"])
            member = bool((cj.get("membership") or {}).get("ok"))
            v = ver.get(_norm(cp))
            if v is None:
                cell(c, "void", "the certificate was not verified in a separate process")
                continue
            ok = kl <= margins["power_0.10"] and member and v and "interior-hi" in (cj.get("roles") or [])
            cell(c, "hit" if ok else "miss",
                 detail=dict(kl=kl, member=member, verify=v, cert=cp,
                             edge_window=margins["power_0.10"] < kl <= 0.0660))
        elif k == "beta_none_within":
            bad_ov, entries = [], []
            for d in betas:
                runs = read_jsonl(os.path.join(d, "run.json"))
                for rj in runs:
                    if rj.get("overrides") != {"dol_band": 0.5, "slip": "iec"}:
                        bad_ov.append([d, rj.get("overrides")])
                entries += read_jsonl(os.path.join(d, "beta-refits.jsonl"))
            if bad_ov:
                cell(c, "void", "defect: a beta-refit folder ran at other overrides", dict(overrides=bad_ov))
                continue
            starts = [s for e in entries for rf in e.get("refits") or [] for s in rf.get("starts") or [] if "kl" in s]
            unfinished = [e.get("error") for e in entries if e.get("error")]
            unfinished += [[e.get("draw_id"), rf.get("kind"), rf.get("status")] for e in entries
                           for rf in e.get("refits") or [] if rf.get("status")]
            unfinished += [[e.get("draw_id"), rf.get("hid"), s.get("start"), s.get("error")] for e in entries
                           for rf in e.get("refits") or [] for s in rf.get("starts") or [] if s.get("error")]
            if not starts:
                cell(c, "void", "no beta refit finished", dict(unfinished=unfinished))
                continue
            within = [s for s in starts if s.get("member") and float(s["kl"]) <= c["kl"]]
            window = [s for s in starts if s.get("member") and c["kl"] < float(s["kl"]) <= 2.3026]
            cell(c, "miss" if within else "hit", detail=dict(n_starts=len(starts), within=within,
                                                            edge_window=window, unfinished=unfinished))
        else:
            cell(c, "void", f"unknown kind {k}")

    # construction checks (never hits)
    def cc(i, status, detail=None):
        ccs.append(dict(id=i, status=status, detail=detail))

    n = len(rows)
    bad = [r["cert"] for r in rows if not (r.get("own_verify") or {}).get("ok")]
    cc("CC-1", "pass" if n == cells["expected_certificates"] and not bad else "fail", dict(n=n, failed=bad))
    nm = [r["cert"] for r in finished if not (r["membership"].get("0.5") or {}).get("member")]
    cc("CC-2", "pass" if finished and not nm and len(finished) == n else "fail", dict(not_members=nm))
    d1 = [d for d in draws if cells["d1_draw_id_contains"] in d.get("draw_id", "")]
    ok3 = bool(d1)
    for d in d1:
        for bnd in ("0.5", "0.05"):
            wo = (d.get("w_star_outside") or {}).get(bnd) or {}
            chk = {x.get("check") for x in wo.get("rows") or []}
            f48 = any(x.get("check") == "f_dol_in_band" and round(float(x.get("value", 0)), 1) == 48.0
                      for x in wo.get("rows") or [])
            ok3 &= f48 and "slow_line" in chk
    cc("CC-3", "pass" if ok3 else "fail", dict(entries=d1))
    r = next((r for r in claim_rows if (r.get("own_verify") or {}).get("ok")), None)
    cj = load_json(r["cert"]) if r is not None else None
    if r is None or cj is None:
        cc("CC-4", "fail", "claim certificate not rechecked or unreadable")
    else:
        sides = cj.get("sides") or []
        sides_ok = len(sides) == 2 and all(s == "counted" for _, s in sides)
        cc("CC-4", "pass" if (r["membership"].get("0.5") or {}).get("member") and not cj.get("forced") and sides_ok
           else "fail", dict(member=r["membership"].get("0.5"), forced=cj.get("forced"), sides=sides))
    # CC-10: every certificate written in the stage verified in the separate process
    written = [t["certificate"] for r in rows for t in r.get("trades") or [] if t.get("certificate")]
    written += [t["certificate"] for e in claim_tr for t in e.get("trades") or [] if t.get("certificate")]
    written += [p for e in band_entries + extra_entries for p in e.get("certificate") or []]
    written = sorted({_norm(p) for p in written})
    notv = [p for p in written if p not in ver]
    badv = [p for p in written if p in ver and not ver[p]]
    cc("CC-10", "pass" if not notv and not badv else "fail",
       dict(n=len(written), not_verified=notv, failed=badv,
            in_process_failed=[v.get("cert") for v in tver if not v.get("ok")]))
    ct = [t for e in claim_tr for t in e.get("trades") or []]
    st11 = []
    for tgt in ("band:0.2", "k:0.8"):
        t = next((t for t in ct if t.get("target") == tgt), None)
        if t is None:
            st11.append((tgt, "fail", "no trade"))
        elif not t.get("member"):
            st11.append((tgt, "fail", t.get("failed")))
        elif "power_0.10" not in (t.get("fits") or []):
            st11.append((tgt, "trade failure", t.get("kl")))
        else:
            st11.append((tgt, "pass", t.get("kl")))
    cc("CC-11", "pass" if all(s == "pass" for _, s, _ in st11) else
       ("fail" if any(s == "fail" for _, s, _ in st11) else "trade failure"), st11)
    # CC-12: k10022 clean's twin and the world its twin_of names, both traded to the 0.05 Hz edge
    k22 = [r for r in finished if cells["k10022_clean_contains"] in _norm(r["cert"])]
    twins = [r for r in k22 if "threshold-twin" in (r.get("roles") or [])]
    st12 = []
    if len(twins) != 1:
        st12.append(("twin", "fail", f"{len(twins)} threshold twins"))
    else:
        tw = load_json(twins[0]["cert"]) or {}
        world = [r for r in k22 if os.path.basename(_norm(r["cert"])) == os.path.basename(_norm(tw.get("twin_of", "")))]
        if len(world) != 1:
            st12.append(("world", "fail", f"twin_of {tw.get('twin_of')!r} not among the rechecked certificates"))
        for r in twins + world:
            t = next((t for t in r.get("trades") or [] if t.get("target") == "band:0.05"), None)
            if t is None:
                st12.append((r["cert"], "fail", "no trade"))
            elif not t.get("member"):
                st12.append((r["cert"], "fail", t.get("failed")))
            elif "ln3" not in (t.get("fits") or []):
                st12.append((r["cert"], "trade failure", t.get("kl")))
            else:
                st12.append((r["cert"], "pass", t.get("kl")))
    cc("CC-12", "pass" if st12 and all(s == "pass" for _, s, _ in st12) else
       ("fail" if any(s == "fail" for _, s, _ in st12) else "trade failure"), st12)
    return res, ccs


def report(res, ccs):
    scored = [r for r in res if r["status"] in ("hit", "miss")]
    by = {}
    for r in scored:
        b = band_of(r["conf"])
        h, n = by.get(b, (0, 0))
        by[b] = (h + (r["status"] == "hit"), n + 1)
    brier = sum((r["conf"] - (r["status"] == "hit")) ** 2 for r in scored) / len(scored) if scored else None
    return dict(hits=sum(r["status"] == "hit" for r in scored), scored=len(scored), by_band=by, brier=brier,
                void=[(r["id"], r["why"]) for r in res if r["status"] == "void"], cells=res, construction=ccs)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True)
    ap.add_argument("--step0", nargs="+", default=[])
    ap.add_argument("--claim-trades", default=None)
    ap.add_argument("--band", nargs="+", default=[])
    ap.add_argument("--band-extra", nargs="+", default=[])
    ap.add_argument("--beta", nargs="+", default=[])
    ap.add_argument("--verify-json", nargs="+", default=[])
    ap.add_argument("--json-out", default=None)
    a = ap.parse_args(argv)
    with open(a.cells, encoding="utf-8") as fh:
        cells = json.load(fh)
    verify = [v for p in a.verify_json for v in read_concat_json(p)]
    res, ccs = score(cells, a.step0, a.claim_trades, a.band, a.band_extra, a.beta, verify)
    rep = report(res, ccs)
    for r in res:
        print(f"{r['id']:16s} conf {r['conf']:.2f}  {r['status']:5s}  {r['why']}")
    for c in ccs:
        print(f"{c['id']:16s} {c['status']}")
    print(json.dumps({k: rep[k] for k in ("hits", "scored", "by_band", "brier", "void")}, indent=1))
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rep, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
