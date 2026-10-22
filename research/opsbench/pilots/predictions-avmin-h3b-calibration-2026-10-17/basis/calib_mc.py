"""Simulation behind the intervals of PREDICTIONS-AVMIN-H3B-CALIBRATION.md (section 6). Standard library only.

It turns the author's per-draw probabilities (written in this file, each with its basis in the predictions file) into
expected counts and 80 % intervals. It reads no task, no draw and no AV-min output: the walk's plant types come from
the generator's stated probabilities (generators/train.py line 76, opsim/design.py line 382, generators/station.py
lines 207-216 and 336-355, opsim/design.py line 177), and the per-draw costs are the A6 run's (development block
k13062-13121, RESULTS-AVMIN-H3B-A6-2026-10-17 section 7), typed in below.

Revision of 2026-10-17 evening (before the A6 rerun; from the owner's decisions and three development smokes): the
default inputs ('v2') are those of the build of owner decisions (a) and (B) (AVMIN.md section 17k, 'The world R2
grades' and 'Continued fits'): rule (a) as before; (B)'s own continuation of the budget-stopped worlds (its rare
conversion of an R2b, its CPU); the chance that a diagnostic changes an outcome split into the continued-fit part and
the rest, the continued-fit part cut where the decide's own continuation already met the world (Q_STUCK, R_LEFT,
F_UNTOUCHED); the band check's extra CPU from the smokes; and a draw that rule (a) or (B) turns into an ACCEPT priced
as the rejection it was. '--inputs v1' reproduces the frozen output of the first version (options (b) and (a))
draw for draw, for the revision table.

Review of the revision (2026-10-17, late evening; the build at 8359d83, the diagnostics' runner at 837353a): the
default inputs ('v2') add the read outcomes that rest on a world the continued-fit diagnostic cannot finish under K5
as approved (P_NF: a graded profile point that ended by its profile's own rule, a threshold twin, a continuation that
crossed into another class or converged above its lowest round, an expected delta chi2 whose refit was not used, a
band check whose fits failed). Such an outcome is not cleared unless certified_reference or pairs_all changes it
(section 4.3 of the predictions file). (B)'s conversion of an R2b is the corrected product, 0.075. '--inputs draft'
reproduces the main block of the revision's draft (before its review) draw for draw.

Revision of 2026-10-18, for the owner's decisions of 2026-10-17 (about 22:30 EDT), as the diagnostics' runner builds
them at 69bab8b (research/avmin_diagnostics.py) with the reader precondition_read.py (sha256 553ff61b...): the default
inputs ('hybrid') are v2's with decision 1, the hybrid rule. The ends K5a names (a world stuck, a round that crossed, a
converged round not kept, a threshold twin, an expected delta chi2 refit not used) finish, so the part of P_NF they made
is gone. An R2b graded at an unconverged profile point below the best world goes to certified_reference (a free
reference fit from that point to convergence, then the frozen profile search from it and decide's rules): P_GP (the
outcome rests on such a point), F_CR (certified_reference finishes there, its rerun included) and C_CR (the decision
then changes) are judgments. P_NF_H holds the worlds continued_fit still cannot finish as built: a MARGIN_DEPENDENT's R2
graded point (which the runner at 837353a did not count, and the runner at 69bab8b counts, as the reader always did),
the band world graded at a profile point, the re-decide's own R2b at a new point, failed band fits and exceptions.
The hybrid changes no decide, and its read draws come from their own stream (Random(seed + 1)), so its decide-side
values (the decision mix, the censor marks, T_fit, the CPU) are v2's draw for draw. '--inputs v2' (K5 as approved, as
reviewed), 'k5a', 'draft' and 'v1' draw exactly as before, so every earlier column of section 6.5 can still be checked.

Revision of 2026-10-18 (later), for the owner's session's reading of decision 1 (R1-R6, 2026-10-18, about 01:50 EDT;
for the owner's dated confirmation), as the diagnostics' runner builds R1-R4 at fb814f2 with the reader
precondition_read.py (sha256 d0165a4f...): the default inputs ('reading') are the hybrid's, with R1 and R2. R1: every
unconverged graded profile point an outcome rests on is certified_reference's, so a MARGIN_DEPENDENT's R2 point joins
the primary-setting route (P_GP_R), and the band world graded at the second-answer band (not the tight best, not
converged) is a route of its own (P_GB); the R2b read from its reason's fields alone is no route (no record of this
build is such a record); the re-decide's own new points (certified_reference inside continued_fit's account, in a
second re-decide) are in P_NF_R where they do not finish. R2: a reference fit stuck at its first call is unmoved and
finishes, with no change (U_CR); one that falls and then sticks, or that its cap stops, does not (1 - F_CR - U_CR).
Each graded point of an outcome must finish. C_CR_R adds the MARGIN_DEPENDENT and the band route's change. P_NF_R
holds what no diagnostic can finish as built at fb814f2. The reading changes no decide, and its read draws come from
Random(seed + 1), as the hybrid's do, so its decide-side values are v2's draw for draw. The main block also draws the
hybrid's reads (from a second Random(seed + 1), so they are the hybrid run's draw for draw) and v2's (on the main
stream), and so reads the same calibrations three ways. '--inputs hybrid' prints basis/calib_mc.hybrid.out.txt as
before; with the hybrid's inputs (P_GB empty, U_CR 0) the reading draws exactly as the hybrid (a selftest, and two of
its sensitivity runs).

Review of that revision (2026-10-18): no input changes, and every earlier output line is printed as before (the
reading's output gains the three new runs' lines). Comments on C_CR_R (0.10 on R2m and R2a/R3 on any converged
reference, judged as mostly the band route) and on P_NF_R (MARGIN_DEPENDENT's 0.02 is new). Three sensitivity runs of
the reading are added before its last two (the hybrid's anchors), each for a point of the critic's on the model: the
band world graded's own U_CR at 0 (a stalled reference fit is rarely unmoved); an R2m target on half the R2m outcomes
whose reference fit finishes as a graded point's (F_CR + U_CR) in place of UNRESOLVED's 0.95; and an outcome whose
certified_reference did not finish traced at v2's rate in place of OTHER's (continued_fit and pairs_all can still
change it; an upper bound, which leaves every exclusion as it was). Their inputs (_read_r's u_cr_gb, p_mt and
cf_open) draw exactly as before when unset (a selftest).

Revision of 2026-10-18 (the final rules), for the owner's decisions of 2026-10-18 (about 07:15 EDT: STALL_RULE,
built in the diagnostics' runner at 46a5e82; and about 07:30 EDT: R1-R6 confirmed, the re-decided ACCEPT of afea064
among them): the default inputs ('final') are the reading's, with STALL_RULE. Inside certified_reference a call that
falls by less than CONV_DCHI2, or gives no decrease, ends the reference fit. A fit that ends less than CONV_DCHI2 below
its start is unmoved (R2: finished, no change; U_CR_F 0.25, where the reading's U_CR 0.20 held only a first call with
no decrease). One that fell further is 'stalled': its lowest reference is kept, the frozen profile runs from it and
the decide regrades, finished (S_CR 0.20), and it can change the decision as a converged reference can (C_CR_R). Only
a fit still falling by CONV_DCHI2 or more a call at its doubled cap, or one that fails, does not finish (1 - F_CR -
U_CR_F - S_CR, 0.05). P_NF_F is P_NF_R less the second re-decide's points that now finish and the new points a
stalled reference now covers. afea064's re-decided ACCEPT (an ACCEPT of continued_fit's re-decide graded at a new
unconverged point goes to certified_reference in a second re-decide, departure 12) is not in the main inputs, because
the model does not tell a change's direction; a sensitivity run sizes it (A_ACC, ACC_BACK). The final rules change no
decide, and their read draws come from Random(seed + 1), so their decide-side values are v2's draw for draw. The main
block also draws the reading's reads (from a third Random(seed + 1): the reading run's, draw for draw), the hybrid's and
v2's, and so reads the same calibrations four ways. '--inputs reading' prints basis/calib_mc.reading.out.txt as before;
with the reading's inputs (U_CR_F 0.20, S_CR 0, P_NF_R) the final rules draw exactly as the reading (a selftest, and
the last sensitivity run).

    python -I calib_mc.py [--sims 40000] [--seed 20261019] [--inputs final|reading|hybrid|v2|k5a|draft|v1] [--sens]
        [--part all|main|sens] [--sens-runs I:J]
    python -I calib_mc.py --selftest
"""

from __future__ import annotations

import argparse
import math
import random
import re
import sys

N = 30
START = 13500
END = 13999
IN_SCOPE_J = (0, 2, 3, 6)
GRID = (1.25, 1.5, 2.0, 3.0)
RATE = 0.05
TYPES = ("station, every pump on a drive", "station, mixed", "station, every pump DOL", "DOL train, fixed",
         "DOL train, valve_flow")
OUTSIDE = ("trim", "strainer", "low_level", "check_valve")
INSIDE = ("worn_pump", "running_slow", "throttled_valve", "pipe_scaling", "leak")

