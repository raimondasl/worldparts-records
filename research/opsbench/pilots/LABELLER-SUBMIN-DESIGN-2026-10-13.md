# Design note v3: sub-minimum faults in the witness labeller

**Date:** 2026-10-13 (v2 and v3 the same day).

**Status: v3, decisions taken, ready to build.** Nothing is built and nothing was run.
- **Decisions taken.** On 2026-10-13 the owner took every recommendation of v2 §1, Decisions 1–5 (§1). He also took the severity check's advice (`paper/SEVERITY-PROXY-CHECK-2026-10-13.md`): drop the joint-plausibility and Bayes-error numbers; keep best-answer-graded, threshold distance and edge flags as descriptions. This rule is that check's component 6.
- **Reviews.** v3 applies every fix review 2 asks for (N1–N8, P1–P5, C1–C4, I1–I6; `LABELLER-SUBMIN-REVIEWS-2026-10-13.md`). Each point was first checked against the code at d877b26 and the 10-08 records. §14 maps each point to what changed. Review 1's points stay mapped in §13.
- **Predictions are frozen in a separate file:** `LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md`. Its cells are frozen by the commit that adds them, pushed before any labeller run, smoke runs included (§8.1).
- **v3 check.** An independent check of v3 (2026-10-13) asked for four changes before the freeze, ten build-spec fixes (E1–E10), two minor ones (E11, E12) and some wording. They are made in this note, the predictions file, the framework, the plan and the queue. §15 maps each item to what changed.
- **New in v3 and not asked for by a review:** Default 25, the fill twin (two simulations per setting). It stops a threshold tie at the gold class from being reported as absorbed only because of search order. The owner may object to it, as to any default.
- v3 replaces v2 in place. v1 is not kept in the repository.

**Item:** the accepted pre-freeze item "Labeller: sub-minimum faults admitted":
- `paper/OBJECTIONS.md` §5 item 1;
- `paper/PLAN-MID-NOVEMBER-2026-10-09.md`, week 0;
- v1 bar item 3: "D1 has been refitted with sub-minimum faults allowed, and its class is stated for each reading";
- `pilots/LABELLER-QUEUE.md` §1 and the D1 entry of §2.

**What was read (read only):**
- **Code:** worldparts-opsbench master `d877b26`. `research/labeller.py` is unchanged since `1b8fc13` (the review build `13763a7` plus a removable import guard). `generators/`, `validation/` and `opsim/` are unchanged since `28b89e2`.
- **Records:** `D:/worldparts-data/labeller/runs/dev-20261008-review` and `-review-B`: records, logs, the 49 certificates, and `reverify.sh`.
- **AV-min:** `AVMIN.md` §8, §9.5, §9.5a, §10.3, §17a and §19; the AV-min results files for the tie draws; AV-min's k13024 decision (`calib-fresh-20261008-k13024`, for the host); the five k13xxx pickles (hashed only).
- **Notes:** VALIDITY-FRAMEWORK, OBJECTIONS, PLAN-MID-NOVEMBER, LABELLER-QUEUE, the STUDY-PLAN's relabel rule, and the severity check.

**Words.** "D1" is always the draw (0bc65c2 dev ops-f3-002 attempt 0). The owner's choices are "Decision 1" to "Decision 5". Technical choices are "Default 1" to "Default 29".

---

## 0. Summary for the owner

**What changes.**
- A new switch, `--sub-minimum on`. The default is `off`, and then every old run gives the same classes and numbers. (The record gains one field and the code hash changes.)
- With the switch on, a fault may also sit below its minimum, anywhere in the lower part of the ticket's plausible range. Such a fault never enters the answer, as the ticket says: "A fault counts only at or above its minimum magnitude".
- So D1's gold class now has worlds: the throttle plus a trim just below 4 %.
- Every non-identifiable result then gets a label: **interior**, **threshold tie**, **near-threshold**, **gold near threshold** or **undecided**. Each label is backed by certificates that `--verify` re-checks.

**The rule in plain words.**
- **One tolerance, τ,** is the grader's tolerance at the minimum.
  - Primary: the largest tolerance the range rule admits, 17.5 % of the ticket's plausible range (trim 2.6 pp, air 1.05 pp, throttle 14 pp).
  - Reported beside it: the A5.1 floor (trim 1 pp, air 0.5 pp, throttle 5 pp).
- **Interior:** a world with a different answer fits within the margin, and moving any minimum, of that world or of the true world, by up to τ does not make the two answers overlap. (A fault whose move cannot merge the answers may sit closer than τ. Example: on k10002, a worn pump 5.19 pp above its minimum in a world whose answer differs through air entrainment.)
- **Threshold tie:** there is no interior world. The best second-answer world, moved just across its minimum, also fits within the margin. That moved world is its *twin*, and its answer overlaps the gold.
- **Near-threshold:** there is no interior world. The twin was built and does not fit. The data separate the two sides of the minimum, but the second answer depends on a minimum less than τ away.
- **Gold near threshold:** there is no interior world, and the answers overlap only when a fault of the true world, itself less than τ from its minimum, is moved across it. No twin is built, so the data are not tested. On k12000, k13016, k13024 and k13064 a world answering "no fault" can never be interior at the primary tolerance, for this reason.
- **Undecided:** the twin could not be built (simulator error, not a member, or its answer does not overlap the gold), or the budget ran out.
- An interior label is certified by its world. A tie is certified by the twin pair. The claim "no interior world exists" is bounded by the search.

**Decisions taken (owner, 2026-10-13).**

| Decision | Taken |
|---|---|
| 1. What "interior" and "threshold tie" mean; the primary tolerance | Option A, reach of one τ from every deciding minimum. τ at the range-rule bound ("hi") is primary; the A5.1 floor ("lo") is reported. The twin separates a tie from a near-threshold case |
| 2. Sub-minimum faults in H3 | The primary documented space. The 10-08 space is the `classic` reading |
| 3. Distractors the ticket lists (air entrainment) | May be witness answers, flagged `distractor_only`, reported per fault family |
| 4. The parsimony sentence on HEAD tickets | `parsimony_pairs`, counting counted faults, "as well" = within the same margin; primary on tickets that state the sentence; the other readings reported beside it |
| 5. AV-min's report labels | Renamed (documents only), so "interior", "threshold tie" and "near-threshold" mean only what this note defines |
| Severity proxy | Drop the joint-plausibility and Bayes-error numbers; keep best-answer-graded, threshold distance and edge flags as descriptions |

**What runs first: stage A, after an ask.**
- Run the test suite.
- Fix the re-verification of the 49 certificates of 10-08 and run it. 34 of them fail today for an environmental reason: their source folder `opsbench-labeller` no longer exists.
- D1 in both settings, with trim and air profiles that cross the minimum.
- Expected about 2.3 CPU-hours (cap 3.3), one process at idle priority. Then a report, and an ask before stage B.

**Cost (§9).**
- Expected about 15.6 CPU-hours, caps 24.0:
  - A: 2.3 (cap 3.3);
  - B: 9.5 (cap 15.6), run 1's six M1 draws and three clean draws, both settings;
  - C: 3.8 (cap 5.2), six AV-min tie draws, wide only.
- With the recommended speed-ups S1, S4 and S8: about 10.7 (caps 17.5).
- v2's speed-up S3 is dropped: it would undo the M1 and B2 fixes.
- The plan allotted 7. The severity check proposes releasing the 5 hours the plan set aside for the severity proxy; 7 + 5 = 12 would cover the expected cost with the speed-ups, not the caps.

**The claim rule** (plan §1.5 and D2, Oct 21). D1 counts as having an interior second answer only if its `primary` label in the wide setting, at the primary tolerance (hi), is interior at the primary margin, power ≤ 0.10 (KL 0.0660; OBJECTIONS §5 item 4, accepted by the owner in the pre-freeze list). The labels at ln 3 and ln 10 are reported beside it. AV-min's margin today is ln 3 (AVMIN.md); the plan (`PLAN-MID-NOVEMBER-2026-10-09.md`, "One range table and one margin") moves both tools to power ≤ 0.10 before H3.

**Headline predictions** (`LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md`, to be frozen before any run):
- D1: the gold class fits in both settings (best gold-class KL ≤ 10⁻⁵; confidence 0.85 narrow, 0.8 wide).
- D1 narrow: threshold tie at the primary tolerance (0.8), interior at the floor (0.9).
- D1 wide, the claim-rule cell: interior at the primary tolerance at power 0.10 (0.5). Reported beside it: interior at ln 3 (0.65) and at ln 10 (0.7).
- No interior label at the primary tolerance on any clean or AV-min tie draw (0.85; on four draws part of this holds by construction and is not scored).

---

## 1. Decisions (taken by the owner on 2026-10-13)

The options not taken are kept briefly, for the record.

### Decision 1. What "interior" and "threshold tie" mean, and the primary tolerance

**Taken: option A, with τ at hi primary and lo reported.**
- **A, reach.** Interior needs a reach of at least one τ from every minimum whose move could merge the two answers (§6.1). The twin then separates a tie from a near-threshold case.
- **Not taken:**
  - **B, data separation** (AV-min's earlier usage and the severity check's proposal): a witness is interior when its own sub-minimum world does not fit within the margin. No tolerance is used.
  - **C, both:** interior only when A and B both say so.
- The record carries both facts for every label: reach, and the twin's KL (§6.2). So counts under B and C are reported as sensitivity readings.

