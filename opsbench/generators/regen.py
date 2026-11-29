"""The regeneration check of freeze-0b (PREREGISTRATION 7, "freeze-0b"; sealed appendix A6.15).

With the current code, every freeze-0a task (``FREEZE_0A``: ops-f1-003 and ops-f4-001..003) is written again into a
scratch folder (``<out>/bundles``, ``<out>/truth``, ``<out>/work``), through the same functions the generation uses
(``devset.screen_draw``, ``validate_screened``, ``write_realisation``, ``accepted_meta``, ``truthfile.truth_document``),
and compared with the files on disk:

* bundles r1..r3 must be byte-identical (every file; the realisation digests are reported);
* truth.json and meta.json: every field that differs is listed with its old and new value (fields that record
  when or how long, ``seconds``, ``timing``, ``checkpoint``, are marked as such).

A task with a checkpoint (ops-f1-003) is validated from a copy of it, so its rows are replayed and nothing is
recomputed while the checkpoint carries the current content hash; the real checkpoint is never written. A task
without one (the F4 tasks, generated before checkpoints existed) is drawn again and validated again: F4's Monte
Carlo, one job per task on the scheduler in courtesy mode. A task the current code rejects is reported: it must be
redrawn (PREREGISTRATION 7). Nothing on disk outside ``<out>`` is written.

``rewrite_texts`` (``generators rewrite-texts``; sealed appendix A6.17) is the other tool here: it rewrites the
question files of existing bundles (task.md, task.json) with the current writers, from each bundle's own draw, with no
validation and no pool; an accepted task's truth.json gets task.json's key names and its meta.json the datasheet
answers under those names. Every other file of a bundle must be byte-identical to what the writers make from the draw,
or the task is left as it is.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import time

FREEZE_0A = ("ops-f1-003", "ops-f4-001", "ops-f4-002", "ops-f4-003")
VOLATILE = ("seconds", "timing", "checkpoint", "screen_passed")  # when and how long, and where: expected to differ
# the known causes of a difference between a freeze-0a file and its regeneration: (file kind, field or field prefix,
# cause); the first match wins, and a difference with no match is reported as unexplained
CAUSES = (
    ("truth", "r2_applies", "freeze-0b: truth.json's new top-level field, whether R2 is a reference of the task "
                            "(PREREGISTRATION 6.5, INTERFACE.md; sealed appendix A6.15)"),
    ("meta", "content_hash", "freeze-0b: meta.json records the content hash the truth was produced under (A6.15, "
                             "A6.16)"),
    ("meta", "content_hash_full", "freeze-0b: meta.json records the content hash the truth was produced under"),
    ("meta", "r1_moved_from", "freeze-0b: new meta.json field (A6.15)"),
    ("meta", "screen_passed", "freeze-0b: new meta.json field, when the draw passed the screen (A6.15, A6.16)"),
    ("meta", "report.info.r2_first_three", "freeze-0b: R2 on realisations 1 to 3 (PREREGISTRATION 6.5; A6.15)"),
    ("meta", "n_max", "written by the freeze-0b generation code; the generator stage of 2026-09-25 did not record it"),
    ("meta", "n_real", "freeze-0b meta.json records the sequential rule's stopping count as n_real; an F4 "
                       "validation has no sequential stop (its Monte Carlo size, 200, is n_max), so n_real is "
                       "null; the 2026-09-25 generator stage wrote the Monte Carlo size there"),
    ("meta", "checkpoint", "the path of the draw's checkpoint in this run (the generator stage had none)"),
    ("meta", "seconds", "this run's time"),
    ("meta", "report.timing", "this run's times"),
)


def marker_path(tdir, name):
    """The scratch folder's record of what ``<tdir>/<name>`` was written from (attempt, realisation index, code):
    next to the realisation directory, so that it is not part of the bundle."""
    return os.path.join(tdir, f"{name}.written.json")


def field_cause(kind, field):
    """The known cause of a difference in ``field`` of a truth or meta file (``CAUSES``), or None."""
    for k, prefix, cause in CAUSES:
        if k == kind and (field == prefix or field.startswith(prefix + ".") or field.startswith(prefix + "[")):
            return cause
    return None


# ------------------------------------------------------------------------------------------ comparisons


def flatten(x, prefix=""):
    """[(path, leaf)] of a JSON value (dict keys joined by '.', list items as [i]; an empty container is a leaf)."""
    out = []
    if isinstance(x, dict):
        if not x:
            out.append((prefix, {}))
        for k, v in x.items():
            out += flatten(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(x, list):
        if not x:
            out.append((prefix, []))
        for i, v in enumerate(x):
            out += flatten(v, f"{prefix}[{i}]")
    else:
        out.append((prefix, x))
    return out


def _same(a, b):
    """Exactly the same JSON value: the same type (1 and 1.0 differ, as their text does) and value (NaN equals NaN)."""
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return type(a) is type(b) and a == b


def json_differences(old, new) -> list:
    """Every field of two JSON documents that differs: [{field, old, new, volatile}] ('absent' where a field exists in
    one only). Values compare exactly (a float must be the same float)."""
    fo, fn = dict(flatten(old)), dict(flatten(new))
    out = []
    for p in sorted(set(fo) | set(fn), key=lambda s: (s.split(".")[0], s)):
        a, b = fo.get(p, "absent"), fn.get(p, "absent")
        if p in fo and p in fn and _same(a, b):
            continue
        vol = any(part.split("[")[0] in VOLATILE for part in p.split("."))
        out.append(dict(field=p, old=a, new=b, volatile=vol))
    return out


def _files(d):
    out = {}
    for root, _, names in os.walk(d):
        for f in names:
            p = os.path.join(root, f)
            out[os.path.relpath(p, d).replace(os.sep, "/")] = p
    return out


def compare_dirs(old, new) -> dict:
    """Byte comparison of two realisation directories: identical, and the files missing, extra or changed."""
    from .devset import realisation_digest

    fo, fn = _files(old) if os.path.isdir(old) else {}, _files(new) if os.path.isdir(new) else {}
    changed = []
    for rel in sorted(set(fo) & set(fn)):
        with open(fo[rel], "rb") as a, open(fn[rel], "rb") as b:
            if a.read() != b.read():
                changed.append(rel)
    missing, extra = sorted(set(fo) - set(fn)), sorted(set(fn) - set(fo))
    return dict(identical=bool(fo) and not (changed or missing or extra), changed=changed, missing=missing,
                extra=extra, old_digest=realisation_digest(old), new_digest=realisation_digest(new))


# ------------------------------------------------------------------------------------------ one task


ASIMOV_S = 900.0  # an F1/F2 draw's Asimov stages, CPU seconds (A6.12: 305 + 96 + 404 s on ops-f1-003)
DRAW_BUNDLES_S = 120.0  # a draw and three bundles


def _row_seconds(ck):
    total, n = 0.0, 0
    path = os.path.join(ck, "realisations.jsonl")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    total += float(json.loads(ln).get("s", 0.0))
                    n += 1
                except (ValueError, AttributeError):
                    continue
    return total, n


def estimate(tasks, truth_root, work_root, set_name="dev", recompute=False, bundles_only=False) -> dict:
    """{task: (CPU seconds, how)}. From a checkpoint of the current code: its rows are replayed, so only the bundles
    cost (about 3 minutes). A checkpoint of other code: the bundles only from a new draw, or with ``recompute`` the
    CPU its rows took plus the Asimov stages. No checkpoint (F4): a new draw and the accepted attempt's time in
    meta.json (F4: its single validation job, measured under load at generation)."""
    from validation.seqval import code_hash

    from .truthfile import read_json

    out = {}
    for t in tasks:
        meta = read_json(os.path.join(truth_root, set_name, f"{t}.meta.json")) or {}
        ck = os.path.join(work_root, "checkpoints", set_name, t, f"a{int(meta.get('attempt', 0)):03d}")
        ckm = read_json(os.path.join(ck, "meta.json"))
        if bundles_only:
            out[t] = (DRAW_BUNDLES_S, "bundles only (a draw and 3 bundles)")
        elif ckm is not None and ckm.get("code") == code_hash():
            out[t] = (180.0, "replayed from a copy of its checkpoint (current content hash): 3 bundles")
        elif ckm is not None:
            s, n = _row_seconds(ck)
            if recompute:
                out[t] = (s + ASIMOV_S + DRAW_BUNDLES_S, f"recomputed: its {n} rows took {s / 3600:.1f} CPU-hours, "
                                                        "plus the Asimov stages, the draw and 3 bundles")
            else:
                out[t] = (DRAW_BUNDLES_S, f"its checkpoint carries {ckm.get('code')}, not {code_hash()}: bundles only "
                                          "from a new draw (--recompute validates it again)")
        else:
            out[t] = (float(meta.get("seconds") or 0.0) + DRAW_BUNDLES_S,
                      "drawn and validated again (the accepted attempt's time in meta.json, plus the draw and 3 "
                      "bundles)")
    return out


def regen_task(rt, task_id, *, out_root, truth_root, work_root, bundles_root, set_name="dev", set_seed=None,
               n_max=200, bundles_only=False, recompute=False, log=print, prio=(0, 1)):
    """Write one task again into ``out_root`` and compare it with the files on disk (module docstring). Returns the
    task's record: bundles (per realisation), truth and meta differences, and notes."""
    from validation.seqval import code_hash, open_checkpoint

    from .cells import PUBLIC_SEED, slot_table
    from .devset import (
        K_REAL,
        _fmt_time,
        _read_log,
        accepted_meta,
        code_mismatch,
        install,
        log_path,
        realisation_digest,
        report_summary,
        screen_draw,
        screen_passed_at,
        ticket_options,
        validate_screened,
        write_realisation,
    )
    from .scheduler import job_draw, load_task
    from .truthfile import dump, read_json, truth_document

    T0 = time.perf_counter()
    rec = dict(task_id=task_id, notes=["bundles only: not validated"] if bundles_only else [])
    slot = next(s for s in slot_table(set_name, set_seed if set_seed is not None else PUBLIC_SEED)
                if s.task_id == task_id)
    old_meta = read_json(os.path.join(truth_root, set_name, f"{task_id}.meta.json"))
    old_truth = read_json(os.path.join(truth_root, set_name, f"{task_id}.truth.json"))
    if old_meta is None or old_truth is None:
        rec["notes"].append("no truth or meta on disk: nothing to regenerate")
        return rec
    attempt = int(old_meta["attempt"])
    rec["attempt"] = attempt
    out_work = os.path.join(out_root, "work")
    out_bundles = os.path.join(out_root, "bundles")
    out_truth = os.path.join(out_root, "truth")
    rel = os.path.join("checkpoints", set_name, task_id, f"a{attempt:03d}")
    src, dst = os.path.join(work_root, rel), os.path.join(out_work, rel)
    validate = not bundles_only
    if os.path.isdir(src) and not os.path.isdir(dst):
        code = (read_json(os.path.join(src, "meta.json")) or {}).get("code")
        if code == code_hash() or recompute:
            shutil.copytree(src, dst)
            rec["notes"].append(("bundles written from" if bundles_only else "validated from")
                                + f" a copy of its checkpoint {rel.replace(os.sep, '/')} (code {code})"
                                + ("; it is recomputed" if code != code_hash() and not bundles_only else ""))
        else:
            validate = False
            rec["notes"].append(f"its checkpoint carries content hash {code}, not the current {code_hash()}: not "
                                "validated (--recompute recomputes it); the bundles are written from a new draw")
    ck = open_checkpoint(dst, log)
    tag = f"regen {task_id}/a{attempt}"
    if not ck.has("draw.json"):
        dr = rt.call(job_draw, ck.path, slot, set_seed if set_seed is not None else PUBLIC_SEED, set_name, attempt,
                     prio=prio)
        ck.save_json("draw.json", {k: v for k, v in dr.items() if k != "trace"})
    dr = ck.load_json("draw.json")
    if dr["status"] != "ok":
        rec.update(rejected=True, stage="draw")
        rec["notes"].append(f"the current code does not draw the task: {dr['status']} {dr.get('detail')}; it must be "
                            "redrawn")
        return rec
    task = load_task(ck.path)
    opts = ticket_options(task) if task.family == "F3" else None
    ks = [int(old_meta["realisation_index"][f"r{j + 1}"]) for j in range(K_REAL)]
    rep = summ = sc = None
    if validate:
        rej, sc = screen_draw(rt, ck, task, prio, log, tag)
        if rej:
            rec.update(rejected=True, stage="screen", rejections=rej)
            rec["notes"].append("the current code rejects the task at the screen: it must be redrawn")
            return rec
        if task.family == "F4" and ck.has("regen_f4_validation.pkl"):  # one job of up to an hour: kept for a rerun
            rep, stage, rej, ok = ck.load("regen_f4_validation.pkl")
        else:
            rep, stage, rej, ok = validate_screened(rt, ck, task, prio, log, tag, n_max)
            if task.family == "F4":
                ck.save("regen_f4_validation.pkl", (rep, stage, rej, ok))
        if not ok:
            rec.update(rejected=True, stage=stage, rejections=rej)
            rec["notes"].append("the current code rejects the task: it must be redrawn")
            return rec
        summ = report_summary(task, rep)
        truth, ks_new = truth_document(task, rep, K_REAL)
        if ks_new != ks:
            rec["notes"].append(f"r1..r3 are now realisations {ks_new}, were {ks}")
        ks = ks_new
    tdir = os.path.join(out_bundles, set_name, task_id)
    sizes = {}
    for j, k in enumerate(ks):
        name = f"r{j + 1}"
        final = os.path.join(tdir, name)
        want = dict(attempt=attempt, realisation_index=int(k), code=code_hash())
        mark = marker_path(tdir, name)
        if os.path.isdir(final) and read_json(mark) != want:
            # written for another realisation index, attempt or code (a --bundles-only run, an earlier check, or
            # a scratch folder of older tooling without markers): this is the scratch folder's own copy, rewritten
            shutil.rmtree(final)
        if not os.path.isdir(final):
            if os.path.exists(mark):
                os.remove(mark)
            n, _, tmp = write_realisation(rt, ck.path, slot, set_name, out_bundles, name, k, opts, prio)
            install(tmp, final)
            dump(mark, want)
        sizes[name] = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(final) for f in fs)
    rec["bundles"] = {f"r{j + 1}": compare_dirs(os.path.join(bundles_root, set_name, task_id, f"r{j + 1}"),
                                               os.path.join(tdir, f"r{j + 1}")) for j in range(K_REAL)}
    rec["bundles_identical"] = all(v["identical"] for v in rec["bundles"].values())
    if validate:
        why = code_mismatch(ck.path)
        if why:  # the truth must name the code that produced it: the check stops
            raise RuntimeError(f"regen {task_id}: not writing its truth: {why}")
        at, _ = screen_passed_at(_read_log(log_path(work_root, slot)), attempt)
        meta = accepted_meta(slot, task, rep, summ, attempt=attempt, ks=ks, sizes=sizes, screen=sc,
                             faults=dr.get("faults"), n_max=n_max, stream=set_name,
                             seconds=time.perf_counter() - T0, checkpoint=rel.replace(os.sep, "/"),
                             r1_moved_from=None if ks[0] == 1 else 1,
                             screen_passed=_fmt_time(at) if at is not None else old_meta.get("screen_passed"))
        os.makedirs(os.path.join(out_truth, set_name), exist_ok=True)
        tp = os.path.join(out_truth, set_name, f"{task_id}.truth.json")
        mp = os.path.join(out_truth, set_name, f"{task_id}.meta.json")
        dump(mp, meta)
        dump(tp, truth)
        rec["truth"] = json_differences(old_truth, read_json(tp))
        rec["meta"] = json_differences(old_meta, read_json(mp))
    rec["digests"] = {f"r{j + 1}": realisation_digest(os.path.join(tdir, f"r{j + 1}")) for j in range(K_REAL)}
    rec["seconds"] = round(time.perf_counter() - T0, 1)
    return rec