# outcome categories before R1: ACC, R2m, R2b, TIE (R2a or R3), MD, BD. Probabilities by draw kind (option (b),
# as built). Each row sums to 1. The basis of each row is in the predictions file, section 6.1.
P_B = {
    "station_single_trim": dict(ACC=0.15, R2m=0.35, R2b=0.15, TIE=0.10, MD=0.10, BD=0.15),
    "station_single_strainer": dict(ACC=0.75, R2m=0.00, R2b=0.10, TIE=0.00, MD=0.075, BD=0.075),
    "station_single_check_valve": dict(ACC=0.80, R2m=0.04, R2b=0.08, TIE=0.00, MD=0.04, BD=0.04),
    "station_single_low_level": dict(ACC=0.50, R2m=0.05, R2b=0.05, TIE=0.15, MD=0.20, BD=0.05),
    "station_double": dict(ACC=0.46, R2m=0.22, R2b=0.13, TIE=0.04, MD=0.10, BD=0.05),
    "train_fixed_nofault": dict(ACC=0.30, R2m=0.00, R2b=0.00, TIE=0.325, MD=0.325, BD=0.05),
    "train_fixed_single": dict(ACC=0.50, R2m=0.00, R2b=0.30, TIE=0.05, MD=0.08, BD=0.07),
    "train_valve_nofault": dict(ACC=0.78, R2m=0.00, R2b=0.00, TIE=0.05, MD=0.12, BD=0.05),
    "train_valve_single": dict(ACC=0.60, R2m=0.00, R2b=0.25, TIE=0.03, MD=0.07, BD=0.05),
}
# option (a): R2b grades the lowest world of the best world's class the decide found. An R2b of option (b) becomes
# an ACCEPT with this probability, or an R2m with the next (k13075's pattern: 1 of A6's 3 R2b-bearing rejections)
OPT_A_R2B_TO_ACC = 0.25
OPT_A_R2B_TO_R2M = 0.05
# the chance that a pre-registered diagnostic changes an outcome of this category (it then traces to a known defect)
TRACE_B = dict(R2m=0.28, R2b=0.38, TIE=0.12, MD=0.45, BD=0.35, R1=0.40, NEWC=0.80, NEW=1.0)
TRACE_A = dict(TRACE_B, R2b=0.28)
# ---- v2 (revision of 2026-10-17 evening): the build of owner decisions (a) and (B) ----
# (B): the decide's own continuation turns an R2b (that rule (a) left) into an ACCEPT with this probability: the share
# of continued worlds not stuck (1 - Q_STUCK, 0.25) x the chance such a world then converges inside the tol (0.3,
# judgment) x the share of R2b resting on an unconverged best world (A6: 4 of 4 R2b-bearing outcomes carried F4's
# flag, k13075, 13088, 13114, 13115) = 0.075. The smokes: 0 of 2. The revision's draft used 0.05 ('4 of 6': the 6 were
# A6's REJECTs with a budget-stopped best world, not its R2b-bearing outcomes); OPT_B_DRAFT keeps it for --inputs draft
OPT_B_R2B_TO_ACC = 0.075
OPT_B_DRAFT = 0.05
# the chance a diagnostic changes an outcome, split: OTHER, by certified_reference and pairs_all, which (a) and (B) do
# not touch; the continued-fit part CF is the rest of TRACE_A (1 - (1 - TRACE_A) / (1 - OTHER)). Judgments
OTHER = dict(R2m=0.15, R2b=0.05, TIE=0.04, MD=0.10, BD=0.05, R1=0.25)
# the share of the continued-fit part that runs through worlds (B)'s continuation does not continue: the margin's
# expected delta chi2 refits (about half the MARGIN_DEPENDENTs rest on an upper bound), the band check's refits (on
# k13114 the band refit used its 4 rounds, still falling). Judgments (the graded profile points are P_NF's; under the
# hybrid, P_GP's and P_NF_H's)
F_UNTOUCHED = dict(R2m=0.2, R2b=0.2, TIE=0.2, MD=0.5, BD=0.5, R1=0.1)
# the share of the full-pass worlds that the decide's continuation finds stuck (a fresh Jacobian gives no decrease,
# or it stalls at once): 2 of 2 smoked (k13114 'no decrease', k13088 -0.01), (2 + 1) / (2 + 2) by Laplace's rule. A
# stuck world's diagnostic, the same procedure with raised caps, stalls too: finished (K5), so it cannot change it
Q_STUCK = 0.75
# of the continued-fit chance on a world that is not stuck, the share left after the decide's own rounds (at most 6,
# 1,200 CPU-s): the rest is settled in the decide (a change of the decision mix, not a trace). Judgment
R_LEFT = 0.5
# review of the revision (2026-10-17, late evening): the chance that a read outcome rests on a world the continued-fit
# diagnostic cannot finish under K5 as approved, as the runner at 837353a reads section 4.3 (avmin_diagnostics.py:
# status 'failed', the same on its rerun: not cleared): a graded profile point below the best world that did not
# converge (it ends by its profile's own rule, 'inside', 'far' or 'round cap', and the frozen code does not continue
# it), a threshold twin, a continuation that ends 'crossed' or 'converged, not kept', an expected delta chi2 entry
# whose refit was not used, a band check whose fits failed. Basis: the smokes' two R2b-bearing read outcomes (k13114,
# k13088) both graded at such a point ('inside'), as was k13075's ACCEPT; the band check graded a reference fit
# (converged, stalled) on both. Judgments. Such an outcome can still trace through certified_reference or pairs_all
# (OTHER); otherwise it is not cleared
P_NF = dict(R2m=0.15, R2b=0.70, TIE=0.20, MD=0.15, BD=0.35, R1=0.05)
# ---- hybrid (revision of 2026-10-18): owner decision 1 of 2026-10-17 (about 22:30 EDT), as built at 69bab8b ----
# P_GP: the chance a read outcome rests on an R2b graded at a profile point below the best world that did not converge
# (readings[<primary>].graded_world, below > 0): certified_reference's world under decision 1, no longer
# continued_fit's. R2b 0.65: the review's P_NF R2b 0.70 was this route (k13114's and k13088's R2b both rested on such a
# point, as k13075's did before rule (a) made it an ACCEPT); the 0.70 already allowed for best worlds that converge,
# and the 0.05 taken off is the share K5a now finishes (twins, crossings, refits not used). BAND_DEPENDENT 0.30: about
# half rest on an EN-band R2b.
# R2m 0.15: an R2m that also carries an R2b (A6: 1 of 4, k13115). R2a or R3 0.05. Judgments
P_GP = dict(R2m=0.15, R2b=0.65, TIE=0.05, MD=0.0, BD=0.30, R1=0.0)
# F_CR: the chance certified_reference finishes on such a point (its reference fit converges within 900 CPU-s, or on the
# rerun's 1,800; a profile from it that is uncertified again is done, decision 3b). On the smokes no profile of the
# primary reading made a reference fit (each stopped on the margin stop), so the fit from the graded point is the first
# free fit there; the band checks' reference fits on the same draws: 1 of 2 converged (k13114; k13088's stopped on its
# budget). A reference fit with no decrease fails (certified_reference has no K5a rule). Laplace on 1 of 2: judgment
F_CR = 0.5
# C_CR: once it finished, the chance the regraded R2 changes the decision (k13114's converged band reference fit, 12.89,
# stayed off the tol 11.3 +- 1.28 as its graded point 12.86 did; k13075's lower point moved its worn pump into the
# tol; the first version's R2b rate under option (a) was 0.28). On an R2m or R2a/R3 that also carries an R2b the other
# rule stands: 0 (their own chance is in OTHER). Judgments; shifted by the shared trace shift
C_CR = dict(R2m=0.0, R2b=0.30, TIE=0.0, MD=0.0, BD=0.30, R1=0.0)
# P_NF_H: the chance a read outcome rests on a world continued_fit cannot finish under the hybrid, as the runner at
# 69bab8b reads it (status 'failed' on both attempts: not cleared unless another diagnostic traces it): a
# MARGIN_DEPENDENT's R2 graded at an unconverged profile point below the best world (it ends 'inside' by construction
# and is not continued: R2 graded such a point on 3 of 3 smoked draws, Laplace 0.8, on best worlds unconverged on about
# two thirds at this build: 0.53, so 0.50; the runner at 837353a did not count it, so P_NF's MD 0.15 did not hold it);
# the band world graded at a profile point that is not a reference fit (0 of 2 smoked band checks: both graded
# reference fits); the re-decide's own R2b at a new unconverged point (the runner's departure 12, only where a world is
# not stuck); a REJECT whose re-decide is MARGIN_DEPENDENT on an entry at the frozen cap (departure 11); band fits that
# failed; an exception. Judgments
P_NF_H = dict(R2m=0.10, R2b=0.15, TIE=0.10, MD=0.50, BD=0.15, R1=0.02)
# ---- reading (revision of 2026-10-18, later): the owner's session's reading of decision 1, R1-R2, as built at
# fb814f2 (for the owner's dated confirmation) ----
# P_GP_R: the primary-setting graded point (R1): an R2b's graded_world below the best world, not converged (P_GP, as
# the hybrid), and a MARGIN_DEPENDENT's R2 point (graded_world below the best world, not converged): MD 0.50, the
# hybrid's P_NF_H MD, which was this point (R2 graded such a point on 3 of 3 smoked draws, Laplace 0.8, on best worlds
# unconverged on about two thirds: 0.53, so 0.50). The R2b read from its reason's fields alone: no route (no record of
# this build is such a record). Judgments
P_GP_R = dict(P_GP, MD=0.50)
# P_GB: the band world graded (R1), at the second-answer band, when it is not the tight best and did not converge (a
# profile point at the band, or a reference fit that stalled), on a REJECT or BAND_DEPENDENT whose band check ran:
# 1 of 2 smoked band checks graded one (k13088's point 9, a stalled reference fit; k13114's was a converged reference
# fit), Laplace 0.5 a check. A BAND_DEPENDENT has a check, and its incomplete case 'R3 at the band with a lower band
# world' grades one by construction: 0.50. A REJECT's check runs on about 8 of 10 R2 and R3 rejections: 0.4, shaded
# to 0.30 for R2b (k13114's surviving check graded a converged one) and 0.25 for R2m and R2a/R3. MARGIN_DEPENDENT and
# R1 have no band check. Under the hybrid as built such a world was continued_fit's (a stalled reference fit finished
# by stalling again, K5; a profile point did not, in P_NF_H); under R1 its reference fit must converge or be unmoved.
# Independent of P_GP_R (k13088 rested on both). Judgments
P_GB = dict(R2m=0.25, R2b=0.30, TIE=0.25, MD=0.0, BD=0.50, R1=0.0)
# U_CR (R2): the chance a reference fit from a graded point is stuck at its first call ('no decrease' from where it
# started): unmoved, finished, the frozen profile stands, no change. Of the four first calls from such worlds on the
# smokes ((B)'s continuations of the two best worlds and the two band reference fits) one gave no decrease (k13114's
# continuation; k13088's fell 0.01 and stalled; one band reference fit converged, one stopped on its budget); a free
# fit adds the magnitude's direction that the graded points' own refits (magnitude held) lacked, and two of the three
# graded points were still falling when their budget stopped them. Judgment: 0.20 of the half that does not converge
# (F_CR 0.5, kept). The other 0.30 falls and then sticks (failed since fb814f2), runs into its cap after the rerun
# (unresolved), or fails
U_CR = 0.20
# C_CR_R: once every graded point finished and a reference converged, the chance the decision changes: the hybrid's
# R2b and BAND_DEPENDENT 0.30; MARGIN_DEPENDENT 0.30 (the regraded R2 now fails: a REJECT); R2m and R2a/R3 0.10 on any
# converged reference (_read_r's conv_any, the primary-setting point's too, where the other rule stands), judged as
# mostly the band route (a certified band reference after which the band check no longer survives): a third of the
# R2b's. Judgments; shifted by the shared trace shift
C_CR_R = dict(C_CR, R2m=0.10, TIE=0.10, MD=0.30)
# P_NF_R: what no diagnostic can finish as built at fb814f2 (failed on both attempts: not cleared unless another
# diagnostic traces it): a REJECT whose re-decide is MARGIN_DEPENDENT on an entry at the frozen cap (departure 11);
# band fits that failed; an exception or a replay that differs; the second re-decide's new points that do not finish
# (R1's last item: new points arise only where a world is not stuck, and finish with F_CR + U_CR); and since fb814f2 a
# new graded point that no certified reference covers, and a band target not profiled while its check rests on it.
# The hybrid's P_NF_H less its graded points (MD 0.50, and the band world graded's share of the other kinds), which
# are now P_GP_R's and P_GB's. MARGIN_DEPENDENT's 0.02 is new (P_NF_H's MD 0.50 was its graded point alone): an
# exception, a replay that differs, the second re-decide's points. Judgments
P_NF_R = dict(R2m=0.01, R2b=0.05, TIE=0.02, MD=0.02, BD=0.05, R1=0.02)
# ---- final rules (revision of 2026-10-18): the owner's decisions of 2026-10-18, STALL_RULE as built at 46a5e82, with
# R1-R6 confirmed ----
# U_CR_F (R2 under STALL_RULE): the chance a reference fit from a graded point ends less than CONV_DCHI2 below where it
# started (its first call gives no decrease, or falls by less than CONV_DCHI2): unmoved, finished, the frozen profile
# stands, no change. The reading's U_CR 0.20 held only a first call with no decrease (1 of the 4 smoked first calls,
# k13114's continuation); under STALL_RULE k13088's continuation (-0.01, then a stall) is unmoved too: 2 of 4. Shaded
# as before for the magnitude's direction a free fit adds (two of the three graded points were still falling when
# their budget stopped them). Judgment: 0.25
U_CR_F = 0.25
# S_CR (STALL_RULE): the chance a reference fit falls by CONV_DCHI2 or more and then stalls (a call falling by less
# than CONV_DCHI2) or sticks (no decrease): 'stalled', its lowest reference kept (not converged), the frozen profile
# runs from it and the decide regrades: finished, noted, whether or not that profile certifies. This is most of the
# reading's 0.30 that did not finish (a fall and then a stick, failed at fb814f2; a slow fall to the cap, unresolved).
# A stalled reference can change the decision as a converged one can (C_CR_R: R2, or the band check, grades the lowest
# world the profile from it finds). Judgment: 0.20. What is left, 1 - F_CR - U_CR_F - S_CR = 0.05, does not finish: a
# fit still falling by CONV_DCHI2 or more a call at its doubled cap (1,800 CPU-s), or an exception inside it
S_CR = 0.20
# P_NF_F: P_NF_R less the parts STALL_RULE moves: the second re-decide's new points (R1's last item) now finish with
# F_CR + U_CR_F + S_CR (0.95) in place of F_CR + U_CR (0.70), and a new graded point at the setting of a stalled
# reference is R3's (done), not failed. About 0.01 comes off the kinds whose re-decide grades new points most (an
# R2b's, a MARGIN_DEPENDENT's R2 point, the band world graded); R2m, R2a/R3 and R1 are kept. Judgments
P_NF_F = dict(P_NF_R, R2b=0.04, MD=0.01, BD=0.04)
# afea064 (departure 12, under R1 as confirmed): an ACCEPT of continued_fit's re-decide graded at a new unconverged
# profile point below its best world goes to certified_reference in a second re-decide, where it was taken at face
# value. Not in the main inputs (the model does not tell a change's direction); one sensitivity run sizes it. A_ACC:
# the share of continued_fit's changes that end in such an ACCEPT: half of an R2b's (its change is to an ACCEPT, and R2
# graded an unconverged profile point on 3 of 3 smoked draws, on best worlds unconverged on about two thirds), a
# quarter of a MARGIN_DEPENDENT's, BAND_DEPENDENT's or R1's (about half their changes are to an ACCEPT), 0.10 of an
# R2m's or R2a/R3's (the other rule must go too). ACC_BACK: once the reference converged or stalled, the chance the
# regrade brings the decision back to the read outcome's (judged as C_CR's R2b, 0.30). Such a change is kept with
# F_CR (1 - ACC_BACK) + U_CR_F + S_CR (1 - ACC_BACK) = 0.74; the rest is lost, 0.21 to an outcome that stands (cleared)
# and 0.05 to one not cleared (that 0.05 is not modelled: about 0.005 outcomes). Judgments
A_ACC = dict(R2m=0.10, R2b=0.50, TIE=0.10, MD=0.25, BD=0.25, R1=0.25)
ACC_BACK = 0.30


def trace_v2(q_stuck=Q_STUCK, r_left=R_LEFT, other=None, f_untouched=None):
    """The v2 trace probabilities: OTHER's part unchanged; the continued-fit part times F_UNTOUCHED + (1 -
    F_UNTOUCHED) x (1 - Q_STUCK) x R_LEFT. With q_stuck 0 and r_left 1 it gives TRACE_A back."""
    other = OTHER if other is None else other
    fu = F_UNTOUCHED if f_untouched is None else f_untouched
    out = dict(TRACE_A)
    for c, o in other.items():
        cf = 1.0 - (1.0 - TRACE_A[c]) / (1.0 - o)
        out[c] = 1.0 - (1.0 - o) * (1.0 - cf * (fu[c] + (1.0 - fu[c]) * (1.0 - q_stuck) * r_left))
    return out


def trace_acc(a_acc=None, back=ACC_BACK, f_cr=F_CR, u_cr=U_CR_F, s_cr=S_CR):
    """trace_v2 with afea064's re-decided ACCEPT (the final rules' sensitivity run): of the continued-fit part of each
    rate (trace_v2 against OTHER), the share A_ACC ends in an ACCEPT graded at a new unconverged point, and of that
    share 1 - [f_cr (1 - back) + u_cr + s_cr (1 - back)] is lost. OTHER's part is unchanged; with a_acc 0 it gives
    trace_v2 back."""
    a_acc = A_ACC if a_acc is None else a_acc
    keep = f_cr * (1.0 - back) + u_cr + s_cr * (1.0 - back)
    out = trace_v2()
    for c, o in OTHER.items():
        cf = 1.0 - (1.0 - out[c]) / (1.0 - o)
        out[c] = 1.0 - (1.0 - o) * (1.0 - cf * (1.0 - a_acc.get(c, 0.0) * (1.0 - keep)))
    return out


# (B)'s CPU: a draw has a full-pass world stopped on its budget with P_CONT (A6: 15 of 20 best worlds), 1 or 2 such
# worlds; a stuck world costs CONT_STUCK_S (the smokes: 6 and 11 CPU-s), another log-uniform on CONT_RANGE_S (AVMIN.md
# 17k: 25-1,000 CPU-s a world); a draw's stage at most 1,200 CPU-s plus one round (CONT_CAP_S)
P_CONT = 0.75
CONT_STUCK_S = 8.5
CONT_RANGE_S = (25.0, 1000.0)
CONT_CAP_S = 1300.0
# the band check's extra CPU per band-checked rejection against A6, resampled: the A6 fixes' smokes (+18, +28 on
# k13104, k13088 at cb6bfa8) and the (B) smokes' band checks at 9237e05 (+33 on k13088, +211 on k13114)
BAND_EXTRA_S = (18.0, 28.0, 33.0, 211.0)
UNRESOLVED = 0.05  # a diagnostic that does not finish after its one rerun (the outcome is then not cleared)
NEW_RATE = 0.01  # R0, ERROR or R4 on a supported draw, per draw (none in A6 or b6m)
CLUSTER = 0.10  # chance of one new defect class that hits one plant type
CLUSTER_HIT = 0.25  # share of that type's draws it hits
SHARED_SD = 0.50  # sd of the shared logit shift of every ACCEPT probability (critic of 2026-10-17: 0.4 was narrow)
TRACE_SD = 0.60  # sd of the shared logit shift of every trace probability (how often the diagnostics change outcomes)
CENSORED = dict(station=0.80, train=0.60)  # P(censored | ACCEPT): A6 6 of 7 on stations, 2 of 4 on trains
# chi2_nu: the bulk, and a misfit tail (A6: 0.829-1.136; none above 1.25 in A6 or b6m; FRESH2's first contact: two R1
# at 3.33 and 30.45, pair-screen misses fixed in build 4)
NU_MEAN, NU_SD = 0.99, 0.075
P_TAIL = dict(station_drive=0.02, station_dol=0.01, train_fixed=0.01, train_valve=0.035)
TAIL_SD = 0.7  # sd of the shared log factor on the tail rates
TAIL_LO, TAIL_HI = 1.15, 31.0  # a tail draw's chi2_nu, log-uniform (FRESH2's first-contact R1s: 3.33 and 30.45)
# A6 decide CPU-s (cost.cpu_s), by type and outcome (RESULTS-AVMIN-H3B-A6 sections 3 and 7)
COST = dict(station_acc=(560, 243, 185, 378, 268, 301, 150), station_rej=(767, 83, 1535, 847, 369, 486, 471, 1001),
            train_fixed_acc=(201, 373), train_fixed_rej=(1320,), train_valve=(1506, 1163))
