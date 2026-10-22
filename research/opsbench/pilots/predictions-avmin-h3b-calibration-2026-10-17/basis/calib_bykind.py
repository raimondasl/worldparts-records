"""The expected read outcomes not cleared, by outcome kind, that section 6.5 of PREDICTIONS-AVMIN-H3B-CALIBRATION.md
quotes (revision of 2026-10-18, as reviewed): calib_mc.py does not print them. Standard library only. It runs no
simulation, and writes nothing.

For each kind (R2m, R2b, R2a or R3, MARGIN_DEPENDENT, BAND_DEPENDENT, R1) the expected count is the number of read
outcomes of that kind, the 'category' means calib_mc.py prints (its first block; the same, draw for draw, under K5 as
approved and under the hybrid), times the chance such an outcome is not cleared. That chance is in closed form from
calib_mc.py's own inputs, as calib_mc.one draws it, averaged over the shared trace shift t ~ N(0, TRACE_SD^2):
* K5 as approved (v2): P_NF (1 - o) + (1 - P_NF) (1 - x) UNRESOLVED;
* the hybrid: P_NF_H [P_GP F_CR (1 - c) + 1 - P_GP F_CR] (1 - o)
  + (1 - P_NF_H) [P_GP (1 - F_CR) (1 - o) + P_GP F_CR (1 - c) (1 - x) UNRESOLVED + (1 - P_GP) (1 - x) UNRESOLVED],
with o, x and c the OTHER, trace_v2() and C_CR chances moved by t on the logit scale. The new-defect outcomes are left
out (about 0.01 in all).

Revision of 2026-10-18 (later): with --reading it also prints the row of the owner's session's reading of decision 1
(R1-R2, as built at fb814f2; calib_mc.py's 'reading' inputs), after the two rows above, which are unchanged:
* the reading: P_NF_R [F_c (1 - c) + 1 - F_c] (1 - o)
  + (1 - P_NF_R) [(1 - F) (1 - o) + F_c (1 - c) (1 - x) UNRESOLVED + F_0 (1 - x) UNRESOLVED],
with F = (1 - P_GP_R (1 - F_CR - U_CR)) (1 - P_GB (1 - F_CR - U_CR)) the chance every graded point finished, F_0 =
(1 - P_GP_R (1 - U_CR)) (1 - P_GB (1 - U_CR)) the chance every one finished and none converged, F_c = F - F_0, and c
the C_CR_R chance. With P_GB 0 and U_CR 0 it is the hybrid's (--selftest).

Revision of 2026-10-18 (the final rules): with --final it also prints the row of the final rules (R1-R6 as confirmed and
STALL_RULE, owner decisions of 2026-10-18, as built at 46a5e82; calib_mc.py's 'final' inputs), after the rows above,
which are unchanged. It is the reading's form with P_NF_F, U_CR_F and a stalled share S_CR, which finishes and can
change the decision as a converged reference can:
* F = (1 - P_GP_R (1 - F_CR - U_CR_F - S_CR)) (1 - P_GB (1 - F_CR - U_CR_F - S_CR)), F_0 = (1 - P_GP_R (1 - U_CR_F))
  (1 - P_GB (1 - U_CR_F)) (every point finished and each unmoved), F_c = F - F_0.
With S_CR 0 and the reading's inputs it is the reading's (--selftest).

    python -I calib_bykind.py [--reading] [--final] [<a calib_mc.py output; default calib_mc.hybrid.out.txt beside
        this file>]
    python -I calib_bykind.py --selftest
"""

from __future__ import annotations

import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = ("R2m", "R2b", "TIE", "MD", "BD", "R1")
NAMES = dict(R2m="R2m", R2b="R2b", TIE="R2a or R3", MD="MARGIN_DEPENDENT", BD="BAND_DEPENDENT", R1="R1")
CAT_RE = re.compile(r"^\s+(?:P8[abc] )?category (R2m|R2b|TIE|R1|MD|BD): mean ([0-9.]+) ")
CLEARED_RE = re.compile(r"^\s+read outcomes not cleared: mean ([0-9.]+) ")


