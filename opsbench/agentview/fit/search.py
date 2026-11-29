"""The search (AVMIN.md sections 9.3-9.6): none, singles, sensor variants, the pair stage, boundary refits, the
full-resolution pass and the narrow refits. The gold is never read here."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field

import numpy as np

from ..errors import BudgetExceeded
from ..model.faults import NONE, SENSOR, Hyp
from ..model.nuisance import AB_NAMES, iso_member, shrink_to_member
from .hypotheses import physical_singles, sensor_variants
from .lm import CONV_DCHI2, FitResult, PausedLM, lm
from .problem import Problem
from .project import project, sensor_column

MARGIN = {"power_0.10": 0.1319884, "ln3": 2.1972246, "ln10": 4.6051702}
T_FIT = 1.5
K_PAIRS = 6
SCAN_POINTS = 7
NULL_MARGIN = 0.1319884
UV_FAULT = ("free", "present", "sub")  # UV-block fits that carry uv_lamp_degraded
PAIR_COUNT = ("fitted faults (the hydraulic hypothesis's, plus uv_lamp_degraded when the UV block carries it); a low "
              "suction level read from the logged source level is a feature of every world, not a fitted fault, and "
              "is not counted")
SINGLE_JAC = 6  # stage A: the Jacobian budget of a single's fit (AVMIN.md section 9.3)
# speed-up B (AVMIN.md section 17g): a shorter first round for the singles
SHORT_JAC = 2  # Jacobians in the short round
SHORT_SCREEN = 2.0  # the short round's screen: this many times the pair screen ln 10 + S around the best
SHORT_RATE = 2.0  # the last round's rate is extrapolated over this many times the remaining Jacobians
SHORT_STOP = "short round"  # the stop label of a single stopped after its short round
SHORT_RULE = ("speed-up B: every single's stage-A fit (6 Jacobians) pauses after a short round of 2 Jacobians. A "
              "paused single goes on to its full budget, exactly as an uninterrupted fit, when (screen) its chi2 lies "
              "within 2 x (ln 10 + S) of the best world's chi2 after the short round (none, the singles, none with the "
              "UV fault; S = 25 + 0.1 x that best), or when, at the rate of its last Jacobian round (chi2 now / chi2 "
              "at its last Jacobian) kept up for twice its remaining Jacobians, its chi2 could reach that screen "
              "(moving) or pass the fit check (fit_check: chi2_nu <= T_fit). Otherwise it stops: its short-round "
              "point is kept (stop 'short round', not converged, its chi2 an upper bound), with the as-built pumps "
              "projected onto ISO 9906 2B and evaluated once instead of refitted. When the pair stage will run (no "
              "world passes the fit check after the short round, no parsimony sentence, or --pairs all), every "
              "stopped single is resumed to its full budget before stage B, so every later stage sees the "
              "uninterrupted search's singles.")
# build 4, F1 (AVMIN.md sections 9.4 and 17h): the pair screen's value is evaluated, not only predicted
PAIR_SCREEN_RULE = ("pair screen (build 4): every pair of two fault names, each with its best single, gets the screen "
                    "value min(Gauss-Newton prediction, scan). The Gauss-Newton prediction is build 3's: one step from "
                    "the union of the two singles' optima, with their Jacobian columns. The scan is evaluated: the "
                    "pair's chi2 (the observations' chi2, the ISO 9906 2B penalty entries excluded, at full "
                    "resolution, plus the UV block's no-fault chi2) at the better single's optimum, with the other "
                    "fault's first natural parameter on the singles' own grid (7 points over its range, which holds "
                    "its no-fault value) and its other parameters at their start values; a sensor fault, or a fault "
                    "without a parameter, is one evaluation. A pair is fitted (8 Jacobians) when its screen value is "
                    "within ln 10 + S of the best of none and the singles (threshold), when it is among the K = 6 "
                    "lowest screen values (top_k), when it is among the K = 6 lowest Gauss-Newton predictions "
                    "(top_k_gauss_newton: build 3's top K, so every pair build 3 fitted is still fitted), or when both "
                    "its faults are among the 4 best singles (best_singles); its fit starts from the point that gave "
                    "its screen value. Every other pair is reported as screened, with both numbers.")
# build 4, F2 (AVMIN.md sections 9.3 and 17h): a single that passes the fit check is never dropped by the refinement
# screen
F2_JAC = 8  # Jacobians per refinement round (stage B's budget)
F2_ROUNDS = 4  # at most this many rounds
F2_RULE = ("F2 (build 4): a single whose stage-A record passes the fit check (total chi2_nu <= T_fit, as the pair "
           "rule reads it) but lies outside stage B's screen (more than ln 10 + S above the best of none, the singles "
           "and none with the UV fault; S = 25 + 0.1 x that best) is not dropped. If it has not converged it is "
           "refined in rounds of 8 Jacobians, each round starting where the last one ended (its point and its last "
           "Jacobian, also when that round fitted worse), until a round stops for any reason other than its Jacobian "
           "budget (converged, or no decrease at a fresh Jacobian) or changes the chi2 by less than the LM's own "
           "convergence threshold (0.02: the round stalled), at most 4 rounds; its record is the lowest chi2 of stage "
           "A and the rounds. It then gets its own second start (one Latin-hypercube start, 6 Jacobians), as the "
           "three best singles inside the screen do; those three are chosen as in build 3, before its rounds, so it "
           "never takes one of their places. The class stage gives it its boundary refit whatever its distance from "
           "the best. The class stage's screen and the full-resolution pass keep their own rules (the best world and "
           "every class within ln 10 + S of it), read on the best as the rounds left it.")
# build 4, F3 (AVMIN.md sections 9.6 and 17h): the narrow refits
NARROW_JAC = 4  # Jacobians per narrow round (build 3's narrow-refit budget)
NARROW_ROUNDS = 4  # at most this many rounds for the start that goes on, its first round included
NARROW_FAR = MARGIN["ln10"]  # 'far above its wide world': more than the widest margin (no new number)
NARROW_RULE = ("F3 (build 4): every world of the full-resolution pass is first refitted inside the narrow boxes as in "
               "build 3 (from the wide world clipped into the narrow box, 4 Jacobians). The narrow box lies inside the "
               "wide box, so a narrow world can fit better than its wide world only where the wide search stopped "
               "short; the narrow refit is compared with its wide world. A refit that ends more than ln 10 above its "
               "wide world, of a world that could change a narrow reading (lowered by that gap, one of its candidates, "
               "or one of its threshold twins' candidates (the twins evaluated from it, off the record), would come "
               "within ln 10 of the best of the ticket or the labeller reading as the narrow refits stand; worlds "
               "taken in order of their wide chi2), gets a second start from the narrow box's documented centre "
               "(every nuisance at its centre value in the narrow box: as-built at the catalogue curve, roughness and "
               "minor-loss factors 1, biases and held levels 0, DOL frequency 0, filter share and deposit terms at "
               "their start values) with the wide world's fault parameters, 4 Jacobians. The lower of the two goes on "
               "in rounds of 4 Jacobians, each from the last round's point and Jacobian, until a round stops for any "
               "reason other than its budget, stalls (changes the chi2 by less than the LM's 0.02), ends within ln 10 "
               "of its wide world, or after 4 rounds in all; the narrow world is the lowest chi2 of the two starts and "
               "the rounds, and only it stays on record. A narrow world is unresolved when it did not converge and "
               "lies more than ln 10 above its wide world: AV-min cannot tell a narrow box that costs that much from a "
               "refit that stopped short. A narrow reading is not graded (flagged instead) when an unresolved world "
               "could change it: lowered by its gap to its wide world, one of its candidates, or one of its threshold "
               "twins' candidates, would come within ln 10 of the reading's best (the same test as above).")


def n_fitted(hf, uv="none"):
    """Faults fitted in a world: the hydraulic hypothesis's faults, plus the UV fault when the UV block carries it.
    This is the pair rule's count (AVMIN.md section 8, 'Parsimony': pairs are fitted only when none and every single
    fail the fit check), used both where the rule is decided (Search.pair_policy) and in the candidate filter
    (fit.classes.within_parsimony).

    A low suction level read from the logged source level is not counted. plant.md lists the source-level transmitter
    (LT-001 on trains; the wet-well level on stations that log it) and the ticket defines low_suction_level as the
    mean source level below the minimum operating level stated in plant.md, so that level is read from the data, not
    fitted: up to the transmitter's input bias (at most its stated accuracy in the wide setting) every world carries
    the same one (AVMIN.md section 8: 'a derived feature of every world, not a hypothesis of its own'). It names the
    answer and counts towards the two faults an answer may hold (fit.classes.make_cands), but it is not a second
    explanation the parsimony sentence could forbid. Where the level is held rather than logged, low_suction_level is
    a fitted fault and is counted."""
    return len(hf.hyp.faults) + (1 if uv in UV_FAULT else 0)


def max_fitted(fit_pairs):
    """The most fitted faults a candidate world may have: two when pairs are candidates, else one."""
    return 2 if fit_pairs else 1


def out_of_range(hyp, mags, vocab):
    """The physical faults of ``hyp`` whose converted magnitude lies outside the ticket's plausible range. The
    natural-parameter ranges are mapped at the documented centre, and three reach past the ticket's maximum on purpose
    (AV-min's own 1.25 margin, which no document states: worn_pump, leak, check_valve_passing), so a fitted world can
    convert outside the range. Refitting with that bound active is not built: the fit is kept as fitted and flagged
    (``out_of_range`` in decision.json, per fit and per candidate)."""
    out = []
    for fi in hyp.physical:
        m, row = mags.get(fi.id), vocab.get(fi.name)
        if m is None or row is None or row.lo is None or row.hi is None:
            continue
        tol = 1e-6 * max(1.0, abs(row.hi - row.lo))
        if m < row.lo - tol or m > row.hi + tol:
            out.append(fi.id)
    return out


def world_id(hf, uv=""):
    """A world's id: the hydraulic fit's, with the UV fault appended when the UV block carries it."""
    s = hf.id
    if uv in UV_FAULT:
        s = (s + "+" if s != "none" else "") + f"uv_lamp_degraded[{uv}]"
    return s


@dataclass
class HFit:
    hyp: Hyp
    mode: str
    setting: str
    p: dict
    chi2: float
    n: int
    k: int  # fitted parameters: free nonlinear + projected columns
    converged: bool
    stop: str
    nsim: int
    njac: int
    cpu: float
    names: list = field(default_factory=list)
    x: np.ndarray | None = None
    J: np.ndarray | None = None
    mags: dict = field(default_factory=dict)
    tag_chi2: dict = field(default_factory=dict)
    tag_n: dict = field(default_factory=dict)
    coefs: dict = field(default_factory=dict)
    constraint: str = "free"
    member: dict = field(default_factory=dict)
    at_bound: list = field(default_factory=list)
    out_of_range: list = field(default_factory=list)  # converted magnitudes outside the ticket's range
    note: str = ""
    aux: dict = field(default_factory=dict)
    bounds: tuple = ({}, {})
    short: dict = field(default_factory=dict)  # speed-up B: the short round's decision for this single (or empty)
    twin_of: object = field(default=None, repr=False, compare=False)  # a threshold twin: the world it was made from
    # A6 fixes (2026-10-17): set by _fit_done when the fit's as-built left ISO 9906 2B: the pumps projected and the
    # projected point (the start of the refit inside the shrunk box). Read by the band refits (decide.band), which
    # then fit in the whole band box from that point; decision.json 'continued_fits' records the pumps projected in each
    # of its rounds (owner decision (B): decide.pipeline.continue_fits, whose rounds go on from the refit's point in the
    # world's own box, as the main search's later fits do)
    projected: dict = field(default_factory=dict, repr=False, compare=False)

    @property
    def nu(self):
        return max(self.n - self.k, 1)

    @property
    def chi2_nu(self):
        return self.chi2 / self.nu

    @property
    def id(self):
        return self.hyp.id + ("" if self.constraint == "free" else f"[{self.constraint}]")


@dataclass
class PausedSingle:
    """Speed-up B: a single whose stage-A fit is paused after its short round. ``lm`` holds the paused fit (resumed
    exactly, fit.lm.PausedLM) and ``pr`` its Problem; chi2 is the observations' chi2 at the paused point (as
    HFit.chi2 counts it), n and k as HFit's; lm_chi2 and jac_chi2 the LM's own chi2 (penalty entries included) now
    and at each Jacobian taken."""

    hyp: Hyp
    pr: object
    lm: object
    chi2: float
    n: int
    k: int
    njac: int
    jac_chi2: list
    lm_chi2: float
    mode: str = "search"
    setting: str = "wide"
    constraint: str = "free"
    kind: str = "physical"  # physical | sensor (the log line)
    null: float | None = None  # physical: the effect at the range end (the note)
    variants: int = 0  # sensor: variants screened (the log line)

    @property
    def id(self):
        return self.hyp.id


class Search:
    def __init__(self, ctx, log=print, budget_s=2700.0, pairs_all=False):
        self.ctx = ctx
        self.log = log
        self.budget = budget_s
        # speed-up B (AVMIN.md section 17g): a shorter first round for the singles, from the run's speed-ups
        self.short_singles = bool((getattr(ctx, "speedups", None) or {}).get("short_singles", False))
        self.pairs_all = bool(pairs_all)  # decide --pairs all: the pair stage runs whatever the pair rule says
        self.short_round = None  # speed-up B's record (decision.json 'short_round'); None with the switch off
        self.stopped = {}  # speed-up B: singles stopped after the short round, kept resumable (key -> PausedSingle)
        self.t0 = time.process_time()
        self.fits = []  # every hydraulic fit (all modes / settings)
        self.uv = {}
        self.dropped = []
        self.screened = []
        self.pair_screen = None  # build 4 (F1): the pair screen's record (decision.json 'pair_screen'), once it ran
        self.passing = None  # build 4 (F2): decision.json 'passing_singles', once stage B ran
        self.protected = []  # build 4 (F2): keys of the passing singles that lay outside stage B's screen
        self.narrow = None  # build 4 (F3): decision.json 'narrow_refits', once the narrow pass ran
        self.refit_records = {}  # H3b: the other refit passes' records (decision.json 'wide_refits')
        self.stage_cpu = {}
        self.sensor_screen = {}
        self.seed_bytes = ctx.seed_bytes

    # ---------------------------------------------------------------------------------------------------------
    @property
    def primary(self):
        """The setting the search runs in (decide.context.Context.primary): 'documented' since H3b (owner decision
        OD1 (b)), 'wide' in build 5's runs (decide --setting both) and in stand-ins without one."""
        return getattr(self.ctx, "primary", "wide")

    def cpu(self):
        return time.process_time() - self.t0

    def check_budget(self, stage):
        if self.cpu() > self.budget:
            raise BudgetExceeded(f"CPU budget {self.budget:.0f} s exceeded during {stage}")

    def _problem(self, hyp, mode, setting, start, fault_bounds, sensor_bounds, nuisance_bounds, fixed=None):
        """A fit's Problem and its start point (the start's values clipped into the box). ``fixed`` (build 5, b: the
        magnitude profile, fit.interval) holds parameters at given values; they are not fitted."""
        w = self.ctx.world[setting]
        pr = Problem(w, hyp, self.ctx.ticket.vocab, mode, fixed=fixed, fault_bounds=fault_bounds,
                     sensor_bounds=sensor_bounds, nuisance_bounds=nuisance_bounds)
        x0 = pr.x0.copy()
        if start:
            for i, n in enumerate(pr.names):
                if n in start:
                    x0[i] = start[n]
        x0 = np.clip(x0, pr.lo, pr.hi)
        return pr, x0

    def fit(self, hyp, mode="search", setting=None, start=None, max_jac=12, fault_bounds=None, sensor_bounds=None,
            nuisance_bounds=None, constraint="free", J0=None):
        setting = setting or self.primary
        pr, x0 = self._problem(hyp, mode, setting, start, fault_bounds, sensor_bounds, nuisance_bounds)
        res = lm(pr, x0, pr.lo, pr.hi, pr.typ, max_jac=max_jac, J0=J0)
        return self._fit_done(pr, res, hyp, mode, setting, constraint, fault_bounds, sensor_bounds, nuisance_bounds)

    def _member_box(self, w, hf, bad, nuisance_bounds):
        """The as-built of the pumps in ``bad`` projected onto ISO 9906 2B: (the shrunk nuisance box, the point)."""
        nb = dict(nuisance_bounds or {})
        pt = dict(hf.p)
        for u in bad:
            cm = w.cat_models[u]
            pm = w.pump_models(hf.p)[u]
            ab2, lam = shrink_to_member(cm, pm.asbuilt, *w.guar[u], w.p2[u])
            for k in AB_NAMES:
                c = 1.0 if k[0] == "f" else 0.0
                v = getattr(ab2, k)
                nb[f"ab_{k}@{u}"] = (min(c, v), max(c, v))
                pt[f"ab_{k}@{u}"] = v
        return nb, pt

    def _fit_done(self, pr, res, hyp, mode, setting, constraint, fault_bounds, sensor_bounds, nuisance_bounds,
                  append=True, fixed=None):
        """The end of a fit: the record at the LM's point, then, if an as-built pump left ISO 9906 2B, the projection
        and the refit inside the shrunk box (with the same ``fixed`` parameters as the fit, build 5's profile)."""
        w = self.ctx.world[setting]
        hf = self._finish(pr, res, hyp, mode, setting, constraint)
        # documented membership of the as-built pumps (ISO 9906 2B and a falling curve): project and refit
        bad = [u for u, ok in hf.member.items() if not ok]
        if bad:
            nb, pt = self._member_box(w, hf, bad, nuisance_bounds)
            pr2 = Problem(w, hyp, self.ctx.ticket.vocab, mode, fixed=fixed, fault_bounds=fault_bounds,
                          sensor_bounds=sensor_bounds, nuisance_bounds=nb)
            x2 = np.clip(np.array([pt.get(n, v) for n, v in zip(pr2.names, pr2.x0, strict=True)]), pr2.lo, pr2.hi)
            res2 = lm(pr2, x2, pr2.lo, pr2.hi, pr2.typ, max_jac=4)
            hf2 = self._finish(pr2, res2, hyp, mode, setting, constraint)
            hf2.note = f"as-built of {bad} projected onto ISO 9906 2B and refitted inside the shrunk box"
            hf2.projected = dict(pumps=list(bad), point=dict(pt))
            hf2.nsim += hf.nsim
            hf2.cpu += hf.cpu
            hf = hf2
        hf.bounds = (dict(fault_bounds or {}), dict(sensor_bounds or {}))
        if append:
            self.fits.append(hf)
        return hf

    def fit_short(self, hyp, start):
        """Speed-up B: a single's stage-A fit (SINGLE_JAC Jacobians) paused after its short round (SHORT_JAC). Returns
        a PausedSingle, or the finished HFit (not yet in self.fits) when the fit ends inside the short round."""
        pr, x0 = self._problem(hyp, "search", self.primary, start, None, None, None)
        res = lm(pr, x0, pr.lo, pr.hi, pr.typ, max_jac=SINGLE_JAC, pause_jac=SHORT_JAC)
        if not isinstance(res, PausedLM):
            return self._fit_done(pr, res, hyp, "search", self.primary, "free", None, None, None, append=False)
        npen = len(pr.world.penalty(pr.pdict(res.x)))
        return PausedSingle(hyp=hyp, pr=pr, lm=res, chi2=float(np.sum(res.r[: res.r.size - npen] ** 2)),
                            n=pr.n_obs, k=len(pr.names) + pr.ncols, njac=res.njac, jac_chi2=list(res.jac_chi2),
                            lm_chi2=res.chi2, setting=self.primary)

    def evaluate_at(self, hf, fault_bounds=None, sensor_bounds=None, constraint="free", note=""):
        """One evaluation of hf's world (its nonlinear parameters clipped into the given bounds; the linear ones
        re-projected), no refit. Labelled stop='twin', converged=False: its chi2 is an upper bound on the minimum."""
        from .lm import FitResult

        w = self.ctx.world[hf.setting]
        pr = Problem(w, hf.hyp, self.ctx.ticket.vocab, hf.mode, fault_bounds=fault_bounds, sensor_bounds=sensor_bounds)
        x = np.clip(np.array([hf.p.get(n, v) for n, v in zip(pr.names, pr.x0, strict=True)]), pr.lo, pr.hi)
        c0 = time.process_time()
        res = FitResult(x=x, chi2=float("nan"), r=np.zeros(0), J=None, nsim=0, njac=0, converged=False, stop="twin",
                        cpu=0.0)
        h2 = self._finish(pr, res, hf.hyp, hf.mode, hf.setting, constraint)
        h2.cpu = time.process_time() - c0
        h2.nsim = pr.nsim
        h2.bounds = (dict(fault_bounds or {}), dict(sensor_bounds or {}))
        h2.note = note
        self.fits.append(h2)
        return h2

    def _finish(self, pr, res, hyp, mode, setting, constraint):
        w = pr.world
        rv = pr.evaluate(res.x, keep=True)
        chi2_obs = float(np.sum(rv[: rv.size - pr.last["pen"].size] ** 2))
        p = pr.last["p"]
        tag_chi2 = {t: float(np.sum(d["r"] ** 2)) for t, d in pr.last["info"].items()}
        tag_n = {t: int(d["rows"].size) for t, d in pr.last["info"].items()}
        coefs = {t: [float(c) for c in d["coef"]] for t, d in pr.last["info"].items()}
        mags = {}
        try:
            mags = w.convert(p, hyp, pr.last["aux"])
        except Exception as e:  # noqa: BLE001
            mags = {fi.id: None for fi in hyp.physical}
            mags["_error"] = str(e)
        for fi in hyp.sensor:
            c = coefs.get(fi.host, [])
            mags[fi.id] = float(c[-1]) if c else 0.0
        member = {}
        for u in w.cat_models:
            if f"ab_f_q@{u}" in p:
                member[u] = iso_member(w.pump_models(p)[u], *w.guar[u], w.p2[u])
        at_bound = [n for n, v, a, z in zip(pr.names, res.x, pr.lo, pr.hi, strict=True)
                    if (v <= a + 1e-9 * max(1, abs(a))) or (v >= z - 1e-9 * max(1, abs(z)))]
        k = len(pr.names) + pr.last["ncols"]
        return HFit(hyp=hyp, mode=mode, setting=setting, p=p, chi2=chi2_obs, n=pr.n_obs, k=k, converged=res.converged,
                    stop=res.stop, nsim=pr.nsim, njac=res.njac, cpu=res.cpu, names=list(pr.names), x=res.x.copy(),
                    J=res.J, mags=mags, tag_chi2=tag_chi2, tag_n=tag_n, coefs=coefs, constraint=constraint,
                    member=member, at_bound=at_bound, aux=dict(pr.last["aux"]),
                    out_of_range=out_of_range(hyp, mags, self.ctx.ticket.vocab))

    # ---------------------------------------------------------------------------------------------------------
    def scale(self, mode="search"):
        w = self.ctx.world[self.primary]
        return w.rows["full"]["n"] / max(w.rows[mode]["n"], 1)

    def run(self):
        ctx = self.ctx
        t = time.process_time()
        # 1. none
        # a first no-fault fit, then the model-based masks (frozen logged commands) and the VFD input variance, then
        # the no-fault fit continued (25 Jacobians in all)
        first = self.fit(NONE, max_jac=8)
        self.log(f"none (first): chi2 {first.chi2:.1f} n {first.n} nu {first.chi2_nu:.3f} "
                 f"({first.stop}, {first.nsim} sims, {first.cpu:.0f} s)")
        changed = self._frozen_command_check(first)
        changed = self.vfd_input_variance(first) or changed
        self.fits.remove(first)
        self.none = self.fit(NONE, start=first.p, max_jac=17, J0=None if changed else first.J)
        self.none.nsim += first.nsim
        self.none.cpu += first.cpu
        self.log(f"none: chi2 {self.none.chi2:.1f} n {self.none.n} nu {self.none.chi2_nu:.3f} "
                 f"({self.none.stop}, {self.none.nsim} sims, {self.none.cpu:.0f} s)"
                 + (" after the frozen-command check / input variance" if changed else ""))
        self.stage_cpu["none"] = time.process_time() - t
        self.check_budget("none")
        # UV block
        if ctx.uv:
            t = time.process_time()
            self.uv_fits()
            self.stage_cpu["uv"] = time.process_time() - t
        # 2. singles
        t = time.process_time()
        self.fit_singles()
        if self.short_singles:
            self.pairs_guard()
        self.stage_cpu["singles"] = time.process_time() - t
        # 3. stage B: continue the competitive singles; second starts
        t = time.process_time()
        self.refine_competitive()
        self.stage_cpu["refine"] = time.process_time() - t
        # 4. pairs
        t = time.process_time()
        self.pairs = {}
        self.pair_rule = self.pair_policy()
        if self.pair_rule["fit_pairs"]:
            self.pair_stage()
        self.stage_cpu["pairs"] = time.process_time() - t
        return self

    def fit_singles(self):
        """Step 2: the singles' stage A (the physical singles, then the sensor-fault names). With speed-up B each fit
        pauses after its short round, and settle_short_round decides which go on."""
        ctx = self.ctx
        w = ctx.world[self.primary]
        singles, special, dropped = physical_singles(w, ctx.ticket)
        self.dropped += dropped
        self.special = special
        self.singles = {}
        for fi in singles:
            self.check_budget("singles")
            self.singles[fi.id] = self.single(fi)
        for name in [n for n in special if n in SENSOR]:
            self.check_budget("sensor singles")
            hf = self.sensor_single(name)
            if hf is not None:
                self.singles[hf.hyp.id] = hf
        if self.short_singles:
            self.settle_short_round()

    # ---------------------------------------------------------------------------------------------------------
    def _frozen_command_check(self, hf):
        """Logged controller outputs (exact tags) frozen while the fitted model moves: mask and report."""
        from .noise import frozen_exact_vs_model

        w = self.ctx.world[self.primary]
        changed = False
        pr = Problem(w, hf.hyp, self.ctx.ticket.vocab, "full")
        x = np.array([hf.p[n] for n in pr.names])
        if not any(o.ins.acc_basis == "exact" for o in w.obs):
            return False
        pr.evaluate(x, keep=True)
        for o in w.obs:
            if o.ins.acc_basis != "exact":
                continue
            d = pr.last["info"].get(o.tag)
            if d is None:
                continue
            yhat = np.full(w.N, np.nan)
            yhat[d["rows"]] = d["yhat"]
            db = 0.001 * o.ins.span
            bad = frozen_exact_vs_model(o.y, yhat, o.valid, db)
            if bad.any():
                for ww in self.ctx.world.values():
                    oo = ww.obs_by[o.tag]
                    oo.valid &= ~bad
                    for mode in ("search", "full"):
                        ww.set_rows(mode, ww.rows[mode]["sim"])
                self.ctx.counts.setdefault("frozen_command_vs_model", {})[o.tag] = int(bad.sum())
                changed = True
        return changed

    def vfd_input_variance(self, hf):
        """VFD stations: the logged drive command is reconstructed from its deadband crossings to within about one
        deadband / sqrt(12); each row's variance gets (d yhat / d f)^2 db^2 / 12, with d yhat / d f from one
        finite-difference simulation at the no-fault optimum, frozen thereafter (AVMIN.md section 6)."""
        w = self.ctx.world[self.primary]
        if w.archetype != "station" or not w.vfd:
            return False
        db = 0.001 * 60.0
        sc = [i for i in self.ctx.b.instruments if i.kind == "frequency"]
        if sc:
            db = 0.001 * sc[0].span
        df = 0.01
        var_f = db * db / 12.0
        p = dict(hf.p)
        mode = "full"
        res0 = w.simulate(p, NONE, mode)
        y0 = w.readings(res0, p, mode)
        saved = w.f_cmd.copy()
        idx = [w.unames.index(u) for u in w.vfd]
        w.f_cmd[idx] += df
        try:
            res1 = w.simulate(p, NONE, mode)
            y1 = w.readings(res1, p, mode)
        finally:
            w.f_cmd[:] = saved
        rows = w.rows[mode]["sim"]
        for o in w.obs:
            pos = w.rows[mode]["pos"][o.tag]
            g = rows[pos]
            deriv = (y1[o.tag] - y0[o.tag]) / df
            extra = np.zeros(w.N)
            extra[g] = deriv ** 2 * var_f
            for ww in self.ctx.world.values():
                ww.obs_by[o.tag].sig_extra2 = extra.copy()
        self.ctx.counts["vfd_input_variance"] = dict(db_hz=db, sigma_f_hz=float(np.sqrt(var_f)))
        self.log(f"VFD input variance: sigma_f {np.sqrt(var_f):.4f} Hz propagated to every tag")
        return True

    def uv_fits(self):
        ctx = self.ctx
        voc = ctx.ticket.vocab.get("uv_lamp_degraded")
        allowed = "uv_lamp_degraded" in ctx.ticket.allowed
        for setting, ub in ctx.uv.items():
            d = {"none": ub.fit(False)}
            if allowed:
                d["free"] = ub.fit(True)
                d["present"] = ub.fit(True, ub.lamp_k_box(voc.m_min, voc.hi))
                d["sub"] = ub.fit(True, ub.lamp_k_box(0.0, voc.m_min - 1e-6))
            self.uv[setting] = d
        u = self.uv[self.primary]
        self.log(f"uv block: none chi2 {u['none']['chi2']:.1f} n {u['none']['n']}; "
                 + (f"uv free {u['free']['chi2']:.1f} m {u['free']['magnitude']:.2f}; present "
                    f"{u['present']['chi2']:.1f} m {u['present']['magnitude']:.2f}" if "free" in u
                    else "uv not allowed"))

    # ---------------------------------------------------------------------------------------------------------
    def single(self, fi):
        """Scan the fault's natural parameter with the nuisances at the none optimum, then LM from the best point."""
        ctx = self.ctx
        w = ctx.world[self.primary]
        hyp = Hyp((fi,))
        pr = Problem(w, hyp, ctx.ticket.vocab, "search")
        base = dict(self.none.p)
        fparams = [q for q in pr.params if q.group == "fault"]
        start = dict(base)
        for q in fparams:
            start[q.name] = q.x0
        null = None
        if fparams:
            q = fparams[0]
            grid = np.linspace(q.lo, q.hi, SCAN_POINTS)
            best = None
            for v in grid:
                s = dict(start)
                s[q.name] = v
                x = np.clip(np.array([s.get(n, 0.0) for n in pr.names]), pr.lo, pr.hi)
                try:
                    r = pr(x)
                except Exception:  # noqa: BLE001
                    continue
                c = float(r @ r)
                if best is None or c < best[0]:
                    best = (c, v)
            # null-effect test at the end of the range (Sum (dyhat/sigma)^2 against the none optimum)
            far = q.hi if abs(q.hi - q.x0) >= abs(q.lo - q.x0) else q.lo
            null = self._effect(pr, start, q.name, far)
            if best is not None:
                start[q.name] = best[1]
        else:
            null = self._effect(pr, start, None, None)
        if null is not None and null < NULL_MARGIN:
            self.dropped.append(dict(hyp=hyp.id,
                                     reason=f"null effect: sum (dyhat/sigma)^2 = {null:.3g} at the range end"))
            self.log(f"  {hyp.id}: dropped (null effect {null:.3g})")
            return None
        if self.short_singles:  # speed-up B: the short round (finished, or paused for settle_short_round)
            hf = self.fit_short(hyp, start)
            if isinstance(hf, PausedSingle):
                hf.null = null
                self.log(f"  {hyp.id}: short round chi2 {hf.chi2:.1f} after {hf.njac} Jacobians ({hf.pr.nsim} sims)")
                return hf
        else:
            hf = self.fit(hyp, start=start, max_jac=SINGLE_JAC)
        return self._single_done(hf, null)

    def _single_done(self, hf, null):
        hf.note = (hf.note + f"; effect at range end {null:.3g}").strip("; ") if null is not None else hf.note
        self.log(f"  {hf.hyp.id}: chi2 {hf.chi2:.1f} nu {hf.chi2_nu:.3f} mags {fmt_mags(hf.mags)} "
                 f"({hf.stop}, {hf.nsim} sims, {hf.cpu:.0f} s)")
        return hf

    def _effect(self, pr, start, name, value):
        """Sum over observed rows of ((yhat(fault at value) - yhat(none optimum)) / sigma)^2."""
        w = pr.world
        try:
            x0 = np.clip(np.array([start.get(n, 0.0) for n in pr.names]), pr.lo, pr.hi)
            pr.evaluate(x0, keep=True)
            a = {t: d["yhat"] for t, d in pr.last["info"].items()}
            sig = {t: d["sig"] for t, d in pr.last["info"].items()}
            s = dict(start)
            if name is not None:
                s[name] = value
            x1 = np.clip(np.array([s.get(n, 0.0) for n in pr.names]), pr.lo, pr.hi)
            if name is None:
                # parameter-less fault (reverse rotation): compare with the none world itself
                pn = Problem(w, NONE, self.ctx.ticket.vocab, "search")
                xn = np.clip(np.array([start.get(n, 0.0) for n in pn.names]), pn.lo, pn.hi)
                pn.evaluate(xn, keep=True)
                b = {t: d["yhat"] for t, d in pn.last["info"].items()}
                pr.evaluate(x1, keep=True)
                a = {t: d["yhat"] for t, d in pr.last["info"].items()}
            else:
                pr.evaluate(x1, keep=True)
                b = {t: d["yhat"] for t, d in pr.last["info"].items()}
            return float(sum(np.sum(((a[t] - b[t]) / sig[t]) ** 2) for t in a if t in b)) * self.scale()
        except Exception:  # noqa: BLE001
            return None

    def sensor_single(self, name):
        """Every host x form x onset scored by projection at the none optimum (no simulation), then the best variant
        refitted with the nuisances free."""
        ctx = self.ctx
        w = ctx.world[self.primary]
        pr = Problem(w, NONE, ctx.ticket.vocab, "search")
        x = np.array([self.none.p[n] for n in pr.names])
        pr.evaluate(x, keep=True)
        info = pr.last["info"]
        t_end = float(w.t[-1] + 60.0)
        scores = []
        for fi in sensor_variants(w, name):
            o = w.obs_by[fi.host]
            d = info.get(fi.host)
            if d is None:
                continue
            col = sensor_column(w.t[d["rows"]], t_end, fi.form, fi.onset, w.log.recal.get(fi.host, ()))
            if name == "flow_sensor_fault":
                col = col * d["yhat"] / 100.0
                a, z = ctx.ticket.vocab[name].lo, ctx.ticket.vocab[name].hi
            else:
                a, z = -6.0 * o.acc, 6.0 * o.acc
            r, coef, _ = project(d["y"], d["yhat"], d["sig"], o.seg[d["rows"]], o.nseg, o.bias, o.hw, (col, a, z))
            c0 = float(np.sum(d["r"] ** 2))
            scores.append((float(np.sum(r ** 2)) - c0, fi, coef[-1] if coef else 0.0))
        if not scores:
            self.dropped.append(dict(hyp=name, reason="no host instrument logged"))
            return None
        scores.sort(key=lambda s: s[0])
        self.sensor_screen[name] = [dict(variant=s[1].id, dchi2_at_none=s[0] * self.scale(), coef=s[2])
                                    for s in scores[:8]]
        fi = scores[0][1]
        if self.short_singles:  # speed-up B: the short round (finished, or paused for settle_short_round)
            hf = self.fit_short(Hyp((fi,)), self.none.p)
            if isinstance(hf, PausedSingle):
                hf.kind, hf.variants = "sensor", len(scores)
                self.log(f"  {hf.hyp.id}: short round chi2 {hf.chi2:.1f} after {hf.njac} Jacobians "
                         f"({len(scores)} variants screened; {hf.pr.nsim} sims)")
                return hf
        else:
            hf = self.fit(Hyp((fi,)), start=self.none.p, max_jac=SINGLE_JAC)
        return self._sensor_done(hf, len(scores))

    def _sensor_done(self, hf, variants):
        self.log(f"  {hf.hyp.id}: chi2 {hf.chi2:.1f} nu {hf.chi2_nu:.3f} mags {fmt_mags(hf.mags)} "
                 f"({variants} variants screened; {hf.stop}, {hf.nsim} sims)")
        return hf

    # ---------------------------------------------------------------------------------- speed-up B: the short round
    def short_round_decisions(self):
        """Which singles paused after the short round go on (AVMIN.md section 17g; SHORT_RULE). Returns ({key:
        decision}, summary). Every quantity is the search's own, at the short round: total chi2 at full resolution
        (Search.total, the UV block's no-fault chi2 included), the best of none, the singles and none with the UV
        fault (best_single_total), S (slack). The UV block's chi2 is a constant here and is not extrapolated."""
        best = self.best_single_total()
        S = self.slack()
        screen = best + SHORT_SCREEN * (MARGIN["ln10"] + S)
        uvn = self.uv[self.primary]["none"]["chi2"] if self.uv else 0.0
        out = {}
        for key, v in self.singles.items():
            if not isinstance(v, PausedSingle):
                continue
            total = self.total(v)
            last = v.jac_chi2[-1] if v.jac_chi2 else 0.0
            rho = min(max(v.lm_chi2 / last, 0.0), 1.0) if last > 0 else 1.0
            left = max(SINGLE_JAC - v.njac, 0)
            proj = (total - uvn) * rho ** (SHORT_RATE * left) + uvn
            n = v.n * self.scale(v.mode) if v.mode == "search" else v.n
            k = v.k
            if self.uv:
                n += self.uv[self.primary]["none"]["n"]
                k += self.uv[self.primary]["none"]["p"]
            fit_target = T_FIT * max(n - k, 1)
            if total <= screen:
                reasons = ["screen"]
            elif proj <= screen:
                reasons = ["moving"]
            elif proj <= fit_target:
                reasons = ["fit_check"]
            else:
                reasons = []
            out[key] = {"continue": bool(reasons), "reasons": reasons, "total": total, "projected": proj,
                        "rate": rho, "jacobians": v.njac, "fit_check_chi2": fit_target}
        return out, dict(best=best, S=S, screen=screen)

    def settle_short_round(self):
        """Speed-up B: after every single's short round, continue the ones short_round_decisions keeps (resumed:
        exactly the uninterrupted fit) and stop the others at their short-round point; then enter every single into
        the record in the search's own order."""
        dec, summ = self.short_round_decisions()
        cont, stop, done = [], [], []
        for key in list(self.singles):
            v = self.singles[key]
            if isinstance(v, PausedSingle):
                d = dict(dec[key])
                self.check_budget("singles after the short round")
                if d["continue"]:
                    hf = self._resume_single(v)
                    cont.append(key)
                else:
                    hf = self._stop_single(v)
                    self.stopped[key] = v
                    stop.append(key)
                d["stopped"] = not d["continue"]
                hf.short = d
                self.singles[key] = hf
            elif v is not None:
                done.append(key)
            if self.singles[key] is not None:
                self.fits.append(self.singles[key])
        self.short_round = dict(summ, jacobians=SHORT_JAC, budget=SINGLE_JAC, rule=SHORT_RULE, continued=sorted(cont),
                                stopped=sorted(stop), finished_in_short_round=sorted(done), resumed=None,
                                decisions=dec)
        self.log(f"short round (speed-up B): best {summ['best']:.1f}, screen {summ['screen']:.1f}; continued "
                 f"{len(cont)}, stopped {len(stop)}, finished inside it {len(done)}")

    def _resume_single(self, v):
        """A paused single run on to its full stage-A budget: the very fit an uninterrupted search makes."""
        res = v.lm.resume()
        hf = self._fit_done(v.pr, res, v.hyp, v.mode, v.setting, v.constraint, None, None, None, append=False)
        return self._single_done(hf, v.null) if v.kind == "physical" else self._sensor_done(hf, v.variants)

    def _stop_single(self, v):
        """A single stopped after its short round: the record at its short-round point (stop SHORT_STOP, not
        converged: its chi2 is an upper bound on the hypothesis's best). If an as-built pump lies outside ISO 9906
        2B there, its as-built is projected onto 2B as a fit does, but evaluated once instead of refitted. The paused
        fit itself is left untouched (resume_stopped can still run it on)."""
        c0 = time.process_time()
        p = v.lm
        w = self.ctx.world[v.setting]
        pr2, _ = self._problem(v.hyp, v.mode, v.setting, None, None, None, None)  # v.pr's own count stays as it is
        res = FitResult(x=p.x, chi2=p.chi2, r=p.r, J=p.J, nsim=p.nsim, njac=p.njac, converged=False, stop=SHORT_STOP,
                        cpu=p.cpu, history=list(p.history))
        hf = self._finish(pr2, res, v.hyp, v.mode, v.setting, v.constraint)
        hf.nsim = v.pr.nsim + pr2.nsim
        bad = [u for u, ok in hf.member.items() if not ok]
        if bad:
            nb, pt = self._member_box(w, hf, bad, None)
            pr3 = Problem(w, v.hyp, self.ctx.ticket.vocab, v.mode, nuisance_bounds=nb)
            x3 = np.clip(np.array([pt.get(n, q) for n, q in zip(pr3.names, pr3.x0, strict=True)]), pr3.lo, pr3.hi)
            res3 = FitResult(x=x3, chi2=float("nan"), r=np.zeros(0), J=None, nsim=0, njac=p.njac, converged=False,
                             stop=SHORT_STOP, cpu=0.0)
            hf3 = self._finish(pr3, res3, v.hyp, v.mode, v.setting, v.constraint)
            hf3.note = (f"as-built of {bad} projected onto ISO 9906 2B and evaluated there (stopped after the short "
                        "round: no refit)")
            hf3.nsim += hf.nsim
            hf = hf3
        hf.cpu = p.cpu + (time.process_time() - c0)
        hf.bounds = ({}, {})
        return self._single_done(hf, v.null) if v.kind == "physical" else self._sensor_done(hf, v.variants)

    def pairs_need_every_single(self):
        """Will the pair stage run? It uses every single (each name's best host, its point and its Jacobian)."""
        if not self.ctx.ticket.pairs_allowed:
            return False
        return self.pairs_all or bool(self.pair_policy()["fit_pairs"])

    def pairs_guard(self):
        """Speed-up B, after settle_short_round: when the pair stage will run, every stopped single is resumed now,
        before stage B, so stage B, the pair rule and the pair screen see the uninterrupted search's singles. If a world
        passes the fit check now it passes after stage B too (stage B only improves fits), so the pair stage will not
        run and the stopped singles' paused fits are dropped."""
        if not self.stopped:
            return
        if self.pairs_need_every_single():
            self.resume_stopped("the pair stage will run: it uses every single")
            return
        for v in self.stopped.values():
            v.lm.close()
        self.stopped = {}

    def resume_stopped(self, reason):
        """Run every stopped single on to its full budget, in place (same record position)."""
        for key, v in list(self.stopped.items()):
            self.check_budget("singles resumed after the short round")
            old = self.singles[key]
            hf = self._resume_single(v)
            hf.short = dict(old.short, resumed=reason)
            i = next(j for j, h in enumerate(self.fits) if h is old)
            self.fits[i] = hf
            self.singles[key] = hf
            del self.stopped[key]
        if self.short_round is not None:
            self.short_round["resumed"] = reason

    # ---------------------------------------------------------------------------------------------------------
    def total(self, hf, uv="none", setting=None):
        """Total chi2 (hydraulic + UV block) estimated at full resolution."""
        setting = setting or self.primary
        c = hf.chi2 * (self.scale(hf.mode) if hf.mode == "search" else 1.0)
        if self.uv:
            c += self.uv[setting][uv]["chi2"]
        return c

    def best_single_total(self):
        cands = [self.total(self.none)]
        cands += [self.total(h) for h in self.singles.values() if h is not None]
        if self.uv and "free" in self.uv[self.primary]:
            cands.append(self.total(self.none, "free"))
        return min(cands)

    def slack(self):
        return 25.0 + 0.1 * self.best_single_total()

    def refine_competitive(self):
        """Step 3: stage B (one 8-Jacobian pass for every unconverged single within ln 10 + S of the best), F2's
        refinement of the passing singles outside that screen, then the second starts: the three best singles within
        the screen, chosen as build 3 chose them (after stage B, before F2's rounds, so a refined single never takes
        one of their places), and each of F2's singles."""
        best = self.best_single_total()
        S = self.slack()
        protect = self.passing_outside_screen(best, S)  # F2 (build 4): read on the stage-A records, before stage B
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
        # second starts (Latin hypercube on the nuisances, seeded by the bundle bytes and the hypothesis id): the three
        # best singles within the screen, chosen as in build 3, before F2's rounds can lower the best. A single F2
        # protects lies outside this screen (its record is stage A's, above the best before stage B + ln 10 + S), so
        # it is never among them.
        best = self.best_single_total()
        comp = sorted([h for h in self.singles.values()
                       if h is not None and self.total(h) <= best + MARGIN["ln10"] + S], key=lambda h: h.chi2)[:3]
        for key in protect:  # F2: a passing single outside the screen is refined until it converges
            self.refine_passing(key)
        before = {key: self.singles[key] for key in protect}
        for hf in comp:
            self.second_start(hf)
        for key in protect:  # F2: each passing single outside the screen gets its own second start
            fits = self.second_start(self.singles[key], note=" (F2)")
            ent = next(e for e in self.passing["refined"] if e["id"] == key)
            ent["second_start"] = dict(by="F2", totals=[self.total(h) for h in fits], stops=[h.stop for h in fits],
                                       improved=self.singles[key] is not before[key])

    def second_start(self, hf, note=""):
        """One Latin-hypercube start on the nuisances (6 Jacobians) for a single; its record takes the new fit when that
        fits better. Returns the second-start fits (each is also in self.fits)."""
        self.check_budget("second starts")
        out = []
        for j, st in enumerate(self.lhs_starts(hf, 1)):
            h2 = self.fit(hf.hyp, start=st, max_jac=6)
            h2.note = f"second start {j + 1}{note}"
            out.append(h2)
            if h2.chi2 < hf.chi2 - 1e-6:
                self.log(f"  second start improved {hf.hyp.id}: {hf.chi2:.1f} -> {h2.chi2:.1f}")
                self.singles[hf.hyp.id] = h2
                hf = h2
        return out

    # ---------------------------------------------------------------------------------- build 4, F2: passing singles
    def passing_outside_screen(self, best, S):
        """F2 (F2_RULE): the singles whose stage-A record passes the fit check (total chi2_nu <= T_fit, as pair_policy
        reads it), and which of them lie outside stage B's screen (best + ln 10 + S). Starts the 'passing_singles'
        record and returns the keys of those outside, in the singles' order (self.protected)."""
        lim = best + MARGIN["ln10"] + S
        rows, keys = [], []
        for key, hf in self.singles.items():
            if hf is None:
                continue
            nu = self.total_nu(hf)
            if nu > T_FIT:
                continue
            tot = self.total(hf)
            rows.append(dict(id=hf.hyp.id, total=tot, chi2_nu=nu, inside_screen=tot <= lim, converged=hf.converged,
                             stop=hf.stop))
            if tot > lim:
                keys.append(key)
                self.log(f"F2: {hf.hyp.id} passes the fit check (chi2_nu {nu:.3f}) but lies {tot - lim:.1f} outside "
                         f"the refinement screen ({lim:.1f}): refined until it converges, second start, boundary refit")
        self.protected = keys
        self.passing = dict(rule=F2_RULE, T_fit=T_FIT, best=best, S=S, screen=lim, jacobians_per_round=F2_JAC,
                            rounds_max=F2_ROUNDS, passing=rows, refined=[], boundary_refits=[])
        return keys

    def refine_passing(self, key):
        """F2: refine a passing single that lies outside stage B's screen, in rounds of F2_JAC Jacobians, until a round
        stops for any reason other than its budget or stalls (changes the chi2 by less than the LM's convergence
        threshold CONV_DCHI2), at most F2_ROUNDS rounds. Each round starts at the last round's point with its last
        Jacobian, so a round that fitted worse (on k13064 the first one did, after the as-built's projection onto
        ISO 9906 2B) is continued, not repeated. A stall is the other face of that projection: on k13072 the air
        single's as-built was projected back to the same point every round (24,650.610, .619, .620, .620). The single's
        record is the lowest chi2 of stage A and the rounds; the rounds not kept leave no record in self.fits, as stage
        B's worse refits do not. Every round is listed in 'passing_singles'."""
        c0 = time.process_time()
        hf = self.singles[key]
        ent = dict(id=hf.hyp.id, stage_a=dict(chi2=hf.chi2, total=self.total(hf), chi2_nu=self.total_nu(hf),
                                              stop=hf.stop, converged=hf.converged, mags=dict(hf.mags)),
                   rounds=[], kept="stage A", ended=hf.stop, stalled=False)
        self.passing["refined"].append(ent)
        if not hf.converged:
            kept = cur = hf
            self.check_budget("refinement of a passing single (F2)")
            self.fits.remove(hf)
            try:
                for i in range(1, F2_ROUNDS + 1):
                    if i > 1:
                        self.check_budget("refinement of a passing single (F2)")
                    h2 = self.fit(cur.hyp, start=cur.p, max_jac=F2_JAC, J0=cur.J)
                    self.fits.remove(h2)
                    ent["rounds"].append(dict(round=i, chi2=h2.chi2, total=self.total(h2), chi2_nu=self.total_nu(h2),
                                              stop=h2.stop, converged=h2.converged, njac=h2.njac, nsim=h2.nsim,
                                              cpu_s=h2.cpu, mags=dict(h2.mags), note=h2.note))
                    self.log(f"  F2 round {i} {h2.hyp.id}: chi2 {h2.chi2:.1f} nu {self.total_nu(h2):.3f} mags "
                             f"{fmt_mags(h2.mags)} ({h2.stop}, {h2.nsim} sims, {h2.cpu:.0f} s)")
                    if h2.chi2 < kept.chi2:
                        kept, ent["kept"] = h2, f"round {i}"
                    ent["stalled"] = abs(h2.chi2 - cur.chi2) < CONV_DCHI2
                    cur = h2
                    if h2.stop != "budget" or ent["stalled"]:
                        break
            finally:  # also when the CPU budget runs out between rounds (R4): the lowest record so far stays
                ent["ended"] = cur.stop
                n = len(ent["rounds"])
                kept.note = (kept.note + f"; F2: a passing single outside the refinement screen, refined in {n} "
                             f"round{'' if n == 1 else 's'} of {F2_JAC} Jacobians (kept: {ent['kept']})").strip("; ")
                self.fits.append(kept)
                self.singles[key] = kept
        ent["cpu_s"] = time.process_time() - c0
        return ent

    def passing_kept(self):
        """F2: the current worlds of the passing singles that lay outside stage B's screen. The class stage gives each
        its boundary refit whatever its distance from the best (fit.classes.boundary_refits, keep)."""
        return [self.singles[k] for k in getattr(self, "protected", ()) if self.singles.get(k) is not None]

    # ---------------------------------------------------------------------------------- build 4, F3: narrow refits
    def narrow_centre(self, hf, setting="narrow"):
        """F3: the narrow refit's second start: every nuisance of the narrow world at its documented centre (its start
        value, Param.x0: as-built at the catalogue curve, roughness and minor-loss factors 1, biases and held levels 0,
        DOL frequency 0, filter share and deposit terms at their start values), with hf's fault parameters."""
        st = {q.name: q.x0 for q in self.ctx.world[setting].nuisance()}
        st.update({k: v for k, v in hf.p.items() if k.startswith("f:")})
        return st

    def _narrow_row(self, h, **extra):
        return dict(extra, chi2=h.chi2, stop=h.stop, converged=h.converged, njac=h.njac, nsim=h.nsim, cpu_s=h.cpu,
                    mags={k: v for k, v in h.mags.items() if not str(k).startswith("_")}, note=h.note)

    def narrow_pass(self, worlds, setting="narrow"):
        """Step 7's narrow refits (NARROW_RULE; build 4, F3). ``worlds``: the full pass's wide worlds. Each gets build
        3's narrow refit (from the wide world clipped into the narrow box, NARROW_JAC Jacobians, with its bounds and
        constraint). Then, in order of their wide chi2, each refit that ends more than NARROW_FAR above its wide world,
        of a world that could change a narrow reading (narrow_could_matter), gets the centre start and rounds
        (_narrow_f3). Build 3 stopped such refits far above narrow worlds that exist (RESULTS-AVMIN-FRESH2-2026-10-10
        section 4.5: k13104 28,887 against 10,011.5; on k13083 the gold class's world at 49,256). Returns the narrow
        worlds, one per wide world, in order; records every one in self.narrow (decision.json 'narrow_refits') with its
        gap to its wide world and whether it is unresolved (not converged, and more than NARROW_FAR above its wide
        world)."""
        c0 = time.process_time()
        w = self.ctx.world[self.primary]
        rec = dict(rule=NARROW_RULE, jacobians_per_round=NARROW_JAC, rounds_max=NARROW_ROUNDS, far=NARROW_FAR,
                   worlds=[], acted=0, unresolved=0)
        if setting == "narrow":
            self.narrow = rec
        else:  # H3b: the wide reading, refitted from the documented worlds as the narrow one is (decide.pipeline)
            rec.update(setting=setting, source_setting=self.primary)
            self.refit_records = dict(getattr(self, "refit_records", None) or {}, **{setting: rec})
        if self.primary != "wide":
            rec["source_setting"] = self.primary  # 'wide_chi2' and 'gap' are then against the documented world
        out, ents = [], rec["worlds"]
        for hf in worlds:
            self.check_budget(f"{setting} refits")
            fb, sb = hf.bounds
            h3 = self.fit(hf.hyp, mode="full" if w.stride > 1 else hf.mode, setting=setting, start=hf.p,
                          max_jac=NARROW_JAC, fault_bounds=fb, sensor_bounds=sb, constraint=hf.constraint)
            out.append(h3)
            ents.append(dict(id=h3.id, wide_chi2=hf.chi2, wide_stop=hf.stop, build3=self._narrow_row(h3), acted=False,
                             why="", matters_by=None, rounds=[], kept="build 3's refit"))
        try:
            for i in sorted(range(len(worlds)), key=lambda j: worlds[j].chi2):
                hf, ent = worlds[i], ents[i]
                gap = out[i].chi2 - hf.chi2
                if gap <= NARROW_FAR:
                    ent["why"] = f"within ln 10 of its {self.primary} world"  # A6 fixes: the source world's setting
                elif not self.narrow_could_matter(out, i, gap, ent, setting=setting):
                    ent["why"] = (f"cannot matter: {gap:.1f} above its {self.primary} world, but lowered by that much "
                                  "neither it nor its threshold twins would come within ln 10 of the best of a "
                                  "narrow reading")
                else:
                    out[i] = self._narrow_f3(hf, out[i], ent, setting=setting)
        finally:  # also when the CPU budget runs out (R4): every entry says where its world stands
            for hf, h, ent in zip(worlds, out, ents, strict=True):
                scale = self.scale(h.mode) if h.mode == "search" else 1.0
                ent.update(chi2=h.chi2, stop=h.stop, converged=h.converged, gap=h.chi2 - hf.chi2,
                           gap_total=(h.chi2 - hf.chi2) * scale,
                           unresolved=bool(not h.converged and h.chi2 - hf.chi2 > NARROW_FAR))
            rec["acted"] = sum(e["acted"] for e in ents)
            rec["unresolved"] = sum(e["unresolved"] for e in ents)
            rec["cpu_s"] = time.process_time() - c0
        for h, ent in zip(out, ents, strict=True):
            self.log(f"  {setting} {h.id}: chi2 {h.chi2:.1f} ({h.stop}); {self.primary} {ent['wide_chi2']:.1f}; "
                     + (f"F3: kept {ent['kept']}" if ent["acted"] else ent["why"])
                     + ("; unresolved" if ent["unresolved"] else ""))
        return out

    def narrow_could_matter(self, nar, i, gap, ent=None, setting="narrow"):
        """F3: could narrow world nar[i], lowered by ``gap`` (its distance above its wide world), change a narrow
        reading? True when, in the ticket or the labeller reading, one of its candidates (fit.classes.make_cands, with
        the pair rule's filter), or one of its threshold twins' candidates, would come within NARROW_FAR of that
        reading's best as the narrow refits stand (a reading with no refit in it yet: any candidate). This is the test
        decide.pipeline.narrow_unresolved applies when it decides whether an unresolved world keeps a narrow reading
        from being graded: there each narrow twin carries the gap of the world it was made from, so here the twins are
        judged with that gap. They are evaluated as the full pass will make them from this world (fit.classes.
        threshold_twins), off the record; a world F3 leaves alone keeps this refit, so the full pass makes the same
        twins. The readings' bests here leave out every twin and only fall as F3 goes on, so a world F3 leaves alone
        can never keep a reading from being graded (review of build 4: a twin below its source, or a present-side twin
        in the labeller reading of a world outside it, did). ``ent``: the world's narrow_refits entry, which gets
        'matters_by' and, when the twins were evaluated, 'twin_check'."""
        from .classes import in_reading, make_cands, threshold_twins, within_parsimony  # fit.classes imports this

        pairs_ok = (getattr(self, "pair_rule", None) or {}).get("fit_pairs", True)
        cands = within_parsimony(make_cands(self, setting, nar, full=True), pairs_ok)
        h = nar[i]
        g = gap * (self.scale(h.mode) if h.mode == "search" else 1.0)
        best = {r: min((c.chi2 for c in cands if in_reading(c, r)), default=np.inf) for r in ("ticket", "labeller")}

        def near(cs):
            return any(in_reading(c, r) and c.chi2 - g <= best[r] + NARROW_FAR for c in cs for r in best)

        ent = {} if ent is None else ent
        if near([c for c in cands if c.hyd is h]):
            ent["matters_by"] = "world"
            return True
        n0 = len(self.fits)
        try:
            twins = threshold_twins(self, [h], setting, log=lambda msg: None)
        finally:  # off the record, also when the CPU budget runs out between two twins
            del self.fits[n0:]
        ent["twin_check"] = [dict(id=t.id, chi2=t.chi2) for t in twins]
        if twins and near(within_parsimony(make_cands(self, setting, twins, full=True), pairs_ok)):
            ent["matters_by"] = "threshold twin"
            return True
        return False

    def _narrow_f3(self, hf, h3, ent, setting="narrow"):
        """F3 for one world: the centre start (NARROW_JAC Jacobians); the lower of it and build 3's refit goes on in
        rounds of NARROW_JAC Jacobians from the last round's point and Jacobian (as F2's rounds), until a round stops
        for any reason other than its budget, stalls (changes the chi2 by less than CONV_DCHI2), ends within
        NARROW_FAR of the wide world, or after NARROW_ROUNDS rounds in all. The lowest chi2 is kept, in the place of
        build 3's record; the other fits leave no record in self.fits (as F2's rounds do not), only in ``ent``."""
        c0 = time.process_time()
        fb, sb = hf.bounds
        kw = dict(mode=h3.mode, setting=setting, max_jac=NARROW_JAC, fault_bounds=fb, sensor_bounds=sb,
                  constraint=hf.constraint)
        pos = next(j for j, h in enumerate(self.fits) if h is h3)
        kept = h3
        ent.update(acted=True, why=f"{h3.chi2 - hf.chi2:.1f} above its {self.primary} world (more than ln 10)"
                   + ("; it could change a narrow reading through its threshold twin"
                      if ent.get("matters_by") == "threshold twin" else ""), went_on=None,
                   ended=h3.stop, stalled=False)
        try:
            self.check_budget("narrow refits (F3)")
            cen = self._off_record(self.fit(hf.hyp, start=self.narrow_centre(hf, setting), **kw))
            ent["centre"] = self._narrow_row(cen)
            go, cur = ("centre", cen) if cen.chi2 < h3.chi2 else ("clip", h3)
            ent["went_on"], ent["ended"] = go, cur.stop
            if cur is cen:
                kept, ent["kept"] = cen, "centre, round 1"
            else:
                ent["kept"] = "clip, round 1"
            n = 1
            while (n < NARROW_ROUNDS and cur.stop == "budget" and not ent["stalled"]
                   and cur.chi2 - hf.chi2 > NARROW_FAR):
                self.check_budget("narrow refits (F3)")
                n += 1
                h2 = self._off_record(self.fit(hf.hyp, start=cur.p, J0=cur.J, **kw))
                ent["rounds"].append(self._narrow_row(h2, round=n))
                ent["stalled"] = abs(h2.chi2 - cur.chi2) < CONV_DCHI2
                if h2.chi2 < kept.chi2:
                    kept, ent["kept"] = h2, f"{go}, round {n}"
                cur = h2
                ent["ended"] = cur.stop
        finally:  # also when the CPU budget runs out (R4): the lowest narrow world so far stays on record
            n_r = len(ent["rounds"])
            done = (f"centre start and {n_r} more round{'' if n_r == 1 else 's'} of {NARROW_JAC} Jacobians"
                    if "centre" in ent else "stopped by the CPU budget before the centre start")
            kept.note = (kept.note + f"; F3: narrow refit {h3.chi2 - hf.chi2:.1f} above its {self.primary} world; "
                         f"{done} (kept: {ent['kept']})").strip("; ")
            self.fits[pos] = kept
            ent["cpu_s"] = time.process_time() - c0
        return kept

    def _off_record(self, h):
        """Take a fit that F3 may not keep out of self.fits (by identity; it stays in ``narrow_refits``)."""
        del self.fits[next(j for j in range(len(self.fits) - 1, -1, -1) if self.fits[j] is h)]
        return h

    def lhs_starts(self, hf, n):
        w = self.ctx.world[self.primary]
        h = hashlib.sha256(self.seed_bytes + hf.hyp.id.encode()).digest()
        rng = np.random.default_rng(int.from_bytes(h[:8], "little"))
        params = [q for q in w.nuisance() if not q.fixed]
        out = []
        for k in range(n):
            st = dict(hf.p)
            for q in params:
                u = (rng.permutation(n)[k] + rng.random()) / n
                st[q.name] = q.lo + u * (q.hi - q.lo) * 0.5 + 0.25 * (q.hi - q.lo)
            out.append(st)
        return out

    # ---------------------------------------------------------------------------------------------------------
    def pair_policy(self):
        tk = self.ctx.ticket
        if not tk.pairs_allowed:
            return dict(fit_pairs=False, reason="the ticket does not allow pairs")
        if tk.parsimony:
            # 'explain the data' read as passing the absolute fit check (search-resolution chi2_nu), over every world
            # with at most one fitted fault (none, the singles, the UV block's free fit beside none), counted by
            # n_fitted as the candidate filter counts them: the worlds that switch pairs off stay candidates
            worlds = [(self.none, "none")] + [(h, "none") for h in self.singles.values() if h is not None]
            if self.uv and "free" in self.uv[self.primary]:
                worlds.append((self.none, "free"))
            passed = [world_id(h, u) for h, u in worlds
                      if n_fitted(h, u) <= max_fitted(False) and self.total_nu(h, u) <= T_FIT]
            if passed:
                return dict(fit_pairs=False, passed=passed, count=PAIR_COUNT,
                            reason="parsimony sentence: none or a single passes the fit check "
                                   f"(chi2_nu <= {T_FIT}); pairs are not candidates")
            return dict(fit_pairs=True, passed=[], count=PAIR_COUNT,
                        reason="parsimony sentence: none and every single fail the fit check")
        return dict(fit_pairs=True, reason="no stated parsimony rule: every pair is a candidate (pair screen)")

    def total_nu(self, hf, uv="none"):
        n = hf.n * self.scale(hf.mode) if hf.mode == "search" else hf.n
        k = hf.k
        c = self.total(hf, uv)
        if self.uv:
            n += self.uv[self.primary][uv]["n"]
            k += self.uv[self.primary][uv]["p"]
        return c / max(n - k, 1)

    def pair_stage(self, all_pairs=False):
        """Step 5 (AVMIN.md section 9.4): the pair screen (screen_pairs), then a fit of every pair it chose."""
        self.fit_pairs(self.screen_pairs(all_pairs))

    def fit_pairs(self, chosen):
        """Fit every chosen pair (8 Jacobians) from the point that gave its screen value."""
        for d in chosen:
            self.check_budget("pair fits")
            hf = self.fit(d["hyp"], start=d["start"], max_jac=8)
            self.pairs[hf.hyp.id] = hf
            gn = "n/a" if d["pred_total"] is None else f"{d['pred_total']:.1f}"
            sc = "n/a" if d["scan"] is None else f"{d['scan']['total']:.1f}"
            self.log(f"  pair {hf.hyp.id}: pred {gn} scan {sc} screen {d['screen']:.1f} (start: {d['start_from']}) "
                     f"fit {self.total(hf):.1f} mags {fmt_mags(hf.mags)} ({hf.stop}, {hf.nsim} sims)")

    def screen_pairs(self, all_pairs=False):
        """The pair screen (PAIR_SCREEN_RULE; build 4, F1). Every pair of two fault names, each with its best single,
        gets min(its Gauss-Newton prediction, its scan) as its screen value (predict_pair, scan_pair); the threshold,
        the top K and 'screened' use it, and a chosen pair's fit starts from the point that gave it. Build 3 used the
        prediction alone, which on the fresh block's two R1 draws lay 100-200 x above the gold pair's best fit and
        screened it out (RESULTS-AVMIN-FRESH2-2026-10-10 section 4.1). Build 3's top K by prediction is kept as a route
        of its own, so every pair build 3 chose is still chosen. Returns the chosen pairs, in build 3's order (within
        the threshold by screen value, then the top K by screen value, then build 3's top K by prediction, then the
        pairs of the 4 best singles); records every pair in self.pair_screen and every pair not chosen in
        self.screened."""
        sr = getattr(self, "short_round", None)
        if sr and sr["stopped"] and sr["resumed"] is None:
            raise RuntimeError("speed-up B: the pair stage uses every single, but some stopped after the short round "
                               "and were not resumed (Search.pairs_guard)")
        c0 = time.process_time()
        singles = [h for h in self.singles.values() if h is not None]
        by_name = {}
        for h in singles:
            nm = h.hyp.faults[0].name
            if nm not in by_name or h.chi2 < by_name[nm].chi2:
                by_name[nm] = h
        names = sorted(by_name)
        preds, not_evaluated = [], []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = by_name[names[i]], by_name[names[j]]
                self.check_budget("pair predictions")
                d = self.predict_pair(a, b)
                if d is None:  # not formed: two sensor faults on one tag, or no Problem for the pair
                    continue
                better = a if a.chi2 <= b.chi2 else b
                other = b if better is a else a
                self.check_budget("pair scans")
                sc = self.scan_pair(better, other)
                d["scan"], d["better"] = sc, better
                if sc is not None and (d["pred_total"] is None or sc["total"] < d["pred_total"]):
                    d["screen"], d["start_from"], d["start"] = sc["total"], "scan", sc["start"]
                elif d["pred_total"] is not None:
                    d["screen"], d["start_from"] = d["pred_total"], "gauss-newton"
                else:  # neither the union point nor any scan point could be evaluated
                    not_evaluated.append(d["hyp"].id)
                    continue
                preds.append(d)
        best_single = min(self.total(h) for h in singles + [self.none])
        S = self.slack()
        thr = best_single + MARGIN["ln10"] + S
        order = sorted(preds, key=lambda d: d["screen"])
        why = {id(d): [] for d in order}
        chosen = []
        for d in order:
            if d["screen"] <= thr:
                why[id(d)].append("threshold")
            if all_pairs:
                why[id(d)].append("all_pairs")
            if why[id(d)]:
                chosen.append(d)
        for d in order[:K_PAIRS]:
            why[id(d)].append("top_k")
            if len(why[id(d)]) == 1:
                chosen.append(d)
        # build 3's top K, by its Gauss-Newton prediction (the same order build 3 sorted): the chosen set always holds
        # every pair build 3 chose, whose threshold and best-singles routes F1 only widens
        gn = sorted([d for d in preds if d["pred_total"] is not None], key=lambda d: d["pred_total"])
        for d in gn[:K_PAIRS]:
            why[id(d)].append("top_k_gauss_newton")
            if len(why[id(d)]) == 1:
                chosen.append(d)
        top4 = sorted(singles, key=lambda h: self.total(h))[:4]
        top_names = {h.hyp.faults[0].name for h in top4}
        for d in order:
            if set(d["names"]) <= top_names:
                why[id(d)].append("best_singles")
                if len(why[id(d)]) == 1:
                    chosen.append(d)
        uvp = []
        if self.uv and "free" in self.uv[self.primary]:
            # pairs with the UV fault: the UV block with the fault plus each hydraulic single (no new fit)
            for h in singles:
                uvp.append(dict(names=tuple(sorted((h.hyp.faults[0].name, "uv_lamp_degraded"))), single=h.hyp.id))
        self.pair_uv = uvp
        self.screened = []  # this screen's record only (decide --pairs all runs the pair stage a second time)
        for d in preds:
            if not why[id(d)]:
                self.screened.append(dict(hyp=d["hyp"].id, pred_chi2=d["pred_total"],
                                          scan_chi2=None if d["scan"] is None else d["scan"]["total"],
                                          screen_chi2=d["screen"], reason="pair screen"))
        rows = []
        for rank, d in enumerate(order, 1):
            sc = d["scan"] or {}
            rows.append(dict(hyp=d["hyp"].id, names=list(d["names"]), rank=rank, gauss_newton=d["pred_total"],
                             scan=sc.get("total"), screen=d["screen"], start=d["start_from"],
                             scan_at=d["better"].hyp.id, scan_param=sc.get("param"), scan_value=sc.get("value"),
                             scan_points=sc.get("points", 0), better_single=self.total(d["better"]),
                             chosen_by=why[id(d)], fitted=bool(why[id(d)])))
        cpu = time.process_time() - c0
        self.pair_screen = dict(rule=PAIR_SCREEN_RULE, best=best_single, S=S, threshold=thr, K=K_PAIRS,
                                scan_points=SCAN_POINTS, all_pairs=bool(all_pairs), pairs=rows,
                                not_evaluated=not_evaluated, chosen=len(chosen), screened=len(self.screened),
                                scan_evaluations=int(sum(r["scan_points"] for r in rows)), cpu_s=cpu)
        self.log(f"pair screen: {len(rows)} pairs, {len(chosen)} to fit (threshold {thr:.1f}), "
                 f"{self.pair_screen['scan_evaluations']} scan evaluations, {cpu:.0f} s")
        return chosen

    def scan_pair(self, better, other):
        """F1 (build 4): the pair of ``better``'s fault and ``other``'s, evaluated at ``better``'s optimum with the
        other fault's first natural parameter on the singles' own grid (SCAN_POINTS over its range, as Search.single
        scans it; the grid holds the no-fault value) and its other parameters at their start values. A sensor fault,
        or a fault without a parameter, is one evaluation. Each point is a world of the pair, so the lowest chi2 is an
        upper bound on the pair's best fit; where the grid's no-fault point reproduces ``better``'s world it is at
        most ``better``'s chi2. The chi2 is the observations' (the ISO 9906 2B penalty entries excluded, as HFit.chi2
        counts it), scaled to full resolution, plus the UV block's no-fault chi2. Returns dict(total, chi2 (search
        resolution), param, value, points, start: the evaluated point as a fit's start) or None when no point could be
        evaluated."""
        w = self.ctx.world[self.primary]
        hyp = Hyp(tuple(sorted(better.hyp.faults + other.hyp.faults, key=lambda f: f.name)))
        try:
            pr = Problem(w, hyp, self.ctx.ticket.vocab, "search")
        except Exception:  # noqa: BLE001
            return None
        start = dict(better.p)
        fq = [q for q in pr.params if q.group == "fault" and q.name not in better.p]
        for q in fq:
            start[q.name] = q.x0
        q = fq[0] if fq else None
        grid = [None] if q is None else [float(v) for v in np.linspace(q.lo, q.hi, SCAN_POINTS)]
        xs = []
        for v in grid:
            st = dict(start)
            if v is not None:
                st[q.name] = v
            xs.append(np.clip(np.array([st.get(n, x0) for n, x0 in zip(pr.names, pr.x0, strict=True)]), pr.lo, pr.hi))
        best = None
        for x, r in zip(xs, self._evaluate_points(pr, xs), strict=True):
            if r is None:
                continue
            npen = len(w.penalty(pr.pdict(x)))
            c = float(np.sum(r[: r.size - npen] ** 2))
            if best is None or c < best[0]:
                best = (c, x)
        if best is None:
            return None
        c, x = best
        st = dict(zip(pr.names, (float(v) for v in x), strict=True))
        for k, v in pr.fixed.items():
            st.setdefault(k, v)
        tot = c * self.scale() + (self.uv[self.primary]["none"]["chi2"] if self.uv else 0.0)
        return dict(total=tot, chi2=c, param=None if q is None else q.name,
                    value=None if q is None or q.name not in st else st[q.name], points=len(xs), start=st)

    def _evaluate_points(self, pr, xs):
        """``pr(x)`` at every point of ``xs`` (a point that cannot be evaluated gives None). On a station with
        speed-up A on, the points are solved in one stacked station solve (Problem.call_many: the same residuals,
        point by point, as one call each). If that raises (the first point failed before the residual size was
        known), the points are evaluated one by one as with the switch off; the solves already made are reused."""
        if len(xs) > 1 and pr.batch_ok:
            try:
                return pr.call_many(xs)
            except Exception:  # noqa: BLE001 - as below, point by point
                pass
        out = []
        for x in xs:
            try:
                out.append(pr(x))
            except Exception:  # noqa: BLE001 - a non-convergent solve is a bad point, as in the singles' scan
                out.append(None)
        return out

    def predict_pair(self, a, b):
        """Gauss-Newton prediction of a pair's chi2 from the union of its two single optima (one simulation). None when
        the pair is not formed (two sensor faults on one tag, or no Problem for it); pred and pred_total None when the
        union point cannot be evaluated (build 4: the pair still gets its scan, Search.screen_pairs)."""
        ctx = self.ctx
        w = ctx.world[self.primary]
        better, other = (a, b) if a.chi2 <= b.chi2 else (b, a)
        hyp = Hyp(tuple(sorted(a.hyp.faults + b.hyp.faults, key=lambda f: f.name)))
        if a.hyp.faults[0].is_sensor and b.hyp.faults[0].is_sensor and a.hyp.faults[0].host == b.hyp.faults[0].host:
            return None
        try:
            pr = Problem(w, hyp, ctx.ticket.vocab, "search")
        except Exception:  # noqa: BLE001
            return None
        start = dict(better.p)
        for k, v in other.p.items():
            if k.startswith("f:"):
                start[k] = v
        x = np.clip(np.array([start.get(n, q) for n, q in zip(pr.names, pr.x0, strict=True)]), pr.lo, pr.hi)
        try:
            r0 = pr(x)
        except Exception:  # noqa: BLE001
            return dict(hyp=hyp, names=hyp.names, pred=None, pred_total=None, union=None, start=None)
        cols = []
        for n in pr.names:
            src = other if (n.startswith("f:") and n in other.names and n not in better.names) else better
            if src.J is not None and n in src.names:
                cols.append(src.J[:, src.names.index(n)])
            else:
                cols.append(np.zeros(r0.size))
        J = np.stack(cols, axis=1) if cols else np.zeros((r0.size, 0))
        c0 = float(r0 @ r0)
        pred = c0
        if J.shape[1]:
            d = np.linalg.lstsq(J, -r0, rcond=None)[0]
            xn = np.clip(x + d, pr.lo, pr.hi)
            rr = r0 + J @ (xn - x)
            pred = min(c0, float(rr @ rr))
            start = dict(zip(pr.names, xn, strict=True))
            for k, v in pr.fixed.items():
                start.setdefault(k, v)
        tot = pred * self.scale() + (self.uv[self.primary]["none"]["chi2"] if self.uv else 0.0)
        return dict(hyp=hyp, names=hyp.names, pred=pred, pred_total=tot, union=c0, start=start)


def fmt_mags(m):
    return "{" + ", ".join(f"{k}: {v:.3g}" if isinstance(v, (int, float)) else f"{k}: {v}" for k, v in m.items()
                           if not k.startswith("_")) + "}"