COST_SD = 0.25  # per-draw log noise around a resampled A6 cost
COST_SHARED_SD = 0.15  # shared log factor (code, contention)
BAND_FIX_S = 25.0  # the A6 fixes' extra band refits per band-checked rejection (smoke: +18 to +28 CPU-s)
R1_PAIR_FACTOR = 1.8  # a draw no single fits (chi2_nu above the search's T_FIT 1.5) runs the pair stage
BUDGET_S = 2700.0
WALK_S = 8.0  # drawing an in-scope slot (the walk draws every one, drive trains too)
ITEM_S = 10.0  # rendering and harness work per counted draw


def walk(rng):
    """One calibration walk from the generator's probabilities: (counted draws, slots walked, k_last)."""
    counted, slots, k_last = [], 0, None
    for k in range(START, END + 1):
        if len(counted) >= N:
            break
        j = k % 8
        if j not in IN_SCOPE_J:
            continue
        slots += 1
        k_last = k
        if j in (0, 3):
            counted.append(station(rng, k, j))
        else:
            ctl = rng.choice(("fixed", "valve_flow", "vfd_flow"))
            drive = ctl == "vfd_flow" or rng.random() < 0.3
            if not drive:
                counted.append(dict(k=k, j=j, arch="train", ctl=ctl, fault=None if j == 6 else "single",
                                    type=TYPES[3] if ctl == "fixed" else TYPES[4]))
    return counted, slots, k_last


def station(rng, k, j):
    if j == 0:
        names = [rng.choice(OUTSIDE)]
    else:
        first = rng.choice(OUTSIDE + INSIDE)
        names = [first, rng.choice([n for n in OUTSIDE + INSIDE if n != first])]
    standby, vfd = "check_valve" in names, "running_slow" in names
    nu = rng.choice((2, 3)) if standby else rng.choice((1, 2, 2, 3))
    while True:
        drive = [True if (vfd and nu == 1) else rng.random() < 0.5 for _ in range(nu)]
        if not vfd or drive[0]:
            break
    t = TYPES[0] if all(drive) else (TYPES[2] if not any(drive) else TYPES[1])
    return dict(k=k, j=j, arch="station", names=names, drive=drive, type=t)


def kind_of(d):
    if d["arch"] == "station":
        return "station_double" if d["j"] == 3 else f"station_single_{d['names'][0]}"
    ctl = "fixed" if d["ctl"] == "fixed" else "valve"
    return f"train_{ctl}_{'nofault' if d['j'] == 6 else 'single'}"


def shifted(p, shift):
    """p moved by `shift` on the logit scale (p of 0 or 1 stays)."""
    if p <= 0.0 or p >= 1.0:
        return p
    return 1.0 / (1.0 + math.exp(-(math.log(p / (1 - p)) + shift)))


def draw_cat(rng, probs, shift):
    p_acc = 1.0 / (1.0 + math.exp(-(math.log(probs["ACC"] / (1 - probs["ACC"])) + shift)))
    rest = {c: v for c, v in probs.items() if c != "ACC"}
    tot = sum(rest.values())
    u = rng.random()
    if u < p_acc:
        return "ACC"
    u = (u - p_acc) / (1 - p_acc) * tot
    for c, v in rest.items():
        if u < v:
            return c
        u -= v
    return list(rest)[-1]


def tfit_rule(nus):
    """The T_fit rule of the predictions file (section 3.1): the smallest grid value with at most floor(0.05 n) of the
    n finite chi2_nu above it; the cap (3) when none qualifies. Returns (T_fit, cap_binds)."""
    v = [x for x in nus if x is not None]
    allowed = int(math.floor(RATE * len(v) + 1e-9))
    for g in GRID:
        if sum(1 for x in v if x > g) <= allowed:
            return g, False
    return GRID[-1], True


def tail_key(d):
    if d["arch"] == "station":
        return "station_drive" if any(d["drive"]) else "station_dol"
    return "train_fixed" if d["ctl"] == "fixed" else "train_valve"


def one(rng, option, prm=None, rr=None, rr_h=None, rr_r=None):
    """One simulated calibration. ``option``: 'b' and 'a' are the first version's (v1, drawn exactly as it drew);
    'aB' is the revision's draft (before its review; --inputs draft, drawn exactly as it drew); 'aB2' is the build of
    owner decisions (a) and (B) as reviewed (v2); 'H' is the hybrid of owner decision 1 of 2026-10-17 as built at
    69bab8b (--inputs hybrid); 'R' is the owner's session's reading of decision 1 (R1-R2, 2026-10-18) as built at
    fb814f2 (--inputs reading); 'F' is the final rules (STALL_RULE, owner decision of 2026-10-18, as built at 46a5e82,
    with R1-R6 confirmed; --inputs final). ``prm``: overrides for the sensitivity runs (trace, cluster, trace_sd,
    tail_scale, q_stuck; for 'aB2', 'H', 'R' and 'F' p_nf and opt_b; for 'H', 'R' and 'F' p_gp, f_cr and c_cr; for 'R'
    and 'F' p_gb and u_cr, and the sensitivity runs' u_cr_gb, p_mt and cf_open, which _read_r describes; for 'F' s_cr,
    s_cr_gb and s_chg, and trace_r, the trace rates of its own reads only). With p_nf empty and opt_b 0.05, 'aB2' draws as 'aB'; with p_gp empty, p_nf P_NF and ``rr``
    None, 'H' draws as 'aB2'; with p_gp P_GP, p_gb empty, u_cr 0, c_cr C_CR and p_nf P_NF_H, 'R' draws as 'H'; with u_cr
    U_CR, s_cr 0 and p_nf P_NF_R, 'F' draws as 'R'. ``rr`` ('H', 'R' and 'F'): the stream of the read draws (the
    outcomes the precondition reads); None: ``rng`` itself. The main and sensitivity runs pass their own stream,
    Random(seed + 1), so the decide-side draws (decisions, censor marks, CPU) of 'H', 'R' and 'F' are v2's draw for
    draw. ``rr_h`` ('R' and 'F'): a stream for the hybrid's own reads drawn alongside (the main run passes a second
    Random(seed + 1), so they are the hybrid run's draw for draw: the paired comparison). ``rr_r`` ('F' only): a stream
    for the reading's own reads drawn alongside (a third Random(seed + 1): the reading run's, draw for draw)."""
    prm = prm or {}
    v2 = option in ("aB", "aB2", "H", "R", "F")
    p_nf = (prm.get("p_nf", P_NF) if option == "aB2" else (prm.get("p_nf", P_NF_H) if option == "H" else (
        prm.get("p_nf", P_NF_R) if option == "R" else (prm.get("p_nf", P_NF_F) if option == "F" else None)))) or None
    opt_b = prm.get("opt_b", OPT_B_R2B_TO_ACC if option in ("aB2", "H", "R", "F") else OPT_B_DRAFT)
    p_gp = prm.get("p_gp", P_GP) if option == "H" else (prm.get("p_gp", P_GP_R) if option in ("R", "F") else {})
    f_cr, c_cr = prm.get("f_cr", F_CR), prm.get("c_cr", C_CR_R if option in ("R", "F") else C_CR)
    p_gb, u_cr = prm.get("p_gb", P_GB), prm.get("u_cr", U_CR_F if option == "F" else U_CR)
    shift = rng.gauss(0.0, SHARED_SD)
    ftail = math.exp(rng.gauss(0.0, TAIL_SD)) * prm.get("tail_scale", 1.0)
    tshift = rng.gauss(0.0, prm.get("trace_sd", TRACE_SD))
    fcost = math.exp(rng.gauss(0.0, COST_SHARED_SD))
    cl_type = rng.choice(TYPES) if rng.random() < prm.get("cluster", CLUSTER) else None
    draws, slots, k_last = walk(rng)
    trace = prm.get("trace") or (trace_v2() if v2 else (TRACE_A if option == "a" else TRACE_B))
    for d in draws:
        cat = draw_cat(rng, P_B[kind_of(d)], shift)
        d["priced_as_rejection"] = False
        if option in ("a", "aB", "aB2", "H", "R", "F") and cat == "R2b":
            u = rng.random()
            cat = "ACC" if u < OPT_A_R2B_TO_ACC else ("R2m" if u < OPT_A_R2B_TO_ACC + OPT_A_R2B_TO_R2M else "R2b")
            d["priced_as_rejection"] = v2 and cat == "ACC"
        if v2 and cat == "R2b" and rng.random() < opt_b:
            cat, d["priced_as_rejection"] = "ACC", True
        if cl_type == d["type"] and rng.random() < CLUSTER_HIT:
            cat = "NEWC"
        nu = rng.gauss(NU_MEAN, NU_SD)
        if rng.random() < min(0.5, P_TAIL[tail_key(d)] * ftail):
            nu = TAIL_LO * math.exp(rng.random() * math.log(TAIL_HI / TAIL_LO))
        if rng.random() < NEW_RATE:
            cat, nu = "NEW", None
        d.update(cat=cat, nu=nu)
    t_fit, cap_binds = tfit_rule([d["nu"] for d in draws])
    cpu = slots * WALK_S
    for d in draws:
        if d["nu"] is not None and d["nu"] > t_fit:
            d["cat"] = "R1"
        if d["cat"] == "ACC":
            d["censored"] = rng.random() < CENSORED[d["arch"]]
        acc = d["cat"] == "ACC" and not (v2 and d["priced_as_rejection"])  # v2: k13075's smoke, 1,376 CPU-s
        if d["arch"] == "station":
            pool = COST["station_acc" if acc else "station_rej"]
        elif d["ctl"] == "fixed":
            pool = COST["train_fixed_acc" if acc else "train_fixed_rej"]
        else:
            pool = COST["train_valve"]
        c = rng.choice(pool) * math.exp(rng.gauss(0.0, COST_SD)) * fcost
        if d["nu"] is not None and d["nu"] > 1.5:
            c *= R1_PAIR_FACTOR
        if d["cat"] in ("R2m", "R2b", "TIE", "BD"):
            c += rng.choice(BAND_EXTRA_S) if v2 else BAND_FIX_S
        if v2 and rng.random() < P_CONT:  # (B)'s continuation of the budget-stopped full-pass worlds
            cc = 0.0
            for _ in range(rng.choice((1, 2))):
                if rng.random() < prm.get("q_stuck", Q_STUCK):
                    cc += CONT_STUCK_S
                else:
                    cc += CONT_RANGE_S[0] * math.exp(rng.random() * math.log(CONT_RANGE_S[1] / CONT_RANGE_S[0]))
            c += min(cc, CONT_CAP_S)
        if d["cat"] == "NEW" and rng.random() < 1 / 3:
            c = BUDGET_S  # an R4
        cpu += min(c, BUDGET_S + 900.0 + (CONT_CAP_S if v2 else 0.0)) + ITEM_S
        d["nf"], d["gp"], d["cr_fin"] = False, False, False
        if d["cat"] == "ACC":  # an ACCEPT is not read (priced as a rejection or not)
            d["traced"], d["unresolved"] = False, False
            d["v2_traced"], d["v2_unresolved"] = False, False
            d["h_traced"], d["h_unresolved"] = False, False
            d["r_traced"], d["r_unresolved"] = False, False
        elif option == "H":
            if rr is not None:
                # v2's own reads on the main stream (K5 as approved, v2's P_NF), so the decide-side draws stay v2's
                # draw for draw, and the same calibration is read both ways (the paired comparison)
                _, d["v2_traced"], d["v2_unresolved"] = _read_v2(d["cat"], rng, P_NF, trace, tshift)
            # the hybrid (owner decision 1 of 2026-10-17): nf, a world continued_fit cannot finish as built (P_NF_H);
            # gp, an R2b graded at an unconverged profile point, which certified_reference takes: it finishes with
            # F_CR, and then changes the decision with C_CR. An outcome on a world no diagnostic finishes traces only
            # through the other diagnostics (OTHER) or certified_reference's change; otherwise it is not cleared
            cat, r = d["cat"], (rr or rng)
            d["nf"] = bool(p_nf) and r.random() < p_nf.get(cat, 0.0)
            g = p_gp.get(cat, 0.0)
            d["gp"] = g > 0.0 and r.random() < g
            d["cr_fin"] = d["gp"] and r.random() < f_cr
            ccr = c_cr.get(cat, 0.0)
            chg = d["cr_fin"] and ccr > 0.0 and r.random() < shifted(ccr, tshift)
            if d["nf"] or (d["gp"] and not d["cr_fin"]):
                d["traced"] = chg or r.random() < shifted(OTHER[cat], tshift)
                d["unresolved"] = not d["traced"]
            else:
                d["traced"] = chg or r.random() < shifted(trace[cat], tshift)
                d["unresolved"] = (not d["traced"]) and cat not in ("NEW",) and r.random() < UNRESOLVED
        elif option == "R":
            if rr is not None:  # v2's own reads on the main stream, as 'H' draws them (the decide-side draws stay v2's)
                _, d["v2_traced"], d["v2_unresolved"] = _read_v2(d["cat"], rng, P_NF, trace, tshift)
            if rr_h is not None:  # the hybrid's own reads, on their own stream (the hybrid run's, draw for draw)
                h = _read_r(d["cat"], rr_h, P_NF_H, P_GP, {}, F_CR, 0.0, C_CR, trace, tshift)
                d["h_traced"], d["h_unresolved"] = h["traced"], h["unresolved"]
            d.update(_read_r(d["cat"], rr or rng, p_nf, p_gp, p_gb, f_cr, u_cr, c_cr, trace, tshift,
                             u_cr_gb=prm.get("u_cr_gb"), p_mt=prm.get("p_mt"), cf_open=prm.get("cf_open", False)))
        elif option == "F":
            # the final rules (STALL_RULE, owner decision of 2026-10-18): as the reading, with a stalled reference fit
            # finished (S_CR) and the reading's unmoved share widened to a fit that ends less than CONV_DCHI2 below
            # its start (U_CR_F); v2's, the hybrid's and the reading's own reads drawn alongside, each on its own stream
            if rr is not None:  # v2's own reads on the main stream, as 'H' and 'R' draw them
                _, d["v2_traced"], d["v2_unresolved"] = _read_v2(d["cat"], rng, P_NF, trace, tshift)
            if rr_h is not None:  # the hybrid's own reads (the hybrid run's, draw for draw)
                h = _read_r(d["cat"], rr_h, P_NF_H, P_GP, {}, F_CR, 0.0, C_CR, trace, tshift)
                d["h_traced"], d["h_unresolved"] = h["traced"], h["unresolved"]
            if rr_r is not None:  # the reading's own reads (the reading run's, draw for draw)
                q = _read_r(d["cat"], rr_r, P_NF_R, P_GP_R, P_GB, F_CR, U_CR, C_CR_R, trace, tshift)
                d["r_traced"], d["r_unresolved"] = q["traced"], q["unresolved"]
            # trace_r (sensitivity runs only): the final rules' own trace rates, where v2's reads drawn alongside on
            # the main stream keep ``trace``, so the decide-side draws stay the default's (afea064's run)
            d.update(_read_r(d["cat"], rr or rng, p_nf, p_gp, p_gb, f_cr, u_cr, c_cr, prm.get("trace_r", trace),
                             tshift, u_cr_gb=prm.get("u_cr_gb"), p_mt=prm.get("p_mt"),
                             cf_open=prm.get("cf_open", False), s_cr=prm.get("s_cr", S_CR), s_cr_gb=prm.get("s_cr_gb"),
                             s_chg=prm.get("s_chg", True)))
        else:
            # v1, the draft and v2: an outcome resting on a world the continued-fit diagnostic cannot finish under
            # K5 as approved (p_nf) traces only through certified_reference or pairs_all; otherwise it is not cleared
            d["nf"], d["traced"], d["unresolved"] = _read_v2(d["cat"], rng, p_nf, trace, tshift)
    verdict = _verdicts(draws, "traced", "unresolved")
    out = dict(draws=draws, slots=slots, k_last=k_last, t_fit=t_fit, cap_binds=cap_binds, cpu_h=cpu / 3600.0,
               verdict=verdict)
    if option in ("H", "R", "F") and rr is not None:
        out["verdict_v2"] = _verdicts(draws, "v2_traced", "v2_unresolved")
    if option in ("R", "F") and rr_h is not None:
        out["verdict_h"] = _verdicts(draws, "h_traced", "h_unresolved")
    if option == "F" and rr_r is not None:
        out["verdict_r"] = _verdicts(draws, "r_traced", "r_unresolved")
    return out