def category_means(path):
    """The category means and the not-cleared mean of the first block of a calib_mc.py output."""
    means, nc = {}, None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("sensitivity"):
                break
            m = CAT_RE.match(line)
            if m and m.group(1) not in means:
                means[m.group(1)] = float(m.group(2))
            m = CLEARED_RE.match(line)
            if m and nc is None:
                nc = float(m.group(1))
    missing = [k for k in KINDS if k not in means]
    if missing:
        raise SystemExit(f"{path}: no category mean for {missing}")
    return means, nc


def over_shift(f, sd, n=4001, lim=8.0):
    """E[f(t)] for t ~ N(0, sd^2), on a grid of n points over +-lim sd."""
    tot = wsum = 0.0
    for i in range(n):
        z = -lim + 2.0 * lim * i / (n - 1)
        w = math.exp(-0.5 * z * z)
        tot += w * f(sd * z)
        wsum += w
    return tot / wsum


def main(argv=None):
    sys.dont_write_bytecode = True  # no __pycache__ beside calib_mc.py
    sys.path.insert(0, HERE)
    import calib_mc as M

    argv = sys.argv[1:] if argv is None else argv
    if "--selftest" in argv:
        return selftest(M)
    with_reading, with_final = "--reading" in argv, "--final" in argv
    argv = [a for a in argv if a not in ("--reading", "--final")]
    path = argv[0] if argv else os.path.join(HERE, "calib_mc.hybrid.out.txt")
    means, nc_sim = category_means(path)
    tr, u = M.trace_v2(), M.UNRESOLVED

    def v2(c, t):
        a, o, x = M.P_NF.get(c, 0.0), M.shifted(M.OTHER[c], t), M.shifted(tr[c], t)
        return a * (1 - o) + (1 - a) * (1 - x) * u

    def hybrid(c, t):
        a, g, f = M.P_NF_H.get(c, 0.0), M.P_GP.get(c, 0.0), M.F_CR
        cc = M.C_CR.get(c, 0.0)
        ch = M.shifted(cc, t) if cc > 0.0 else 0.0
        o, x = M.shifted(M.OTHER[c], t), M.shifted(tr[c], t)
        return (a * (g * f * (1 - ch) + 1 - g * f) * (1 - o)
                + (1 - a) * (g * (1 - f) * (1 - o) + g * f * (1 - ch) * (1 - x) * u + (1 - g) * (1 - x) * u))

    rows = [("K5 as approved (v2)", v2), ("hybrid (owner decision 1, as built at 69bab8b)", hybrid)]
    if with_reading:
        rows.append(("the owner's session's reading of decision 1 (R1-R2, as built at fb814f2)",
                     lambda c, t: reading(M, c, t)))
    if with_final:
        rows.append(("the final rules (R1-R6 as confirmed and STALL_RULE, as built at 46a5e82)",
                     lambda c, t: final(M, c, t)))
    print(f"category means (the first block of {os.path.basename(path)}): "
          + ", ".join(f"{NAMES[c]} {means[c]:.2f}" for c in KINDS))
    for label, fn in rows:
        vals = {c: means[c] * over_shift(lambda t, c=c, fn=fn: fn(c, t), M.TRACE_SD) for c in KINDS}
        print(f"read outcomes not cleared, {label}: " + ", ".join(f"{NAMES[c]} {vals[c]:.3f}" for c in KINDS)
              + f"; in all {sum(vals.values()):.3f}")
    if nc_sim is not None:
        print(f"read outcomes not cleared in that output's own block (simulated, every kind): {nc_sim:.2f}")
    return 0


def final(M, c, t, p_nf=None, u_cr=None, s_cr=None):
    """The final rules' chance that a read outcome of kind ``c`` is not cleared, at the shared trace shift ``t``: the
    reading's form with P_NF_F, U_CR_F and the stalled share S_CR (calib_mc.py's 'final' inputs unless given)."""
    return reading(M, c, t, p_nf=M.P_NF_F if p_nf is None else p_nf, u_cr=M.U_CR_F if u_cr is None else u_cr,
                   s_cr=M.S_CR if s_cr is None else s_cr)