**Why hi.**
- Both brackets come from rules the solver never sees: τ_hi from the range rule (`RANGE_RULE` 0.35 applied to the ticket's declared range), τ_lo from the A5.1 floor (`floor_for`). Only the range itself is declared. (v2 said hi comes "from the ticket's own range", as if that made it visible. It does not; review 2, I6.)
- So the argument for hi is the direction only. hi makes "interior" the harder claim, which framework §6 allows for hidden rules.
- **Why the owner's 10-12 rule does not carry over.** That rule says the grader's real tolerance decides, with a label (framework §6). It is for grading a gold magnitude, where the gate supplies a tolerance. Here τ is needed at a fault's minimum, which is a counting threshold, and for golds of "no fault". The gate gives no tolerance at either. So τ is taken from the two rules above, and both brackets are reported.

**What the paper says under each option** (v2's table, kept for the record; the predicted outcomes are in the frozen file):

| Option | D1 narrow (the trim 4.09 % certificate) | D1 wide | Other consequences |
|---|---|---|---|
| **A, hi (taken)** | threshold tie; interior at the floor | interior, reported per family (trim and air) | AV-min's D1 witness (air 3.99 %) is near-threshold at hi and interior at the floor |
| A, lo | interior (trim 5.0 % fits at KL 1.1·10⁻⁴) | interior | the paper would say interior is judged at the floor, a rule the solver never sees |
| B | threshold tie (its twin fits) | trim family: tie. Air family: interior (its sub-minimum world is about 27 nats behind; AV-min: 54 Δχ², §17a) | a fault that no logged value sees (pipe scaling on ops-f3-006, class A in framework §7) becomes a "tie" |
| C | threshold tie | interior only if an air world at ≥ 4.05 % fits | the smallest interior count |

**The tie zones** (minimum ± τ; the lower end is capped at the lowest magnitude that has an effect, §5.2):

| Fault | Minimum | Zone at hi (primary) | Zone at lo |
|---|---|---|---|
| worn_pump | 5 pp | 0–10.25 | 4–6 |
| pump_running_slow | 3 % | 0.375–5.625 | 2–4 |
| wrong_impeller_or_trim | 4 % | 1.375–6.625 | 3–5 |
| blocked_suction_strainer | 0.3 m | 0–0.825 | 0.2–0.4 |
| low_suction_level | 0.5 m | 0–1.025 | 0.4–0.6 |
| air_entrainment | 3 % | 1.95–4.05 | 2.5–3.5 |
| throttled_valve | 20 % | 6–34 | 15–25 |
| check_valve_passing | 3 % | 0–6.5 | 2.4–3.6 |
| clogged_filter | 1.3 × | r0 (at least 1)–1.65 | 1.3 ± max(0.039, 0.01 bar / rated drop) |
| pipe_scaling | 8 × | realised ratio–16.6 | 6.4–9.6 |
| leak | 2 % | 0–5.5 | 1.6–2.4 |
| uv_lamp_degraded | 20 pp | max(a0, 9.5)–30.5 | 17–23 |
| pressure_sensor_fault | 2 × accuracy | 0–4.1 × accuracy | 1.5–2.5 × accuracy |
| flow_sensor_fault | 1 % | 0–2.05 % | 0.75–1.25 % |

On D1 narrow no trim witness can be interior at hi: the as-built pump fails ISO 9906 2B from 6.5 %, which is below 6.625 %.

### Decision 2. Sub-minimum faults as the primary documented space in H3

**Taken: yes.** The primary W_D is the ticket's declared space, including faults below their minima. The 10-08 space is reported as the `classic` reading. The documented-only reading, when built, admits sub-minimum faults too.
- The paper says: "both answers fit D1". The sentence "only the wrong answer fits the documented worlds" is retired.
- New non-identifiable classes on clean draws are expected only near minima. They are reported apart (k12000 is predicted to be one).
  - Whether experiment E4's raw rate pools them is an H3b item (plan, H3b draft: "how boundary ties count in E4"). The plan keeps the raw rate primary, while framework §4 says boundary cases are never pooled with interior second answers. Until H3b decides, they are reported apart.
- The paper also says that sub-minimum pipe scaling lets the no-fault class carry main-pipe roughness up to 8 × the stated value. That is beyond our wide box (4 ×) and narrow box (2 ×), but the ticket declares it.
- **Not taken:** `classic` primary. The paper would then have to explain why "counts only at or above its minimum" is read as "cannot exist below it", and OBJECTIONS §0 item 1 would stay open.

### Decision 3. Distractors as witness answers

**Taken: admit.** The ticket lists air entrainment as a possible fault. Dropping it because the generator never plants it would use the generator's sampling, which framework §6 forbids for dismissing an alternative.
- Every certificate is reported with its fault family. Certificates that rest only on a distractor are flagged `distractor_only`.
- The paper says, for example, "D1 wide is interior through the trim family and through the air family" (whichever the run gives), with the flag.
- **Not taken:** exclude. A reading that drops answers naming a fault the generator never plants may be shown, never used as primary.

### Decision 4. How the parsimony sentence on HEAD tickets is read

**The sentence** (k12000's ticket, line 49): "Candidates are taken in this order: `none`, then single faults, then pairs. A pair is a candidate only when `none` and every single fault fail to explain the data, so do not report a pair when no fault or one fault explains the data as well." D1's ticket does not have it.

**Taken:**
- `parsimony_pairs` (the explicit pair clause), with a "single" being one *counted* fault and "explains as well" meaning "within the same margin μ". It is primary on tickets that state the sentence.
- Reported beside it: the main class (no parsimony), the fitted count (as AV-min counts, `n_fitted`), and `parsimony_order` (the order between `none` and singles).
- A `parsimony_conflict` means the key contradicts the stated rule (class B). It counts as class B only when a simpler world within the margin is itself interior with respect to the gold (any one; §5.6). Otherwise it is labelled `parsimony_conflict (boundary)`, a boundary case (framework §4).
- **Combined with Default 11** (`unforced` primary for rates), the primary reading is `primary`: `parsimony_pairs` (counted) applied to the unforced rows (§5.6; review 2, N5).
- **D1 (OBJECTIONS C1).** D1's ticket has no sentence, so no parsimony class applies to it. A counterfactual reading applies HEAD's sentence to D1 and is reported, never used as a class.

**What the paper says** (v2's table, wide setting, ln 3 unless stated; the frozen cells are in the predictions file):

| Reading | k10042 M1 at 2 Hz | k10022 M1 at 2 Hz | k13016 | k12000 |
|---|---|---|---|---|
| no parsimony (the main class) | NI | NI | NI | NI |
| pairs, counted (taken) | absorbed | NI | absorbed | NI |
| pairs, fitted | NI | NI | absorbed | NI |
| order, counted | absorbed | absorbed | absorbed | parsimony_conflict (boundary) |

### Decision 5. Renaming AV-min's labels

**Taken: rename.**
- The paper uses "interior", "threshold tie" and "near-threshold" only as defined here (§6.3).
- AV-min's report labels become descriptive:
  - "sub-minimum excluded": the winning world is not clamped at a minimum, and its sub-minimum refit and its threshold twins (where built) lie outside the margin AV-min's R3 uses;
  - "twin tie": a threshold twin, or a world with a fault clamped at its minimum, lies within that margin and grades differently.
- **Applied on 2026-10-13** in this worktree: framework §4 and §7, and the plan's glossary. Results files are not changed (review 2, I5); glossary notes say how to read their old words.
- **AVMIN.md** lives in the benchmark repository and is changed by the build. Its proposed text is Appendix A. No AV-min code changes: `agentview/` uses neither word.
- The paper says of D1's AV-min witness: "sub-minimum excluded (54 Δχ² behind); near-threshold at the range-rule tolerance; interior at the floor". The last two apply this note's words to AV-min's observed-data fits; they are not a labeller result.

---

## 2. Defaults taken (the owner may object; no decision is needed)

| # | Default | Reason |
|---|---|---|
| 1 | The switch is off by default | old results rerun class for class, number for number |
| 2 | Ranges come from `validation.spec.MAGNITUDE_RANGE` and are checked at start-up against the bundle's `task.json` vocabulary. The check is numeric for physical faults and the flow sensor. For the pressure sensor it is an exact text check of two vendored strings: `task.json`'s "2 to 6 x the transmitter's stated accuracy, signed" (the counted range) and `task.md`'s table row (minimum 2 ×, range −6 to 6 ×). A mismatch gives `out_of_scope` | the range used is provably the ticket's. The sensor sub-minimum zone rests on `task.md` only (I3) |
| 3 | Effective lower edges (L_eff). uv_lamp_degraded starts at the documented ageing deficit a0. clogged_filter below the world's own record-end ratio r0, and pipe_scaling below the world's realised roughness ratio, have no effect. low_suction_level at 0 puts the mean level *at* the minimum operating level (opsim `level_shift`); it is not "absent" (absent is the hypothesis without the fault). On the sub side τ is capped at m_min − L_eff. A sub-minimum fault with no effect is dropped from a world before the flip test | critique minor 3 |
| 4 | Sub-minimum sensor faults appear only as twins of a counted sensor witness, never as nuisances of the gold class | no draw in this round needs them. Nuisances given only to the gold class would tilt the bounded results toward acceptance (minor 8). The PT-102 question (AVMIN §19) is a separate H3 item |
| 5 | The pair rule counts counted faults only. A sub-minimum fault is not a fault | the ticket's limit is on answers. Effect: narrow k10002 may hold a worn pump plus a sub-minimum trim, but not a worn pump plus a counted trim (both act on `pump:TP1`) |
| 6 | At most two physical faults (counted or not) and one sensor fault per world. No stage-2 extra sub-minimum fault: v1's D-8 is dropped, together with its `own_faults` reading | keeps the number of free parameters fixed for this round (OBJECTIONS §4 item 12). Listed in `bounded_by` |
| 7 | With the switch on, narrow means "narrow nuisance boxes, ticket ranges for physical faults, and the generator's box (2.5–5.5 × accuracy) for counted sensor faults". It is no longer called a generator-prior reading. Narrow sensor twins at 2 × accuracy are not members, so they are `undecided` | critique M8 and minor 4; review 2's wording point |
| 8 | `mag_margin` and `generator_policy` give a class only, with no threshold labels | `mag_margin`'s counted trims start at the generator's prior (5 %), so no twin pair exists inside it (minor 1). `generator_policy` admits no sub-minimum world |
| 9 | With the switch on, the early stop fires only on a world that is interior at hi | an early stop on a tie-type witness biased labels toward tie (M1) |
| 10 | Gold-class fill: when w* is not documented, the best overlapping hypothesis and the best gold-class side variant get a stage-1 fit after any stop. Cap 300 s per setting | KL_o must not stay a stage-0 bound (M1) |
| 11 | Forced candidates (stage 1f) come from AV-min's tie worlds. Cap 300 s per setting. `unforced` is the primary row set for rates, combined with Decision 4 in the reading `primary` | the study plan's relabel rule covers absorbed or clean draws and says "the raw rate stays primary" (minor 7); review 2, N5 |
| 12 | Threshold step order: flip test on every row, twin, buffered refits, interior twins, then a fill-up capped at 40 % of the step's 600 s | B2; N3 |
| 13 | Twins sit at m_min ± ε, with ε = 10⁻⁶ × (U − L). T⁻ is T moved by exactly 2ε | B1; N6. Independent of the 10⁻¹² and 10⁻⁹ slacks in the code, and of "at or above" against "larger than twice" |
| 14 | Reach is decided from a refit's own bounds, otherwise with a relative tolerance of 10⁻⁹ | M2 |
| 15 | The flip closure covers both worlds: the witness and w* | M3, option 1 |
| 16 | v1's far-side reach K⁻ is not built | no label uses it; saves a refit (M9) |
| 17 | The twin of an interior candidate is also built when the step's budget allows. Its flip set S_int is the smallest set of the candidate's faults, at any distance, whose move across the minimum makes the answers overlap (§6.1) | gives the counts under options B and C of Decision 1 (sensitivity readings); N7 |
| 18 | τ is evaluated at m_min | one number per fault; the zone is about the threshold |
| 19 | The seed guard accepts exactly five k13xxx pickles, by sha256 | does not open AV-min's whole development block (minor 6) |
| 20 | `--verify-root` instead of recreating the removed worktree | B3. C: is nearly full, and no new worktree is needed |
| 21 | Bands walk outward from the profiled world's own magnitude in both directions. A direction stops at the grid end or after two consecutive points above KL 23.03. The grid is the cap (no other point limit). A direction's edge at a margin is the last point before the first point that fails (not a member, or KL above the margin) | minor 10; C2; P3 |
| 22 | Budgets: D1 30 CPU-min per setting (as on 10-08); HEAD draws 20 (the stations exhausted 15 on 10-08) | |
| 23 | uv's sub-minimum range starts at a0, not at 0. AV-min uses 0: a known divergence, with no AV-min change now | a deficit below a0 contradicts plant.md's documented ageing |
| 24 | Source roots: D1 from `D:/worldparts-data/census/src-0bc65c2`. HEAD draws from a new source copy `D:/worldparts-data/census/src-d877b26`: a `git archive` of master d877b26, with a `.census-commit` file holding the full commit (as `src-0bc65c2` has). Its pins are checked against HEAD-28b89e2 at start-up. With the switch on, a source root whose commit resolves to None is refused | the same practice as for D1; no worktree on C:; a copy cannot change while the runs go. `check_source_root` reads `.census-commit` (L452–454), and an archive has no `.git` (I2) |
| 25 | **Fill twin** (new in v3). After the gold-class fill, take the best gold-class world within the largest margin that has a sub-minimum fault within τ_hi of its minimum. Evaluate it with that fault at c⁺ and at c⁻ (two simulations; every other nonlinear parameter unchanged, biases re-profiled). When the c⁺ world is a member of W_D⁺ under the setting's pair rule, both worlds enter the rows (source `fill_twin`). The c⁺ world is a disjoint row; the pair is a ready twin pair (T and T⁻ with no refit). `classic` excludes these rows | without it, a threshold tie at the gold class is reported as absorbed whenever the search order never fits the counted side, and the step cannot repair that, because it runs only on non-identifiable classes. Expected effect this round: k10002 M1 at 2 Hz, wide, power 0.10 only. Cost: two simulations per setting |
| 26 | Reading refits (`reading_refits`, L3639) get a cap of 600 s per setting, both readings together. A started refit finishes; a reading the cap stops is recorded as bounded | C1: on 10-08 they cost 167–584 s per non-identifiable train setting, and D1 used 310 s (narrow) and 296 s (wide) |
| 27 | When w* is documented, w* enters the rows as a row at KL 0 (source `w_star`) in every reading that admits it. With the switch off, it still enters only through `kl_o_doc` (L2693), as today | N4: the parsimony readings need it; a documented single-fault gold then drops every pair witness |
| 28 | The band runs after the threshold step and the labels. Its rows enter the classes and labels, as in today's code (L3492–3494), but only through the flip test: a band row can make a label interior; it builds no twin. `class_before_band` and `labels_before_band` are kept | N4. A band point that fits beyond τ is a real interior world, so it is not hidden; the labels before the band stay comparable with draws that have no band |
| 29 | Side variants are deduplicated by their set of (fault, host, side). The first in enumeration order keeps its id; the others are recorded as `duplicate_of` | review 2: rules (a) and (b), and the variants of H*'s splits, overlap |

---

## 3. The labeller today (`research/labeller.py` at `1b8fc13`)

### 3.1 Documented worlds W_D

**A world** is w* with a `Delta`:
- physical faults (name, magnitude, host);
- the as-built pump of each running unit (f_q, f_h, s_h, f_l, s_l);
- the direct-on-line (DOL) frequency;
- hidden leaves (roughness ratios, minor-loss multipliers);
- an optional sensor fault.

**`member_flags`** (L2779) passes a world when:
- each as-built pump is in the setting's box, meets ISO 9906 2B at the catalogue guarantee point, and has a strictly falling curve;
- every hidden leaf is in its box;
- the DOL frequency is in its band;
- every physical fault magnitude is in [m_min − 10⁻⁹, m_max + 10⁻⁹];
- a leak exponent is in [0.5, 1].

Note: `counted` (L1594) needs m ≥ m_min − 10⁻¹². So a magnitude between m_min − 10⁻⁹ and m_min − 10⁻¹² is a member but does not count. The twins of §6 stay clear of both slacks.

**Sensor-fault magnitudes** are bounded by the hypothesis: narrow 2.5–5.5 × accuracy, wide 2–6 × accuracy.

**Membership is a hard gate** for every witness, overlapping world and misfit world. The ISO penalty in the search (weight 10⁴) is soft, and a non-member optimum is projected onto W_D (`_project`, one evaluation).

### 3.2 Settings and readings

| | Narrow (generator's nuisance priors) | Wide (stated tolerances plus assumed physical ranges) |
|---|---|---|
| As-built box | f_q .95–1.05, f_h .97–1.03, s_h ±.03, f_l .90–1.25, s_l ±.10 | f_q .92–1.08, f_h .95–1.05, s_h ±.05, f_l .85–1.30, s_l ±.15 (wider for pumps ≤ 10 kW). 2B and a falling curve in both settings |
| DOL frequency | f_nom exactly | f_nom ± 0.5 Hz |
| Roughness ratio; minor-loss u | [0.5, 2]; [0.9, 1.1] | [0.25, 4]; [0.7, 1.3] |
| Sensor biases | generator half-widths | stated accuracy |
| Pairs | component-disjoint (`component`, L719: worn pump, trim, reverse rotation and air entrainment all act on `pump:<host>`) | any two distinct names |

**Readings:**
- **`mag_margin`:** a *counted* physical fault must lie in `generators.station.MAG_PRIOR` (trim [5, 12], worn [6, 18], throttle [25, 60], pipe scaling [10, 40]). Only counted faults are checked (`reading_ok`, L2647), with a 10⁻⁹ slack.
- **`generator_policy`:** only worlds the archetype's generator draws, with every magnitude in MAG_PRIOR.
- **Lost witnesses:** when a reading loses every witness, its two best admissible hypotheses are refitted inside the prior (`reading_refits`, L3639; called at L3486–3491). These refits enter `search.fits`, so they also enter the main class rows.
- **Documented-only** is not built.

### 3.3 Hypotheses and search

**Hypotheses** (`enumerate_hypotheses`, L1787):
- none;
- every single (fault × host);
- H* (w*'s counted faults);
- H* plus one more fault, under the setting's pair rule. This happens only when H* is a single fault with no sensor fault;
- H*'s equal-name splits;
- sensor hypotheses (`S` ids from the same counter, after the physical ones).

**Search:**
- **Stage 0:** 25 % of the budget; magnitudes only.
- **Stage 1:** the two best disjoint hypotheses by stage-0 KL; the best overlapping one when w* is not documented; capped lists; pairs of the best singles. Up to five starts. The Latin-hypercube starts are seeded by task, setting and hypothesis id.
- **Stage 2:** per-leaf refits of up to two finalists.
- **Early stop:** any member robust-disjoint world at KL ≤ 0.066 (`_early`, L2470).

**`--band`** profiles only the best robust witness. Its refits enter `search.fits`, and `decide` reclassifies after the band (L3492–3494), so band rows enter the classes today. On D1 wide it failed, because that witness has no trim.

**`--verify`** takes one certificate path (L3849, L3867–3870).

### 3.4 Gold, disjointness and classes

**Gold:** counted faults with (value, tol_lo, tol_hi), where tol_lo is the A5.1 floor and tol_hi = max(tol_lo, ½ · 0.35 · (U − L)) (`tol_bracket`, L1580).

**Equal-name answers are disjoint at bracket b** when |a − b| > tol_b(a) + tol_b(b). Robust means disjoint at hi; tol-dependent means disjoint at lo only.

**Classes per margin, in this order** (`classes_of`, L2685):
1. a robust witness ≤ μ gives NI;
2. else a tol-dependent witness gives NI(tol);
3. else KL_o ≤ μ gives absorbed (KL_o is 0 when w* is documented, `kl_o_doc`, L2693);
4. else misfit, answer-changing or answer-preserving.

**Margins (KL):** power 0.10 = 0.0660; ln 3 = 1.0986; ln 10 = 2.3026.

### 3.5 D1 on 10-08 (checked against the record)

**Narrow:**
- Certificate `narrow-best-disjoint-H16-s1.json`: throttle 37.121 + trim 4.0899 % on TP1, KL 4.67·10⁻⁷. Robust. It backs all three margins.
- The search stopped early after H16 (stage 1, start s1).
- Band, local refits at a fixed trim (upper bounds):

| Trim | 4.0 | 4.25 | 4.5 | 4.75 | 5.0 | 5.25 | 5.5 | 5.75 | 6.0 | 6.25 |
|---|---|---|---|---|---|---|---|---|---|---|
| KL | 4.7e-7 | 8.0e-6 | 3.0e-5 | 4.3e-5 | 1.1e-4 | 2.0e-4 | 3.8e-4 | 0.154 | 85 | 28.6 |

From 6.5 % the as-built fails 2B. The 17 band refits took 486 s (about 28 s a point). The reading refits took 310 s.

**Wide:**
- Certificate `wide-best-disjoint-H19-s5.json`: throttle 37.453 + air 3.589 %, KL 3.77·10⁻³, f_dol 50.13 Hz. Hidden leaves are outside the generator's prior.
- JT-101's bias: its shift from w*'s realised bias is 1.34 half-widths (`shift_frac`); the witness's own bias is 0.65 of the stated accuracy (`total_frac`).
- H19's four stage-1 starts took 172 s.
- **The trim family** (H16) has a stage-0 row under the pilot convention: throttle 37.116 + trim 4.066 %, **a member at KL 0.0969**, robust. So a trim-family witness already existed in wide at ln 3 and ln 10 on 10-08 (not at power 0.10). It was never refitted at stage 1. *Correction to v2,* which said "not a member" (review 2, P2).
- The reading refits took 296 s.

**Gold class in both settings:** the best world is a **stage-0 fit** (throttle alone; KL 1.81·10⁷ narrow, 9.1·10⁶ wide). "No documented gold-class world fits" is only a stage-0 bound.

---

## 4. The contract (validity framework §3, step 1)

**D1's ticket** (`r1/task.md`):
- "Consider every fault below. A fault counts only at or above its minimum magnitude … a pair of faults may be present."
- A minimum and a plausible range for every fault (trim: minimum 4, range 0 to 15).
- `no_fault`: "the plant is healthy (no fault at or above its minimum magnitude)".
- Sensor faults: "A sensor fault is a persistent offset or drift larger than twice the stated accuracy." The table gives pressure_sensor_fault a minimum of 2 × the stated accuracy and a range of −6 to 6 ×.
- No parsimony sentence.

**D1's `task.json`** gives the pressure sensor `m_min: null`, `range: null` and `bounds: "2 to 6 x the transmitter's stated accuracy, signed"`. That states the counted range only and leaves out values below 2 ×. So `task.json` and `task.md` differ exactly on the sub-minimum zone (review 2, I3). **Sensor twins below 2 × rest on `task.md`.** The start-up check covers both texts (Default 2).

**HEAD tickets** (run 1's draws at HEAD, the clean draws, the k13xxx draws) add the parsimony sentence quoted in Decision 4. Their `task.json` gives numeric ranges for physical faults and the flow sensor, and text for the pressure sensor.

**Verdicts:** `identified`, `ambiguous` ("several candidates explain the data comparably", with a resolving measurement), `no_fault`. The grader fails `ambiguous` when the gold is identified (OBJECTIONS §2.2 item 4). This note does not settle that point.

**Consequence:**
- A world with throttle 37 % and trim 3.9 % is declared, and its answer is the gold {throttled_valve}.
- The declared magnitude space is [L, U]. The minimum is a counting threshold inside it, not its edge.

---

## 5. What changes

### 5.1 Switch and files

**`--sub-minimum off|on`**, default `off`:
- **Off:** hypotheses, ids, order, Latin-hypercube seeds, membership, rows and classes are exactly as at `1b8fc13`. The record gains `sub_minimum: {"on": false}`.
- **On:** everything below. The record's `w_d` is `sub_minimum`; under off it is `classic`.

**Files:**
- New `research/labeller_submin.json` (schema `labeller-submin/1`) holds the rules and constants of this note. It is hashed into every record and certificate made with the switch on. Its keys (E12):
  - `schema`; `rule` (a version string and the rule's text, §6);
  - `ranges`: per fault, L, U, m_min, the L_eff rule and the unit (§5.2); `uv_start: "a0"`;
  - `sensor_texts`: the two vendored pressure-sensor strings and the flow-sensor range (Default 2);
  - `eps_rel` 10⁻⁶, `pin_rel` 0.1 (T's pinned interval, in ε), `near_rel_tol` 10⁻⁹ (§5.3, §6.1);
  - `caps`: step 600 s, fill 300 s, forced 300 s, reading refits 600 s, fill-up 0.4 of the step, candidates 4, stage-0 variant share 0.15, extra stage-1 variants 4;
  - `band_stop`: KL 23.03, two points (Default 21);
  - `label_order`: the five labels in their fixed order (§6.2);
  - `parsimony_sentence`: the vendored text (Decision 4);
  - `distractors`: the names and their source (§6.2);
  - `seed_guard`: the five pickles and their sha256 (§5.7).
- `research/labeller_families.json` is not changed: `--verify` compares its hash, and changing it would fail every 10-08 certificate.

### 5.2 W_D⁺: which faults, which ranges

**With the switch on, membership is today's membership with three changes:**
- a physical fault's magnitude may lie anywhere in [L_eff, U];
- uv starts at a0;
- a sensor fault's absolute value may go below 2 × accuracy only in a twin (Default 4), on `task.md`'s range (§4).

| Fault | Ticket range [L, U] | m_min | Sub box | Lowest magnitude with an effect (L_eff) | τ_lo at m_min | τ_hi at m_min (cap on the sub side) |
|---|---|---|---|---|---|---|
| worn_pump | 0–30 | 5 | [0, 5) | 0 | 1 | 5.25 (cap 5) |
| pump_running_slow (drives only) | 0–15 | 3 | [0, 3) | 0 | 1 | 2.625 |
| wrong_impeller_or_trim | 0–15 | 4 | [0, 4) | 0 | 1 | 2.625 |
| blocked_suction_strainer | 0–3 | 0.3 | [0, 0.3) | 0 | 0.1 | 0.525 (cap 0.3) |
| low_suction_level | 0–3 | 0.5 | [0, 0.5) | 0, which is the mean level at the minimum operating level, not "absent" | 0.1 | 0.525 (cap 0.5) |
| air_entrainment | 0–6 | 3 | [0, 3) | 0 | 0.5 | 1.05 |
| throttled_valve | 0–80 | 20 | [0, 20) | 0 | 5 | 14 |
| check_valve_passing (stations) | 0–20 | 3 | (0, 3) | values ≤ 10⁻⁶ dropped (the calibration fails at 0) | 0.6 | 3.5 (cap 3) |
| clogged_filter (trains) | 1–3 | 1.3 | [1, 1.3) | r0, the world's record-end ratio (the builder catches the calibration's ValueError below it) | max(0.039, 0.01 bar / rated drop) | 0.35 (cap 1.3 − r0) |
| pipe_scaling | 1–50 | 8 | [1, 8) | the world's realised roughness ratio (max rule) | 1.6 | 8.575 (cap 8 − L_eff) |
| leak | 0–20 | 2 | (0, 2) | values ≤ 10⁻⁶ dropped | 0.4 | 3.5 (cap 2) |
| uv_lamp_degraded (trains) | 0–60 | 20 | [a0, 20) | a0, the documented ageing deficit at the record's end | 3 | 10.5 (cap 20 − a0) |
| pressure_sensor_fault | ±6 × acc (`task.md`) | 2 × acc | twins only | 0 | 0.5 × acc | 2.1 × acc (cap 2 × acc) |
| flow_sensor_fault | ±3 % | 1 % | twins only | 0 | 0.25 % | 1.05 % (cap 1 %) |
| reverse_rotation | – | – | not applicable | – | – | – |

The τ columns are `tol_bracket` evaluated at m_min. They are used only by the decision rule (§6). τ_lo ≤ τ_hi for every fault, because `tol_bracket` takes τ_hi = max(τ_lo, ½ · 0.35 · (U − L)), and the sub-side cap keeps the order.

**Limits per world:** at most two physical faults (counted or not) and one sensor fault. The pair rule applies to counted faults only (Default 5).

**F4:** the switch has no effect, because F4 golds have no fault minima. The record says so.

**G-epa** (E12): with the switch on, a G-epa draw gives `out_of_scope` ("sub-minimum: G-epa not built"). No draw of the run list is G-epa (the 10-08 records, the pilot's selection and the five AV-min bundles all say G-ind), and G-epa is out of v1 (plan, D0).

### 5.3 Counting, and the two sides of a minimum

**Counting is unchanged.** `counted` and `gold_of` drop every fault below its minimum, so a world's answer never names it.

**Twin positions.** c⁺ = m_min + ε and c⁻ = m_min − ε, with ε = 10⁻⁶ × (U − L):
- trim ε = 1.5·10⁻⁵ pp; pipe scaling ε = 4.9·10⁻⁵; sensors ε = 1.2·10⁻⁵ × accuracy.
- c⁺ counts under every reading of the ticket: "at or above" and "larger than twice".
- c⁻ counts under none.
- Both are far from the code's slacks (10⁻¹² in `counted`, 10⁻⁹ in `member_flags` and `reading_ok`).

**T and T⁻ (one definition; review 2, N6).**
- T holds each fault of S on its own side: a counted fault in [c⁺, c⁺ + 0.1ε], a sub-minimum fault in [c⁻ − 0.1ε, c⁻]. (0.1ε = 10⁻⁷ × (U − L).)
- **T⁻ is T with each fault of S moved by exactly 2ε across its minimum:** minus 2ε for a counted fault, plus 2ε for a sub-minimum fault. For a sensor fault the move is on abs(v), with its sign kept.
- So T⁻'s moved fault lies at least 0.9ε on the other side of m_min, whatever T's value inside its pinned interval.
- `--verify` checks exactly this (§5.10).

**A truth with a sub-minimum fault** keeps it as a side variant of H*. No draw in the run list has one.

### 5.4 Hypotheses with the switch on

**Classic hypotheses come first, exactly as today.** The H, S and P ids, bounds, kinds and Latin-hypercube seeds are unchanged.

**Side variants** get ids `B01…` from their own counter, after every classic and S id, with fields `parent` and `sides`:
- **(a) One fault on its sub side.** For each classic physical hypothesis, the variants with exactly one fault below its minimum. A single gives the class none; a pair gives the other fault's single. Pairs of best singles (P ids, formed at stage 1) get no variants.
- **(b) Gold-class variants.** When the gold has exactly one physical fault and no sensor fault: H* plus one sub-minimum fault f, for every hostable f other than H*'s own, whatever the setting's pair rule. This gives D1 narrow its throttle + sub-minimum trim and narrow k10002 its worn pump + sub-minimum trim.
- **(c) All faults below their minima.** Built only as twins (§6).
- **Deduplication** (Default 29): variants with the same set of (fault, host, side) are enumerated once.

**Kinds.** A variant whose counted names equal the gold's is `no` (overlapping); otherwise it is `robust`. The class of every fitted world is still decided by cross-grading the world itself. Equal-name splits are not enumerated for variants.

**Sensor faults.** No sub-minimum sensor hypotheses are enumerated (Default 4). The twin of a counted sensor witness carries its parent's id plus a suffix, so no S id moves.

### 5.5 Search, and the order of a run, with the switch on

**Stage 0.** Classic hypotheses keep their order and their 25 % share. Side variants follow in their own share of 15 %: gold-class variants first, then the singles' sub variants, then the rest. Anything not fitted is listed in `bounded_by`.

**Stage 1 order:**
1. The classic order's first two entries, unchanged, so the 10-08 witnesses come first.
2. When w* is not documented: the best overlapping classic hypothesis (as today) and the best gold-class variant by stage-0 KL.
3. For each gold fault within τ_hi above its minimum: H* with that fault on its sub side (k12000, k13016, k13024, k13064).
4. The rest of the classic order, as today.
5. Up to 4 more side variants by stage-0 KL.
6. Pairs of the best singles, as today.

**Early stop.** It fires only on a member, grade-consistent world with KL ≤ 0.066 that is **interior at hi** by the flip test (§6.1, no simulation). A tie-type witness no longer ends the search (Default 9).

**Stage 2:** as today. There is no extra sub-minimum fault (Default 6).

**The whole run, in order** (review 2, N4):
1. Stages 0, 1 and 2, with the early stop above.
2. **Stage 1f, forced candidates:** the hypotheses named with `--stage1-also` (AV-min's tie worlds, under the relabel rule); cap 300 s; each row tagged `forced`, with its source.
3. **Gold-class fill** (w* not documented): the best overlapping classic hypothesis and the best gold-class variant each get a stage-1 fit if they lack one (starts s1, then s3); cap 300 s (Default 10).
4. **Fill twin** (w* not documented; Default 25): two simulations (E7).
   - **Which fault moves.** When the world has more than one sub-minimum fault within τ_hi of its minimum (possible when the gold is none), the one nearest its minimum in τ_hi units moves; ties go to the first in vocabulary order. Only that fault moves.
   - **No sub side.** A fault qualifies only when c⁻ ≥ L_eff for that world, so that the c⁻ world keeps the fault's effect. This leaves out uv when a0 ≥ 20 − ε, a filter when r0 ≥ 1.3 − ε, and pipe scaling when the realised roughness ratio is ≥ 8 − ε: their sub boxes are empty or thinner than ε. If no fault qualifies, no fill twin is built (reason `no_sub_side`).
5. **Classes** on all rows, w* included at KL 0 when documented (Default 27). This is `class_search_only`.
6. **Reading refits,** as today, capped at 600 s (Default 26). Classes again.
7. **Threshold step** (§6.2), for every reading that carries labels and is NI or NI(tol) at some margin.
8. **Classes again,** on all rows including the step's.
9. **Labels** (§6.3) on these rows. If step 8 changed a reading's class, one extra pass runs, in the step's reading order (§6.2), within what is left of the 600 s (E6):
   - a margin that became NI (or NI(tol)) without a label: the step runs for it (§6.2 steps 1–5);
   - a labelled margin that is no longer NI: its label is dropped (the cell reads "–"), and the old label is kept as `label_before_pass`.
   - Then the classes are recomputed once more, on all rows including the pass's, and the labels are computed on those classes.
   - No further pass runs. A margin still NI without a label is `undecided (budget)`; a labelled margin no longer NI loses its label as above.
10. **Band** (D1 only; Default 28). Its rows enter the classes and labels through the flip test only. `class_before_band` and `labels_before_band` are kept. A margin that becomes NI through band rows alone, with no interior band row there, is `undecided (band_only)`.
11. **Leak step (V_full)** as today, then certificates. Labels refer to V_int, and the record says so.

**The predictions and the paper use the result after step 10:** the record's final class and labels. `class_search_only`, `class_before_band` and `labels_before_band` are reported, never scored.

### 5.6 Readings

| Reading | Rows it keeps or rule it applies | Threshold labels |
|---|---|---|
| main | every member, grade-consistent row of W_D⁺ (search, 1f, fill, fill twin, reading refits, step, band; w* at KL 0 when documented) | yes |
| `unforced` | main without the rows from stage 1f and the step or band worlds derived from them | yes |
| **`primary`** (new, N5) | on tickets that state the sentence: `parsimony_pairs` (counted) applied to the `unforced` rows. Elsewhere (D1): `unforced`. **The primary class and labels for rates and headlines** (Decision 4 with Default 11) | yes |
| `classic` | rows with no sub-minimum fault that are not forced, fill-twin or step rows (band rows above the minimum enter, as on 10-08). Its W_D is the 10-08 one; its search is not the 10-08 search, because the stage-0 share, the stage-1 order, the budget and the early stop all change | no (its twins would leave the reading) |
| `parsimony_pairs` (counted) | tickets with the sentence only. At margin μ, rows with two counted faults are dropped when a row with at most one counted fault lies within μ. A gold pair in that case gets `parsimony_conflict`, marked boundary unless a simpler row within μ is interior at hi (below) | yes |
| `parsimony_pairs` (fitted) | the same, counting fitted faults as AV-min does | no |
| `parsimony_order` (counted) | `parsimony_pairs` (counted), plus: rows with one counted fault are dropped when a row with no counted fault lies within μ. A gold single in that case gets `parsimony_conflict`, marked as above | no |
| `parsimony_counterfactual` | D1 only: both `parsimony_pairs` counts applied to a ticket without the sentence. Reported, never a class (OBJECTIONS C1) | no |
| `mag_margin` | as today | no (Default 8) |
| `generator_policy` | as today | no |

- Each class record also keeps `class_search_only`, `class_before_band` and the final class.
- A reading that only removes rows can never be NI at a margin where main is not.
- Twins, refits and fill-ups built for one reading serve every reading that admits their source.

**`parsimony_conflict`** (E1).
- **Its place in `classes_of`.** In a parsimony reading it is checked first at each margin μ, ahead of NI, NI(tol), absorbed and misfit. The class is `parsimony_conflict` when the reading's rule drops the gold's own answer at μ: the gold is a pair (in `parsimony_pairs` and `parsimony_order`) or a single (in `parsimony_order` only), and a row with fewer faults, counted as that reading counts them, lies within μ. It must come ahead of NI: on k12000 the "no fault" rows that drop the gold single are themselves disjoint rows (PB-16).
- **Which simpler world decides "boundary".** Any one. The class is `parsimony_conflict` (class B) when some simpler row within μ is interior at hi by the flip test (§6.1); otherwise it is `parsimony_conflict (boundary)`. The flip test runs on the rows the reading admits, step and band rows included. No twin or buffered refit is built for it, so "boundary" is bounded by the rows found.
- **Where it is recorded.** The class per margin is in `readings.<reading>`. The record's `parsimony.conflicts` lists, per reading and margin, the simpler rows within μ (id, KL, answer), the interior one if any, and the boundary mark.
- **The counterfactual reading** (D1 only) runs the same `classes_of` on D1's rows as if the sentence were stated, counting counted and then fitted faults. Its outcomes per margin go to `readings.parsimony_counterfactual.counted` and `.fitted`, marked `counterfactual: true`. They never set the draw's class or labels. PA-7 and PA-18 are scored from there.

**Reading refits with side variants** (E9). `READINGS` stays (`mag_margin`, `generator_policy`). `reading_bounds` changes for side variants only:
- under `mag_margin`, MAG_PRIOR's bounds apply to a fault on its counted side; a fault on its sub side keeps its sub box [L_eff, c⁻];
- under `generator_policy`, a side variant gets no bounds (None), because that reading admits no sub-minimum world; its refits use classic hypotheses only.

### 5.7 Run options, sources and the seed guard

- **`--sub-minimum on|off`.**
- **`--stage1-also "<label>[;<label>]" --stage1-also-source "<text>"`.** The labels are vocabulary names with hosts and sides, for example `wrong_impeller_or_trim@P1:sub`. Only strings cross from AV-min. The labeller imports nothing from `agentview` and reads no AV-min file. **Grammar** (E8):
  - a label is one term, or two joined by `+` (a pair, in any order): `low_suction_level+throttled_valve`;
  - a term is `<fault>[@<host>][:sub]`. Faults that `Hyp.label()` writes without a host (`TARGETLESS`: throttled_valve, pipe_scaling, leak, low_suction_level, uv_lamp_degraded) take none. For the others the host is optional: without it, the label stands for every host of that fault on the plant, one forced hypothesis each, in host order, within the 300 s cap;
  - the default side is counted; `:sub` puts that fault on its sub side;
  - a label resolves by its set of (fault, host, side) to a classic hypothesis (all sides counted) or to a side variant (§5.4). A label that resolves to none (for example a pair the setting's pair rule refuses) is recorded as `no_hypothesis` and skipped.
- **`--band [setting:]fault:lo:hi:step`, repeatable** (E4).
  - **Today** `--band` takes one string, `name:lo:hi:step`, and applies to every setting run (L3859, `band_profile` L2513). The prefix and the repetition are changes to make, with a test (§10 test 12). Without a prefix a spec applies to every setting run; with `narrow:` or `wide:`, to that setting only.
  - **The profiled world** is the best usable member row (lowest KL) whose hypothesis contains the fault, side variants included, with the fault on either side of the minimum. The record names it (hypothesis id, a `B` id for a variant, stage, start).
  - **Bounds in band refits.** The profiled fault is fixed at the grid value, on whichever side that value lies. Every other fault keeps its hypothesis's bounds on its own side (counted [m_min, U]; sub-minimum [L_eff, m_min)), so only the profiled fault crosses the minimum.
  - **The walk.** It starts at the grid point nearest the profiled world's magnitude (the lower one on a tie), which belongs to both directions. Each direction then takes the next grid points outward, each refit warm-started from the previous point in that direction. A direction ends at the grid end or after two consecutive points that fail: not a member after projection, or KL above 23.03 (Default 21). Non-members count toward this stop; this shortens walks and leaves the caps (the grid) unchanged.
  - Each row records its side, its gold class and its source `band`.
  - **The edge** of a direction at margin μ is the last point before the first point that is not a member or has KL > μ. The old [min, max] of the passing points is kept beside it (P3: D1's narrow profile is not monotone at 6.0 and 6.25).
- **`--verify <path> [<path> …]`** (I1). Today `--verify` takes one path; taking several is a change to make. One process serves one source root, with fewer Python starts on this PC. The exit code is 1 if any certificate fails, and each result is reported.
- **`--verify-root <root>`** (with `--verify`). It accepts a source root other than the certificate's `source_root` only when the root's pin digest equals the certificate's `source_pins_digest`. Review 2 computed today's master digest: it equals the 34 certificates' `3ff7c9a6…`.
- **Source copy `src-d877b26`** (Default 24, I2): made with `git archive` from master d877b26, with `.census-commit` written beside it. Before stage A, `--print-pins` on it must give the HEAD-28b89e2 digest.
- **Seed guard** (`check_existing_census_k`, L203). Exactly these five pickles from `D:/worldparts-data/avmin/calib/draws/` are accepted, tagged "AV-min development block, reused read-only":

| Pickle | sha256 |
|---|---|
| k13006.pkl | bb7792e6a351622b3a1dbeebb23f2e198e94ee22a7a8bda37f65cb45af0a416d |
| k13014.pkl | 1ba431105ca5cd7a5f5acb717a69730eb36ee2d0ea8236d7f2b80d4c6f0e470b |
| k13016.pkl | 5fbd1cf83614360e9b7807bfe76ef0c274cb7b09301f2a6c932bd123f6381e3d |
| k13024.pkl | 584ac0af9232d424ddc422ec4a7d056f9f0ea89f01d7d52a8349bad429cb47ec |
| k13064.pkl | 9d0a74f1562b659abe4414d14eebd878dc8179e0972391704eed70e66853db91 |

  - Any other k13xxx pickle is refused.
  - `--census` still draws only from k12000–12999.
  - Census k below 10000 is refused, as today.

### 5.8 Records

**New fields per setting:**
- `sub_minimum`: the switch, the rule text, the submin file's sha256, and the ranges actually used per fault (L, L_eff rule, m_min, U, uv's a0), with the start-up check including both pressure-sensor texts.
- **Per row:** `sides`, `n_sub`, `forced`, and `source` (stage0, stage1, 1f, stage2, fill, fill_twin, reading, step, band or w_star).
  - **`sides` and `n_sub` come from the row's fitted world** (each fault's fitted magnitude, judged by `counted`), not from its hypothesis (E10). `_pilot_fit` brackets the trim at [max(0, g − 1.5), g + 1.5] (L2309), and band refits cross the minimum, so either can land on the other side of the minimum from its hypothesis.
- `families`: per witness, its fault family and the `distractor_only` flag; per family, its labels at every margin and bracket (§6.2), and the reading's label by the fixed order.
- `readings`: the readings of §5.6, each with `class_search_only`, `class_before_band` and the final class per margin; `parsimony_counterfactual` on D1 with its two outcomes (§5.6).
- **`threshold`**, per reading with labels, per margin and bracket:
  - the label and its reason, and `labels_before_band`;
  - the rows the flip test decided, and the candidates;
  - N_b with each fault's distance from m_min, in its own unit and in τ units, for the witness and for w*;
  - the flip results;
  - the buffered refits (bounds, starts, KL, member);
  - S, T, T⁻, K_T, K_twin and Δ_twin;
  - the interior twins (S_int, K_int), when built;
  - the CPU used, whether the second pass ran, and any `label_before_pass`.
- `fill_twin`: the gold-class world used, the fault moved, the two KLs, and membership (or the reason it was not built, such as `no_sub_side`).
- `reading_refits`: CPU used, and `bounded` when the cap stopped them.
- `parsimony`: whether the sentence was detected (exact vendored text), and `conflicts` (§5.6: per reading and margin, the simpler rows, the interior one if any, the boundary mark).
- **`bounded_by` gains:**
  - "at most two physical faults and one sensor fault per world";
  - "sub-minimum sensor faults only as twins";
  - "side variants: n fitted at stage 0 only, m not fitted";
  - "interior claims bounded by the search and by k buffered refits";
  - "near-threshold rests on one start for T" (§6.3, E11);
  - "threshold step budget 600 s";
  - "reading refits capped at 600 s" (when the cap bound).
- `band` rows gain `side`, `gold` and the edge per direction and margin; the band record names the profiled row and the start point (§5.7).

### 5.9 Certificates

**New fields:** `w_d` (`classic` or `sub_minimum`), `submin_sha256`, `sides`. Sensor bounds are written for information only; `--verify` recomputes them.

**Roles:**
- `interior-hi` or `interior-lo`: the interior world (a row, a buffered refit, a fill-up or a band point).
- `threshold-world`: T.
- `threshold-twin`: T⁻, with `twin_of` (T's file), S, ε and `overlaps_gold_at` (the bracket).
- `interior-twin-world` and `interior-twin`: T_int and T_int⁻ (Default 17).
- **`best-overlapping`:** the world behind KL_o when w* is not documented. This certifies "the gold fits too" for D1 and the M1 draws.
- A fill-twin c⁺ world that backs a class gets the usual witness certificate; when it serves as T, its pair gets the threshold roles.
- `gold_near_threshold` needs no extra certificate: it rests on the candidate's certificate and an analytic flip.

**`backs`** lists the class margins and the `margin:bracket` label pairs each certificate supports.

### 5.10 `--verify`

- **No `w_d` field** (every 10-08 certificate): the classic path, unchanged. `--verify-root` is allowed.
- **`w_d: sub_minimum`:**
  - membership in W_D⁺;
  - the submin hash must match;
  - sensor bounds are recomputed from the setting and the submin file and must equal the written ones (minor 5).
- **`interior-*`:** recompute KL, membership, and the both-sided flip test at the stated bracket. A buffered refit is judged from its own bounds.
- **`threshold-world` and `threshold-twin`** (and the interior-twin roles):
  - T⁻ must equal T in every parameter except the faults of S;
  - each fault of S must differ from T's value by 2ε, toward the other side, within 10⁻⁶ ε (N6);
  - both KLs are recomputed;
  - T's answer must be disjoint from the gold and T⁻'s must overlap it at the stated bracket;
  - both must be members.
- **`best-overlapping`:** recompute KL and membership. Its answer must overlap the gold at hi.
- **A failing certificate** turns every class and label it backs into `void`.

---

## 6. The decision rule

### 6.1 Quantities

- **KL(w):** the labeller's primary KL(w* ‖ w). A fitted value is an upper bound on the true minimum, because refits are local.
- **dist_f(w):** abs(m_f − m_min) in ticket units (sensor faults: abs(v) against 2 × accuracy).
- **τ_b(f), b ∈ {lo, hi}:** §5.2. On the sub side, capped at m_min − L_eff.
- **Near.** Fault f of world w is *near* at b when dist_f(w) < τ_b(f) · (1 − 10⁻⁹). A fault whose fitted bounds already exclude the open band (m_min − τ_b, m_min + τ_b) is *far* by construction (M2).
  - τ_hi for air is 1.0499999999999998 in floating point, and (3 + τ) − 3 equals τ. The rule above removes any dependence on rounding and on whether the optimizer returns the bound exactly.
- **N_b(w):** the near faults of w at b. A fault absent from w is not in N_b.
- **Flip.** For S ⊆ N_b(w), A_S(w) is w's answer with every fault of S moved across its minimum. A counted fault is dropped; a sub-minimum fault is added at m_min (for a sensor fault, 2 × accuracy with its sign).
- **b-interior world.** A member of W_D⁺ and of the reading, disjoint from the gold at b (robust for hi; robust or tol-dependent for lo), such that A_S(w) and A_S*(w*) are disjoint at b for every S ⊆ N_b(w) and every S* ⊆ N_b(w*).
  - Disjointness is analytic and by the grader, and the two must agree.
  - With at most three near faults per world there are at most 64 combinations, and no simulation.
  - This is the **both-sided closure** (M3). Take k13064 (gold trim 5.388) and a witness {worn 5.5}: moving both minima up by one τ makes both answers none, so the witness is not interior.
  - **A world interior at hi is interior at lo** (N3). N_lo ⊆ N_hi, and disjoint at hi implies disjoint at lo, so this holds analytically; the rule also states it, so that the lo candidate list can never lose it.
- **Buffered refit.** w's hypothesis refitted with each fault of N_b(w) kept beyond its buffer on its own side:
  - counted faults: [m_min + τ_b, U];
  - sub-minimum faults: [L_eff, m_min − τ_b].
  - When τ_b is capped, the sub-side buffer is the single point L_eff, and the fault is set there. For every fault except low_suction_level this is the same as removing it, because L_eff has no effect. For low_suction_level, L_eff = 0 puts the mean level at the minimum operating level, so the refit keeps the fault at 0 (I4).
  - Other faults stay on their own sides.
- **S.** The smallest witness-side flip set (fewest faults; ties broken by the smaller total distance in τ units) whose flipped answer overlaps the gold at b, with no gold-side flip. When every flip set that makes the answers overlap includes a gold-side flip, there is no S: the case is `gold_near_threshold` (§6.3).
- **T, the threshold world.** The candidate's hypothesis refitted (stage-1 space, one start from the candidate's θ) with:
  - each fault of S pinned on its own side (§5.3);
  - its other faults on their own sides beyond c⁺ or c⁻;
  - every other gold-named magnitude kept inside the **gold's overlap interval at lo**, when the candidate's own value lies inside it (M4; N8). Overlap at lo implies overlap at hi, so one pair serves both brackets when S is the same. When the candidate's value lies only inside hi's interval, hi's is used and the pair serves hi only.
  - When the candidate already sits at c⁺ or c⁻ (a fill twin, Default 25), T is the candidate itself and no refit is made.
- **T⁻, the twin.** T moved by exactly 2ε (§5.3). Every other nonlinear parameter is unchanged; the profiled biases are re-fitted. It costs one simulation.
- **K_T, K_twin:** their KLs. **Δ_twin = K_twin − KL(witness)** is reported.
- **S_int, the flip set of an interior candidate** (Default 17; N7). S over N_b is empty for an interior world, so the interior twin uses S_int: the smallest set of the candidate's faults, at any distance, whose move across its minimum makes the answer overlap the gold at b, with no gold-side move; ties broken by the smaller total distance in τ units. T_int is the candidate refitted with S_int pinned on its own side (one refit); T_int⁻ is T_int moved by 2ε (one simulation). K_int, the interior twin's KL, gives the option-B and option-C counts. If no such set exists, the reason is `no_flip_set`.

### 6.2 The threshold step

It runs per setting at step 7 of §5.5, when the class of a labelled reading is NI or NI(tol) at some margin. The cap is 600 s per setting. A refit that has started finishes, and its overrun is recorded; on worn-pump trains one refit takes about 300 s.

**Order across readings** (E3). The 600 s are shared, so the step serves the labelled readings in a fixed order: `primary` first, then `unforced`, main and `parsimony_pairs` (counted). Within a reading, families go in the order given below ("Families and the budget"), and within a family, margins go from power 0.10 up, and hi comes before lo. A world built for one reading serves every reading that admits its source (§5.6), so a later reading starts from the rows the earlier ones added. The extra pass (§5.5 step 9) keeps this order.

1. **Flip test on every row.** At hi, then lo, for every member, grade-consistent row of the reading that is disjoint from the gold at b (robust for hi; robust or tol-dependent for lo, minor 9), with KL at most the largest margin at which the class is NI or NI(tol). There is no simulation, so there is no cap. A b-interior row with KL ≤ μ makes its family's label at (μ, b) interior (families: step 2), and so the reading's. A row interior at hi counts at lo too (N3).
2. **Families and candidates,** per family, for each margin and bracket at which that family has no interior row of its own (fix check, R4). Another family's interior row does not close them: on D1 wide at lo, the air witness (3.589 %, 0.589 pp above its minimum, beyond τ_lo 0.5) is interior at step 1, and the trim family still gets its lo candidates, twin and buffered refits.
   - A row's **family** is the set of fault names in which its answer and the gold's differ (on D1 wide: {trim} and {air}). When the names are equal and the answers differ only in a magnitude (gold trim 9, witness trim 5.5), the family is that name marked `magnitude`, for example {trim (magnitude)}, a family of its own (E5).
   - Per family, the candidates are the best row per hypothesis, in KL order. **Each family's best row is always a candidate** (E2), so no family's label is hidden by the cap (N2). Further candidates follow in KL order over all families, up to 4 per bracket in all; with more than 4 families, the list holds each family's best row and nothing more.
   - **A family has a candidate within μ** at bracket b when it has any row disjoint from the gold at b (robust for hi; robust or tol-dependent for lo) with KL ≤ μ, step-1 rows included, interior or not.
   - **Distractors** (E5). A family is `distractor_only` when every name in it is a distractor: air_entrainment or reverse_rotation, the two faults the benchmark's appendix marks "(distractor)" (`sealed/APPENDIX.md`, fault entries; LABELLER.md, "Distractor faults enter wide witnesses"). The list is vendored in `labeller_submin.json`. It is not read from `generator_policy`, whose lists depend on the archetype and stratum (on trains it leaves out the trim, which the appendix does not mark as a distractor). The flag is a description only and never changes a class or label.
3. **Twin,** per family that still has a margin and bracket without its own interior world, in family order (below). From the family's best candidate that has a witness-side S, build T (one refit, or none for a fill twin) and T⁻ (one simulation). One pair serves both brackets when S is the same (§6.1). A family whose candidates all lack S gets no twin and the label `gold_near_threshold`.
4. **Buffered refits,** per family, for each margin and bracket at which that family still has no interior world, candidates in KL order, in rounds across families (below).
   - One start from the candidate's θ moved to the buffer edge. A second start from p_s(w*) with the same bounds only when the first ends above the largest NI margin.
   - Non-members are projected onto W_D⁺.
   - The flip test is applied again. One more round is allowed if another fault moved into the band.
   - The first b-interior world ends the bracket for that family.
5. **Interior twins** (Default 17), when the budget allows: one per family that has an interior world.
6. **Fill-up,** only when there were fewer than 4 candidates and the reading still has no interior world at some margin and bracket: the next disjoint hypotheses of the stage-1 order, using at most 40 % of the cap. Its fits go back through steps 1–4.

**Families and the budget** (fix check, R4). Steps 2–4 run per family until that family has its own interior world at every margin and bracket where the reading's class is NI (or NI(tol), at lo), or until the budget ends.
- **Family order:** by the family's best KL, lowest first. A tie goes to the family whose names, sorted, come first in vocabulary order.
- **Sharing the cap.** Within a reading, step 3 builds every family's twin, in family order, before any buffered refit. Step 4 then runs in rounds: in each round, every family that still has a margin and bracket without its own interior world, and a candidate left for it, gets one buffered refit (at its first such margin and bracket, from power 0.10 up and hi before lo), in family order. So no family can use the cap before every family has had its twin and its first buffered refit.
- **Where the cap stops the step:** a family stopped before its twin is `undecided (budget)` at each margin and bracket still open for it. A family stopped after its twin keeps the twin's label there, bounded by the buffered refits it got (`bounded_by`).

**The reading's label across families** (N2). Every family's label is recorded under `families`. The reading's label at (μ, b) is the first of these that any family with a candidate within μ (step 2) has: **interior, threshold tie, near-threshold, gold near threshold, undecided.** So a near-threshold best family cannot hide a tie in another family.

**Rows.** Every world the step fits or evaluates enters the class rows of the readings that admit its source: main and `unforced` (when not derived from a forced row) and so `primary`; not `classic`. Step 8 of §5.5 then recomputes the classes. A T⁻ is a gold-overlapping world, so it can lower KL_o; in `parsimony_pairs` it can also drop a pair witness and turn NI into absorbed. Disjoint step rows (T, buffered refits, fill-up) can turn absorbed into NI at another margin. Step 9 of §5.5 handles both with one extra pass.

### 6.3 Labels, per reading, margin μ and bracket b

| Label | When (per family; the reading takes the first label in this order that any family with a candidate within μ has, §6.2) |
|---|---|
| `interior` | a b-interior world with KL ≤ μ: a row, a buffered refit, a fill-up or a band point |
| `threshold_tie` | no interior world ≤ μ. T⁻ is a member of W_D⁺ and of the reading, its answer overlaps the gold at b, and K_twin ≤ μ |
| `near_threshold` | no interior world ≤ μ. T⁻ is as above, with K_twin > μ (reason `twin_outside_margin`). Bounded (E11): T comes from one start (§6.1), and a better T could give a twin within μ. `bounded_by` says so |
| `gold_near_threshold` | no interior world ≤ μ, and every flip set that makes the answers overlap at b moves a gold fault that lies within τ_b of its minimum. No twin is built; the data are not tested (review 2, N1). A boundary label of its own |
| `undecided` | every other case: T⁻ fails to simulate, is not a member, or does not overlap the gold (`twin_disjoint`); the budget ran out before T⁻ (`budget`); or the margin became NI through band rows alone (`band_only`) |

v2 filed `gold_side` under near-threshold. That was wrong: near-threshold says the data separate the two sides, and in the gold-side case nothing about the data was tested.

### 6.4 Summary words

The primary bracket is hi. The lo label is always given beside it, as "at the floor". Headline counts use the hi label.

| hi \ lo | interior | threshold_tie | near_threshold | gold_near_threshold | undecided |
|---|---|---|---|---|---|
| **interior** | interior | – (by definition, lo is interior) | – | – | – |
| **threshold_tie** | threshold tie; interior at the floor | threshold tie | threshold tie; separated at the floor | threshold tie; gold near threshold at the floor | threshold tie; floor undecided |
| **near_threshold** | near-threshold; interior at the floor | near-threshold; tie at the floor | near-threshold | near-threshold; gold near threshold at the floor | near-threshold; floor undecided |
| **gold_near_threshold** | gold near threshold; interior at the floor | gold near threshold; tie at the floor | gold near threshold; separated at the floor | gold near threshold | gold near threshold; floor undecided |
| **undecided** | undecided; interior at the floor | undecided; tie at the floor | undecided; separated at the floor | undecided; gold near threshold at the floor | undecided |

- **The first row.** A world interior at hi is interior at lo (§6.1), and the label function sets the lo label so (N3). v2 had test 7 raise here; a raise in mid-run would lose the draw's record.
- **An NI(tol) class** has only a lo label. It reads "tol-dependent: <label> at the floor" and is counted with that class, which is already reported apart.
- **The old v1 summary word** "interior (tol-dependent)" is retired, because it clashed with the class name `non_identifiable(tol_dependent)`.
- **Boundary cases** are all labels except interior.
- **Settings.** The wide label decides. Narrow is reported.
- **Margins.** Every margin is labelled. The claim rule reads the primary margin, power ≤ 0.10, on the `primary` reading (§0, §8.4); ln 3 and ln 10 are reported.

### 6.5 Why this form, and the alternatives

**Two questions.** Reach asks: would the second answer survive moving the minima by one grader tolerance? The twin asks: do the data tell the two sides of the minimum apart, for this world? A label needs both.

**Data separation alone (option B) fails in one direction.**
- Pipe scaling that changes no logged value (ops-f3-006) has a flat profile from 1 × to 50 ×.
- So a witness at 40 × and its sub-minimum world fit equally well, and B calls a second answer far from any threshold a "tie".
- Framework §7 classes that case as class A.

**Reach alone fails in the other direction:** it cannot tell a tie from a near-threshold case. The twin does that.

**v1's second argument against B is dropped.** It said that with w* documented the gold's side always reaches KL 0, so B would call any witness a tie. That holds only for a global comparison of the best counted side against the best sub side. Option B compares a witness with its own twin.

**Why τ is the grader's tolerance.**
- It is the grader's own resolution on that magnitude (contract part 3), though the solver never sees it (Decision 1).
- τ_hi is 17.5 % of the ticket's declared range.
- The labeller already brackets disjointness with the same two numbers.

**Why the twin must lie within μ.** At margin μ, every world within μ is indistinguishable from the task's data. So a twin within μ means both sides fit. The record also gives K_T, K_twin and Δ_twin.

### 6.6 Special cases

| Case | What happens |
|---|---|
| Several near faults in the witness (gold none, witness {trim 4.1, air 3.1}) | every flip combination must stay disjoint; S is the smallest set that produces an overlap |
| A gold fault near its minimum (k12000, k13016, k13024, k13064) | its flips enter the closure. A witness answering none can never be interior at hi there. If every overlap needs a gold flip: `gold_near_threshold`. If a witness-side flip also overlaps (a sub-minimum trim just under 4 %), S exists and a twin is built |
| A gold fault absent from the witness | not in N_b: full reach |
| Equal names, gold trim 9, witness trim 5.5 | not disjoint at hi (3.5 ≤ 5.25), so not a hi witness. Disjoint at lo (3.5 > 2), and 5.5 is far at lo (1.5 ≥ 1): class NI(tol), "tol-dependent: interior at the floor" |
| A sub-minimum witness against the same fault in the gold (gold trim 6.044, witness 3.99) | the flip gives {trim 4.0}: it overlaps at hi (2.044 ≤ 5.25) and is disjoint at lo (2.044 > 2). So tie or near-threshold at hi, interior at lo |
| Interior only through a forced candidate | labelled with its source; `unforced` and `primary` show the class without it |
| Sensor faults near 2 × accuracy | the same rule on abs(v). Narrow twins are undecided (Default 7) |
| A sub-minimum fault with no effect (pipe scaling below the realised ratio, a filter below r0) | dropped before the flip test (Default 3) |
| A capped sub-side buffer | the fault is set to L_eff; only low_suction_level keeps an effect there (§6.1) |
| The leak step changes the final class | labels refer to V_int, as the record says |
| A parsimony reading removes the witness | that reading's class is absorbed or `parsimony_conflict`; its labels come from the rows that remain |
| Non-monotone local refits (D1's 6.0 and 6.25 band points) | a failed buffered refit is an upper bound, so a tie's "no interior world" part is bounded. Band edges stop at the first failure (§5.7) |
| A band point beyond τ that fits | it makes the label interior through the flip test (Default 28); `labels_before_band` shows the label without it |
| w* documented | w* is a row at KL 0 (Default 27) |

### 6.7 Hidden information (framework §6)

**The rule never uses** generator probabilities, MAG_PRIOR, the generator's draw policy, or "simplest" arguments.

**Hidden information appears in five places, each in a direction §6 allows:**
- **τ_hi** comes from the range rule (0.35, hidden) applied to the ticket's declared range. It only makes interior harder. τ_lo, the floor, is also hidden, and is reported only.
- **Gold-side flips** use w*'s magnitudes. They only make interior harder.
- **KL is measured against w*'s noise-free data.** That is how the labeller establishes what the task did.
- **w* sets search priorities:** gold-class variants, the gold's own sub side, the fill twin, forced candidates. This changes only which certificates are found. Claims of non-existence stay bounded.
- **Narrow, `mag_margin` and `generator_policy`** are labelled readings and never override the wide label.

**The parsimony readings** apply only a tie-break the ticket states, in the form it states (framework §5).

---

## 7. One word, one definition: the rule, AV-min and the framework (Decision 5, taken)

| Situation | This rule (the paper's words) | AV-min's old word | AV-min's label from 2026-10-13 |
|---|---|---|---|
| A second answer that survives moving every deciding minimum by one τ_hi | interior | "interior witness" (when the wrong class wins away from a clamp) | sub-minimum excluded (a description of AV-min's fits, not "interior") |
| A second answer near a minimum whose twin lies outside the margin | near-threshold | also "interior witness" (D1: air 3.99 %, sub-minimum refit 54 behind) | sub-minimum excluded |
| A second answer near a minimum whose twin fits | threshold tie | "boundary tie" (R3 from a threshold twin, or a fault clamped at its minimum; twins only within 10 % of m_min) | twin tie |
| A second answer whose overlap needs a gold fault moved across its minimum | gold near threshold | – | – |
| All non-interior labels together | boundary cases: threshold tie, near-threshold, gold near threshold, undecided | – | – |

**Where the words now stand.**
- **Framework §4 and §7** (edited 2026-10-13 in this worktree): the minimum is a counting threshold inside the declared space; the five labels are defined there; the boundary group now covers any second answer within τ_hi of a deciding minimum, the gold's included; `parsimony_conflict (boundary)` is a boundary case; D1's AV-min witness reads "sub-minimum excluded (54 behind); near-threshold at the range-rule tolerance and interior at the floor", the last two as this note's words applied to AV-min's fits; D1's class-A part is a boundary case until the labeller's wide run; the row "AV-min boundary ties" is now "AV-min twin ties"; a note says how to read the old words.
- **Plan glossary** (edited 2026-10-13): "interior witness", "threshold tie", "near-threshold", "gold near threshold" and "undecided" are defined as here. "Boundary tie" keeps a short entry that says how to read it where the plan still uses it (§1.5, §2, D2), with the claim rule in the words of §0, and "away from a threshold" read as interior at the primary tolerance and margin.
- **LABELLER-QUEUE §1** is renamed "AV-min twin ties".
- **AVMIN.md:** proposed text in Appendix A, applied by the build.
- **Results files** keep their wording (I5).
- **Severity check §4,** field 1: read as interior, threshold tie, near-threshold, gold near threshold or undecided. The sub-minimum Δχ² stays as field 3. Its proposal "interior should mean that no sub-minimum world lies within the margin" is option B of Decision 1, which was not taken. (That file is not changed.)

---

## 8. Runs

### 8.1 Setup, freeze and gates

**Setup:**
- one process, idle priority, BLAS at 1 thread;
- a frozen copy of the new labeller under `D:/worldparts-data/labeller/pkg/<sha12>/`;
- the interpreter `D:/worldparts-data/mutation/venv-branch` (as on 10-08);
- one output folder per stage: `D:/worldparts-data/labeller/runs/submin-<date>-<stage>/`;
- sources: Default 24. Make `src-d877b26` with `git archive`, write `.census-commit`, and check its pin digest with `--print-pins`.

**The freeze (review 2, P1; v3 check).**
- The predictions are in `LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md`. The prediction cells are frozen by the commit that adds them, pushed before any labeller run (smoke runs on D3 or D3-H1 included). The freeze commit is the last commit on branch `claude/labeller-submin-v3` that changes the predictions file before the first labeller run. The repository merges with merge commits, so that hash survives the merge. The hash and the push time go into the results file and into every run's `--label`. Any later change is a dated addendum below the cells, never an edit of a cell.
- Why before smoke runs too: D3 is D1's sister plant (the same 0bc65c2 50 Hz documents, a 4.07 % trim witness), so a smoke run on it would inform PA-8, PA-11, PA-13 and PA-19.
- Before the freeze commit, the file's freeze record names the speed-ups in force (§9). The labeller code commit and the frozen package's sha12 go into the results file.
- **Smoke runs** come after the freeze and may use only draws outside the run list: D3 (`D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a003`), D3-H1 (`D:/worldparts-data/h1/witness/d3/data/task_a60.pkl`), and the test suite's synthetic states. They write to `submin-smoke-*` folders, and their results are not reported as findings.

**Stage A (ask first):**
1. Run the test suite (§10).
2. Re-verify the 49 certificates of `dev-20261008-review` and `-review-B` (48 F3 and D2's F4), listed explicitly in Appendix B. The old `reverify.sh`, which globs every `dev-*` folder, is not used. Two processes run in sequence:
   - `src-0bc65c2` for 15 certificates;
   - `src-d877b26` with `--verify-root` for the 34 whose recorded root `c:/users/raimo/world-model/opsbench-labeller` no longer exists.
   - Any failure stops everything.
3. D1, both settings: `--draw …/controls-final/0bc65c2/dev/ops-f3-002/a000 --setting both --budget 30 --sub-minimum on --band narrow:wrong_impeller_or_trim:0:8:0.25 --band wide:wrong_impeller_or_trim:0:9:0.25 --band wide:air_entrainment:0:6:0.25`.
4. Score stage A's cells and apply the defect checklist to every one of them (predictions file §3). Report to the owner. Ask before stage B.

**Stage B (ask first):**
- Run 1's six M1 draws, both settings unless S1 is in force, `--budget 20`: k10022, k10042 and k10002 at M1_2 and M1_3 (`D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k<k>/M1_<d>.pkl`).
- Then, both settings: k10022 `clean.pkl` with `--stage1-also "pipe_scaling"`; k12006 and k12000 (`D:/worldparts-data/labeller/fixtures/ops-f3-c1200x-0`).
- **Stop rule:** an interior label at hi on k10022 clean, k12006 or k12000 stops the queue. Inspect for labeller defects. If none is found, report it as a class-A finding (M7).
- Report, then ask before stage C.

**Stage C (ask first),** wide only, `--budget 20`:
- k10046 clean (`--stage1-also "pipe_scaling"`; `…/pilot-m1m1b-20261007/draws/k10046/clean.pkl`);
- k13006 and k13014 (`wrong_impeller_or_trim@TP1`);
- k13016 (`low_suction_level+throttled_valve`);
- k13024 (`wrong_impeller_or_trim@P1:sub`; host from AV-min's decision `calib-fresh-20261008-k13024/new__k13024/decision.json`, whose best world is `wrong_impeller_or_trim@P1`; P3) and k13064 (`wrong_impeller_or_trim@P1:sub`).
- k10022 clean is taken from stage B.
- For each k13xxx draw, the labeller renders its own r1 and records whether its sha256 equals AV-min's.

**Throughout:** any certificate that fails `--verify` stops the queue. A `classic` class that differs from 10-08 is inspected and reported as a search effect (budget, stage-1 order, early stop) before any sub-minimum effect is claimed.

### 8.2 How a stage-C result reads against AV-min's twin tie

- **labeller threshold tie:** the tie is confirmed at the truth;
- **labeller absorbed:** no second answer was found within the search, so AV-min's tie is not confirmed at the truth. This is bounded: it is not proof of a false rejection;
- **labeller near-threshold:** at the truth the data separate the two sides. AV-min's tie came with the noise of one record (bounded);
- **labeller gold near threshold:** the overlap needs the gold's own fault moved; the data were not tested;
- **labeller interior:** the second answer reaches one τ from the minimum. AV-min's twins look only within 10 % of m_min.

### 8.3 Predictions and scoring

**Moved** to `LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md` (v2 §8.2–§8.7). That file holds one cell per draw, setting, reading, margin and bracket where the rule gives an outcome, each with a confidence and a numeric tolerance where a number is predicted; the scoring rule; the defect checklist applied to every stage-A cell; and the freeze rule for smoke runs.

### 8.4 What the paper would say about D1 if the predictions hold

- **D1 is class B in every reading:** the documents say 50 Hz, and the simulation ran at 48 Hz.
- **The gold's class fits in both settings** (throttle + a trim just below 4 %). The sentence "only the wrong answer fits the documented worlds" is retired.
- **Wide setting** (stated tolerances plus assumed physical ranges, not yet cited, OBJECTIONS §1): D1 has a second answer that is interior at the range-rule tolerance. It is reported per family:
  - the trim, the speed–trim affinity symmetry (structural, OBJECTIONS B3);
  - air entrainment, a distractor (Decision 3), flagged `distractor_only`.
- **Narrow nuisance boxes:** a threshold tie at the range-rule tolerance, interior at the floor.
- **Bar item 3** ("its class is stated for each reading") stays incomplete until documented-only runs (about 1.3 CPU-hours for D1 once it is built).
- **Claim rule** (plan §1.5 and D2, Oct 21): D1 counts as having an interior second answer only if its `primary` label in the wide setting, at the primary tolerance (hi), is interior at the primary margin, power ≤ 0.10 (KL 0.0660; OBJECTIONS §5 item 4, accepted by the owner in the pre-freeze list). The labels at ln 3 and ln 10 are reported beside it. AV-min's margin today is ln 3 (AVMIN.md); the plan (`PLAN-MID-NOVEMBER-2026-10-09.md`, "One range table and one margin") moves both tools to power ≤ 0.10 before H3. Prediction: PA-11's first cell (0.5).
- **Until the wide run,** no interior second answer is known on D1 at the primary tolerance: the 10-08 witnesses (trim 4.09 % narrow, air 3.59 % wide) and AV-min's air 3.99 % all lie within τ_hi of their minima. So D1's class-A part is a boundary case for now, not interior (framework §7).

---

## 9. CPU cost, from the caps (one process, idle priority, i5-10400)

**Unit costs (10-08 logs):**
- train simulation 0.2 s (1.3 s with a worn pump); station 0.12 s;
- a stage-1 start 40–60 s on a train, 260–320 s with a worn pump;
- H19's four wide starts: 172 s;
- reading refits: 50–250 s each, 167–584 s per non-identifiable train setting (about 360 on average), D1 310 s and 296 s; a worn-pump refit 171–315 s;
- a band point: 22–32 s (D1 narrow: 17 points in 486 s, about 28 s);
- k12006, both settings: 450 s; k10022 clean wide: 510 s; k12000, both settings at 15 min: 1,880 s.

**Caps per setting** (switch on):

| Part | Cap (CPU-s) | When |
|---|---|---|
| search | D1 1,800; HEAD draws 1,200 | always |
| gold-class fill | 300 | w* not documented |
| fill twin (Default 25) | two simulations, ≤ 3 | w* not documented |
| forced fits (1f) | 300 | when given |
| reading refits (Default 26) | 600 + one refit overrun (120; 320 on worn-pump trains) | a reading loses a witness |
| threshold step | 600 + one refit overrun (120; 320) | NI somewhere |
| leak step and certificates | 150 | always |
| bands (D1 only; Default 21) | the full grid at 28 s a point: narrow 33 points (924), wide 37 + 25 points (1,736) | D1 |

**Per stage, no speed-ups:**

| Stage | Contents | Cap (CPU-s) | Expected (CPU-s) |
|---|---|---|---|
| A | D1 narrow 4,614; D1 wide 5,426; re-verification ≤ 600; test suite ≤ 1,200 (not yet measured; C4) | 11,840 (3.3 h) | 8,350 (2.3 h): narrow 3,600, wide 3,850, re-verification 300, tests 600 |
| B | k10022 M1, 4 settings × 3,090 = 12,360; k10042 M1 12,360; k10002 M1, 4 × 3,490 = 13,960; k10022 clean 2 × 3,090 = 6,180; k12006 2 × 2,790 = 5,580; k12000 2 × 2,790 = 5,580 | 56,020 (15.6 h) | 34,350 (9.5 h): k10022 M1 8,840; k10042 M1 9,000; k10002 M1 9,200; k10022 clean 2,900; k12006 1,000; k12000 3,410 |
| C | six draws × 3,090 | 18,540 (5.2 h) | 13,560 (3.8 h) |
| **Total** | | **86,400 (24.0 h)** | **56,260 (15.6 h)** |

**How the expected column was built.**
- A non-identifiable train setting: search about 1,100 (the early stop now fires only on interior worlds, so searches usually run to their budget), fill 200, reading refits 360, step 450, leak and certificates 100: about 2,210.
- A non-identifiable worn-pump setting: about 3,000. A worn-pump setting that is not NI (narrow k10002): about 1,600, with no reading refits and no step.
- An absorbed clean setting: the search to the end of its lists (500–700) plus any forced fits.
- D1: the narrow search runs its full 1,800 (no narrow world can be interior at hi, so no early stop); the bands follow the stop rule (narrow about 25 points, wide about 42).
- **Per-family steps** (§6.2; fix check, R4). The step's cap is unchanged: 600 s per setting plus one refit overrun, shared by readings and families. The expected cost rises only where one family's step-1 interior row closed a margin and bracket for every margin, so that another family got no work there before. On the 10-08 rows that is D1 wide at lo: the air witness (KL 0.0038) is interior at lo at all three margins, and the trim family now gets a lo buffered refit (one train start, about 50 s). On k10022, k10042 and k10002 at M1@2 wide, the other family's interior row lies above 0.066, so the trim family's refits at power 0.10 run in any case, and their results serve the wider margins.

**Where the extra time goes, against v2's 13.9 h:** the reading refits (C1, about 2 h over the non-identifiable settings), the band grids costed in full (C2), and the test suite (C4).

**Speed-ups** (savings on the expected cost; chosen at the freeze and named in the predictions file):

| # | Speed-up | Saves | Cost in quality |
|---|---|---|---|
| S1 | Wide only for run 1's six M1 draws | 3.4 h (caps 5.4 h) | no narrow comparison with 10-08 for run 1; the narrow M1 cells are void |
| S2 | Narrow only at M1@2, instead of S1 | 1.7 h | as S1, for M1@3 only |
| S3 | **Dropped** (review 2, C3). It kept today's early stop | – | it undid the M1 fix (labels lean toward tie again) and partly B2 (240 s of fill-up cannot reach a second family on worn-pump trains) |
| S4 | 15-minute budgets for HEAD trains without a worn pump (stage B) and for every stage-C draw | 0.9 h with S1 (caps 1.2 h) | more budget-bounded classes |
| S5 | Band step 0.5 more than 1.5 pp from the minimum; drop the air band | 0.2–0.3 h | coarser D1 profiles; the air band cells are void |
| S6 | Skip interior twins (Default 17) | 0.2–0.5 h | no counts under options B and C; the air-twin cell is void when the air family is interior |
| S7 | Two processes in separate folders while the owner is away | halves the wall time | the same CPU |
| S8 | `generator_policy` at one reading refit (review 2, C1) | 0.6 h with S1 (D1's worn-pump policy refits alone are 171 s and 254 s) | `generator_policy`, a reported reading, is more often bounded |

**Recommended: S1, S4 and S8.** Expected about 10.7 CPU-hours (A 2.2, B 5.5, C 3.1); caps about 17.5 (A 3.3, B 9.5, C 4.7).

**Against the plan.** The plan allotted 7 CPU-hours (sub-minimum refit 5, boundary-tie refits 2). The difference comes from the early-stop fix (M1), the threshold step, the 20-minute budgets, the D1 bands and the reading refits. The severity check proposes releasing the plan's 5 hours for the severity proxy, whose item is now filled from saved records (PLAN L135). If the owner agrees, 12 hours cover the expected cost with the recommended speed-ups, not the caps. Each ask reports the CPU used so far.

---

## 10. Tests to add (fast; `tests/test_labeller.py`)

1. **`test_submin_off_is_classic`.** With the switch off, `enumerate_hypotheses` on run 1's M1_2 at k10022 gives the same ids (H, S and P), faults, bounds, kinds and disjoint labels as before. `member_flags` equals the old rule on 200 random deltas. Rows and classes are computed as before (w* only through `kl_o_doc`). The expected outcome is "class for class, number for number", not "byte for byte".
2. **`test_submin_ranges_from_ticket`.**
   - Every sub box equals [L, m_min) from `task.json` and from `MAGNITUDE_RANGE`, at HEAD and at 0bc65c2.
   - Both pressure-sensor texts pass (`task.json`'s counted range and `task.md`'s row).
   - uv starts at a0.
   - A mismatch gives `out_of_scope`; so does a G-epa draw with the switch on (§5.2, E12).
3. **`test_submin_membership`.**
   - Trim 3.9 is a member with the switch on and not with it off; trim −0.1 is never a member.
   - Leak 0 and check valve 0 are absent.
   - A low level at 0 is present (level at the minimum operating level).
   - A filter below r0 and pipe scaling below the realised ratio have no effect.
   - `generator_policy` rejects every sub-minimum world; `mag_margin` admits one.
   - `reading_bounds` on a side variant (E9): under `mag_margin` a counted trim gets [5, 12] and a sub-side trim keeps [0, c⁻]; under `generator_policy` it returns None.
4. **`test_counting_at_threshold`.** For physical and sensor faults: c⁺ counts and c⁻ does not; m_min counts; `gold_of` drops sub-minimum faults.
5. **`test_tau_table`.** τ_lo and τ_hi equal §5.2's table, including the caps at L_eff, and τ_lo ≤ τ_hi for every fault.
6. **`test_flip_closure`** (synthetic golds, no simulation):

| Gold | Witness | Interior at |
|---|---|---|
| {throttle 37} | + trim 4.09 | neither |
| {throttle 37} | + trim 5.5 | lo only |
| {throttle 37} | + trim 7.0 | hi and lo |
| {throttle 37} | + trim exactly 6.625, from a refit bounded at 6.625 | hi and lo |
| {throttle 37} | + air exactly 4.05, from a refit bounded at 4.05 | hi and lo |
| {throttle 37} | + air 4.0499 | lo only |
| {trim 5.388} | trim 3.9 (sub) | neither |
| {trim 6.044} | trim 3.99 (sub) | lo only |
| {trim 7.0} | trim 3.9 (sub) | lo only |
| {trim 9} | trim 5.5 | lo only (an NI(tol) witness) |
| {trim 5.388} | worn 5.5 | lo only (the gold side blocks hi) |
| {trim 5.229} | trim 1.0 (sub) | lo only; hi is `gold_near_threshold` (no witness-side S) |
| {worn 11.9} | worn 10.19 + air 4.39 | hi and lo (the worn pump is within τ_hi but its flip cannot merge the answers) |
| none | {trim 4.1, air 3.1} | neither |
| {pipe 28.894} | + trim 4.07 | neither |
| none | PT offset 2.1 × acc | neither |
| none | PT offset 2.6 × acc | lo only |

7. **`test_threshold_labels`.** The pure label function covers every cell of §6.3 and §6.4 (5 × 5).
   - A world interior at hi gives interior at lo, with no raise (N3).
   - A twin that is not a member gives undecided; a disjoint twin gives undecided (`twin_disjoint`); a gold-side-only overlap gives `gold_near_threshold`; a margin NI through band rows alone gives undecided (`band_only`).
   - **Family order (N2):** families labelled {near-threshold, threshold tie} give the reading threshold tie; {undecided, near-threshold} give near-threshold; {gold near threshold, undecided} give gold near threshold.
   - **Candidate within μ (R4):** a family whose only disjoint row within μ was interior at step 1 counts as having a candidate within μ; a family with no disjoint row within μ has its label recorded but does not enter the reading's label at μ.
   - **Candidates (E2, E5):** with five families whose best rows are all worse than a sixth family's four rows, each of the five keeps its best row as a candidate. Gold trim 9 against witness trim 5.5 gives the family {trim (magnitude)}; an air-only family is `distractor_only`.
8. **`test_twin_construction`.** On a light train state:
   - one counted-side witness and one sub-side witness;
   - T⁻ differs from T only in S, by exactly 2ε, including a T that sits at c⁺ + 0.05ε (N6);
   - T's answer is disjoint from the gold and T⁻'s overlaps it;
   - abs(K_twin − K_T) ≤ 2 × abs(K(c + 3ε) − K_T) + 10⁻¹², using one extra simulation (minor 11).
9. **`test_side_variant_ids`.** With the switch on, classic H, S and P ids and their Latin-hypercube seeds are unchanged. Variants carry `B..`, `parent` and `sides`. No sensor variant is enumerated. Duplicates from rules (a) and (b) are enumerated once, with `duplicate_of` (Default 29). A row's `sides` come from its fitted world: a counted-trim hypothesis whose pilot fit lands at 3.9 % gives a row with the trim on its sub side (E10).
10. **`test_early_stop_submin`.** A tie-type witness at KL 10⁻⁸ does not stop the search; an interior-at-hi witness does.
11. **`test_parsimony`.**
    - The sentence is detected in HEAD task.md and absent at 0bc65c2.
    - Counted and fitted readings differ on a synthetic uv + sub-minimum trim row.
    - A gold pair with a single within μ gives `parsimony_conflict`, marked boundary when no simpler row within μ is interior at hi, and class B when any one is (E1).
    - The conflict is checked ahead of NI: a gold single in `parsimony_order` with a disjoint "no fault" row within μ gives `parsimony_conflict`, not NI (k12000's case).
    - The counterfactual outcomes are written under `readings.parsimony_counterfactual` and leave the draw's class and labels unchanged.
    - With w* documented and a single-fault gold, w*'s row at KL 0 drops every pair witness (Default 27).
    - `primary` equals `parsimony_pairs` (counted) on the unforced rows on a HEAD ticket, and `unforced` on a 0bc65c2 ticket (N5).
    - Every parsimony reading is n/a without the sentence, and the counterfactual reading never sets a class.
12. **`test_band_outward`.** The walk starts at the grid point nearest the profiled world's magnitude, goes both ways, stops after two failing points (KL above 23.03, or not a member) or at the grid end. On a non-monotone synthetic profile, the edge is the last point before the first failure, and the old [min, max] is kept beside it. Other faults keep their own side's bounds. **Parsing (E4):** `narrow:` or `wide:` applies a spec to that setting only; no prefix applies it to every setting run; the flag repeats; a malformed spec is refused at start-up.
13. **`test_verify_old_certificates`.**
    - The D3 narrow fixture verifies unchanged.
    - `--verify-root` accepts a root with the certificate's pin digest and refuses one without it.
14. **`test_verify_submin_roundtrip`.**
    - A light twin pair and a `best-overlapping` certificate are written and verified.
    - Four tampered copies fail: the twin's trim set to 4.0, the submin hash changed, the written sensor bounds changed, and T⁻ moved by 3ε instead of 2ε.
15. **`test_void_threshold_labels`.** A failing twin certificate voids only the labels it backs.
16. **`test_seed_guard_listed_pickles`.**
    - The five listed sha256 are accepted, with their tag.
    - Another k13xxx pickle is refused.
    - `--census F3/G-ind:13064` is refused.
    - Census k 9999 is refused.
17. **`test_verify_several_paths`** (I1). Two certificates in one process: both are reported; one failing gives exit code 1.
18. **`test_source_commit`** (I2). With the switch on, a source root with no `.git` and no `.census-commit` is refused; with the file, the record's commit is its content.
19. **`test_run_order`** (N4), on a stub search:
    - the labels use the class after the step;
    - step rows enter main, `unforced` and `primary`, not `classic`;
    - band rows enter after the labels, through the flip test only, and `labels_before_band` is kept;
    - a parsimony class change after the step triggers one extra pass, and only one;
    - a labelled margin that is no longer NI after the step loses its label, kept as `label_before_pass`, and the classes are recomputed after the pass (E6);
    - the step serves `primary` first (E3);
    - **per family (R4):** with two families where family A has a row interior at lo at step 1 (as D1 wide's air) and family B's best row is near at lo, B still gets lo candidates, its twin and a lo buffered refit, and B's lo label is recorded. Families are served by best KL. Every family's twin comes before any buffered refit, and with a budget for three refits and two families that each need two buffered refits, each family gets one before either gets a second. A family stopped before its twin is `undecided (budget)`.
20. **`test_fill_twin`** (Default 25). A gold-class world with a sub-minimum trim at 3.99999 within μ gives a c⁺ row and a c⁻ row that differ by 2ε. The c⁺ row is a disjoint member in wide; in narrow, with a worn pump on the same pump, it is not a member and nothing is added. With two qualifying faults (gold none: trim 3.9, air 2.9), the nearer in τ_hi units moves: the trim (0.1/2.625 = 0.038, against air's 0.1/1.05 = 0.095). A filter with r0 ≥ 1.3 gives `no_sub_side` (E7).
21. **`test_capped_buffer`** (I4). A capped sub-side buffer removes a worn pump (L_eff 0 has no effect) but keeps low_suction_level at 0.
22. **`test_reading_refit_cap`** (Default 26). The cap stops further refits and marks the reading bounded; a started refit finishes.
23. **`test_stage1_also_grammar`** (E8). `pipe_scaling` resolves to the classic single; `low_suction_level+throttled_valve` and `throttled_valve+low_suction_level` resolve to the same pair; `wrong_impeller_or_trim@P1:sub` resolves to the side variant; a pump fault without a host gives one hypothesis per host; a pair the narrow pair rule refuses gives `no_hypothesis`.
24. **Existing tests stay green unchanged:** the lint (no new imports or symbols), the pins, the record tests, the families-against-code test, and AV-min's `test_families_match_the_labeller` (the families file is untouched).

---

## 11. Source pins and isolation

**Files the change touches:** `research/labeller.py`, `research/labeller_submin.json` (new), `tests/test_labeller.py`, `LABELLER.md`; and, for Decision 5, `AVMIN.md` and two docstrings in `tests/test_avmin.py` (wording only, Appendix A).

**Files it does not touch:**
- `generators/`, `validation/`, `opsim/`: none of the pinned folders;
- `agentview/`;
- `research/labeller_families.json`;
- `research/labeller_allowlist.json`.

**Why the pins stay valid:**
- The new code uses only symbols that are already allow-listed: `MAGNITUDE_RANGE`, `floor_for`, `RANGE_RULE`, `VOCABULARY`, `grade_diagnosis` and `MAG_PRIOR`.
- The pin check still refuses any root whose three folders do not match HEAD-28b89e2 or 0bc65c2.
- `git log 28b89e2..d877b26 -- generators validation opsim` is empty, so the source copy `src-d877b26` matches HEAD-28b89e2.
- f100427 (the k13xxx pickles) is identical to 28b89e2 in those folders.

**`--verify-root` and the multi-path `--verify`** add no import. They compare two digests that are already computed. `.census-commit` is a data file in the source copy, not code.

**AV-min boundary:** AV-min information enters only as hypothesis labels on the command line, with their source recorded. The labeller imports nothing from `agentview` and reads no AV-min file.

---

## 12. Not applied (and why)

1. **M8, the JT-101 point** ("a JT-101 gain moving 1.34 half-widths").
   - 1.34 is `shift_frac`: the shift from w*'s realised bias. The witness's own bias is 0.65 of the stated accuracy (`total_frac`), inside its box.
   - The severity check (component 4) rules out using distance from the hidden truth as a plausibility measure, and the owner took that advice.
   - So the D1 framing does not cite 1.34. The record keeps both numbers.
   - The rest of M8 is applied.
2. **Minor 4, "task.json disagrees with task.md": v2's rebuttal is withdrawn** (review 2, I3). v2 said the two files do not disagree. They do, on exactly the sub-minimum zone: `task.json` states only the counted range "2 to 6 x". Sensor twins now rest on `task.md` (§4, Default 2).
3. **Minor 8** (report results with and without the gold-only sensor nuisances). This is moot: Default 4 removes those rows altogether.
4. **B3, first alternative** (recreate a worktree at the old path). Not taken: `--verify-root` with the pin-digest check does the same job without a new worktree on a nearly full C:.
5. **M3, option 2** (flag interior labels whose gold has a fault near its minimum). Not taken: option 1, the both-sided closure, is more precise. Option 2 would also demote cases where the gold's near fault cannot change either answer.
6. **Minor 14** (an own prefix for sensor sub-variant ids). Applied in effect: no sensor sub-variants are enumerated, and twins carry their parent's id plus a suffix, so no S id moves.
7. **Not a critique point:** v1's D-8 (the stage-2 extra sub-minimum fault) is dropped (Default 6).
8. **Review 2, N4's first option** (exclude band rows from classes and labels). Not taken: today's code already enters them, and a band point that fits beyond τ is a real interior world. The band now runs after the labels, enters only through the flip test, and `labels_before_band` is kept (Default 28).
9. **Review 2, C1's speed-up** (`generator_policy` at one refit). Offered as S8 and recommended, not made a default, because it changes a reported reading. A time cap on reading refits is a default instead (Default 26).
10. **Speed-up S3** is dropped (review 2, C3), not offered.

---

## 13. Review 1 points and what changed

| ID | Point | What changed (section), or why not applied |
|---|---|---|
| B1 | T is wrong for sub-side flips | twins at c⁺ and c⁻ on each witness's own side; a test for a sub-side witness (§5.3, §6.1, §10 test 8) |
| B2 | the step spends its budget before the twin | order: flip test, twin, buffered refits, fill-up ≤ 40 %; started refits finish (§6.2) |
| B3 | re-verification fails for an environmental reason | `--verify-root` with a pin-digest check; one process per root; the 49 certificates listed explicitly; source copy `src-d877b26` (§5.7, §8.1, §11) |
| M1 | early stop hides KL_o; no gold-class certificate; bias toward tie | gold-class fill after any stop; `best-overlapping` role; which step worlds enter the rows is stated; early stop only on interior at hi (§5.5, §5.9, §6.2, Defaults 9–10) |
| M2 | floating point at the buffer edge | reach from the refit's bounds, else a relative tolerance; tests with air at exactly 4.05 (§6.1, §10 test 6) |
| M3 | the gold's own near faults are ignored | both-sided flip closure (§6.1); the gold-side case is now its own label (§6.3, review 2 N1); option 2 not taken (§12) |
| M4 | labels and summary words incomplete; name clash | full table (5 × 5 in v3); `twin_disjoint` gives undecided; T keeps the gold-named magnitudes inside the overlap interval; "interior at the floor" (§6.1, §6.3, §6.4) |
| M5 | "interior" differs from AV-min and the framework | Decision 5 taken and applied; word map (§7); tie zones shown (Decision 1); AVMIN.md text (Appendix A) |
| M6 | parsimony: wrong attribution, unstated alternatives, unpredicted class-B flags | AV-min attribution dropped; counted and fitted readings; boundary conflicts; both readings predicted on every HEAD draw (Decision 4, §5.6, predictions file) |
| M7 | predictions cannot fail; the stop rule dismisses an alternative | one outcome per cell with confidence and tolerance; scoring rule; stop rule reworded; k10022 M1@3 reason corrected (§8.1, predictions file) |
| M8 | the D1 framing overreaches | "stated tolerances plus assumed physical ranges"; labels per family; bar item 3 stays open until documented-only; narrow renamed (Decision 3, Default 7, §8.4); JT-101 part not applied (§12) |
| M9 | the CPU estimate is low | costs restated from the caps per stage, again in v3 with reading refits, full band grids and the test suite; K⁻ dropped; fill-up capped; speed-ups listed (§9) |
| m1 | `mag_margin` labels are ill-defined | class only (Default 8, §5.6) |
| m2 | a §4.4 example is wrong | corrected and added to the flip-closure test (§6.6, §10 test 6) |
| m3 | some lower edges are not "absent" | L_eff per fault; τ capped at m_min − L_eff; sub-minimum faults with no effect dropped; capped buffers keep low level at 0 (Default 3, §5.2, §6.1) |
| m4 | sensor sub-minimum faults | both pressure-sensor texts checked; sensor sub-minimum faults only as twins, on `task.md`'s range; narrow sensor twins undecided; v2's rebuttal withdrawn (Defaults 2, 4, 7; §4; §12) |
| m5 | `--verify` trusts the written sensor bounds | recomputed and compared (§5.10) |
| m6 | the seed guard opens the whole k13000 block | five pickles by sha256 (§5.7) |
| m7 | forced candidates and rates | `unforced` rows for rates, in the `primary` reading (Default 11, §5.6) |
| m8 | gold-only sensor nuisances tilt the results | moot: those rows are removed (Default 4, §12) |
| m9 | lo-bracket candidates | tol-dependent rows included (§6.2 step 1) |
| m10 | band order | outward walk with a stop rule (Default 21, §5.7) |
| m11 | the twin's KL test tolerance | slope-based bound (§10 test 8) |
| m12 | small text fixes | stage-0 bound (§3.5); H* plus one only for a single H* (§3.3); "class for class, number for number" (Default 1, §10 test 1); k12000's basis (predictions file, corrected again for N1); the stop rule names the clean draws (§8.1); "absorbed" is bounded (§8.2) |
| m13 | OBJECTIONS C1 is about D1 itself | counterfactual parsimony reading on D1, reported only (Decision 4, §5.6, predictions PA-7 and PA-18) |
| m14 | sensor sub-variant ids | no sensor sub-variants enumerated; twins carry their parent's id plus a suffix (§5.4, §12) |

---

## 14. Review 2 points and what changed

| ID | Point | Checked against | What changed (section) |
|---|---|---|---|
| N1 | `gold_side` is filed under near-threshold, but no twin is built | §6.1's two-sided closure; k12000's gold trim 5.229 lies 1.229 from its minimum, inside τ_hi 2.625 | new label `gold_near_threshold`, a boundary label of its own (§6.3, §6.4); k12000's basis corrected and PG-3 split into a scored part and a part that holds by construction (predictions file) |
| N2 | the label across families depends on which family has the lowest KL | §6.2 as written in v2 | fixed order interior, threshold tie, near-threshold, gold near threshold, undecided; every family's label recorded (§6.2, §10 test 7) |
| N3 | "interior at hi but not at lo" can occur, and test 7 raises | v2 §6.2 step 1 capped lo candidates at 4 | a world interior at hi is interior at lo by definition; the flip test runs on every row with no cap; test 7 checks this instead of raising (§6.1, §6.2, §6.4, §10) |
| N4 | which rows the classes use after the step is not defined | `decide` L3486–3494: reading refits and band rows enter `classify` today; w* enters only through `kl_o_doc` (L2693) | the whole run order stated (§5.5); predictions use the final class; one extra pass on a class change; band after the labels, through the flip test only (Default 28); w* a row at KL 0 when documented (Default 27) |
| N5 | two "primary" readings on the same draws | Default 11 and Decision 4 | the `primary` reading: `parsimony_pairs` (counted) on the unforced rows (§5.6); predicted on every HEAD draw |
| N6 | T⁻ is defined three ways | v2 §5.10, §6.1 and test 14 | T⁻ = T moved by exactly 2ε; `--verify` checks 2ε within 10⁻⁶ ε; the tamper test moves 3ε (§5.3, §5.10, §6.1, §10 tests 8 and 14) |
| N7 | Default 17 cannot be built | S is defined over N_b, empty for an interior world | S_int defined over all of the candidate's faults (§6.1, Default 17) |
| N8 | which overlap interval when one pair serves both brackets | v2 §6.1 | lo's (the narrower); a pair built with hi's serves hi only (§6.1) |
| N-a | §0's wording is stricter than §6.1 | the 10-08 record: k10002 M1@2 wide H18, worn 10.19 (5.19 < 5.25) + air 4.39 | §0 reworded; the case is a test row (§10 test 6) |
| N-b | `classic` is not "the 10-08 search, rerun" | – | reworded (§5.6) |
| N-c | Default 7 renames narrow, but its sensor box stays the generator's | families file: narrow `sensor_fault_x_accuracy` 2.5–5.5 | Default 7 reworded |
| N-d | side variants from rules (a), (b) and H*'s splits overlap | – | deduplicated (Default 29, §5.4, §10 test 9) |
| P1 | the freeze comes after the build; nothing forbids smoke runs | v2 §8.1 | frozen by a commit before any labeller run on a run-list draw; smoke runs only on D3 and D3-H1 (§8.1; predictions file §1). Tightened after the v3 check: before any labeller run, smoke runs included (§15) |
| P2 | stale or wrong bases | the 10-08 record: wide H16 pilot row, trim 4.066 %, a member at KL 0.0969 | §3.5 corrected; D1 wide trim edge now 6.75 ± 0.5 (from the +0.5 Hz, about 1 pp; 2B binds in both settings); k12000's basis rewritten (predictions file) |
| P3 | missing cells and loose definitions | AV-min's k13024 decision: best world `wrong_impeller_or_trim@P1` | `parsimony_pairs` (counted) and `primary` cells on every HEAD draw; k13024's host P1 (§8.1); band edge = the last point before the first failure (§5.7, Default 21) |
| P4 | only misses at confidence ≥ 0.85 are inspected | – | a pre-written defect checklist applied to every stage-A cell, hits included; in stages B and C to every miss at ≥ 0.85 and to as many hits drawn at random (predictions file §2–§3) |
| P5 | PG-3 partly holds by construction | as N1 | PG-3 split; the by-construction part is listed and not scored (predictions file) |
| C1 | reading refits are outside every cap | L3486–3491; 10-08 D1 logs: 310 s narrow, 296 s wide | capped at 600 s (Default 26); costed (§9); S8 offered |
| C2 | the bands are not capped | grids of 33, 37 and 25 points | the grid is the cap, costed in full at 28 s a point (§9, Default 21) |
| C3 | the 7.5 h headline needs S3 | – | S3 dropped; cost restated (§0, §9): 15.6 h expected (caps 24.0), 10.7 h with S1, S4 and S8 |
| C4 | stage A's test-suite run is not costed | – | in stage A: cap 1,200 s, expected 600 s, not yet measured (§9) |
| I1 | `--verify` takes one path today | L3849, L3867–3870 | the multi-path form is a change to make, with a test (§5.7, §10 test 17) |
| I2 | the archive copy needs `.census-commit` | `check_source_root` L452–454; `src-0bc65c2` has the file | written with the archive; a root whose commit is None is refused with the switch on (Default 24, §8.1, §10 test 18) |
| I3 | `task.json` and `task.md` differ on the sensor's sub-minimum zone | D1's `task.json`: `m_min: null`, `range: null`, "2 to 6 x …, signed"; `task.md`: minimum 2 ×, range −6 to 6 | sensor twins rest on `task.md`; both texts checked; v2's rebuttal withdrawn (§4, Default 2, §12) |
| I4 | low_suction_level: a capped buffered refit "removes the fault" | opsim `level_shift`: 0 is the minimum operating level | the fault is set to L_eff, which keeps low level at 0 (§6.1, §10 test 21) |
| I5 | leave existing results files untouched | – | not changed; glossary notes in framework §4 and the plan; AVMIN.md text proposed (Appendix A) |
| I6 | hi and lo both come from hidden gate rules | `tol_bracket` L1580–1591: `RANGE_RULE` and `floor_for` | Decision 1's reasoning corrected; why the owner's 10-12 rule does not carry over (§1) |

---

## 15. v3 check items and what changed

The check of v3 (2026-10-13) read the v3 diff, review 2, the code at d877b26, AVMIN.md, the tests and the 10-08 records. Nothing was run. Its verdict: not yet ready to freeze; ready to build once the spec gaps are closed. A check of these fixes (the fix check, 2026-10-13) raised R1–R5 and two minor points; they are the last rows.

| Item | Point | What changed (where) |
|---|---|---|
| Freeze 1 | the claim-rule margin: §0, §8.4 and PA-11 said ln 3; the plan and OBJECTIONS §5 item 4 make power ≤ 0.10 primary; the glossary named no margin or reading | one wording in §0, §8.4, the PA-11 note and the plan glossary: `primary` label, wide, hi, at power ≤ 0.10; ln 3 and ln 10 reported. §6.4 gains a "Margins" line. (The added sentence that AV-min keeps its own margins was replaced after the fix check: R5 below) |
| Freeze 2 | D3 can leak into D1's cells; which commit is the freeze commit | cells frozen by the commit that adds them, pushed before any labeller run, smoke runs included; the freeze commit is the last commit on `claude/labeller-submin-v3` that changes the predictions file before the first run; hash and push time in the results file and `--label`; later changes are dated addenda (§8.1; predictions file header, §1, §2 item 8, §12) |
| Freeze 3 | no `parsimony_pairs` (counted) cell on k13024 and k13064 | PC-5 and PC-6: pp-c = main (0.8), with a basis (predictions §8, §10) |
| Freeze 4 | scoring rule incomplete | default expansion with every cell listed (predictions §2 item 1, §5); the 10-08 classes behind P0-1 and P0-2, with the records' paths and fields; relational cells (§2 item 3); vacuous aggregates void (§2 item 9); cells of a stage not run void (§2 item 5); checklist item 8 reworded; PB-2 and PB-6 bases (§10) |
| E1 | `parsimony_conflict` | checked first in `classes_of`; any simpler interior row makes it class B; recorded in `readings` and `parsimony.conflicts`; counterfactual outcomes in `readings.parsimony_counterfactual` (§5.6, §5.8, test 11) |
| E2 | the candidate cap can hide a family | each family's best row is always a candidate (§6.2 step 2, test 7) |
| E3 | no order of readings in the step | `primary` first, then `unforced`, main, pp-c; margins from power 0.10 up, hi before lo (§6.2, test 19) |
| E4 | `--band` | the prefix and repetition named as changes, with the meaning without a prefix; the profiled row, start point, bounds of other faults; non-members count toward the stop (§5.7, test 12) |
| E5 | families for equal-name answers; no distractor list | family {name (magnitude)}; distractors air_entrainment and reverse_rotation, from the benchmark appendix, not from `generator_policy` (§6.2 step 2, test 7) |
| E6 | the extra pass | what it does when a margin is no longer NI, and the classes recomputed once after it (§5.5 step 9, test 19) |
| E7 | the fill twin | which fault moves; `no_sub_side` when c⁻ < L_eff (§5.5 step 4, test 20) |
| E8 | `--stage1-also` grammar | `+` for pairs, hosts optional for hosted faults, counted by default, `:sub`, `no_hypothesis` (§5.7, test 23) |
| E9 | reading refits and side variants | `reading_bounds` per reading for side variants (§5.6, test 3) |
| E10 | row sides | from the fitted world (§5.8, test 9) |
| E11 | near-threshold rests on one start for T | stated as bounded, in `bounded_by` (§5.8, §6.3) |
| E12 | G-epa; the 49 certificates; the submin file's keys | G-epa gives `out_of_scope` with the switch on (§5.2, test 2); Appendix B lists the certificates and roots; §5.1 lists the keys |
| Wording | framework §4 and §7, plan glossary, Appendix A, queue §3 | "and" chosen over "or" for "sub-minimum excluded" (Decision 5, framework §4); framework §4 states the wider boundary group and `parsimony_conflict (boundary)`; pooling boundary cases in experiment E4's rate is an H3b item (Decision 2, framework §4, plan's H3b draft); framework §7 D1 and AV-min rows; glossary gains "gold near threshold", "undecided", the edge sentence and "away from a threshold"; Appendix A.2 gains AVMIN.md lines 1515 and 1982; queue §2 and §3 |
| Fix check R1–R3 | prediction defaults that contradicted row cells (P0-5 on five settings, P0-3 on k10002 M1@2 wide); "–" entries | predictions file only (its §2, §5, §7, §10, §11) |
| Fix check R4 | steps 2–4 ran per margin and bracket for the whole reading, so a family lost its candidates when another family was interior (D1 wide at lo), and its family cell became void | steps 2–4 per family until that family has its own interior world, in family order, with the cap shared in rounds (every twin before any buffered refit); a family has a candidate within μ when it has any disjoint row within μ, step-1 rows included (§6.2, §6.3, tests 7 and 19; predictions §2 item 3). Recosted: cap unchanged, about 50 s more expected on D1 wide (§9) |
| Fix check R5 | the sentence "AV-min … keeps its own margins" contradicted the plan ("AV-min and the labeller use one table and one margin") | replaced in §0, §8.4 and Appendix A.2's note: AV-min's margin today is ln 3 (AVMIN.md), and the plan moves both tools to power ≤ 0.10 before H3. A.1 no longer names ln 3. Dropped from the PA-11 note |
| Fix check, minor | the inspection draw's generator and cell order; framework §4 gave "the equivalence margin (ln 3)" as an example | named (predictions §2 item 7); the example now names power ≤ 0.10 as primary, with ln 3 and ln 10 reported |

---

## Appendix A. Proposed text for AVMIN.md (Decision 5; applied by the build)

AVMIN.md lives in the benchmark repository, so this note does not change it. The build applies the text below. No AV-min code changes, and no assertion changes in the tests.

**A.1 New paragraph at the end of §9.5a ("Threshold twins"):**

> **Report labels (2026-10-13).** AV-min's reports describe what its own fits show, with two labels:
> - **sub-minimum excluded:** the winning world is not clamped at a minimum, and its sub-threshold refit (§9.5) and threshold twins (§9.5a) lie outside the R3 margin (the primary margin; the other margins reported);
> - **twin tie:** a threshold twin, or a world with a fault clamped at its minimum, lies within that margin and grades differently (R3 from a twin or a clamp).
>
> The words "interior", "threshold tie" and "near-threshold" are kept for the witness labeller's rule (`LABELLER.md`, sub-minimum faults). That rule asks a different question: whether a second answer survives moving every deciding minimum by one grader tolerance, at the true world. AV-min's twins look only within 10 % of a minimum. Results files written before 2026-10-13 keep their wording: read their "interior" or "interior witness" as "sub-minimum excluded", and their "boundary tie" as "twin tie".

**A.2 Replacements in AVMIN.md:**

| Where | Now | Proposed |
|---|---|---|
| §17a table, row C1 (D1) | "air_entrainment 3.99 % + throttled 38.3 (interior), 1.044" | "air_entrainment 3.99 % + throttled 38.3 (sub-minimum excluded), 1.044" |
| §17a table, row C5 (k10022 M1 0.25 Hz) | "pipe_scaling 8.16 (present-side refit, interior), 1.010" | "pipe_scaling 8.16 (present-side refit, sub-minimum excluded), 1.010" |
| §17a, "Reading the results" | "D1 is not a tie. Its best world (air 3.99 % + throttle) is interior, and the sub-threshold air refit is 54 behind." | "D1 is not a twin tie. Its best world (air 3.99 % + throttle) is sub-minimum excluded: the sub-threshold air refit is 54 behind. Under the labeller's rule the same world is near-threshold at the range-rule tolerance and interior at the floor." |
| §17h, F2 (k13064, build 3's defect) | "…graded no fault: R2a, labelled "interior witness"." | "…graded no fault: R2a, labelled "interior witness" at the time ("sub-minimum excluded" in today's words)." |
| §17h, F2, "Where F2 acts" table, row k13064 (line 1515), column "Build 3" | "REJECT R2a (interior witness)" | "REJECT R2a (interior witness; "sub-minimum excluded" in today's words)" |
| the same row, column "What the rules should give" | "R3, a boundary tie (0.931 ≤ ln 3)" | "R3, a twin tie (0.931 ≤ ln 3)" |
| §17i, "Part (b): not done, and choices for the owner", item B (borderline intervals) | "Results report borderline cases apart, as they report boundary ties." | "Results report borderline cases apart, as they report twin ties." |
| §19 table, row "Borderline magnitude intervals" (line 1982) | "results report borderline cases apart, as boundary ties are" | "results report borderline cases apart, as twin ties are" |

Line numbers are at d877b26. A grep of AVMIN.md at d877b26 for "interior" and "boundary tie" finds no other label use (line 1255's "interior points of the box" is not a label). This text does not change AV-min's margins (for example lines 571 and 1961). AV-min's margin today is ln 3 (AVMIN.md); the plan ("One range table and one margin") moves both tools to power ≤ 0.10 before H3 (§0, claim rule).

**A.3 Test docstrings in `tests/test_avmin.py` (wording only):**
- `test_f2_brings_the_trim_class_into_the_class_table_on_k13064`: "(R2a, 'interior witness')" becomes "(R2a, then labelled 'interior witness', now 'sub-minimum excluded')";
- `test_borderline_magnitude_intervals_are_labelled`: "(as boundary ties are)" becomes "(as twin ties are)".

**A.4 Not changed:** `agentview/` (it uses neither word) and every results file (review 2, I5).

---

## Appendix B. The 49 certificates re-verified in stage A (E12)

Read from the certificates on 2026-10-13. Paths are under `D:/worldparts-data/labeller/runs/`, then `<run>/certs/<folder>/`.

**Process 1: root `D:/worldparts-data/census/src-0bc65c2`** (the certificates' own root; pin digest `7cc51a1d…`), 15 certificates, all in `dev-20261008-review`:

| Folder | Certificates |
|---|---|
| `0bc65c2_dev_ops-f3-002_a000` (D1) | `narrow-best-disjoint-H16-s1`, `narrow-best-tol-dependent-H04-s0`, `wide-best-disjoint-H19-s5`, `wide-best-tol-dependent-H04-s0` |
| `0bc65c2_dev_ops-f3-002_a003` (D3) | `narrow-best-disjoint-H17-s1`, `narrow-best-tol-dependent-H06-s0`, `wide-best-disjoint-H17-s3`, `wide-best-tol-dependent-H06-s1+proj` |
| `0bc65c2_dev_ops-f3-002_a060-h1` (D3-H1) | `narrow-best-disjoint-H02-s0`, `narrow-best-tol-dependent-H04-s0`, `narrow-w-hat-H05-s0`, `wide-best-disjoint-H02-s0`, `wide-best-tol-dependent-H04-s0`, `wide-w-hat-H05-s0` |
| `0bc65c2_dev_ops-f4-001_a001` (D2, F4) | `narrow-f4-witness` |

**Process 2: root `D:/worldparts-data/census/src-d877b26` with `--verify-root`** (recorded root `c:/users/raimo/world-model/opsbench-labeller`, which no longer exists; pin digest `3ff7c9a6…`), 34 certificates:

| Run | Folder | Certificates |
|---|---|---|
| `dev-20261008-review` | `head_census_F3-G-ind_k12000` | `narrow-best-disjoint-S289-s0`, `narrow-best-tol-dependent-H04-s0`, `narrow-w-hat-H05-s0`, `wide-best-disjoint-S322-s0`, `wide-best-tol-dependent-H04-s0`, `wide-w-hat-H05-s0` |
| `dev-20261008-review-B` | `head_census_F3-G-ind_k12006` | `narrow-best-disjoint-H05-s3`, `narrow-w-hat-H01-s0`, `wide-best-disjoint-S139-s0`, `wide-w-hat-H01-s0` |
| `dev-20261008-review-B` | `head_pilot_k10002_M1_2` | `narrow-best-disjoint-H15-s3`, `narrow-best-tol-dependent-H05-s0`, `wide-best-disjoint-H18-s1`, `wide-best-tol-dependent-H05-s0` |
| `dev-20261008-review-B` | `head_pilot_k10002_M1_3` | `narrow-best-disjoint-H15-s3`, `narrow-best-tol-dependent-H02-s1`, `wide-best-disjoint-H15-s1`, `wide-best-tol-dependent-H04-s0` |
| `dev-20261008-review-B` | `head_pilot_k10022_M1_2` | `narrow-best-disjoint-H03-s1`, `wide-best-disjoint-H03-s1` |
| `dev-20261008-review-B` | `head_pilot_k10022_M1_3` | `narrow-best-disjoint-H03-s1`, `wide-best-disjoint-H03-s1` |
| `dev-20261008-review-B` | `head_pilot_k10022_clean` | `narrow-best-disjoint-S042-s0`, `narrow-w-hat-H01-s0`, `wide-best-disjoint-S042-s0`, `wide-w-hat-H01-s0` |
| `dev-20261008-review-B` | `head_pilot_k10042_M1_2` | `narrow-best-disjoint-H16-s1`, `narrow-best-tol-dependent-H03-s0`, `wide-best-disjoint-H16-s1`, `wide-best-tol-dependent-H03-s0` |
| `dev-20261008-review-B` | `head_pilot_k10042_M1_3` | `narrow-best-disjoint-H16-s1`, `narrow-best-tol-dependent-H03-s0`, `wide-best-disjoint-H16-s1`, `wide-best-tol-dependent-H03-s0` |

Every name ends in `.json`. The 15 + 34 = 49 are every certificate in the two runs' `certs` folders.