def _read_r(cat, r, p_nf, p_gp, p_gb, f_cr, u_cr, c_cr, trace, tshift, u_cr_gb=None, p_mt=None, cf_open=False,
            s_cr=0.0, s_cr_gb=None, s_chg=True):
    """One read outcome as the owner's session's reading of decision 1 (R1-R2, 2026-10-18) reads it, as built at
    fb814f2, drawn from ``r``: dict(nf, gp, cr_fin, pts, unm, traced, unresolved). nf: a world no diagnostic can finish
    (P_NF_R). gp: the outcome rests on an unconverged graded profile point (R1): the primary-setting route (p_gp) and
    the band world graded (p_gb), independent; pts: how many. Each point's reference fit converges (f_cr), is stuck at
    its first call (u_cr: unmoved, R2, finished with no change), or does not finish; cr_fin: every point finished.
    Once every point finished and a reference converged, the decision changes with c_cr. An outcome on a world no
    diagnostic finishes traces only through that change or OTHER, else it is not cleared; any other outcome traces at
    ``trace`` or through that change, and is not cleared after its rerun with UNRESOLVED. With p_gb empty and u_cr 0 it
    draws exactly as the hybrid ('H') draws from the same stream.

    Sensitivity runs only (review of the revision for R1-R6, 2026-10-18; the defaults draw exactly as before):
    ``u_cr_gb``, the band world graded's own U_CR (a stalled reference fit falls a little on its next call, so it is
    rarely unmoved); ``p_mt``, an R2m target of the outcome (its reference fit from the lowest point of its profile,
    where the frozen reference did not certify), which finishes as a graded point's does (f_cr + u_cr) and otherwise
    blocks the outcome as an unfinished graded point does, with no change of its own (that is OTHER's and trace's);
    ``cf_open``, an outcome whose certified_reference did not finish traces at ``trace`` instead of OTHER
    (continued_fit, which counts no graded point, and pairs_all can still finish and change it; certified_reference's
    own part is kept in that rate, so it is an upper bound). cf_open draws as many numbers as the default, so each
    outcome is traced or not cleared exactly when it was, and every exclusion is the default's.

    The final rules (STALL_RULE, owner decision of 2026-10-18; 'F'): ``s_cr``, the chance a point's reference fit fell
    by CONV_DCHI2 or more and then stalled or stuck ('stalled': finished, the frozen profile runs from its lowest
    reference and the decide regrades), drawn from the same number as converged and unmoved (converged below f_cr,
    unmoved in the next u_cr, stalled in the next s_cr), so s_cr 0 draws exactly as before; stl counts such points. A
    stalled reference can change the decision as a converged one can (``s_chg``; False: as an unmoved fit, no change).
    ``s_cr_gb``: the band world graded's own s_cr (sensitivity runs only), as ``u_cr_gb``. An R2m target (``p_mt``)
    finishes with f_cr + u_cr + s_cr."""
    out = dict(nf=bool(p_nf) and r.random() < p_nf.get(cat, 0.0), pts=0, unm=0, stl=0)
    fin, conv_any = True, False
    for route, p in (("on_gp", p_gp.get(cat, 0.0)), ("on_gb", p_gb.get(cat, 0.0))):
        out[route] = p > 0.0 and r.random() < p
        if out[route]:
            w = u_cr if u_cr_gb is None or route == "on_gp" else u_cr_gb
            s = s_cr if s_cr_gb is None or route == "on_gp" else s_cr_gb
            u = r.random()
            conv, unmoved = u < f_cr, f_cr <= u < f_cr + w
            stalled = s > 0.0 and f_cr + w <= u < f_cr + w + s
            out["pts"] += 1
            out["unm"] += unmoved
            out["stl"] += stalled
            fin, conv_any = fin and (conv or unmoved or stalled), conv_any or conv or (stalled and s_chg)
    out["gp"] = out["pts"] > 0
    mt_fin = True
    if p_mt:
        q = p_mt.get(cat, 0.0)
        out["on_mt"] = q > 0.0 and r.random() < q
        if out["on_mt"]:
            mt_fin = r.random() < f_cr + u_cr + s_cr
    out["cr_fin"] = out["gp"] and fin and mt_fin
    ccr = c_cr.get(cat, 0.0)
    chg = out["cr_fin"] and conv_any and ccr > 0.0 and r.random() < shifted(ccr, tshift)
    if out["nf"] or (out["gp"] and not fin) or not mt_fin:
        rate = trace[cat] if cf_open and not out["nf"] else OTHER[cat]
        out["traced"] = chg or r.random() < shifted(rate, tshift)
        out["unresolved"] = not out["traced"]
    else:
        out["traced"] = chg or r.random() < shifted(trace[cat], tshift)
        out["unresolved"] = (not out["traced"]) and cat not in ("NEW",) and r.random() < UNRESOLVED
    return out


def _read_v2(cat, rng, p_nf, trace, tshift):
    """One read outcome as v1, the draft and v2 read it (drawn exactly as they drew): (nf, traced, unresolved). With
    ``p_nf`` (v2), it rests on a world the continued-fit diagnostic cannot finish under K5 as approved with that
    chance: then only certified_reference or pairs_all (OTHER) can change it, and otherwise it is not cleared."""
    if p_nf and rng.random() < p_nf.get(cat, 0.0):
        traced = rng.random() < shifted(OTHER[cat], tshift)
        return True, traced, not traced
    traced = rng.random() < shifted(trace[cat], tshift)
    return False, traced, (not traced) and cat not in ("NEW",) and rng.random() < UNRESOLVED


def _verdicts(draws, tk, uk):
    """The verdict per plant type from each draw's traced (``tk``) and not-cleared (``uk``) fields."""
    verdict = {}
    for t in TYPES:
        ds = [d for d in draws if d["type"] == t]
        if not ds:
            verdict[t] = "NOT TESTED"
        elif any(d[tk] for d in ds):
            verdict[t] = "FAIL"
        elif any(d[uk] for d in ds):
            verdict[t] = "NOT CLEARED"
        else:
            verdict[t] = "PASS"
    return verdict


def shortest(values, cover=0.80):
    """The shortest whole-number range [lo, hi] holding at least `cover` of the values, and its coverage."""
    n = len(values)
    cnt = {}
    for v in values:
        cnt[v] = cnt.get(v, 0) + 1
    keys = sorted(cnt)
    best = None
    for i, lo in enumerate(keys):
        s = 0
        for hi in keys[i:]:
            s += cnt[hi]
            if s >= cover * n:
                width, bw = hi - lo, None if best is None else best[1] - best[0]
                if best is None or width < bw or (width == bw and s > best[2]):
                    best = (lo, hi, s)
                break
    return best[0], best[1], best[2] / n


def quant(values, q):
    v = sorted(values)
    return v[min(len(v) - 1, max(0, int(round(q * (len(v) - 1)))))]


EXCL = ("FAIL", "NOT CLEARED")


