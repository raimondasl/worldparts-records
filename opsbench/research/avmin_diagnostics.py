"""The A11 precondition diagnostics of the AV-min H3b calibration (PREDICTIONS-AVMIN-H3B-CALIBRATION.md sections
2.5 step 5, 4.1-4.9, choices K4, K5 and K9, and the owner's decisions below). DEVELOPMENT TOOL; its lines are read by
precondition_read.py.

Owner decisions of 2026-10-17 (about 22:30 EDT), as this runner follows them:
1. The hybrid rule for worlds the frozen continuation cannot move (K5a): a world stuck ('no decrease at a fresh
   Jacobian'), a continuation round that crossed into another class ('crossed'), a converged round that was not kept
   ('converged, not kept (above the lowest round)'), a threshold twin, and an expected delta chi2 refit whose result
   was not used each count as finished (nothing changed; the world's end 'unmoved'). Failures (exceptions, errors) and
   CPU caps still do not finish. And instead of counting a graded profile point as finished: where the outcome's R2b
   (rule (a)) graded a profile point below the best world (readings[<primary>].graded_world, below > 0) whose fit did
   not converge, certified_reference applies to that magnitude (a free reference fit from that point to convergence,
   decide's own reference fit; then the frozen profile search from the certified reference, and decide's rules, so R2
   grades again at the lowest world found). That replaces continued_fit for that world.
2. The diagnostics' CPU of about 8 CPU-h (5-11), each diagnostic's replay of the decide included, is approved (counted
   toward H3a amendment 1's cap of about 18 CPU-h).
3a. continued_fit's procedure as restated is approved: the frozen decide re-run with its round caps raised, in one CPU
   account of the diagnostic's cap (2,700 CPU-s; 5,400 on the rerun) that starts where the replay ends.
3b. A certified_reference whose reference converged but whose profile from it is still uncertified counts as finished
   ('done'), with a note in the line (after_certified false).

The owner's session's reading of decision 1 (2026-10-18, about 01:50 EDT; it replaces the narrower readings of the
predictions file and of the runner at 69bab8b, for the owner's dated confirmation), as this runner builds it:
R1. Every graded profile point an outcome rests on that did not converge goes to certified_reference, not
   continued_fit (graded_points, precondition_read.graded_points transcribed): an R2b's graded_world below the best
   world (as decision 1 says); a MARGIN_DEPENDENT's R2 graded point (graded_world below the best world); the band
   check's graded band world when it is a profile point at the band (not the tight best), at the second-answer band
   setting; an R2b read from its reason's graded_* fields alone; and, inside continued_fit's account, the re-decide's
   own graded points of these kinds that are new, and an ACCEPT's world R2 graded below the best world (_own_points:
   R1 applied to the re-decide's own outcome, for the owner's confirmation; departure 12).
R2. K5a applies inside certified_reference: a reference fit (from a graded point, or from a profile's lowest point)
   that stops with no decrease from where it started is unmoved: finished (done), noted. Failures (exceptions, a point
   that does not replay) and the cap still do not finish. Built (review of d76cec5) as its words read: the fit ends
   less than CONV_DCHI2 below where it started (since the owner's decision of 2026-10-18: a call that falls by less
   than CONV_DCHI2, or gives no decrease). A fit that fell further first and then stalled or stuck is STALL_RULE's
   (owner decision of 2026-10-18, below; from the review of d76cec5 until then: failed).
R3. A profile graded again at an unconverged point after a certified reference counts as done, noted (graded_after).
   Built (review of d76cec5) for a point graded at the setting of a reference this decide certified (its reference
   fit converged and the frozen profile ran from it; R2 at the primary setting, the band check at the second-answer
   band): an unmoved fit (R2) certifies nothing, and a new unconverged graded point at a setting with no certified
   reference is not R3: not finished (failed; R1 makes it certified_reference's, and a further pass is not built: for
   the owner).
R4. The rerun file's lines carry 'commit' (load_base refuses one without a git commit name, and the line's base names
   it; precondition_read.load_rerun checks it against --expect-commit, as the diagnostics lines).
R5. Departures 7-11 and the record's own budget cuts (which do not make continued_fit apply) stay as built.

Each diagnostic is a re-decide of the draw's own bundle and gold at the calibrated T_fit (decide --t-fit), with the
frozen code (agentview/ is never edited: the agentview_hash is the calibration's), in a process of its own (the 'run'
subcommand, one draw x diagnostic x attempt, started by the courtesy runner from the 'jobs' file). Its overrides are
set in that process before decide is called, restored after it, and written in its line.

Which worlds an outcome rests on, and which magnitudes certified_reference takes, are precondition_read.py's
(continued_fit_worlds, certified_reference_targets: the reader is the definition). resting_on and cr_targets transcribe
them, with the reader's role names, and tests/test_avmin_diagnostics.py checks that they agree with the reader.

* continued_fit (section 4.3, K5, K5a, K9; decision 3a). The same decide, in which the full-pass worlds the record's
  outcome rests on (resting_on: every continued fit that did not converge, every world the continuation did not
  reach, the best world, the margin's target; a skipped continuation, or a record made before (B) with none, which
  only development records are: every budget-stopped world) go on until they
  converge, stall or stop, or the cap stops them, and every stage after them is recomputed. Determinism makes the
  re-decide a continuation from the record's saved point: the search replays (decide --budget-cpu-s is the record's
  own), and the replay check below compares it with the record's. The cap (2,700 CPU-s; 5,400 on attempt 2) is one CPU
  account that starts where the replay ends, at decide.pipeline.continue_fits, and holds everything after it: the
  continuation, the expected delta chi2, the magnitude intervals and the band check (ContinuedFit, installed on
  decide.pipeline.continue_fits, which full_pass looks up at call time; every constant below is read at call time too):
  - the full pass's budget-stopped worlds go on in decide's own continuation (the frozen continue_fits, called one
    world at a time, in its own order): a world the outcome rests on with decide.pipeline.CONT_ROUNDS 6 ->
    ROUNDS_UNCAPPED, every other world with its frozen 6 rounds; each call's allowance (CONT_BUDGET_S, frozen 1,200
    CPU-s from the stage's start: the frozen allowance; the decide's budget is then extended by the CPU the stage used)
    is what is left of the account, so the frozen code stops at the account's end (ended 'allowance', the rest not
    reached); a stage the record skipped (the decide's budget spent) goes on in the account;
  - the stages after it draw on the rest of the account (search.budget is set to its end), and so does the band check:
    its allowance beyond the decide's budget, decide.band.BAND_BUDGET_S 900, is 0;
  - decide.band.BAND_ROUNDS 4 -> ROUNDS_UNCAPPED (a band refit's start) and BAND_STEPS 4 -> ROUNDS_UNCAPPED (the tight
    table's refit steps: a table that still holds a documented world after them is incomplete): the band refits go on
    (which of them is the tight best is known only after them);
  - on an outcome that rests on an expected delta chi2 entry (a MARGIN_DEPENDENT, or the band margin's open entries)
    only, fit.expected.expected_one's default rounds_max (EXP_ROUNDS_MAX 6) -> ROUNDS_UNCAPPED: expected_one goes past
    its 2 rounds only for an upper bound between power 0.10 and ln 10, so the entries that go on are the margins'
    unresolved ones (the default is bound at import, so the function's default is raised; the constant would change
    nothing).
  Not raised: the magnitude profiles' caps (fit.interval REFIT_ROUNDS, MAG_ROUNDS, REF_FITS, FAR_*): the profiles are
  recomputed from the continued worlds by the frozen profile search.
  How a world ended ('end' in the line's worlds): converged; stalled (K5: a round changed its chi2 by less than the
  LM's CONV_DCHI2 0.02); unmoved (K5a, decision 1: 'no decrease at a fresh Jacobian', 'crossed', 'converged, not kept',
  a threshold twin, an expected delta chi2 refit not used, or an expected refit that stopped on such a stop); not needed
  (the re-decide's outcome no longer rests on it); capped (the account ran out, a round cap was reached, the CPU
  budget cut a stage after the continuation: stage_cuts, or the band check's fits stopped on the CPU budget or its
  steps before its table, for its tight best, or before a band refit, for that refit); not continued (a failure: an
  exception left an entry observed, the band check's fits failed, a world the re-decide does not have). A best world or
  margin's target of the record's outcome that is neither the re-decide's best world nor its target (matched by id,
  then by hydraulic fit) is not needed: the re-decide's own worlds count. No graded profile point is among these worlds
  (R1): the record's are certified_reference's. The re-decide's own graded points (_own_points: graded_points of its
  outcome, and an ACCEPT's world R2 graded below the best world that did not converge): the record's own point
  unchanged (the same id and chi2) is certified_reference's world, listed; a new one goes to certified_reference inside
  this diagnostic's account (R1, departure 12): a second re-decide in the same process, with the same overrides and
  continuation, and certified_reference's extension on those points drawing on the account (CertifiedReference with
  ``account``), run only when every other world the line counts finished (else the points are listed, not run); its
  reference fits end as certified_reference's (R2, R3), and the points the second re-decide grades are read as
  certified_reference reads its re-decide's (_cr_points: listed after a reference certified at their setting, R3, or
  at their target's unmoved fit, R2; a new one no certified reference covers is not continued). Status,
  from the worlds the outcome rests on (resting_on, read on the record's outcome and on the re-decide's own; 'counts' in
  the line's worlds, which list every other continued world for information), the later stages and those reference
  fits: done when each finished (converged, stalled, unmoved, not needed); unresolved when one is capped; failed when
  one is not continued, or the decide gave no record or ERROR, or a replay check failed.
* certified_reference (section 4.3; decisions 1 and 3b, R1-R3). The frozen decide with one extension, on the
  magnitudes cr_targets names (R2m on an undecided interval or on a reference that is not certified, at the EN 50160
  band or at the second-answer band; and the magnitude of every unconverged graded profile point the outcome rests on,
  graded_points: an R2b's, decision 1; a MARGIN_DEPENDENT's R2, the band world graded at the second-answer band, an
  R2b read from its reason's fields, R1): after the frozen profile of that magnitude, the reference fit (decide's own:
  the world with the fault free; from the lowest point of the profile, or for a graded point from that point itself,
  the record's point of that index, checked by its chi2 where the record gives it) goes on, call after call from where
  the last one stopped, until it converges (a converged round within CONV_DCHI2 of its lowest: decide's own
  'resolved', as a certified reference needs), within the cap (900 CPU-s a magnitude; 1,800 on attempt 2): one CPU
  account from the end of the frozen profile, for the reference fit's continuation and the profile from it (the
  search's budget is its end meanwhile, and the CPU used is given back after, as decide.pipeline.continue_fits does).
  Then the frozen profile search runs again from the certified reference (fit.interval.hyd_interval on the world at
  that point), its first point is that fit, and decide's rules follow (R2, or the band check at the second-answer band,
  grades the lowest world found). No constant is changed: the frozen reference fit stops at a stall (fit.interval:
  'stalled'), which no constant lifts, and a stalled reference does not certify (row 47). STALL_RULE (owner decision
  of 2026-10-18, K5 and K5a inside certified_reference): a call of the continuation that falls by less than CONV_DCHI2,
  or gives no decrease, ends it; when the fit fell CONV_DCHI2 or more from where it started, the lowest reference it
  reached is kept, not converged ('stalled'), the frozen profile runs from it (its first point that fit, 'reference fit
  (stalled)'), and decide's rules follow; otherwise unmoved (R2). Installed on
  fit.interval.hyd_interval and profile_1d (module globals, looked up at call time) and removed after the decide.
  decide --budget-cpu-s is the record's own. Status: done when each magnitude's reference converged (or was certified
  already); a profile from the certified reference that ends on an uncertified reference again is done too (decision
  3b), noted ('after: reference not certified', after_certified false); a point graded again at an unconverged point
  after it (R2 at the primary setting, the band check at the second-answer band) is done too, noted (graded_after on
  every target, r3: R3); a reference fit that ends less than CONV_DCHI2 below the graded point or the profile's
  lowest point is unmoved, done, noted (R2: K5a inside certified_reference; the frozen profile stands); one that fell
  further and then stalled or stuck is stalled, done, noted, whether or not the profile from it certifies, and a point
  graded again after it counts as after a certified reference (STALL_RULE, owner decision of 2026-10-18); a reference
  fit still falling by CONV_DCHI2 or more a call when the cap stops it is unresolved; unresolved when the
  cap stopped it, the CPU budget (or, inside continued_fit, its account) cut the frozen profile or the profile from the
  certified reference, a band target's band check was stopped by the CPU budget before its profile, or the CPU budget
  cut a later stage of the re-decide that the record's did not cut (_new_cuts; the record's own cuts, repeated, are
  listed: R5); failed when the frozen profile has no interval for another reason than the budget or (from the lowest
  point) made no reference fit to continue, when it raised, when the profile from the certified (or stalled)
  reference has no interval for another reason than the budget, when a graded point names no magnitude or is not the
  record's in the re-decide, when the re-decide's own outcome rests on a new unconverged graded point (_own_points: an
  ACCEPT's world R2 graded among them, departure 12) at a setting where no reference was certified (_cr_points: R1
  makes it certified_reference's, and no further pass is built), or as for continued_fit. The re-decide's own graded
  points are listed: graded again after a reference certified (or stalled: STALL_RULE) at their setting (R3), or at
  their target (its end counts; unmoved: the frozen profile stands).
* pairs_all (section 4.3, K4). decide --pairs all --t-fit <T_fit> --budget-cpu-s 2,700 (5,400), every other option the
  calibration's (its results.jsonl 'command'), through avmin_harness.run_avmin. Status: done when the decide ended in a
  decision other than ERROR or R4 and its budget cut no later stage; unresolved on R4 (its budget, the cap, ran out) or
  when the budget cut a later stage (stage_cuts); failed on ERROR, R0, OUT_OF_SCOPE or no record.

Departures from section 4.3's wording, for the dated note before the run (agentview/ is unchanged, so the
agentview_hash is the frozen one; the line's 'overrides' field is the authority over the rule text inside the
re-decide's record, whose strings, 'at most 6 rounds' and the like, are bound at import and keep the frozen values):
1. continued_fit does not run with every frozen constant: in its own process it raises CONT_ROUNDS (the worlds the
   outcome rests on only), BAND_ROUNDS, BAND_STEPS and, on an outcome that rests on an expected delta chi2 entry,
   expected_one's rounds_max, and replaces the allowances CONT_BUDGET_S and BAND_BUDGET_S by the cap's account; 'to
   convergence' needs the caps lifted (decision 3a).
2. certified_reference extends fit.interval.hyd_interval and profile_1d in its process: no constant lifts the frozen
   reference fit's stop at a stall.
3. The ends K5a names finish (decision 1; before it, a 'no decrease at a fresh Jacobian' stop counted as a stall), and
   so does a reference fit of certified_reference that ended less than CONV_DCHI2 below where it started (R2; before
   it, failed). At d76cec5 a fit that had fallen over earlier calls and then stuck was unmoved too; from the review of
   d76cec5 it was failed, as at ca5d785. Since the owner's decision of 2026-10-18 (STALL_RULE) such a fit, and one that
   stalls (a call falling by less than CONV_DCHI2), keeps its lowest reference, the frozen profile runs from it, and
   the line finishes, noted.
4. pairs_all: an R0 or OUT_OF_SCOPE decide is failed, not done, and a decide whose budget cut a later stage is
   unresolved (it reruns with the budget doubled): either would otherwise pass a change for a screen miss.
5. Each cap is one CPU account from the end of the replay; the replay of the search before it (300-1,300 CPU-s a decide
   on A6) is outside the cap and is in section 4.9's estimates: about 8 CPU-h when decision 2 approved it, about 9
   under the hybrid, and about 10.8 under R1-R2 (continued_fit's second re-decides and certified_reference's own
   replays included), both above the approved 8, for the owner's confirmation.
6. continued_fit's status reads the re-decide's own outcome's worlds too, and the later stages' budget cuts.
7. A continuation the record skipped (the decide's budget spent when it began) goes on in the account.
8. A certified_reference target at the EN 50160 band that the re-decide did not profile is failed (the replay did not
   reach it), not 'not needed'; one at the second-answer band is 'not needed' when the re-decide's band check no
   longer rests on it (it did not run, is 'not needed' or 'slip-dependent', or rests on another tight best), capped when
   the CPU budget stopped its fits, else failed (review of d76cec5: at d76cec5 every such target was 'not needed', and
   in continued_fit's second re-decide every one failed).
9. Section 4.3 (i) names the best world and the margin's target for the continuation with no round cap, every other
   world with its 6 rounds. Here every full-pass world the outcome rests on goes on with no round cap (resting_on's
   FULL_PASS_ROLES: also every continued fit that did not converge and every world the continuation did not reach,
   which the reader's continued_fit_worlds counts), and on a record whose continuation was skipped or that has none
   (made before (B): development records only) every budget-stopped world does. With the frozen 6 rounds such a world
   ends 'rounds' again on both attempts, so its outcome could not be cleared.
10. Section 4.3 (iii) raises expected_one's rounds on a MARGIN_DEPENDENT outcome. Here also on a REJECT or
   BAND_DEPENDENT whose band margin has an open entry (an upper-bound competitor or an unresolved entry, which the
   reader counts): with the frozen 6 rounds such an entry is 'not continued' on both attempts.
11. Whether expected_one's rounds are raised is fixed from the record's outcome before the decide (as every override
   is). An entry the re-decide's own outcome rests on, at the frozen cap of 6 rounds where they were not raised (a
   REJECT whose re-decide is a MARGIN_DEPENDENT), is 'not continued' (failed) on both attempts: such an outcome is not
   cleared, and it cannot trace, although its decision changed. The other rule, raising them on every continued_fit
   (they change only upper bounds between power 0.10 and ln 10, the margins' open entries, but also on outcomes that do
   not rest on them, where R3 can then fire), is for the owner.
12. The re-decide's own graded profile points (_own_points: graded_points of its outcome, an R2b's, a MARGIN_DEPENDENT's
   R2, the band world graded, an R2b read from its reason; and an ACCEPT's, below) that did not converge and are new
   (not the record's own point unchanged, the same id and chi2, which is certified_reference's world and listed) go to
   certified_reference inside continued_fit's account (R1; at 69bab8b such an R2b point counted and did not finish): a
   second re-decide in the same process (_redecide_points, run_diagnostic), with the same overrides and continuation and
   certified_reference's extension on those points (from each point, found by its index and checked by its chi2 against
   the first re-decide's), drawing on the account of its own continuation (the cap, from the end of its replay). It runs
   only when the first re-decide replayed and every other world the line counts finished; otherwise the points are
   listed, not run, and the line's status is its other worlds'. Its replay is outside the cap, as the first one's
   (departure 5), and it is checked against the record and against the first re-decide. A point it did not profile is
   failed (the second re-decide did not replay the first) at the EN 50160 band, and at the second-answer band as
   departure 8 reads it (not needed when its band check no longer rests on it). The line's outcome and record are the
   second re-decide's (the first's is 'first_record'); the points it grades are read as certified_reference reads its
   re-decide's (_cr_points): listed after a reference certified at their setting (R3) or at their target's unmoved fit
   (R2), and failed when no certified reference covers them (a new point at another setting: a third pass is not built).
   The R2b of the re-decide is named in R1; the same rule for its other graded points is this runner's reading, since
   resting_on no longer holds them. An ACCEPT (censored or not) whose primary reading's world R2 graded (graded_world,
   rule (a)) lies below the best world and did not converge is one of them too, a G_R2 point (review of 60315e8: the
   owner's session's reading under R1, applied to the re-decide's own outcome, for the owner's confirmation).
   graded_points stays the reader's (it defines the points a record's outcome rests on, and an ACCEPT is not a read
   outcome); but the same new point under the re-decide's R2b or MARGIN_DEPENDENT goes to certified_reference, and an
   ACCEPT taken at face value would trace at once on a point whose chi2 is only an upper bound (the k13075 smoke's
   pattern: an ACCEPT graded at worn_pump's point 3, 12.99 below its best world, not converged). It is read on the
   re-decides' own outcomes only (_redecide_points, and _cr_points: in continued_fit's second re-decide and in
   certified_reference's re-decide alike). An R2m of the re-decide on an undecided or uncertified interval is not read
   for certified_reference (no cr_targets of the re-decide's outcome): for the owner.
13. A calibration run refuses uncommitted changes in agentview/, in the runner's files and in opsim/ (which the decide
   imports and agentview_hash does not cover); attempt 2 runs only at attempt 1's commit and T_fit.
14. certified_reference's status (review of d76cec5) reads the re-decide's own unconverged graded points (_cr_points:
   one no certified reference covers is failed) and the later stages the re-decide's CPU budget cut where the record's
   did not (capped). The record's own cuts, repeated, are listed, not counted: the re-decide runs at the record's own
   budget, so they repeat on both attempts (the cap doubled is the reference fits', not the decide's), and counting
   them, as continued_fit counts every cut (its later stages draw on its account), would change list D's status rules
   for every record with a budget cut (R5).
Not cleared by construction (stated at 69bab8b, not a departure; gone with R1): a graded profile point that is not a
reference fit and did not converge lies below its world's chi2, so inside the profile's threshold, and its refit ends
'inside' (agentview/fit/interval.py); the frozen profile does not refit it, so continued_fit could not finish one. Since
the owner's session's reading of decision 1 (2026-10-18) every such point is certified_reference's (R1), and
continued_fit reads none.

The line (section 4.5; precondition_read.py reads id, diagnostic, attempt, status, outcome, t_fit, version,
agentview_hash, and optionally worlds and note): 'outcome' {decision, reasons} is the re-decide's at the calibrated
T_fit (the decide runs at it; a record at another T_fit is regraded with avmin_regrade.regrade_record). 'version' and
'agentview_hash' are the re-decide's decision.json's ('version' is agentview's __version__, '0.1.0', which names no
commit). 'commit' is the checkout's git commit (git rev-parse --short HEAD), which precondition_read.py --expect-commit
checks, with the line's agentview_hash against its record's; a run without one is refused. Also: overrides, record (the
re-decide's decision.json: continued_fit's second re-decide when one ran, departure 12, with first_record the first's),
base (the record read, its absolute path, and its outcome at the T_fit, which precondition_read.py checks against the
draw it reads: check_base; for a redecided draw, rerun_commit, its rerun line's 'commit', R4), replay, cap_cpu_s,
cpu_s (what it counts is cpu_of: the runner process's CPU, the in-process re-decides included; for pairs_all, whose
decide avmin_harness.run_avmin runs in a subprocess the runner's clock does not see, that plus the decide's own
decide_cpu_s, the record's cost.cpu_s; runner_cpu_s is the runner's alone), development.

Draws: the calibration's (ids cal/k<k>, k 13500-13999, avmin_harness.check_k) and, with --dev only, the fresh block's
A6 records (ids new/k<k>, k 13062-13121), labelled development (the name must start with 'dev-'). Any other k is
refused before anything is read. A glob of run folders is for --dev only; it is refused when it matches a calibration
run folder (walk.json), a folder with a row outside the A6 ids, or the draw in more than one folder. The bundle is the
one the calibration rendered (bundles/avmin-cal/k<k>/r1; with --dev bundles/calib/k<k>/r1), checked against the
record's bundle_sha256; the gold is the record's own (decision.json 'gold'), checked against the results row's. The
reading for 'jobs' is precondition_read.py --json output at the same T_fit (a hand list of rows: --dev only). Outputs
only under D:/worldparts-data/avmin/: diagnostics/<name>/ (diagnostics.jsonl, one folder per line) and
jobs/<name>.json (--jobs-file: inside D:/worldparts-data/avmin/ too).

The checkout's root must be on PYTHONPATH (agentview, generators and opsim are not installed in the venvs; the jobs
carry it in their env):

    PYTHONPATH=<checkout> $PY -B -P research/avmin_diagnostics.py jobs --name <name> \
        --reading <precondition_read --json output> --cal D:/worldparts-data/avmin/runs/<calibration run> \
        --t-fit <T_fit> [--rerun-outcomes <rerun.jsonl>]
    PYTHONPATH=<checkout> $PY -B -P research/avmin_diagnostics.py run --name <name> --runs <run folder> \
        --id cal/k<k> --diagnostic continued_fit --attempt 1 --t-fit <T_fit> [--rerun-outcomes <rerun.jsonl>]
    PYTHONPATH=<checkout> $PY -P research/courtesy_run.py D:/worldparts-data/avmin/jobs/<name>.json <out folder> \
        --workers <n> --active-workers 1
    ... jobs --dev --name dev-<name> --dev-runs "D:/worldparts-data/avmin/runs/h3b-a6-fresh-20261017-k1306?"
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import contextlib  # noqa: E402
import dataclasses  # noqa: E402
import glob  # noqa: E402
import importlib  # noqa: E402
import inspect  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avmin_harness as H  # noqa: E402

DIAGNOSTICS = ("continued_fit", "certified_reference", "pairs_all")
STATUSES = ("done", "unresolved", "failed")
READ = ("REJECT", "BAND_DEPENDENT", "MARGIN_DEPENDENT")  # the outcomes the precondition reads (section 4.1)
OUTCOMES = ("ACCEPT", "REJECT", "MARGIN_DEPENDENT", "BAND_DEPENDENT")
# the caps of section 4.3 (K9), attempt 1; attempt 2 is the one rerun with the cap doubled (section 4.4)
CAP_S = dict(continued_fit=2700.0, certified_reference=900.0, pairs_all=2700.0)
CAP_WHAT = dict(continued_fit="CPU-s from the end of the replayed search: one account for the continuation and every "
                              "stage after it (the expected delta chi2, the magnitude intervals, the band check)",
                certified_reference="CPU-s a magnitude from the end of its frozen profile: one account for the "
                                    "reference fit's continuation and the profile from it",
                pairs_all="decide --budget-cpu-s")
# The roles of the worlds an outcome rests on (resting_on): precondition_read.continued_fit_worlds's, with its names.
# No graded profile point is among them since the owner's session's reading of decision 1 (2026-10-18, R1)
R_CONTINUED = "a continued fit"  # a continued_fits entry whose kept fit did not converge (id: its hydraulic fit)
R_NOT_REACHED = "a world the continued fits did not reach"
R_SKIPPED = "the continued fits (skipped)"  # every budget-stopped full-pass world (id None: the record lists none)
R_BEST = "the best world"
R_TIGHT = "the band check's tight best"
R_BAND_REFIT = "a band refit"
R_BAND_FITS = "the band check's fits"  # id "band check"
R_BAND_COMP = "the band margin's competitor"
R_BAND_UNRES = "an unresolved expected delta chi2 at the band"
R_TARGET = "the margin's target"
R_COMP = "the margin's competitor"
R_TWIN = "the margin's competitor (a threshold twin)"
R_UNRES = "an unresolved expected delta chi2"
ROLES = (R_CONTINUED, R_NOT_REACHED, R_SKIPPED, R_BEST, R_TIGHT, R_BAND_REFIT, R_BAND_FITS, R_BAND_COMP,
         R_BAND_UNRES, R_TARGET, R_COMP, R_TWIN, R_UNRES)
# The kinds of the graded profile points an outcome rests on (graded_points): precondition_read.graded_points's, with
# its names; each is certified_reference's (owner decision 1 of 2026-10-17; R1)
G_R2B = "the world R2b graded"  # readings[<primary>].graded_world below the best world, under an R2b
G_R2B_REASON = "the world R2b graded (from its reason)"  # the R2b reason's graded_* fields, no graded_world showing it
G_R2 = "the world R2 graded"  # a MARGIN_DEPENDENT's: R2 passed at a profile point below the best world
G_BAND = "the band world graded"  # band_check.graded: a profile point at the band, not the tight best
GRADED_KINDS = (G_R2B, G_R2B_REASON, G_R2, G_BAND)
R1_READING = "the owner's session's reading of decision 1, 2026-10-18"
STALL_RULE = ("owner decision of 2026-10-18 (K5 and K5a inside certified_reference): a reference fit that falls from "
              "where it started and then stalls (a call that falls by less than CONV_DCHI2) or sticks (no decrease) "
              "keeps the lowest reference it reached; the frozen profile runs from it and the decide regrades: "
              "finished, noted")
# continued_fit: a graded profile point of the re-decide's own outcome (_redecide_points): the record's own point
# unchanged is certified_reference's world (listed); a new one goes to certified_reference inside the account (R1,
# departure 12)
R_REDECIDE_POINT = "a profile point the re-decide graded"
# the worlds the full pass's continuation continues (ContinuedFit's named worlds, with CONT_ROUNDS raised)
FULL_PASS_ROLES = (R_CONTINUED, R_NOT_REACHED, R_BEST, R_TARGET)
EXPECTED_ROLES = (R_COMP, R_UNRES, R_BAND_COMP, R_BAND_UNRES)  # expected delta chi2 entries: expected_one's rounds
ROUNDS_UNCAPPED = 10_000  # high enough that a convergence, a stall, another stop or the CPU cap ends every fit first
NO_DECREASE = "no decrease at a fresh Jacobian"  # the LM's stop that a fresh round from the same point repeats
UNMOVED = "unmoved"  # K5a (owner decision 1 of 2026-10-17): an end the frozen procedure repeats, nothing changed
FINISHED = ("converged", "stalled", UNMOVED, "not needed")  # the ends that finish (K5, K5a)
K5A = "K5a, owner decision 1 of 2026-10-17: finished, nothing changed"
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")
DEV_K = (13062, 13121)  # the fresh block's A6 records: development only
DEV_PREFIX = "dev-"
LINES = "diagnostics.jsonl"
SET_BY_DIAGNOSTIC = ("--t-fit", "--pairs", "--budget-cpu-s", "--gold", "--scope", "--out")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")
ID_RE = re.compile(r"^(cal|new)/k(\d+)$")
UV_SUFFIX = re.compile(r"\+?uv_lamp_degraded\[(free|present|sub)\]$")


class Refused(Exception):
    """A request the tool refuses before it decides anything (no line is written)."""


# ------------------------------------------------------------------------------------------- draws, names, caps


def check_id(item_id, dev=False):
    """The k of a draw id, refused outside the allowed blocks: the calibration's ids cal/k<k> (k 13500-13999, never
    with --dev; avmin_harness.check_k), and with --dev only the fresh block's A6 ids new/k<k> (k 13062-13121)."""
    m = ID_RE.match(str(item_id))
    if not m:
        raise Refused(f"{item_id!r} is not a draw id cal/k<k> or new/k<k>")
    src, k = m.group(1), int(m.group(2))
    if k < 10000:
        raise Refused(f"census k {k} < 10000 is never used")
    if dev:
        if src != "new" or not DEV_K[0] <= k <= DEV_K[1]:
            raise Refused(f"--dev reads the fresh block's A6 records only (new/k{DEV_K[0]}-k{DEV_K[1]}), not {item_id}")
        return k
    if src != "cal":
        raise Refused(f"{item_id}: not a calibration draw (development records need --dev)")
    try:
        return H.check_k(k, calibration=True)
    except H.SeedRefused as e:
        raise Refused(str(e)) from e


