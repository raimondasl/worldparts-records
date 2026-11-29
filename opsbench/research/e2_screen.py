"""H3b E2 screen (H3B-WORKPLAN E2d; PREREG-H3B 9.4.1): H3a's acceptance screen, unchanged, on E2's draws, at HEAD.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 $PY -B -P <opsbench checkout>/research/e2_screen.py \\
        --block E2-M1 --klists KLISTS-H3B.json --klists-sha256 <digest> --k <census k> \\
        --draw <an E2 job's draw/F3_G-ind/k<k>/a<attempt>/{clean,mut}> [--task-sha256 <digest>] --run <run> \\
        [--job <job>]
    ... e2_screen.py collect --run <run>       # <run>/screens.jsonl from the verdict lines of the run's finished jobs

``--config CFG --config-sha256 <digest>`` may stand in for ``--klists-sha256`` (research/reported_k.py). One job is
one draw folder that research/e2_reported.py wrote: a clean twin (the admission screen, OD19, and the dose-0 point)
or a mutated draw. A run reads the draws of one E2 run (one operator and dose).

**The screen.** E2's stand-in for the original gate is the screen alone (OD20, approved 2026-10-19; the fit-check proxy
as a sensitivity reading), and E2 and E3 use one screen function (PREREG-H3B 9.4.1): the screen of H3a's E3 runs,
research/e3_gate_run.py ``--stage screen`` (PREREG-H3A 6.6.1). That is ``generators.devset.screen_draw``, which for
F3 is ``validation.seqval.f3_screen`` on the draw's checkpoint, "as generators.screen.screen_f3" (its docstring). The
M1/M1b pilot ran ``screen_f3`` on its pickles as drawn, mutation record included, nothing stripped
(research/pilot_m1_m1b.py ``screen_job``); this wrapper screens E2's pickles the same way.

**What it replaces, and what it calls.** e3_gate_run.py is H3a-frozen (paper/h3a/FREEZE-H3A.sha256, with the
census_reported.py it loads). It opens only the E3 block 1000-2999, writes only under H3a's screen root and draws its
own task. This wrapper is new; neither file is edited. It checks both against the freeze manifest's SHA-256
(census_reported.py again once e3_gate_run has loaded it), executes exactly the e3_gate_run bytes it hashed as the
module ``e3_gate_run``, **replaces no name in it**, and calls its own functions in the order its ``work`` calls them
for ``--stage screen`` (``CALLED``):
* before anything is written: ``CR.hash_errors``, ``CR.load_census_x`` (census_x.py from its pinned bytes) and
  ``import_export`` (census_x's ``import_version`` of the HEAD export; validation and opsim from it;
  ``seqval.code_hash_full`` must be e3_gate_run's ``CODE_HASH["6613304"]``);
* in the job folder: ``quiet`` (everything the gate code prints goes to console.txt), ``Log`` (gate.log),
  ``redirect_writes`` (the deadband cache, temporary files and the working folder in the job folder),
  ``generators.scheduler.idle_priority``, ``Account`` (status.json), ``prepare_checkpoint`` (no seed),
  ``make_runner`` and ``stage_screen``, then ``jdump`` for summary.json.
It never calls ``main``, ``check``, ``k_rule``, ``in_scope_slot`` or ``draw`` (E3's k rule, H3a's output root, its own
draw), nor anything of the full gate. In place of ``draw`` it reads the E2 pickle's bytes once, checks their SHA-256,
writes them to ``<job>/draw/k<k>.pkl`` with a ``draw.json`` of the fields ``draw`` records (``draw_info``), and
unpickles those bytes.

**The fit-check proxy** (OD20's sensitivity reading, "screen or proxy"): the pilot's ``1 + chi2 / max(dof, 1)`` of
the truth hypothesis' Asimov fit (pilot_m1_m1b.py ``screen_job``), read from the screen's own checkpoint (the truth of
``f3_setup.pkl``, its fit in ``f3_fits.pkl``); no fit is made for it. None when the screen made no fit (a
transmitter_range rejection). The band [0.8, 1.25] is applied by the analysis (paper/h3b/e2_analysis.py), not here.

**The HEAD export, read-only**, as research/e2_reported.py checks and fences it (the same functions): its
``.census-commit``, the commit's tree and every blob, before and after the call; generators, opsim and validation
import from it; every write under it in this process is refused during the call (an audit hook).

**Refusals (exit 2), before anything is loaded or written:** reported_k's k rule; a draw that is not an E2 draw folder
(``.../<job>/draw/F3_G-ind/k<k>/a<attempt>/<clean|mut>`` with task.pkl and r1/) whose path names this k and no other
(research/e2_census.py ``e2_draw``); a draw whose E2 run (its ``e2_run.json``) is of another block, k list or export,
or is missing; a run name that names a census k; a job name that names another k; a run or job that is not one folder
name, leaves its root or passes through a link; the E2 run itself as the screen's run; a job of another E2 run than
its run's ``e2_screen_run.json``; a finished job (an ``end`` line with exit 0; an unfinished one is moved to
``<run>/superseded/``, nothing is deleted); the command line itself (every option once, as its own token). During the
call, exit 2 when the export fence refused a write.

**Exit codes.** 0, the screen gave its verdict, whatever it is (a model that cannot evaluate the draw rejects it, rule
'error', as H3a's screen has it). 2, a refusal. 3, a hash or identity mismatch: e3_gate_run.py, census_reported.py,
census_x.py or the registry; the export, its imports or its code hash; ``--task-sha256``; a checkpoint that is not
this draw's; in a real run, the wrapper's own files not a commit; after the call, the export or the source pickle
changed (summary.json stands, no verdict line is written). 1, a crash.

**Output.** The job folder ``D:/worldparts-data/mutation/reported/<run>/<job>`` (job default ``k<k>.<clean|mut>``, k
in five digits) holds ``e2_screen.jsonl`` (the run record: provenance at ``start``; at ``end`` the outcome and the
SHA-256 of summary.json and screen.jsonl, never the verdict), ``screen.jsonl`` (the verdict line, below),
``summary.json`` (e3_gate_run's summary form), ``draw/``, ``checkpoint/``, ``cache/``, ``status.json``, ``gate.log``
and ``console.txt``. It prints one line, the same for every verdict.

**The verdict line** (schema ``h3b-e2-screen/1``; the form research/h3b_stage1.py reads, and e2_analysis.py's screen
row): ``id`` ``k<k>/clean`` or ``k<k>/<op>_<dose>`` (k in five digits); ``k``; ``variant``; ``op`` and ``dose`` (the
E2 run's, null on a clean twin); ``e2_op``; ``accepted``; ``verdict``; ``rejections`` ([rule, estimator, detail]);
``fitcheck_proxy``, ``truth``, ``truth_asimov_chi2``, ``truth_dof``; ``task_sha256``; ``draw``; ``e2_run``; ``run``;
``job``; ``time_utc``; ``cpu_s``.

**collect** writes ``<run>/screens.jsonl``: the verdict line of each finished job (exit 0) in job order, each checked
against the SHA-256 its run record holds (exit 3 when one differs). It reads nothing else and is rewritten whole.

**Development switch (the real runs refuse it).** ``--development`` replaces ``--block`` and the k list: a dev-e2 k
(14000-14999), a draw of an E2 development run, written under D:/worldparts-data/mutation/dev-e2/<run>/<job>.

**Tests** (tests/test_e2_screen.py) use ``main(argv, _test=...)``: fake k lists of dev-e2 k, a data root outside
D:/worldparts-data, the stand-in export and E2 draws of tests/test_e2_reported.py, the real e3_gate_run.py from its
pinned bytes, and stubs in place of ``import_code``, ``load_task`` and ``call_screen`` (the screen itself). A screen
costs minutes (the pilot: 434 CPU-s), so nothing here screens a draw.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ in the export this process imports

import argparse  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import time  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load_e2_census():
    spec = importlib.util.spec_from_file_location("e2_census", os.path.join(HERE, "e2_census.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e2_census"] = mod
    spec.loader.exec_module(mod)
    return mod


EC = _load_e2_census()  # the E2 draw folder's check (e2_draw); through it e2_reported (export) and reported_k
E2R = EC.E2R
RK = EC.RK

E3_GATE_RUN = os.path.join(HERE, "e3_gate_run.py")
CENSUS_REPORTED = os.path.join(HERE, "census_reported.py")
# paper/h3a/FREEZE-H3A.sha256 (H3a's freeze manifest), the lines opsbench:research/e3_gate_run.py and
# opsbench:research/census_reported.py
E3_GATE_RUN_SHA256 = "f9657e7be6913a3543d4808fcd73d73f8ce0a1444fa1285deb8b639545dd6dc9"
CENSUS_REPORTED_SHA256 = "b425442f2c6607f6f3e8caf582e50c860f5c129d9289e52bfd2892a588759aaa"
HEAD = "6613304"  # the export's version, as e3_gate_run's CODE_HASH names it
OWN_FILES = ("research/e2_screen.py", "research/e2_census.py", "research/e2_reported.py", "research/reported_k.py")
AREA = "mutation"
BLOCKS = E2R.BLOCKS
CELL = E2R.CELL
CALLED = ("CR.hash_errors", "CR.load_census_x", "import_export", "quiet", "Log", "redirect_writes", "Account",
          "prepare_checkpoint", "make_runner", "stage_screen", "jdump")
RECORD_NAME = "e2_screen.jsonl"
VERDICT_NAME = "screen.jsonl"
SUMMARY_NAME = "summary.json"
COLLECTED = "screens.jsonl"
RUN_PIN = "e2_screen_run.json"
LINE_SCHEMA = "h3b-e2-screen/1"


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def settings(test=None) -> dict:
    """e2_reported's settings (the blocks, the data root, the development root, the export, the identity rule)."""
    return E2R.settings(test)


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(prog="e2_screen.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--block", default=None, choices=BLOCKS)
    ap.add_argument("--klists", default=None)
    ap.add_argument("--klists-sha256", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--config-sha256", default=None)
    ap.add_argument("--development", action="store_true",
                    help="a dev-e2 k (14000-14999) of an E2 development run; never with --block or a k list")
    ap.add_argument("--k", required=True)
    ap.add_argument("--draw", required=True)
    ap.add_argument("--task-sha256", default=None)
    ap.add_argument("--run", required=True)
    ap.add_argument("--job", default=None)
    return ap


def once_each(argv):
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise RK.Refused(f"options must be given once each and as separate tokens: {bad}")


def parse(argv):
    once_each(argv)
    a = parser().parse_args(argv)
    if a.development:
        given = [o for o in ("block", "klists", "klists_sha256", "config", "config_sha256") if getattr(a, o)]
        if given:
            raise RK.Refused(f"--development takes no block or k list (given: {given}); a real run takes no "
                             "--development")
    elif a.block is None or a.klists is None:
        raise RK.Refused("a reported run names --block and --klists (with --klists-sha256, or --config and "
                         "--config-sha256)")
    return a


def op_dose(text):
    """(operator, dose) of an E2 run's pinned operator text (e2_reported.parse_op's form, ``M1b:2``)."""
    parts = str(text or "").split(":")
    try:
        return parts[0], float(parts[1])
    except (IndexError, ValueError):
        return None, None


def check(a, st) -> dict:
    """Every refusal before anything is written or loaded; returns the run's plan."""
    k = RK.parse_k(a.k)
    kl, expected_from = None, None
    if a.development:
        if not E2R.DEV_E2[0] <= k <= E2R.DEV_E2[1]:
            raise RK.Refused(f"--development: a dev-e2 k ({E2R.DEV_E2[0]}-{E2R.DEV_E2[1]}), not {k}")
        block = "development"
    else:
        block = a.block
        expected, expected_from = RK.expected_digest(block, a.klists_sha256, a.config, a.config_sha256)
        kl = RK.load_klist(a.klists, block, expected, st)
        RK.check_k(k, kl)
    d = EC.e2_draw(a.draw, k)
    ex = st["export"]
    want = dict(block=block, klist_sha256=None if kl is None else kl["sha256"], export=RK.norm(ex["src"]),
                export_commit=ex["commit"], development=bool(a.development))
    diff = sorted(x for x in want if d["e2_pin"].get(x) != want[x])
    if diff:
        raise RK.Refused(f"--draw {a.draw}: its E2 run ({d['e2_pin_path']}) differs in {diff}")
    if RK.ks_named_by_path(a.run):
        raise RK.Refused(f"--run {a.run}: a run name names no census k")
    job = a.job if a.job is not None else f"k{k:05d}.{d['variant']}"
    if RK.ks_named_by_path(job) != [k]:
        raise RK.Refused(f"--job {job}: a job folder names its census k {k} (k<k>.<variant>)")
    if a.development:
        root = f"{st['dev_root']}/{RK.check_name(a.run, 'run')}"
        out = f"{root}/{RK.check_name(job, 'job')}"
        RK.check_under(out, root, depth=1, links_below=st["dev_root"])
    else:
        root, out = RK.job_dir(AREA, a.run, job, st)
    if RK.norm(d["e2_root"]) == RK.norm(root):
        raise RK.Refused(f"--run {a.run}: the screen's run is not the E2 run it reads")
    task_sha = RK.sha256_file(d["pk"])
    if a.task_sha256 is not None:
        if not RK.HEX64.fullmatch(a.task_sha256):
            raise RK.Refused("--task-sha256: 64 lowercase hex digits")
        if a.task_sha256 != task_sha:
            raise RK.HashMismatch(f"{d['pk']}: SHA-256 {task_sha}, not --task-sha256 {a.task_sha256}")
    rec = RK.RunRecord(os.path.join(out, RECORD_NAME))
    if any(x and x.get("event") == "end" and x.get("exit") == RK.EXIT_OK for x in rec.lines()):
        raise RK.Refused(f"{out} is a finished job (exit 0): it is never rerun into its own folder")
    pin = dict(want, e2_run=RK.norm(d["e2_root"]), e2_op=d["e2_pin"].get("op"),
               e3_gate_run_sha256=E3_GATE_RUN_SHA256, census_reported_sha256=CENSUS_REPORTED_SHA256)
    pin_path = os.path.join(root, RUN_PIN)
    if os.path.isfile(pin_path):
        E2R.pin_differs(pin_path, pin)
    op, dose = op_dose(d["e2_pin"].get("op")) if d["variant"] == "mut" else (None, None)
    inputs = [d["pk"], d["e2_pin_path"]] + ([a.klists] if a.klists else []) + ([a.config] if a.config else [])
    return dict(k=k, block=block, kl=kl, expected_from=expected_from, root=root, out=out, job=job, draw=d,
                task_sha256=task_sha, export=ex, pin=pin, pin_path=pin_path, inputs=inputs, op=op, dose=dose,
                development=bool(a.development), run=a.run)


def ensure_pin(plan):
    try:
        with open(plan["pin_path"], "x", encoding="utf-8", newline="\n") as fh:
            json.dump(dict(plan["pin"], first_job=plan["job"], written=RK.utc()), fh, indent=1)
    except FileExistsError:
        E2R.pin_differs(plan["pin_path"], plan["pin"])


# ------------------------------------------------------------------------------------------- the screen's code


def load_screen_code():
    """e3_gate_run from the bytes whose SHA-256 is checked here, as module e3_gate_run; census_reported.py (which it
    loads from beside itself) checked before and after; census_x.py and the registry checked by census_reported."""
    errs = RK.pinned_errors(HERE, {"e3_gate_run.py": E3_GATE_RUN_SHA256, "census_reported.py": CENSUS_REPORTED_SHA256})
    if errs:
        raise RK.HashMismatch("; ".join(errs))
    g = RK.load_verified_module(E3_GATE_RUN, "e3_gate_run", E3_GATE_RUN_SHA256)
    if RK.norm(g.CR.__file__) != RK.norm(CENSUS_REPORTED) or RK.sha256_file(CENSUS_REPORTED) != CENSUS_REPORTED_SHA256:
        raise RK.HashMismatch(f"e3_gate_run loaded census_reported from {g.CR.__file__}, not the pinned "
                              f"{CENSUS_REPORTED}")
    bad = g.CR.hash_errors()
    if bad:
        raise RK.HashMismatch("; ".join(bad))
    return g


def import_code(g, src) -> dict:
    """census_x from its pinned bytes and e3_gate_run's ``import_export`` of the HEAD export: its identity, as H3a's
    screen checks it (tests replace this one function)."""
    try:
        cx = g.CR.load_census_x()
        return g.import_export(cx, src, HEAD)
    except (g.CR.HashMismatch, g.Mismatch) as e:
        raise RK.HashMismatch(str(e)) from None


def load_task(data):
    """The task from the pickle's bytes as hashed at the start (tests replace this one function)."""
    return pickle.loads(data)


def draw_info(task, plan, pk_copy) -> dict:
    """What e3_gate_run's ``draw`` records of a draw (draw.json; prepare_checkpoint reads attempt, faults and the
    pickle's SHA-256), for the E2 pickle, with where it came from."""
    d = plan["draw"]
    return dict(k=plan["k"], cell=CELL.split("/"), status="ok", attempt=d["attempt"], task_id=task.task_id,
                generator=task.generator, archetype=task.archetype, stratum=task.stratum,
                faults=[dict(name=f.name, target=f.target, magnitude=f.magnitude, mode=f.mode, sign=f.sign,
                             t_start=f.t_start, beta=f.beta) for f in task.faults],
                pickle=RK.norm(pk_copy), pickle_sha256=plan["task_sha256"],
                e2=dict(draw=RK.norm(d["draw"]), variant=d["variant"], run=RK.norm(d["e2_root"]),
                        op=d["e2_pin"].get("op"), job=RK.norm(d["e2_job"])))


def write_draw(out, k, data) -> str:
    """The pickle's bytes, as hashed, at <job>/draw/k<k>.pkl (e3_gate_run's layout)."""
    d = os.path.join(out, "draw")
    os.makedirs(d, exist_ok=True)
    pk = os.path.join(d, f"k{k}.pkl")
    with open(pk + ".tmp", "wb") as fh:
        fh.write(data)
    os.replace(pk + ".tmp", pk)
    return pk


def fit_proxy(ck) -> dict:
    """The pilot's fit-check proxy (pilot_m1_m1b.py ``screen_job``): 1 + chi2 / max(dof, 1) of the truth hypothesis'
    Asimov fit, here the screen's own (``f3_setup.pkl``'s truth, its fit in ``f3_fits.pkl``); None without them."""
    none = dict(fitcheck_proxy=None, truth=None, truth_asimov_chi2=None, truth_dof=None)
    if not (ck.has("f3_setup.pkl") and ck.has("f3_fits.pkl")):
        return none
    th = (ck.load("f3_setup.pkl") or {}).get("truth")
    fits = ck.load("f3_fits.pkl") or {}
    if th is None or th not in fits:
        return none
    fit = fits[th][0]
    c, dof = float(fit.chi2), int(fit.dof)
    return dict(fitcheck_proxy=1.0 + c / max(dof, 1), truth=getattr(th, "label", str(th)), truth_asimov_chi2=c,
                truth_dof=dof)


def call_screen(g, out, src, pk, dinfo, task, tag) -> dict:
    """H3a's screen as e3_gate_run's ``work`` runs it for ``--stage screen``, from the redirect to the verdict, and the
    fit-check proxy from the screen's checkpoint (tests replace this one function)."""
    log = g.Log(os.path.join(out, "gate.log"))
    redirect = g.redirect_writes(out, src, log)
    from generators.scheduler import idle_priority

    try:
        idle_priority()
    except OSError as e:
        log(f"idle priority not set ({e!r})")
    acct = g.Account(os.path.join(out, "status.json"), dict(pid=os.getpid()))
    acct.save(phase="checkpoint")
    ck, _ = g.prepare_checkpoint(out, pk, dinfo, None, 0.0, log)
    acct.begin("screen")
    result = g.stage_screen(g.make_runner(acct), ck, task, tag, log)
    acct.begin(None)
    acct.save(phase="done")
    meta = g.jload(os.path.join(out, "checkpoint", "meta.json"), {}) or {}
    return dict(result=result, redirect=redirect, cpu_s=acct.total(), cpu_parts_s=dict(acct.parts),
                proxy=fit_proxy(ck), code_hash_checkpoint=meta.get("code"))


def verdict_line(plan, res) -> dict:
    d, r, px = plan["draw"], res["result"], res.get("proxy") or {}
    label = "clean" if d["variant"] == "clean" else f"{plan['op']}_{plan['dose']:g}"
    return dict(schema=LINE_SCHEMA, id=f"k{plan['k']:05d}/{label}", k=plan["k"], variant=d["variant"],
                op=plan["op"], dose=plan["dose"], e2_op=d["e2_pin"].get("op"), accepted=bool(r["accepted"]),
                verdict=r["verdict"], rejections=r.get("screen_rejections") or [],
                fitcheck_proxy=px.get("fitcheck_proxy"), truth=px.get("truth"),
                truth_asimov_chi2=px.get("truth_asimov_chi2"), truth_dof=px.get("truth_dof"),
                task_sha256=plan["task_sha256"], draw=RK.norm(d["draw"]), e2_run=RK.norm(d["e2_root"]),
                run=plan["run"], job=plan["job"], time_utc=RK.utc(), cpu_s=res.get("cpu_s"))


def write_line(path, obj) -> dict:
    data = (json.dumps(obj, default=str) + "\n").encode("utf-8")
    with open(path + ".tmp", "wb") as fh:
        fh.write(data)
    os.replace(path + ".tmp", path)
    return dict(path=RK.norm(path), sha256=RK.sha_bytes(data))


# ---------------------------------------------------------------------------------------------------- the run


def run(plan, argv, st) -> int:
    root, out, k, ex, d = plan["root"], plan["out"], plan["k"], plan["export"], plan["draw"]
    errs = RK.wrapper_identity_errors(REPO, OWN_FILES) if st["identity"] else []
    pre = E2R.export_check(ex)
    errs += pre["errors"]
    if not errs:
        errs += E2R.import_errors(ex["src"])
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return RK.EXIT_HASH
    try:
        g = load_screen_code()
        info = import_code(g, ex["src"])
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    git = RK.git_state(REPO)
    os.makedirs(root, exist_ok=True)
    try:
        ensure_pin(plan)
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    moved = None
    if os.path.lexists(out):  # an unfinished start: kept aside, the job starts afresh
        moved = E2R.supersede(out, RK.check_under(f"{root}/superseded/{os.path.basename(out)}", root,
                                                  links_below=os.path.dirname(root)))
    os.makedirs(out)
    rr = RK.RunRecord(os.path.join(out, RECORD_NAME))
    kl = plan["kl"]
    started, t0 = RK.utc(), time.perf_counter()
    rr.start(wrapper="e2_screen", argv=list(argv), test=st["test"], development=plan["development"],
             block=plan["block"], k=k, run_root=root, job=plan["job"], out=out, superseded=moved,
             klist=None if kl is None else dict(path=kl["path"], sha256=kl["sha256"],
                                                expected_from=plan["expected_from"], layout=kl["layout"],
                                                cell=kl["cell"], census=kl["census"],
                                                census_range=list(kl["census_range"]), n=kl["n"], digest=kl["digest"]),
             draw=dict(path=RK.norm(d["draw"]), variant=d["variant"], attempt=d["attempt"], ks_named=d["named"],
                       task_sha256=plan["task_sha256"], e2_run=RK.norm(d["e2_root"]), e2_pin=d["e2_pin"]),
             run_pin=dict(path=RK.norm(plan["pin_path"]), sha256=RK.sha256_file(plan["pin_path"])),
             export=dict(src=RK.norm(ex["src"]), commit=ex["commit"], tree=ex["tree"], blobs_checked=pre["n"]),
             imports={n: RK.norm(sys.modules[n].__file__) for n in E2R.CODE_PACKAGES},
             screen=dict(module="e3_gate_run", file=RK.norm(g.__file__), sha256=E3_GATE_RUN_SHA256,
                         census_reported=RK.norm(g.CR.__file__), census_reported_sha256=CENSUS_REPORTED_SHA256,
                         census_x_sha256=g.CR.CENSUS_X_SHA256, registry_sha256=g.CR.REGISTRY_SHA256,
                         replaced=[], called=list(CALLED), version=HEAD, import_export=info),
             inputs=RK.inputs_sha256(plan["inputs"]),
             wrapper_files={f: RK.sha256_file(os.path.join(REPO, f)) for f in OWN_FILES}, git=git)
    data = RK.read_bytes(d["pk"])
    if RK.sha_bytes(data) != plan["task_sha256"]:
        rr.end(exit=RK.EXIT_HASH, outcome="the pickle is not the one hashed at the start")
        return RK.EXIT_HASH
    code, outcome, hits, res, dinfo = None, None, [], None, None
    cwd = os.getcwd()
    try:
        with E2R.export_readonly(ex["src"]) as hits:
            task = load_task(data)
            pk = write_draw(out, k, data)
            dinfo = draw_info(task, plan, pk)
            g.jdump(os.path.join(out, "draw", "draw.json"), dinfo)
            with g.quiet(os.path.join(out, "console.txt")):
                res = call_screen(g, out, ex["src"], pk, dinfo, task, f"{task.task_id} k{k} {d['variant']}")
        code, outcome = RK.EXIT_OK, "the screen finished"
    except E2R.ExportWrite as e:
        code, outcome = RK.EXIT_REFUSED, f"refused: {e}"
    except BaseException as e:
        if isinstance(e, g.Mismatch):
            code, outcome = RK.EXIT_HASH, f"identity mismatch: {e}"
        else:
            rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}: {e}", export_writes=hits)
            raise
    finally:
        os.chdir(cwd)
    if code == RK.EXIT_OK and hits:
        code, outcome = RK.EXIT_REFUSED, "the export fence refused a write that was caught"
    post = E2R.export_check(ex)
    task_after = RK.sha256_file(d["pk"]) if os.path.isfile(d["pk"]) else None
    if code == RK.EXIT_OK and (post["errors"] or task_after != plan["task_sha256"]):
        code, outcome = RK.EXIT_HASH, "the export or the source pickle changed during the run (summary.json stands)"
    summary = line = None
    if res is not None:
        sp = os.path.join(out, SUMMARY_NAME)
        g.jdump(sp, dict(run=os.path.basename(out), stage="screen", k=k, version=HEAD, block=plan["block"],
                         import_export=info, draw=dinfo, result=res["result"], proxy=res.get("proxy"),
                         cpu_s=res.get("cpu_s"), cpu_parts_s=res.get("cpu_parts_s"),
                         wall_s=time.perf_counter() - t0, started_utc=started, ended_utc=RK.utc(),
                         redirect=res.get("redirect"), checkpoint=RK.norm(os.path.join(out, "checkpoint")),
                         code_hash_checkpoint=res.get("code_hash_checkpoint")))
        summary = dict(path=RK.norm(sp), sha256=RK.sha256_file(sp))
        if code == RK.EXIT_OK:
            line = write_line(os.path.join(out, VERDICT_NAME), verdict_line(plan, res))
    rr.end(exit=code, outcome=outcome, export_writes=hits, export_unchanged=not post["errors"],
           export_errors=post["errors"], task_unchanged=task_after == plan["task_sha256"], summary_json=summary,
           screen_line=line, cpu_s=None if res is None else res.get("cpu_s"))
    print(f"e2_screen: {plan['block']} k{k} {d['variant']}, job {out}: exit {code}", flush=True)
    return code