def summarize(sims, option):
    """The summary lines; the scored items (section 6.2: P1-P12, P14-P27) are tagged, with the expected number of
    misses under the model (an interval misses with 1 - its coverage, an event with min(p, 1 - p)) and the expected
    Brier score of the five verdicts (excluded or not)."""
    out, miss = [], []

    def count(name, f, tag=None):
        vals = [f(s) for s in sims]
        lo, hi, cov = shortest(vals)
        out.append(f"  {(tag + ' ') if tag else ''}{name}: mean {sum(vals) / len(vals):.2f} [{lo}-{hi}] "
                   f"(holds {cov:.0%})")
        if tag:
            miss.append((tag, 1.0 - cov))

    def prob(name, f, tag=None):
        p = sum(1 for s in sims if f(s)) / len(sims)
        out.append(f"  {(tag + ' ') if tag else ''}{name}: {p:.3f}")
        if tag:
            miss.append((tag, min(p, 1.0 - p)))
        return p

    def q1090(name, vals, tag, fmt="{:.2f}"):
        out.append(f"  {tag} {name}: mean {fmt.format(sum(vals) / len(vals))}, median {fmt.format(quant(vals, 0.5))}, "
                   f"10-90 % [{fmt.format(quant(vals, 0.1))}, {fmt.format(quant(vals, 0.9))}]")
        miss.append((tag, 0.2))

    out.append(f"{LABEL.get(option, option)}, {len(sims)} simulated calibrations")
    for t in TYPES:
        count(f"n {t}", lambda s, t=t: sum(1 for d in s["draws"] if d["type"] == t))
    count("n stations", lambda s: sum(1 for d in s["draws"] if d["arch"] == "station"))
    count("slots walked", lambda s: s["slots"])
    count("k_last - 13500", lambda s: s["k_last"] - START)
    for c in ("ACC", "R2m", "R2b", "TIE", "R1", "MD", "BD"):
        count(f"category {c}", lambda s, c=c: sum(1 for d in s["draws"] if d["cat"] == c),
              tag=dict(R2m="P8a", R2b="P8b", TIE="P8c").get(c))
    count("category NEW (R0/R4/ERROR/OUT_OF_SCOPE/NO_RECORD) or new-defect cluster",
          lambda s: sum(1 for d in s["draws"] if d["cat"] in ("NEW", "NEWC")))
    count("ACCEPT", lambda s: sum(1 for d in s["draws"] if d["cat"] == "ACC"), tag="P1")
    count("ACCEPT censored", lambda s: sum(1 for d in s["draws"] if d["cat"] == "ACC" and d.get("censored")), tag="P2")
    count("REJECT (R1, R2m, R2b, R2a/R3, new-defect)",
          lambda s: sum(1 for d in s["draws"] if d["cat"] in ("R1", "R2m", "R2b", "TIE", "NEW", "NEWC")), tag="P4")
    count("MARGIN_DEPENDENT", lambda s: sum(1 for d in s["draws"] if d["cat"] == "MD"), tag="P5")
    count("BAND_DEPENDENT", lambda s: sum(1 for d in s["draws"] if d["cat"] == "BD"), tag="P6")
    count("outcomes read by the precondition (not ACCEPT; = 30 - P1, not scored)",
          lambda s: sum(1 for d in s["draws"] if d["cat"] != "ACC"))
    count("read outcomes that trace", lambda s: sum(1 for d in s["draws"] if d["traced"]), tag="P14")
    for i, t in enumerate(TYPES):
        count(f"read outcomes, {t}", lambda s, t=t: sum(1 for d in s["draws"] if d["type"] == t and d["cat"] != "ACC"),
              tag=f"P{18 + 2 * i}")
        count(f"traced, {t}", lambda s, t=t: sum(1 for d in s["draws"] if d["type"] == t and d["traced"]),
              tag=f"P{19 + 2 * i}")
    count("ACCEPT, stations", lambda s: sum(1 for d in s["draws"] if d["arch"] == "station" and d["cat"] == "ACC"),
          tag="P7a")
    count("ACCEPT, DOL trains", lambda s: sum(1 for d in s["draws"] if d["arch"] == "train" and d["cat"] == "ACC"),
          tag="P7b")
    shares = []
    for s in sims:
        a = [d for d in s["draws"] if d["cat"] == "ACC"]
        if a:
            shares.append(sum(1 for d in a if d.get("censored")) / len(a))
    q1090("censored share of ACCEPTs", shares, "P3")
    q1090("largest finite chi2_nu of the counted draws",
          [max([d["nu"] for d in s["draws"] if d["nu"] is not None] or [0.0]) for s in sims], "P9", "{:.3f}")
    prob("R1 on at most 1 counted draw (reported)", lambda s: sum(1 for d in s["draws"] if d["cat"] == "R1") <= 1)
    prob("no counted draw R0/R4/ERROR/OUT_OF_SCOPE/NO_RECORD", lambda s: not any(d["cat"] == "NEW" for d in s["draws"]),
         tag="P10")
    for g in GRID:
        prob(f"T_fit = {g}", lambda s, g=g: s["t_fit"] == g and not s["cap_binds"], tag="P11" if g == 1.25 else None)
    prob("cap binds (T_fit 3 by the cap)", lambda s: s["cap_binds"])
    cpu = [s["cpu_h"] for s in sims]
    q1090("CPU-h (decides, walk, render)", cpu, "P12")
    out.append(f"  CPU-h P(> 8 h) {sum(1 for c in cpu if c > 8) / len(cpu):.3f}")
    if option in ("aB", "aB2", "H", "R", "F"):  # v2, the draft, the hybrid, the reading, the final rules: the pause
        out.append(f"  CPU-h P(> 9 h) {sum(1 for c in cpu if c > 9) / len(cpu):.3f}")
    if option == "aB2":  # reported, not scored: the read outcomes the continued-fit diagnostic cannot finish
        count("read outcomes resting on a world the continued-fit diagnostic cannot finish (K5 as approved)",
              lambda s: sum(1 for d in s["draws"] if d["nf"]))
        count("read outcomes not cleared", lambda s: sum(1 for d in s["draws"] if d["unresolved"]))
    if option == "H":  # reported, not scored: the hybrid's two routes to an outcome no diagnostic finishes
        count("read outcomes resting on an R2b graded at an unconverged profile point (certified_reference's, "
              "owner decision 1)", lambda s: sum(1 for d in s["draws"] if d["gp"]))
        count("of them, certified_reference did not finish (its rerun included)",
              lambda s: sum(1 for d in s["draws"] if d["gp"] and not d["cr_fin"]))
        count("read outcomes resting on a world continued_fit cannot finish under the hybrid (as built at 69bab8b)",
              lambda s: sum(1 for d in s["draws"] if d["nf"]))
        count("read outcomes not cleared", lambda s: sum(1 for d in s["draws"] if d["unresolved"]))
        if all("verdict_v2" in s for s in sims):  # the same calibrations read under K5 as approved (v2's reads)
            n_ex = [(sum(1 for t in TYPES if s["verdict"][t] in EXCL), sum(1 for t in TYPES if s["verdict_v2"][t] in
                                                                           EXCL)) for s in sims]
            m_v2, m_h = sum(b for _, b in n_ex) / len(n_ex), sum(a for a, _ in n_ex) / len(n_ex)
            out.append("  paired with v2 (K5 as approved; the same simulated calibrations, v2's reads drawn "
                       f"alongside): types excluded under v2 {m_v2:.2f}, under the hybrid "
                       f"{m_h:.2f}; the hybrid excludes fewer types in "
                       f"{sum(1 for a, b in n_ex if a < b) / len(n_ex):.3f} of them, as many in "
                       f"{sum(1 for a, b in n_ex if a == b) / len(n_ex):.3f}, more in "
                       f"{sum(1 for a, b in n_ex if a > b) / len(n_ex):.3f}")
    if option == "R":  # reported, not scored: the reading's routes to an outcome no diagnostic finishes
        count("read outcomes resting on an unconverged graded profile point (certified_reference's, R1)",
              lambda s: sum(1 for d in s["draws"] if d["gp"]))
        count("of them, on the band world graded at the second-answer band (R1)",
              lambda s: sum(1 for d in s["draws"] if d.get("on_gb", False)))
        count("graded points in all", lambda s: sum(d.get("pts", 0) for d in s["draws"]))
        count("graded points whose reference fit is stuck at its first call (unmoved: finished, R2)",
              lambda s: sum(d.get("unm", 0) for d in s["draws"]))
        count("read outcomes on which certified_reference did not finish a graded point (its rerun included)",
              lambda s: sum(1 for d in s["draws"] if d["gp"] and not d["cr_fin"]))
        count("read outcomes resting on a world no diagnostic can finish as built at fb814f2 (P_NF_R)",
              lambda s: sum(1 for d in s["draws"] if d["nf"]))
        count("read outcomes not cleared", lambda s: sum(1 for d in s["draws"] if d["unresolved"]))
        for key, name in (("verdict_h", "the hybrid as built at 69bab8b (the hybrid's reads, the hybrid run's draw "
                                        "for draw)"), ("verdict_v2", "v2 (K5 as approved; v2's reads)")):
            if all(key in s for s in sims):  # the same calibrations read both ways
                n_ex = [(sum(1 for t in TYPES if s["verdict"][t] in EXCL), sum(1 for t in TYPES if s[key][t] in EXCL))
                        for s in sims]
                m_o, m_r = sum(b for _, b in n_ex) / len(n_ex), sum(a for a, _ in n_ex) / len(n_ex)
                out.append(f"  paired with {name}, on the same simulated calibrations: types excluded there "
                           f"{m_o:.2f}, under the reading {m_r:.2f}; the reading excludes fewer types in "
                           f"{sum(1 for a, b in n_ex if a < b) / len(n_ex):.3f} of them, as many in "
                           f"{sum(1 for a, b in n_ex if a == b) / len(n_ex):.3f}, more in "
                           f"{sum(1 for a, b in n_ex if a > b) / len(n_ex):.3f}")
    if option == "F":  # reported, not scored: the final rules' routes to an outcome no diagnostic finishes
        count("read outcomes resting on an unconverged graded profile point (certified_reference's, R1)",
              lambda s: sum(1 for d in s["draws"] if d["gp"]))
        count("of them, on the band world graded at the second-answer band (R1)",
              lambda s: sum(1 for d in s["draws"] if d.get("on_gb", False)))
        count("graded points in all", lambda s: sum(d.get("pts", 0) for d in s["draws"]))
        count("graded points whose reference fit ends less than CONV_DCHI2 below its start (unmoved: finished, R2)",
              lambda s: sum(d.get("unm", 0) for d in s["draws"]))
        count("graded points whose reference fit fell and then stalled or stuck (stalled: finished, STALL_RULE)",
              lambda s: sum(d.get("stl", 0) for d in s["draws"]))
        count("read outcomes on which certified_reference did not finish a graded point (its rerun included)",
              lambda s: sum(1 for d in s["draws"] if d["gp"] and not d["cr_fin"]))
        count("read outcomes resting on a world no diagnostic can finish as built at 46a5e82 (P_NF_F)",
              lambda s: sum(1 for d in s["draws"] if d["nf"]))
        count("read outcomes not cleared", lambda s: sum(1 for d in s["draws"] if d["unresolved"]))
        for key, name in (("verdict_r", "the reading as built at fb814f2 (the reading's reads, the reading run's draw "
                                        "for draw)"),
                          ("verdict_h", "the hybrid as built at 69bab8b (the hybrid's reads, the hybrid run's draw "
                                        "for draw)"), ("verdict_v2", "v2 (K5 as approved; v2's reads)")):
            if all(key in s for s in sims):  # the same calibrations read both ways
                n_ex = [(sum(1 for t in TYPES if s["verdict"][t] in EXCL), sum(1 for t in TYPES if s[key][t] in EXCL))
                        for s in sims]
                m_o, m_f = sum(b for _, b in n_ex) / len(n_ex), sum(a for a, _ in n_ex) / len(n_ex)
                out.append(f"  paired with {name}, on the same simulated calibrations: types excluded there "
                           f"{m_o:.2f}, under the final rules {m_f:.2f}; the final rules exclude fewer types in "
                           f"{sum(1 for a, b in n_ex if a < b) / len(n_ex):.3f} of them, as many in "
                           f"{sum(1 for a, b in n_ex if a == b) / len(n_ex):.3f}, more in "
                           f"{sum(1 for a, b in n_ex if a > b) / len(n_ex):.3f}")
    pex = []
    for t in TYPES:
        for v in ("FAIL", "NOT CLEARED", "PASS", "NOT TESTED"):
            prob(f"verdict {t}: {v}", lambda s, t=t, v=v: s["verdict"][t] == v)
        pex.append(sum(1 for s in sims if s["verdict"][t] in EXCL) / len(sims))
    out.append("  P(excluded) per type, in TYPES order: " + ", ".join(f"{p:.2f}" for p in pex))
    out.append(f"  expected Brier of the five verdicts under the model: {sum(p * (1 - p) for p in pex) / len(pex):.3f} "
               "(a forecast of 0.5 everywhere scores 0.250)")
    prob("every station type excluded (FAIL or NOT CLEARED)", lambda s: all(s["verdict"][t] in EXCL for t in TYPES[:3]))
    prob("no station type excluded", lambda s: all(s["verdict"][t] not in EXCL for t in TYPES[:3]), tag="P16")
    prob("some DOL-train type excluded", lambda s: any(s["verdict"][t] in EXCL for t in TYPES[3:]), tag="P17")
    prob("both DOL-train types excluded", lambda s: all(s["verdict"][t] in EXCL for t in TYPES[3:]))
    count("types excluded (FAIL or NOT CLEARED)", lambda s: sum(1 for t in TYPES if s["verdict"][t] in EXCL),
          tag="P15")
    n_int = sum(1 for tag, _ in miss if tag not in ("P10", "P11", "P16", "P17"))
    out.append(f"  expected misses under the model: {sum(m for _, m in miss):.1f} of {len(miss)} scored items "
               f"({n_int} intervals, {len(miss) - n_int} events)")
    return out


