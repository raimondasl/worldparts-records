"""python -P -m agentview decide <bundle> --gold <gold.json> --scope F3/G-ind --out <dir> [...]

Sets the BLAS thread variables and idle process priority before numpy is imported."""

import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"


def _idle():
    if sys.platform == "win32":
        try:
            import ctypes

            k = ctypes.windll.kernel32
            k.GetCurrentProcess.restype = ctypes.c_void_p  # a 64-bit pseudo-handle
            k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)  # IDLE_PRIORITY_CLASS
        except Exception:  # noqa: BLE001
            pass
    else:
        try:
            os.nice(19)
        except Exception:  # noqa: BLE001
            pass


def main(argv=None):
    import argparse

    ap = argparse.ArgumentParser(prog="agentview", description="AV-min, the agent-view admission gate (build 1)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decide")
    d.add_argument("bundle")
    d.add_argument("--gold", required=True)
    d.add_argument("--scope", required=True)
    d.add_argument("--out", required=True)
    d.add_argument("--setting", default="documented", choices=("documented", "wide", "narrow", "both"),
                   help="H3b (owner decision OD1 (b)): documented (default) decides on the documented-only setting "
                        "(alone, unless --refit-readings on); both: build 5's run (wide decides, narrow refitted from "
                        "it and reported); wide: wide alone; narrow: as both")
    d.add_argument("--refit-readings", default="off", choices=("off", "on"),
                   help="2026-10-17: with --setting documented, on also refits the documented worlds inside the wide "
                        "and narrow boxes and reports those readings (a stage-2 sensitivity run; the H3b build's "
                        "default before 2026-10-17); off (default): the documented readings alone")
    d.add_argument("--t-fit", type=float, default=None, metavar="T",
                   help="owner decision OD8b: R1's threshold on the primary reading's chi2_nu, a grading setting "
                        "(default: the search's constant T_FIT, 1.5); the search itself does not change. "
                        "research/avmin_regrade.py --t-fit re-applies it to a record")
    d.add_argument("--pairs", default="auto", choices=("auto", "screen", "all"))
    d.add_argument("--budget-cpu-s", type=float, default=2700.0)
    d.add_argument("--batch-jacobian", default="on", choices=("on", "off"),
                   help="speed-up A: a station's Jacobian columns in one stacked opsim solve (same bits; default on)")
    d.add_argument("--short-singles", default="on", choices=("on", "off"),
                   help="speed-up B: singles pause after a short round of 2 Jacobians; only the competitive ones go on "
                        "(default on)")
    d.add_argument("--magnitude-interval", default="on", choices=("on", "off", "both"),
                   help="build 5 (b): each graded magnitude's 95 %% profile interval and the rule R2m, a magnitude not "
                        "determinable from the agent's view, on the primary readings (default on); both: also on the "
                        "other settings' readings (reported only); off: build 4's rules")
    d.add_argument("--interval-early-stop", default="on", choices=("on", "off"),
                   help="build 5 (b): each magnitude profile stops once W's bounds settle R2m (default on); off: both "
                        "ends are searched within the refit caps, so W is an estimate (for a calibration of DET_W)")
    d.add_argument("--interval-margin-stop", default="on", choices=("on", "off"),
                   help="owner decision 2026-10-13: with the early stop, a magnitude profile also stops once W's "
                        "estimate lies more than MARGIN_W (0.05) from DET_W (default on); off: build 5's stop")
    p = sub.add_parser("parse-dump")
    p.add_argument("bundle")
    lk = sub.add_parser("leakcheck")
    lk.add_argument("bundle")
    a = ap.parse_args(argv)
    if a.cmd == "decide":
        if a.refit_readings == "on" and a.setting != "documented":
            ap.error("--refit-readings on goes with --setting documented (--setting both refits narrow already)")
        if a.t_fit is not None and not a.t_fit > 0.0:
            ap.error(f"--t-fit {a.t_fit}: a positive number (inf turns R1 off)")
    _idle()
    if a.cmd == "decide":
        from .decide.pipeline import DEFAULT_SETTINGS, REFIT_SETTINGS, decide

        settings = {"documented": REFIT_SETTINGS if a.refit_readings == "on" else DEFAULT_SETTINGS,
                    "wide": ("wide",), "narrow": ("wide", "narrow"), "both": ("wide", "narrow")}[a.setting]
        rec = decide(a.bundle, a.gold, a.scope, a.out, settings=settings,
                     pairs="auto" if a.pairs == "screen" else a.pairs, budget_s=a.budget_cpu_s,
                     speedups=dict(batch_jacobian=a.batch_jacobian == "on", short_singles=a.short_singles == "on"),
                     magnitude_interval=a.magnitude_interval, interval_early_stop=a.interval_early_stop == "on",
                     interval_margin_stop=a.interval_margin_stop == "on", t_fit=a.t_fit)
        return 0 if rec.get("decision") in ("ACCEPT", "REJECT", "MARGIN_DEPENDENT", "BAND_DEPENDENT",
                                            "OUT_OF_SCOPE") else 2
    if a.cmd == "parse-dump":
        import json

        from .parse.bundle import read_bundle

        b = read_bundle(a.bundle)
        print(json.dumps(dict(archetype=b.archetype, control=b.doc.control, meter=b.doc.meter, tz=b.doc.tz,
                              ref=b.doc.ref, held=b.doc.held, duty=b.doc.duty, ticket=dict(
                                  allowed=b.ticket.allowed, excluded=b.ticket.excluded, parsimony=b.ticket.parsimony,
                                  pairs=b.ticket.pairs_allowed, days=b.ticket.days),
                              tags=b.hist.tags, N=int(b.hist.t.size), events=len(b.events),
                              assumptions=b.doc.assumptions, checks=b.checks), indent=1, default=str))
        return 0
    if a.cmd == "leakcheck":
        import json

        from .model.leakcheck import leakcheck
        from .parse.bundle import read_bundle

        print(json.dumps(leakcheck(a.bundle, read_bundle(a.bundle)), indent=1, default=str))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