def check_name(name, dev=False):
    if not NAME_RE.match(str(name)):
        raise Refused(f"name {name!r}: letters, digits, '.', '_' and '-'")
    if dev and not str(name).startswith(DEV_PREFIX):
        raise Refused(f"name {name!r}: a development run's name starts with {DEV_PREFIX!r}")
    if not dev and str(name).startswith(DEV_PREFIX):
        raise Refused(f"name {name!r}: {DEV_PREFIX!r} names development runs only (--dev)")
    return name


def cap_s(diagnostic, attempt):
    """The cap of a diagnostic's attempt (K9): attempt 1 the cap of section 4.3, attempt 2 the one rerun, doubled."""
    if diagnostic not in DIAGNOSTICS:
        raise Refused(f"diagnostic {diagnostic!r}: one of {DIAGNOSTICS}")
    if int(attempt) not in (1, 2):
        raise Refused(f"attempt {attempt!r}: 1, or 2 for the one rerun with the cap doubled")
    return CAP_S[diagnostic] * (2.0 if int(attempt) == 2 else 1.0)


def under_data(path):
    """``path`` (absolute, '/') when it is the data root D:/worldparts-data/avmin or inside it, else Refused
    (avmin_harness.check_out tests the prefix without a separator, so D:/worldparts-data/avmin-old would pass it)."""
    p = os.path.abspath(path).replace("\\", "/")
    root = os.path.abspath(H.DATA).replace("\\", "/").rstrip("/")
    if not (p.lower() == root.lower() or p.lower().startswith(root.lower() + "/")):
        raise Refused(f"the diagnostics write only inside {root}/: {p}")
    return H.check_out(p)


def out_root(name):
    return under_data(os.path.join(H.DATA, "diagnostics", name))


def line_folder(name, item_id, diagnostic, attempt):
    return under_data(os.path.join(out_root(name), f"{item_id.replace('/', '__')}__{diagnostic}__a{int(attempt)}"))


def bundle_dir(k, dev=False):
    """The r1 the calibration rendered for k (avmin_calibrate: bundles/avmin-cal/k<k>; the fresh block's A6 draws:
    bundles/calib/k<k>)."""
    return os.path.join(H.DATA, "bundles", "calib" if dev else H.CAL_FOLDER, f"k{int(k)}", "r1")


# ------------------------------------------------------------------------------------------------ small readers


def _jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def _json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _rules(reasons):
    return [r.get("rule") if isinstance(r, dict) else r for r in reasons or []]