def selftest():
    # the T_fit rule on the fresh block's shape (A6: max 1.136, next 1.082), on 30 draws
    nus = [1.0] * 28 + [1.082, 1.136]
    assert tfit_rule(nus) == (1.25, False)
    assert tfit_rule([1.0] * 28 + [1.3, 1.31]) == (1.5, False)  # two above 1.25, none above 1.5
    assert tfit_rule([1.0] * 29 + [1.3]) == (1.25, False)  # one allowed above (floor(0.05 x 30) = 1)
    assert tfit_rule([1.0] * 27 + [3.1, 3.2, 3.3]) == (3.0, True)  # the cap binds
    assert tfit_rule([1.0] * 19 + [1.3]) == (1.25, False)  # n = 20: one allowed (floor(1.0 + 1e-9) = 1)
    assert tfit_rule([None] * 12 + [1.0] * 17 + [1.3]) == (1.5, False)  # n = 18: none allowed above
    # the shortest range
    assert shortest([1, 1, 1, 2, 2, 2, 2, 3, 3, 9]) == (1, 3, 0.9)
    # a walk counts N supported draws, each station or DOL train, in increasing k from 13502
    rng = random.Random(1)
    for _ in range(200):
        ds, slots, k_last = walk(rng)
        assert len(ds) == N and ds[0]["k"] >= 13502 and all(a["k"] < b["k"] for a, b in zip(ds, ds[1:], strict=False))
        assert all(d["k"] % 8 in IN_SCOPE_J for d in ds) and k_last == ds[-1]["k"] and slots >= N
        assert all(not (d["arch"] == "train" and d["ctl"] == "vfd_flow") for d in ds)
    for row in P_B.values():
        assert abs(sum(row.values()) - 1.0) < 1e-9
    s = one(random.Random(2), "b")
    assert set(s["verdict"].values()) <= {"FAIL", "NOT CLEARED", "PASS", "NOT TESTED"}
    # v2: the split trace rates give the first version's back with nothing stuck and nothing settled in the decide,
    # and lie at or below them otherwise; NEWC and NEW are not split
    back = trace_v2(q_stuck=0.0, r_left=1.0)
    assert all(abs(back[c] - TRACE_A[c]) < 1e-9 for c in TRACE_A), back
    t2 = trace_v2()
    assert all(t2[c] <= TRACE_A[c] + 1e-12 for c in TRACE_A) and t2["NEW"] == 1.0 and t2["NEWC"] == TRACE_A["NEWC"]
    assert all(OTHER[c] <= t2[c] for c in OTHER)
    s2 = one(random.Random(2), "aB")
    assert len(s2["draws"]) == N and set(s2["verdict"].values()) <= {"FAIL", "NOT CLEARED", "PASS", "NOT TESTED"}
    assert all(not d["priced_as_rejection"] or d["cat"] in ("ACC", "R1", "NEW", "NEWC") for d in s2["draws"])
    # v1 is drawn as the first version drew: the same seed gives the same draws, decisions and CPU under 'b'
    r1, r2 = one(random.Random(7), "b"), one(random.Random(7), "b", dict(tail_scale=1.0, trace_sd=TRACE_SD))
    assert [d["cat"] for d in r1["draws"]] == [d["cat"] for d in r2["draws"]] and r1["cpu_h"] == r2["cpu_h"]
    # the summary tags the 29 scored items (25 intervals, 4 events) and gives the expected misses and Brier
    for o in ("b", "aB"):
        sims = [one(random.Random(3 + i), o) for i in range(30)]
        assert all(d["nu"] is None or d["nu"] <= TAIL_HI for x in sims for d in x["draws"])
        lines = summarize(sims, o)
        tags = [ln.split()[0] for ln in lines if re.match(r"  P\d+[abc]? ", ln)]
        assert len(set(tags)) == 29, sorted(set(tags))
        assert any("expected misses under the model" in ln and "(25 intervals, 4 events)" in ln for ln in lines)
        assert any("expected Brier" in ln for ln in lines)
    assert sensitivity(60, 5)[0].startswith("sensitivity") and len(sensitivity(20, 5, "aB")) == 9
    # review (2026-10-17, late evening): 'aB2' with no P_NF and the draft's OPT_B draws exactly as the draft ('aB')
    for seed in (7, 11):
        x, y = one(random.Random(seed), "aB"), one(random.Random(seed), "aB2", dict(p_nf={}, opt_b=OPT_B_DRAFT))
        assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]] and x["cpu_h"] == y["cpu_h"]
        assert x["verdict"] == y["verdict"] and [d["traced"] for d in x["draws"]] == [d["traced"] for d in y["draws"]]
    # an outcome resting on a world the diagnostic cannot finish is not cleared unless another diagnostic traces it
    sims = [one(random.Random(50 + i), "aB2", dict(p_nf={c: 1.0 for c in P_NF})) for i in range(40)]
    rd = [d for x in sims for d in x["draws"] if d["cat"] in P_NF]
    assert rd and all(d["nf"] and d["unresolved"] != d["traced"] for d in rd)
    assert all(not d["nf"] for x in sims for d in x["draws"] if d["cat"] in ("ACC", "NEW", "NEWC"))
    lines = summarize(sims, "aB2")
    assert any("read outcomes not cleared" in ln for ln in lines)
    assert len(set(ln.split()[0] for ln in lines if re.match(r"  P\d+[abc]? ", ln))) == 29
    # revision of 2026-10-18 (the hybrid): 'H' with no graded-point route and v2's P_NF draws exactly as 'aB2'
    for seed in (7, 11, 13):
        x, y = one(random.Random(seed), "aB2"), one(random.Random(seed), "H", dict(p_gp={}, p_nf=P_NF))
        assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]] and x["cpu_h"] == y["cpu_h"]
        assert x["verdict"] == y["verdict"] and [d["traced"] for d in x["draws"]] == [d["traced"] for d in y["draws"]]
        assert [d["unresolved"] for d in x["draws"]] == [d["unresolved"] for d in y["draws"]]
    # the decide is untouched by the hybrid: with its own read stream, the same seed gives the same decisions, censor
    # marks and CPU as 'aB2', over several simulations drawn in a row
    rx, ry, rr = random.Random(17), random.Random(17), random.Random(18)
    for _ in range(5):
        x, y = one(rx, "aB2"), one(ry, "H", rr=rr)
        assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]] and x["cpu_h"] == y["cpu_h"]
        assert [d.get("censored") for d in x["draws"]] == [d.get("censored") for d in y["draws"]]
        assert x["t_fit"] == y["t_fit"] and x["slots"] == y["slots"]
        # and v2's reads drawn alongside are v2's own: the paired comparison reads the same calibration both ways
        assert [d["traced"] for d in x["draws"]] == [d["v2_traced"] for d in y["draws"]]
        assert [d["unresolved"] for d in x["draws"]] == [d["v2_unresolved"] for d in y["draws"]]
        assert x["verdict"] == y["verdict_v2"]
    # a graded point whose certified_reference never finishes leaves its outcome not cleared unless OTHER traces it
    sims = [one(random.Random(90 + i), "H", dict(p_gp={c: 1.0 for c in P_GP}, f_cr=0.0, p_nf={}))
            for i in range(40)]
    rd = [d for x in sims for d in x["draws"] if d["cat"] in P_GP]
    assert rd and all(d["gp"] and not d["cr_fin"] and d["unresolved"] != d["traced"] for d in rd)
    # one that always finishes and always changes the decision traces every R2b and BAND_DEPENDENT outcome, and
    # leaves none of the two kinds not cleared by that route
    sims = [one(random.Random(130 + i), "H", dict(p_gp={c: 1.0 for c in P_GP}, f_cr=1.0, p_nf={},
                                                  c_cr=dict(C_CR, R2b=1.0, BD=1.0))) for i in range(40)]
    rd = [d for x in sims for d in x["draws"] if d["cat"] in ("R2b", "BD")]
    assert rd and all(d["traced"] and not d["unresolved"] for d in rd)
    # ACCEPT and new-defect outcomes never rest on either route
    assert all(not (d["gp"] or d["nf"]) for x in sims for d in x["draws"] if d["cat"] in ("ACC", "NEW", "NEWC"))
    rh, rr = random.Random(170), random.Random(171)
    sims = [one(rh, "H", rr=rr) for _ in range(30)]
    lines = summarize(sims, "H")
    assert any(ln.startswith("  paired with v2") for ln in lines)
    assert any("certified_reference did not finish" in ln for ln in lines)
    assert any("continued_fit cannot finish under the hybrid" in ln for ln in lines)
    assert len(set(ln.split()[0] for ln in lines if re.match(r"  P\d+[abc]? ", ln))) == 29
    assert any("(25 intervals, 4 events)" in ln for ln in lines) and any("P(> 9 h)" in ln for ln in lines)
    sh = sensitivity(10, 5, "H")
    assert len(sh) == 1 + sens_count("H") and sh[0].startswith("sensitivity of the hybrid")
    assert sensitivity(10, 5, "H", (2, 4)) == sh[3:5] and "graded points" in sh[1]
    # revision of 2026-10-18, later (the reading, R1-R2): with the hybrid's inputs (P_GB empty, U_CR 0) 'R' draws
    # exactly as 'H' from the same streams, over several simulations drawn in a row, and so does the hybrid's run
    # nearest to R1 (its index 9) against the reading's last run
    as_h = dict(p_gp=P_GP, p_gb={}, u_cr=0.0, c_cr=C_CR, p_nf=P_NF_H)
    for prm_h, prm_r in (({}, as_h), (hybrid_runs()[9][1], reading_runs()[-1][1])):
        rx, ry, qx, qy = random.Random(19), random.Random(19), random.Random(20), random.Random(20)
        for _ in range(6):
            x, y = one(rx, "H", prm_h, rr=qx), one(ry, "R", prm_r, rr=qy)
            assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]] and x["cpu_h"] == y["cpu_h"]
            for k in ("traced", "unresolved", "nf", "gp", "cr_fin", "v2_traced", "v2_unresolved"):
                assert [d[k] for d in x["draws"]] == [d[k] for d in y["draws"]], k
            assert x["verdict"] == y["verdict"] and x["verdict_v2"] == y["verdict_v2"]
    assert reading_runs()[-2][1] == as_h
    # the reading's decide is v2's, and the hybrid's reads drawn alongside (a second stream of the same seed) are the
    # hybrid run's own, draw for draw
    rh, qh, rq, qr, qrh = random.Random(23), random.Random(24), random.Random(23), random.Random(24), random.Random(24)
    for _ in range(5):
        x, y = one(rh, "H", rr=qh), one(rq, "R", rr=qr, rr_h=qrh)
        assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]] and x["cpu_h"] == y["cpu_h"]
        assert [d.get("censored") for d in x["draws"]] == [d.get("censored") for d in y["draws"]]
        assert x["t_fit"] == y["t_fit"] and x["verdict_v2"] == y["verdict_v2"]
        assert [d["traced"] for d in x["draws"]] == [d["h_traced"] for d in y["draws"]]
        assert [d["unresolved"] for d in x["draws"]] == [d["h_unresolved"] for d in y["draws"]]
        assert x["verdict"] == y["verdict_h"]
    # R2: a reference fit stuck at its first call finishes with no change; with every point unmoved, no outcome is
    # traced by certified_reference, and none is left not cleared by that route
    allg = {c: 1.0 for c in P_GP_R}
    sims = [one(random.Random(200 + i), "R", dict(p_gp=allg, p_gb=allg, f_cr=0.0, u_cr=1.0, p_nf={}))
            for i in range(30)]
    rd = [d for x in sims for d in x["draws"] if d["cat"] in P_GP_R]
    assert rd and all(d["gp"] and d["cr_fin"] and d["pts"] == 2 and d["unm"] == 2 for d in rd)
    # no point finishes: not cleared unless OTHER traces it; a second point that does not finish blocks a change
    sims = [one(random.Random(240 + i), "R", dict(p_gp=allg, p_gb=allg, f_cr=0.0, u_cr=0.0, p_nf={}))
            for i in range(30)]
    rd = [d for x in sims for d in x["draws"] if d["cat"] in P_GP_R]
    assert rd and all(not d["cr_fin"] and d["unresolved"] != d["traced"] and d["unm"] == 0 for d in rd)
    # every outcome on two points, each converging with 0.5 and never unmoved: both finished means both converged,
    # so a sure change traces it; about a quarter finish
    r, n_fin = random.Random(5), 0
    for _ in range(400):
        z = _read_r("R2b", r, {}, allg, allg, 0.5, 0.0, dict(C_CR, R2b=1.0), trace_v2(), 0.0)
        assert z["pts"] == 2 and z["unm"] == 0 and (z["traced"] or not z["cr_fin"])
        assert z["unresolved"] == (not z["traced"]) or z["cr_fin"]
        n_fin += z["cr_fin"]
    assert 60 < n_fin < 140, n_fin
    assert all(not (d["gp"] or d["nf"]) for x in sims for d in x["draws"] if d["cat"] in ("ACC", "NEW", "NEWC"))
    rr_, qq, qqh = random.Random(260), random.Random(261), random.Random(261)
    sims = [one(rr_, "R", rr=qq, rr_h=qqh) for _ in range(30)]
    lines = summarize(sims, "R")
    assert sum(1 for ln in lines if ln.startswith("  paired with")) == 2
    assert any("graded points in all" in ln for ln in lines) and any("unmoved" in ln for ln in lines)
    assert len(set(ln.split()[0] for ln in lines if re.match(r"  P\d+[abc]? ", ln))) == 29
    assert any("(25 intervals, 4 events)" in ln for ln in lines) and any("P(> 9 h)" in ln for ln in lines)
    sr = sensitivity(10, 5, "R")
    assert len(sr) == 1 + sens_count("R") and sr[0].startswith("sensitivity of the owner's session's reading")
    assert sensitivity(10, 5, "R", (3, 6)) == sr[4:7] and "unmoved" in sr[1]
    # review of the revision for R1-R6 (2026-10-18): the three runs' inputs, set to what the default says (U_CR on
    # the band world graded, no R2m target, cf_open off), draw exactly as the default
    tr = trace_v2()
    for c in ("R2m", "R2b", "TIE", "MD", "BD", "R1"):
        ra, rb = random.Random(31), random.Random(31)
        for _ in range(300):
            za = _read_r(c, ra, P_NF_R, P_GP_R, P_GB, F_CR, U_CR, C_CR_R, tr, 0.3)
            zb = _read_r(c, rb, P_NF_R, P_GP_R, P_GB, F_CR, U_CR, C_CR_R, tr, 0.3, u_cr_gb=U_CR, p_mt={},
                         cf_open=False)
            assert za == zb, c
    # u_cr_gb 0: a band world graded's point is never unmoved, and a primary-setting point keeps U_CR
    r = random.Random(9)
    for _ in range(500):
        z = _read_r("BD", r, {}, {}, {"BD": 1.0}, 0.0, 1.0, C_CR_R, tr, 0.0, u_cr_gb=0.0)
        assert z["pts"] == 1 and z["unm"] == 0 and not z["cr_fin"]
        z = _read_r("BD", r, {}, {"BD": 1.0}, {}, 0.0, 1.0, C_CR_R, tr, 0.0, u_cr_gb=0.0)
        assert z["pts"] == 1 and z["unm"] == 1 and z["cr_fin"]
    # p_mt: an R2m target that never finishes leaves every R2m outcome traced through OTHER or not cleared
    sims = [one(random.Random(300 + i), "R", dict(p_mt=dict(R2m=1.0), f_cr=0.0, u_cr=0.0)) for i in range(30)]
    rd = [d for x in sims for d in x["draws"] if d["cat"] == "R2m"]
    assert rd and all(d["on_mt"] and not d["cr_fin"] and d["traced"] != d["unresolved"] for d in rd)
    # cf_open: the same draws, so each outcome is traced or not cleared exactly when it was and every exclusion is the
    # default's; no outcome is traced less
    rx, ry, qx, qy = random.Random(41), random.Random(41), random.Random(42), random.Random(42)
    for _ in range(20):
        x, y = one(rx, "R", rr=qx), one(ry, "R", dict(cf_open=True), rr=qy)
        assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]]
        assert ([d["traced"] or d["unresolved"] for d in x["draws"]]
                == [d["traced"] or d["unresolved"] for d in y["draws"]])
        assert all(dy["traced"] or not dx["traced"] for dx, dy in zip(x["draws"], y["draws"], strict=True))
        assert {t: x["verdict"][t] in EXCL for t in TYPES} == {t: y["verdict"][t] in EXCL for t in TYPES}
    assert sens_count("R") == 20 and "band world graded alone" in reading_runs()[15][0]
    # revision of 2026-10-18 (the final rules, STALL_RULE): with the reading's inputs (U_CR, S_CR 0, P_NF_R) 'F' draws
    # exactly as 'R' from the same streams, over several simulations drawn in a row, and so does the final rules' last
    # sensitivity run
    as_r = dict(u_cr=U_CR, s_cr=0.0, p_nf=P_NF_R)
    assert final_runs()[-1][1] == as_r
    rx, ry, qx, qy, hx, hy = (random.Random(43), random.Random(43), random.Random(44), random.Random(44),
                              random.Random(44), random.Random(44))
    for _ in range(6):
        x, y = one(rx, "R", rr=qx, rr_h=hx), one(ry, "F", as_r, rr=qy, rr_h=hy)
        assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]] and x["cpu_h"] == y["cpu_h"]
        for k in ("traced", "unresolved", "nf", "gp", "cr_fin", "v2_traced", "v2_unresolved", "h_traced",
                  "h_unresolved"):
            assert [d[k] for d in x["draws"]] == [d[k] for d in y["draws"]], k
        assert all(d.get("stl", 0) == 0 for d in y["draws"])
        assert x["verdict"] == y["verdict"] and x["verdict_v2"] == y["verdict_v2"] and x["verdict_h"] == y["verdict_h"]
    # the final rules' decide is v2's, and the reading's reads drawn alongside (a third stream of the same seed) are
    # the reading run's own, draw for draw
    rq, qr, qrh, rf, qf, qfh, qfr = (random.Random(47), random.Random(48), random.Random(48), random.Random(47),
                                     random.Random(48), random.Random(48), random.Random(48))
    for _ in range(5):
        x, y = one(rq, "R", rr=qr, rr_h=qrh), one(rf, "F", rr=qf, rr_h=qfh, rr_r=qfr)
        assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]] and x["cpu_h"] == y["cpu_h"]
        assert [d.get("censored") for d in x["draws"]] == [d.get("censored") for d in y["draws"]]
        assert x["t_fit"] == y["t_fit"] and x["verdict_v2"] == y["verdict_v2"] and x["verdict_h"] == y["verdict_h"]
        assert [d["traced"] for d in x["draws"]] == [d["r_traced"] for d in y["draws"]]
        assert [d["unresolved"] for d in x["draws"]] == [d["r_unresolved"] for d in y["draws"]]
        assert x["verdict"] == y["verdict_r"]
    # STALL_RULE: every point stalls; each outcome on points finishes, and a sure change traces every R2b and
    # BAND_DEPENDENT outcome; with s_chg off a stalled reference changes nothing
    sims = [one(random.Random(320 + i), "F", dict(p_gp=allg, p_gb=allg, f_cr=0.0, u_cr=0.0, s_cr=1.0, p_nf={},
                                                  c_cr=dict(C_CR_R, R2b=1.0, BD=1.0))) for i in range(30)]
    rd = [d for x in sims for d in x["draws"] if d["cat"] in P_GP_R]
    assert rd and all(d["cr_fin"] and d["stl"] == 2 and d["unm"] == 0 for d in rd)
    assert all(d["traced"] and not d["unresolved"] for d in rd if d["cat"] in ("R2b", "BD"))
    zero = {c: 0.0 for c in TRACE_A}
    sims = [one(random.Random(360 + i), "F", dict(p_gp=allg, p_gb=allg, f_cr=0.0, u_cr=0.0, s_cr=1.0, p_nf={},
                                                  s_chg=False, trace=zero, c_cr=dict(C_CR_R, R2b=1.0, BD=1.0)))
            for i in range(30)]
    rd = [d for x in sims for d in x["draws"] if d["cat"] in P_GP_R]
    assert rd and all(d["cr_fin"] and not d["traced"] for d in rd)
    # the partition: converged below F_CR, unmoved in the next U_CR_F, stalled in the next S_CR, the rest unfinished
    r, n = random.Random(11), 20000
    tally = dict(conv=0, unm=0, stl=0, open=0)
    for _ in range(n):
        z = _read_r("R2b", r, {}, {"R2b": 1.0}, {}, F_CR, U_CR_F, dict(C_CR_R, R2b=0.0), zero, 0.0, s_cr=S_CR)
        key = "unm" if z["unm"] else ("stl" if z["stl"] else ("conv" if z["cr_fin"] else "open"))
        tally[key] += 1
    for key, p in (("conv", F_CR), ("unm", U_CR_F), ("stl", S_CR), ("open", 1 - F_CR - U_CR_F - S_CR)):
        assert abs(tally[key] / n - p) < 4 * math.sqrt(p * (1 - p) / n), (key, tally)
    # afea064's run: each rate at or below v2's, OTHER's part kept, and v2's back with A_ACC 0
    ta, t2 = trace_acc(), trace_v2()
    assert all(abs(trace_acc(a_acc={})[c] - t2[c]) < 1e-12 for c in t2)
    assert all(OTHER[c] <= ta[c] <= t2[c] + 1e-12 for c in OTHER) and ta["NEW"] == 1.0 and ta["NEWC"] == t2["NEWC"]
    assert abs(F_CR * (1 - ACC_BACK) + U_CR_F + S_CR * (1 - ACC_BACK) - 0.74) < 1e-9
    # trace_r moves the final rules' own reads only: the decide-side draws and v2's reads alongside stay the default's
    rx, ry, qx, qy = random.Random(51), random.Random(51), random.Random(52), random.Random(52)
    for _ in range(10):
        x, y = one(rx, "F", rr=qx), one(ry, "F", dict(trace_r=ta), rr=qy)
        assert [d["cat"] for d in x["draws"]] == [d["cat"] for d in y["draws"]] and x["cpu_h"] == y["cpu_h"]
        assert x["t_fit"] == y["t_fit"] and x["verdict_v2"] == y["verdict_v2"]
    assert final_runs()[20][1] == dict(trace_r=ta)
    rf, qf, qfh, qfr = random.Random(380), random.Random(381), random.Random(381), random.Random(381)
    sims = [one(rf, "F", rr=qf, rr_h=qfh, rr_r=qfr) for _ in range(30)]
    lines = summarize(sims, "F")
    assert sum(1 for ln in lines if ln.startswith("  paired with")) == 3
    assert any("stalled: finished, STALL_RULE" in ln for ln in lines) and any("46a5e82 (P_NF_F)" in ln for ln in lines)
    assert len(set(ln.split()[0] for ln in lines if re.match(r"  P\d+[abc]? ", ln))) == 29
    assert any("(25 intervals, 4 events)" in ln for ln in lines) and any("P(> 9 h)" in ln for ln in lines)
    sf = sensitivity(10, 5, "F")
    assert len(sf) == 1 + sens_count("F") and sf[0].startswith("sensitivity of the final rules")
    assert sensitivity(10, 5, "F", (4, 7)) == sf[5:8] and "stalled" in sf[1]
    assert sens_count("F") == 22 and "re-decided ACCEPT" in final_runs()[20][0]
    print("selftest: ok")