# ------------------------------------------------------------------------------------------ the check


def regen_check(rt, tasks=FREEZE_0A, *, out_root, truth_root, work_root, bundles_root, set_name="dev", n_max=200,
                bundles_only=False, recompute=False, log=print):
    """Run ``regen_task`` for every task (one driver thread each on the shared pool) and write
    ``<out>/regen-report.json``. Returns (report, Markdown summary)."""
    from concurrent.futures import ThreadPoolExecutor

    os.makedirs(out_root, exist_ok=True)

    def one(i_t):
        i, t = i_t
        return regen_task(rt, t, out_root=out_root, truth_root=truth_root, work_root=work_root,
                          bundles_root=bundles_root, set_name=set_name, n_max=n_max, bundles_only=bundles_only,
                          recompute=recompute, log=log, prio=(0, 1, i))

    with ThreadPoolExecutor(max_workers=max(1, len(tasks))) as tp:
        recs = list(tp.map(one, enumerate(tasks)))
    report = dict(date=time.strftime("%Y-%m-%d %H:%M"), tasks=list(tasks), bundles_only=bundles_only, results=recs)
    from validation.seqval import code_hash_full

    report["content_hash_full"] = code_hash_full()
    with open(os.path.join(out_root, "regen-report.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, indent=1, default=str)
    return report, summary(report)


def _v(x):
    s = json.dumps(x, default=str)
    return s if len(s) <= 120 else s[:117] + "..."


def summary(report) -> str:
    L = [f"# Regeneration check, {report['date']}" + (" (bundles only)" if report.get("bundles_only") else ""), "",
         f"Content hash `{report.get('content_hash_full')}`.", ""]
    for r in report["results"]:
        L.append(f"## {r['task_id']} (attempt {r.get('attempt')})")
        for n in r.get("notes", []):
            L.append(f"- {n}")
        if r.get("rejected"):
            L.append(f"- **REJECTED at the {r.get('stage')} stage** {r.get('rejections', '')}: redraw the task")
        for name, b in (r.get("bundles") or {}).items():
            if b["identical"]:
                L.append(f"- {name}: byte-identical (digest `{b['new_digest']}`)")
            else:
                L.append(f"- **{name}: DIFFERS** (changed {b['changed']}, missing {b['missing']}, extra {b['extra']}; "
                         f"old digest `{b['old_digest']}`, new `{b['new_digest']}`)")
        for kind in ("truth", "meta"):
            if kind not in r:
                continue
            d = r[kind]
            hard = [x for x in d if not x["volatile"]]
            L.append(f"- {kind}.json: {len(d)} differing fields ({len(hard)} not volatile)" + (":" if d else ""))
            for x in d:
                vol = " (volatile)" if x["volatile"] else ""
                cause = field_cause(kind, x["field"])
                L.append(f"  - `{x['field']}`{vol}: {_v(x['old'])} -> {_v(x['new'])}"
                         + (f" ({cause})" if cause else "" if x["volatile"] else " (**cause unknown**)"))
        L.append("")
    why = install_check(report)
    L.append("Install (`regen-check --install`): " + ("possible" if not why else "refused: " + "; ".join(why)))
    return "\n".join(L)


# ------------------------------------------------------------------------------------------ install


def _sha256(path):
    import hashlib

    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def install_check(report) -> list:
    """Why the regenerated truth and meta files of a check must not replace the files on disk ([]: they may). The
    check must be a full one (not ``--bundles-only``) made with the current code, every task validated and accepted,
    and every bundle byte-identical (PREREGISTRATION 7: a changed bundle or a rejected task is a redraw, not a
    replacement)."""
    from validation.seqval import code_hash_full

    why = []
    if report.get("bundles_only"):
        why.append("a --bundles-only check writes no truth or meta")
    if report.get("content_hash_full") != code_hash_full():
        why.append(f"the check was made under {str(report.get('content_hash_full'))[:16]}, the code is now "
                   f"{code_hash_full()[:16]}: run the check again")
    for r in report.get("results", []):
        t = r["task_id"]
        if r.get("rejected"):
            why.append(f"{t} is rejected at the {r.get('stage')} stage: it must be redrawn")
        elif not r.get("bundles_identical"):
            why.append(f"{t}'s bundles differ: the pilot's sessions on it are superseded and it is not a replacement")
        elif "truth" not in r or "meta" not in r:
            why.append(f"{t} was not validated ({'; '.join(r.get('notes', [])) or 'no truth written'})")
    return why


def install_regenerated(report, out_root, truth_root, set_name="dev", log=print):
    """Replace each freeze-0a truth file and validity report that the check found different by its regeneration
    (PREREGISTRATION 7, freeze-0b: "A truth file or validity report that differs is replaced and recorded in
    FREEZES.md with each difference and its cause"; review of 2026-09-26, finding 6). Refused as a whole unless
    ``install_check`` is empty. The old file is first copied to ``<truth>/<set>_superseded/freeze-0a/`` (kept, never
    deleted), then the new one replaces it atomically, meta.json before truth.json, so a truth file exists at every
    moment and a rerun after a kill completes the step (a file replaced earlier is listed against its kept copy).
    Returns (record, Markdown for FREEZES.md: every file with its old and new SHA-256 and every difference with its
    cause); both are also written to ``<out>/regen-install-<date>.{json,md}``, one pair per install."""
    from .truthfile import read_json

    why = install_check(report)
    if why:
        raise ValueError("the regenerated files are not installed: " + "; ".join(why))
    kept_dir = os.path.join(truth_root, f"{set_name}_superseded", "freeze-0a")
    rel = lambda p: os.path.relpath(p, truth_root).replace(os.sep, "/")  # noqa: E731
    rec = dict(date=time.strftime("%Y-%m-%d %H:%M"), content_hash_full=report.get("content_hash_full"),
               check=report.get("date"), files=[])
    L = [f"Regeneration check of {', '.join(r['task_id'] for r in report['results'])} with content hash "
         f"`{report.get('content_hash_full')}` ({report.get('date')}); installed {rec['date']}.", "",
         "Bundles (every realisation byte-identical to the committed one):", ""]
    for r in report["results"]:
        L.append(f"- {r['task_id']}: " + ", ".join(f"{n} `{d}`" for n, d in (r.get("digests") or {}).items()))
    L += ["", "| File | freeze-0a SHA-256 | Now | Kept as |", "|---|---|---|---|"]
    diffs_md, unknown = [], []
    for r in report["results"]:
        tid = r["task_id"]
        for kind in ("meta", "truth"):  # truth.json last: it marks the task done
            cur = os.path.join(truth_root, set_name, f"{tid}.{kind}.json")
            new = os.path.join(out_root, "truth", set_name, f"{tid}.{kind}.json")
            old_sha, new_sha = _sha256(cur), _sha256(new)
            if new_sha is None:
                raise ValueError(f"{new} is missing: run the check again")
            d = r.get(kind) or []
            hard = [x for x in d if not x["volatile"]]
            entry = dict(file=f"{tid}.{kind}.json", old=old_sha, new=new_sha, differences=len(d), kept=None,
                         replaced=False)
            earlier = os.path.join(kept_dir, f"{tid}.{kind}.json")
            earlier_sha = _sha256(earlier)
            same = old_sha == new_sha or not hard
            if same and earlier_sha not in (None, old_sha):
                # the file on disk is already a regeneration (an earlier install, or one cut by a kill): it stays,
                # and it is listed against the kept freeze-0a file
                d = json_differences(read_json(earlier), read_json(cur))
                entry.update(old=earlier_sha, new=old_sha, differences=len(d), kept=rel(earlier),
                             installed_earlier=True)
            elif same:
                # identical, or only this run's times differ: the file on disk stays (its SHA-256 may be recorded)
                entry.update(new=old_sha, differences=0)
                d = []
            else:
                if old_sha is not None:
                    os.makedirs(kept_dir, exist_ok=True)
                    dest, i = earlier, 1
                    while os.path.exists(dest) and _sha256(dest) != old_sha:
                        i += 1
                        dest = os.path.join(kept_dir, f"{tid}.{kind}-{i}.json")
                    if not os.path.exists(dest):
                        shutil.copyfile(cur, dest)
                    entry["kept"] = rel(dest)
                tmp = f"{cur}.install.tmp"
                shutil.copyfile(new, tmp)
                os.replace(tmp, cur)
                entry["replaced"] = True
                log(f"installed {entry['file']} ({old_sha and old_sha[:16]} -> {new_sha[:16]}; the old file kept as "
                    f"{entry['kept']})")
            rec["files"].append(entry)
            L.append(f"| {entry['file']} | `{entry['old']}` | "
                     + (f"`{entry['new']}`" if entry["old"] != entry["new"] else "unchanged")
                     + f" | {entry['kept'] or '-'} |")
            if d:
                diffs_md.append(f"- **{entry['file']}** ({len(d)} differing fields):")
                for x in d:
                    if x["volatile"]:
                        continue
                    cause = field_cause(kind, x["field"])
                    if cause is None:
                        unknown.append(f"{entry['file']}: {x['field']}")
                    diffs_md.append(f"  - `{x['field']}`: {_v(x['old'])} -> {_v(x['new'])}. "
                                    + (cause or "**Cause unknown: find it before recording this**") + ".")
                vol = [x["field"] for x in d if x["volatile"]]
                if vol:
                    diffs_md.append(f"  - this run's times and paths (volatile): {', '.join(f'`{v}`' for v in vol)}.")
    L += ["", "Differences and their causes:", ""] + (diffs_md or ["- none"])
    if unknown:
        L += ["", f"**{len(unknown)} differences have no known cause**: find each before recording it in FREEZES.md."]
    rec["unexplained"] = unknown
    rec["installed"] = sum(1 for f in rec["files"] if f["replaced"])
    if not rec["installed"]:
        L += ["", "Nothing was replaced by this run: the files on disk are already the regenerated ones."]
    text = "\n".join(L) + "\n"
    stamp = base = time.strftime("%Y%m%d-%H%M%S")  # one listing per install: a rerun never overwrites an earlier one
    i = 1
    while os.path.exists(os.path.join(out_root, f"regen-install-{stamp}.md")):
        i += 1
        stamp = f"{base}-{i}"
    rec["listing"] = f"regen-install-{stamp}.md"
    with open(os.path.join(out_root, f"regen-install-{stamp}.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rec, fh, indent=1)
    with open(os.path.join(out_root, f"regen-install-{stamp}.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return rec, text


# ------------------------------------------------------------------------------------------ rewriting the texts

REWRITE_WHY = ("the bundle writers' conformance fixes of 2026-09-26 (sealed appendix A6.17): task.json's key names, "
               "the sensor-fault vocabulary bounds and sign convention, vocabulary fault names, at least three "
               "resolving options, option locations")


def _bytes_of(d):
    out = {}
    for rel, p in _files(d).items():
        with open(p, "rb") as fh:
            out[rel] = fh.read()
    return out


def text_changes(task, slot, set_name, rdir, options, doc):
    """({file: new bytes}, [problems]) of the realisation directory ``rdir``: the question files
    (``bundle.TEXT_FILES``, task.md and task.json) that the current writers make differently from ``task``, and every
    other file of ``rdir`` that differs from what the writers make from the draw (plant.md, tables/*.csv, plant.inp,
    events.csv; the historian export must exist). A problem means the draw is not the bundle's, or a writer of the
    data files has changed: nothing of the task may then be rewritten."""
    import tempfile

    from .bundle import TEXT_FILES, write_document_files, write_text_files

    tmp = tempfile.mkdtemp(prefix="opsbench-rewrite-")
    try:
        write_text_files(task, slot, set_name, tmp, options, doc)
        write_document_files(task, tmp, doc)
        new = _bytes_of(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    old = _bytes_of(rdir)
    problems = [f"{rel} is missing" for rel in (*TEXT_FILES, "data/historian.csv") if rel not in old]
    for rel in sorted((set(new) | set(old)) - set(TEXT_FILES) - {"data/historian.csv"}):
        if rel not in old:
            problems.append(f"{rel} is missing")
        elif rel not in new:
            problems.append(f"{rel} is not a file the writers make")
        elif old[rel] != new[rel]:
            problems.append(f"{rel} differs from what the writers make from the draw")
    return {rel: new[rel] for rel in TEXT_FILES if old.get(rel) != new[rel]}, problems


def _event(lpath, task_id, attempt, name, **kw):
    from .devset import _log

    os.makedirs(os.path.dirname(lpath), exist_ok=True)
    _log(lpath, dict(task_id=task_id, attempt=int(attempt), event=name, time=time.strftime("%Y-%m-%d %H:%M:%S"),
                     **kw))


def _logged_digest(recs, attempt, name):
    """The digest the attempt log last recorded for realisation directory ``name`` of ``attempt`` (None: none)."""
    out = None
    for r in recs:
        if r.get("attempt") != attempt:
            continue
        ev = r.get("event")
        if name == "r1" and ev in ("r1_written", "r1_moved"):
            out = r.get("digest")
        elif ev == "later_written" and name in (r.get("realisations") or {}):
            out = r["realisations"][name].get("digest")
        elif ev == "rewritten" and r.get("realisation") == name:
            out = r.get("digest")
    return out


def _completion(name, **kw):
    """(event name, fields) that records realisation directory ``name`` as rewritten: r1 by an ``r1_written`` event, so
    that ``devset`` (``bundle_owner``, ``accept``'s digest check, ``move_r1``) takes the new r1 as the attempt's."""
    if name == "r1":
        return "r1_written", dict(kw, rewritten=True)
    return "rewritten", dict(kw, realisation=name)


def _pending_rewrites(recs, attempt):
    """{name: intent} of the rewrites of ``attempt`` whose ``rewriting`` intent has no completion after it."""
    pend = {}
    for r in recs:
        if r.get("attempt") != attempt:
            continue
        ev = r.get("event")
        if ev == "rewriting":
            pend[r["realisation"]] = r
        elif ev == "r1_written" and r.get("rewritten") and r.get("digest") == (pend.get("r1") or {}).get("digest"):
            pend.pop("r1", None)
        elif ev == "rewritten" and r.get("digest") == (pend.get(r.get("realisation")) or {}).get("digest"):
            pend.pop(r["realisation"], None)
    return pend


def rewrite_task(slot, *, bundles_root, truth_root, work_root, checkpoints, set_seed, dry_run=False,
                 draw_missing=False, log=print, stamp=None):
    """Rewrite one task's question files (module docstring, ``rewrite_texts``). Returns its record: ``state``
    (``rewritten``, ``would rewrite``, ``unchanged``, ``refused``, ``skipped`` or ``no bundle``), the changed files per
    realisation with the old and new digests, the truth and meta changes, and notes."""
    from .bundle import answer_key
    from .devset import (
        _free,
        _read_log,
        _rename,
        bundle_owner,
        closed_attempts,
        datasheet_answers,
        dir_bytes,
        log_path,
        realisation_digest,
        ticket_options,
    )
    from .plantdoc import plant_document
    from .scheduler import load_task
    from .screen import jsonable
    from .truthfile import dump, read_json, renamed_keys

    tid, set_name = slot.task_id, slot.set
    rec = dict(task_id=tid, state=None, realisations={}, notes=[])
    bdir = os.path.join(bundles_root, set_name, tid)

    def realisations():
        return sorted((n for n in (os.listdir(bdir) if os.path.isdir(bdir) else [])
                       if re.fullmatch(r"r[1-9]\d*", n) and os.path.isdir(os.path.join(bdir, n))),
                      key=lambda n: int(n[1:]))

    if not realisations() and not os.path.isdir(os.path.join(bundles_root, ".tmp", "rewrite", set_name, tid)):
        rec["state"] = "no bundle"
        return rec
    lpath = log_path(work_root, slot)
    recs = _read_log(lpath)
    tpath = os.path.join(truth_root, set_name, f"{tid}.truth.json")
    mpath = os.path.join(truth_root, set_name, f"{tid}.meta.json")
    truth, meta = read_json(tpath), read_json(mpath)
    owner = bundle_owner(recs)
    attempt = int(meta["attempt"]) if truth is not None and meta is not None else owner
    rec["attempt"], rec["accepted"] = attempt, truth is not None

    def refuse(why):
        rec["state"] = "refused"
        rec["notes"].append(why)
        log(f"[{tid}] not rewritten: {why}")
        return rec

    if attempt is None:
        return refuse("no attempt log names the attempt whose bundle this is")
    if owner is not None and owner != attempt:
        return refuse(f"the attempt log gives the bundle to attempt {owner}, meta.json to attempt {attempt}")
    if attempt in closed_attempts(recs):
        return refuse(f"attempt {attempt} was rejected and its bundle is still in the set: the next generation run "
                      "moves it out")
    moves = [r["event"] for r in recs if r.get("attempt") == attempt and r.get("event") in ("r1_moving", "r1_moved")]
    if moves and moves[-1] == "r1_moving":
        return refuse("a move of r1 at acceptance was cut by a stop: the next generation run completes it")
    # a rewrite cut by a kill: completed from its logged intent, or refused
    for name, it in _pending_rewrites(recs, attempt).items():
        rdir = os.path.join(bdir, name)
        tmp = os.path.join(bundles_root, ".tmp", "rewrite", set_name, tid, name)
        cur = realisation_digest(rdir)
        if cur == it["old_digest"]:
            continue  # the old directory never moved: it is rewritten again below
        installable = (cur is None and realisation_digest(tmp) == it["digest"]
                       and realisation_digest(os.path.join(bundles_root, *it["kept"].split("/"))) == it["old_digest"])
        if cur != it["digest"] and not installable:
            return refuse(f"a rewrite of {name} was cut and cannot be completed (the directory is "
                          f"{'missing' if cur is None else 'neither the old nor the new one'})")
        if dry_run:
            return refuse(f"a rewrite of {name} was cut by a stop: run without --dry-run to complete it")
        if installable:
            _rename(tmp, rdir)
        ev, kw = _completion(name, digest=it["digest"], old_digest=it["old_digest"], kept=it["kept"],
                             files=it.get("files"), bytes=dir_bytes(rdir), completed_after_a_stop=True)
        _event(lpath, tid, attempt, ev, **kw)
        recs = _read_log(lpath)
        rec["notes"].append(f"{name}: a rewrite cut by a stop was completed")
    names = realisations()
    if not names:
        return refuse("no realisation directory is in the set")
    for name in names:
        want = _logged_digest(recs, attempt, name)
        cur = realisation_digest(os.path.join(bdir, name))
        if want is None:
            rec["notes"].append(f"{name}: no digest in the attempt log (written before the bundle events)")
        elif want != cur:
            return refuse(f"{name} differs from the digest the attempt log records for it")
    # the draw that wrote the bundle
    ck = os.path.join(checkpoints, set_name, tid, f"a{attempt:03d}")
    if os.path.exists(os.path.join(ck, "task.pkl")):
        task = load_task(ck)
        rec["draw"] = f"checkpoint {set_name}/{tid}/a{attempt:03d}"
    elif draw_missing:
        from .draws import Redraw, draw_task

        try:
            task = draw_task(slot, set_seed, set_name, attempt)
        except Redraw as e:
            return refuse(f"attempt {attempt} is now a redraw ({e})")
        rec["draw"] = "drawn again in this process"
    else:
        rec["state"] = "skipped"
        rec["notes"].append("no checkpoint holds the draw (drawn before checkpoints existed); --draw-missing draws it "
                            "again in this process")
        return rec
    if task.task_id != tid:
        return refuse(f"the draw is task {task.task_id}")
    opts = ticket_options(task) if task.family == "F3" else None
    from .mutation import documented_view

    view = documented_view(task)  # the task itself unless it is a mutated research draw (generators.mutation)
    doc = plant_document(view)
    changes = {}
    for name in names:
        ch, problems = text_changes(view, slot, set_name, os.path.join(bdir, name), opts, doc)
        if problems:
            return refuse(f"{name}: " + "; ".join(problems))
        changes[name] = ch
    base_changes = {n: ch for n, ch in changes.items() if ch}
    if len({tuple(sorted(ch)) for ch in changes.values()}) > 1:  # a mixed state (writers changed during a run)
        rec["notes"].append("the realisations' question files differed from each other: " + ", ".join(
            f"{n} {sorted(ch) or 'current'}" for n, ch in changes.items()) + "; all are now the current writers'")
    # truth.json and meta.json of an accepted task
    truth_new = meta_new = None
    if truth is not None:
        keys = renamed_keys(truth["keys"])
        if list(keys) != list(truth["keys"]):
            truth_new = dict(truth, keys=keys)
            rec["truth_keys"] = {k: answer_key(k) for k in truth["keys"] if answer_key(k) != k}
        ds = jsonable(datasheet_answers(task))
        if meta is not None and (ds != meta.get("datasheet") or base_changes):
            meta_new = dict(meta, datasheet=ds)
            if ds != meta.get("datasheet"):
                rec["meta_datasheet"] = {"old": meta.get("datasheet"), "new": ds}
    if not base_changes and truth_new is None and meta_new is None:
        rec["state"] = "unchanged"
        return rec
    for name, ch in base_changes.items():
        rec["realisations"][name] = dict(files=sorted(ch), old_digest=realisation_digest(os.path.join(bdir, name)))
    if dry_run:
        rec["state"] = "would rewrite"
        return rec
    # bundles: each rewritten directory built beside the set, the old one kept in <set>-moved/, the new one installed
    for name, ch in base_changes.items():
        rdir = os.path.join(bdir, name)
        tmp = os.path.join(bundles_root, ".tmp", "rewrite", set_name, tid, name)
        if os.path.isdir(tmp):
            shutil.rmtree(tmp)
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        shutil.copytree(rdir, tmp)
        for rel, data in ch.items():
            with open(os.path.join(tmp, *rel.split("/")), "wb") as fh:
                fh.write(data)
        old, new = realisation_digest(rdir), realisation_digest(tmp)
        kept = _free(os.path.join(bundles_root, f"{set_name}-moved", f"{tid}-a{attempt}-{name}-rewritten"))
        kept_rel = os.path.relpath(kept, bundles_root).replace(os.sep, "/")
        _event(lpath, tid, attempt, "rewriting", realisation=name, old_digest=old, digest=new, kept=kept_rel,
               files=sorted(ch))
        os.makedirs(os.path.dirname(kept), exist_ok=True)
        _rename(rdir, kept)
        _rename(tmp, rdir)
        index = (meta or {}).get("realisation_index", {}).get(name, 1 if name == "r1" else None)
        ev, kw = _completion(name, realisation_index=index, digest=new, old_digest=old, bytes=dir_bytes(rdir),
                             path=os.path.relpath(rdir, bundles_root).replace(os.sep, "/"), kept=kept_rel,
                             files=sorted(ch), why=REWRITE_WHY)
        _event(lpath, tid, attempt, ev, **kw)
        rec["realisations"][name].update(new_digest=new, kept=kept_rel)
        log(f"[{tid}/a{attempt}] {name} rewritten ({', '.join(sorted(ch))}; digest {old[:16]} -> {new[:16]}; the old "
            f"{name} kept in {kept_rel})")
    # meta.json, then truth.json (its existence marks the task done), the old files kept
    if meta_new is not None or truth_new is not None:
        kept_dir = os.path.join(truth_root, f"{set_name}_superseded", f"rewrite-{stamp or time.strftime('%Y%m%d')}")
        os.makedirs(kept_dir, exist_ok=True)
        if meta_new is not None:
            meta_new["bundle_bytes"] = dict(meta.get("bundle_bytes") or {},
                                            **{n: dir_bytes(os.path.join(bdir, n)) for n in base_changes})
        for path, new_doc in ((mpath, meta_new), (tpath, truth_new)):
            if new_doc is None:
                continue
            dest = _free(os.path.join(kept_dir, os.path.basename(path)))
            shutil.copyfile(path, dest)
            dump(path, new_doc)
            rec.setdefault("truth_files", []).append(dict(file=os.path.basename(path), kept=os.path.relpath(
                dest, truth_root).replace(os.sep, "/")))
            log(f"[{tid}] {os.path.basename(path)} rewritten (the old file kept in {dest})")
    rec["state"] = "rewritten"
    return rec


def rewrite_texts(set_name, *, bundles_root, truth_root, work_root, checkpoints=None, only=None, set_seed=None,
                  dry_run=False, draw_missing=False, log=print):
    """Rewrite the question files of a set's bundles with the current writers (module docstring): for each task,
    task.md and task.json of every realisation directory from the draw that wrote the bundle (its checkpoint's
    task.pkl; with ``draw_missing`` a task without one is drawn again in this process), and for an accepted task its
    truth.json's key names (``truthfile.renamed_keys``) and meta.json's datasheet answers and bundle sizes. No
    validation runs and no truth value changes. Data files stay byte-identical: a task any of whose other files
    differs from what the writers make from its draw is refused, and so is one whose directories differ from the
    digests its attempt log records. A rewritten directory is logged in the attempt log (``rewriting``, then
    ``r1_written`` with ``rewritten`` for r1 or ``rewritten`` for r2, r3), its old copy kept in
    ``<set>-moved/<task_id>-a<attempt>-r<k>-rewritten/``; replaced truth and meta files are kept in
    ``<truth>/<set>_superseded/rewrite-<date>/``. The work folder's pool lock is held while writing, so no generation
    runs beside it. Returns (report, Markdown summary)."""
    from validation.seqval import code_hash_full

    from .cells import PUBLIC_SEED, slot_table
    from .scheduler import acquire_pool_lock, release_pool_lock

    seed = set_seed if set_seed is not None else PUBLIC_SEED
    checkpoints = checkpoints or os.path.join(work_root, "checkpoints")
    slots = [s for s in slot_table(set_name, seed) if not only or s.task_id in only]
    lock = None if dry_run else acquire_pool_lock(work_root, what=f"generators rewrite-texts ({set_name})")
    stamp = time.strftime("%Y%m%d-%H%M")
    try:
        recs = [rewrite_task(s, bundles_root=bundles_root, truth_root=truth_root, work_root=work_root,
                             checkpoints=checkpoints, set_seed=seed, dry_run=dry_run, draw_missing=draw_missing,
                             log=log, stamp=stamp) for s in slots]
        # the empty folders the installs left beside the set (a directory cut by a kill stays for the next run)
        scratch = os.path.join(bundles_root, ".tmp", "rewrite")
        for dp, _, _ in (os.walk(scratch, topdown=False) if not dry_run else ()):
            if not os.listdir(dp):
                os.rmdir(dp)
    finally:
        release_pool_lock(lock)
    report = dict(date=time.strftime("%Y-%m-%d %H:%M"), set=set_name, dry_run=dry_run, bundles=bundles_root,
                  truth=truth_root, content_hash_full=code_hash_full(), why=REWRITE_WHY, results=recs)
    return report, rewrite_summary(report)


def rewrite_summary(report) -> str:
    L = [f"# Rewrite of the question files, {report['date']}" + (" (dry run: nothing written)" if report["dry_run"]
                                                                  else ""), "",
         f"Set `{report['set']}`, bundles `{report['bundles']}`; content hash `{report['content_hash_full']}` "
         "(unchanged by the rewrite: the writers are outside it). Data files are byte-identical by construction; each "
         "task's plant.md, tables, plant.inp and events.csv were checked against its draw.", "",
         "| Task | Attempt | State | Files changed | Digests (old -> new) | Truth and meta |",
         "|---|---:|---|---|---|---|"]
    for r in report["results"]:
        files = "; ".join(f"{n}: {', '.join(v['files'])}" for n, v in r["realisations"].items()) or "-"
        digs = "; ".join(f"{n} `{v['old_digest'][:16]}` -> " + (f"`{v['new_digest'][:16]}`" if v.get("new_digest")
                                                                   else "(not written)")
                         for n, v in r["realisations"].items()) or "-"
        tm = []
        if r.get("truth_keys"):
            tm.append("truth.json keys " + ", ".join(f"{a} -> {b}" for a, b in r["truth_keys"].items()))
        if r.get("meta_datasheet"):
            tm.append("meta.json datasheet keys renamed")
        L.append(f"| {r['task_id']} | {r.get('attempt', '')} | {r['state']} | {files} | {digs} | "
                 f"{'; '.join(tm) or '-'} |")
    notes = [(r["task_id"], n) for r in report["results"] for n in r["notes"]]
    if notes:
        L += ["", "Notes:", ""] + [f"- {t}: {n}" for t, n in notes]
    changed = sorted(f"{r['task_id']}/{n}/{f}" for r in report["results"] for n, v in r["realisations"].items()
                     for f in v["files"])
    L += ["", f"Files {'to change' if report['dry_run'] else 'changed'} ({len(changed)}): "
          + (", ".join(changed) if changed else "none"), ""]
    return "\n".join(L)



# ------------------------------------------------------------------------------------------ superseding


def supersede_task(set_name, task_id, *, bundles_root, truth_root, work_root, why, tag, dry_run=False, log=print):
    """Reopen an accepted task whose draw or truth came from code that a logged fix changed, so that the next
    generation run validates its attempt again with the current code (PREREGISTRATION 7, "Changes after the first
    Stage 0 session"; sealed appendix A6.18). Under the work folder's pool lock, in this order:

    1. the attempt's ``superseded`` record (``devset.closed_attempts`` never closes it: the attempt is drawn again);
    2. the bundle directory to ``<bundles>/<set>_superseded/<tag>/<task_id>-a<attempt>/``, then a ``bundle_superseded``
       event with the r1 digest it held (``bundle_owner`` then names no owner, so ``ensure_r1`` writes a new r1, and
       ``public-updates`` lists the committed r1 as replaced);
    3. the attempt's checkpoint renamed ``a<attempt>.stale-<tag>`` (never migrated, never replayed);
    4. meta.json, then truth.json, to ``<truth>/<set>_superseded/<tag>/``: without its truth the slot is open again.

    A cut between steps leaves a state the generator refuses rather than misreads (a bundle gone while the log still
    names its owner stops ``ensure_r1``). Returns the record of what moved."""
    from .devset import _free, _read_log, _rename, bundle_owner, realisation_digest
    from .scheduler import acquire_pool_lock, release_pool_lock
    from .truthfile import read_json

    tpath = os.path.join(truth_root, set_name, f"{task_id}.truth.json")
    mpath = os.path.join(truth_root, set_name, f"{task_id}.meta.json")
    meta = read_json(mpath)
    if meta is None or not os.path.exists(tpath):
        raise ValueError(f"{task_id}: not accepted (no truth and meta in {truth_root}/{set_name})")
    attempt = int(meta["attempt"])
    lpath = os.path.join(work_root, set_name, f"{task_id}.attempts.jsonl")
    recs = _read_log(lpath)
    owner = bundle_owner(recs)
    bdir = os.path.join(bundles_root, set_name, task_id)
    if owner != attempt:
        raise ValueError(f"{task_id}: the attempt log names attempt {owner} as the bundle's owner, meta.json {attempt}")
    old = realisation_digest(os.path.join(bdir, "r1"))
    written = [r for r in recs if r.get("event") == "r1_written" and r.get("attempt") == attempt]
    if not written or written[-1].get("digest") != old:
        raise ValueError(f"{task_id}: r1 on disk ({old}) is not the attempt's last logged r1")
    ck = os.path.join(work_root, "checkpoints", set_name, task_id, f"a{attempt:03d}")
    bdest = _free(os.path.join(bundles_root, f"{set_name}_superseded", tag, f"{task_id}-a{attempt}"))
    tdest = os.path.join(truth_root, f"{set_name}_superseded", tag)
    ckdest = _free(f"{ck}.stale-{tag}")
    rec = dict(task_id=task_id, attempt=attempt, old_r1=old, bundles_to=bdest, truth_to=tdest,
               checkpoint_to=ckdest if os.path.isdir(ck) else None, why=why)
    if dry_run:
        return rec
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")

    def append(r):
        with open(lpath, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(r) + "\n")

    lock = acquire_pool_lock(work_root, what=f"generators supersede ({task_id})")
    try:
        append(dict(task_id=task_id, attempt=attempt, status="superseded", time=stamp, tag=tag, note=why))
        os.makedirs(os.path.dirname(bdest), exist_ok=True)
        _rename(bdir, bdest)
        append(dict(task_id=task_id, attempt=attempt, event="bundle_superseded", time=stamp, tag=tag,
                    old_digest=old, to=os.path.relpath(bdest, bundles_root).replace(os.sep, "/"), why=why))
        if os.path.isdir(ck):
            _rename(ck, ckdest)
        os.makedirs(tdest, exist_ok=True)
        for src in (mpath, tpath):  # truth.json last: its absence reopens the slot
            _rename(src, _free(os.path.join(tdest, os.path.basename(src))))
    finally:
        release_pool_lock(lock)
    log(f"[{task_id}/a{attempt}] superseded ({tag}): bundles to {bdest}, truth and meta to {tdest}"
        + (f", checkpoint to {ckdest}" if rec["checkpoint_to"] else ""))
    return rec

__all__ = ["regen_check", "regen_task", "json_differences", "compare_dirs", "flatten", "estimate", "summary",
           "FREEZE_0A", "VOLATILE", "CAUSES", "field_cause", "install_check", "install_regenerated", "marker_path",
           "rewrite_texts", "rewrite_task", "rewrite_summary", "text_changes", "REWRITE_WHY", "supersede_task"]
