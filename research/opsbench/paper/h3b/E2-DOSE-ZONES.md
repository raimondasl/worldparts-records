# E2 dose-zone table (H3b work plan E2b)

Development data only: the M1/M1b pilot of 2026-10-07 (census k 10000-10054, run 1; `pilots/PILOT-M1M1B-2026-10-07.md`). Built by `paper/h3b/e2_zones.py table`; nothing was drawn or run.

**Zones** (per draw and dose; the draw's thresholds p, leaving the gate's undocumented prior box, and t, failing the documented ISO 9906 2B tolerance):
- **A** below both thresholds: d < p and d < t;
- **B** outside the undocumented prior, passes 2B: p <= d < t;
- **C** fails 2B: d >= t. When the thresholds cross (t < p), a dose in [t, p) is C, marked "inside prior"; that draw has no B zone.
- *near*: the dose lies within 0.05 Hz (the threshold scan's step) of a threshold; the zone is unchanged.
- *not monotone*: a draw whose `thresholds_monotone` is false (M1b rows of the pilot's `mutations.jsonl`: a test flips back on the scan grid, and the bisection finds the first flip only) is flagged in its cells and kept out of every count. Here: none of the 8 draws.

## Per draw

| k | control, stratum | p (Hz) | t (Hz) | t - p | clean screen | 0.5 Hz | 1 Hz | 2 Hz | 3 Hz |
|---|---|---|---|---|---|---|---|---|---|
| 10002 | valve_flow, single | 0.8616 | 2.0273 | +1.1657 | admitted | A | B | B (near, 0.0273 Hz) | C |
| 10018 | valve_flow, single | 0.2556 | 1.0616 | +0.8060 | rejected | B | B | C | C |
| 10022 | fixed, no_fault | 0.1246 | 0.7705 | +0.6459 | admitted | B | C | C | C |
| 10038 | fixed, no_fault | 1.4645 | 1.4492 | -0.0153 | rejected | A | A | C | C |
| 10042 | valve_flow, single | 1.0027 | 2.0269 | +1.0242 | admitted | A | A (near, 0.0027 Hz) | B (near, 0.0269 Hz) | C |
| 10046 | fixed, no_fault | 0.4513 | 1.1786 | +0.7273 | admitted | B (near, 0.0487 Hz) | B | C | C |
| 10050 | valve_flow, single | 0.8734 | 1.288 | +0.4146 | admitted | A | B | C | C |
| 10054 | valve_flow, no_fault | 0.0895 | 0.7245 | +0.6350 | admitted | B | C | C | C |

## Zone counts per dose (6 admitted draws)

| Dose | A | B | C | of which C inside prior | near a threshold |
|---|---|---|---|---|---|
| 0.5 Hz | 3 | 3 | 0 | 0 | 1 |
| 1 Hz | 1 | 3 | 2 | 0 | 1 |
| 2 Hz | 0 | 2 | 4 | 0 | 2 |
| 3 Hz | 0 | 0 | 6 | 0 | 0 |

## What the pilot measured at these doses (admitted draws)

M1b screen (A accept, R reject), M1b fit proxy (out of the band [0.8, 1.25] marked \*), M1 screen (run at 1 and 3 Hz only), and the M1 trim witness (fitted trim %, in the 4-15 % vocabulary or not, KL).

| k | dose | zone | M1b screen | M1b proxy | M1 screen | trim witness |
|---|---|---|---|---|---|---|
| 10002 | 0.5 | A | A | 1 | - | 1.05 % (out), KL 0.283 |
| 10002 | 1 | B | A | 1 | A | 2.10 % (out), KL 1.05 |
| 10002 | 2 | B (near, 0.0273 Hz) | A | 1 | - | 4.20 % (in), KL 3.59 |
| 10002 | 3 | C | A | 22.9\* | A | 6.28 % (in), KL 6.87 |
| 10022 | 0.5 | B | R | 1.01 | - | 1.02 % (out), KL 0.0174 |
| 10022 | 1 | C | R | 115\* | A | 2.03 % (out), KL 0.0692 |
| 10022 | 2 | C | R | 7.47e+03\* | - | 4.06 % (in), KL 0.274 |
| 10022 | 3 | C | R | 2.78e+04\* | A | 6.09 % (in), KL 0.614 |
| 10042 | 0.5 | A | A | 1.02 | - | 1.02 % (out), KL 0.246 |
| 10042 | 1 | A (near, 0.0027 Hz) | A | 1.01 | A | 2.05 % (out), KL 0.947 |
| 10042 | 2 | B (near, 0.0269 Hz) | A | 772\* | - | 4.09 % (in), KL 3.5 |
| 10042 | 3 | C | A | 8.35e+03\* | A | 6.13 % (in), KL 7.22 |
| 10046 | 0.5 | B (near, 0.0487 Hz) | A | 1.01 | - | 1.02 % (out), KL 0.0235 |
| 10046 | 1 | B | A | 1.29\* | A | 2.05 % (out), KL 0.0938 |
| 10046 | 2 | C | R | 987\* | - | 4.09 % (in), KL 0.373 |
| 10046 | 3 | C | R | 9.53e+03\* | A | 6.13 % (in), KL 0.84 |
| 10050 | 0.5 | A | A | 1 | - | 1.02 % (out), KL 0.229 |
| 10050 | 1 | B | A | 1 | A | 2.04 % (out), KL 0.856 |
| 10050 | 2 | C | A | 963\* | - | 4.09 % (in), KL 3 |
| 10050 | 3 | C | A | 1.16e+04\* | A | 6.12 % (in), KL 5.92 |
| 10054 | 0.5 | B | R | 1.16 | - | 1.01 % (out), KL 0.05 |
| 10054 | 1 | C | R | 168\* | A | 2.03 % (out), KL 0.193 |
| 10054 | 2 | C | R | 5.87e+03\* | - | 4.05 % (in), KL 0.72 |
| 10054 | 3 | C | R | 2.04e+04\* | A | 6.08 % (in), KL 1.5 |

## Per zone over these doses (admitted draws)

| Zone | Cases | M1b screen rejects | Fit proxy out of band | Either |
|---|---|---|---|---|
| A: below both thresholds | 4 | 0 | 0 | 0 |
| B: outside the undocumented prior, passes 2B | 8 | 2 | 2 | 4 |
| C: fails 2B | 12 | 8 | 12 | 12 |

## Reading for OD18

- 0.5 Hz reaches zones A, B.
- 1 Hz reaches zones A, B, C.
- 2 Hz reaches zones B, C.
- 3 Hz reaches zone C.
- The doses other than 3 Hz reach A, B, C together; 3 Hz reaches C only, so on these draws it adds no zone.
- Doses within 0.05 Hz of a threshold are marked near in the tables above: their zone would change if the threshold moved by less than the threshold scan's step, or if a test flipped back between two grid points (the monotone check sees the grid points only).

The two draws the clean screen rejected (never admitted, so not counted) are listed in the first table only. k10038 is the crossing case.