LABEL = dict(b="option (b)", a="option (a)", aB="build (a)+(B), v2 inputs (revised 2026-10-17 evening)",  # v1 as frozen
             aB2="build (a)+(B) at 8359d83, v2 inputs as reviewed (2026-10-17, late evening)",  # 'aB': the draft
             H="build (a)+(B) at 8359d83, the hybrid of owner decision 1 (2026-10-17), runner at 69bab8b "
               "(revision of 2026-10-18)",
             R="build (a)+(B) at 8359d83, the owner's session's reading of decision 1 (R1-R2, 2026-10-18), runner at "
               "fb814f2 (revision of 2026-10-18, later)",
             F="build (a)+(B) at 8359d83, the final rules (R1-R6 as confirmed and STALL_RULE, owner decisions of "
               "2026-10-18), runner at 46a5e82 (revision of 2026-10-18, the final rules)")


def final_runs():
    """The final rules' sensitivity runs (revision of 2026-10-18, the final rules): (name, prm), one input moved at a
    time, then the band world graded's own ends, an R2m target, an unfinished certified_reference's other routes,
    afea064's re-decided ACCEPT, and last the reading's inputs, which the final rules' code draws exactly as the
    reading's."""
    half = {c: (v / 2 if c not in ("NEW", "NEWC") else v) for c, v in trace_v2().items()}
    return [("as stated (the final rules)", {}),
            ("S_CR 0.10 (half the stalled share; 0.15 capped or failed)", dict(s_cr=0.10)),
            ("S_CR 0.25 (every reference fit from a graded point finishes: converged 0.5, unmoved 0.25, stalled "
             "0.25)", dict(s_cr=0.25)),
            ("U_CR_F 0.20, S_CR 0.25 (the reading's unmoved share; the rest of the fits that do not converge stall)",
             dict(u_cr=0.20, s_cr=0.25)),
            ("U_CR_F 0.35, S_CR 0.10 (most fits that do not converge end within CONV_DCHI2 of their start)",
             dict(u_cr=0.35, s_cr=0.10)),
            ("a stalled reference changes nothing (as an unmoved fit)", dict(s_chg=False)),
            ("F_CR 0.25 (a reference fit from a graded point converges less often; 0.30 does not finish)",
             dict(f_cr=0.25)),
            ("P_GB halved (the band world graded a target half as often)",
             dict(p_gb={c: v / 2 for c, v in P_GB.items()})),
            ("P_GB 0 (the band world graded never a target)", dict(p_gb={})),
            ("P_GP_R MD 0.25 (a MARGIN_DEPENDENT's R2 graded at an unconverged point half as often)",
             dict(p_gp=dict(P_GP_R, MD=0.25))),
            ("C_CR_R halved (a certified or stalled reference changes the decision half as often)",
             dict(c_cr={c: v / 2 for c, v in C_CR_R.items()})),
            ("C_CR_R R2b, MD and BD 0.5", dict(c_cr=dict(C_CR_R, R2b=0.5, MD=0.5, BD=0.5))),
            ("P_NF_F doubled", dict(p_nf={c: 2 * v for c, v in P_NF_F.items()})),
            ("P_NF_F 0 (every world the outcome rests on can finish)", dict(p_nf={})),
            ("Q_STUCK 0.25", dict(trace=trace_v2(q_stuck=0.25), q_stuck=0.25)),
            ("half the final rules' diagnostic rates (trace and C_CR_R; NEWC and NEW kept; OTHER kept where no "
             "diagnostic finishes, as in the v2 run)", dict(trace=half, c_cr={c: v / 2 for c, v in C_CR_R.items()})),
            ("shared trace sd 1.0", dict(trace_sd=1.0)),
            ("the band world graded's own reference fit unmoved 0.40, stalled 0.05 (a stalled reference fit's next "
             "call most likely falls a little: under STALL_RULE, unmoved)", dict(u_cr_gb=0.40, s_cr_gb=0.05)),
            ("an R2m target on half the R2m outcomes (A6: 2 of 4), its reference fit from the profile's lowest point "
             "finishing as a graded point's (F_CR + U_CR_F + S_CR)", dict(p_mt=dict(R2m=0.5))),
            ("an outcome whose certified_reference did not finish traces at v2's rate, not OTHER's (continued_fit and "
             "pairs_all can still change it; an upper bound)", dict(cf_open=True)),
            ("afea064's re-decided ACCEPT: of continued_fit's changes, the share A_ACC ends in an ACCEPT at a new "
             "unconverged point, and 0.26 of that share is lost (the decide's draws the default's)",
             dict(trace_r=trace_acc())),
            ("the reading's inputs (U_CR 0.20, S_CR 0, P_NF_R): the reading as stated, draw for draw",
             dict(u_cr=U_CR, s_cr=0.0, p_nf=P_NF_R))]


def reading_runs():
    """The reading's sensitivity runs (revision of 2026-10-18, later): (name, prm), one input moved at a time, then
    (its review, 2026-10-18) three runs for the critic's points on the model (the band world graded's own U_CR, an R2m
    target's reference fit, an unfinished certified_reference's other routes), then the hybrid's inputs and the
    hybrid's run nearest to R1, which the reading's code draws exactly as the hybrid's (the last two)."""
    half = {c: (v / 2 if c not in ("NEW", "NEWC") else v) for c, v in trace_v2().items()}
    ext_gp = dict(P_GP, R2m=0.25, TIE=0.15, MD=0.50, BD=0.40)
    ext_nf = dict(R2m=0.0, R2b=0.05, TIE=0.0, MD=0.0, BD=0.03, R1=0.02)
    return [("as stated (the reading)", {}),
            ("U_CR 0 (no reference fit stuck at its first call finishes: R1 without R2)", dict(u_cr=0.0)),
            ("U_CR 0.4 (most reference fits that do not converge are stuck at their first call)", dict(u_cr=0.4)),
            ("F_CR 0.25 (a reference fit from a graded point converges less often)", dict(f_cr=0.25)),
            ("F_CR 0.8 (with U_CR 0.2: every reference fit from a graded point finishes)", dict(f_cr=0.8)),
            ("P_GB halved (the band world graded a target half as often)",
             dict(p_gb={c: v / 2 for c, v in P_GB.items()})),
            ("P_GB 0 (the band world graded never a target)", dict(p_gb={})),
            ("P_GP_R MD 0.25 (a MARGIN_DEPENDENT's R2 graded at an unconverged point half as often)",
             dict(p_gp=dict(P_GP_R, MD=0.25))),
            ("C_CR_R halved (a certified reference changes the decision half as often)",
             dict(c_cr={c: v / 2 for c, v in C_CR_R.items()})),
            ("C_CR_R R2b, MD and BD 0.5", dict(c_cr=dict(C_CR_R, R2b=0.5, MD=0.5, BD=0.5))),
            ("P_NF_R doubled", dict(p_nf={c: 2 * v for c, v in P_NF_R.items()})),
            ("P_NF_R 0 (every world the outcome rests on can finish)", dict(p_nf={})),
            ("Q_STUCK 0.25", dict(trace=trace_v2(q_stuck=0.25), q_stuck=0.25)),
            ("half the reading's diagnostic rates (trace and C_CR_R; NEWC and NEW kept; OTHER kept where no diagnostic "
             "finishes, as in the v2 run)", dict(trace=half, c_cr={c: v / 2 for c, v in C_CR_R.items()})),
            ("shared trace sd 1.0", dict(trace_sd=1.0)),
            ("U_CR 0 on the band world graded alone (a stalled reference fit falls a little on its next call: rarely "
             "unmoved)", dict(u_cr_gb=0.0)),
            ("an R2m target on half the R2m outcomes (A6: 2 of 4), its reference fit from the profile's lowest point "
             "finishing as a graded point's (F_CR + U_CR)", dict(p_mt=dict(R2m=0.5))),
            ("an outcome whose certified_reference did not finish traces at v2's rate, not OTHER's (continued_fit and "
             "pairs_all can still change it; an upper bound)", dict(cf_open=True)),
            ("the hybrid's inputs (P_GP, P_NF_H, C_CR; P_GB 0, U_CR 0): the hybrid as stated, draw for draw",
             dict(p_gp=P_GP, p_gb={}, u_cr=0.0, c_cr=C_CR, p_nf=P_NF_H)),
            ("the hybrid's run with certified_reference also on a MARGIN_DEPENDENT's R2 graded point and the band "
             "world graded (its P_GP, P_NF_H and C_CR; P_GB 0, U_CR 0): that run, draw for draw",
             dict(p_gp=ext_gp, p_gb={}, u_cr=0.0, c_cr=dict(C_CR, MD=0.30), p_nf=ext_nf))]


def hybrid_runs():
    """The hybrid's sensitivity runs (revision of 2026-10-18): (name, prm), one input moved at a time."""
    half = {c: (v / 2 if c not in ("NEW", "NEWC") else v) for c, v in trace_v2().items()}
    ext_gp = dict(P_GP, R2m=0.25, TIE=0.15, MD=0.50, BD=0.40)
    ext_nf = dict(R2m=0.0, R2b=0.05, TIE=0.0, MD=0.0, BD=0.03, R1=0.02)
    return [("as stated (hybrid)", {}),
            ("F_CR 0.25 (certified_reference finishes on a graded point less often)", dict(f_cr=0.25)),
            ("F_CR 0.75", dict(f_cr=0.75)),
            ("F_CR 1 (every reference fit from a graded point converges within the cap)", dict(f_cr=1.0)),
            ("C_CR R2b and BD 0.15 (a certified reference changes the decision half as often)",
             dict(c_cr=dict(C_CR, R2b=0.15, BD=0.15))),
            ("C_CR R2b and BD 0.5", dict(c_cr=dict(C_CR, R2b=0.5, BD=0.5))),
            ("P_GP R2b 0.45, BD 0.20 (fewer R2b graded at an unconverged profile point)",
             dict(p_gp=dict(P_GP, R2b=0.45, BD=0.20))),
            ("P_NF_H MD 0.25 (a MARGIN_DEPENDENT's R2 graded at an unconverged point half as often)",
             dict(p_nf=dict(P_NF_H, MD=0.25))),
            ("P_NF_H MD 0.02 (as if the MARGIN_DEPENDENT's R2 graded point were not counted, as at 837353a)",
             dict(p_nf=dict(P_NF_H, MD=0.02))),
            ("certified_reference also on a MARGIN_DEPENDENT's R2 graded point and the band world graded (P_GP MD "
             "0.50, R2m 0.25, TIE 0.15, BD 0.40; C_CR MD 0.30; P_NF_H R2b 0.05, BD 0.03, R1 0.02, else 0)",
             dict(p_gp=ext_gp, p_nf=ext_nf, c_cr=dict(C_CR, MD=0.30))),
            ("P_NF_H halved", dict(p_nf={c: v / 2 for c, v in P_NF_H.items()})),
            ("Q_STUCK 0.25", dict(trace=trace_v2(q_stuck=0.25), q_stuck=0.25)),
            ("half the hybrid diagnostic rates (trace and C_CR; NEWC and NEW kept; OTHER kept where no diagnostic "
             "finishes, as in the v2 run)", dict(trace=half, c_cr={c: v / 2 for c, v in C_CR.items()})),
            ("shared trace sd 1.0", dict(trace_sd=1.0))]


def sens_count(option):
    """The number of sensitivity runs of an option's list."""
    if option == "F":
        return len(final_runs())
    if option == "R":
        return len(reading_runs())
    return len(hybrid_runs()) if option == "H" else (17 if option == "aB2" else 8)