def reading(M, c, t, p_nf=None, p_gp=None, p_gb=None, u_cr=None, c_cr=None, s_cr=0.0):
    """The reading's chance that a read outcome of kind ``c`` is not cleared, at the shared trace shift ``t`` (the
    module docstring's form; the inputs are calib_mc.py's 'reading' ones unless given). ``s_cr`` (the final rules):
    a point's chance to stall, which finishes and counts as a converged reference does; 0 for the reading."""
    p_nf = M.P_NF_R if p_nf is None else p_nf
    p_gp = M.P_GP_R if p_gp is None else p_gp
    p_gb = M.P_GB if p_gb is None else p_gb
    w = M.U_CR if u_cr is None else u_cr
    c_cr = M.C_CR_R if c_cr is None else c_cr
    a, g, b, f = p_nf.get(c, 0.0), p_gp.get(c, 0.0), p_gb.get(c, 0.0), M.F_CR + s_cr
    fin = (1 - g * (1 - f - w)) * (1 - b * (1 - f - w))
    fin_0 = (1 - g * (1 - w)) * (1 - b * (1 - w))
    fin_c = fin - fin_0
    cc = c_cr.get(c, 0.0)
    ch = M.shifted(cc, t) if cc > 0.0 else 0.0
    o, x, u = M.shifted(M.OTHER[c], t), M.shifted(M.trace_v2()[c], t), M.UNRESOLVED
    return (a * (fin_c * (1 - ch) + 1 - fin_c) * (1 - o)
            + (1 - a) * ((1 - fin) * (1 - o) + fin_c * (1 - ch) * (1 - x) * u + fin_0 * (1 - x) * u))


def selftest(M):
    """The reading's form with the hybrid's inputs (P_GB empty, U_CR 0) is the hybrid's, at several shifts; and its
    chance against a direct draw of calib_mc._read_r (100,000 draws a kind, at no shift)."""
    import random

    tr, u = M.trace_v2(), M.UNRESOLVED
    for c in KINDS:
        for t in (-1.0, 0.0, 0.7):
            a, g, f = M.P_NF_H.get(c, 0.0), M.P_GP.get(c, 0.0), M.F_CR
            cc = M.C_CR.get(c, 0.0)
            ch = M.shifted(cc, t) if cc > 0.0 else 0.0
            o, x = M.shifted(M.OTHER[c], t), M.shifted(tr[c], t)
            h = (a * (g * f * (1 - ch) + 1 - g * f) * (1 - o)
                 + (1 - a) * (g * (1 - f) * (1 - o) + g * f * (1 - ch) * (1 - x) * u + (1 - g) * (1 - x) * u))
            r = reading(M, c, t, p_nf=M.P_NF_H, p_gp=M.P_GP, p_gb={}, u_cr=0.0, c_cr=M.C_CR)
            assert abs(h - r) < 1e-12, (c, t, h, r)
    rng = random.Random(7)
    for c in KINDS:
        n = 100000
        k = sum(M._read_r(c, rng, M.P_NF_R, M.P_GP_R, M.P_GB, M.F_CR, M.U_CR, M.C_CR_R, tr, 0.0)["unresolved"]
                for _ in range(n))
        p = reading(M, c, 0.0)
        assert abs(k / n - p) < 4 * math.sqrt(p * (1 - p) / n) + 1e-9, (c, k / n, p)
    # the final rules (revision of 2026-10-18): with S_CR 0 and the reading's inputs the form is the reading's, and
    # it matches a direct draw of calib_mc._read_r with the 'final' inputs
    for c in KINDS:
        for t in (-1.0, 0.0, 0.7):
            assert abs(final(M, c, t, p_nf=M.P_NF_R, u_cr=M.U_CR, s_cr=0.0) - reading(M, c, t)) < 1e-15, (c, t)
    rng = random.Random(8)
    for c in KINDS:
        n = 100000
        k = sum(M._read_r(c, rng, M.P_NF_F, M.P_GP_R, M.P_GB, M.F_CR, M.U_CR_F, M.C_CR_R, tr, 0.0,
                          s_cr=M.S_CR)["unresolved"] for _ in range(n))
        p = final(M, c, 0.0)
        assert abs(k / n - p) < 4 * math.sqrt(p * (1 - p) / n) + 1e-9, (c, k / n, p)
    print("selftest: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
