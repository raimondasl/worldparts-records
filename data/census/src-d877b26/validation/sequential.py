"""Sequential realisations (PREREGISTRATION 6.5, "Sequential realisations"; change log 2026-09-25).

Every rate of the validity rules is estimated sequentially:

* realisations are evaluated in index order, in batches of ``BATCH`` (25), up to ``N_MAX`` (200);
* a rate is *decided* as soon as its two-sided 95 % Clopper-Pearson interval lies entirely above (pass) or
  entirely below (fail) its threshold, and a decision is final; at ``N_MAX`` without a decision the point
  estimate decides (rate >= threshold passes, as the fixed-200 rule did);
* a draw is rejected as soon as any rule is decided as failed;
* tolerances (SD) and interval widths (W) use every oracle realisation evaluated, and at least ``N_TOL`` (50),
  so a rate whose pass flags need a tolerance is not evaluated before 50 realisations;
* references: R-a and R-b run first; R2 only where it applies and only when fewer than two of R-a and R-b pass
  (one of them decided failed, or at ``N_MAX`` by the point estimate); a reference that did not run is ``None``.

This module is pure logic (no model code): ``Rate`` holds one rate's pass flags, ``decide`` applies the
Clopper-Pearson rule, and ``Plan`` keeps the decisions of a draw across batches and says which estimators the
next batch needs, when R2 must start and whether the draw stops.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.stats import beta

from .spec import NAIVE_FAIL, ORACLE_PASS, REFERENCE_PASS

BATCH = 25
N_MAX = 200
N_TOL = 50  # SD and W need at least this many oracle realisations (PREREGISTRATION 6.5)
CONF = 0.95
DECISION_RATE = 0.95  # boolean (and F2 choice) decisions of the oracle, PREREGISTRATION 6.4
LABEL_RATE = 0.95  # F3: the oracle reproduces the truth label, PREREGISTRATION 6.3

PASS, FAIL, OPEN = "pass", "fail", None


def clopper_pearson(x: int, n: int, conf: float = CONF) -> tuple:
    """Two-sided Clopper-Pearson interval of a binomial proportion (x successes of n)."""
    if n <= 0:
        return 0.0, 1.0
    a = 1.0 - conf
    lo = 0.0 if x <= 0 else float(beta.ppf(a / 2.0, x, n - x + 1))
    hi = 1.0 if x >= n else float(beta.ppf(1.0 - a / 2.0, x + 1, n - x))
    return lo, hi


def decide(x: int, n: int, threshold: float, final: bool = False, conf: float = CONF):
    """PASS when the interval lies entirely above the threshold, FAIL when entirely below, else OPEN; with
    ``final`` (``N_MAX`` reached) the point estimate decides (x / n >= threshold passes)."""
    if n <= 0:
        return OPEN if not final else FAIL
    lo, hi = clopper_pearson(x, n, conf)
    if lo > threshold:
        return PASS
    if hi < threshold:
        return FAIL
    if final:
        return PASS if x / n >= threshold else FAIL
    return OPEN


@dataclass
class RateState:
    """One rate's decision: the threshold, the decision (final once made), and where it was made."""

    name: str
    threshold: float
    decision: str | None = None
    n: int = 0  # realisations the decision (or the last evaluation) used
    x: int = 0
    interval: tuple = (0.0, 1.0)

    def update(self, flags, final=False):
        """``flags``: the pass flags (True = the rate's event) of the realisations evaluated so far, or None when
        the rate cannot be evaluated yet (it needs a tolerance and fewer than N_TOL oracle realisations exist)."""
        if self.decision is not None or flags is None:
            return self.decision
        flags = [bool(f) for f in flags]
        self.n, self.x = len(flags), int(sum(flags))
        self.interval = clopper_pearson(self.x, self.n)
        self.decision = decide(self.x, self.n, self.threshold, final=final)
        return self.decision

    def summary(self):
        return dict(decision=self.decision, x=self.x, n=self.n, rate=(self.x / self.n if self.n else None),
                    ci=[round(self.interval[0], 4), round(self.interval[1], 4)], threshold=self.threshold)