def sensitivity(sims, seed, option="aB2", select=None):
    """The v2 simulation with one input moved at a time (the predictions file, section 6.1): compact lines. Each run
    draws from its own Random(seed), so runs ``select`` = (i, j) (0-based, j excluded) give the same lines as in the
    whole list; the heading comes with the run 0. 'H': the hybrid's own list (hybrid_runs)."""
    half = {c: (v / 2 if c not in ("NEW", "NEWC") else v) for c, v in trace_v2().items()}
    fu = dict(F_UNTOUCHED)
    fu_88 = dict(fu, R2b=0.8, BD=0.8)
    fu_188 = dict(fu, R2b=1.0, BD=0.8, MD=0.8)
    runs = [("as stated (v2)", {}),
            ("Q_STUCK 0.5 (the stuck share of the smokes' 2 of 2, halved toward 0.5)",
             dict(trace=trace_v2(q_stuck=0.5), q_stuck=0.5)),
            ("Q_STUCK 0.25", dict(trace=trace_v2(q_stuck=0.25), q_stuck=0.25)),
            ("Q_STUCK 0, R_LEFT 0.5 (no world stuck)", dict(trace=trace_v2(q_stuck=0.0), q_stuck=0.0)),
            ("R_LEFT 1, Q_STUCK 0.75 (the decide's rounds settle nothing)", dict(trace=trace_v2(r_left=1.0))),
            ("the first version's trace rates (TRACE_A: Q_STUCK 0 and R_LEFT 1)", dict(trace=dict(TRACE_A))),
            ("F_UNTOUCHED R2b 0.8, BD 0.8", dict(trace=trace_v2(f_untouched=fu_88))),
            ("F_UNTOUCHED R2b 1.0, BD 0.8, MD 0.8", dict(trace=trace_v2(f_untouched=fu_188))),
            ("P_NF 0 (K5 amended: an end the procedure cannot move counts as finished)", dict(p_nf={})),
            ("P_NF 0 and F_UNTOUCHED R2b 0.8, BD 0.8 (amended: the diagnostic continues those worlds)",
             dict(p_nf={}, trace=trace_v2(f_untouched=fu_88))),
            ("P_NF halved", dict(p_nf={c: v / 2 for c, v in P_NF.items()})),
            ("P_NF R2b 0.9, BD 0.5", dict(p_nf=dict(P_NF, R2b=0.9, BD=0.5))),
            ("OPT_B 0.05 (the draft's)", dict(opt_b=OPT_B_DRAFT)),
            ("half the v2 diagnostic rates (NEWC and NEW kept)", dict(trace=half)),
            ("shared trace sd 1.0", dict(trace_sd=1.0)),
            ("new defect class chance 0.5", dict(cluster=0.5)),
            ("misfit tail rates doubled", dict(tail_scale=2.0))]
    if option == "aB":  # the draft's own eight runs, as it ran them
        runs = [runs[i] for i in (0, 1, 2, 5, 13, 14, 15, 16)]
        runs[3] = ("the first version's trace rates (TRACE_A: the decide's continuation settles nothing)", runs[3][1])
    if option == "H":
        runs = hybrid_runs()
    if option == "R":
        runs = reading_runs()
    if option == "F":
        runs = final_runs()
    lo, hi = select if select is not None else (0, len(runs))
    head = ("the hybrid (owner decision 1 of 2026-10-17, runner at 69bab8b)" if option == "H"
            else ("the owner's session's reading of decision 1 (R1-R2, 2026-10-18, runner at fb814f2)" if option == "R"
                  else ("the final rules (R1-R6 as confirmed and STALL_RULE, owner decisions of 2026-10-18, runner at "
                        "46a5e82)" if option == "F" else "build (a)+(B), v2")))
    out = [f"sensitivity of {head}: {sims} simulated calibrations each, seed {seed}"] if lo == 0 else []
    for name, prm in runs[lo:hi]:
        rng = random.Random(seed)
        rr = random.Random(seed + 1) if option in ("H", "R", "F") else None
        ss = [one(rng, option, prm, rr) for _ in range(sims)]
        n = len(ss)

        def mean(f, ss=ss, n=n):
            return sum(f(s) for s in ss) / n

        def p(f, ss=ss, n=n):
            return sum(1 for s in ss if f(s)) / n

        line = (
            f"  {name}: ACCEPT {mean(lambda s: sum(d['cat'] == 'ACC' for d in s['draws'])):.2f}; traced "
            f"{mean(lambda s: sum(d['traced'] for d in s['draws'])):.2f}; types excluded "
            f"{mean(lambda s: sum(s['verdict'][t] in EXCL for t in TYPES)):.2f}; no station type excluded "
            f"{p(lambda s: all(s['verdict'][t] not in EXCL for t in TYPES[:3])):.3f}; every station type excluded "
            f"{p(lambda s: all(s['verdict'][t] in EXCL for t in TYPES[:3])):.3f}; some DOL-train type excluded "
            f"{p(lambda s: any(s['verdict'][t] in EXCL for t in TYPES[3:])):.3f}; both "
            f"{p(lambda s: all(s['verdict'][t] in EXCL for t in TYPES[3:])):.3f}; T_fit 1.25 "
            f"{p(lambda s: s['t_fit'] == 1.25 and not s['cap_binds']):.3f}; cap binds "
            f"{p(lambda s: s['cap_binds']):.3f}; CPU-h {mean(lambda s: s['cpu_h']):.2f}")
        if option in ("aB2", "H", "R", "F"):
            pex = [p(lambda s, t=t: s["verdict"][t] in EXCL) for t in TYPES]
            line += (f"; not cleared {mean(lambda s: sum(d['unresolved'] for d in s['draws'])):.2f}; P(excluded) by "
                     "type " + "/".join(f"{x:.2f}" for x in pex)
                     + f"; Brier {sum(x * (1 - x) for x in pex) / len(pex):.3f}")
        if option == "H":
            line += (f"; graded points {mean(lambda s: sum(d['gp'] for d in s['draws'])):.2f}, certified_reference "
                     f"not finished {mean(lambda s: sum(d['gp'] and not d['cr_fin'] for d in s['draws'])):.2f}; "
                     f"continued_fit cannot finish {mean(lambda s: sum(d['nf'] for d in s['draws'])):.2f}")
        if option == "R":
            line += (f"; outcomes on graded points {mean(lambda s: sum(d['gp'] for d in s['draws'])):.2f} "
                     f"({mean(lambda s: sum(d.get('pts', 0) for d in s['draws'])):.2f} points, "
                     f"{mean(lambda s: sum(d.get('unm', 0) for d in s['draws'])):.2f} unmoved), certified_reference "
                     f"not finished {mean(lambda s: sum(d['gp'] and not d['cr_fin'] for d in s['draws'])):.2f}; "
                     f"no diagnostic can finish {mean(lambda s: sum(d['nf'] for d in s['draws'])):.2f}")
        if option == "F":
            line += (f"; outcomes on graded points {mean(lambda s: sum(d['gp'] for d in s['draws'])):.2f} "
                     f"({mean(lambda s: sum(d.get('pts', 0) for d in s['draws'])):.2f} points, "
                     f"{mean(lambda s: sum(d.get('unm', 0) for d in s['draws'])):.2f} unmoved, "
                     f"{mean(lambda s: sum(d.get('stl', 0) for d in s['draws'])):.2f} stalled), certified_reference "
                     f"not finished {mean(lambda s: sum(d['gp'] and not d['cr_fin'] for d in s['draws'])):.2f}; "
                     f"no diagnostic can finish {mean(lambda s: sum(d['nf'] for d in s['draws'])):.2f}")
        out.append(line)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sims", type=int, default=40000)
    ap.add_argument("--seed", type=int, default=20261019)
    ap.add_argument("--inputs", choices=("final", "reading", "hybrid", "v2", "k5a", "draft", "v1"), default="final",
                    help="final: the reading with STALL_RULE (owner decisions of 2026-10-18: R1-R6 confirmed, "
                         "STALL_RULE), as the runner at 46a5e82 builds it (revision of 2026-10-18, the final rules); "
                         "reading: the hybrid under the owner's session's reading of decision 1 (R1-R2, 2026-10-18) "
                         "as the runner at fb814f2 builds it (revision of 2026-10-18, later); "
                         "hybrid: the build of owner decisions (a) and (B) with owner decision 1 of 2026-10-17 (the "
                         "hybrid rule) as the runner at 69bab8b builds it (revision of 2026-10-18); v2: the same build "
                         "under K5 as approved, as reviewed (2026-10-17, late evening); k5a: v2 under the proposed "
                         "amendment K5a (P_NF 0; the main block only); draft: the revision before its review; v1: the "
                         "first version's two options, as frozen")
    ap.add_argument("--sens", action="store_true",
                    help="final, reading, hybrid, v2 or draft: the sensitivity runs after the main one")
    ap.add_argument("--part", choices=("all", "main", "sens"), default="all",
                    help="with --sens: print the main block, the sensitivity block or both (each run draws from "
                         "its own Random(seed), so the parts add up to the whole)")
    ap.add_argument("--sens-runs", default=None, metavar="I:J",
                    help="with --sens: the sensitivity runs I to J-1 only, so a long list can run in parts of a few "
                         "minutes; the parts, in order, add up to the whole")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
        return
    if a.inputs == "v1":
        for option in ("b", "a"):
            rng = random.Random(a.seed)
            sims = [one(rng, option) for _ in range(a.sims)]
            print("\n".join(summarize(sims, option)))
            print()
        return
    if a.inputs == "k5a":  # not in force: for the owner's choice on K5a (section 1.1 of the predictions file)
        print("under the proposed amendment K5a (not in force): the v2 inputs with P_NF 0 (an end the continued-fit "
              "procedure cannot move counts as finished)")
        print()
        rng = random.Random(a.seed)
        sims = [one(rng, "aB2", dict(p_nf={})) for _ in range(a.sims)]
        print("\n".join(summarize(sims, "aB2")))
        print()
        return
    option = dict(final="F", reading="R", hybrid="H", v2="aB2", draft="aB")[a.inputs]
    if option == "F" and a.part in ("all", "main"):
        t = trace_v2()
        print("the final rules (R1-R6 as confirmed and STALL_RULE, owner decisions of 2026-10-18), as built at 46a5e82: "
              "the trace probabilities where every diagnostic can finish are v2's: " + ", ".join(
                  f"{c} {t[c]:.3f}" for c in ("R2m", "R2b", "TIE", "MD", "BD", "R1", "NEWC", "NEW")))
        print("final P_GP_R (the primary-setting graded point: an R2b's or a MARGIN_DEPENDENT's R2): "
              + ", ".join(f"{c} {v:.2f}" for c, v in P_GP_R.items()) + "; P_GB (the band world graded): "
              + ", ".join(f"{c} {v:.2f}" for c, v in P_GB.items()) + f"; F_CR {F_CR}; U_CR_F {U_CR_F}; S_CR {S_CR} "
              f"(not finished {1 - F_CR - U_CR_F - S_CR:.2f}); C_CR_R "
              + ", ".join(f"{c} {v:.2f}" for c, v in C_CR_R.items() if v))
        print("final P_NF_F (a world no diagnostic can finish as built): "
              + ", ".join(f"{c} {v:.2f}" for c, v in P_NF_F.items()) + f"; OPT_B {OPT_B_R2B_TO_ACC}")
        print()
        rng, rr, rr_h, rr_r = (random.Random(a.seed), random.Random(a.seed + 1), random.Random(a.seed + 1),
                               random.Random(a.seed + 1))
        sims = [one(rng, option, rr=rr, rr_h=rr_h, rr_r=rr_r) for _ in range(a.sims)]
        print("\n".join(summarize(sims, option)))
        print()
    if option == "R" and a.part in ("all", "main"):
        t = trace_v2()
        print("the owner's session's reading of decision 1 (R1-R2, 2026-10-18), as built at fb814f2: the trace "
              "probabilities where every diagnostic can finish are v2's: " + ", ".join(
                  f"{c} {t[c]:.3f}" for c in ("R2m", "R2b", "TIE", "MD", "BD", "R1", "NEWC", "NEW")))
        print("reading P_GP_R (the primary-setting graded point: an R2b's or a MARGIN_DEPENDENT's R2): "
              + ", ".join(f"{c} {v:.2f}" for c, v in P_GP_R.items()) + "; P_GB (the band world graded): "
              + ", ".join(f"{c} {v:.2f}" for c, v in P_GB.items()) + f"; F_CR {F_CR}; U_CR {U_CR}; C_CR_R "
              + ", ".join(f"{c} {v:.2f}" for c, v in C_CR_R.items() if v))
        print("reading P_NF_R (a world no diagnostic can finish as built): "
              + ", ".join(f"{c} {v:.2f}" for c, v in P_NF_R.items()) + f"; OPT_B {OPT_B_R2B_TO_ACC}")
        print()
        rng, rr, rr_h = random.Random(a.seed), random.Random(a.seed + 1), random.Random(a.seed + 1)
        sims = [one(rng, option, rr=rr, rr_h=rr_h) for _ in range(a.sims)]
        print("\n".join(summarize(sims, option)))
        print()
    if option == "H" and a.part in ("all", "main"):
        t = trace_v2()
        print("hybrid (owner decision 1 of 2026-10-17, as built at 69bab8b): the trace probabilities where every "
              "diagnostic can finish are v2's: " + ", ".join(f"{c} {t[c]:.3f}" for c in ("R2m", "R2b", "TIE", "MD",
                                                                                         "BD", "R1", "NEWC", "NEW")))
        print("hybrid P_GP (an R2b graded at an unconverged profile point: certified_reference's): "
              + ", ".join(f"{c} {v:.2f}" for c, v in P_GP.items()) + f"; F_CR {F_CR}; C_CR "
              + ", ".join(f"{c} {v:.2f}" for c, v in C_CR.items() if v))
        print("hybrid P_NF_H (a world continued_fit cannot finish as built): "
              + ", ".join(f"{c} {v:.2f}" for c, v in P_NF_H.items()) + f"; OPT_B {OPT_B_R2B_TO_ACC}")
        print()
        rng, rr = random.Random(a.seed), random.Random(a.seed + 1)
        sims = [one(rng, option, rr=rr) for _ in range(a.sims)]
        print("\n".join(summarize(sims, option)))
        print()
    if option not in ("H", "R", "F") and a.part in ("all", "main"):
        t = trace_v2()
        print("v2 trace probabilities (the chance a diagnostic changes a read outcome of each kind): "
              + ", ".join(f"{c} {t[c]:.3f}" for c in ("R2m", "R2b", "TIE", "MD", "BD", "R1", "NEWC", "NEW"))
              + "; first version (option (a)): " + ", ".join(f"{c} {TRACE_A[c]:.2f}" for c in ("R2m", "R2b", "TIE",
                                                                                              "MD", "BD", "R1")))
        if option == "aB2":
            print("v2 P_NF (the chance a read outcome rests on a world the continued-fit diagnostic cannot finish "
                  "under K5 as approved): " + ", ".join(f"{c} {v:.2f}" for c, v in P_NF.items())
                  + f"; OPT_B {OPT_B_R2B_TO_ACC}")
        print()
        rng = random.Random(a.seed)
        sims = [one(rng, option) for _ in range(a.sims)]
        print("\n".join(summarize(sims, option)))
        print()
    if a.sens and a.part in ("all", "sens"):
        n_runs = sens_count(option)
        sel = tuple(int(x) for x in a.sens_runs.split(":")) if a.sens_runs else (0, n_runs)
        print("\n".join(sensitivity(a.sims, a.seed, option, sel)))
        if sel[1] >= n_runs:
            print()


if __name__ == "__main__":
    sys.exit(main())