# ------------------------------------------------------------------------------------------------- collect


def collect(argv, st) -> int:
    """<run>/screens.jsonl from the verdict lines of the run's finished jobs (exit 0), each checked against the
    SHA-256 its run record's end line holds."""
    ap = argparse.ArgumentParser(prog="e2_screen.py collect", allow_abbrev=False)
    ap.add_argument("--run", required=True)
    ap.add_argument("--development", action="store_true")
    once_each(argv)
    a = ap.parse_args(argv)
    if RK.ks_named_by_path(a.run):
        raise RK.Refused(f"--run {a.run}: a run name names no census k")
    root = f"{st['dev_root']}/{RK.check_name(a.run, 'run')}" if a.development else RK.run_root(AREA, a.run, st)
    if not os.path.isdir(root):
        raise RK.Refused(f"--run {a.run}: no run folder {root}")
    lines, bad, n = [], [], 0
    for job in sorted(os.listdir(root)):
        jd = os.path.join(root, job)
        if job == "superseded" or not os.path.isdir(jd):
            continue
        ends = [x for x in RK.RunRecord(os.path.join(jd, RECORD_NAME)).lines() if x and x.get("event") == "end"]
        if not ends or ends[-1].get("exit") != RK.EXIT_OK:
            continue
        n += 1
        p = os.path.join(jd, VERDICT_NAME)
        want = (ends[-1].get("screen_line") or {}).get("sha256")
        if not os.path.isfile(p) or RK.sha256_file(p) != want:
            bad.append(job)
            continue
        with open(p, encoding="utf-8") as fh:
            lines += [json.loads(x) for x in fh if x.strip()]
    dst = os.path.join(root, COLLECTED)
    with open(dst + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        for ln in lines:
            fh.write(json.dumps(ln, default=str) + "\n")
    os.replace(dst + ".tmp", dst)
    print(f"e2_screen collect: {len(lines)} lines from {n} finished jobs into {RK.norm(dst)}"
          + (f"; {len(bad)} jobs whose screen.jsonl is not the one their record names: {bad}" if bad else ""),
          flush=True)
    return RK.EXIT_HASH if bad else RK.EXIT_OK


def main(argv=None, _test=None) -> int:
    """``_test`` (tests only; never on a command line): see e2_reported.settings."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    st = settings(_test)
    try:
        if argv[:1] == ["collect"]:
            return collect(argv[1:], st)
        a = parse(argv)
    except SystemExit as e:
        return RK.EXIT_REFUSED if e.code else 0
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    try:
        plan = check(a, st)
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    return run(plan, argv, st)


if __name__ == "__main__":
    sys.exit(main())