@dataclass
class Plan:
    """Sequential state of one draw's validation.

    ``refs``: the applicable references in order (station: R-a, R-b, R2; filtration and train: R-a, R-b).
    ``oracle_rates``: names of the oracle's rates besides its pass rate (F3 ``label``; F1 ``deterioration``;
    F2 ``fouling`` and ``first_to_trigger``), each with threshold 0.95. ``min_n``: no decision before this many
    realisations (25 for the development and test sets; 50 for the acceptance runs, PREREGISTRATION 6.5)."""

    refs: tuple
    oracle_rates: tuple = ()
    n_max: int = N_MAX
    batch: int = BATCH
    min_n: int = BATCH
    rates: dict = field(default_factory=dict)
    started: dict = field(default_factory=dict)  # estimator -> realisation count when it started (R2 lazily)
    history: list = field(default_factory=list)

    def __post_init__(self):
        self.rates = {"oracle": RateState("oracle", ORACLE_PASS)}
        for r in self.oracle_rates:
            self.rates[r] = RateState(r, DECISION_RATE if r != "label" else LABEL_RATE)
        for r in self.refs:
            self.rates[r] = RateState(r, REFERENCE_PASS)
        self.rates["naive"] = RateState("naive_fail", NAIVE_FAIL)
        self.started = {"oracle": 0, "naive": 0}
        for r in self.refs:
            if r != "R2":
                self.started[r] = 0

    # ---------------------------------------------------------------------------------------- queries
    def running(self):
        """Estimators whose realisations the next batch needs: the oracle always (SD, W and its rates use every
        realisation evaluated), the others only while their rate is undecided."""
        out = ["oracle"]
        for r in self.refs:
            if r in self.started and self.rates[r].decision is None:
                out.append(r)
        if self.rates["naive"].decision is None:
            out.append("naive")
        return out

    def reference_rule(self):
        """(decision, detail) of 'at least two applicable references pass'."""
        dec = {r: self.rates[r].decision for r in self.refs}
        n_pass = sum(d == PASS for d in dec.values())
        n_fail = sum(d == FAIL for d in dec.values())
        need = 2
        if n_pass >= need:
            return PASS, dec
        if len(self.refs) - n_fail < need:
            return FAIL, dec
        return OPEN, dec

    def r2_needed(self):
        """R2 applies and has not started, and fewer than two of R-a and R-b pass: one of them is decided failed
        (so at most one of the two can pass)."""
        if "R2" not in self.refs or "R2" in self.started:
            return False
        return any(self.rates[r].decision == FAIL for r in ("R-a", "R-b") if r in self.rates)

    def start(self, est, n_done):
        self.started[est] = n_done

    def rules(self):
        """{rule: decision} of the rate rules."""
        out = {"oracle_pass": self.rates["oracle"].decision}
        for r in self.oracle_rates:
            out[r] = self.rates[r].decision
        out["reference_pass"] = self.reference_rule()[0]
        out["naive_fail"] = self.rates["naive"].decision
        return out

    # ---------------------------------------------------------------------------------------- update
    def update(self, n, flags, final=False):
        """Apply one batch's evaluation. ``flags``: {rate name: list of event flags over the realisations that
        estimator evaluated, or None (not evaluable yet)}; rate names are 'oracle', the oracle rates, each
        reference, and 'naive' (its *failure* flags). Returns the rule decisions."""
        if n < self.min_n and not final:
            self.history.append(dict(n=n, rules=self.rules(), note=f"no decision before {self.min_n}"))
            return self.rules()
        for name, st in self.rates.items():
            if name in flags:
                st.update(flags[name], final=final)
        self.history.append(dict(n=n, rules=self.rules(), rates={k: v.summary() for k, v in self.rates.items()}))
        return self.rules()

    def failed(self):
        return [r for r, d in self.rules().items() if d == FAIL]

    def all_passed(self):
        return all(d == PASS for d in self.rules().values())

    def summary(self):
        return dict(rates={k: v.summary() for k, v in self.rates.items()}, rules=self.rules(),
                    started=dict(self.started), history=self.history)


def batches(n_max=N_MAX, batch=BATCH):
    """Batch ends 25, 50, ..., 200."""
    return list(range(batch, n_max + 1, batch)) if n_max % batch == 0 else (
        list(range(batch, n_max, batch)) + [n_max])


def fixed_rule(flags: dict, refs, oracle_rates=()) -> dict:
    """The old fixed-sample rule on all realisations: every rate's point estimate against its threshold
    (for the synthetic comparison with the sequential rule)."""
    out = {"oracle_pass": PASS if np.mean(flags["oracle"]) >= ORACLE_PASS else FAIL}
    for r in oracle_rates:
        out[r] = PASS if np.mean(flags[r]) >= (LABEL_RATE if r == "label" else DECISION_RATE) else FAIL
    good = [r for r in refs if flags.get(r) is not None and np.mean(flags[r]) >= REFERENCE_PASS]
    out["reference_pass"] = PASS if len(good) >= 2 else FAIL
    out["naive_fail"] = PASS if np.mean(flags["naive"]) >= NAIVE_FAIL else FAIL
    return out


__all__ = ["clopper_pearson", "decide", "RateState", "Plan", "batches", "fixed_rule", "BATCH", "N_MAX", "N_TOL",
           "PASS", "FAIL", "OPEN"]