def _num(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _close(a, b, rel=1e-9):
    fa, fb = _num(a), _num(b)
    if fa is None or fb is None:
        return a == b
    if math.isnan(fa) or math.isnan(fb):
        return math.isnan(fa) and math.isnan(fb)
    return abs(fa - fb) <= rel * max(1.0, abs(fa), abs(fb))


def hyd_id(world_id):
    """A world's hydraulic fit id (fit.search.world_id without the UV fault)."""
    s = UV_SUFFIX.sub("", str(world_id))
    return s or "none"


def _primary(rec):
    return ((rec.get("readings") or {}).get((rec.get("primary") or {}).get("reading") or "documented/ticket")) or {}


def record_t_fit(rec):
    import avmin_regrade as RG

    return RG.record_t_fit(rec)


def outcome_at(rec, t_fit):
    """(decision, reasons, how) of a record at T_fit: its own when it applied that T_fit, else avmin_regrade's
    regrade_record at it (the regrade tool's own rules on the record; NEEDS_RERUN when a band check it needs is not in
    the record); a record that is not regradable keeps its own."""
    if record_t_fit(rec) == float(t_fit):
        return rec.get("decision"), list(rec.get("reasons") or []), "the record's own (decided at this T_fit)"
    import avmin_regrade as RG

    rg = RG.regrade_record(rec, rec.get("gold") or {}, float(t_fit))
    if rg is None:
        return rec.get("decision"), list(rec.get("reasons") or []), "the record's own (not regradable)"
    return rg["decision"], list(rg["reasons"]), f"avmin_regrade.regrade_record at T_fit {t_fit}"


# ------------------------------------------------------------------------------------------------ the overrides


class Override:
    """One in-process override: a module constant, or (``param``) a function's default argument."""

    def __init__(self, module, name, value, why, param=None):
        self.module, self.name, self.value, self.why, self.param = module, name, value, why, param

    def label(self):
        return f"{self.module}.{self.name}" + (f"({self.param}=)" if self.param else "")

    def _target(self):
        return importlib.import_module(self.module)

    def get(self):
        obj = getattr(self._target(), self.name)
        if self.param is None:
            return obj
        return inspect.signature(obj).parameters[self.param].default

    def set(self, value):
        mod = self._target()
        if self.param is None:
            if not hasattr(mod, self.name):
                raise AttributeError(f"{self.label()}: no such constant")
            setattr(mod, self.name, value)
            return
        fn = getattr(mod, self.name)
        names = [p.name for p in inspect.signature(fn).parameters.values()
                 if p.default is not inspect.Parameter.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
        if self.param in names:
            d = list(fn.__defaults__)
            d[names.index(self.param)] = value
            fn.__defaults__ = tuple(d)
        else:
            kw = dict(fn.__kwdefaults__ or {})
            if self.param not in kw:
                raise AttributeError(f"{self.label()}: no such default")
            kw[self.param] = value
            fn.__kwdefaults__ = kw


@contextlib.contextmanager
def overridden(overrides):
    """Set each override, yield the record [{name, frozen, diagnostic, why}], and restore every one (also on an
    exception), last set first."""
    done, rec = [], []
    try:
        for o in overrides:
            old = o.get()
            o.set(o.value)
            done.append((o, old))
            rec.append(dict(name=o.label(), frozen=old, diagnostic=o.value, why=o.why))
        yield rec
    finally:
        for o, old in reversed(done):
            o.set(old)


def continued_fit_overrides(margin_dependent=False):
    """continued_fit's constant overrides (module docstring): the band refits' caps, and (``margin_dependent``: an
    outcome that rests on an expected delta chi2 entry, a MARGIN_DEPENDENT or the band margin's open entries)
    expected_one's rounds. The continuation's rounds and the allowances are ContinuedFit's (the cap's account)."""
    B, E = "agentview.decide.band", "agentview.fit.expected"
    out = [
        Override(B, "BAND_ROUNDS", ROUNDS_UNCAPPED, "a band refit's start stops after 4 rounds: here it goes on until "
                 "it converges, stalls, stops for another reason or the cap's account runs out"),
        Override(B, "BAND_STEPS", ROUNDS_UNCAPPED, "the tight table's refit steps: a table that still holds a "
                 "documented world after 4 is incomplete (the band check's fits stopped)"),
    ]
    if margin_dependent:
        out.append(Override(E, "expected_one", ROUNDS_UNCAPPED, "the margins' unresolved entries (an upper bound "
                            "between power 0.10 and ln 10: the only entries expected_one takes past its 2 rounds) go "
                            "on past EXP_ROUNDS_MAX (6) rounds; the default is bound at import, so the function's "
                            "default is raised", param="rounds_max"))
    return out


class ContinuedFit:
    """continued_fit's continuation and its CPU account (module docstring; owner decision 3a of 2026-10-17), installed
    on decide.pipeline.continue_fits (full_pass looks it up at call time). ``named``: the ids of the full-pass worlds
    the outcome rests on (resting_on's FULL_PASS_ROLES: they go on with CONT_ROUNDS raised; every other world keeps its
    frozen rounds); ``all_named``: every budget-stopped world is named (the record's continuation was skipped).
    ``cap``: the account, in CPU-s from the end of the replay (the search's clock when the continuation starts).
    ``pipeline`` / ``band``: the modules (stand-ins in the tests). ``account``: the account's record, None until the
    continuation ran."""

    def __init__(self, named, cap, pipeline=None, band=None, all_named=False):
        self.named = {hyd_id(x) for x in named if x is not None}
        self.all_named = bool(all_named)
        self.cap = float(cap)
        self.pipeline, self.band = pipeline, band
        self.account = None
        self._orig = self._frozen = None

    @contextlib.contextmanager
    def installed(self):
        P = self.pipeline or importlib.import_module("agentview.decide.pipeline")
        B = self.band or importlib.import_module("agentview.decide.band")
        self.pipeline, self.band = P, B
        self._orig = P.continue_fits
        self._frozen = dict(CONT_ROUNDS=P.CONT_ROUNDS, CONT_BUDGET_S=P.CONT_BUDGET_S, BAND_BUDGET_S=B.BAND_BUDGET_S)
        P.continue_fits = self.continue_fits
        try:
            yield self
        finally:
            P.continue_fits = self._orig
            P.CONT_ROUNDS, P.CONT_BUDGET_S = self._frozen["CONT_ROUNDS"], self._frozen["CONT_BUDGET_S"]
            B.BAND_BUDGET_S = self._frozen["BAND_BUDGET_S"]

    def overrides(self):
        """The line's record of what this extension changes (as overridden() records the constants)."""
        f = self._frozen or {}
        return [
            dict(name="agentview.decide.pipeline.continue_fits (installed in-process)", frozen="the frozen function",
                 diagnostic="the frozen function, one world at a time, within the cap's account",
                 why="the worlds the outcome rests on go on, the others keep their frozen rounds, and the allowances "
                     "are one account of the cap from the end of the replay (owner decision 3a of 2026-10-17); a "
                     "continuation the record skipped goes on in the account", named=sorted(self.named),
                 all_named=self.all_named),
            dict(name="agentview.decide.pipeline.CONT_ROUNDS", frozen=f.get("CONT_ROUNDS"),
                 diagnostic=dict(named=ROUNDS_UNCAPPED, others=f.get("CONT_ROUNDS")),
                 why="the decide's continuation stops a world after 6 rounds: a world the outcome rests on goes on "
                     "until it converges, stalls, stops for another reason or the account runs out"),
            dict(name="agentview.decide.pipeline.CONT_BUDGET_S", frozen=f.get("CONT_BUDGET_S"),
                 diagnostic="what is left of the account at each world's call",
                 why="the continuation's allowance, 1,200 CPU-s from the stage's start (the frozen allowance; the "
                     "decide's budget is then extended by the CPU the stage used): here the cap's account"),
            dict(name="agentview.decide.band.BAND_BUDGET_S", frozen=f.get("BAND_BUDGET_S"), diagnostic=0.0,
                 why="the band check's allowance beyond the decide's budget: the band check draws on the account"),
            dict(name="search.budget during and after the continuation",
                 frozen="the decide's budget (the stage is skipped when it is spent), then plus the continuation's CPU",
                 diagnostic="the account's end", why="the continuation and the stages after it draw on the account"),
        ]

    def continue_fits(self, search, worlds, setting, prior=None):
        P, B = self.pipeline, self.band
        rounds0 = self._frozen["CONT_ROUNDS"]
        c_start = float(search.cpu())
        end = c_start + self.cap
        acct = dict(cap_cpu_s=self.cap, start_cpu_s=c_start, end_cpu_s=end, decide_budget_cpu_s=search.budget,
                    named=sorted(self.named), all_named=self.all_named, calls=[])
        self.account = acct
        out, merged, stop_all, not_reached, ran_out = [], None, False, [], False
        try:
            for h in worlds:
                if h.converged or h.stop != "budget":  # as the frozen function: kept as the full pass left it
                    out.append(h)
                    continue
                if not stop_all and float(search.cpu()) >= end:
                    # the account ran out between two worlds (the frozen function lets a round overrun its allowance)
                    stop_all = ran_out = True
                if stop_all:  # the account ran out: the rest stay as the full pass left them (frozen)
                    not_reached.append(h.id)
                    out.append(h)
                    continue
                named = self.all_named or h.id in self.named
                P.CONT_ROUNDS = ROUNDS_UNCAPPED if named else rounds0
                # the frozen function skips a spent decide budget: here the continuation draws on the account (owner
                # decision 3a: one account from the end of the replay), so a stage the record skipped goes on
                search.budget = end
                P.CONT_BUDGET_S = max(0.0, end - search.cpu())  # its allowance runs from its own start (8359d83)
                acct["calls"].append(dict(id=h.id, named=named, rounds_max=P.CONT_ROUNDS,
                                          allowance_cpu_s=P.CONT_BUDGET_S))
                o, r = self._orig(search, [h], setting, prior=prior)
                for e in r.get("worlds") or []:
                    e.update(named=named, rounds_max=P.CONT_ROUNDS)
                merged = self._merge(merged, r)
                out.extend(o)
                if r.get("allowance_ran_out"):
                    stop_all = True
            if merged is None:  # no world continued: the frozen function's record of an empty stage
                P.CONT_ROUNDS, P.CONT_BUDGET_S = rounds0, max(0.0, end - search.cpu())
                search.budget = end
                _, merged = self._orig(search, [], setting)
                merged = self._merge(None, merged)
        finally:
            P.CONT_ROUNDS, P.CONT_BUDGET_S = rounds0, self._frozen["CONT_BUDGET_S"]
            acct["continuation_cpu_s"] = float(search.cpu()) - c_start
            search.budget = end  # the stages after the continuation draw on what is left of the account
            B.BAND_BUDGET_S = 0.0  # and so does the band check: no allowance beyond the account
        merged["not_reached"] += not_reached
        if ran_out:
            merged["allowance_ran_out"] = True
        merged.update(rounds_max=rounds0, rounds_max_named=ROUNDS_UNCAPPED, named=sorted(self.named),
                      all_named=self.all_named,
                      allowance_cpu_s=acct["calls"][0]["allowance_cpu_s"] if acct["calls"] else None,
                      account=dict(acct, calls=list(acct["calls"])))
        return out, merged

    @staticmethod
    def _merge(merged, r):
        if merged is None:
            return dict(r, worlds=list(r.get("worlds") or []), not_reached=list(r.get("not_reached") or []))
        merged["worlds"] += list(r.get("worlds") or [])
        merged["not_reached"] += list(r.get("not_reached") or [])
        merged["allowance_ran_out"] = bool(merged.get("allowance_ran_out") or r.get("allowance_ran_out"))
        merged["cpu_s"] = float(merged.get("cpu_s") or 0.0) + float(r.get("cpu_s") or 0.0)
        return merged


# ------------------------------------------------------------------------------- certified_reference's extension


def _iv_summary(e):
    return {k: (e or {}).get(k) for k in ("kind", "W", "W_inner", "W_outer", "determinable", "ref_certified",
                                          "ref_at", "ref_chi2", "rounds", "budget", "error")}


class CertifiedReference:
    """certified_reference's extension of fit.interval (module docstring), on the magnitudes ``targets`` names: a set
    of (world id, setting, magnitude name). ``starts``: {target: dict(point, chi2, id, at, kind)} for a graded profile
    point (owner decision 1 of 2026-10-17 and R1: the reference fit starts from that point, the record's point of that
    index in the re-decide's profile, checked by its chi2 when given); every other target starts from the lowest point
    of its profile. ``account``: inside continued_fit (R1, departure 12), the ContinuedFit whose account the reference
    fits and the profiles from them draw on (its end; no CPU given back, and ``cap`` is not used); None: an account of
    ``cap`` CPU-s of its own from the end of the frozen profile. ``module``: the interval module (a stand-in in the
    tests). ``results``: one record per target profiled."""

    def __init__(self, targets, cap, module=None, starts=None, account=None):
        self.targets = {tuple(t) for t in targets}
        self.starts = {tuple(k): dict(v) for k, v in (starts or {}).items()}
        self.cap = None if cap is None else float(cap)
        self.shared = account
        self.module = module
        self.results = []
        self._capture = None
        self._orig = None

    @contextlib.contextmanager
    def installed(self):
        mod = self.module or importlib.import_module("agentview.fit.interval")
        self._orig = (mod.hyd_interval, mod.profile_1d)
        mod.hyd_interval, mod.profile_1d = self.hyd_interval, self.profile_1d
        try:
            yield self
        finally:
            mod.hyd_interval, mod.profile_1d = self._orig

    def profile_1d(self, solve, g0, chi0, state0, box, *a, **kw):
        """The frozen profile_1d; while a target is profiled, it records every point it sees and its reference fit, in
        the order of the profile's points (seen[i] is points[i])."""
        cap = self._capture
        if cap is None:
            return self._orig[1](solve, g0, chi0, state0, box, *a, **kw)
        cap["seen"] = [dict(chi2=float(chi0), state=state0, extra=dict(at="best", mag=kw.get("mag0")))]

        def solve2(c, st, thr=None, prev=None):
            chi2, stt, extra = solve(c, st, thr, prev)
            cap["seen"].append(dict(chi2=float(chi2), state=stt, extra=dict(extra or {})))
            return chi2, stt, extra

        rf = kw.get("ref_fit")
        if rf is not None:
            cap["ref_fit"] = rf

            def ref2(st):
                chi2, stt, extra = rf(st)
                cap["seen"].append(dict(chi2=float(chi2), state=stt, extra=dict(extra or {})))
                return chi2, stt, extra

            kw = dict(kw, ref_fit=ref2)
        return self._orig[1](solve2, g0, chi0, state0, box, *a, **kw)

    def hyd_interval(self, search, cand, fi, *a, **kw):
        key = (cand.id, cand.hyd.setting, fi.name)
        orig = self._orig[0]
        if key not in self.targets:
            return orig(search, cand, fi, *a, **kw)
        start = self.starts.get(key)
        self._capture = cap = {}
        try:
            e1 = orig(search, cand, fi, *a, **kw)
        finally:
            self._capture = None
        res = dict(id=f"{cand.id}:{fi.name}@{cand.hyd.setting}", role="certified_reference", world=cand.id,
                   setting=cand.hyd.setting, magnitude=fi.name, before=_iv_summary(e1), calls=[],
                   start="the lowest point of the profile" if start is None else
                   f"{start.get('kind') or G_R2B}, {start.get('id')} (owner decision 1 of 2026-10-17"
                   + ("" if (start.get("kind") or G_R2B) == G_R2B else f"; {R1_READING}") + ")")
        if self.shared is not None:
            res["inside"] = "continued_fit's account (R1, departure 12)"
        self.results.append(res)
        if e1.get("kind") == "error":  # the CPU budget (inside continued_fit: its account) cut it: capped
            res.update(end="capped" if e1.get("budget") else "not continued",
                       why=f"no interval in the frozen profile ({e1.get('error')})")
            return e1
        seen = cap.get("seen") or []
        if start is None:
            if e1.get("ref_certified") is not False:
                res.update(end="converged", why="the frozen profile's reference is certified already")
                return e1
            if cap.get("ref_fit") is None or not seen:
                res.update(end="not continued", why="the frozen profile made no reference fit to continue")
                return e1
            low = min(seen, key=lambda s: s["chi2"])
        else:  # owner decision 1 and R1: from the graded profile point of the record (or of the first re-decide)
            i = start.get("point")
            if cap.get("ref_fit") is None or not isinstance(i, int) or not 0 <= i < len(seen):
                res.update(end="not continued", why=f"the re-decide's profile has no point {i} (the record's graded "
                                                    f"point {start.get('id')}): the profile did not replay")
                return e1
            low = seen[i]
            if start.get("chi2") is not None and not _close(low["chi2"], start["chi2"]):
                res.update(end="not continued", why=f"the re-decide's point {i} has chi2 {low['chi2']}, the record's "
                                                    f"{start['chi2']}: the profile did not replay")
                return e1
            if low["extra"].get("converged"):
                res.update(end="converged", why="the graded point's fit converged in the re-decide")
                return e1
        from agentview.errors import BudgetExceeded
        from agentview.fit.lm import CONV_DCHI2

        res.update(chi2_record=low["chi2"], from_point=low["extra"].get("at"))
        budget0, t0 = search.budget, time.process_time()
        if self.shared is not None:  # R1, departure 12: inside continued_fit's account (its end), nothing given back
            acct = getattr(self.shared, "account", None)
            if not acct:
                res.update(end="not continued", why="continued_fit's account never started (no continuation): the "
                                                    "reference fit has no account to draw on")
                e1["certified_reference"] = res
                return e1
            end = float(acct["end_cpu_s"])
            what = "continued_fit's account"
        else:  # one account of the cap from here (the end of the frozen profile): the decide's leftover budget is not
            end = float(search.cpu()) + self.cap  # added
            what = f"the cap ({self.cap:.0f} CPU-s)"
        search.budget = end
        res["account"] = dict(cap_cpu_s=self.cap, start_cpu_s=float(search.cpu()), end_cpu_s=end,
                              decide_budget_cpu_s=budget0)
        if self.shared is not None:
            res["account"]["shared"] = "continued_fit's account (R1, departure 12)"
        st, chi, lex, last, stalled = low["state"], low["chi2"], low["extra"], None, False

        def spent():
            if self.shared is not None:
                return float(search.cpu()) >= end
            return time.process_time() - t0 >= self.cap

        try:
            try:
                while True:
                    if spent():
                        res.update(end="capped", why=f"{what} ran out before the reference fit converged")
                        break
                    c2, st2, ex = cap["ref_fit"](st)
                    ex = dict(ex or {})
                    res["calls"].append(dict(chi2=float(c2), converged=ex.get("converged"), resolved=ex.get("resolved"),
                                             stop=ex.get("stop"), ended=ex.get("ended"), rounds=ex.get("rounds")))
                    if ex.get("resolved"):  # decide's own test: a converged round within CONV_DCHI2 of the lowest
                        last = (float(c2), st2, ex)
                        res.update(end="converged", why="the reference fit converged", chi2=float(c2))
                        break
                    if not chi - c2 >= CONV_DCHI2:
                        # owner decision of 2026-10-18 (K5 and K5a inside certified_reference, STALL_RULE): a call
                        # that gives no decrease, or a fall below the LM's CONV_DCHI2, ends the reference fit; its
                        # lowest point is kept
                        stuck = not c2 < chi
                        if not stuck:
                            st, chi, lex = st2, float(c2), ex
                        fell = float(low["chi2"]) - chi
                        if fell < CONV_DCHI2:
                            # R2 (the owner's session's reading of decision 1, 2026-10-18): K5a inside
                            # certified_reference. A reference fit that ends within the LM's tolerance of where it
                            # started (the graded point or the profile's lowest point) is an end the frozen procedure
                            # repeats: unmoved, finished, nothing changed (the frozen profile stands), noted
                            res.update(end=UNMOVED, chi2=float(c2), fell=fell,
                                       why=f"the reference fit stopped without converging ({ex.get('stop')}), less "
                                           f"than CONV_DCHI2 below where it started: unmoved, finished, the frozen "
                                           f"profile stands (K5a inside certified_reference, R2: {R1_READING})")
                            break
                        # the reference fit fell from where it started, then stalled or stuck: the lowest reference it
                        # reached is kept, not converged, and the frozen profile runs from it (below), finished
                        last, stalled = (chi, st, lex), True
                        res.update(end="stalled", chi2=chi, fell=fell,
                                   why=f"the reference fit fell by {fell:.4g} from where it started over "
                                       f"{len(res['calls'])} call(s), then stopped without converging "
                                       f"({ex.get('stop')}) with "
                                       + ("no decrease" if stuck else "a fall below CONV_DCHI2")
                                       + f" on its last call: {STALL_RULE}")
                        break
                    st, chi, lex = st2, float(c2), ex
            except BudgetExceeded as e:
                res.update(end="capped", why=f"{what} ran out inside the reference fit ({e})")
            except Exception as e:  # noqa: BLE001 - a failure: recorded in the line's world, then the decide's own
                # handling (the frozen hyd_interval would have caught it; the extension calls the fit outside it)
                res.update(end="not continued", why=f"the reference fit raised {type(e).__name__}: {e}")
                raise
            if last is None:
                res.setdefault("chi2", chi)
                e1["certified_reference"] = res
                return e1
            c2, st2, ex = last
            mags = dict(cand.hyd.mags)
            mags[fi.id] = ex.get("mag", mags.get(fi.id))
            for fo in cand.hyd.hyp.faults:
                if fo.id != fi.id and fo.name in (ex.get("mags") or {}):
                    mags[fo.id] = ex["mags"][fo.name]
            # a stalled reference (STALL_RULE) goes in as it is, not converged: the frozen profile then refits it and
            # tries its own reference fit from it, as from any unconverged best world
            hyd2 = dataclasses.replace(cand.hyd, p=dict(st2["p"]), chi2=c2, J=st2.get("J"),
                                       names=list(st2.get("names") or cand.hyd.names), converged=not stalled,
                                       stop=(ex.get("stop") or "stalled") if stalled else "converged", mags=mags)
            e2 = orig(search, dataclasses.replace(cand, hyd=hyd2), fi, *a, **kw)
            pts = e2.get("points") or []
            what_ref = "the stalled reference" if stalled else "the certified reference"
            if pts:  # the profile's first point is the reference fit (every magnitude of its world)
                pts[0].update({k: ex[k] for k in ("mags", "answer", "rows", "df", "ks", "stop", "converged", "resolved",
                                                  "ended", "rounds") if k in ex})
                if stalled:
                    pts[0].update(at="reference fit (stalled)", free=True, certified_reference=False,
                                  stalled_reference=True)
                else:
                    pts[0].update(at="reference fit", free=True, certified_reference=True)
                if e2.get("ref_at") == "best":
                    e2["ref_at"] = pts[0]["at"]
            res["after"] = _iv_summary(e2)
            if e2.get("kind") == "error":
                res.update(end="capped" if e2.get("budget") else "not continued",
                           why=f"the profile from {what_ref} has no interval ({e2.get('error')})")
            elif stalled:
                # STALL_RULE: finished, whether or not the profile from the stalled reference certified (as decision
                # 3b for a certified one), noted
                res.update(after_certified=e2.get("ref_certified") is not False,
                           why=res["why"] + "; after: the frozen profile ran from the stalled reference ("
                           + ("its reference certified" if e2.get("ref_certified") is not False else
                              "its reference not certified") + "): finished, noted")
            elif e2.get("ref_certified") is False:
                # section 4.3 finishes when the reference fit converged, which it did; the frozen profile from it
                # found a lower point whose own reference fits did not certify: finished all the same, and noted
                # (owner decision 3b of 2026-10-17)
                res.update(after_certified=False, why=res["why"] + "; after: reference not certified (the profile "
                           "from the certified reference ended on an uncertified reference again: done, owner "
                           "decision 3b of 2026-10-17)")
            res["cpu_s"] = time.process_time() - t0
            e2["certified_reference"] = res
            return e2
        finally:
            if "end" not in res:  # an exception after the reference fit (none is expected): a failure, never no end
                res.update(end="not continued", why="certified_reference's extension raised before its end was "
                                                    "recorded")
            res["cpu_s"] = time.process_time() - t0
            # the CPU used is given back (as decide.pipeline.continue_fits does), except inside continued_fit's account,
            # which the stages after it draw on
            search.budget = budget0 if self.shared is not None else budget0 + (time.process_time() - t0)


def _uncertain(iv, names=None):
    """The magnitudes of an interval reading that are undecided or rest on a reference that is not certified
    (precondition_read._uncertain_intervals)."""
    out = []
    for n, e in ((iv or {}).get("magnitudes") or {}).items():
        if names is not None and n not in names:
            continue
        if (e or {}).get("kind") == "undecided" or (e or {}).get("ref_certified") is False:
            out.append(n)
    return out


def _graded_low(rec):
    """The primary reading's graded_world (rule (a)) when it lies below the best world, else None
    (precondition_read._graded_low)."""
    gw = _primary(rec).get("graded_world") or {}
    return gw if gw.get("id") is not None and (_num(gw.get("below")) or 0.0) > 0.0 else None


def profile_point(point_id):
    """(world, magnitude, index) of a profile point's id, as decide.band.lowest_world_found gives it
    ('<world>:<magnitude>:<index>'); (None, None, None) when the id does not name one (precondition_read's)."""
    try:
        own, name, i = str(point_id).rsplit(":", 2)
        return (own, name, int(i)) if own and name else (None, None, None)
    except ValueError:
        return None, None, None


def graded_points(rec, decision=None, reasons=None):
    """The unconverged graded profile points a record's outcome rests on: precondition_read.graded_points, transcribed
    (the reader is the definition; tests/test_avmin_diagnostics.py checks the two agree). A list of dict(kind, id,
    world, setting, magnitude, index, chi2, at, stop), in the reader's order: G_R2B (owner decision 1 of 2026-10-17: an
    R2b's graded_world below the best world), G_R2B_REASON (R1: the same read from the R2b reason's graded_* fields
    alone), G_R2 (R1: a MARGIN_DEPENDENT's R2 graded point), G_BAND (R1: the band world graded at a profile point, not
    the tight best, at the second-answer band setting). Each is certified_reference's target; the record's own outcome
    when ``decision`` and ``reasons`` are None."""
    from agentview.model.nuisance import TIGHT

    decision = rec.get("decision") if decision is None else decision
    reasons = rec.get("reasons") if reasons is None else reasons
    rules = _rules(reasons)
    best, bc = rec.get("best") or {}, rec.get("band_check") or {}
    setting = (rec.get("primary") or {}).get("setting") or "documented"
    rej = decision in ("REJECT", "BAND_DEPENDENT")
    out = []

    def add(*a):
        out.append(_point(*a))

    gw = _graded_low(rec)
    low = gw is not None and gw.get("converged") is False
    if rej and "R2b" in rules:
        if low:
            add(G_R2B, gw.get("id"), gw.get("of"), setting, gw.get("chi2"), gw.get("at"), gw.get("stop"))
        else:
            r = next((r for r in reasons or [] if isinstance(r, dict) and r.get("rule") == "R2b"
                      and r.get("graded_converged") is False and (_num(r.get("graded_below")) or 0.0) > 0.0), None)
            if r is not None:
                add(G_R2B_REASON, r.get("graded_world_id"), best.get("id"), setting, None, None, r.get("graded_stop"))
    if decision == "MARGIN_DEPENDENT" and low:
        add(G_R2, gw.get("id"), gw.get("of"), setting, gw.get("chi2"), gw.get("at"), gw.get("stop"))
    if rej and bc.get("status") in ("done", "incomplete"):
        tb, g = bc.get("best") or {}, bc.get("graded") or {}
        if g.get("id") is not None and g.get("converged") is False and g.get("id") != tb.get("id"):
            add(G_BAND, g.get("id"), g.get("of"), TIGHT, g.get("chi2"), g.get("at"), g.get("stop"))
    return out


def _point(kind, pid, of, sett, chi2, at, stop):
    """A graded point's entry (graded_points'): world, magnitude and index from its id, world else ``of``."""
    own, name, i = profile_point(pid)
    return dict(kind=kind, id=pid, world=own if own is not None else of, setting=sett, magnitude=name, index=i,
                chi2=_num(chi2), at=at, stop=stop)


def _own_points(rec):
    """The unconverged graded profile points a re-decide's own outcome rests on (R1, departure 12): graded_points of
    its outcome (the reader's), and on an ACCEPT (censored or not) the world R2 graded, a G_R2 point, when it lies below
    the best world (rule (a)) and did not converge: R1 applied to the re-decide's own outcome (review of 60315e8, the
    owner's session's reading, for the owner's confirmation). Read on a re-decide's outcome only (_redecide_points,
    _cr_points); a record's outcome is graded_points'."""
    out = graded_points(rec)
    gw = _graded_low(rec)
    if rec.get("decision") == "ACCEPT" and gw is not None and gw.get("converged") is False:
        setting = (rec.get("primary") or {}).get("setting") or "documented"
        out.append(_point(G_R2, gw.get("id"), gw.get("of"), setting, gw.get("chi2"), gw.get("at"), gw.get("stop")))
    return out


def cr_targets(rec, decision, reasons):
    """certified_reference's magnitudes on a record's outcome: precondition_read.certified_reference_targets,
    transcribed. (world id, setting, magnitude) of R2m at the EN 50160 band, of R2m at the second-answer band, and of
    every unconverged graded profile point the outcome rests on (graded_points: owner decision 1 of 2026-10-17 and R1;
    magnitude None when its id names no profile point: the line is then failed)."""
    from agentview.model.nuisance import TIGHT

    rules = _rules(reasons)
    bc = rec.get("band_check") or {}
    setting = (rec.get("primary") or {}).get("setting") or "documented"
    out = []
    if "R2m" in rules:
        iv = _primary(rec).get("magnitude_intervals") or {}
        names = set()
        for r in reasons or []:
            if isinstance(r, dict) and r.get("rule") == "R2m":
                names.update((r.get("intervals") or {}).keys())
        out += [(iv.get("world"), setting, n) for n in _uncertain(iv, names or None)]
    if decision in ("REJECT", "BAND_DEPENDENT") and "R2m" in _rules(bc.get("tight_reasons")):
        iv = bc.get("intervals_reading") or {}
        out += [(iv.get("world"), TIGHT, n) for n in _uncertain(iv)]
    out += [(p["world"], p["setting"], p["magnitude"]) for p in graded_points(rec, decision, reasons)]
    return out


def _starts_of(points):
    """{target: dict(point, chi2, id, at, kind)} of graded points (graded_points' entries) that name a magnitude."""
    return {(p["world"], p["setting"], p["magnitude"]): dict(point=p["index"], chi2=p["chi2"], id=p["id"], at=p["at"],
                                                             kind=p["kind"])
            for p in points if p["magnitude"] is not None}


def cr_starts(rec, decision, reasons):
    """{target: dict(point, chi2, id, at, kind)}: where certified_reference's reference fit starts on each graded
    profile point (owner decision 1 of 2026-10-17 and R1), the record's point of that index."""
    return _starts_of(graded_points(rec, decision, reasons))


# --------------------------------------------------------------------------------------------- reading a record


def _world(id_, role, end, why="", **kw):
    return dict(dict(id=id_, role=role, end=end, why=why), **kw)


def _continued_end(w):
    """How a continued_fits entry ended (decide.pipeline.continue_fits's 'ended'): K5 (stalled) and K5a (owner
    decision 1 of 2026-10-17: unmoved) finish; a cap does not."""
    e = w.get("ended")
    if e in ("converged", "stalled"):
        return e, ""
    if e == NO_DECREASE:
        return UNMOVED, f"stuck: its round stopped on '{NO_DECREASE}' ({K5A})"
    if e == "crossed":
        return UNMOVED, f"a round crossed into another class and was not kept ({K5A})"
    if str(e).startswith("converged, not kept"):
        return UNMOVED, f"ended {e!r} ({K5A})"
    if e in ("rounds", "allowance"):
        return "capped", f"the continuation's {'round cap' if e == 'rounds' else 'CPU allowance'} stopped it"
    return "not continued", f"ended {e!r}"


def _start_end(rounds):
    """How one start of a band refit ended (decide.band._band_start's stops)."""
    last = rounds[-1]
    if last.get("stalled"):
        return "stalled", "a round changed its chi2 by less than 0.02"
    if not last.get("projected") and last.get("converged"):
        return "converged", ""
    if not last.get("projected") and last.get("stop") == NO_DECREASE:
        return UNMOVED, f"stuck: its round stopped on '{NO_DECREASE}' ({K5A})"
    if not last.get("projected") and last.get("stop") not in (None, "budget"):
        return "stalled", f"its round stopped on '{last.get('stop')}' (a stall: AVMIN.md section 17k)"
    return "capped", "the start's round cap (BAND_ROUNDS) stopped it"


def _refit_end(r):
    rounds = r.get("rounds") or []
    if not rounds:
        return "not continued", "no rounds recorded"
    starts = []
    for x in rounds:
        if not starts or starts[-1][0] != x.get("start"):
            starts.append((x.get("start"), []))
        starts[-1][1].append(x)
    return _start_end(starts[-1][1])


def _entry_end(e, rounds_cap, raised=True):
    """How an expected delta chi2 entry ended. ``rounds_cap``: the rounds its refit had at most; ``raised``: whether
    the diagnostic raised them (a refit stopped by its frozen cap is one the diagnostic did not continue). K5a (owner
    decision 1 of 2026-10-17): a refit whose result was not used, and one that stopped on a stop other than its budget
    (no decrease at a fresh Jacobian, or a converged round above its lowest), finish (unmoved); an exception that left
    the entry observed does not, nor does a cap."""
    k = e.get("kind")
    note = str(e.get("note") or "")
    if k == "converged":
        return "converged", ""
    if k == "observed":
        if "CPU budget" in note:
            return "capped", f"no expected value: {note}"
        return "not continued", f"no expected value: {note} (an exception: a failure)"
    if note.startswith("refit not used"):
        return UNMOVED, f"{note} ({K5A})"
    if int(e.get("rounds") or 0) >= int(rounds_cap):
        if raised:
            return "capped", f"its refit's round cap ({rounds_cap}) stopped it"
        return "not continued", (f"its refit stopped on its frozen round cap ({rounds_cap}): the diagnostic raises it "
                                 "only on an outcome that rests on an expected delta chi2 entry")
    return UNMOVED, (f"its refit stopped on a stop other than its budget (no decrease, or a converged round above its "
                     f"lowest) ({K5A})")


def _find_point(worlds_rec, point_id, setting):
    """A profile point of a magnitude-interval record ('worlds'), by the id decide.band.lowest_world_found gives it
    (<world>:<magnitude>:<index>)."""
    own, name, i = profile_point(point_id)
    if name is None:
        return None
    for w in worlds_rec or []:
        if w.get("world") == own and w.get("setting") == setting:
            pts = ((w.get("magnitudes") or {}).get(name) or {}).get("points") or []
            return pts[i] if 0 <= i < len(pts) else None
    return None


def _twin(w):
    """A threshold twin (fit.classes.threshold_twins: stop 'twin', an id with '[twin-'; precondition_read._twin)."""
    return (w or {}).get("stop") == "twin" or "[twin-" in str((w or {}).get("id") or "")


def resting_on(rec, decision=None, reasons=None):
    """The worlds an outcome rests on that did not converge, by role: precondition_read.continued_fit_worlds's worlds,
    transcribed (the reader is the definition; tests/test_avmin_diagnostics.py checks the two agree), on the record
    ``rec`` with the outcome ``decision`` and ``reasons`` (the record's own when None). Returns [(role, id)] in the
    reader's order; empty: continued_fit does not apply. Owner decision 1 of 2026-10-17 and R1: no graded profile point
    is here (an R2b's, a MARGIN_DEPENDENT's R2, the band world graded, an R2b read from its reason): graded_points',
    certified_reference's."""
    decision = rec.get("decision") if decision is None else decision
    best, bc, m = rec.get("best") or {}, rec.get("band_check") or {}, rec.get("margin") or {}
    out = []

    def add(role, wid):
        if (role, wid) not in out:
            out.append((role, wid))

    def margin_open(mm, r_comp, r_unres, r_twin=None):
        comp = mm.get("competitor") or {}
        ub = comp.get("kind") == "upper bound"
        if ub:
            add(r_comp, comp.get("id"))
        elif r_twin is not None and _twin(comp):
            add(r_twin, comp.get("id"))
        for u in mm.get("unresolved") or []:
            if not (ub and u == comp.get("id")):
                add(r_unres, u)

    rej = decision in ("REJECT", "BAND_DEPENDENT")
    named = set()
    if decision in READ:
        cf = rec.get("continued_fits") or {}
        for w in cf.get("worlds") or []:
            if w.get("converged") is False:
                add(R_CONTINUED, w.get("id"))
                if w.get("id") is not None:
                    named.add(_hyd(w.get("id")))
        for i in cf.get("not_reached") or []:
            add(R_NOT_REACHED, i)
            if i is not None:
                named.add(_hyd(i))
        if cf.get("skipped"):
            add(R_SKIPPED, None)
    if rej and best.get("converged") is False and _hyd(best.get("id")) not in named:
        add(R_BEST, best.get("id"))
    if rej and bc.get("status") in ("done", "incomplete"):
        tb = bc.get("best") or {}
        if tb and tb.get("converged") is False:
            add(R_TIGHT, tb.get("id"))
        for rf in bc.get("refits") or []:
            if isinstance(rf, dict) and rf.get("converged") is False and _hyd(rf.get("id")) != _hyd(tb.get("id")):
                add(R_BAND_REFIT, rf.get("id"))
        if bc.get("fits_status") == "incomplete" or (bc.get("status") == "incomplete" and "fits_status" not in bc):
            add(R_BAND_FITS, "band check")
        margin_open(bc.get("margin") or {}, R_BAND_COMP, R_BAND_UNRES)
    if decision == "MARGIN_DEPENDENT":
        tg = m.get("target") or {"converged": best.get("converged"), "id": best.get("id")}
        if tg.get("converged") is False and _hyd(tg.get("id")) not in named:
            add(R_TARGET, tg.get("id"))
        margin_open(m, R_COMP, R_UNRES, R_TWIN)
    return out


def _hyd(i):
    """hyd_id, with None kept None (precondition_read._hyd)."""
    return None if i is None else hyd_id(i)


def _world_entry(rec, wid):
    """A world of a record by id, as decision.json writes it: the best world, the margin's target, or its last fit in
    'hypotheses'."""
    for w in (rec.get("best"), (rec.get("margin") or {}).get("target")):
        if w and w.get("id") == wid:
            return w
    for h in reversed(rec.get("hypotheses") or []):
        if h.get("id") == wid:
            return h
    return None


_ORDER = ("not continued", "capped")  # the worst end first: a failure, then a cap


def _worst(ends):
    """The end of several worlds taken together: not continued, else capped, else the first that finished."""
    for e in _ORDER:
        if e in ends:
            return e
    return ends[0] if ends else "not needed"


def _role_world(rec, wid):
    """The re-decide's best world or margin's target that is the world ``wid``: by its id, else by its hydraulic fit (a
    UV train's candidate ids carry '+uv_lamp_degraded[...]', and the same hydraulic fit can carry another UV option);
    None when neither is that world. The candidate records (decision.json 'best', 'margin.target': the kept worlds),
    never a 'hypotheses' row (a row can be a refit the full pass set aside)."""
    ws = [w for w in (rec.get("best"), (rec.get("margin") or {}).get("target")) if w and w.get("id") is not None]
    for w in ws:
        if w.get("id") == wid:
            return w
    for w in ws:
        if hyd_id(w.get("id")) == hyd_id(wid):
            return w
    return None


def _full_pass_end(rec, role, wid):
    """How a full-pass world (FULL_PASS_ROLES) ended in the re-decide's record: (end, why, extra). A best world or a
    margin's target of the record's outcome that is neither the re-decide's best world nor its target (by id or by
    hydraulic fit), and not in its continuation, is 'not needed': the re-decide's outcome no longer rests on it there,
    and its own worlds count (resting_on of the re-decide's outcome)."""
    cf = rec.get("continued_fits") or {}
    cont = {w.get("id"): w for w in cf.get("worlds") or []}
    nr = set(cf.get("not_reached") or [])
    h = hyd_id(wid)
    b = _role_world(rec, wid) if role in (R_BEST, R_TARGET) else None
    c = cont.get(h)
    kw = dict(chi2=(b or c or {}).get("chi2"), stop=(b or c or {}).get("stop"),
              rounds=len(c.get("rounds") or []) if c else None, ended=(c or {}).get("ended"))
    if c is not None:  # the continuation's own entry: its kept fit (a 'hypotheses' fit can be a later round)
        if c.get("converged"):
            return "converged", "", kw
        end, why = _continued_end(c)
        return end, why, kw
    if b is not None and b.get("converged"):
        return "converged", "", kw
    if h in nr:
        return "capped", "not reached: the continuation's allowance (the cap's account) ran out", kw
    if b is None and role in (R_BEST, R_TARGET):
        return "not needed", ("the re-decide's best world and margin's target are other worlds (by id and by hydraulic "
                              "fit), and its continuation did not continue this one: its outcome no longer rests on "
                              "it there"), kw
    if b is None:
        return "not continued", "not a world of the re-decide's continuation" + (
            f" (its continued fits were skipped: {cf.get('skipped')})" if cf.get("skipped") else ""), kw
    stop = b.get("stop")
    if stop == NO_DECREASE:
        return UNMOVED, f"stuck: its fit stopped on '{NO_DECREASE}', not continued by the decide ({K5A})", kw
    if _twin(b):
        return UNMOVED, f"a threshold twin: an evaluation at its source world's point, not a fit ({K5A})", kw
    return "not continued", f"stop {stop!r}, not continued by the decide", kw


def _expected_end(rec, exp, wid, exp_raised, where):
    """How an expected delta chi2 entry of the table ``exp`` (the EN band's, or the band check's) ended."""
    from agentview.fit.expected import EXP_ROUNDS_MAX
    from agentview.fit.search import MARGIN

    lo, hi = MARGIN["power_0.10"], MARGIN["ln10"]
    e = next((x for x in (exp or {}).get("entries") or [] if x.get("id") == wid), None)
    if e is None:
        return "not needed", f"not in the re-decide's expected delta chi2 table ({where})", {}
    d = _num(e.get("dchi2"))
    kw = dict(dchi2=d, kind=e.get("kind"), rounds=e.get("rounds"))
    if e.get("kind") == "converged":
        return "converged", "", kw
    if d is not None and d > hi:
        return "not needed", "above ln 10, where the margin does not need it resolved", kw
    if d is not None and e.get("kind") == "upper bound" and d <= lo:
        return "not needed", "an upper bound at or below power 0.10: R3 holds whatever its value", kw
    end, why = _entry_end(e, ROUNDS_UNCAPPED if exp_raised else EXP_ROUNDS_MAX, raised=exp_raised)
    return end, why, kw


def _end_in(rec, role, wid, exp_raised):
    """How the world ``wid`` of role ``role`` (resting_on's) ended in the re-decide's record ``rec``: (end, why, extra
    fields). 'not needed': the re-decide's outcome no longer rests on it (a world of the record's outcome only)."""
    if role in FULL_PASS_ROLES:
        return _full_pass_end(rec, role, wid)
    if role == R_SKIPPED:
        cf = rec.get("continued_fits") or {}
        if cf.get("skipped"):
            return "not continued", f"the re-decide's continued fits were skipped too ({cf.get('skipped')})", {}
        ws = [(w.get("id"), "converged" if w.get("converged") else _continued_end(w)[0]) for w in cf.get("worlds")
              or []] + [(i, "capped") for i in cf.get("not_reached") or []]
        end = _worst([e for _, e in ws])
        return end, "the skipped stage's worlds, continued in the re-decide: " + (
            ", ".join(f"{i} {e}" for i, e in ws) or "none was budget-stopped"), dict(worlds=len(ws))
    bc = rec.get("band_check") or {}
    tb = bc.get("best") or {}
    if role in (R_TIGHT, R_BAND_REFIT, R_BAND_FITS, R_BAND_COMP, R_BAND_UNRES) and \
            bc.get("status") not in ("done", "incomplete"):
        return "not needed", f"the re-decide's band check did not run ({bc.get('status')})", {}
    if role in (R_TIGHT, R_BAND_REFIT) and bc.get("fits_status", bc.get("status")) == "incomplete" and (
            not tb if role == R_TIGHT else
            not any(hyd_id(x.get("id")) == hyd_id(wid) for x in bc.get("refits") or [])):
        # the band check's fits stopped before its table (no tight best yet) or before this world's refit: its end is
        # theirs (as R_BAND_FITS'), not 'not needed'; a refit that is in the record keeps its own end
        why = str(bc.get("why"))
        where = "its table" if role == R_TIGHT else "a refit of it"
        return ("capped" if "CPU budget" in why or "steps" in why else "not continued"), (
            f"the band check's fits stopped before {where}: {why}"), {}
    if role == R_TIGHT:
        if tb.get("id") != wid:
            return "not needed", "the re-decide's band check rests on another tight best", {}
        if tb.get("converged") is not False:
            return "converged", "", dict(chi2=tb.get("chi2"))
        r = next((x for x in bc.get("refits") or [] if x.get("id") == hyd_id(wid)), None)
        if r is None:
            return "not continued", "no band refit of it in the record", dict(chi2=tb.get("chi2"))
        end, why = _refit_end(r)
        return end, why, dict(chi2=r.get("chi2"), stop=r.get("stop"), rounds=len(r.get("rounds") or []))
    if role == R_BAND_REFIT:
        r = next((x for x in bc.get("refits") or [] if hyd_id(x.get("id")) == hyd_id(wid)), None)
        if r is None:
            return "not needed", "no band refit of it in the re-decide's band check", {}
        kw = dict(chi2=r.get("chi2"), stop=r.get("stop"), rounds=len(r.get("rounds") or []))
        if r.get("converged") is not False:
            return "converged", "", kw
        end, why = _refit_end(r)
        return end, why, kw
    if role == R_BAND_FITS:
        if bc.get("fits_status", bc.get("status")) != "incomplete":
            return "converged", "the band check's fits finished", {}
        why = str(bc.get("why"))
        return ("capped" if "CPU budget" in why or "steps" in why else "not continued"), f"its fits stopped: {why}", {}
    if role in (R_BAND_COMP, R_BAND_UNRES):
        return _expected_end(rec, bc.get("expected_dchi2"), wid, exp_raised, "second-answer band")
    if role == R_TWIN:
        comp = (rec.get("margin") or {}).get("competitor") or {}
        if comp.get("id") != wid or not _twin(comp):
            return "not needed", "the re-decide's margin does not rest on this twin as its competitor", {}
        return UNMOVED, f"a threshold twin: an evaluation at its source world's point, not a fit ({K5A})", {}
    # the margin's competitor, or another unresolved entry of the primary reading's expected delta chi2 table
    return _expected_end(rec, rec.get("expected_dchi2"), wid, exp_raised, "EN 50160 band")


def stage_cuts(rec):
    """The stages after the search that a record's CPU budget cut, each a 'capped' world: a magnitude interval that
    has no points for it (at the EN 50160 band or at the second-answer band), an expected delta chi2 table the budget
    ran out in, the band check's fits or a later stage of the band check."""
    out = []
    bc = rec.get("band_check") or {}
    for where, mi in (("EN 50160 band", rec.get("magnitude_interval")), ("second-answer band", bc.get("intervals"))):
        for w in (mi or {}).get("worlds") or []:
            for n, e in sorted((w.get("magnitudes") or {}).items()):
                if (e or {}).get("budget"):
                    out.append(_world(f"{w.get('world')}:{n}@{w.get('setting')}", f"magnitude interval ({where})",
                                      "capped", f"the CPU budget cut its profile ({(e or {}).get('error')})"))
    for where, exp in (("EN 50160 band", rec.get("expected_dchi2")), ("second-answer band", bc.get("expected_dchi2"))):
        if (exp or {}).get("budget"):
            out.append(_world(f"expected delta chi2 ({where})", "a later stage", "capped",
                              "the CPU budget ran out in its table (the observed delta chi2 stands in)"))
    if bc.get("fits_status", bc.get("status")) == "incomplete" and "CPU budget" in str(bc.get("why")):
        out.append(_world("band check (fits)", "a later stage", "capped", f"its fits stopped: {bc.get('why')}"))
    for x in bc.get("incomplete") or []:
        if "CPU budget" in str(x):
            out.append(_world("band check (later stages)", "a later stage", "capped", str(x)))
    return out


def other_worlds(rec, exp_raised=False):
    """Every other world the re-decide continued, for information ('counts' False): the full pass's continuation, the
    band refits, and the expected delta chi2 entries that are upper bounds between power 0.10 and ln 10, or observed at
    or below ln 10, at either band."""
    from agentview.fit.expected import EXP_ROUNDS_MAX
    from agentview.fit.search import MARGIN

    out = []
    cf = rec.get("continued_fits") or {}
    for w in cf.get("worlds") or []:
        end, why = _continued_end(w)
        out.append(_world(w.get("id"), "continued (full pass)", end, why, chi2_full_pass=w.get("source_chi2"),
                          chi2=w.get("chi2"), converged=w.get("converged"), stop=w.get("stop"),
                          rounds=len(w.get("rounds") or []), named=w.get("named")))
    for h in sorted(set(cf.get("not_reached") or [])):
        out.append(_world(h, "continued (full pass)", "capped", "not reached: the continuation's allowance ran out"))
    bc = rec.get("band_check") or {}
    for r in bc.get("refits") or []:
        end, why = _refit_end(r)
        out.append(_world(r.get("id"), "band refit", end, why, chi2_documented=r.get("source_chi2"),
                          chi2=r.get("chi2"), converged=r.get("converged"), stop=r.get("stop"),
                          rounds=len(r.get("rounds") or [])))
    lo, hi = MARGIN["power_0.10"], MARGIN["ln10"]
    cap = ROUNDS_UNCAPPED if exp_raised else EXP_ROUNDS_MAX
    for where, exp in (("EN band", rec.get("expected_dchi2")), ("second-answer band", bc.get("expected_dchi2"))):
        for e in (exp or {}).get("entries") or []:
            d = _num(e.get("dchi2"))
            if e.get("kind") == "converged" or d is None:
                continue
            if (e.get("kind") == "upper bound" and lo < d <= hi) or (e.get("kind") == "observed" and d <= hi):
                end, why = _entry_end(e, cap, raised=exp_raised)
                out.append(_world(e.get("id"), f"expected delta chi2 ({where})", end, why, dchi2=d, kind=e.get("kind"),
                                  rounds=e.get("rounds")))
    return [dict(w, counts=False) for w in out]


def expected_raised(decision, rests):
    """Whether continued_fit raises expected_one's rounds: on an outcome that rests on an expected delta chi2 entry (a
    MARGIN_DEPENDENT, or the band margin's open entries, resting_on's EXPECTED_ROLES)."""
    return decision == "MARGIN_DEPENDENT" or any(role in EXPECTED_ROLES for role, _ in rests or [])


def continued_reading(new, base=None, base_outcome=None, exp_raised=None, cr=None):
    """continued_fit's reading of a re-decide's record ``new`` (module docstring): the worlds the outcome rests on
    (resting_on of the record ``base``'s outcome ``base_outcome``, (decision, reasons), the record's own when None, and
    of the re-decide's own outcome), each with how it ended in ``new`` and 'counts' True; the stages the CPU budget cut
    (counted); the re-decide's own unconverged graded profile points (_redecide_points: a new one counted, its end
    CR_PENDING, until certified_reference runs on it inside the account, departure 12; the record's own point
    unchanged, certified_reference's world, listed; with ``cr``, the CertifiedReference of continued_fit's second
    re-decide, its points as _cr_points reads them: R3 only after a reference certified there); and every other
    continued world for information ('counts' False). ``base``: ``new`` when None. ``exp_raised``: whether
    expected_one's rounds were raised (default: expected_raised of the record's outcome)."""
    base = new if base is None else base
    bdec, brs = base_outcome if base_outcome is not None else (base.get("decision"), base.get("reasons"))
    if exp_raised is None:
        exp_raised = expected_raised(bdec, resting_on(base, bdec, brs))
    refs = {}
    for src, rec, dec, rs in (("the record's outcome", base, bdec, brs),
                              ("the re-decide's outcome", new, new.get("decision"), new.get("reasons"))):
        for ref in resting_on(rec, dec, rs):
            refs.setdefault(ref, []).append(src)
    out = []
    for (role, wid), srcs in refs.items():
        end, why, kw = _end_in(new, role, wid, exp_raised)
        out.append(_world(wid, role, end, why, rests_on=srcs, counts=True,
                          **{k: v for k, v in kw.items() if v is not None}))
    fits_named = any(role == R_BAND_FITS for role, _ in refs)
    for w in stage_cuts(new):
        if not (fits_named and w["id"] == "band check (fits)"):
            out.append(dict(w, counts=True))
    if cr is not None:  # the second re-decide's points, after certified_reference ran on the first's (departure 12)
        out += _cr_points(cr, new, graded_points(base, bdec, brs))
    else:
        out += _redecide_points(new, base, (bdec, brs))
    return out + other_worlds(new, exp_raised)


def _same_point(a, b):
    """Whether two graded profile points (graded_points' entries, or graded_world records) are the same: the same id,
    the same setting where both name one, and the same chi2 (a record without the chi2 does not show it)."""
    a, b = a or {}, b or {}
    ca, cb = _num(a.get("chi2")), _num(b.get("chi2"))
    same_setting = a.get("setting") is None or b.get("setting") is None or a.get("setting") == b.get("setting")
    return a.get("id") == b.get("id") and same_setting and ca is not None and cb is not None and _close(ca, cb)


CR_PENDING = "certified_reference"  # a new graded point of the re-decide: certified_reference inside the account
LISTED = "listed"  # a graded point listed, not counted (certified_reference's world, or graded after one: R3)


def _point_kw(p, rec):
    """A graded point's fields in a line world (graded_points' entry ``p`` of the record ``rec``), with how its profile
    point ended; and that profile point (None when the record does not hold it)."""
    bc = rec.get("band_check") or {}
    where = (bc.get("intervals") if p["setting"] == _tight() else rec.get("magnitude_interval")) or {}
    q = _find_point(where.get("worlds"), p["id"], p["setting"])
    kw = dict(kind=p["kind"], world=p["world"], setting=p["setting"], magnitude=p["magnitude"], index=p["index"],
              chi2=p["chi2"], stop=p["stop"], at=p["at"], ended=(q or {}).get("ended"))
    return {k: v for k, v in kw.items() if v is not None}, q


OWN_POINT = ("the record's own graded point, unchanged in the re-decide: certified_reference's world (owner decision 1 "
             "of 2026-10-17 and R1: that diagnostic replaces continued_fit for it), not counted here")


def _redecide_points(new, base, base_outcome):
    """The re-decide's own unconverged graded profile points (_own_points of its outcome: graded_points, and an
    ACCEPT's world R2 graded), as line worlds (R1, departure 12). The record's own point unchanged in the re-decide (the
    same id, setting and chi2 as a point of graded_points of the record's outcome) is certified_reference's world (that
    diagnostic replaces continued_fit for it): listed (LISTED, not counted). A new one counts, its end CR_PENDING:
    run_diagnostic runs certified_reference on it inside the account (a second re-decide), or lists it ('not run') when
    the line does not finish on its other worlds; one whose id names no profile point is 'not continued' (failed). The
    second re-decide's points, graded after those reference fits, are _cr_points' (continued_reading with ``cr``)."""
    out = []
    base_pts = graded_points(base, *base_outcome)
    for p in _own_points(new):
        kw, q = _point_kw(p, new)
        if any(_same_point(p, b) for b in base_pts):
            out.append(_world(p["id"], R_REDECIDE_POINT, LISTED, OWN_POINT, counts=False,
                              listed_as=f"{p['kind']}: certified_reference's world", **kw))
        elif p["magnitude"] is None:
            out.append(_world(p["id"], R_REDECIDE_POINT, "not continued", "a new graded point whose id names no "
                              "profile point: certified_reference has no magnitude to certify", counts=True, **kw))
        else:
            how = f"its profile point ended {q.get('ended')!r}" if q is not None else "its point is not in the record"
            out.append(_world(p["id"], R_REDECIDE_POINT, CR_PENDING, f"{p['kind']} of the re-decide, a new unconverged "
                              f"profile point ({how}): certified_reference inside continued_fit's account (R1, "
                              f"departure 12; {R1_READING})", counts=True, **kw))
    return out


def status_of(worlds):
    """done / unresolved / failed from the ends of the worlds that count (a world listed for information has 'counts'
    False): failed when one did not finish and no cap stopped it (not continued, or an end this runner does not
    know), unresolved when a cap stopped one, else done (each converged, stalled, unmoved or not needed: K5, K5a)."""
    ends = {w.get("end") for w in worlds if w.get("counts", True)}  # a world with no end did not finish: failed
    open_ = ends - set(FINISHED)
    if open_ - {"capped"}:
        return "failed"
    if "capped" in open_:
        return "unresolved"
    return "done"


def decide_status(rec):
    """The decide's own state: (status, why) when it decides the line (no record, ERROR, R4, another decision), else
    (None, '')."""
    if rec is None:
        return "failed", "the decide wrote no decision.json"
    d, rules = rec.get("decision"), _rules(rec.get("reasons"))
    if d == "ERROR":
        return "failed", f"ERROR: {(rec.get('reasons') or [{}])[0].get('detail')}"
    if "R4" in rules:
        r4 = next((r for r in rec.get("reasons") or [] if isinstance(r, dict) and r.get("rule") == "R4"), {})
        return "unresolved", (f"R4: the CPU budget (the cap, or continued_fit's account after its continuation) ran "
                              f"out before the full pass ended ({r4.get('detail')})")
    if d not in OUTCOMES or "R0" in rules:
        return "failed", f"decision {d} {rules}"
    return None, ""


# ------------------------------------------------------------------------------------------------- the replay


SET_ASIDE = "the full pass's own refit"  # decide.pipeline.continue_fits' came_from of a round 1 that is not a new fit


def _hkey(r):
    return (r.get("id"), r.get("mode"), r.get("setting"), r.get("stop"), r.get("converged"), r.get("njac"))


def replay_check(base, new, go_on=(), notes=None):
    """Whether the re-decide replayed the record's search up to the point the diagnostic continues from (determinism;
    the diagnostic's premise): the same bundle files, gold, settings, speed-ups and pair option; every fit of the
    record's 'hypotheses' before its continuation rounds (a round 1 that is the full pass's own refit, set aside, is
    one of those fits, not a round of its own) and threshold twins the same (id, mode, setting, stop, converged,
    Jacobians and chi2, to 1e-9 relative); and each world the record's continuation continued, round for round as far
    as both go. ``go_on``: the ids of the worlds whose continuation the diagnostic lets go further than the record's
    (continued_fit's worlds the outcome rests on; True: every world); a world the record's continuation stopped on its
    round cap or its allowance may then have more rounds, any other must have the record's. Otherwise a continuation
    that ended on its CPU allowance, in the record or in the re-decide, or a world the re-decide did not reach, depends
    on CPU time (and in continued_fit on the cap's account): only the rounds both have are compared, the line is left
    to the status rules, and ``notes`` (a list) gets a line. Returns the differences found."""
    diffs = []
    for key in ("bundle_sha256", "settings", "speedups", "pairs_option", "magnitude_interval_on"):
        a = base.get(key) if key != "magnitude_interval_on" else (base.get("magnitude_interval") or {}).get("on")
        b = new.get(key) if key != "magnitude_interval_on" else (new.get("magnitude_interval") or {}).get("on")
        if a != b:
            diffs.append(f"{key}: record {a!r}, re-decide {b!r}")
    for key in ("label", "faults", "magnitudes"):
        if (base.get("gold") or {}).get(key) != (new.get("gold") or {}).get(key):
            diffs.append(f"gold {key} differs")
    bh, nh = base.get("hypotheses") or [], new.get("hypotheses") or []
    bcf = (base.get("continued_fits") or {}).get("worlds") or []
    ncf_rec = new.get("continued_fits") or {}
    ncf = {w.get("id"): w for w in ncf_rec.get("worlds") or []}
    n_nr = set(ncf_rec.get("not_reached") or [])
    n_tw = 0
    while n_tw < len(bh) and bh[len(bh) - 1 - n_tw].get("stop") == "twin":
        n_tw += 1
    # the continuation's rounds that are new fits follow the full pass's: a round 1 that is the full pass's own refit,
    # set aside (it fitted worse; decide.pipeline.continue_fits' prior), is among the full pass's fits already (an older
    # record's round 1 was a new fit)
    prefix = len(bh) - n_tw - sum(1 for w in bcf for r in w.get("rounds") or []
                                  if not str(r.get("came_from") or "").startswith(SET_ASIDE))
    if len(nh) < prefix:
        diffs.append(f"the re-decide has {len(nh)} fits before its continuation, the record {prefix}")
    for i in range(min(prefix, len(nh))):
        a, b = bh[i], nh[i]
        if _hkey(a) != _hkey(b) or not _close(a.get("chi2"), b.get("chi2")):
            diffs.append(f"fit {i} ({a.get('id')}): record {_hkey(a)} chi2 {a.get('chi2')}, re-decide {_hkey(b)} "
                         f"chi2 {b.get('chi2')}")
            break
    for w in bcf:
        wid = w.get("id")
        n = ncf.get(wid)
        if n is None:
            if wid in n_nr:
                _add_note(notes, f"cpu-dependent continuation: the record continued {wid} "
                                 f"({len(w.get('rounds') or [])} rounds), the re-decide's allowance ran out before it")
            else:
                diffs.append(f"the record's continued world {wid} is not continued in the re-decide")
            continue
        br, nr = w.get("rounds") or [], n.get("rounds") or []
        for x, y in zip(br, nr, strict=False):
            if not _close(x.get("chi2"), y.get("chi2")) or x.get("stop") != y.get("stop"):
                diffs.append(f"continued world {wid} round {x.get('round')}: chi2 {x.get('chi2')} "
                             f"({x.get('stop')}) in the record, {y.get('chi2')} ({y.get('stop')}) in the re-decide")
                break
        b_end, n_end = w.get("ended"), n.get("ended")
        if (go_on is True or wid in (go_on or ())) and b_end in ("rounds", "allowance") and len(nr) >= len(br):
            continue  # a world the diagnostic continues went on from where the record's cap stopped it
        if "allowance" in (b_end, n_end):
            if len(br) != len(nr):
                _add_note(notes, f"cpu-dependent continuation: {wid} {len(br)} rounds in the record ({b_end}), "
                                 f"{len(nr)} in the re-decide ({n_end})")
            continue
        if len(nr) != len(br):
            diffs.append(f"continued world {wid}: {len(br)} rounds in the record, {len(nr)} in the re-decide")
    return diffs


def _add_note(notes, text):
    if notes is not None:
        notes.append(text)


# --------------------------------------------------------------------------------------------------- the base


def _dev_id(item_id):
    m = ID_RE.match(str(item_id))
    return bool(m) and m.group(1) == "new" and DEV_K[0] <= int(m.group(2)) <= DEV_K[1]


def find_run_of(runs, item_id, dev=False):
    """The run folder of a draw: ``runs`` is the folder, or, with ``dev`` only, a glob of folders (--dev-runs), of
    which exactly one has a results.jsonl row with the id. With ``dev``, every matched folder is checked before any of
    its rows is used: a calibration run folder (walk.json) is refused unread, and so is a folder with a row outside the
    fresh block's A6 ids (precondition_read.load_dev reads every row of the glob; it keeps an id's last folder)."""
    globbed = any(ch in runs for ch in "*?[")
    if globbed and not dev:
        raise Refused(f"{runs}: a glob of run folders is for development runs only (--dev)")
    hits = []
    for run in sorted(glob.glob(runs)) if globbed else [runs]:
        if dev and os.path.isfile(os.path.join(run, "walk.json")):
            raise Refused(f"{run}: a calibration run folder (walk.json) in a development run")
        rp = os.path.join(run, "results.jsonl")
        if not os.path.isfile(rp):
            continue
        rows = _jsonl(rp)
        if dev:
            bad = [r.get("id") for r in rows if not _dev_id(r.get("id"))]
            if bad:
                raise Refused(f"{run}: rows outside the fresh block's A6 ids new/k{DEV_K[0]}-k{DEV_K[1]} "
                              f"({len(bad)}): not a development run folder")
        if any(r.get("id") == item_id for r in rows):
            hits.append(run)
    if len(hits) > 1:
        raise Refused(f"{item_id}: in {len(hits)} run folders under {runs} ({', '.join(hits)}): give one folder")
    if not hits:
        raise Refused(f"{item_id}: no results.jsonl row under {runs}")
    return hits[0]


def load_base(runs, item_id, rerun_path=None, t_fit=None):
    """(results row, record, record path, rerun line or None) of a draw: its decision.json in the run folder, or, for a
    draw decided again at the T_fit (NEEDS_RERUN, section 2.5 step 2), the rerun file's record (its line's T_fit must
    be the one given, and its 'commit' a git commit name: R4, which precondition_read.load_rerun checks against
    --expect-commit)."""
    rows = {r.get("id"): r for r in _jsonl(os.path.join(runs, "results.jsonl"))}
    if item_id not in rows:
        raise Refused(f"{item_id}: no results.jsonl row in {runs}")
    path = os.path.join(runs, item_id.replace("/", "__"), "decision.json")
    line = None
    if rerun_path:
        rr = {x.get("id"): x for x in _jsonl(rerun_path)}
        if item_id in rr:
            line = rr[item_id]
            if t_fit is not None and _num(line.get("t_fit")) != float(t_fit):
                raise Refused(f"{item_id}: the rerun line's T_fit {line.get('t_fit')}, not {t_fit}")
            if not COMMIT_RE.match(str(line.get("commit") or "").strip().lower()):
                raise Refused(f"{item_id}: the rerun line's commit {line.get('commit')!r} is not a git commit name "
                              "(the rerun file's lines carry the commit the redecided draw's decide ran at: R4)")
            path = line["decision_json"]
    if not os.path.isfile(path):
        raise Refused(f"{item_id}: no decision.json at {path} (a NO_RECORD draw is a new-defect outcome: no "
                      "diagnostic)")
    return rows[item_id], _json(path), path, line


def check_bundle(r1, rec):
    """The bundle files the record read (decision.json bundle_sha256) against r1's: the differences."""
    bad = []
    for rel, sha in sorted((rec.get("bundle_sha256") or {}).items()):
        p = os.path.join(r1, rel)
        if not os.path.isfile(p):
            bad.append(f"{rel} missing")
        elif H.file_sha(p) != sha:
            bad.append(f"{rel} differs")
    if not rec.get("bundle_sha256"):
        bad.append("the record has no bundle_sha256")
    return bad


def check_gold(row, rec):
    """The gold the record graded with (decision.json 'gold') against the results row's (as avmin_harness.avmin_gold
    hands it): label, faults and every magnitude's value and tol."""
    a = H.avmin_gold(row.get("gold") or {})
    b = rec.get("gold") or {}
    return [k for k in ("label", "faults", "magnitudes", "tol_source")
            if (a.get(k) or ({} if k == "magnitudes" else None)) != (b.get(k) or ({} if k == "magnitudes" else None))]


def record_budget(rec, row):
    """The decide budget the record ran with (decision.json 'budget_cpu_s'; else its command's --budget-cpu-s; else
    decide's default 2,700)."""
    b = _num(rec.get("budget_cpu_s"))
    if b is None:
        toks = str(row.get("command") or "").split()
        if "--budget-cpu-s" in toks[:-1]:
            b = _num(toks[toks.index("--budget-cpu-s") + 1])
    return 2700.0 if b is None else float(b)


def calibration_options(row):
    """decide's options of the run that made the record (results.jsonl 'command': the tokens after --out <folder>),
    without those a diagnostic sets (SET_BY_DIAGNOSTIC), and its --scope."""
    toks = str(row.get("command") or "").split()
    if "--out" not in toks:
        raise Refused(f"{row.get('id')}: its results row has no decide command")
    scope = toks[toks.index("--scope") + 1] if "--scope" in toks else "F3/G-ind"
    rest, out, i = toks[toks.index("--out") + 2:], [], 0
    while i < len(rest):
        if rest[i] in SET_BY_DIAGNOSTIC:
            i += 2
            continue
        out.append(rest[i])
        i += 1
    return out, scope


# -------------------------------------------------------------------------------------------------- the decide


def decide_in_process(r1, gold, out, argv, tag, scope="F3/G-ind"):
    """decide in this process (so that the overrides apply), on a neutral copy as avmin_harness.run_avmin makes it
    (its neutral_copy and code_provenance; agentview's own command line, agentview.__main__.main). Returns (record or
    None, the command)."""
    prov = H.code_provenance()
    if prov["agentview_dirty"]:
        raise Refused("agentview/ has uncommitted changes: the diagnostics run at the frozen commit only")
    base, b, gp = H.neutral_copy(r1, gold, tag)
    o = os.path.join(base, "out")
    cmd = ["decide", b, "--gold", gp, "--scope", scope, "--out", o] + list(argv)
    from agentview.__main__ import main as av_main

    cwd0 = os.getcwd()
    os.chdir(os.path.join(base, "cwd"))
    try:
        try:
            rc = av_main(cmd)
        except SystemExit as e:  # an argument error
            rc = e.code
    finally:
        os.chdir(cwd0)
    os.makedirs(out, exist_ok=True)
    if os.path.isdir(o):
        for f in os.listdir(o):
            shutil.copy2(os.path.join(o, f), os.path.join(out, f))
    shutil.rmtree(base, ignore_errors=True)
    rec = None
    dj = os.path.join(out, "decision.json")
    if os.path.isfile(dj):
        rec = _json(dj)
        prov.update(hash_matches_decision=rec.get("agentview_hash") == prov["agentview_hash"], in_process=True,
                    returncode=rc, command="python -P -m agentview " + " ".join(cmd))
        with open(os.path.join(out, "run_provenance.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(prov, fh, indent=1)
    return rec, "python -P -m agentview " + " ".join(cmd)


def run_diagnostic(diagnostic, attempt, base_rec, row, r1, out, t_fit, tag, decide_fn=None, run_avmin=None):
    """One diagnostic's attempt: the re-decide and its reading. Returns dict(status, rec, worlds, note, overrides,
    command, replay, replay_notes, account). ``decide_fn`` / ``run_avmin``: stand-ins for decide_in_process /
    avmin_harness.run_avmin (tests)."""
    decide_fn = decide_fn or decide_in_process
    run_avmin = run_avmin or H.run_avmin
    cap = cap_s(diagnostic, attempt)
    opts, scope = calibration_options(row)
    gold = base_rec.get("gold") or {}
    t = repr(float(t_fit))
    res = dict(status=None, rec=None, worlds=[], note="", overrides=[], command=None, replay=None, replay_notes=[],
               account=None)
    if diagnostic == "pairs_all":
        argv = opts + ["--pairs", "all", "--t-fit", t, "--budget-cpu-s", repr(cap)]
        res["overrides"] = [dict(name="decide --pairs", frozen=base_rec.get("pairs_option"), diagnostic="all",
                                 why="every pair a candidate (section 4.3)"),
                            dict(name="decide --budget-cpu-s", frozen=base_rec.get("budget_cpu_s"), diagnostic=cap,
                                 why="the cap")]
        rec, _wall, cmd, _rc = run_avmin(dict(id=tag, r1=r1, gold=gold, scope_arg=scope), out, argv)
        res.update(rec=rec, command=cmd)
        st, why = decide_status(rec)
        if rec is not None:
            res["worlds"] = [dict(id=(rec.get("best") or {}).get("id"), role="the best world (--pairs all)",
                                  end="converged" if (rec.get("best") or {}).get("converged") else "-", counts=False,
                                  chi2=(rec.get("best") or {}).get("chi2"),
                                  chi2_record=(base_rec.get("best") or {}).get("chi2"),
                                  record_id=(base_rec.get("best") or {}).get("id"),
                                  pair_rule=(rec.get("pair_rule") or {}).get("reason"),
                                  screened=len(rec.get("screened") or []))]
        if st is not None:
            res.update(status=st, note=why)
            return res
        cuts = stage_cuts(rec)  # departure 4: a budget cut would pass a change for a screen miss
        res["worlds"] += [dict(w, counts=True) for w in cuts]
        if cuts:
            res.update(status="unresolved", note="the decide's budget (the cap) cut a later stage: " + "; ".join(
                f"{w['id']}: {w['why']}" for w in cuts[:4]))
        else:
            res.update(status="done", note="the decide ended in a decision other than ERROR or R4, and its budget cut "
                                           "no later stage")
        return res
    budget = record_budget(base_rec, row)
    argv = opts + ["--t-fit", t, "--budget-cpu-s", repr(budget)]
    dec, reasons, _ = outcome_at(base_rec, t_fit)
    budget_ov = dict(name="decide --budget-cpu-s", frozen=base_rec.get("budget_cpu_s"), diagnostic=budget,
                     why="the record's own: the search replays (the cap is an account of its own after it)")
    if diagnostic == "continued_fit":
        rests = resting_on(base_rec, dec, reasons)
        if not rests:
            raise Refused("continued_fit: the record's outcome rests on no world that did not converge")
        named = [wid for role, wid in rests if role in FULL_PASS_ROLES]
        # every budget-stopped world goes on uncapped when the record's continuation was skipped, or when the record
        # has none (made before (B): development records only), since the re-decide's own outcome rests on each
        all_named = any(role == R_SKIPPED for role, _ in rests) or "continued_fits" not in base_rec
        exp_raised = expected_raised(dec, rests)
        ext = ContinuedFit(named, cap, all_named=all_named)
        ovs = continued_fit_overrides(margin_dependent=exp_raised)
    else:
        targets = cr_targets(base_rec, dec, reasons)
        if not targets:
            raise Refused("certified_reference: the record's outcome has no R2m on an undecided interval or an "
                          "uncertified reference, and no graded profile point that did not converge")
        ext, ovs = CertifiedReference(targets, cap, starts=cr_starts(base_rec, dec, reasons)), []
    with contextlib.ExitStack() as stack:
        rec_ovs = stack.enter_context(overridden(ovs))
        stack.enter_context(ext.installed())
        rec, cmd = decide_fn(r1, gold, out, argv, tag, scope)
    res.update(rec=rec, command=cmd, overrides=rec_ovs + [budget_ov])
    if diagnostic == "continued_fit":
        res["overrides"] += ext.overrides()
        res["account"] = ext.account
    else:
        res["overrides"].append(_cr_override(ext, cap))
    st, why = decide_status(rec)
    if st is not None:
        res.update(status=st, note=why)
        return res
    notes = res["replay_notes"]
    second = False
    if diagnostic == "continued_fit":
        go_on = True if all_named else {hyd_id(x) for x in named if x}
        res["replay"] = replay_check(base_rec, rec, go_on=go_on, notes=notes)
        res["worlds"] = continued_reading(rec, base_rec, (dec, reasons), exp_raised=exp_raised)
        if ext.account is None:
            res["replay"].append("the re-decide made no continuation (decide.pipeline.continue_fits was not called): "
                                 "the cap's account never started")
        pend = [w for w in res["worlds"] if w.get("end") == CR_PENDING and w.get("counts", True)]
        if pend:  # R1, departure 12: the re-decide's own new graded points, certified_reference inside the account
            rest = [w for w in res["worlds"] if not (w.get("end") == CR_PENDING and w.get("counts", True))]
            if res["replay"] or status_of(rest) != "done":
                for w in pend:
                    w.update(counts=False, end="not run", listed_as="not run: the line does not finish on its other "
                             "worlds", why=w["why"] + "; not run: the line does not finish on its other worlds (its "
                             "status is theirs)")
            else:
                second = True
                stop = _second_redecide(res, pend, rec, base_rec, (dec, reasons), named, all_named, exp_raised, cap,
                                        go_on, decide_fn, r1, gold, out, argv, tag, scope, notes)
                if stop:
                    return res
    else:
        res["replay"] = replay_check(base_rec, rec, go_on=(), notes=notes)
        res["worlds"] = _cr_worlds(ext, rec, base=base_rec)
    for w in res["worlds"]:  # the record's value beside the re-decide's
        if w.get("chi2_record") is None:
            w["chi2_record"] = _record_chi2(base_rec, w)
    if res["replay"]:
        res.update(status="failed", note="the re-decide did not replay the record's search: " + "; ".join(
            res["replay"][:3]))
        return res
    counted = [w for w in res["worlds"] if w.get("counts", True)]
    res["status"] = status_of(res["worlds"])
    n = {e: sum(1 for w in counted if w.get("end") == e) for e in ("converged", "stalled", UNMOVED, "not needed",
                                                                    "capped", "not continued")}
    res["note"] = (f"replay of the record's search{' (both re-decides)' if second else ''}: ok; the worlds that count: "
                   f"{n['converged']} converged, {n['stalled']} stalled, {n[UNMOVED]} unmoved (K5a), "
                   f"{n['not needed']} not needed, {n['capped']} capped, {n['not continued']} not continued")
    if second:
        res["note"] += (f"; a second re-decide ran certified_reference inside the account on "
                        f"{len(res['second_redecide']['targets'])} new graded point(s) (R1, departure 12)")
    bad = [f"{w['id']} ({w['role']}): {w.get('why')}" for w in counted if w.get("end") not in FINISHED]
    after = [f"{w['id']}: after: reference not certified" for w in counted if w.get("after_certified") is False]
    after += [f"{w['id']}: unmoved (K5a inside certified_reference, R2)" for w in counted
              if w.get("role") == "certified_reference" and w.get("end") == UNMOVED]
    after += [f"{w['id']}: after: {'the band check' if w.get('setting') == _tight() else 'R2'} grades an unconverged "
              "profile point again (R3)" for w in counted if w.get("r3")]
    info = [f"{w['id']} ({w.get('listed_as') or w['role']})" for w in res["worlds"]
            if not w.get("counts", True) and w.get("role") == R_REDECIDE_POINT]
    if bad or after or info:
        res["note"] += "; " + "; ".join((bad + after + [f"not counted: {x}" for x in info])[:5])
    if notes:
        res["note"] += "; " + "; ".join(notes[:3])
    return res


def _tight():
    from agentview.model.nuisance import TIGHT

    return TIGHT


def _cr_override(ext, cap, inside=False):
    """The line's record of certified_reference's extension (as overridden() records the constants)."""
    return dict(name="fit.interval.hyd_interval and profile_1d (installed in-process"
                     + (", continued_fit's second re-decide)" if inside else ")"),
                frozen="the frozen functions", diagnostic="certified_reference's extension",
                why=f"the reference fit of {sorted(ext.targets, key=str)} goes on to convergence (a graded profile "
                    "point: from that point, owner decision 1 of 2026-10-17 and R1), then the frozen profile search "
                    "from it" + ("; inside continued_fit's account (R1, departure 12)" if inside else ""),
                starts={f"{k[0]}:{k[2]}@{k[1]}": v for k, v in ext.starts.items()},
                cap_cpu_s_a_magnitude=None if inside else cap,
                account="continued_fit's account" if inside else "the cap, a magnitude")


def _certified(r):
    """Whether a certified_reference result certified its reference in this decide: its reference fit converged and
    the frozen profile search ran from it ('after'; decision 3b's uncertified profile from it included), or, by
    STALL_RULE (owner decision of 2026-10-18), it stalled and the frozen profile ran from the stalled reference (the
    regrade after it is finished, as R3's). A reference certified already, a graded point that converged, an unmoved
    fit (R2: the frozen profile stands), a cap or a failure is not."""
    return (r or {}).get("end") in ("converged", "stalled") and "after" in (r or {})


def _unprofiled_end(rec, tg, inside=False):
    """(end, why) of a certified_reference target (world, setting, magnitude) that the re-decide ``rec`` did not
    profile. No magnitude: failed. At the EN 50160 band: failed (departure 8: the replay did not reach it; with
    ``inside``, continued_fit's second re-decide, departure 12: it did not replay the first). At the second-answer
    band, by why the band check did not profile it: not needed when the band check no longer rests on it (it did not
    run, is 'not needed' or 'slip-dependent', or rests on another tight best; departure 8, and inside the account too);
    capped when the CPU budget stopped its fits; failed when its fits stopped otherwise, or when it rests on that world
    and did not profile the magnitude."""
    from agentview.model.nuisance import TIGHT

    world, setting, mag = tg
    if mag is None:
        return "not continued", "the graded point's id names no profile point: no magnitude to certify"
    if setting != TIGHT:
        if inside:
            return "not continued", "not profiled in the second re-decide: it did not replay the first"
        return "not continued", "not profiled in the re-decide: the replay did not reach it"
    where = "the second re-decide" if inside else "the re-decide"
    bc = rec.get("band_check") or {}
    st = bc.get("status")
    if st not in ("done", "incomplete"):
        return "not needed", f"not profiled in {where}: its band check is {st!r}, so it no longer rests on it"
    if bc.get("fits_status", st) == "incomplete" or not bc.get("best"):
        why = str(bc.get("why"))
        if "CPU budget" in why:
            return "capped", f"not profiled in {where}: the CPU budget stopped its band check's fits ({why})"
        return "not continued", f"not profiled in {where}: its band check's fits stopped ({why})"
    if (bc.get("best") or {}).get("id") != world:
        return "not needed", (f"not profiled in {where}: its band check rests on another tight best "
                              f"({(bc.get('best') or {}).get('id')})")
    return "not continued", f"not profiled in {where}, whose band check rests on {world}"


def _cr_points(ext, rec, base_pts=()):
    """The unconverged graded profile points of the outcome of a decide that ran certified_reference's extension
    ``ext`` (_own_points of ``rec``: graded_points, and an ACCEPT's world R2 graded, departure 12), as line worlds
    (R1-R3): the record's own point unchanged (one of ``base_pts``: continued_fit's second re-decide) is the
    certified_reference line's world, listed; one at a target whose reference this decide certified (_certified), or at
    a setting where one was (R2 at the primary setting, the band check at the second-answer band, graded again after a
    certified reference: R3), is listed, done, noted; one at a target whose reference fit did not certify (unmoved, R2:
    the frozen profile stands; or capped or failed) is that target's, listed (its end counts); any other is new, and no
    certified reference covers it: not continued (failed; R1 makes it certified_reference's, and a further pass on it
    is not built: for the owner)."""
    by_key = {(r.get("world"), r.get("setting"), r.get("magnitude")): r for r in ext.results}
    cert_settings = {k[1] for k, r in by_key.items() if _certified(r)}
    out = []
    for p in _own_points(rec):
        key = (p["world"], p["setting"], p["magnitude"])
        kw, _ = _point_kw(p, rec)
        r, start = by_key.get(key), ext.starts.get(key)
        who = "the band check" if p["setting"] == _tight() else "R2"
        if any(_same_point(p, b) for b in base_pts):
            out.append(_world(p["id"], R_REDECIDE_POINT, LISTED, OWN_POINT, counts=False,
                              listed_as=f"{p['kind']}: certified_reference's world", **kw))
        elif (r is not None and _certified(r)) or (r is None and p["setting"] in cert_settings):
            out.append(_world(p["id"], R_REDECIDE_POINT, LISTED, f"{who} graded again at an unconverged profile "
                              f"point after a certified (or stalled: STALL_RULE) reference at {p['setting']}: R3, "
                              f"done, noted ({R1_READING})",
                              counts=False, listed_as="graded again after a certified reference (R3)", **kw))
        elif r is not None and (r.get("end") != "converged" or (start is not None and _same_point(p, start))):
            if r.get("end") == UNMOVED:
                why, how = ("its reference fit was unmoved (R2): the frozen profile stands, and the same point is "
                            "graded again; the target's end counts"), "unmoved (R2): the frozen profile stands"
            else:
                why = how = f"certified_reference's target: its end ({r.get('end')}) counts"
            out.append(_world(p["id"], R_REDECIDE_POINT, LISTED, why, counts=False, listed_as=how, **kw))
        elif p["magnitude"] is None:
            out.append(_world(p["id"], R_REDECIDE_POINT, "not continued", "a graded point whose id names no profile "
                              "point: no magnitude to certify", counts=True, **kw))
        else:
            out.append(_world(p["id"], R_REDECIDE_POINT, "not continued", f"{p['kind']}: a new unconverged graded "
                              f"profile point that no certified reference of this decide covers (no reference "
                              f"certified at {p['setting']}): R1 makes it certified_reference's, and a further pass "
                              f"on it is not built: not finished, for the owner ({R1_READING})", counts=True, **kw))
    return out


def _new_cuts(rec, base, ext):
    """certified_reference's stage cuts (the re-decide runs at the record's own budget, and its reference fits' CPU is
    given back): a later stage the re-decide's CPU budget cut where the record's did not (stage_cuts, by id) counts,
    capped (its outcome rests on a CPU-dependent cut); the record's own cuts, repeated, are listed (R5: as built); a
    target's own profile is its world's."""
    own = {r.get("id") for r in ext.results}
    rec_cuts = {w["id"] for w in stage_cuts(base or {})}
    out = []
    for w in stage_cuts(rec):
        if w["id"] in own:
            continue
        if w["id"] in rec_cuts:
            out.append(dict(w, counts=False, listed_as="the record's own budget cut, repeated (R5: as built)"))
        else:
            out.append(dict(w, counts=True, why=w["why"] + "; the record's budget did not cut it: the re-decide's "
                                                          "outcome rests on a CPU-dependent cut"))
    return out


def _cr_worlds(ext, rec, inside=False, base=None):
    """certified_reference's line worlds from its extension ``ext`` and the re-decide's record ``rec``: one per target
    profiled (ext.results), each with the world graded after it at its setting (graded_after: the primary reading's
    graded_world, or at the second-answer band the band check's graded world; ``r3`` and a note when its reference was
    certified and the world graded there is an unconverged profile point: R3, done, noted); one per target the
    re-decide did not profile (_unprofiled_end); and, for the certified_reference line itself (not ``inside``
    continued_fit's second re-decide, whose continued reading holds them), the re-decide's own graded points
    (_cr_points) and the stage cuts the record ``base`` does not have (_new_cuts)."""
    from agentview.model.nuisance import TIGHT

    out = [dict(x) for x in ext.results]
    found = {(x["world"], x["setting"], x["magnitude"]) for x in ext.results}
    for w in out:
        key = (w.get("world"), w.get("setting"), w.get("magnitude"))
        g = ((rec.get("band_check") or {}).get("graded") if key[1] == TIGHT else _primary(rec).get("graded_world")) \
            or {}
        w["graded_after"] = {k: g.get(k) for k in ("id", "at", "chi2", "below", "converged", "stop")}
        if g.get("converged") is False and (_num(g.get("below")) or 0.0) > 0.0 and _certified(w):
            who = "the band check" if key[1] == TIGHT else "R2"
            w["r3"] = True
            w["why"] = (w.get("why") or "") + (f"; after: {who} grades an unconverged profile point again "
                                               f"({g.get('id')}): done, noted (R3, {R1_READING}"
                                               + ("; after a stalled reference, STALL_RULE" if w.get("end") == "stalled"
                                                  else "") + ")")
    for tg in sorted(ext.targets - found, key=str):
        tid = f"{tg[0]}:{'?' if tg[2] is None else tg[2]}@{tg[1]}"
        end, why = _unprofiled_end(rec, tg, inside)
        out.append(_world(tid, "certified_reference", end, why, world=tg[0], setting=tg[1], magnitude=tg[2]))
    if not inside:
        out += _cr_points(ext, rec) + _new_cuts(rec, base, ext)
    return out


def _second_redecide(res, pend, rec1, base_rec, base_outcome, named, all_named, exp_raised, cap, go_on, decide_fn, r1,
                     gold, out, argv, tag, scope, notes):
    """R1, departure 12: continued_fit's second re-decide, when the first re-decide's own outcome rests on new
    unconverged graded profile points (``pend``: _redecide_points' CR_PENDING worlds) and every other world the line
    counts finished. The same decide in the same process, with the same overrides and continuation (a ContinuedFit of
    the same worlds and cap, whose account starts where this replay ends), and certified_reference's extension on those
    points (each from its point in the first re-decide, found by its index and checked by its chi2), drawing on that
    account. ``res`` takes the second re-decide's record, command, account, replay and worlds (its own continued
    reading, the reference fits, and the first re-decide's points, listed); the first's are kept as first_record,
    first_command and first_account. True when the second re-decide's own state decides the line (no record, ERROR,
    R4: ``res`` holds its status)."""
    targets = [(w["world"], w["setting"], w["magnitude"]) for w in pend]
    starts = {(w["world"], w["setting"], w["magnitude"]): dict(point=w.get("index"), chi2=w.get("chi2"), id=w["id"],
                                                               at=w.get("at"), kind=w.get("kind")) for w in pend}
    out2 = os.path.join(out, "certified_reference")
    ext2 = ContinuedFit(named, cap, all_named=all_named)
    cr2 = CertifiedReference(targets, None, starts=starts, account=ext2)
    with contextlib.ExitStack() as stack:
        stack.enter_context(overridden(continued_fit_overrides(margin_dependent=exp_raised)))
        stack.enter_context(ext2.installed())
        stack.enter_context(cr2.installed())
        rec2, cmd2 = decide_fn(r1, gold, out2, argv, tag + "|certified_reference", scope)
    first = [dict(w, counts=False, end=LISTED, first_redecide=True, listed_as="the first re-decide's, certified in "
                  "the second", why=w["why"] + "; certified_reference ran on it in the second re-decide")
             for w in pend]
    res.update(first_record=os.path.join(out, "decision.json").replace("\\", "/"), first_command=res.get("command"),
               first_account=res.get("account"), rec=rec2, command=cmd2, account=ext2.account,
               record_path=os.path.join(out2, "decision.json").replace("\\", "/"),
               second_redecide=dict(targets=[f"{t[0]}:{t[2]}@{t[1]}" for t in targets],
                                    record=os.path.join(out2, "decision.json").replace("\\", "/")))
    res["overrides"].append(_cr_override(cr2, cap, inside=True))
    st, why = decide_status(rec2)
    if st is not None:
        res.update(status=st, note=f"the second re-decide (certified_reference inside the account): {why}",
                   worlds=[w for w in res["worlds"] if w not in pend] + first)
        return True
    res["replay"] = replay_check(base_rec, rec2, go_on=go_on, notes=notes) + [
        f"the second re-decide against the first: {d}" for d in replay_check(rec1, rec2, go_on=(), notes=notes)]
    if ext2.account is None:
        res["replay"].append("the second re-decide made no continuation: the account never started")
    res["worlds"] = (continued_reading(rec2, base_rec, base_outcome, exp_raised=exp_raised, cr=cr2)
                     + _cr_worlds(cr2, rec2, inside=True) + first)
    return False


def _record_chi2(base, w):
    """The record's own chi2 of a world the line names (its 'before'), where the record has it."""
    role, wid = w.get("role", ""), w.get("id")
    if role.startswith("continued") or role in (R_CONTINUED, R_NOT_REACHED):
        for x in (base.get("continued_fits") or {}).get("worlds") or []:
            if x.get("id") == wid:
                return x.get("chi2")
        for x in base.get("hypotheses") or []:  # a record without the continuation: the full pass's fit
            if x.get("id") == wid and x.get("mode") == "full":
                return x.get("chi2")
        return w.get("chi2_full_pass")
    if role in FULL_PASS_ROLES:
        return (_world_entry(base, wid) or {}).get("chi2")
    if role in ("band refit", R_TIGHT, R_BAND_REFIT):
        for x in (base.get("band_check") or {}).get("refits") or []:
            if x.get("id") == hyd_id(wid):
                return x.get("chi2")
    if role.startswith("expected") or role in (R_COMP, R_UNRES, R_BAND_COMP, R_BAND_UNRES, R_TWIN):
        exps = [base.get("expected_dchi2"), (base.get("band_check") or {}).get("expected_dchi2")]
        for e in (x for exp in exps for x in (exp or {}).get("entries") or []):
            if e.get("id") == wid:
                return e.get("dchi2")
    if role == R_REDECIDE_POINT:
        for p in graded_points(base):
            if p["id"] == wid and p["setting"] == w.get("setting"):
                return p["chi2"]
    return None


# ----------------------------------------------------------------------------------------------------- lines


def check_line(line):
    """A line as precondition_read.py reads it (section 4.5): the problems found (empty: it reads)."""
    bad = []
    if not ID_RE.match(str(line.get("id"))):
        bad.append("id")
    if line.get("diagnostic") not in DIAGNOSTICS:
        bad.append("diagnostic")
    if line.get("attempt") not in (1, 2):
        bad.append("attempt")
    if line.get("status") not in STATUSES:
        bad.append("status")
    o = line.get("outcome")
    if line.get("status") == "done" and not (isinstance(o, dict) and o.get("decision") in OUTCOMES
                                             and isinstance(o.get("reasons"), list)):
        bad.append("outcome")
    if not isinstance(line.get("t_fit"), float):
        bad.append("t_fit")
    for k in ("version", "agentview_hash"):
        if not isinstance(line.get(k), str) or not line.get(k):
            bad.append(k)
    if not COMMIT_RE.match(str(line.get("commit") or "")):  # what precondition_read.py --expect-commit reads
        bad.append("commit")
    return bad


def read_lines(path):
    return _jsonl(path) if os.path.isfile(path) else []


def final_line(lines, item_id, diagnostic):
    ls = [x for x in lines if x.get("id") == item_id and x.get("diagnostic") == diagnostic]
    return max(ls, key=lambda x: int(x.get("attempt", 1))) if ls else None


def next_attempt(lines, item_id, diagnostic):
    """1 when the diagnostic has no line, 2 when its attempt 1 did not finish (unresolved or failed), else None."""
    ln = final_line(lines, item_id, diagnostic)
    if ln is None:
        return 1
    if int(ln.get("attempt", 1)) == 1 and ln.get("status") in ("unresolved", "failed"):
        return 2
    return None


@contextlib.contextmanager
def _locked(path, timeout_s=120.0):
    lock = path + ".lock"
    t0 = time.time()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.time() - t0 > timeout_s:
                raise RuntimeError(f"{lock} is held (a stale lock: remove it if no diagnostic runs)") from None
            time.sleep(0.2)
    try:
        yield
    finally:
        os.close(fd)
        os.remove(lock)


def append_line(path, line):
    """Append one line to diagnostics.jsonl under a lock; a second line for the same draw, diagnostic and attempt is
    refused."""
    bad = check_line(line)
    if bad:
        raise ValueError(f"the line does not read: {bad}")
    with _locked(path):
        for x in read_lines(path):
            if (x.get("id"), x.get("diagnostic"), x.get("attempt")) == (line["id"], line["diagnostic"],
                                                                         line["attempt"]):
                raise Refused(f"{path} holds a line for {line['id']} {line['diagnostic']} attempt {line['attempt']}")
        with open(path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(line, default=str) + "\n")


# ------------------------------------------------------------------------------------------------- commands


RUNNER_FILES = ("research/avmin_diagnostics.py", "research/avmin_harness.py", "research/avmin_regrade.py",
                "research/courtesy_run.py")
# the code a line's 'commit' must name besides agentview/ (H.code_provenance checks it; agentview_hash covers it): the
# runner's files, and opsim/, which the decide imports (agentview/model/build.py, nuisance.py, stationbatch.py,
# world.py, fit/classes.py) and agentview_hash does not cover
CODE_PATHS = RUNNER_FILES + ("opsim",)


def runner_changes(run=None):
    """The code paths (CODE_PATHS: the runner's files and opsim/) that differ from the checkout's commit, as git status
    names them ('' when none; 'unknown' when git cannot tell). ``run``: subprocess.run (a stand-in in the tests)."""
    import subprocess

    run = run or subprocess.run
    try:
        out = run(["git", "-C", H.ROOT, "status", "--porcelain", "--", *CODE_PATHS], capture_output=True, text=True,
                  check=True).stdout
    except Exception:  # noqa: BLE001
        return "unknown"
    # each line 'XY path': the status columns may start with a space, so the output is not stripped first
    return ", ".join(x[3:] for x in out.splitlines() if x.strip())


def same_commit(a, b):
    """Whether two git commit names are the same commit: hex, at least 7 characters, one a prefix of the other
    (precondition_read.same_commit)."""
    a, b = str(a or "").strip().lower(), str(b or "").strip().lower()
    return bool(COMMIT_RE.match(a) and COMMIT_RE.match(b)) and (a.startswith(b) or b.startswith(a))


def not_applicable(diagnostic, rec, decision, reasons):
    """Why ``diagnostic`` does not apply to a record's outcome (section 4.3's 'Applies when', precondition_read's
    rule), or '' when it applies."""
    if diagnostic == "continued_fit":
        return "" if resting_on(rec, decision, reasons) else "its outcome rests on no world that did not converge"
    if diagnostic == "certified_reference":
        return "" if cr_targets(rec, decision, reasons) else ("no R2m on an undecided or uncertified interval, and no "
                                                             "graded profile point that did not converge")
    pr = rec.get("pair_rule") or {}
    if pr.get("fit_pairs") is True and rec.get("pairs_option", "auto") != "all" and rec.get("screened"):
        return ""
    return "its pair stage did not run under the pair rule, or its screen left no pair unfitted (K4)"


def cmd_run(a, decide_fn=None, run_avmin=None):
    dev = bool(a.dev)
    check_name(a.name, dev)
    k = check_id(a.id, dev)
    attempt = int(a.attempt)
    cap = cap_s(a.diagnostic, attempt)
    t_fit = float(a.t_fit)
    root = out_root(a.name)
    lines_path = os.path.join(root, LINES)
    lines = read_lines(lines_path)
    if any((x.get("id"), x.get("diagnostic"), x.get("attempt")) == (a.id, a.diagnostic, attempt) for x in lines):
        print(f"{a.id} {a.diagnostic} attempt {attempt}: its line is written already", flush=True)
        return 0
    if attempt == 2 and next_attempt(lines, a.id, a.diagnostic) != 2:
        raise Refused(f"{a.id} {a.diagnostic}: attempt 2 runs only after attempt 1 did not finish (unresolved or "
                      "failed)")
    runs = find_run_of(a.runs, a.id, dev)
    row, base, base_path, rerun_line = load_base(runs, a.id, a.rerun_outcomes, t_fit)
    r1 = bundle_dir(k, dev)
    bad = check_bundle(r1, base)
    if bad:
        raise Refused(f"{a.id}: {r1} is not the bundle the record read: {bad[:5]}")
    bad = check_gold(row, base)
    if bad:
        raise Refused(f"{a.id}: the record's gold is not the results row's ({bad})")
    from agentview.decide.pipeline import agentview_hash

    if decide_fn is None and run_avmin is None and H.code_provenance()["agentview_dirty"]:
        raise Refused("agentview/ has uncommitted changes: the diagnostics run at the frozen commit only")
    commit = H.git_head()
    if not COMMIT_RE.match(str(commit or "")):
        raise Refused(f"no git commit for the checkout ({commit!r}): the line's 'commit' names the runner's code")
    runner_dirty = runner_changes() if decide_fn is None and run_avmin is None else ""
    if runner_dirty and not dev:
        raise Refused(f"the runner or opsim/ has uncommitted changes ({runner_dirty}): the line's 'commit' would not "
                      "name its code")
    if attempt == 2 and not dev:  # the rerun is attempt 1's procedure with the cap doubled: the same code and T_fit
        prev = next((x for x in lines if (x.get("id"), x.get("diagnostic"), x.get("attempt")) == (a.id, a.diagnostic,
                                                                                                    1)), {})
        if not same_commit(prev.get("commit"), commit) or _num(prev.get("t_fit")) != t_fit:
            raise Refused(f"{a.id} {a.diagnostic}: attempt 1 ran at commit {prev.get('commit')!r}, T_fit "
                          f"{prev.get('t_fit')}; attempt 2 runs at the same commit and T_fit only (here {commit}, "
                          f"{t_fit})")
    hv = agentview_hash()
    if not dev and base.get("agentview_hash") != hv:
        raise Refused(f"{a.id}: the record's agentview_hash {base.get('agentview_hash')} is not this tree's {hv}: the "
                      "diagnostics run at the frozen commit")
    dec, reasons, how = outcome_at(base, t_fit)
    if dec == "NEEDS_RERUN":
        raise Refused(f"{a.id}: at T_fit {t_fit} the record needs a rerun (section 2.5 step 2): pass its record with "
                      "--rerun-outcomes")
    if dec not in READ:
        raise Refused(f"{a.id}: its outcome at T_fit {t_fit} is {dec}, not a read outcome {READ}")
    why_not = not_applicable(a.diagnostic, base, dec, reasons)
    if why_not:
        raise Refused(f"{a.id} {a.diagnostic}: does not apply to its outcome at T_fit {t_fit} ({why_not})")
    out = line_folder(a.name, a.id, a.diagnostic, attempt)
    if os.path.isdir(out):
        shutil.rmtree(out)  # an attempt that stopped before its line was written runs again from its start
    os.makedirs(out)
    tag = f"diagnostic|{a.name}|{a.id}|{a.diagnostic}|a{attempt}"
    c0, started = time.process_time(), time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        res = run_diagnostic(a.diagnostic, attempt, base, row, r1, out, t_fit, tag, decide_fn, run_avmin)
    except Refused:
        raise
    except Exception as e:  # noqa: BLE001 - the diagnostic failed: recorded as such
        res = dict(status="failed", rec=None, worlds=[], overrides=[], command=None, replay=None,
                   note=f"the diagnostic raised {type(e).__name__}: {e}", traceback=traceback.format_exc())
    rec = res.get("rec")
    oc = None
    if rec is not None and rec.get("decision") in OUTCOMES:
        d2, r2, how2 = outcome_at(rec, t_fit)
        if d2 == "NEEDS_RERUN":
            res.update(status="failed", note=res.get("note", "") + f"; at T_fit {t_fit} the re-decide's record needs "
                                                                  "a rerun")
        else:
            oc = dict(decision=d2, reasons=[dict(rule=r.get("rule"), detail=r.get("detail")) if isinstance(r, dict)
                                            else dict(rule=r) for r in r2], how=how2)
    if res["status"] == "done" and oc is None:
        res.update(status="failed", note=res.get("note", "") + "; no outcome")
    import agentview

    runner_cpu = time.process_time() - c0
    decide_cpu = _num(((rec or {}).get("cost") or {}).get("cpu_s"))
    if a.diagnostic == "pairs_all":  # avmin_harness.run_avmin runs the decide in a subprocess: its CPU is the record's
        cpu_s = runner_cpu + (decide_cpu or 0.0)
        cpu_of = ("the runner process plus the decide's own CPU (decide_cpu_s, the record's cost.cpu_s): "
                  "avmin_harness.run_avmin runs the decide in a subprocess, which the runner's clock does not see"
                  + ("; no record: the runner's only" if decide_cpu is None else ""))
    else:
        cpu_s, cpu_of = runner_cpu, "the runner process, the re-decide(s) included (they run in it)"
    line = dict(id=a.id, diagnostic=a.diagnostic, attempt=attempt, status=res["status"], outcome=oc, t_fit=t_fit,
                version=(rec or {}).get("version") or agentview.__version__,
                agentview_hash=(rec or {}).get("agentview_hash") or hv, worlds=res.get("worlds") or [],
                note=res.get("note", ""), overrides=res.get("overrides") or [],
                record=(res.get("record_path") or os.path.join(out, "decision.json").replace("\\", "/"))
                if rec is not None else None,
                development=dev, commit=commit, k=k, run=a.name, applies=a.why,
                base=dict(record=os.path.abspath(base_path).replace("\\", "/"), decision=dec, reasons=_rules(reasons),
                          how=how, agentview_hash=base.get("agentview_hash"), version=base.get("version"),
                          rerun_commit=None if rerun_line is None else rerun_line.get("commit")),
                replay=dict(ok=not res.get("replay"), differences=res.get("replay"),
                            notes=res.get("replay_notes") or [])
                if res.get("replay") is not None else None,
                cap_cpu_s=cap, cap_what=CAP_WHAT[a.diagnostic], account=res.get("account"),
                cpu_s=cpu_s, cpu_of=cpu_of, runner_cpu_s=runner_cpu,
                decide_cpu_s=((rec or {}).get("cost") or {}).get("cpu_s"), command=res.get("command"),
                started=started, ended=time.strftime("%Y-%m-%d %H:%M:%S"))
    if res.get("second_redecide"):  # continued_fit's second re-decide (R1, departure 12): the first one's, kept
        line.update(second_redecide=res["second_redecide"], first_record=res.get("first_record"),
                    first_command=res.get("first_command"), first_account=res.get("first_account"))
    if dev:
        line["note"] = "DEVELOPMENT (the fresh block's A6 records; never a precondition result): " + line["note"]
        if base.get("agentview_hash") != hv:
            line["note"] += f"; the record's agentview_hash {str(base.get('agentview_hash'))[:12]} is not this tree's"
        if runner_dirty:
            line["note"] += (f"; the runner or opsim/ has uncommitted changes ({runner_dirty}): 'commit' does not name "
                             "its code")
    if res.get("traceback"):
        line["traceback"] = res["traceback"]
    with open(os.path.join(out, "line.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(line, fh, indent=1, default=str)
    append_line(lines_path, line)
    print(f"{a.id} {a.diagnostic} attempt {attempt}: {line['status']}"
          + (f" -> {oc['decision']} {_rules(oc['reasons'])}" if oc else "") + f" ({line['note']})", flush=True)
    return 0


def reading_rows(path):
    """The rows of a reading: precondition_read.py --json output ({rows: [...]}) or a list of rows, each with an id
    and 'applicable' ({diagnostic: why} or a list of diagnostics)."""
    data = _json(path)
    rows = data.get("rows") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise Refused(f"{path}: not precondition_read.py --json output, nor a list of rows")
    if isinstance(data, dict) and ("t_fit" not in data or "development" not in data):
        raise Refused(f"{path}: precondition_read.py --json output has 't_fit' and 'development'")
    out = []
    for r in rows:
        app = r.get("applicable") or {}
        if isinstance(app, list):
            app = {x: "" for x in app}
        out.append(dict(id=r.get("id"), applicable=dict(app), decision=r.get("decision")))
    return out, (data.get("t_fit") if isinstance(data, dict) else None), (
        data.get("development") if isinstance(data, dict) else None)


def jobs_for(a, rows, lines):
    """The courtesy runner's jobs (research/courtesy_run.py: {name, cmd, cwd, env}) for the applicable diagnostics of a
    reading that have no final line: attempt 1, or attempt 2 where attempt 1 did not finish."""
    dev = bool(a.dev)
    py = a.python or H.PY
    env = dict(PYTHONPATH=H.ROOT.replace("\\", "/"), GIT_OPTIONAL_LOCKS="0", OPENBLAS_NUM_THREADS="1",
               OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    jobs, skipped = [], []
    for r in rows:
        if not r["applicable"]:
            continue
        k = check_id(r["id"], dev)
        runs = a.cal if not dev else find_run_of(a.dev_runs, r["id"], dev=True)
        for diag, why in sorted(r["applicable"].items()):
            if diag not in DIAGNOSTICS:
                raise Refused(f"{r['id']}: diagnostic {diag!r} is not pre-registered")
            att = next_attempt(lines, r["id"], diag)
            if att is None:
                skipped.append(f"{r['id']} {diag}: final line written")
                continue
            cmd = [py, "-B", "-P", "research/avmin_diagnostics.py", "run", "--name", a.name, "--runs",
                   runs.replace("\\", "/"), "--id", r["id"], "--diagnostic", diag, "--attempt", str(att), "--t-fit",
                   repr(float(a.t_fit))]
            if a.rerun_outcomes:
                cmd += ["--rerun-outcomes", a.rerun_outcomes]
            if dev:
                cmd += ["--dev"]
            if why:
                cmd += ["--why", str(why)]
            jobs.append(dict(name=f"{a.name}-k{k}-{diag}-a{att}", cmd=cmd, cwd=H.ROOT.replace("\\", "/"),
                             env=dict(env)))
    return jobs, skipped


def cmd_jobs(a):
    dev = bool(a.dev)
    check_name(a.name, dev)
    if dev == (a.cal is not None) or (dev and not a.dev_runs):
        raise Refused("give --cal <calibration run> or --dev with --dev-runs <glob of the A6 run folders>")
    rows, t_read, dev_read = reading_rows(a.reading)
    if not dev and (t_read is None or dev_read is None):
        # section 2.5 step 4: the calibration's jobs come from the committed precondition_read.py --json output only
        raise Refused("a calibration reading is precondition_read.py --json output (its t_fit and development "
                      "fields); a hand list of rows is for --dev only")
    if t_read is not None and _num(t_read) != float(a.t_fit):
        raise Refused(f"the reading is at T_fit {t_read}, not {a.t_fit}")
    if dev_read is not None and bool(dev_read) != dev:
        raise Refused("a development reading needs --dev, and --dev a development reading")
    jobs_path = under_data(a.jobs_file or os.path.join(H.DATA, "jobs", f"{a.name}.json"))
    lines = read_lines(os.path.join(out_root(a.name), LINES))
    jobs, skipped = jobs_for(a, rows, lines)
    for s in skipped:
        print("skip:", s)
    if not jobs:
        print("no diagnostic is due")
        return 0
    from courtesy_run import check_jobs

    check_jobs(jobs)
    path = jobs_path
    if os.path.exists(path):
        raise Refused(f"{path} exists: give another --jobs-file")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(jobs, fh, indent=1)
    print(f"{len(jobs)} jobs -> {path}")
    for j in jobs:
        print(" ", j["name"])
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="one draw x diagnostic x attempt: the re-decide, its line appended")
    r.add_argument("--name", required=True, help="the diagnostics run (D:/worldparts-data/avmin/diagnostics/<name>)")
    r.add_argument("--runs", required=True, help="the run folder holding the record (or, with --dev, a glob)")
    r.add_argument("--id", required=True, help="cal/k<k> (or, with --dev, new/k<k>)")
    r.add_argument("--diagnostic", required=True, choices=DIAGNOSTICS)
    r.add_argument("--attempt", type=int, default=1, choices=(1, 2))
    r.add_argument("--t-fit", type=H.t_fit_arg, required=True, help="the calibrated T_fit")
    r.add_argument("--rerun-outcomes", default=None, help="section 4.5's rerun file (NEEDS_RERUN draws)")
    r.add_argument("--why", default="", help="why the diagnostic applies (precondition_read.py's applicable)")
    r.add_argument("--dev", action="store_true", help="development: the fresh block's A6 records (k13062-13121)")
    j = sub.add_parser("jobs", help="a courtesy-runner jobs file for the applicable diagnostics of a reading")
    j.add_argument("--name", required=True)
    j.add_argument("--reading", required=True, help="precondition_read.py --json output (or a list of rows)")
    j.add_argument("--cal", default=None, help="the calibration run folder")
    j.add_argument("--dev-runs", default=None, help="with --dev: a glob of the A6 run folders")
    j.add_argument("--t-fit", type=H.t_fit_arg, required=True)
    j.add_argument("--rerun-outcomes", default=None)
    j.add_argument("--jobs-file", default=None, help="default D:/worldparts-data/avmin/jobs/<name>.json")
    j.add_argument("--python", default=None, help="the interpreter the jobs run (default: this one)")
    j.add_argument("--dev", action="store_true")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    try:
        return cmd_run(a) if a.cmd == "run" else cmd_jobs(a)
    except Refused as e:
        print(f"avmin_diagnostics: refused: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
