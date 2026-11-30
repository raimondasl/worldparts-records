# AV-min: the agent-view admission gate (design for build 1, 2026-10-08; build 2, 2026-10-09)

**Status.** Development design, not frozen. It implements E4 of `worldparts-research opsbench/paper/STUDY-PLAN-2026-10-07.md` (§2 definitions, §4 E4, §5 separation). The thresholds marked "H3" below are provisional; H3 freezes them on a dedicated calibration block. Nothing produced by this build is a reported result. Build 2 (2026-10-09) changes are listed in §17d; the results in §17, §17a and §17b were produced by build 1 and predate them. Build 3 (2026-10-10) adds two speed-ups the owner approved, each with its own switch: batched Jacobians and a shorter first round for the singles (overview, switches and the validation still owed in §17e; details in §17f and §17g). Build 4 (2026-10-10) makes the four fixes the owner approved after the first fresh block on build 3 (F1-F4, with the changes made at review); all four are in §17h. Build 5 (2026-10-11) has two parts, both in §17i: (a) census draws are graded with the original gate's own tolerance when a gate run of the draw gives one; (b) a new reason, R2m, for a magnitude that cannot be pinned down from the agent's view (§9.7, §10.3). The H3b build (2026-10-17, §17k) makes the documented-only setting primary (owner decision OD1 (b)): a rejection is checked at the second-answer band and can be band-dependent, and an ACCEPT that a G row binds is censored. It also adds the expected Δχ² and the per-claim margin (OD2 (c)), with a third and a fourth outcome, MARGIN_DEPENDENT and BAND_DEPENDENT, reported apart. Wide and narrow are now reported readings. *(2026-10-17, follow-up: they are secondary readings, out of the default run; `decide --refit-readings on` refits and reports them. R1's T_fit is a grading setting (OD8b). §17k, "Follow-up".)* The build was reviewed the same day; what changed is in §17k ("Review of the H3b build").

**What it is.** AV-min is an admission check that sees only what the agent sees. Given one task bundle folder (r1) and the task's gold answer, it returns ACCEPT, REJECT or OUT_OF_SCOPE, with the reason. It removes the three privileged dependencies that kept D1 in (`MECH-H1-P9-result.md`):
- **P1/P3 (frequency from the simulator):** every input comes from documents, logged tags or events.csv. An input with no visible source is a profiled nuisance inside its documented or physical range, never a value from the truth.
- **P9 (stratum restriction):** it fits every hypothesis the ticket allows, including pairs when the ticket allows pairs.
- **P10 (truth-anchored screen):** it anchors its screen at the best fit, and runs its absolute fit check on the best-fitting candidate. The gold is read only when grading, after every fit is done. *H3b (2026-10-17, §17k), a stated departure:* the band check of an R2 or R3 rejection fits after the gold, and whether it runs, and whether its best world is profiled at the band, depend on the gold. Its fits are not worlds of the search, and its tight table is gold-blind; everything before step 8, the expected Δχ² and the censor record included, is still made without the gold.

It also drops P4 (Asimov warm starts), P5 (exact positioner state) and the artefact mask the oracle receives.

**Sources this design rests on.**
- `MECH-H1-P9-result.md` (what must be removed);
- `groundwork-2026-09-29.md` (P1-P8, grading in §2);
- `PILOT-M1M1B-2026-10-07.md` (margins, run 1's draws);
- `RUN2-CENSUS-2026-10-07.md` (standing classes, frozen command tags);
- `LABELLER-CHECKS-2026-10-08.md`: on reports branch `claude/labeller-checks` (commit 7572247), not on main. The labeller is in worldparts-opsbench PR #7, worktree `opsbench-labeller`, `research/labeller_families.json`;
- two read-only mapping passes over the bundles and over opsim (2026-10-08). Timing scripts are in `D:/worldparts-data/avmin/scratch-mapping/`.

---

## 1. Contract

**Input.**
- `bundle`: a folder holding the r1 files: `plant.md`, `task.md`, `tables/*.csv`, `events.csv`, `data/historian.csv`, and optionally `plant.inp` and `task.json`.
  - AV-min never opens `task.json`, because it carries the stratum and generator (the P9 leak).
  - It opens `plant.inp` only in the separate leak check (§11).
- `gold`: a JSON file holding the truth's `keys.diagnosis` block: `{kind, label, faults, magnitudes: {name: {value, tol}}}`. It is passed by path and lives outside the bundle folder.
- `--scope`: the generator cell as the harness knows it (for example `F3/G-ind`). AV-min records it. It returns OUT_OF_SCOPE for anything other than G-ind, because G-ind and G-epa bundles look the same.

**Output.** `decision.json` (schema in §10.6), plus a short `decision.md`.

**Forbidden.**
- **Imports:** `generators`, `validation`, `research`, or any module that imports them.
- **Generator-side priors and laws:** opsim's own copies, which are `opsim.faults.VOCABULARY` (its hidden floors), `opsim.pump.ASBUILT_PRIOR`, `opsim.design.ROUGH_PRIOR`/`U_MINOR`, and `opsim.sensors.KINDS` (sealed A3). The narrow setting's numbers are copied into `agentview/families.json`, labelled with their source; they are never imported.
- **Files:** `task.pkl`, truth files, checkpoints, or any file outside the bundle folder and the gold file.

**Allowed.**
- numpy, scipy, pandas, wntr and the standard library.
- opsim as the forward model and physics library, on an allow-list (§13): `train.simulate_train`, `station.simulate_station`, and their dataclasses. Also `pump` (`fit_catalogue`, `PumpModel`, `Motor`, `Drive`, `AsBuilt`, `passes_iso9906`, `is_monotone`, `wear_deficit_pp`), `hydraulics` (Kv law, `positioner_play`, `Pipe`, `Valve`, `leak_flow`), `treatment` (`MediaFilter`, `UVReactor`, `lamp_output`, `sleeve_factor`), `water`, `sensors.true_value` (gauge and level conversion only), and the physics helpers in `faults` (`clog_factor`, `clean_bed_ratio`, `level_shift`, `profile`, `Fault`).
- opsim may be driven only with parameters parsed from the bundle, or with nuisances inside the declared W_D boxes.

**Run command.**

```
set OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P -m agentview decide <bundle> --gold <gold.json> --scope F3/G-ind --out <dir> [--setting wide|narrow|both] [--pairs auto|screen|all] [--budget-cpu-s 2700]
```

Run it with `PYTHONPATH=C:/Users/raimo/world-model/opsbench-avmin`. The entry point sets idle priority (Windows `SetPriorityClass` through ctypes) and the BLAS thread variables before it imports numpy.

---

## 2. Package layout

As built (build 1, with build 2's changes in §17d and build 3's in §17e; the planned split differs in places, marked "built:"):

```
agentview/                    # AV-min; imports only stdlib, numpy, scipy, pandas, wntr, allow-listed opsim
  __init__.py                 # version, SCHEMA = "avmin-decision/1" (imports no numpy)
  __main__.py                 # CLI: decide | leakcheck | parse-dump; sets BLAS threads and idle priority first
  errors.py                   # NotRepresentable (R0), OutOfScope, BudgetExceeded (R4)
  speedups.py                 # build 3: the speed-up switches (batch_jacobian, short_singles) and their defaults (on)
  families.json               # W_D narrow/wide boxes, copied with labels and sources (§7)
  parse/
    files.py                  # built: every read goes through BundleFiles (SHA-256 per file; refuses task.json/task.pkl)
    ticket.py                 # task.md: keys, vocabulary table, exclusions, pair and parsimony sentences, verdicts, options, days
    plantdoc.py               # plant.md: archetype, time zone, elevations, held levels, controls text, reference point
    tables.py                 # tables/*.csv: pipes, pump_curve_*, pump_sets, filters, uv_reactor, valve_kv, instruments
    historian.py              # built: historian AND events.csv (closed vocabulary) to a UTC minute grid; repeated hour
    bundle.py                 # built: read_bundle + cross-checks (pump sets text vs CSV, Kv law vs table, tags vs instruments)
    inp.py                    # plant.inp parser: imported ONLY by model/leakcheck.py (lint-enforced)
  model/
    build.py                  # parsed documents to opsim TreatmentTrain / PumpStation (documented leaves only)
    drivers.py                # operating log from events; driver smoothing
    world.py                  # built: TrainWorld / StationWorld = nuisance mapping, simulation, readings (observe.py merged),
                              #        converters to ticket magnitudes, reference-point simulations, SC reconstruction
    stationbatch.py           # build 3: simulate_station_batch, many cases of one station in one stacked solve, built from
                              #        opsim's own functions (speed-up A); the only file allowed some opsim internals
    uvblock.py                # built: the UV block (AIT-201 only, no hydraulic simulation)
    nuisance.py               # Param, boxes from families.json, ISO 9906 2B membership / soft penalty / projection
    faults.py                 # FaultInst / Hyp (hypothesis identity, natural-parameter names)
    leakcheck.py              # plant.inp against the documents (diagnostic only)
  fit/
    noise.py                  # artefact masks, frozen runs, over-range, sigma estimators
    project.py                # variable projection: bias segments and sensor-fault columns, bounded linear LSQ
    problem.py                # built: one (world, hypothesis, row mode) residual function
    lm.py                     # bounded Levenberg-Marquardt with own FD Jacobian, Broyden updates, budgets
    hypotheses.py             # enumeration from the ticket; hosts; null-effect drop
    search.py                 # none, singles, sensor variants, refinement, second starts, pair stage
    interval.py               # build 5 (b): 95 % profile interval and W of each magnitude of the readings' best worlds
    classes.py                # built: candidate worlds, answer classes (both readings), boundary refits
  decide/
    context.py                # built: steps 1-2 (log, masks, noise, worlds, UV blocks)
    pipeline.py               # built: the decision procedure, full-resolution pass, narrow refits, rules R0-R4, readings
    grade.py                  # grading against the gold as the task states it (+ gold tol)
    report.py                 # decision.json / decision.md
research/avmin_harness.py     # MAY import generators/validation: renders bundles from task.pkl, supplies gold, runs AV-min
research/avmin_calibrate.py   # runs AV-min on lists of clean draws; distribution of the fit-check statistic
tests/test_avmin.py           # built: one file (lint, runtime imports, isolation, parsers, synthetic decisions, converters,
                              #        harness seed refusal); slow end-to-end tests marked `slow`
```

The opsim names actually used (lint-enforced allow-list, tests/test_avmin.py `OPSIM_ALLOW`): `train` (TreatmentTrain, TrainDrivers, TrainCondition, simulate_train), `station` (PumpStation, StationDrivers, StationCondition, simulate_station), `pump` (Catalogue, PumpModel, fit_catalogue, Motor, Drive, AsBuilt, passes_iso9906, is_monotone, wear_deficit_pp), `pumpunit` (PumpUnit, UnitCondition), `hydraulics` (Pipe, Valve, positioner_play, leak_flow), `treatment` (MediaFilter, UVReactor, sleeve_factor), `water` (G, viscosity, density, water_state), `faults` (clean_bed_ratio, clog_factor only). Importing any opsim module runs `opsim/__init__.py`, which loads the whole opsim package (including `opsim.faults.VOCABULARY` and `opsim.sensors.KINDS` as objects in memory); the runtime check therefore asserts that the loaded opsim modules are within the closure of `import opsim` and that nothing from `generators`, `validation` or `research` is loaded, and the static lint asserts that AV-min never names those generator-side objects. *Build 3:* `model/stationbatch.py` alone may also take the opsim internals it needs to re-run the station solve on stacked cases (`OPSIM_ALLOW_FILE`: `station._main_ctx`, `station._assemble`, `station.COARSE_MIN`, `station.CLOSED_SCALE`, `roots.rtsafe`, `roots.ConvergenceError`, `core.Ctx`, `core.bcast`, `hydraulics.friction_factor`, `hydraulics.minor_loss`, `water.atmospheric_pressure` and eight pump-curve constants of `opsim.pump`). All of them live in modules that `import opsim` already loads.

---

## 3. Reading the bundle (`agentview/parse`)

The parsers are written from the bundle's own documentation: the task.md "Files" section, plant.md, and the CSV headers. No standalone format document exists. Every parser fails closed: an unknown table column, event string, controls sentence or vocabulary row raises `NotRepresentable(what)`, which becomes R0 (§10).

**task.md.**
- **Keys table:** in scope only when the single key is `diagnosis` (F3). Anything else is OUT_OF_SCOPE (F1, F2, F4).
- **Fault vocabulary table:** for each name, the unit, minimum magnitude, plausible range and definition.
  - Sensor-fault rows are relative to the transmitter's stated accuracy. They are resolved per host from instruments.csv: pressure min 2×acc, range ±6×acc, in bar; flow min 1 %, range ±3 %.
  - `reverse_rotation` is identity only.
- **"Faults this plant cannot host"** bullet list: the allowed set is the vocabulary minus this list.
- **Parsimony:** detected by the literal sentence "A pair is a candidate only when" after whitespace normalisation. Present at HEAD renders (6613304 and later, `generators/ticket.py` PARSIMONY_SENTENCE); absent in every dev bundle and in D1's bundle.
- **Pairs:** "a pair of faults may be present" means pairs are allowed. They are distinct names only, because `magnitudes` is keyed by name.
- **Verdicts:** identified, ambiguous and no_fault. "A fault counts only at or above its minimum magnitude."
- **Resolving-measurement options:** parsed and reported only.
- **Record length:** "N days".

**plant.md and tables.**
- **Archetype** from the title ("treatment train", "raw-water pumping station"; "pressure filtration stage" means OUT_OF_SCOPE), cross-checked with the table set (filters.csv plus uv_reactor.csv means a train).
- **Time zone** from the "Historian export" section.
- **Elevations:** source floor, minimum operating level, eye elevations, chamber elevation (`z_leak`), reservoir levels.
- **Held levels:** "The wet-well level is held at X m; it is not logged".
- **Controls text:**
  - DOL "runs direct on line at the grid frequency (50 Hz)" and D1's variant "runs at a fixed frequency command". Both resolve to DOL when the Starter line and `pump_sets.csv drive` say DOL. Precedence: the Starter line and pump_sets.csv, then the motor line.
  - VFD "follow the frequency command logged under their SC tag".
  - Valve modes: fixed (events commands), or valve_flow (setpoint events, FC-001/ZT-001 when logged).
  - "Parallel pumps run at one speed".
- **Reference operating point** (frequency, valve % or setpoint, levels, filter clean, 15 °C).
- **UV item/value strings** with units (e.g. "0.839 (output falls linearly ...)").
- **Kv:** equal-percentage, R and Kvs. The analytic law (opsim.hydraulics) is checked against `valve_kv.csv` to 3 significant figures; a mismatch is R0.

**instruments.csv.**
- Columns: tag, measurement, location, unit, range_lo, range_hi, accuracy, mounting_elevation_m, decimals.
- **Accuracy kinds**, parsed from text:
  - % of reading: FT, JT, ST;
  - % of span: PT, PDT;
  - absolute: LT in m, TT in °C;
  - turbidity "% of reading, at least x NTU";
  - AIT "% of the new-lamp reading";
  - AT-202 "%";
  - ZT "%";
  - "exact (commanded value)": SC, FC.
- **Span is never used as information** (PDT spans derive from the true maximum). It is used only for the 0.1 %-of-span deadband figure in the noise floor.

**events.csv.** A closed vocabulary, taken from 123 rendered bundles: `state at record start`, `valve command`, `setpoint change`, `pump stop`, `pump start`, `backwash start (filter out of service)`, `backwash end (in service)`, the pre-record `backwash end`, `UV sleeve and sensor window wiped`, and `instrument recalibration`.
- Anything else, including a train "Hz command" (unverified from files), is R0.
- A train has no "state at record start" row for its pump; it runs unless stopped.
- **Repeated autumn hour:** events are chronological. A local time earlier than the previous event's time takes `fold=1`. An event in the repeated hour with no such step back is taken as the first pass; the documents cannot tell (none of the 30 development bundles k13002–13061 has an event in a repeated hour). Event times are whole minutes, so no rounding is involved.
  - *Build 2:* an event of the record cannot precede the record's start. So a repeated-hour label whose first pass lies before the start and whose second pass does not is taken as the second pass, and so are the hour's later events. This is the case of a record that starts where the second pass begins: its "state at record start" row carries a label of the repeated hour. The pre-record `backwash end`, the one event kind logged before the start, keeps the first pass.

**historian.csv.**
- Long format (timestamp, tag, value, quality). `quality` is ignored, because it is "Good" on every row seen.
- Each label is converted from local time to UTC at full (second) resolution first, and only then rounded to the nearest UTC minute (labels jitter ±5 s).
  - Rounding the local label first is wrong on both change nights. On a spring-forward night a reading labelled 01:59:55–01:59:59 rounds to 02:00, a local time that does not exist; k13014 was R0 for this in the fresh run of 2026-10-08. On a fall-back night a first-pass reading labelled hh:59:5x rounds into the hour after the repeated one.
  - A label inside a spring-forward gap does not exist in the zone: R0.
  - On a night without a change the output is byte-identical to rounding first (checked on all 58 local bundles without a change night).
- **Repeated autumn hour.** plant.md says only "local time (zone), including any daylight-saving change". The export is in label order (timestamp, then tag), so the two passes of the hour interleave in the file, and neither the file order nor the jittered labels tell them apart.
  - *Build 2:* per tag, AV-min assigns each repeated label to a pass from the values: no two readings of a tag share a UTC minute; no reading falls outside the record; the tag's readings just before and just after the hour anchor the two passes; among the assignments left, the one whose passes are the smoothest series (least sum of squared steps, minimised exactly) is taken; ties go to file order (the earlier row is the first pass).
  - *Build 2: the record's extent.* Records start and end on whole UTC hours, so a record can end exactly where the first pass ends, or start exactly where the second pass begins. The readings outside the repeated hour fix the record's ends; when they lie on one side only, the record's length from task.md ("the attached N days of historian data") fixes the other end. Without that length such a record is R0.
  - **What continuity cannot do.** A step that starts and ends inside one pass (a pump stop or start, a drive or valve step) reads the same level at both anchors, so the values do not say which pass it belongs to, and the rule may put it in the other one. AV-min does not claim to place it. Those readings stay in the masked rows, but they still drive the model there (SC drive commands on stations; LT, TT, AT and UVT on trains). Holding the drivers at the anchors in such an hour is not built (§17d).
  - Every grid minute a repeated-hour reading could fall on is masked from the likelihood (`fold_rows`: both hours and the minute after, 121 rows on a 1-hour change inside the record); the values still drive the model. The reading, with the limit above, is declared in `decision.json.assumptions` when a record has a repeated hour.
- Duplicate (minute, tag) pairs keep the first row and count the rest.
- The output is a minute grid × tag matrix with NaN for dropouts.
- Every logged tag must appear in instruments.csv and vice versa (R0 otherwise; seen equal in 19 of 19 bundles).

**Declared conventions** (written into `decision.json.assumptions`):
- DN is the internal diameter.
- Motor slip is proportional to load (opsim Motor).
- Water properties come from opsim.water at the logged temperature.
- Recalibration events start a new bias segment on trains too; train plant.md does not state this.
- pipe_scaling acts on train pipes 1-4 and on station main 1 and main 2 (code-confirmed reading of "the main pipes").
- Lamp hours accrue only while flow > 0 (code-confirmed, undocumented).

---

## 4. The forward model (`agentview/model`)

`build.py` constructs the opsim dataclasses from parsed values only.
- **Pump:** the catalogue model is `PumpModel.from_fit(fit_catalogue(cat), cat)`, built from the printed curve, which is the generator's own rounded catalogue.
- **Motor and drive:** from the printed tables.
- **Pipes:** length, DN, stated roughness and K.
- **Valve:** Kvs, R and deadband.
- **Filter:** area, branch K and DN, and the rated clean drop.
- **UV:** every printed field.
- **Hidden leaves:** set from the nuisance vector (§7).

The model uses the documented 50 Hz for DOL motors, and nothing from plant.inp.

**Round-trip test** (harness side, `tests/test_avmin_parse.py`): rebuild from census renders that carry `task.pkl` beside r1, and compare every documented leaf with `task.plant` to print precision. This also shows that M8 (a documented scalar simulated at an offset) cannot be absorbed by the build.

*Built:* the round trip was run by hand on run 1's k10022 clean render (`D:/worldparts-data/avmin/scratch/build_check.py`): every documented leaf of the built train equals `task.plant` (the catalogue fit is the generator's own, exactly); only hidden leaves differ (as-built, realised roughness, u multipliers, filter r_kc/k_u/a_dep/b_dep/capture/f_irr, c_tss, `z_intake_min`). The printed lamp hours (6 significant figures) differ from the truth by 0.004 h and the printed clean drop by 0.013 %. Not yet a pytest test.

**Train simulation.**
- `simulate_train` runs on the minute grid. The filter deposit couples the record, so the whole record is simulated and rows are sampled afterwards.
- **Search stride s:**
  - s = 6 for fixed-control trains: drivers are subsampled, and the positioner play is precomputed on the full command series and passed through a zero-deadband valve. A test checks this is equal to the direct path.
  - s = 1 for valve_flow and vfd_flow trains, where the stride error (0.1 % of flow at s = 15) exceeds the noise.
- **Decisions use full resolution only** (§9.6).

**Station simulation.** `simulate_station` is evaluated at the sample rows only, with `y = positioner_play(u_full, deadband)` precomputed and a zero-deadband valve. This is exact, and about 5x cheaper. Rows inside pocket periods (valve closed, no pump) are excluded, because compliance and `k_stopped` are undocumented.

**Valve-flow trains.** These are simulated natively from the setpoint events: the documented controller holds FT-001 at the setpoint by moving V-1. When FC-001 and ZT-001 are logged, they are observations, not inputs:
- FC-001 with σ = max(10^-decimals, 0.001×span)/√12;
- ZT-001 with a profiled offset.

On M2 (tags removed) nothing is missing, and a throttled valve becomes nearly invisible. AV-min should then find equivalent competitors and reject on R3; it must not crash.

**`observe.py`** (*built:* `TrainWorld.readings` / `StationWorld.readings` in `model/world.py`). Maps opsim signals to readings:
- gauge pressure at the mounting elevation (documented);
- level above its zero (documented);
- FT-001's location from instruments.csv and the Controls text;
- motor input for DOL and drive input for VFD (documented);
- AIT-201 through `UVReactor.sensor`.

---

## 5. Operating log and masks (`model/drivers.py`, `fit/noise.py`)

**Drivers (agent-visible sources only).**

| Driver | Train | Station |
|---|---|---|
| t | historian minute grid | same |
| t_c | TT-001 (*built:* centred mean of 61 rows) | TT-001 (same) |
| z_src | LT-001 + zero + input bias | LT-001, or held constant ± nuisance |
| z_cw / z_res | LT-002 + zero + input bias | LT-002, or held constant ± nuisance |
| turb, uvt | AT-001 (*built:* centred mean, 31 rows), AT-202 (centred mean, 61 rows; the 5-row median left 0.1 of excess chi2_nu on AIT-201 from UVT noise) | – |
| on | events (pump stop/start, backwash) | events + state at record start |
| in_service | backwash events | – |
| f | DOL: 50 Hz (wide: + Δf nuisance) | DOL 50 Hz; VFD: SC-5x0 (*built:* deadband-crossing reconstruction, §6) |
| u_valve / q_sp | events commands / setpoints | events commands |
| lamp_hours0, sleeve_cleans | plant.md, wipe events | – |

**Masks.** Each mask is applied to the agent view only, and each count is reported.
1. **Event transitions:** rows within ±2 minutes of every event. The data change about 30 s before the event minute.
2. **Range-floor singletons:** an isolated value equal to range_lo or 0.00 whose neighbours differ by more than 20σ.
3. **Outliers:** |y − centred 5-row median| > 8σ, iterated once after σ is estimated.
4. **Frozen runs on measured tags:** a run of exactly repeated values of length L_meas = 10 rows or more.
   - On an observation tag, the run's rows are masked for that tag.
   - On a driver tag (LT, TT, AT), every row in the run is masked for every tag. This is the input-gap rule; values are never interpolated across the run.
5. **Command tags (SC, FC):** repeats are normal under the deadband. A VFD SC tag constant for L_cmd = 60 rows or more is treated as a possible frozen run, and its rows are masked for all tags. The count is reported. A train or station with no VFD has no SC rule.
6. **Rows with σ = 0** (flows with the pump off), backwash periods and station pocket periods are excluded.

*Built, changed or added after the first development runs:*
- **Driver frozen runs mask only the block that uses the driver** (LT-001, LT-002, TT-001, AT-001: the hydraulic block; AT-202: the UV block). Masking every tag removed 816 of 2,880 rows on k10022 clean.
- **SC rule over the drive's own rows.** A VFD SC run of L_cmd = 60 rows or more is counted only over rows where that drive follows its own command (running, no direct-on-line pump beside it). Applied to every row, the rule masked the whole record of a census station whose standby VFD never ran.
- **Command-tag floor singletons:** a 4-20 mA under-range spike on an exact tag (a value at range_lo whose neighbours both differ by more than ten deadbands) is masked; it had put a running VFD at 0 Hz.
- **FC frozen runs, model-based (new rule 5b):** after a first no-fault fit, a constant run (10 rows or more) of a logged controller output is masked when the fitted command moves by more than two deadbands inside it (the historian would have stored a change). On k10042 this moved the first no-fault fit from chi2_nu 96 to 1.34.
- **Over-range (new rule 7):** a reading above range_hi or below range_lo is masked for that tag. Transmitters clip at 3.8-20.5 mA; the clip level is not documented, the range is. A census station's FT-101 sat at its clip for an hour (chi2/n 5.8 for that tag at the true world).

*Build 2 fixes from the fresh run k13002-13061* (`notes/AVMIN-BUILD2-DIAGNOSIS.md`; the saved best worlds re-evaluated under the new masks, no refit):
- **Floor singletons against the nearest logged neighbours** (rule 2 and the command-tag rule). The rule compared a range-floor value with the rows on either side, so a dropout beside a spike hid it. k13046 (a clean valve-flow train): one FC-001 row at 0.00 beside a dropout, at −1,981σ, was 99.5 % of the no-fault χ² (χ²_ν 268). With the fix the first no-fault fit converges at χ²_ν 1.013.
- **Frozen SC runs that end in an unexplained jump (new rule 5c,** `fit/noise.frozen_command_runs`). A constant SC run of L_meas rows or more whose next stored value differs by more than two deadbands, with no pump starting or stopping within the event mask, is a frozen export. Its rows after the first are masked for every tag where the drive runs, except rows where a direct-on-line pump runs beside it and the held value is within two deadbands of 50 Hz (there the drive runs at the grid speed, which the held value matches). Count: `masks.frozen_cmd_step_rows`.
  - **Why.** Under the documented export (plant.md: a value is stored when it moves by more than 0.1 % of span), a moving command is stored about one deadband at a time. The documents name one cause of a step: a pump starting or stopping beside the drive (parallel pumps run at one speed). An operator's drive-command event is R0 in this build. Assumption (labelled): no other step occurs.
  - **What it fixed.** k13019, k13043 and k13048 (P1 on a drive; best world of the gold's class) had SC-510 frozen for 8-36 drive-own minutes while ST-410 showed the speed moving, then a jump of 6.7-48 deadbands. The runs were under L_cmd = 60 drive-own rows, so they were kept, and the reconstruction held the frozen value (a change of more than two deadbands reads as a step). Those rows carried 92 %, 18 % and 73 % of the best world's χ². The three now fit at χ²_ν 1.030, 1.014 and 0.949. k13027 shows why the mask skips some rows: P2's SC-520 held 50.0 Hz from its start beside the grid-speed P1 until 94 minutes after it stopped, and masking the whole run removed 265 of 1,440 rows that needed no held value. The six stations with P1 on a drive that fitted still fit (0.957-0.997 re-evaluated). On those six, every such run was already masked, by L_cmd (k13016, k13035, k13040, k13059) or by a frozen level run (k13040).
- **A frozen run that starts where another ends loses its first row** (rule 4). The first value of a run is kept as genuine, but overlapping export runs can start a run at a value held from earlier, and the masked neighbours hide it from the outlier rule. k13043's PT-212: one row at 58σ, 16 % of the best world's χ² (χ²_ν 1.253 without this fix, 1.014 with it).

---

## 6. Noise model (stated choice)

**Primary: noise estimated from the data, with profiled biases.**
- Per tag, σ = 1.4826·MAD(Δ²y)/√6 over valid, unmasked, steady rows (second differences that span no event).
- For reading-based kinds (FT, JT, ST, AIT) the estimate is relative: s_rel from Δ²(y)/y, and σ_i = s_rel·|ŷ_i|.
- Floor: σ ≥ 10^-decimals/√12 (the print quantum).
- **Exact tags** (FC-001, and SC when used as an observation): σ = max(10^-decimals, 0.001×span)/√12. This is the labeller's rule.
- **Each instrument's systematic error** is a bias profiled per recalibration segment, bounded by the setting's bias box (§7): an offset for span-, absolute- and %-unit kinds, a gain for reading-based kinds.
- **Input-variance propagation for VFD stations:** the held SC value lags the true frequency by up to ±0.06 Hz. Each row's variance gets (∂ŷ/∂f)²·(0.06)²/3, with ∂ŷ/∂f from one finite-difference simulation at the "none" optimum, frozen thereafter. Reconstructing f from the deadband crossings is a later stage, if clean VFD draws fail the fit check.
  - *Built (both stages, because dev ops-f3-003 failed the fit check without them: chi2_nu 2.65 at its gold pair):* the command is reconstructed by linear interpolation between the rows where the stored value changes, plus the residual lag db/(2M) of a minute average in the direction of motion (M rows between the knots); a change of more than two deadbands is a step and is held. On census k12000 (truth known, harness side) the reconstruction error is 0.018 Hz rms, about db/sqrt(12). The input variance is then (∂ŷ/∂f)²·db²/12 (not db²/3), with ∂ŷ/∂f from one finite-difference simulation (+0.01 Hz) at the first no-fault optimum. With both, ops-f3-003's gold pair fits at chi2_nu 0.89.

**Why the stated accuracy is not used as σ.** The stated accuracies are bounds. The data scatter is 0.1-0.6× the stated accuracy (PT 0.2, FT 0.3-0.47, LT 0.5-0.6, AIT 0.1). Using them as Gaussian 1-σ shrinks every χ² about 100-fold. That blinds the fit check and breaks the link Δχ² = 2·KL to the labeller's margins, which uses the generator's σ with profiled biases.

**Sensitivity readings, reported but not decided on.**
- (a) Stated accuracy as Gaussian 1-σ, with no profiled bias.
- (b) The data σ plus a deadband term, σ² + (0.001×span)²/12.
- (c) Quasi-likelihood: every Δχ² divided by max(1, χ²_ν of the best fit).

**Harness-only diagnostic.** The calibration tool reports σ_est/σ_gen per tag on harness-rendered draws. The generator's σ is known there, never to AV-min.

---

## 7. Nuisances: W_D, both settings

The boxes are copied from `opsbench-labeller/research/labeller_families.json` (labeller-families/1), so that AV-min and the labeller do not disagree by construction. A test compares `agentview/families.json` with that file when the file is present, and skips otherwise. **Primary setting: wide**, which is stated tolerances plus physical ranges. *H3b (§17k, owner decision OD1 (b)): the primary setting is now documented, the documented-only table (`families.json: settings.documented`, with a basis code on every row); wide is refitted from it and reported.* *(2026-10-17, follow-up: wide and narrow are refitted only with `decide --refit-readings on`; the default run has the documented readings alone, §17k.)* The narrow setting uses generator priors, which are themselves privileged (the ±3 % prior is reported as a privileged input, study plan §7). Narrow is a reported reading.

| Class | Narrow (generator prior, labelled) | Wide (stated/physical, primary) | How it is fitted |
|---|---|---|---|
| As-built pump (f_q, f_h, s_h, f_l, s_l), per running pump | box f_q .95-1.05, f_h .97-1.03, s_h ±.03, f_l .90-1.25, s_l ±.10 | f_q .92-1.08, f_h .95-1.05, s_h ±.05, f_l .85-1.30, s_l ±.15 (small pumps ≤ 10 kW: f_q .90-1.10, f_h .92-1.08) | Both settings add ISO 9906 2B at the catalogue BEP and a falling curve. Soft penalty 1e4 during the search; hard `passes_iso9906`/`is_monotone` check at the optimum. A non-member optimum is projected (shrunk towards the catalogue) and refitted. |
| Roughness ratio realised/stated | [0.5, 2] | [0.25, 4] | One common factor (*built:* for stations too; the short suction and discharge pipes' friction is absorbed by their u groups). |
| Minor-loss multiplier u | [0.9, 1.1] | [0.7, 1.3] | Two groups. Train: suction side (pipe + strainer); chain (discharge, check, pipes, filter branch, UV inlet). Station: suction, discharge, mains. |
| DOL frequency | 50 Hz exactly | 50 ± 0.5 Hz (half the last printed digit) | One parameter Δf. |
| Held levels | ±0.005 m | ±0.005 m | One per held level. |
| Level and temperature input biases (LT-001, LT-002, TT-001) | KINDS bias half-width | stated accuracy | Nonlinear (they enter through the simulation). The LT tags used as drivers are not observations. |
| Output sensor biases | KINDS half-width | stated accuracy | Profiled linearly (§9.2). |
| AIT-201 window drift, AT-001 drift | KINDS ranges (UV −5-0 %/30 d; turbidity 0-3 %) | [0, 2×] those ranges (*generator-derived*: 2 × the generator's range, kept equal to the labeller's wide `drift_rule = double`; no physical range is documented) | AIT: a linear column in the UV block. AT-001: folded into the deposit rate. |
| Filter underdrain share of the clean drop | [0.1, 0.3] | [0.05, 0.5] (assumption) | Nonlinear. |
| Deposit law a_dep, b_dep | [0.2, 0.8], [0, 0.15] | [0.1, 1.2], [0, 0.31] (*generator-derived* assumption) | Nonlinear. Capture and c_tss are held at the generator's narrow midpoints (labelled). No train bundle logs effluent turbidity, so the filter drop depends on c_tss·capture only through a_dep·s and b_dep·s², s = c_tss·capture/1.365e-3: holding the product is a reparametrisation. Over the generator's c_tss and capture priors s spans 0.623-1.421, so a_dep·s spans 0.125-1.137 and b_dep·s² reaches 0.303. *Review fix:* the wide b_dep box was [0, 0.3], which missed that corner; it is now [0, 0.31]. The wide boxes are derived from the generator's priors, not from a stated physical range: a known exception to "wide = physical" (§19). |
| *Built:* irreversible fraction f_irr (only when the record has a backwash) | [0, 0.05] (generator prior) | [0, 0.1] (assumption) | Nonlinear. Holding it at a midpoint left up to 1.5 sigma on PDT-001 after a backwash. *H3b review (§17k):* the wide box is twice the narrow prior, so the documented setting codes it G (numerically tied). |
| UV sleeve rate, initial sleeve state | 0.01/day, just wiped | [0, 0.05]/day, [0.9, 1] (assumption) | UV block. *Built:* the sleeve rate also carries the sensor window drift (both linear in the days since the last wipe, both reset at the wipes), so its box is [rate_lo, rate_hi + window drift]: narrow [0.01, 0.0117]/day, wide [0, 0.0533]/day; the AIT-201 bias is an offset per recalibration segment; the UVT analyser's input bias is a nonlinear parameter of the block. |
| Leak exponent β (leak hypotheses only) | [0.5, 1] | [0.5, 1] | Nonlinear. |
| Positioner | deterministic `positioner_play` from the documented ±0.5 % | same | No parameter. The initial state is the first command. |

**Labelled.** Every row cites its source and label (generator_prior, stated_tolerance, print_precision, assumption) in families.json. The wide entries marked "assumption" have no labeller counterpart and are listed as divergences in the report.

**Fault temporal form.** Physical faults are constant over the record in the search (labelled assumption: F3 tickets state no onset). For sensor faults, the onset is a grid of 8 fractions of the record, {0, 1/8, …, 7/8}, with offset (step) and drift (ramp to the record end) forms. The labeller's wide onset range is [0, 0.99].

**Onset rescue.** When R1 fails on the best hypothesis, one refit is made with a step onset (8-point grid) for its physical faults. The result is reported, and it is used only if it passes R1. *Not built in build 1.*

---

## 8. Hypotheses (`fit/hypotheses.py`, `model/faults.py`)

**Enumeration from the ticket only.**
- **Singles:** every allowed name × host. Pump faults go on each pump; sensor faults on every gauge PT (never a PDT) and every FT, in each form. Faults the generator never plants stay in, if the ticket allows them (low_suction_level on trains, air_entrainment, reverse_rotation).
- **Pairs:** distinct names only. Host variants are expanded only for the pair's members that the pair stage keeps.
- **Null-effect drop.** A hypothesis whose fault leaves every prediction unchanged at m_max (Σ(Δŷ/σ)² < 0.132, the power ≤ 0.10 margin) is dropped and listed. The typical case is a pump fault on a pump that never runs in the record. Such a world is observationally identical to its fault-free twin; keeping it would reject every station with a standby pump. This is a labelled convention, and the dropped list is reported for the labeller.
  - *Built:* a pump fault on a station unit that never runs (and check_valve_passing on a unit that is never on standby beside a running pump) is dropped by that rule directly; so is (build 2) check_valve_passing on a unit that runs at the documented reference operating point (the ticket defines the magnitude only for a standby pump's check valve there, so it has no magnitude); every other single is tested with Σ(Δŷ/σ)² at the end of its range, from the scan, against the no-fault optimum.
- *Built: sensor faults.* Every host × form × onset variant (2 forms × 8 onsets per gauge PT or FT) is scored by projection alone at the no-fault optimum (no simulation); the best variant per fault name is refitted with the nuisances free and stands for that name in the class table and in the pair stage (the screen's best 8 variants per name are reported as `sensor_screen`). Host variants of physical faults are fitted per host as singles; in pairs each name enters with its best host. *Review note:* the pair stage therefore covers only the best variant of each name. Pairs such as a PT-101 offset + throttle, or a drift form or another onset on PT-102, are never fitted. The bundles without a parsimony sentence (D1, dev) were decided on this subset, and `decision.json: pair_coverage` states it. Re-screening every sensor variant by projection at each pair's optimum is an open item (§19).

**Natural parameters, and conversion to ticket magnitudes at the optimum.**

| Fault | Fitted parameter (opsim field) | Ticket magnitude (computed once, at the end) |
|---|---|---|
| worn_pump | w (UnitCondition.w) | `wear_deficit_pp(as-built pump, w)`: relative to the fitted as-built pump, at catalogue BEP flow and speed |
| pump_running_slow (VFD only) | k_slow | 100(1 − k_slow) |
| wrong_impeller_or_trim | trim | 100(1 − trim) |
| reverse_rotation | reverse = True | identity |
| blocked_suction_strainer | k_block | k_block·Q_bep²/(2g·A_s²) |
| low_suction_level | Trains with logged LT-001: none, because the level is a driver. Stations with a held level: dz_src | z_min_op − mean source level over the record (`level_shift` definition). On trains this is a derived feature of every world (§8, classes), not a hypothesis of its own. **Before coding, check which signal LT-001 reads in opsim (H_src or z_src).** |
| air_entrainment | alpha | 100·alpha |
| throttled_valve | valve_k | 100(1 − valve_k) |
| check_valve_passing | c_cv | backflow % of duty flow, simulated at the documented reference point in the fitted world |
| clogged_filter | clog factor c | `clean_bed_ratio(filter, q_r, t_r, M_irr_end, c)`, with M_irr_end from the final simulation |
| pipe_scaling | scaling s (roughness = max(realised, s·stated)) | s |
| leak | c_leak, β | % of station flow at the documented reference point (printed levels, 0.01 m) in the fitted world |
| uv_lamp_degraded | lamp_k | 100(1 − lamp_output(hours_end)·lamp_k). Includes aging; hours_end = lamp_hours0 + running minutes from the log. |
| pressure_sensor_fault, flow_sensor_fault | linear column (§9.2), with onset and form | the fitted signed offset or end-of-record drift (bar; % of reading) |

**Bounds.** Each magnitude is fitted over the ticket's **plausible range** (worn_pump 0-30, trim 0-15, throttled 0-80, pipe_scaling 1-50, sensors ±6×acc, …), mapped to natural-parameter bounds at the documented centre. Build 1's plan said the bounds are re-checked after conversion and the fit redone with that bound active when the converted magnitude leaves the range. **That re-check is not built.** Three ranges reach past the ticket's maximum on purpose, by AV-min's own 1.25 margin, which no document states: worn_pump (1.25 × the w of a 30 pp deficit), leak (0.25 of the reference flow for the ticket's 20 %) and check_valve_passing (below). A fit there can convert outside the ticket's range, for example a check valve at about 24 % at the end of its range.
  - *Built (build 2):* such a fit is kept as fitted and flagged: `out_of_range` lists the faults whose converted magnitude lies outside the ticket's plausible range, per fit (`hypotheses`) and per candidate (`class_table`). Grading and the class are unchanged. The margin is an H3 item (§19).
  - *Built (build 2, check_valve_passing):* the conductance range is [0, 1.25 × C(20 %)], C(m) the conductance of a backflow of m % of the duty flow at the documented reference point with every nuisance at its centre (ratio iteration on AV-min's own converter), 20 % the ticket's plausible maximum. The `[present:]` boundary refit spans [minimum, that range end]. Build 1 capped the conductance at 0.05 q_s / √(guaranteed head), about 4.5 % of duty flow, and stopped every check-valve fit of the fresh run (k13003, k13032, k13040) at that bound.

**Answer classes.**
- A fitted world's class is (verdict, set of names whose magnitude ≥ the ticket minimum). Faults fitted below their minimum drop out ("a fault counts only at or above its minimum"), so a single fitted at sub-threshold has class no_fault.
- On trains, low_suction_level is added to every world whose mean source level (with its bias) is ≥ 0.5 m below z_min_op.
- Host variants and forms share a class.

**Labeller-compatible reading** (reported): magnitudes restricted to [m_min, m_max], with "none" holding no fault parameter, as in the labeller. The class-best χ² per class (§9.5) gives both readings from the same fits, through boundary refits.

**Converter validation** (`tests/test_avmin_convert.py`, harness side, may import generators):
- **Setup:** on census renders with `task.pkl` (controls-final/6613304 clean twins, scratch/light-6613304, and the run 1 pickles), AV-min's converters are applied to the truth condition with the truth's hidden leaves.
- **Check:** the output must reproduce `task.faults[*].magnitude` within tol/10.
- **Converters:** worn_pump, leak, clogged_filter and uv_lamp_degraded exist on the generator side today; these are the re-implementation risk.
- **If one fails:** that fault's converter is marked unvalidated in every decision.

**Parsimony.**
- **Sentence present (HEAD renders):** pairs are fitted only when none and every single fail R1 (χ²_ν > T_fit). "Explain the data" is read as passing the absolute fit check. The relative reading ("as well" = within the primary margin) is a sensitivity, computable only with `--pairs all`.
- **Sentence absent (dev bundles, D1):** every pair is a candidate at the same level. AV-min uses the pair screen (§9.4), not a shortcut. The cost is reported as "no stated parsimony rule".
- *Build 2 fix: what the pair rule counts* (fresh run k13002-13061, RESULTS-AVMIN-FRESH-2026-10-08 §3.1).
  - **The defect.** The pair rule counted fitted faults. The candidate filter also counted the low level read from a logged sump level. So when a single passed the fit check, every "one fitted fault + logged low level" world was dropped. k13011 and k13051 lost the gold's world; on k13016 and k13056 the class table kept one row.
  - **The rule now.** Both places count **fitted** faults (`fit/search.n_fitted`): the hydraulic hypothesis's faults, plus uv_lamp_degraded when the UV block carries it. With pairs off, the filter (`fit/classes.within_parsimony`) keeps every world with at most one fitted fault. `decision.json: pair_rule` lists the worlds that passed (`passed`) and the count (`count`).
  - **A low level read from the logged source level is not a fitted fault** (trains; stations that log the wet-well level). It is "a derived feature of every world" (table above). It still names the answer and counts towards the two faults an answer may hold: a third fault is not an answer. Where the level is held, low_suction_level is a fitted fault and counts.
  - **Why.** This section's rule is about fitted hypotheses: pairs are fitted only when none and every single fail. On such a plant every world carries the same logged low level, so it shifts every world's answer by the same name. It should not change which worlds compete. Without a low level, none and the singles compete; with one, {low level} and {low level + one fault} compete in the same way, with boundary refits and the full pass.
  - **Reading, stated (an H3 item, §19).** The ticket's sentence names answers, and a one-fitted-fault world here answers a pair. Read literally, that pair would be a candidate only when the low level alone fails to explain the data. AV-min reads the sentence over fitted explanations instead. Where the two readings differ, the low level alone passes the fit check and a one-fitted-fault world fits better by more than the margin. There AV-min's best answer is the pair, while the literal reading answers the low level alone.

---

## 9. Fitting (`fit/`)

### 9.1 Blocks

**Trains** decouple into two blocks. The total χ² for a hypothesis is the sum of the two block minima.
- **UV block:** AIT-201 only. The prediction is i0·lamp(hours)·lamp_k·sleeve(t; rate, s0, wipes)·(UVT/UVT_ref)^sensor_cm, with a gain bias and a drift column. It needs no hydraulic simulation (the run-hours come from the log). It carries uv_lamp_degraded and its nuisances, and costs milliseconds.
- **Hydraulic block:** everything else, including PDT-001 with the deposit law. One opsim simulation per evaluation.

So a pair of one UV fault and one hydraulic fault needs no new fit: it is the UV-block fit with the fault plus the hydraulic-block fit with the other.

*Built:* the UV block's bias is an offset per recalibration segment (AIT-201 states its accuracy as % of the new-lamp reading) and the window drift is carried by the sleeve rate (§7); it is fitted with `scipy.optimize.least_squares` from four starts (it costs well under a second). Four UV fits are made per setting: none (lamp_k = 1), free (m in [0, 60]), present (m in [20, 60]) and sub-threshold (m in [0, 20)). A hydraulic pair combines only with the UV none fit (a third fault is not an answer).

**Stations** form one block.

### 9.2 Variable projection

Inside each residual evaluation, the linear parameters are profiled per tag by a small bounded least squares (`scipy.optimize.lsq_linear`):
- the bias segments (an indicator per recalibration segment, or ŷ·indicator for gain kinds);
- for sensor-fault hypotheses on that tag, the fault column: a step from the onset, or a ramp from the onset to 1 at the record end, scaled to ticket units.

The weighted residual vector after projection goes to LM. Projected parameters count in the dof.

### 9.3 Nonlinear fit

**Solver.** Bounded Levenberg-Marquardt (`scipy.optimize.least_squares`, method `trf`, `x_scale='jac'`) on the projected residuals.

*Built:* AV-min's own bounded LM (`fit/lm.py`): each step solves the damped linearised problem inside the box exactly (a small bounded least squares on the Cholesky factor of J'J + λ·diag(J'J)); a fresh forward-difference Jacobian at the start, after two rejected steps and after every third accepted step, Broyden rank-1 updates in between; converged when the bounded Gauss-Newton step at a fresh Jacobian predicts Δχ² < 0.02. The first version clipped an unbounded step, which declared convergence at a χ²_ν of 2.8 on a clean train whose true world fits at 1.0. No central differences at kinks. Budgets (Jacobians): no-fault 8, then the model-based masks, then 17 more; singles 6 (stage A), plus 8 for every unconverged single within ln 10 + S of the best (stage B); one Latin-hypercube second start (6) for the three best competitive singles; pairs 8; boundary refits 6; full-resolution pass 4; narrow refits 4. Fits stopped by the budget are labelled `budget` and their χ² is an upper bound. *Review fix:* the rules now say so. Every reading carries `dchi2_kind`: `exact` when the best world and the nearest other class's world are both converged fits; `an upper bound` when the competitor stopped on its budget or is a threshold twin (§9.5a), so its class can only fit better; `indeterminate` when the best world did not converge. `decision.json: flags` repeats a non-exact kind and flags an ACCEPT whose nearest other class is within ln 10 and not exact (a possible hidden R3). Flags are reported, never decisive in build 1 (§19).
- **Jacobian:** AV-min's own forward-difference Jacobian, relative step 1e-6. opsim roots converge to 1e-14 and the Anderson loop to 1e-11. Central differences for parameters at a kink: positioner shut-off, check-valve closure, a magnitude at a bound, the max() in pipe_scaling.
  - *Build 3 (speed-up A, §17f):* on stations, all columns of a Jacobian are solved in one stacked station solve (`model/stationbatch.py`, built from opsim's own functions). Each column has the bits of its own `simulate_station` call, so the Jacobian is unchanged. Switch: `decide --batch-jacobian on|off` (default on).
- **Budget:** at most 12 Jacobians per fit (max_nfev). Convergence and the stop reason are recorded. An unconverged fit's χ² is an upper bound, and is labelled so.
  - *Build 3 (speed-up B, §17g):* each single's stage-A fit pauses after a short round of 2 of its 6 Jacobians. Only the competitive singles go on, and they resume exactly where they paused, so their fits are build 2's. The others stop, labelled `short round` (an upper bound). Switch: `decide --short-singles on|off` (default on).
  - *Build 4 (F2, §17h):* a single that passes the fit check but lies outside stage B's screen is no longer dropped. It is refined in rounds of 8 Jacobians until it converges, stalls or has had 4 rounds, then gets a second start of its own and, in the class stage, its boundary refit.
  - *Build 4 (F3, §9.6, §17h):* a narrow refit that ends more than ln 10 above its wide world, of a world that could change a narrow reading (§9.6), gets a second start (the narrow box's centre) and up to 3 more rounds of 4 Jacobians.

**Hydraulic parameter vector**, about 10-16 entries on a train:
- as-built 5;
- roughness 1;
- u 2;
- filter share 1;
- a_dep, b_dep 2;
- LT-001, LT-002 input bias 2;
- TT-001 bias 1;
- Δf 1 (wide only);
- fault 1-2 (and β).

**Search order.**
1. **none:** start at the documented centre (as-built identity, roughness 1, u 1, share 0.2, deposit mid-range, biases 0).
2. **Singles:** first a 1-D magnitude scan (7 points over the plausible range) with nuisances at the none optimum; then LM from the best scan point.
3. **Second starts.** For hypotheses within Δχ² ≤ 4.605 + S of the current best after step 2, two Latin-hypercube starts on the nuisances, seeded by sha256(bundle files ‖ hypothesis id). No randomness comes from the truth, and nothing is warm-started from the gold.

### 9.4 Pair stage

When pairs are candidates (§8):
1. **Predict every pair's χ²** with one Gauss-Newton step from the union of its two single optima. The nuisances are shared and the stacked Jacobian columns of both singles are reused, so no simulation is needed beyond the one evaluation at the union point.
2. **Fully fit** (warm-started from the better component):
   - every pair predicted within χ²_best + 4.605 + S;
   - the top K = 6 by prediction;
   - every pair of the 4 best singles.
3. **Report** every other pair as `screened` with its prediction, as the labeller's `bounded_by` does.

S is the screen slack: provisionally S = 25 + 0.1·χ²_best,single (H3).

`--pairs all` fits every pair. It is run once on D1 and once on dev ops-f3-003, to measure what the screen misses and what it costs.

*Built:* the Gauss-Newton prediction uses the Jacobian columns the singles' LM returned (Broyden-updated, so approximate); a pair of two sensor faults on the same tag is not formed. With S = 25 + 0.1·χ²_best,single and χ² of order N (≈ 13,000-19,000 rows), S is 1,300-2,000 on a clean draw and far larger on a misfit draw, so in practice the screen keeps almost every pair: the provisional S does not screen (an H3 item; the cost is reported).

*Build 4 (F1, §17h): the screen value is evaluated, not only predicted.* The fresh block's two R1s (k13075, k13099) came from this screen: the Gauss-Newton step from the union of two singles' optima was 100-200 × above the gold pair's best fit, so the gold pair was screened out and never fitted. Now each pair also gets a **scan**: its χ² evaluated at the better single's optimum, with the other fault's first natural parameter on the singles' own 7-point grid (one evaluation for a sensor fault or a fault without a parameter). Every scan point is a world of the pair, so the scan is an upper bound on the pair's best fit, and where the grid's no-fault point reproduces the better single it is at most that single's χ². The **screen value** is min(Gauss-Newton prediction, scan). Steps 2 and 3 above use it: the threshold, the top K, the `screened` list. Build 3's top K by prediction stays as a route of its own (added at review), so every pair build 3 fitted is still fitted. A chosen pair's fit starts from the point that gave its value. On a station with speed-up A on, a pair's scan points go through one stacked station solve. Records: `screened` (both numbers) and `pair_screen` (every pair, §10.6).

### 9.5 Class-best table and boundary refits

**Class-best table.** For every answer class seen, the minimum χ² over the fitted worlds in it.

**Boundary refits.** For the best hypothesis, and for each hypothesis whose class lies within the ln 10 margin + S, a refit is run with each fault's magnitude constrained:
- to [m_min, max]: the labeller reading, and the fault-present class;
- to [0, m_min): the sub-threshold world, whose class drops that fault.

This gives each class's best χ² under both readings.

*Build 4 (F2, §17h):* each single that passed the fit check but lay outside stage B's screen also gets its boundary refit, whatever its distance from the best. A refit made only for that reason says so in its note.

### 9.5a Threshold twins (added after the review of build 1)

**The defect.** A boundary refit clamped at a fault's minimum magnitude, say trim = 4.000 %, can be the best world. By continuity, the same world with trim = 3.9999 % fits equally well, and that world belongs to the other class: trim is below its minimum, so it does not count. Build 1 never evaluated it. Boundary refits were run only from free fits, and the free fits often stopped on their Jacobian budget well above the clamped one. So the class next door was reported tens of χ² away when it was tied (review: k10022 M1 at 2 Hz, no_fault reported 8.55 behind, actually at Δχ² ≤ 0; dev ops-f3-002, §17a).

**The fix** (`fit/classes.threshold_twins`, called in the full-resolution pass for both settings):
- For every world that reached the pass, each fault is examined whose |magnitude| is within 10 % of its minimum, or which is the world's own boundary constraint.
- The same world is evaluated once with that fault moved just across the minimum: to m_min − ε on the sub side (bounds from §9.5's sub-threshold box), or to m_min on the present side. Every other nonlinear parameter is unchanged. The linear parameters (bias segments, sensor-fault coefficients) are re-projected.
- The result is added to the class table as a world of the other class, with `stop = twin` and `converged = False`. Its χ² is an upper bound on that class's best, so a twin competitor makes `dchi2_kind` an upper bound.
- Cost: one simulation per twin, no refit (seconds per draw).

**Not done.** Boundary refits are still run only from free fits. Rerunning them from constrained worlds would add Jacobians on the draws that already approach the CPU cap, and the twins cover the case the review found: a tie at the minimum. A tie with a class whose world sits far from any minimum still needs a refit, and that is what the free fits' boundary refits provide.

**Report labels (2026-10-13).** AV-min's reports describe what its own fits show, with two labels:
- **sub-minimum excluded:** the winning world is not clamped at a minimum, and its sub-threshold refit (§9.5) and threshold twins (§9.5a) lie outside the R3 margin (the primary margin; the other margins reported);
- **twin tie:** a threshold twin, or a world with a fault clamped at its minimum, lies within that margin and grades differently (R3 from a twin or a clamp).

The words "interior", "threshold tie" and "near-threshold" are kept for the witness labeller's rule (`LABELLER.md`, sub-minimum faults). That rule asks a different question: whether a second answer survives moving every deciding minimum by one grader tolerance, at the true world. AV-min's twins look only within 10 % of a minimum. Results files written before 2026-10-13 keep their wording: read their "interior" or "interior witness" as "sub-minimum excluded", and their "boundary tie" as "twin tie".

### 9.6 Full-resolution pass and narrow refits

**Full-resolution pass.**
- **Re-evaluated** at stride 1 on every unmasked row, warm-started with at most 4 Jacobians:
  - the best world;
  - every class-best within Δχ² ≤ 4.605 + S of it;
  - the best world of the gold's class.
- **Fit-check statistic and every Δχ²** come from this pass only.

*Built:* the gold's class is not in the pass (the gold is read only at step 8, after it); the pass takes the best world and every class-best of both readings within ln 10 + S. Fixed-control trains are refitted at stride 1 (4 Jacobians); for valve-flow trains and stations the search already runs at full resolution, and an unconverged world is continued (4 Jacobians). The χ² of the search (stride 6) is scaled by N_full/N_search wherever it is compared with full-resolution values (screens, S).

**Narrow refits.** The same worlds are refitted inside the narrow boxes, projected from the wide optimum. These give the narrow reading.

*Build 4 (F3, §17h): two starts, rounds, and a narrow reading that is not always graded.* The fresh block showed narrow refits that stopped far above narrow worlds that exist (k13104: 28,887 against 10,011.5). Each world still gets build 3's refit first (from the wide world clipped into the narrow box, 4 Jacobians). The narrow box lies inside the wide box, so the refit is compared with its wide world:
- A refit that ends more than ln 10 above its wide world, of a world that could change a narrow reading (through its own candidates or its threshold twins, §9.5a), also starts from the narrow box's documented centre (with the wide world's fault parameters). The lower of the two goes on in rounds of 4 Jacobians, at most 4 rounds in all. The lowest χ² is kept.
- A narrow world that did not converge and still lies more than ln 10 above its wide world is *unresolved*.
- A narrow reading is not graded, and is flagged instead, when an unresolved world could change it (a threshold twin carries the gap of the world it was made from). This is the same test F3 uses to decide where to act.
- The primary (wide) reading and the decision do not change.

**Expected Δχ² at the best fit** (reported, agent-legal; *not built in build 1*). For each competitor class within the ln 10 margin, the competitor is fitted to the best world's noise-free prediction. Its χ² there is 2·KL(ŵ‖w′), the agent-view analogue of the labeller's KL(w*‖w′). Observed Δχ² has SD of about 2√Δχ²_expected, so the decision is noisy near the margin. H3 chooses which Δχ² is primary; this build uses the observed one.

### 9.7 Magnitude intervals (build 5, part b; `fit/interval.py`)

**What it answers.** Can the agent's view pin down each magnitude of the answer? The original gate asks this of its oracle, and drops a task whose magnitude it cannot pin down (its screen's W rule). AV-min now asks it from its own model. The answer feeds the rule R2m (§10.3).

**When.** At step 7, after the full-resolution pass and before the gold is read. Nothing it fits becomes a world of the search: its refits are not in `hypotheses`, the class tables or the readings.

**Which magnitudes.** The best world of each wide reading (ticket and labeller; a world both share is profiled once), and every magnitude its answer names, except reverse rotation (no magnitude). With `decide --magnitude-interval both`, also the narrow readings' best worlds; those are reported only, as every narrow reading is.

**The interval, as the gate defines it.** Read from the gate's own code (worldparts-opsbench `validation/engine.py`: `profile_magnitude`, `profile_exact`; `validate.py`: the screen; `spec.py`: `PROFILE_95`, `DET_W`; `keys.py`: W):
- the magnitude is pinned at each trial value and every other parameter is refitted (an exact profile, not a linear one);
- the interval holds the values whose refitted χ² lies within 3.841 of the best (the χ²(1) 95 % quantile), with no reduced-χ² scaling;
- the magnitude stays inside its bounds [m_min, m_max];
- W = (interval width) / (U − L), where [L, U] is the plausible range. The gate rejects the task when W > DET_W = 0.2.

AV-min uses the same level, scaling, bounds, W and threshold. Where it cannot copy the gate, this is what I chose:
- **Data.** The observed record: AV-min has no noise-free data. So the reference is the lowest χ² seen, the best world's or a lower profile point's.
- **Model.** AV-min's own: its nuisance boxes, its σ estimated from the data, its projected biases.
- **Parameter.** The fault's natural parameter is pinned (for a sensor fault its projected coefficient, for the UV lamp the UV block's lamp factor). Each point's magnitude is read in ticket units in its own refitted world.
  - For trim, running slow, throttle, strainer, air, pipe scaling, a held low level and the sensor faults, the ticket magnitude depends on that parameter alone, so this is the profile of the ticket magnitude itself.
  - For worn pump, leak, check valve and clogged filter it also depends on the refitted nuisances. The result is then the magnitude's range along the natural parameter's profile.
- **The answer's class.** The world's other faults stay on their side of their minimum (counted: [m_min, max]; not counted: [0, m_min)), as the gate's bounds keep every magnitude in [m_min, m_max].
- **A low level read from the logged source level** is not fitted (§8). Its interval lies inside its input-bias box, so W is at most that box's width over the plausible range (0 to 3 m): a bound, far below 0.2.
- **The UV lamp** is profiled inside the UV block (§9.1); its refits cost a fraction of a second.

**The refits.** A refit that stops short overstates χ², so it makes the interval look narrower than it is. On k13112 a refit at trim 8.27 was 14.9 above the best world after one round of 4 Jacobians; run to convergence, it ended 0.13 below it (and one at the gold's 9.515 ended 0.41 below). So each refit:
- runs in rounds of 4 Jacobians, each from the last round's point and Jacobian;
- stops when it lies inside the level (its χ² is an upper bound, so it lies inside against the reference reached; whether it lies inside against the true minimum depends on the reference, below), converges, stalls (a round lowers its lowest χ² by less than 0.02), or is far (it lies more than 100 levels above the level, and its last round's decrease, kept up for twice the rounds left, cannot bring it there; speed-up B extrapolates the same way). The floor of 100 levels matters: LM progress along a flat profile is bursty, and on k13104 the rate alone stopped a point that would have come inside in its next round (§17i);
- has at most 6 rounds, and a magnitude at most 30 in all;
- starts from the outermost point inside on its side, with the other parameters moved along the line through the two outermost points inside. This is a continuation along the profile: on k13112 most refits then needed one round.

A refit's point is its lowest round. It is resolved only when a round converged within 0.02 (the LM's own tolerance) of that lowest round. A later round can converge higher than an earlier one, because the ISO 9906 2B projection can raise a round's χ² (k13104's refit at trim 7.64 went from 10,077.3 to 10,182.6); such a convergence says nothing of the lowest round. Only a resolved refit can show that a point lies outside. A refit that stalled, was far or used all its rounds may still lie inside.

**The reference** (added at the review of build 5). Every χ² the search sees is an upper bound. A refit that stops short overstates χ², and so may the reference, the lowest χ² seen. If the true minimum lies lower, points read as inside may lie outside. So the points inside give a lower bound on W (W_inner) only against a **certified** reference: a converged fit of the world with the fault free, as the gate's reference is its best fit. Two points can be that:
- the best world itself, when it converged and stays the lowest point;
- a **reference fit**: the world refitted with the fault free inside its present side, starting from the lowest point seen. It runs in rounds of 4 Jacobians until it converges, stalls or has had 6 rounds, with the same bounds on the other faults, the same 2B projection and the same round count as every refit.

Before the search stops on W_inner > 0.2, or ends while W_outer does not settle the rule, an uncertified reference gets a reference fit. This happens once for each reference point, never from a reference fit's own point, and at most twice per magnitude. When two points share the lowest χ², the certified one is the reference (a reference fit that converged where it began). Points outside need none of this: when the reference falls, a converged point outside stays outside.

A converged fit is a local optimum: at a fresh Jacobian, the LM predicts less than 0.02 more decrease. A lower minimum elsewhere along a flat profile is not ruled out.

**The search on each side** (`profile_1d`).
- A first step of 0.05 × the box.
- Outwards until a point lies outside: the secant in √Δχ² (advancing 1.1 to 2 times the distance from the reference, else doubling it), never more than 0.1 × the box past the outermost point inside.
- Then regula falsi in √Δχ², with bisection when the point would hug the inside end below a wall, or when one end was kept twice in a row.
- A side ends at a point within 2 % of √3.841, in a bracket narrower than 0.01 × the box, or at the box's edge. At most 6 refits a side.

The square root of a profile is close to linear in the value, which is the gate's own reason to search in √Δχ². AV-min's trim profiles have another shape: flat while the as-built pump absorbs the trim inside ISO 9906 2B, then a wall. The safeguards are for that shape.

**When the search stops.** As soon as W's bounds settle the rule, after at least one refit a side:
- **not determinable** when the points inside already span more than 0.2 of the plausible range (W_inner > 0.2), against a certified reference;
- **determinable** when both sides are bracketed within 0.2 by points outside whose refits converged (W_outer ≤ 0.2, certified).

Otherwise both ends are searched until they end or the refits run out. Then the estimate W, from both ends, decides, and the interval is flagged as undecided. The search also stops when W_inner > 0.2 against a reference that its reference fit could not certify (the fit stalled, or ended without converging). Searching on could not settle the rule, because W_outer ≥ W_inner; the interval is undecided and its estimate decides.

`decide --interval-early-stop off` turns the early stop off: both ends are searched within the caps. An early stop leaves a not-determinable W just above 0.2, so a calibration of DET_W needs the stop off.

**Kinds** (`kind` in each magnitude's record):
- `exact`: both ends solved, the outer bound certified and the reference certified;
- `bounded`: W's bounds settle the rule (an end may be open);
- `undecided`: the estimate decides (flagged), because W's bounds do not settle the rule or the reference is not certified;
- `bound`: a low level read from the logged source level;
- `error`: no interval, including when the decide's CPU budget runs out inside the profile (`budget: true`). The magnitude is graded as in build 4 (flagged), not given R4.

---

## 10. Decision procedure

### 10.1 Steps

0. **Scope.** OUT_OF_SCOPE when:
   - the ticket has keys other than `diagnosis`;
   - the archetype is filtration;
   - `--scope` is not G-ind;
   - the gold label is `ambiguous`.

   An F4 ticket is OUT_OF_SCOPE in build 1 (§12).
1. **Parse** (§3). A NotRepresentable error gives REJECT, reason R0.
2. **Build the model** (§4) and the operating log, masks and σ (§5-6).
3. **Enumerate hypotheses** (§8), detect parsimony, and drop null-effect hypotheses.
4. **Fit** none and the singles (§9.3), in the wide setting.
5. **Pair stage** (§9.4) per the parsimony rule.
6. **Build the class-best table**, with boundary refits (§9.5).
7. **Full-resolution pass and narrow refits** (§9.6), then, since build 5, the **magnitude intervals** of the readings' best worlds (§9.7). *Owner decision (B) of 2026-10-17 (§17k, "Continued fits"): with the documented setting primary, the full pass first continues every world that stopped on its Jacobian budget.*
8. **Read the gold** (first and only access) and grade (§10.2).
9. **Apply the rules** (§10.3) for each setting and margin. The primary is wide, KL ≤ ln 3. *H3b (§17k): the primary is documented, with OD2's per-claim margin on the expected Δχ² (computed at step 7, before the gold), the band check of an R2 or R3 rejection after the gold, and the censor mark of an ACCEPT.*
10. **Leak check** (§11), a diagnostic only.
11. **Write** decision.json and decision.md.

A test checks that steps 1-7 are the same under any gold (§13). *H3b (§17k):* the band check of a rejection comes after step 8 and reads the gold, a stated departure from P10.

### 10.2 Grading as the task states it

The task states the answer format and what each verdict means; it states no magnitude tolerance. The hidden grader code is not used. The rules:
- **Verdict.**
  - `no_fault` grades correct only against a no_fault gold.
  - `identified` grades correct only against an identified gold with the same set of names.
- **Magnitude.** The gold AV-min is handed carries `tol` per magnitude, as the admission gate has it. AV-min uses it as the one declared grading assumption:
  - a fitted magnitude grades correct when |m̂ − v| ≤ tol;
  - two worlds' answers are **disjoint** when their names differ, or when their magnitudes for a gold fault differ by more than 2·tol. Disjoint means no single answer passes in both, the witness criterion A(w′) ∩ A(w*) = ∅.
  - *Where the tol comes from (build 5, §14, §17i).* A dev bundle's gold is its truth file's key, so its tol is the gate's. A census draw has no truth file. Its gold used to carry the gate's A5.1 floor only (`tol_source: harness_tol_floor`), a lower bound on the gate's tol, so its R2b was provisional. Since build 5 the harness hands AV-min the gate's own tol whenever the original gate has been run on the same draw (`tol_source: gate`, with the gate run named in the gold). AV-min itself does not change: it grades against whatever tol the gold carries.
  - *Build 5, part b:* a magnitude that cannot be pinned down from the agent's view (§9.7: W > 0.2) is not graded against the tol. The rule R2m says so (§10.3).
- **Reading "names only"** (no magnitude rule): reported.

### 10.3 Rules

ACCEPT when none of R0-R4 fires. Otherwise REJECT, with every reason that fired.

| Rule | Fires when |
|---|---|
| **R0 not representable** | A parser or the event vocabulary failed closed, or a documented check failed (the Kv table against the analytic law, instruments against historian tags). |
| **R1 no fit** | The best fitting allowed world has χ²_ν > T_fit. χ²_ν = χ²/(N − p), on full-resolution unmasked rows; p counts nonlinear and projected parameters. The onset rescue (§7) counts only if it passes. |
| **R2 wrong answer** | The best world's class does not grade correct against the gold. **R2a:** verdict or names differ. **R2m** (build 5): names match, but a graded magnitude is not determinable from the agent's view: its 95 % profile interval spans more than 0.2 of the plausible range (W > DET_W, §9.7). Checked before R2b. **R2b:** names match but some \|m̂ − v\| > tol for a magnitude that is determinable (or has no interval), the gold's tol (§10.2: on a census draw the gate's own tol when a gate run of the draw gives one, else the floor, and then the R2b is provisional). *Owner decision of 2026-10-17 (§17k, "The world R2 grades"): on the H3b primary reading the magnitudes are graded at the lowest world of the best world's class that the decide found, which can be a point of the best world's own magnitude profile.* |
| **R3 equivalent competitor** | Some class c ≠ class(best) has χ²_c − χ²_best ≤ Δ_margin. A magnitude version, **R3m**, fires when the best class's profile interval at the margin contains a magnitude more than 2·tol from v for some gold fault. R3m is reported; whether it is a reject reason is an H3 item. Build 1 decides on R3 alone. |
| **R4 incomplete** | The CPU budget (2,700 s) ran out before the full-resolution pass and narrow refits ended (step 7). Reported separately, never as ACCEPT. Since build 5, a budget that runs out later, inside the magnitude intervals, gives no R4. The magnitude being profiled, and every later one whose profile needs a refit (not the UV lamp's or a logged low level's), has no interval; each is graded against the tol as in build 4 and flagged (review of build 5). *Since owner decision (B) (2026-10-17, §17k): the continued fits' CPU (at most 1,200 CPU-s plus one round) is outside the 2,700 s. It is added to the budget after their stage, and the stage itself never gives R4.* |

**Margins**, as the labeller's KL margins in data units (Δχ² = 2·KL):
- power ≤ 0.10: Δχ² ≤ 0.1319884;
- **KL ≤ ln 3 (primary): Δχ² ≤ 2.1972246;**
- *H3b (§17k, OD2 (c)): per claim, on the expected Δχ². R3 needs power 0.10; an ACCEPT needs no class within ln 3; between, MARGIN_DEPENDENT. A wide-primary run (`--setting both`) keeps the ln 3 rule above.*
- KL ≤ ln 10: Δχ² ≤ 4.6051702.

**One combination decides; the rest are reported.**
- The decision: wide setting, ln 3 margin, observed Δχ², the ticket reading of sub-threshold faults, absolute parsimony, and the provisional T_fit.
- Reported alongside: all three margins × both settings × both sub-threshold readings, quasi-likelihood Δχ², expected Δχ², stated-accuracy σ, and T_fit ∈ {1.25, 1.5, 2, 3, ∞}.

**Unlogged-input reading** (study plan §7, reported). REJECT whenever an input had to be profiled with no documented range of its own: frozen-SC gaps or the wide DOL Δf.

*Review fixes:* each reading records `dchi2_kind` (§9.3), and the threshold twins (§9.5a) enter the class tables. `decision.json: pair_coverage` states that each fault name enters the pair stage with its best single variant only (§8).

*Build 4 (F4, §17h):* an R2b reason also says whether the best world's fit converged: `best_stop`, `best_converged` and `magnitude_kind` (`exact` for a converged best; `indeterminate (best stop: …)` otherwise, when its magnitudes are where the fit stopped). Every reading carries `magnitude_kind`, and a flag repeats a non-exact R2b. No decision changes.

*Build 4 (F3, §9.6, §17h):* a narrow reading is graded only when no unresolved narrow world could change it; otherwise its grade is `correct: null`, it is marked `graded: false`, and a flag says why. Its R1 and R3 are still computed and reported.

*Build 5, part a (§14, §17i):* the rules do not change. What changes is the tol a census draw's R2b is judged against: the gate's own tol when the harness finds a finished gate run of the same draw, else the floor as before. Because the gold is read only at step 8, a saved decision can be regraded against another tol without rerunning AV-min (`research/avmin_regrade.py`, §14), and the regrade gives exactly what decide would give. Part (b) follows.

*Build 5, part b (§9.7, §17i): R2m, a magnitude not determinable from the agent's view.*
- It fires when the best world's names match the gold's and a graded magnitude has W > 0.2. It fires whether or not that magnitude lands within the tol: the gate drops such a task whatever the answer.
- It is checked before R2b. R2b then judges only the magnitudes that are determinable. A pair with one magnitude not determinable and the other off tol gets both R2m and R2b.
- It is not checked when the names differ (R2a): no magnitude is graded then.
- The R2m reason carries the intervals (`intervals`: fault, lo, hi, W, kind, plausible range) and F4's fields (`best_stop`, `best_converged`, `magnitude_kind`).
- A magnitude with no interval (`error`, including a profile stopped by the CPU budget) is graded against the tol as in build 4, and flagged. A reading without intervals (the narrow ones, unless `--magnitude-interval both`) is graded as in build 4.
- An `undecided` interval is decided by its estimate W, and flagged (§9.7). Since the review of build 5 that includes W_inner > 0.2 against a reference that is not certified.
- **Switches:**
  - `decide --magnitude-interval on|off|both` (default on: the wide readings; both: the narrow readings too, reported only). Off, the record is build 4's apart from the field `magnitude_interval` (`{"on": false, "settings": []}`).
  - `decide --interval-early-stop on|off` (default on; added at the review). Off, each profile searches both ends instead of stopping once W's bounds settle the rule, so W is an estimate, for a calibration of DET_W. Recorded as `magnitude_interval.early_stop` when the rule is on.

*Built readings:* {wide, narrow} × {ticket, labeller} class tables, each with its best world, grade, nearest other class and Δχ², R1 at every T_fit in {1.25, 1.5, 2, 3, ∞}, R3 at the three margins on the observed and on the quasi-likelihood Δχ². *Not built:* the expected Δχ² at the best fit, the stated-accuracy-σ and deadband-σ readings (§6 a, b), and R3m. The gold's class enters a reading only if one of its worlds reached the full-resolution pass.

### 10.4 Provisional thresholds for development runs

These were fixed in this document before any AV-min run. They are not tuned:
- T_fit = 1.5;
- L_meas = 10 rows;
- L_cmd = 60 rows;
- event mask ±2 rows;
- outlier 8σ;
- S = 25 + 0.1·χ²_best,single;
- K = 6;
- the null-effect margin 0.132;
- budget 2,700 CPU-s.

### 10.5 What each rule is for

| Rule | Typical draw |
|---|---|
| R1 | M1b beyond 2B; M8; D1 if the pair search fails |
| R2 | D1 (the pair wins); M1 at 2-3 Hz (trim, or gold + trim, wins) |
| R3 | M2 (throttled vs pipe_scaling); near-equivalent witnesses |

### 10.6 decision.json

- **Header:** `schema`, `agentview_hash` (sha256 of the package source and families.json), `bundle_sha256` (per file read), `scope`.
- **Outcome:** `decision`, `reasons[]`. Since build 4 an R2b reason also carries `best_stop`, `best_converged` and `magnitude_kind` (F4, §17h); since build 5 an R2m reason carries `intervals` (per magnitude not determinable: fault, lo, hi, W, kind, plausible range) and the same three F4 fields; other reasons keep `rule` and `detail` only.
- **Gold:** `gold`, the gold as AV-min read it at step 8, copied unchanged. Since build 5 (§14, §17i) the gold the harness hands AV-min for a census draw carries `tol_source`: `gate` (each graded magnitude's tol is the original gate's own tol, max(3 SD, floor)) or `harness_tol_floor` (the A5.1 floor; an R2b is provisional). For a gate tol, `source` says so without naming the run. AV-min reads neither field. *Review of build 5:* the gate run's record (`gate`: the run's name and folder, its stage, how it was chosen, the gate's code, its verdict with the screen's rejection text, its realisations, tol and floor, and a `note` when the gate gave no tol) is no longer in the gold AV-min is handed. It holds the gate's own answer to R2m's question and names the draw. The harness keeps it in each `results.jsonl` row and in `run_provenance.json` (§14). A gold without a gate tol is handed as build 4 handed it.
- **Ticket and hypotheses:**
  - `parsimony` (present or absent, and the reading);
  - `hypotheses`: fitted, screened and null-dropped, each with χ², converged flag, nfev and CPU-s, the parameters at a bound (`at_bound`) and, since build 2, the faults whose converted magnitude lies outside the ticket's range (`out_of_range`); since build 3, a single's stage-A record carries `short_round` (its decision after the short round, §17g);
  - `short_round` (build 3, speed-up B on): the short round's best, S and screen, the rule's text, every decision, and which singles went on (`continued`), stopped (`stopped`) or finished inside it, and whether the stopped ones were resumed for the pair stage (`resumed`);
  - `pair_rule` (build 2): whether pairs were fitted, the worlds that passed the fit check (`passed`) and what the rule counts (`count`);
  - `screened`: each pair the screen did not choose, with its Gauss-Newton prediction (`pred_chi2`); since build 4 also its scan (`scan_chi2`) and the screen value used (`screen_chi2`);
  - `pair_screen` (build 4, F1, when the pair stage ran): the rule's text, the best of none and the singles, S, the threshold, K, the scan's grid points (`scan_points`), whether every pair was fitted (`all_pairs`: `decide --pairs all`), and for every pair in rank order (`pairs`) its Gauss-Newton prediction, its scan (the single it was scanned at, the parameter and the value that gave the minimum, the number of points), the screen value, the better single's χ², which point the fit starts from, why it was chosen (`threshold`, `top_k`, `top_k_gauss_newton` for build 3's top K by prediction, `best_singles`, `all_pairs`) and whether it was fitted; `not_evaluated`, the pairs that could be evaluated neither at the union point nor at any scan point (they appear nowhere else: not in `pairs`, not in `screened`); the counts `chosen` (pairs to fit) and `screened`; also the scan evaluations and the screen's CPU-s. It is meant for the H3 screen-miss audit against `--pairs all`;
  - `passing_singles` (build 4, F2, whenever stage B ran): the rule's text, T_fit, the best, S and stage B's screen; every single that passes the fit check, with its total χ², χ²_ν, stop and whether it lies inside the screen; for each one outside (`refined`) its stage-A record, every refinement round (χ², total χ², stop, Jacobians, simulations, CPU-s, magnitudes), which record was kept, how the rounds ended and whether they stalled, its own second start (`by: F2`) and its CPU-s; and `boundary_refits`, the refits made only for F2. With no passing single outside the screen, `refined` is empty;
  - `narrow_refits` (build 4, F3, whenever the narrow setting ran): the rule's text, the Jacobians per round, the most rounds, the "far" margin (ln 10), how many worlds F3 acted on and how many stayed unresolved, the CPU-s; and for every world of the full pass: its wide χ² and stop, build 3's narrow refit (χ², stop, converged, Jacobians, simulations, CPU-s, magnitudes), whether F3 acted and why or why not, the centre start, which start went on, every round, which fit was kept, how the last fit ended, whether the rounds stalled, the kept world's χ², stop and gap to its wide world (`gap`, and `gap_total` in candidate units), and whether it is `unresolved`; for a far world, whether it could change a narrow reading through its own candidates or through a threshold twin (`matters_by`: `world`, `threshold twin` or null), and, when its own candidates could not, the twins evaluated for that test (`twin_check`: each twin's id and χ², evaluated off the record);
  - `class_table`: per class the best hypothesis, χ²_full, Δχ², magnitudes in ticket units, nuisance values with at-bound flags, membership checks (2B, monotone, boxes), and narrow χ²;
  - `best`.
- **Fit check:** `fit_check` (χ²_ν pooled, per tag and per block; N; p).
- **Noise and masks:**
  - `sigma` (per tag: estimate, σ/stated accuracy, floor used);
  - `masks` (counts per rule and tag; frozen runs on drivers and commands; since build 2 `frozen_cmd_step_rows`, the rows of rule 5c).
- **Readings:** `readings` (every combination in §10.3). Since build 4 every reading carries `magnitude_kind` (F4). Each narrow reading also carries `refit` (its best world against its wide world: χ², gap, stop, whether F3 acted, which fit was kept, whether it is unresolved), `unresolved` (the candidates of unresolved narrow worlds that could change it, with their gaps and stops) and `graded`; a reading with `graded: false` has `grade.correct: null` (F3).
  - *Build 5 (b):* each profiled reading carries `magnitude_intervals`: the best world's id (`world`) and, per magnitude its answer names, `fault`, `value`, `lo`, `hi` (ticket units), `W`, `W_inner`, `W_outer`, `outer_certified`, `ref_certified` (the reference is a converged fit with the fault free) and `ref_at` (which point is the reference: `best`, `best refit`, `reference fit`, `lo` or `hi`), `determinable`, `kind`, `plausible`, `box` (ticket units) and `natural` (the ends in the natural parameter), `ref_chi2`, `best_chi2`, `best_stop`, `lowered` (how far the profile found a χ² below the best world's), `ends` (how each end ended), `evals` (refits per side, and `best` and `ref` for the best world's refit and the reference fits), `rounds`, `refits_converged`, `nsim`, and `error` (with `budget: true` when the CPU budget ran out) or `note` when there is one. Its `grade` then also carries `not_determinable` (names), `undetermined` (R2m's texts) and `off_tol` (R2b's texts). Since the review the readings carry no CPU time, so a reading repeats bit-identically between runs; the CPU is in `magnitude_interval`.
  - *Owner decision (B) of 2026-10-17 (§17k, "Continued fits"):* `continued_fits`, with the documented setting primary: the rule's text and constants, and per world that stopped on its budget its source fit (`source_chi2`, `source_stop`, `source_njac`, `source_projected`), every round (χ², stop, converged, Jacobians, simulations, where it started, the pumps a 2B projection moved, stalled, its `answer`), `crossed` (round, answer, χ², how far below the world kept), the world kept (`chi2`, `gap`, `converged`, `stop`, `kept`), why it ended (`ended`: converged; converged, not kept; another stop; stalled; crossed; rounds; allowance) and its CPU; then `allowance_ran_out`, `not_reached`, `skipped` and the stage's `cpu_s`. Each round is also a fit in `hypotheses`.
  - *Owner decision of 2026-10-17, (a) (§17k, "The world R2 grades"):* on an H3b record, each reading of the primary setting (ticket and labeller) carries `graded_world`, the world its R2 graded. Its `grade` is that world's grade. Where that world lies below the best world, `best_world_grade` keeps the best world's own grade (the earlier rule's). An R2b reason on such a reading carries `graded_world_id`, `graded_below`, `graded_converged`, `graded_stop` and `graded_magnitude_kind`. These describe the world graded; F4's `best_stop`, `best_converged` and `magnitude_kind` still describe the best world.
- **Flags:** `flags` (reported, never decisive): a non-exact Δχ² kind; an ACCEPT whose nearest other class is within ln 10 and not exact; since build 4 an R2b whose best world did not converge (F4), and each narrow reading that is not graded (F3); since build 5, for the primary reading, a magnitude without an interval, an undecided interval (with why: an outer bound not certified, a reference not certified), and a profile that found a χ² more than 0.02 below the best world's.
- **Diagnostics:** `leakcheck`.
- **Bookkeeping:**
  - `assumptions[]` (every labelled convention used);
  - `cost` (CPU-s per stage and per hypothesis, number of simulations, peak RSS; since build 2 `simulations_solved` and `simulations_reused`; since build 3 `batch_calls` and `simulations_batched`, §17f; since build 4 `batch_calls` also counts the pair screen's stacked scans);
  - `speedups` (build 3): which speed-ups the run had on, e.g. `{"batch_jacobian": true, "short_singles": true}` (§17e). The harness copies it into `run_provenance.json` and each `results.jsonl` row;
  - `magnitude_interval` (build 5, b): `on` and `settings` (the switch, also on records that stop before step 7), and when on `early_stop` (the second switch); when the stage ran, also the rule's text (`rule`), its constants (`det_w`, `level`, `side_evals`, `uv_side_evals`, `refit_jac`, `root_tol`, `ref_fits`), `readings` (as each reading carries it), `worlds` (per world and setting: the readings it serves, and each magnitude's full record with its CPU-s and its `points`: the value, χ², Δχ², whether inside, the magnitude, the refit's stop, how it ended (`ended`: inside, converged, stalled, far or round cap), `resolved`, its rounds and their χ², Jacobians, simulations and CPU-s; a reference fit's point has `at: reference fit` and `free: true`), `cpu_s` and `nsim`. The stage always ends: a CPU budget that runs out inside a profile leaves that magnitude without an interval. The stage's CPU is also `cost.stage_cpu_s.magnitude_interval`;
  - `gold_read_at` (step index, for the test).

---

## 11. Leak check (`model/leakcheck.py`, the only importer of `parse/inp.py`)

This is a diagnostic only: it never changes ACCEPT or REJECT, because validity is judged on V_int. It parses plant.inp and compares it with the documents:
- reservoir heads against the documented reference levels;
- V1 against Kv at the documented reference position;
- FV against the clean drop plus branch K, to 3 significant figures, with the printed digits counted (the 12-significant-figure precision leak);
- pipe lengths, DN, roughness and K against the tables;
- pump curve and SPEED against the catalogue;
- junction elevations.

Each mismatch becomes a flag, such as `inp_levels_not_reference` (the dev trains and D1: SRC 4.302 and CW 10.096, the true t0 levels), `inp_precision`, or `inp_v1_not_reference` (M3). The flags go into `decision.json.leakcheck`. Classing a draw as "rescued by a leak" is the labeller's job.

*Built (reduced):* reservoir heads against the reference levels, V1's TCV setting converted to a travel through the documented Kv law against the reference position, more than 9 significant figures on a valve row (`inp_precision`), and pipe lengths against the table. FV, pump curve, SPEED and junction elevations are not compared in build 1.

---

## 12. F4 region check: deferred from build 1

It is out of scope for this build, and F4 tickets return OUT_OF_SCOPE. The intended design, so that it can be added without rework:
- parse the F4 ticket's documented nuisance box (the t factors, the roughness box, the uniform-within-accuracy error statement);
- fit the record;
- take the region of the unknowns that the context record supports at the ln 3 margin, profiled;
- scan each key's value over that region (1-D per unknown and a 2-D box, grid sizes from H3);
- reject when a key flips, or crosses its gray band, inside the region.

This is the agent-visible version of the gap-15 scan. It needs its own grading parser (`estimate_or_undetermined`, set, choice, boolean).

---

## 13. Isolation and lint tests (must pass; `tests/test_avmin_isolation.py`, `test_avmin_lint.py`)

1. **Static import lint.** An AST walk over `agentview/**`. Allowed: stdlib, numpy, scipy, pandas, wntr, `agentview.*`, and `opsim` modules and names on the allow-list (§1). `parse/inp.py` may be imported only by `model/leakcheck.py`. Any `importlib`/`__import__` call fails the lint.
   - *Build 3:* the stacked station solve of speed-up A lives in `agentview/model/stationbatch.py`, so this lint and the identifier lint scan it like every AV-min file. That one file may take a stated list of opsim internals on top of the allow-list (`OPSIM_ALLOW_FILE`, §2). A test checks that the list is exactly what the file uses and that no other file has such a list.
2. **Runtime import check.** `decide` runs on dev ops-f3-002 r1 in a fresh subprocess, which then dumps `sys.modules`. Assert:
   - no name equals or starts with `generators`, `validation` or `research`;
   - every `opsim.*` module loaded is on the allow-list.
   - *Build 3:* the rule is build 2's: the loaded opsim modules must be among those that `import opsim` loads. A fast test checks the same by importing every agentview module (`test_avmin_loads_no_opsim_module_beyond_the_simulator_package`).

   Also assert that importing the allow-listed opsim modules alone pulls in none of those (true at 28b89e2).
3. **Identifier lint.** The agentview source must not contain `VOCABULARY`, `ASBUILT_PRIOR`, `ROUGH_PRIOR`, `U_MINOR`, `KINDS`, `stratum`, `task.pkl`, `truth`, `checkpoints`, or `task.json` (apart from the one line that skips it).
4. **Empty-folder isolation.**
   - **Setup:** copy r1 into a fresh, neutrally named folder under `D:/worldparts-data/avmin/tmp/` (named by a hash), with the gold file in a sibling folder. Run with cwd set to another empty folder.
   - **File audit:** an `sys.addaudithook` records every `open`. Assert every opened data file (not `.py`, `.pyc` or `.pyd` under the interpreter or the worktree source) is inside the bundle copy or is the gold file. Assert `task.json` is never opened, and `plant.inp` only by leakcheck.
   - **Same output:** the run gives identical decision.json, apart from cost fields, (a) with `task.json` deleted, (b) with `plant.inp` deleted (leakcheck reports "absent"), and (c) with plant.inp's numbers garbled.
5. **Gold-blind fits.** Run twice with two different golds. `hypotheses` and `class_table` must hash equal, and the gold must be read only at step 8. This is the test against P10. *Build 5:* the magnitude intervals are made at step 7, so `magnitude_interval` (without its CPU fields) must be equal too. *Review of build 5:* the readings' intervals carried a CPU time, so item 4's comparison of the readings could not pass. They no longer carry one, and the test was run (§17i). *Review of the H3b build (§17k):* `expected_dchi2` and `censor` (without their CPU fields) must be equal too. The band check of a rejection comes after the gold, a stated departure from P10, so it is not compared. These two assertions were added at the review and not run (the test runs four decides).
6. **No-truth starts.** The seeds are a function of the bundle bytes and hypothesis ids only. Two runs give bit-identical fits.

---

## 14. Harness (`research/avmin_harness.py`; MAY import generators and validation)

**`render`.** Takes task pickles (run 1's `D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k*/{clean,M1_d,M1b_d}.pkl`, or census k 13000-13999 draws: development k 13000-13499, the calibration's 13500-13999 only for the calibration, §17j) and writes `D:/worldparts-data/avmin/bundles/<run>/<id>/{r1/, gold.json, scope.json, provenance.json}`.
- **Rendering:** `generators.mutation.census_slot(("F3","G-ind"), k)` and `generators.bundle.write_bundle(task, slot, slot.set, r1, 1, options=ticket_options(task))`, at the worktree commit, so HEAD text (the parsimony sentence, FC-001) is present.
- **Never** the generators command line.
- **Pickle check:** the pickles come from f100427, the worktree is at 28b89e2. The harness checks that each pickle loads, and that a re-render of the clean twin is deterministic (twice, byte-equal). It records both commits.

**Gold.**
- **Dev bundles:** `worldparts-opsbench/truth/dev/<id>.truth.json` → `keys.diagnosis`, read by the harness only.
- **D1** (`opsbench-bundles/dev_superseded/fix-2a/ops-f3-002-a0`): {identified, [throttled_valve], 37.116 ± 5.0}. This is the same draw (ops-f3-002, attempt 0) as dev ops-f3-002's truth; asserted from that truth file and its meta (`attempt: 0`).
- **Pickled draws:** the gold rule's tolerance needs the Monte Carlo spread, which only the full gate has. So:
  - label = no_fault if `task.faults` is empty, else identified with the drawn names;
  - magnitudes from `task.faults[*].magnitude`;
  - tol = the vocabulary floor (`opsim.faults.VOCABULARY`, read in the harness only). This is a lower bound on the gate's tol, labelled `harness_tol_floor`, so R2b is stricter than the gate's grading would be. The names-only reading is unaffected.
  - *Since build 5:* the gate's own tol, when the original gate has been run on the same draw (below, "Build 5").
  - Mutants take their twin's gold (M1 and M1b do not change task.faults). Where run 1's `screens.jsonl` has the screen's label for that pickle, agreement is recorded.

**Scope.** From `task.json` (dev) or the slot (pickles): generator, stratum and archetype. The harness decides G-ind and passes `--scope`. It sends nothing on ambiguous, G-epa or filtration draws, and records them as out of scope.

**`run`.**
- **Copy:** r1 minus task.json into a neutral temp folder.
- **Invoke:** `python -P -m agentview decide` as a subprocess with cwd an empty folder, BLAS at 1 thread and idle priority, one at a time (at most 2 with `--workers 2`).
- **Record** to `D:/worldparts-data/avmin/runs/<name>/results.jsonl`: id, variant, dose, gold, decision, reasons, best class, χ²_ν, nearest different-class Δχ² per margin and setting, readings, cost and wall time.
- **Comparisons:**
  - the labeller's class, read as data from `D:/worldparts-data/labeller/runs/dev-20261008-review*/` when present (LABELLER-CHECKS: M1@2 and @3 on k10022 and k10042 are NI at every margin; clean k10022 is absorbed);
  - run 1's original-gate screen (`screens.jsonl`: clean, every M1b dose, M1 at 1 and 3 Hz) with its fit proxy;
  - run 1's trim KL (`metrics.jsonl`);
  - each draw's M1b thresholds (leaving the prior, failing 2B, from `mutations.jsonl`).

**`report`.** Writes `D:/worldparts-data/avmin/runs/<name>/summary.md`:
- the decision table;
- every rejection with its reason;
- the paired M1@δ vs M1b@δ decision agreement;
- costs.

**Writes only under `D:/worldparts-data/avmin/`.**

*Built:* `research/avmin_harness.py run --name <run> --items D1,dev,run1 [--k k10042] [--no-render] [--pairs-all] [--batch-jacobian on|off] [--short-singles on|off]`; `report --name <run>`. The two build-3 switches are passed to decide only when given (decide's default: both on); `research/avmin_calibrate.py` takes the same two options. Pickled draws are rendered with `census_slot(("F3","G-ind"), k)` and `write_bundle(task, slot, slot.set, r1, 1, options=ticket_options(task))` at this worktree's commit; each clean twin is rendered twice and compared byte for byte (`provenance.json: deterministic`). The gold's tol for pickled draws is ~~the vocabulary floor parsed from `opsim.faults.VOCABULARY`~~ *(review fix)* the gate's own A5.1 floor, `validation.validate._floor(task, name)` (`harness_tol_floor`). The string parse had read "0.5 x stated accuracy" as 0.5 bar for pressure_sensor_fault, about 100 times too loose. It also gave no tolerance for air_entrainment and took sensor magnitudes unsigned; signed values now come from `validation.validate._truth_magnitudes`. The floor is a lower bound on the gate's tol = max(3 SD, floor), whose Monte Carlo SD only the full gate computes. So R2b on a pickled draw is marked `provisional_R2b` and kept out of the false-rejection count. The subprocess is started with `IDLE_PRIORITY_CLASS` (and AV-min sets idle priority itself). The labeller comparison reads `records.jsonl` of `D:/worldparts-data/labeller/runs/dev-20261008-review*`; run 1's `screens.jsonl`, `mutations.jsonl` and `witness.jsonl` are attached to each run-1 item.

*Review fixes to the harness:*
- **Original gate.** It is now derived as PILOT-M1M1B §2 and §6.5 define it: the acceptance screen together with the fit-check proxy band [0.8, 1.25] (`original_gate`). The summary adds a column for it next to the labeller's class.
- **Neutral output folder.** AV-min writes to `tmp/<hash>/out`, beside the neutral bundle and gold folders. The record is copied to `runs/<run>/<item>` after the subprocess exits, so no path AV-min sees names the item, mutation, dose or k. A unit test checks the command line.
- **Code provenance.** Each record carries the git commit, whether `agentview/` was dirty, and agentview_hash, checked against decision.json (`run_provenance.json`, `results.jsonl: code`). *Build 3:* both also carry the speed-ups decision.json recorded (`speedups`; null for an older build), and the summary lists them. Speed-up A's code is under `agentview/`, so the hash and the dirty check cover it. The harness refuses to run with uncommitted agentview changes unless `--allow-dirty` is passed.
- **Development items.** Items on which a change was made or validated are marked (`development_item`, † in the summaries) and excluded from any false-rejection or calibration statistic: dev ops-f3-003, every k10042 variant, k10054, and, after this round, dev ops-f3-002 and every k10022 variant (§17a).
- **`report --merge a,b`** merges runs made by parallel harness processes.
- **Build 4 (F3): a narrow reading that is not graded.** Its `grade` has `correct` and `kind` null. The harness row (`results.jsonl: readings`) and the summary's narrow column now say `not graded` for it; before the review of build 4 they wrote `ok`, the same as a correct grade. Each reading row also carries `graded` (null for a wide reading) and F4's `magnitude_kind`. A scorer that reads `grade.correct` from decision.json must treat null as not graded, not as wrong.

*Build 5, part a: the gate's own tol* (`research/avmin_harness.py`: `with_gate_tol`, `apply_gate_tol`, `read_gate_run`, `gate_runs_for`, `gate_identity`, `bundle_sha_of`; §17i).
- **Where gate runs are.** The original gate is run on census draws by `D:/worldparts-data/avmin/gate/gate_run.py` (outside this repository). Each run writes `D:/worldparts-data/avmin/gate/<run>/` with `summary.json`, its rendered bundle (`bundle/r1`) and, last, `DONE.json`.
- **When it is used.** Just before AV-min runs on a census draw (harness `run`, and `avmin_calibrate`), for golds the harness made from a pickle (not truth-file golds). Only finished runs count: a run without `DONE.json`, such as one still in progress, is never read.
- **Which run.** The finished runs of the draw's k whose stage gives a tol: `full` before `tol` (the full gate's tol uses all its oracle realisations, at least 50, and it is the gate's own answer key; the tol stage stops at 50), and within a stage the latest first. The first run that is the same draw is used. The others are listed in the row's `gate_lookup`, those that failed the identity check with the reason.
- **Identity check** (`gate_identity`). All must hold:
  - the gate run's own identity checks passed (its pickle, bundle and gold against AV-min's census draw, `checks.json`);
  - every file of the bundle AV-min is given (r1 without task.json) has the same sha256 in the gate's rendered bundle;
  - the gold's label, fault names and magnitude values are the gate's;
  - when the harness knows the pickle's sha256, it equals the gate's.
- **What the gold gets.**
  - The gate's answer key has a tol for every graded magnitude, with the same value: each tol becomes the gate's, `tol_source` becomes `gate`, `source` names the run, and `gate` records it (§10.6). *Review of build 5:* this is the harness's gold (the row's `gold`). The gold AV-min is handed (`avmin_gold`) drops `gate`, and its `source` does not name the run. The row (`gate`, `gate_lookup`) and `run_provenance.json` (`tol_source`, `gate`, `gate_lookup`) keep the record. A gold without a gate tol is handed unchanged, as in build 4.
  - The gate gave no tol (it rejects the draw at its screen, as on k13112, or the tol stage had too few realisations): the floor stays (`tol_source: harness_tol_floor`), and `gate` records the run, its verdict and a note.
  - A full gate that computed its tol but then rejects the draw on another rule (for example an estimator rule) still gives its tol; `gate.admitted` is false. The gate's tol is the same whatever it then decides about the draw.
  - A no-fault gold only gains `gate` (the gate's verdict).
- **Options** (harness `run` and `avmin_calibrate`): `--gate-run <run>` (repeatable; a folder name under the gate folder, or a path) uses that run for its own draw. A named run that is not finished, or not the draw, stops the harness. `--no-gate-tol` turns the lookup off, so a census draw keeps the floor (named runs still apply).
- **Records.** Each `results.jsonl` row gains `tol_source`, `gate` and `gate_lookup` (mode `auto`, `explicit`, `off` or `n/a`; the run chosen, the runs considered, the runs skipped and why). `provisional_R2b` is true only for an R2b against the floor, as before. summary.md marks a gate tol in the gold column ("gate tol, <run>") and adds the gate's verdict to the reasons when the gate does not admit the draw. calibration.json's per-draw entries gain `tol_source`, `provisional_R2b`, `gate_run` and `gate_admitted`.
- **Cost.** One read of each finished run's summary.json, and the sha256 of the item's bundle and of the chosen run's bundle (about 1 MB each): well under a CPU-second per draw.

*Build 5, part a: the regrade tool* (`research/avmin_regrade.py`; §17i).
- **What it does.** It recomputes the grading of saved decision.json files under another gold tol, without running AV-min. This is sound because the gold is read only at step 8, after every fit (§13, test 5). So the readings' best worlds do not depend on the gold.
- **How.** For each reading it calls AV-min's own `grade` on the reading's best world, unless the reading is not graded (F3). It then rebuilds what `rules()` writes from that point: the reasons, the decision, the flags and the unlogged-input reading. R1 and R3 do not read the gold, so they are kept as recorded; R2 is regraded, with F4's fields.
- **Reproduction check.** Each draw is first regraded under the record's own gold. The line says whether that reproduces the record exactly (`reproduces`; `reproduce_diff` lists what differs). A regrade whose record is not reproduced says not to trust it.
- **The new tol, in this order:**
  1. `--tol K:FAULT=TOL` (`explicit`);
  2. a gate run named with `--gate-run`, or found by the harness's lookup (as above, checked against decision.json's `bundle_sha256` and gold; `--no-gate-lookup` turns the lookup off) (`gate`);
  3. else the record's own gold (`record`).
- **Output.** One JSON line per draw, printed and written to `D:/worldparts-data/avmin/regrade/<name>/regrade.jsonl`, with a `summary.md`. Each line gives the record's decision and tol, whether it is reproduced, the tol used and its source (with the gate run), each graded magnitude's miss against both tols, the regraded decision, reasons, flags and readings, and the change.
- **Usage:** `$PY -P research/avmin_regrade.py --name <name> --runs "D:/worldparts-data/avmin/runs/b4-fresh2-20261010-k*" [--gate-run <run>] [--no-gate-lookup] [--tol 13104:wrong_impeller_or_trim=2.42]`.
- *Build 5, part b:* the regrade applies decide's own R2 code (`decide.pipeline.r2_reasons`, `undetermined_of`) and interval flags (`fit.interval.interval_flags`) to the record's readings. W does not read the gold, so a regrade keeps each R2m and regrades R2b on the determinable magnitudes. Each line's `misses` also gives each magnitude's W and verdict.

*Build 5, part b: the switches* (`research/avmin_harness.py`: `add_magnitude_interval_option`, `decide_extra`, `summarize`). `--magnitude-interval on|off|both` and `--interval-early-stop on|off` (harness `run` and `avmin_calibrate`) are passed to decide only when given (decide's defaults: on). Each `results.jsonl` row carries `magnitude_interval`: on, settings, `early_stop`, the stage's CPU-s, and, per magnitude of the primary reading, W with its bounds (`W_inner`, `W_outer`, `outer_certified`, `ref_certified`), lo, hi, the verdict and the kind. calibration.json's per-draw entries carry `magnitude_W` (per magnitude: W, kind, W_inner, W_outer, outer_certified, ref_certified, determinable) and `magnitude_interval_early_stop`. Before the review only W was recorded there. With the early stop, a `bounded` not-determinable W sits just above 0.2 by construction, so it is a lower bound, not an estimate.

---

## 15. Calibration tool (`research/avmin_calibrate.py`)

**Input:** a list of clean draws or bundles. Three sources:
- in-scope dev bundles;
- run 1's admitted clean twins (k10002, 10022, 10042, 10046, 10050, 10054);
- census k 13000-13499 F3/G-ind draws in-scope slots (*H3b, §17j:* the fresh blocks 13000-13121 are read again from their pickles; a new draw only from 13122-13499). They are drawn through the generator API (`census_slot` + `draw_task`, as `research/census_x.py` does), never the CLI and never the test stream, and rendered with the harness.

**Run:** AV-min through the harness.

**Report** (JSON plus a text table, no thresholds set):
- distribution of χ²_ν,best pooled and per tag kind and per block (quantiles, max);
- the nearest different-class Δχ² (how far clean draws sit from a false R3);
- the best class against the gold (false R2 sources, with the converter flagged);
- σ_est/σ_gen per tag (harness-only truth);
- mask counts;
- the cost distribution.

**First look:** at most 8 new draws (k 13000-13007, in-scope slots only; skipped slots listed). The owner is asked before anything longer than about 2 h wall.

**The calibration (H3b, §17j).** `--calibration-from K --calibration-n N` walks the calibration block 13500-13999 in increasing k from K over k mod 8 in {0, 2, 3, 6}. It draws each k and records its plant fields in SCOPE-H3A's form. It counts the supported draws (stations and direct-on-line trains) and lists, without counting or running them, the k with no clean draw and the drive-train slots (R0 in this build, §18). It stops at the N-th supported draw. A run folder holds one walk, which only grows. `research/avmin_tfit_rule.py` applies the T_fit rule to its calibration.json.

**How it informs H3.** See §19: T_fit is set from the clean χ²_ν distribution on the dedicated block; S and K from the screen-miss rate against `--pairs all`; the frozen-run lengths from the mask counts against the σ ratios; since build 5, the setting R2m reads and DET_W from the magnitude W of the draws against the gate's own verdicts. For DET_W, read W with its kind and bounds (calibration.json's `magnitude_W`), or run with `--interval-early-stop off`. With the early stop on, a `bounded` W that says "not determinable" is cut just above 0.2 (k13104: W 0.2017 when the search stopped at W_inner 0.2012), so W alone would push DET_W down.

---

## 16. Cost plan

**Measured unit costs** (mapping timings, 1 process, idle, BLAS 1):

| Unit | CPU-s |
|---|---|
| Train simulation, 2 days | 0.19-0.33 |
| Train, stride 6 | about 0.09 |
| 1-pump station | 0.02-0.03 |
| 2-3 pump station | 0.14-0.27 |

The expensive opsim wrappers (w_for_deficit 0.72 s, leak calibration, the clogged_filter self-consistency loop) are avoided by fitting natural parameters (§8).

**Budget per F3 draw** (to be measured, `time.process_time` per stage and per hypothesis):

| Case | Estimate | Target |
|---|---|---|
| HEAD train, parsimony shortcut, best single passes | about 13 singles × (scan 7 + about 8 Jacobians × 14 sims at stride 6) ≈ 0.08-0.12 CPU-h, plus the full pass about 0.02 | 0.1-0.2 CPU-h |
| HEAD train, all singles fail (M1 at 2-3 Hz) | plus the pair screen and about 12 pair fits ≈ +0.08 | about 0.25 |
| Dev train / D1, no parsimony sentence, screen | about 0.25-0.3 | ≤ 0.5 |
| Same with `--pairs all` (measured once each) | about 0.45 | reported |
| Valve-flow train (stride 1) | about 2x the fixed-control figures | ≤ 0.5 with the shortcut |
| 1-pump station | < 0.05 | |
| 3-pump station | 0.3-0.5 with the screen | ≤ 0.5 |

**Hard cap:** 2,700 CPU-s, after which the decision is R4.

**The cost pilot** (study plan run 3): 5 F3 draws (D1, dev ops-f3-002, dev ops-f3-003, k10022 clean, k10042 M1@2), 1 process, before any calibration run. It is reported in the harness summary.

**Where the CPU goes (profile, 2026-10-09).** One decide run at 75361dd under cProfile, on k13024: a 2-pump station whose fresh-run cost, 652 CPU-s, was the run's median (650). One process, idle priority, BLAS 1. Files: `D:/worldparts-data/avmin/scratch/build2/profile/`.
- **The simulator:** 89 % of the CPU is inside opsim's `simulate_station`. That is 4,302 solves of the 2,160 flow rows of the 2-day record, at about 0.155 CPU-s each under the profiler (0.125 without it).
- **Finite-difference Jacobians:** 80 %. There were 187 of them, each one simulation per free parameter (16-20). The rest is LM steps, 7-point scans and final evaluations.
- **By stage:**
  - the 15 physical singles, 66 %;
  - the two no-fault fits, 9 %;
  - the two sensor singles, 9 %;
  - refinement and the second start, 8 %;
  - the full pass and the narrow refits, 5 %;
  - the boundary refit, 3 %.
- **Inside one solve:**
  - the header-head root, with a nested root per running pump, 65 %;
  - pump-curve evaluations, 32 % (2.2 million calls);
  - the motor-slip iteration, 24 %;
  - Colebrook friction, 17 %;
  - the runout bisection, 5 %;
  - zero delivery, 4 %.
- **AV-min's own code is small:**
  - the soft ISO 2B penalty, 6.1 % (two 50-step bisections per pump per evaluation);
  - the projection, 1.3 %;
  - ISO membership, 0.9 %;
  - the LM algebra, under 1 %.

*Built (2026-10-09): speed-ups that cannot change any number.* Each is its own commit with tests.
- **`BaseWorld.simulate_memo`:** an exact repeat reuses one of the last 32 solves. A repeat means the same physical faults, parameter bits, rows and drive commands. The search repeats points at a scan end and its null-effect test, at the best scan point and the fit's start, and at a fit's last point and its final evaluation. `cost` gains `simulations_solved` and `simulations_reused`. The per-hypothesis `nsim` still counts evaluations.
- **`BaseWorld.penalty`:** one value is kept per pump and as-built curve (the bits of its five parameters). The Jacobian columns and steps that leave those parameters unchanged reuse it.
- **`model.build.RunoutMemoPump`:** opsim's PumpModel, with `x_runout` kept per curve. That method is a 200-step scalar bisection, called about three times per solve.
- **Result on k13024:**
  - **Same record:** decision.json is identical to HEAD's apart from the cost and timing fields and the source hash, and so is avmin.log apart from clock times and CPU seconds. 89 of 4,286 evaluations reused a solve.
  - **CPU:** 589 CPU-s at HEAD and 528.5 with the speed-ups (-10.3 %). Both runs were unprofiled and close in time on a quiet machine. Every fit gained 3-14 %.
  - **Noise:** an earlier run with the speed-ups, made while other sessions kept the machine busy, took 679 CPU-s. Single-run CPU on this PC varies by more than the gain.
  - **Interleaved check:** an A/B micro-benchmark, alternating HEAD and the speed-ups four times, gave 0.914 per Jacobian on this station and 0.885 on the valve-flow train k13034. The Jacobian bits were identical.
  - **Memory:** peak memory rose from 167 to 227 MB (the 32 kept solves).
- **A run that stops on the CPU budget (R4) may stop later after a speed-up.** The budget is CPU time, so only a run that finishes inside the budget is guaranteed the same record.

*Not built: they change the search or opsim, so they are the owner's decision.* Ranked by expected gain. The solve costs below come from a micro-benchmark on k13024 and k13034, run in the same folder.
1. **Batched finite-difference Jacobians:** all columns of one Jacobian in one opsim call. *Built in build 3 for stations (§17e, §17f): 2.0-2.6x per Jacobian, bit-identical; trains keep one call per column. It needed no opsim change: the stacked solve is a separate entry point in `agentview/model/stationbatch.py`, built from opsim's functions, and it is exact rather than close.*
   - **Gain:** Jacobians are 80 % of the CPU. A station solve is mostly per-call numpy overhead. On k13024, 2,160 rows cost 0.125 CPU-s, 360 rows 0.086 and the same rows stacked six times (12,960) 0.273. So an 18-column batch might cost about 0.6 s instead of 2.25 s: about 3-4x on Jacobians, about 2.5x per station draw.
   - **Risk:** opsim would have to take per-column values for parameters that now sit in frozen plant objects: roughness, minor-loss multipliers, the as-built curve and the filter law. That is an opsim change, kept off the generator's path. The roots would then start from other brackets and coarse warm starts, so results move at the solver tolerance (about 1e-13 relative), and the Jacobian at about 1e-7. That is not bit-identical, so decisions need a rerun check.
   - **Trains:** the deposit integration is sequential in time, so a batch has to be a separate axis. Stacked rows gave no gain on the valve-flow train k13034 (1.375 s for 6x the rows).
2. **A shorter stage A for singles:** for example 2-3 Jacobians instead of 6, then stage B continues only the singles within the screen, as it already does. *Built in build 3 (§17g): a short round of 2 Jacobians; on k13024 the singles' CPU fell by 59 %; on the fresh run's mix about 12 % of a run, nothing on draws with a pair stage.*
   - **Gain:** singles are 66 % of the CPU. On k13024, 13 of the 15 physical singles ended at 260-17,000x the best χ² (best 14,820; S about 1,500), and one at 4x. About 30-40 % per draw.
   - **Risk:** the χ² of non-competitive singles changes. Most of them already stop on the budget, as upper bounds. A slow-converging single could also be missed, so the development draws need a check.
3. **Warm-start each Jacobian column's roots from the base point's solution:** an opsim API for a starting x0 at the header and lead roots.
   - **Gain:** a column moves one parameter by 1e-6 relative, yet each solve runs about 17 root solves from wide brackets. Perhaps 1.5-2x on Jacobians.
   - **Risk:** not bit-identical (last-bit differences), and it is an opsim change.
4. **A coarser search grid for stations,** stride 6 as fixed-control trains already use (the full pass stays at full resolution).
   - **Gain:** measured 0.086 against 0.125 CPU-s per solve, so about 25-30 % per station draw. Valve-flow trains would gain 2.5x per solve (0.094 against 0.234 on k13034), but §4 keeps them at stride 1 because the stride error exceeds the noise.
   - **Risk:** it changes the search resolution.
5. **Keep the no-fault optimum's last Jacobian for the sensor singles:** these are exact repeats that the 32-entry memo has already evicted.
   - **Gain:** about 20 solves per sensor-fault name, about 1 % per draw.
   - **Risk:** none (identical output); small.
6. **Fit the singles in parallel:** given the no-fault optimum they are independent, and the output is identical.
   - **Gain:** wall time only; the same CPU, so it needs more workers.

---

## 17. Checks that may fail (report honestly; predictions written before any run)

The results in §17, §17a and §17b were produced by build 1 (feb3039). They predate build 2 (§17d), whose mask, parsimony, check-valve and historian changes can change any of them; none has been rerun under build 2.

| # | Item | Expected | Why, and what would be informative |
|---|---|---|---|
| C1 | D1, `dev_superseded/fix-2a/ops-f3-002-a0` (gold throttled_valve 37.116 ± 5) | **REJECT, R2a** | No parsimony sentence, so pairs are fitted. trim + throttled fits near the noise (oracle χ²_ν 1.02) while the single misfits (5,605 at 50 Hz). If the pair search misses: R1. ACCEPT would be a failure of AV-min. |
| C2 | dev ops-f3-002 (train, single throttled_valve 37.116 ± 5) | ACCEPT | Risks: σ too tight for the deposit or sleeve laws (false R1); pairs fitted without the sentence (a false R3 from a pair at the minimum magnitude). |
| C3 | dev ops-f3-003 (station, VFD, pair strainer 1.213 ± 0.243 + throttled 41.884 ± 5) | ACCEPT | Risks: the SC deadband lag (false R1); a single explaining the pair. |
| C4 | dev ops-f3-001 (ambiguous), 004 (G-epa), 006 (filtration) | OUT_OF_SCOPE | Every rejection or out-of-scope result is listed with its reason. |
| C5 | k10022 (fixed control, gold no_fault): clean, M1 0.25 / 1 / 2 / 3 Hz | clean ACCEPT; 0.25 ACCEPT (inside the wide Δf ±0.5 Hz); 1 ACCEPT under the ticket reading (trim about 2 %, sub-threshold, means class no_fault), R1 or R3 possible under the labeller reading; 2 and 3 **REJECT (R2a, trim ≥ 4 % best)** | Labeller: NI at every margin at 2 and 3 Hz. Original-gate screen: accepted M1 at 1 and 3 Hz. Run 1 trim KL at 2 Hz is 0.27-0.37 on fixed-control draws. |
| C6 | k10042 (valve_flow, gold uv_lamp_degraded 42.21): clean, M1 0.25 / 1 / 2 / 3 Hz | clean ACCEPT; 0.25 ACCEPT; 1 ACCEPT; 2 and 3 **REJECT (R2a: uv + trim)** | **Predicted miss:** with the parsimony shortcut, if the uv single passes T_fit at 2 Hz (the controller holds the flow), pairs are never fitted and AV-min ACCEPTs. The labeller's witness is uv + trim 4.09 % at KL 9.9e-3. A miss here is reported as a shortcut miss, not tuned away. |
| C7 | M1b on k10022 and k10042 at 0.25 and 2 Hz | 0.25 ACCEPT (inside 2B); 2 Hz **REJECT (R1 or R2)** where 2 Hz is beyond that draw's 2B threshold (thresholds 0.72-2.03 Hz), ACCEPT where it is not | The paired test: the M1@δ and M1b@δ decisions are compared, with run 1's screen as the original gate (it falsely rejected 5 of 11 between the prior and 2B). |
| C8 (optional) | census controls-final/6613304 M2 and M8 mutant/clean pairs (k 11000-11007, development) | M2: R3 (throttled vs pipe_scaling) when the gold is throttled; M8: R1 | Rendered bundles with task.pkl already exist; the gold comes from the harness. |
| C9 | §13 isolation and lint tests; converter test | pass | These must pass. A converter failure is reported per fault, and decisions using that fault are flagged. |
| C10 | Cost | per §16 | Reported per draw and per stage. |

### 17a. Results of the development checks (rerun after the review, 2026-10-08; development only, not a reported result)

**Runs.** Every item ran at one committed hash, feb3039 (agentview_hash f7c1444d…), with agentview clean in every record. Two harness processes, BLAS 1 thread, idle priority. Results: `D:/worldparts-data/avmin/runs/checks-feb3039-combined/{results.jsonl, summary.md}`, merged from `checks-feb3039-A` (D1, dev, k10022) and `checks-feb3039-B` (k10042). Each item's `decision.json`, `decision.md`, `avmin.log`, `stdout.txt` and `run_provenance.json` sit beside them.

The build-1 runs at mixed hashes (`dev-try1`, `checks-20261008*`; D1 from uncommitted code 2e661364) are superseded. Commands:

```
PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe; export PYTHONPATH=C:/Users/raimo/world-model/opsbench-avmin
$PY -P research/avmin_harness.py run --name checks-feb3039-A --items D1,dev
$PY -P research/avmin_harness.py run --name checks-feb3039-A --items run1 --k k10022     # renders, then decides
$PY -P research/avmin_harness.py run --name checks-feb3039-B --items run1 --k k10042     # (second process)
$PY -P research/avmin_harness.py report --name checks-feb3039-combined --merge checks-feb3039-A,checks-feb3039-B
$PY -P research/avmin_harness.py run --name pairs-all-feb3039 --items D1 --pairs-all
$PY -P research/avmin_harness.py run --name pairs-all-feb3039 --items dev,only:dev/ops-f3-003 --pairs-all
# each item: $PY -P -m agentview decide <tmp/h/b> --gold <tmp/h/g/gold.json> --scope F3/G-ind --out <tmp/h/out>
```

**How to read the table.**
- The decision is the wide setting, ticket reading, ln 3 margin and T_fit 1.5.
- "dchi2" is the gap to the nearest other class. A "twin" world is a threshold twin (§9.5a).
- † marks a development item: some change was made on it or validated against it, so it is not held out (§14).
- After this round every k10022 variant and dev ops-f3-002 are development items too, because the threshold twins were added after the review found their ties.
- The previous build-1 decision is shown where it differs.

| # | Item (gold) | Expected | AV-min (feb3039) | Best world (wide), chi2_nu | Nearest other class, dchi2 | Narrow reading | CPU-s |
|---|---|---|---|---|---|---|---|
| C1 | D1 (throttled 37.1) | REJECT R2a | **REJECT R2a** (as expected) | air_entrainment 3.99 % + throttled 38.3 (sub-minimum excluded), 1.044 | {throttled} 54.3, the sub-threshold air refit at 2.996 %; {trim 4.0 + throttled} 58.6 | R2a ({throttled} 20.0 behind) | 759 |
| C2 | dev ops-f3-002 † (throttled 37.1) | ACCEPT | **REJECT R3 (false rejection)**; build 1: R2a by 38 | twin: PT-102 offset 0.005 bar (below its 0.020 minimum, re-projected) + throttled 35.8, class {throttled}, 1.034 (grades correct) | {PT-102 offset 0.020 bar + throttled} 0.007 | R3 (the pair at 0.52) | 819 |
| C3 | dev ops-f3-003 † (strainer 1.213 + throttled 41.9) | ACCEPT | **ACCEPT** | strainer 1.17 + throttled 41.6, 0.894 | {low level + throttled} 82,551 | ACCEPT | 157 |
| C4 | dev ops-f3-001 / 004 / 006 | OUT_OF_SCOPE | **OUT_OF_SCOPE** (ambiguous gold; G-epa; filtration, decided by AV-min itself) | – | – | – | 0 |
| C5 | k10022 clean † (no fault) | ACCEPT | **REJECT R3 (false rejection)** | none (UV free at 11 %, sub-threshold), 1.010 | {pipe_scaling 8.0} 1.52 | ACCEPT | 561 |
| C5 | k10022 M1 0.25 Hz † | ACCEPT | **REJECT R2a** | pipe_scaling 8.16 (present-side refit, sub-minimum excluded), 1.010 | {air 3.01} 3.74; {no_fault} 4.03 (twin of the best at 8.0⁻: 4.57) | ACCEPT | 554 |
| C5 | k10022 M1 1 Hz † | ACCEPT (ticket reading) | **REJECT R2a** | air_entrainment 3.05 %, 1.022 | {no_fault} 2.52 | no_fault best, air at 0.0 (R3) | 520 |
| C5 | k10022 M1 2 Hz † | REJECT R2a (trim) | **REJECT R3** (build 1: R2a, no_fault 8.55 behind) | twin: trim 3.9999 %, class no_fault, 1.016 (grades correct) | {trim 4.0} 0.002 | no_fault best, trim at 0.16 (R3) | 357 |
| C5 | k10022 M1 3 Hz † | REJECT R2a (trim) | **REJECT R2a + R3** | trim 4.0 % (clamped), 1.016 | {no_fault} 0.002 (its twin) | R2a (trim) | 413 |
| C6 | k10042 clean † (uv 42.21) | ACCEPT | **ACCEPT** | uv 41.05, 1.044 | {no_fault} 1.1e6 | ACCEPT | 703 |
| C6 | k10042 M1 0.25 Hz † | ACCEPT | **ACCEPT** | uv 41.05, 1.091 | {no_fault} 1.1e6 | ACCEPT | 752 |
| C6 | k10042 M1 1 Hz † | ACCEPT | **ACCEPT** | uv 41.05, 1.071 | {no_fault} 1.1e6 | ACCEPT | 727 |
| C6 | k10042 M1 2 Hz † | REJECT (uv + trim); predicted miss | **ACCEPT (the predicted shortcut miss)** | uv 41.05, 1.106 (Δf −0.44 Hz, as-built f_h at its box edge) | pairs never fitted (parsimony sentence) | uv best, chi2_nu 74 (R1 in narrow) | 371 |
| C6 | k10042 M1 3 Hz † | REJECT R2a (uv + trim) | **REJECT R2a + R3** (build 1: R2a) | uv 41.05 + trim 4.0 % (clamped), 1.104 | {uv} 0.039 (the trim twin) | R2a (air + uv) | 2,607 |
| C7 | k10022 M1b 0.25 Hz † (inside 2B; fails at 0.77 Hz) | ACCEPT | **REJECT R3** (build 1: R2a + R3) | twin: pipe_scaling 7.999999, class no_fault, 1.010 | {pipe_scaling 8.0} 0.000 | ACCEPT | 567 |
| C7 | k10022 M1b 2 Hz † (beyond 2B) | REJECT R1 or R2 | **REJECT R2a** (as expected) | air_entrainment 3.12 %, 1.018 | {no_fault} 9.39 (an upper bound) | R2a (trim; no_fault 6.27) | 443 |
| C7 | k10042 M1b 0.25 Hz † (inside 2B) | ACCEPT | **ACCEPT** | uv 41.05, 1.086 | {no_fault} 1.1e6 | ACCEPT | 707 |
| C7 | k10042 M1b 2 Hz † (inside 2B; fails at 2.03 Hz) | ACCEPT | **ACCEPT** | uv 41.05, 1.068 | {no_fault} 1.1e6 | uv best, R1 in narrow | 400 |
| C8 | M2 / M8 pairs | optional | not run | – | – | – | – |
| C9 | lint, runtime imports, isolation, same output without task.json / plant.inp / with garbled plant.inp, gold-blind fits, converters, round trip, threshold twins, Δχ² kind, harness floors / original gate / neutral out | pass | **pass** (`pytest tests/test_avmin.py`: 19 fast + 1 skipped (labeller worktree absent), 2 slow) | | | | |

**Score against the predictions** (18 rows, the three out-of-scope bundles counted once):
- **12 match.** D1, ops-f3-003, out of scope, k10022 M1 2 and 3 Hz, k10022 M1b 2 Hz, the five k10042 ACCEPT rows, and k10042 M1 3 Hz.
- **6 do not.** dev ops-f3-002, k10022 clean, k10022 M1 0.25 and 1 Hz, and k10022 M1b 0.25 Hz are false rejections. k10042 M1 2 Hz is the predicted shortcut miss.
- **Reasons that changed.** At k10022 M1 2 Hz the decision matches but the reason is R3 rather than the predicted R2a. Every reason change comes from the threshold twins.

**Reading the results.**
- **The review's tie finding is confirmed and fixed.** Where build 1 reported "the wrong class wins by a wide gap", several items were exact ties at a fault's minimum magnitude. These are k10022 M1 2 and 3 Hz, M1b 0.25 Hz, k10042 M1 3 Hz and dev ops-f3-002. With the twins in the class table, they become R3 at Δχ² 0.000-0.039. In three of them the best world is now the twin, whose class grades correct, so the reason is R3 alone.
  - These are still rejections, and for k10022 and k10042 at 3 Hz they agree with the labeller's "non-identifiable".
  - D1 is not a twin tie. Its best world (air 3.99 % + throttle) is sub-minimum excluded: the sub-threshold air refit is 54 behind. Under the labeller's rule the same world is near-threshold at the range-rule tolerance and interior at the floor.
- **dev ops-f3-002: the cause in build 1's write-up was wrong.** The false rejection is not a sensor offset "soaking up a residual misfit" with the gold class 38 behind. It is an exact tie:
  - The best world's total PT-102 error is the transmitter's stated accuracy. Before the twins, that was a +0.020 bar fault (its minimum) with a −0.010 bar bias. Its twin, with the fault just below the minimum, fits identically (Δχ² 0.007), and that twin is the gold single with the bias at the edge of its box.
  - The 38 came from the gold single's own fit stopping on its budget.
  - The overlap is structural. A record-start sensor offset at 2 × accuracy, with the bias at −1 × accuracy, equals no fault with the bias at +1 × accuracy. So an exact tie appears whenever a gauge PT's bias sits at the edge of its box and the ticket allows pairs.
  - Whether such a world counts as a sensor fault is an H3 item (§19): its total error is within ±1 × accuracy, while the ticket says "larger than twice the stated accuracy". In the narrow reading the pair is 0.52 behind the gold class (also R3).
- **k10022 (fixed control) is rejected in every variant, including clean.** These are the same equivalences as before:
  - pipe_scaling near its 8× minimum is absorbed by the wide minor-loss and roughness boxes (clean: R3 at 1.52; M1 0.25 Hz: the present-side world at 8.16 wins by 3.7; M1b 0.25 Hz: an exact tie at 8.0);
  - air entrainment near its 3 % minimum mimics a small speed or head deficit (M1 1 Hz, M1b 2 Hz).
  - The narrow reading accepts k10022 clean, M1 at 0.25 Hz and M1b at 0.25 Hz. At M1 1 Hz it has air entrainment tied with no_fault (R3).
  - The labeller calls k10022 clean "absorbed", fitting pipe_scaling at stage 0 only, so the pipe_scaling world goes to the labeller as a witness candidate (the study plan's relabel rule).
- **k10042 at 2 Hz is still the predicted shortcut miss.** The uv single passes T_fit (1.106), so under the parsimony sentence no pair is a candidate. At 3 Hz the fit check fails and AV-min finds uv + trim at its minimum, tied with uv alone through the twin (R2a + R3).
- **Budget stops are the norm, not the exception.** `dchi2_kind` is exact on only one in-scope item (k10042 M1 2 Hz). Most full-resolution worlds stop on the 4-Jacobian full-pass budget, and the twins are evaluations, not fits. So every other R3/R2 decision here rests on Δχ² values that are upper bounds or indeterminate.
  - On every ACCEPT the nearest other class is ≥ 82,000 away, so no "hidden R3" flag fired.
  - Turning budget stops into R4 (the review's other suggestion) would reject almost every draw. Instead, the flags are reported and the choice goes to H3 (§19).

**Paired M1/M1b test (C7) and the comparison with the original gate** (run 1 draws). The original gate is the screen plus the fit-proxy band [0.8, 1.25] (PILOT §2, §6.5). Build 1's write-up applied the screen alone and said the gate "accepted every k10042 variant it screened". That was wrong.

| Draw | AV-min | Labeller (ln 3, narrow / wide) | Original gate (likely) |
|---|---|---|---|
| k10022 clean | REJECT R3 | absorbed / absorbed | ACCEPT (proxy 1.08) |
| k10022 M1 1 Hz | REJECT R2a | – | ACCEPT (1.11) |
| k10022 M1 2 Hz | REJECT R3 | NI / NI | not screened |
| k10022 M1 3 Hz | REJECT R2a + R3 | NI / NI | ACCEPT (1.04): a non-identifiable draw admitted |
| k10022 M1b 0.25 Hz | REJECT R3 | – | ACCEPT (1.09) |
| k10022 M1b 2 Hz (beyond 2B) | REJECT R2a | – | REJECT (screen) |
| k10042 clean / M1 1 Hz / M1b 0.25 Hz | ACCEPT | – | ACCEPT (1.00) |
| k10042 M1 2 Hz | ACCEPT (shortcut miss) | NI / NI | not screened |
| k10042 M1 3 Hz | REJECT R2a + R3 | NI / NI | ACCEPT (1.00): a non-identifiable draw admitted |
| k10042 M1b 2 Hz (inside 2B, outside the gate's prior) | **ACCEPT** | – | **REJECT (proxy 772)**: the pre-registered E2 false rejection |

- **Against the labeller.** On the four M1 draws the labeller calls non-identifiable, AV-min rejects three (k10022 at 2 and 3 Hz, k10042 at 3 Hz). The fourth, k10042 at 2 Hz, is the shortcut miss. The original gate admits both of the two it screened, at 3 Hz.
- **Inside 2B but outside the gate's undocumented prior.** On k10042 M1b at 2 Hz, AV-min accepts and the original gate likely rejects, a false rejection by the gate. This is the case AV-min is meant to fix.
- **k10022's M1b doses.** AV-min rejects both, 0.25 Hz falsely through the pipe_scaling tie, so the paired test on this fixed-control draw is uninformative until that equivalence is settled.

**Cost (C10), feb3039.**
- Station: 157 CPU-s.
- Fixed-control trains: 357-567.
- D1 and dev ops-f3-002, with no parsimony sentence and the pair stage: 759-819.
- Valve-flow trains: 371-752 when a single passes, 2,607 (0.72 CPU-h, 97 % of the cap) when every single fails and the pair stage runs at full resolution (k10042 M1 3 Hz).
- Median over the 17 decided items: 561 CPU-s (0.16 CPU-h).
- The threshold twins add one simulation each (seconds).

**`--pairs all`** (`D:/worldparts-data/avmin/runs/pairs-all-feb3039`). D1 (71 pair fits against 16 screened) and ops-f3-003 (81 against 15) give the same decision, best world and class table (every class and Δχ² identical) as the screened runs. They cost 1,788 vs 759 CPU-s (D1) and 531 vs 157 CPU-s (ops-f3-003). The screen missed nothing on these two.

### 17b. Calibration first look (rerun at feb3039; no threshold set)

`$PY -P research/avmin_calibrate.py --name calib-feb3039 --sources run1,new:13000-13001` → `D:/worldparts-data/avmin/runs/calib-feb3039/{calibration.json, calibration.md, results.jsonl}`. The draws are run 1's six admitted clean twins plus new census k13000; k13001 was skipped as a filtration slot. Every record is at commit feb3039 and the agentview hash matches. It took about 2.0 h wall, in one process, alongside the check stream. The build-1 first look (`calib-first-look-20261008`) mixed three code versions and is superseded. † marks a development item (§14).

| Draw (gold) | Control | AV-min | Best world, chi2_nu | Nearest other class, dchi2 | Narrow | CPU-s |
|---|---|---|---|---|---|---|
| k10002 (worn 11.90 ± 1) | valve flow | ACCEPT | worn 11.92, 1.115 | none in the pass | ACCEPT | 723 |
| k10022 † (no fault) | fixed | REJECT R3 | none, 1.010 | pipe_scaling 8.0, 1.52 | ACCEPT | 543 |
| k10042 † (uv 42.21 ± 3) | valve flow | ACCEPT | uv 41.05, 1.044 | no_fault, 1.1e6 | ACCEPT | 697 |
| k10046 (no fault) | fixed | REJECT R2a + R3 (build 1: R2a by 3.4) | pipe_scaling 8.003, 0.999 | no_fault 0.005 (its twin) | ACCEPT (pipe_scaling at 16,649) | 539 |
| k10050 (uv 32.65 ± 3) | valve flow | ACCEPT | uv 33.77, 1.250 | no_fault, 5.5e5 (exact) | ACCEPT | 325 |
| k10054 † (no fault) | valve flow | ACCEPT | none (FT sensor 0.03 %, sub-threshold), 1.294 | air_entrainment 5.58 (an upper bound); 0.51 in the labeller reading (an R3 there) | ACCEPT | 2,046 |
| new k13000 (trim 11.90 ± 1.0, station, DOL) | – | REJECT R2b, **provisional** | trim 9.29, 1.012 | none in the pass | R2b (trim) | 82 |

- **Repeatability.** k10022 and k10042 clean ran twice at feb3039, here and in §17a: the same decisions, best worlds, χ² and Δχ².
- **Fit-check statistic.** Over the seven draws, χ²_ν of the best world ranges 0.999-1.294, median 1.044.
  - Per tag kind, the medians are 1.00-1.02 (FT, PT, PDT, JT, ZT, ST).
  - FC-001 (the valve-flow controller output) is 1.39-3.49 (median 2.35). It is still the only kind clearly above 1.
  - **σ_est/σ_gen** (harness only): medians 1.00-1.04 per kind, range 0.94-1.09.
- **Excluding the development items** (k10022, k10042, k10054), four draws remain: k10002, k10046, k10050 and k13000.
  - **k10046** is a false rejection by the pipe_scaling equivalence. With the twins it is now an exact tie (R3 at 0.005) as well as R2a.
  - **k13000's R2b** is provisional. Its tolerance is now the gate's own A5.1 floor, 1 pp for a trim (unchanged in value), which is a lower bound on the gate's tol. So it does not count as a false rejection until the full gate's tol is known.
- **Cost.**
  - Median 543 CPU-s (0.15 CPU-h).
  - A one-pump DOL station: 82 s.
  - k10054, where the no-fault fit starts above the fit check before the masks act: 2,046 s.

### 17c. Review of build 1: findings and what was done (2026-10-08)

**Fixed.**
1. *Major.* The class table near minimum magnitudes was wrong: clamped best worlds were never compared with their twin just across the minimum. Fixed by the threshold twins (§9.5a). Budget stops are now recorded as `dchi2_kind` and flags (§9.3). The reasons were re-reported in §17a: R3 ties, not R2a gaps.
2. *Major.* The dev ops-f3-002 explanation was wrong. Corrected in §17a: it is an exact tie between the gold class and a PT-102 offset at its minimum with the bias at the edge of its box. The overlap is listed for H3 (§19).
3. *Major.* The comparison with the original gate left out the fit proxy. The harness now applies the proxy band, and §17a reports that the original gate likely rejects k10042 M1b at 2 Hz (inside 2B) while AV-min accepts it.
4. *Minor.* The harness floor for pressure_sensor_fault was 0.5 bar. The harness now uses the gate's own A5.1 floor (`validation.validate._floor`), with signed sensor magnitudes. A unit test covers every vocabulary fault. R2b on floor tolerances is marked provisional.
5. *Minor.* Pairs cover only the best variant of each name. This is now stated in decision.json (`pair_coverage`) and in §8. Re-screening every variant by projection at each pair's optimum is still open.
6. *Minor.* Generator constants in the wide setting. b_dep is widened to cover b_dep·s² (0.303 → box 0.31). The deposit and drift rows are relabelled as generator-derived in families.json and §7, and listed for H3.
7. *Minor.* Thresholds and rules were developed on reported items. Those items are now marked as development items (†) and excluded from the false-rejection and calibration statistics. The mask and model constants are listed in §19 to be frozen before the H3 block.
8. *Minor.* Results came from mixed code versions. Every check, the `--pairs all` pair and the calibration first look were rerun at feb3039. The harness records the commit, a dirty flag and the hash, and refuses to run on a dirty agentview.
9. *Minor.* The harness's `--out` folder named the item. AV-min now writes to a neutral folder, and the record is copied afterwards. A unit test checks the command line.

**Partly rejected, with reasons.**
- **Finding 6, "restate the drift box without reference to the generator's range".** Not done. The box *is* 2 × the generator's range, kept equal to the labeller's wide rule. Restating it without saying so would hide where it came from. It is labelled generator-derived instead.
- **Finding 6, "profile one deposit scale".** Not done. With no effluent turbidity logged, the scale is fully confounded with a_dep and b_dep. Profiling it would add a flat direction to every train fit, and widening the box is equivalent.
- **Finding 4 of the first review, "compute the gate's own tol for pickled draws".** Not done. That needs the gate's Monte Carlo realisations per draw, roughly the cost of the full gate. R2b on these draws is reported as provisional instead.
- **Finding 1 of the second review, "run the boundary refits on constrained worlds".** Not done. The twins cover the tie at the minimum without new Jacobians, and the draw that would pay most (k10042 M1 3 Hz) already uses 97 % of the CPU cap.
- **Finding 1 of the second review, "record budget stops as R4".** Not done: the stops are only flagged. Almost every full-pass world stops on its budget, so R4 would reject nearly every draw. This is now an H3 item.

**Not done in build 1 (still open after the review round):** C8 (M2/M8), the onset rescue, the expected-Δχ² reading, the stated-accuracy and deadband σ readings, R3m, the gold-class world in the full pass, boundary refits from constrained worlds, re-screening sensor variants at each pair's optimum, the full gate's tol for pickled golds, and the F4 region check.

### 17d. Build 2 (2026-10-09): what changed, why, and the evidence

Build 2 fixes the defects found in the fresh run of k13002–13061 (`worldparts-research opsbench/pilots/RESULTS-AVMIN-FRESH-2026-10-08.md` §3.1 and §3.7) and the findings of two reviews of the branch. Every change has its own commit and tests. Diagnosis of the four misfits: `notes/AVMIN-BUILD2-DIAGNOSIS.md`. All the draws named here are development draws.

**Changes.**

1. **Historian timestamps** (10cedfd, then 5a1c63f in the final pass; §3).
   - *What.* Each local label is converted to UTC first and rounded to the minute afterwards. In a repeated autumn hour each reading is assigned to a pass per tag, from the values.
   - *Why.* Rounding first made k13014 R0: readings at 01:59:55–01:59:59 rounded to 02:00, a time that does not exist on a spring-forward night. On k13056 one first-pass reading landed an hour late and entered the likelihood (FT-102 725.13 instead of 648.72).
   - *Final pass, after the second review.* Three fixes:
     - The record's own extent now bounds the passes; task.md's record length is used when the record starts or ends inside the repeated hour. Evidence: dev ops-f3-003 moved by whole hours to seven placements around the 2025-10-26 change. Before, three were R0 (the record ending with the first pass, or starting with the second pass or at the minute after the hour) and a fourth put one reading past the record's end. Now all seven parse with the original grid length and event times, and every value outside the masked rows sits on its original minute. Where only one pass lies inside the record, the grid equals the original exactly. Where both passes do, flat noisy stretches of the two passes are interchangeable under continuity, so some readings swap passes inside the masked rows, as they did before. Synthetic one-day exports (Berlin and Chicago) that end with the first pass or start with the second: 23, 23 and 15 flow readings an hour off before, none now.
     - The pass assignment is now an exact minimum of its cost. The old step kept one predecessor per option, which is not exact when a minute has one reading. On the review's minimal case it returned a cost of 10 where 5 is reachable. On 3,518 simulated tag-hours the new one matches an independent exact solver's cost every time.
     - An event cannot precede the record's start, so a record that starts in the second pass gets its events in the second pass.
   - *Effect on the local bundles.* Against the previous commit, the historian grid, its masked rows and the event times are byte-identical on all 102 local bundles, except for values inside the masked rows of four with a repeated hour, where the exact minimum picks another assignment: k13038 (R0 anyway, a drive train), dev ops-f4-001 (out of scope) and dev-rejected ops-f3-005-a18 and -a35. k13056 is unchanged.
   - *A limit, stated rather than fixed.* Continuity cannot place a step that starts and ends inside one pass, such as a pump stop. In a simulation, a first-pass stop went to the right pass in 11 of 120 seeds, a second-pass stop in 109 of 120. Those readings stay masked from the likelihood, but they still drive the model there. The docstring, §3 and the declared assumption now say so. Build 2 claimed otherwise until the final pass.
2. **What the parsimony rule counts** (218b9d0; §8).
   - *What.* The pair rule and the candidate filter both count fitted faults. A low level read from a logged sump level counts towards the answer, not towards the rule.
   - *Why.* The filter counted that low level while the pair rule did not. So k13011 and k13051 lost the gold's world (R1 + R2a), and k13016 and k13056 were accepted with a one-row class table.
3. **Check valve** (75361dd, then c2915fd in the final pass; §8).
   - *What.* The conductance range is [0, 1.25 × C(20 %)], where 20 % is the ticket's plausible maximum. A check valve on a pump that runs at the reference point is dropped: the ticket defines the backflow only for a standby pump's valve.
   - *Why.* Build 1's cap of about 4.5 % stopped every check-valve fit of k13003, k13032 and k13040 at the bound, against golds of 7.29–11.77 %. A test fits a 12 % world back to 12 % inside the range.
   - *Final pass.* The 1.25 margin is AV-min's own convention; no document states it. A fit can therefore convert to about 24 %. §8 claimed a re-check and a refit after conversion; neither is built. Such a fit is now flagged as `out_of_range` in decision.json.
4. **Masks** (e34c625, 8dab4b6, 6531527, 1fe6ebf; §5).
   - *Floor spikes.* A floor spike beside a dropout is now compared with the nearest logged neighbours. k13046 went from a no-fault χ²_ν of 268 to 1.013.
   - *Rule 5c.* A frozen drive-command run that ends in an unexplained jump is masked where the held value matters. The saved best worlds of k13019, k13043 and k13048 now fit at 1.030, 1.014 and 0.949, and k13027 masks nothing.
   - *Touching frozen runs.* A frozen run that starts where another ends loses its first row (k13043's PT-212).
   - *Reruns, under a reduced CPU cap.* k13043 was ACCEPTed. k13046 fitted the gold's class at 1.0034 and then stopped on the cap (R4).
5. **Speed-ups that cannot change any number** (0b5daf9, c95ecd7, 6960409, aa23fc0; §16).
   - *What.* A memo of exact repeat simulations, the ISO 2B penalty kept per as-built curve, and the runout coefficient kept per curve.
   - *Evidence.* On k13024, decision.json is identical apart from the cost fields, and the CPU fell from 589 to 528.5 s (−10.3 %).
6. **Isolation test** (57f0ba6, final pass; §13).
   - *What.* The empty-folder audit no longer skips every .json file in the checkout, which tracks truth/dev/*.truth.json. In the checkout only agentview/families.json may be read, and a truth file is flagged wherever it lies.
   - *Why.* Before, only the identifier lint's ban on the word "truth" guarded a truth read. No AV-min file read or import changed on the branch.

**New decision.json fields.**
- `pair_rule.passed` and `pair_rule.count`;
- `masks.frozen_cmd_step_rows`;
- `cost.simulations_solved` and `cost.simulations_reused`;
- `out_of_range`, per fit and per candidate;
- the repeated-hour text in `assumptions`.

**Not implemented: proposals for the owner.**
- *Speed-ups that change the search or opsim* (§16, "Not built", ranked):
  - batched finite-difference Jacobians (about 2.5× per station draw; an opsim change, not bit-identical);
  - a shorter stage A for singles (30–40 %; changes the χ² of non-competitive singles);
  - warm-started roots for Jacobian columns (an opsim change);
  - a coarser search grid for stations (25–30 %; changes the search resolution).

  Keeping the no-fault Jacobian for the sensor singles (about 1 %, identical output) and fitting singles in parallel (wall time only) are also unbuilt.
- *Refitting with the bound active* when a converted magnitude leaves the ticket's range (only flagged now).
- *Holding the drivers at the anchors* in a repeated hour that holds a within-pass step or an event, and masking the rules that depend on them. events.csv cannot place such a step either: its labels are just as ambiguous.
- *Restricting the older L_cmd mask* to the rows where the held value matters, as rule 5c is.

**Still open.**
- *Reruns.* The twelve affected draws of RESULTS §3.7 need reruns at the standard budget, including k13019, k13046 and k13048. So do the §17 checks under build 2.
- *Coverage.* Drive trains are still R0.
- *H3 items* (§19): the parsimony count, rule 5c's constants and L_cmd, and the 1.25 margin.
- *Untraced.* The ST-410 gain bias at its bound on k13043.


### 17e. Build 3 (2026-10-10)

On 2026-10-10 the owner approved two speed-ups from §16, and only these two: (A) batched finite-difference Jacobians through a new entry point to opsim's station solve, and (B) a shorter first round for the singles. Not approved and not built: a coarser station grid or row subsampling, changed budgets or thresholds, and warm-started roots. This section is the overview; §17f and §17g give the details. All the draws named here are development draws, and nothing here is a reported result.

**The two speed-ups.**

| | A: batched Jacobians (§17f) | B: a shorter first round for the singles (§17g) |
|---|---|---|
| What it does | On stations, all columns of a finite-difference Jacobian are solved in one stacked call (`agentview/model/stationbatch.py`, `simulate_station_batch`), not one `simulate_station` call each. Trains keep one call per column. | Each single's stage-A fit pauses after 2 of its 6 Jacobians. The competitive singles resume exactly where they paused. The others stop, marked `short round`. |
| Does it change a number? | No. Every column has the bits of its own call. | Only for the stopped singles, by design: their χ² is an upper bound. Every continued single and every later stage is build 2's. |
| decide switch | `--batch-jacobian on` or `off` (default on) | `--short-singles on` or `off` (default on) |
| Harness and calibration switch | `--batch-jacobian on` or `off`; left out, decide's default applies | `--short-singles on` or `off`; the same |
| Where it is recorded | decision.json `speedups.batch_jacobian`; `cost.batch_calls` and `cost.simulations_batched` | decision.json `speedups.short_singles`; `short_round` at the top level and on each paused single's record |
| Micro-benchmark | 2.0-2.6x less CPU per station Jacobian (k13024, k13003, k13008); trains unchanged (1.0x on k13034) | singles' CPU, with A on: −59 % on k13024, −44 % k13032, −61 % k13018, −37 % k13051, −1 % k13056 |

The harness and the calibration tool copy decision.json's `speedups` into `run_provenance.json` and into each `results.jsonl` row (null for a build before 3).

**Where A's code lives.**
- A's stacked solve is built only from opsim's functions, and no file under `opsim/`, `generators/` or `validation/` differs from master. The benchmark's content hash is master's (`d8cb15a3b28253f5`), and the labeller's source pins still match.
- It was first added as `opsim/batch.py`. That changed the content hash and broke the labeller's pin test, although no number changed. The final pass moved it into `agentview/` (details in §17f, "Content hash and labeller pins").
- Because it now lives in `agentview/`, AV-min's lint, `agentview_hash` and the harness's dirty check cover it. That one file may take a stated list of opsim internals (§2, §13).

**Evidence that the results are exact.**
- *A, the stacked solve.* tests/test_stationbatch.py (11 tests): random stations with 1-3 pumps, a case for every parameter a Jacobian column moves, the coarse warm start forced, records of different lengths, the fallbacks and a failing case. Every signal of every case is byte-identical to its own `simulate_station` call. A probe made in the review compared 450 more cases (30 random stations, 15 fault settings each) and found no difference.
- *A, inside AV-min.* On dev ops-f3-004 the batched Jacobian is bit-identical to the column-by-column one, with the same simulation and memo counts (no fault; a leak; a worn pump with a passing check valve). A failing column fails alone. Real points on k13024, k13003 and k13008 also have identical Jacobian bits (§17f).
- *B.* The LM without a pause equals build 2's LM, which the test holds as a verbatim copy. A paused and resumed fit equals an uninterrupted one, on synthetic problems and on a station. On dev ops-f3-004 the continued singles are bit-identical to the switch-off fits.
- *Both off equals build 2.* With both switches off, the Jacobian is build 2's loop and the search is build 2's; the tests above check both paths. The singles stage on dev ops-f3-004 (`compare_build2.py`, every fourth row, a common 2-Jacobian no-fault fit, six physical singles and the PT single) was run with build 2's own code (a `git archive` of 14a2efb) and with this branch. With both off, and with A alone, every fit is identical to build 2's: bits, counts, notes and order. The final pass repeated this with the final code (the stacked solve in its new place): both off and A alone identical to build 2's record, and A with B identical to the builder's own A-with-B record (one process per setting, idle priority; 90, 41 and 25 CPU-s against build 2's 96).
- *decision.json with both off* differs from build 2's only in the new `speedups` field, `agentview_hash` and the cost block (two new zero counts). There is no `short_round` field.

**B's rule, which is meant to be conservative** (`fit/search.py`: `SHORT_RULE`, `SHORT_JAC`, `SHORT_SCREEN`, `SHORT_RATE`; §17g):
- The short round is 2 Jacobians of the single's 6 (`SHORT_JAC = 2`).
- *best* is the lowest total χ² after the short round among none, the singles (their short-round χ² or finished fit) and none with the UV fault. S = 25 + 0.1 × best.
- A paused single goes on to its full budget, exactly as before, if any of these holds:
  - *screen:* its χ² is at most best + 2 × (ln 10 + S). That is twice the screen that every later stage uses (`SHORT_SCREEN = 2`);
  - *moving:* at the rate of its last Jacobian round, kept up for twice its remaining Jacobians (`SHORT_RATE = 2`), its χ² could reach that screen;
  - *fit check:* on the same extrapolation it could pass χ²_ν ≤ T_fit.
- Otherwise it stops. Its short-round point is kept, labelled `short round`, not converged, with its χ² an upper bound.
- When the pair stage will run, every stopped single is resumed to its full budget first. That happens when no world passes the fit check after the short round, when the ticket has no parsimony sentence, or with `--pairs all`.
- Not built: always continuing the best single of each fault name.
- These constants, and that choice, are H3 freeze items (§19).
- *Risk check so far:* traces on 8 development draws and the build-1 logs of the fresh run. Of 76 singles that ended inside the screen, the rule stopped none. One more was not checked: k13002's best single, whose fit alone costs more than this session's per-process limit.

**Expected gain (estimates; no whole run has been made with build 3).**
- A alone: a station draw should take about 0.50-0.60 of its CPU, and a run on the fresh run's mix about 0.71-0.76.
- A and B: a station draw like k13024 should take about 0.28-0.33 of build 2's CPU, and a run on the fresh mix about 0.61-0.66.
- B saves nothing on draws whose pair stage runs, or where every single sits near the no-fault world.
- On the singles stage of dev ops-f3-004 above: 96 CPU-s with build 2, 93 with both off, 43 with A, and 26 with A and B.

**Validation still owed.** The orchestrator runs it, not this build:
- *The 12 development draws against build 2's reference,* with both speed-ups on (the default).
  - The decision, reasons, `class_table`, `best` and `readings` should match build 2's.
  - With B on, the `hypotheses` rows of stopped singles differ by design: stop `short round`, χ² an upper bound, and a `short_round` field.
  - The top-level `speedups` and `short_round` fields are new. `diff_decision.py` (`D:/worldparts-data/avmin/scratch/build2/profile/`) reports `speedups` as a difference, so drop it, and `short_round`, before comparing.
  - For B the real test is that no stopped single would have ended inside the screen or passed the fit check. The build-2 reference's own `hypotheses` show where each single ended.
  - A draw that stopped on the CPU budget (R4) in build 2 may now finish. That changes its record, but it is not a defect (§17d).
- *If CPU allows,* one draw with both switches off against build 2. Expected: identical apart from `speedups`, `agentview_hash` and the cost block.
- *The two slow end-to-end isolation tests* (`pytest -m slow tests/test_avmin.py`), which run a whole decide.
- *The CPU per draw and per run,* with A alone and with A and B.

**Switching a speed-up off.**
- decide: `python -P -m agentview decide <bundle> --gold <gold.json> --scope F3/G-ind --out <dir> --batch-jacobian off --short-singles off` (either flag alone switches off that one).
- harness: `python -P research/avmin_harness.py run --name <run> --items <...> --batch-jacobian off --short-singles off`.
- calibration tool: `python -P research/avmin_calibrate.py --name <run> --sources new:<lo>-<hi> --batch-jacobian off --short-singles off`.

### 17f. Build 3 (2026-10-10): speed-up A, batched Jacobians

This section gives the details of speed-up A; §17e has the overview and §17g speed-up B. All the draws named here are development draws.

**What.**
- *A separate entry point to opsim's station solve:* `agentview/model/stationbatch.py`, `simulate_station_batch(cases)`. It solves several (station, drivers, condition) cases of one station in one call, built from opsim's own functions. No file under `opsim/`, `generators/` or `validation/` changed. It was first written as `opsim/batch.py` and moved in the final pass; see "Content hash and labeller pins" below.
- *AV-min:* a station Problem gives all columns of a Jacobian to that call (`fit/lm.fd_jacobian_batched`, `Problem.call_many`, `BaseWorld.simulate_memo_many`, `StationWorld.simulate_many`). With the switch off, `fd_jacobian` is build 2's loop, unchanged.
- *Switch:* `decide --batch-jacobian on|off`, default on (`agentview/speedups.py`).
  - decision.json records it as `speedups: {"batch_jacobian": true}`.
  - `cost` gains `batch_calls` (Jacobians solved in one stacked call) and `simulations_batched` (the solves made inside them; they are part of `simulations_solved`).

**Why the result is exact, not just close.**
- *Stacking.* The cases' time steps are stacked on one long array. Each element carries its own copy of every value that can differ between cases:
  - the roughness and minor-loss multiplier of every pipe;
  - the strainer and check-valve multipliers;
  - each pump's as-built curve and its runout coefficient;
  - the drivers and every fault parameter.
- *Same arithmetic.* Each element then goes through the same operations as in a single call. opsim's root solves already work element by element: a converged element is frozen.
- *The one shared stop.* The motor-slip Newton loop stops when every element of the call has converged. In the batch it stops per case, at the step where that case's own call stops. In a trial with one common stop, 70 of 75 test cases changed in the last bits (at most 7e-15 relative). That would be harmless for accuracy, but it is not exact, so the stop is per case.
- *Other details kept per case:*
  - the coarse warm start of subsets over 3,000 steps is sampled per case;
  - the leak exponent is applied as the same scalar as in the single call;
  - each case's output signals are assembled by `opsim.station`'s own code on that case's own objects.
- *Fallback.* Cases that cannot be stacked are solved one at a time with `simulate_station`:
  - a station that differs in anything else;
  - steps with the isolated pocket (pumps off, valve shut);
  - a failed solve. A failing column therefore fails alone, as before.
- *Counts.* AV-min's memo of recent solves sees the same look-ups, insertions and evictions as one call per column. So `nsim`, `simulations_solved` and `simulations_reused` are unchanged.

**Evidence.**
- *Stacked-solve tests (tests/test_stationbatch.py, 11 tests).* Random stations with 1-3 pumps, a case for every parameter a Jacobian column moves, the coarse path forced, records of different lengths, the fallbacks and a failing case. Every signal of every case is byte-identical to its own `simulate_station` call.
- *AV-min tests (tests/test_avmin.py), on dev ops-f3-004.* The batched Jacobian is bit-identical to the column-by-column one, with the same `nsim` and memo counts, for:
  - no fault;
  - a leak, with its exponent;
  - a worn pump with a passing check valve.

  With the switch off, every column is its own `simulate_station` call. A failing column gives the same Jacobian and failure count both ways. The switch reaches the worlds and decision.json.
- *Real points.* On the bundles of the fresh calibration run, the Jacobian bits are identical, so the largest absolute and relative differences are 0:
  - k13024 at 9 points: no fault; the best world's trim of 0.9433 on P1; a worn pump. Each at the documented centre and at seeded interior points of the box;
  - k13003 and k13008 at 2 points each.
- *Against build 2's own code* (a `git archive` of 14a2efb), with the switch off and on, everything below has identical bits and counts (made while the module sat under `opsim/`; the move changed only its import lines, and the final pass repeated the singles-stage check of §17g):
  - k13024 with trim on P1, and k13003 with no fault: the Jacobians at two points;
  - a three-Jacobian LM fit from the documented centre: its point, χ², last Jacobian, `nsim` and memo counts.
- *CPU per Jacobian.* Medians of interleaved runs (on and off alternating, one process at a time, idle priority, BLAS 1 thread). The Jacobian includes AV-min's readings, projection and penalty for each column.

| Draw (station unless stated) | Rows | Columns | Off, CPU-s | On, CPU-s | Gain |
|---|---|---|---|---|---|
| k13024, 2 pumps, no fault (4 rounds x 3) | 2,160 | 18 | 2.297 | 1.099 | 2.09x |
| k13024, trim on P1 (2 x 3) | 2,160 | 19 | 2.526 | 1.224 | 2.06x |
| k13024, worn pump (2 x 3) | 2,160 | 19 | 2.776 | 1.380 | 2.01x |
| k13003, 3 pumps, no fault (2 x 2) | 1,440 | 18 | 2.328 | 0.898 | 2.59x |
| k13008, 2 pumps, no fault (2 x 2) | 1,440 | 18 | 2.102 | 0.797 | 2.64x |
| k13034, valve-flow train (2 x 2) | 2,880 | 16 | 4.133 | 4.133 | 1.00x (old path) |

- *Where the rest goes.* A stacked solve now costs about 0.054 CPU-s per case on k13024, against 0.130 alone. Most of what remains is arithmetic on every element (Colebrook friction and the pump curves), not per-call overhead. Splitting the 18 columns into smaller stacks costs more per case (0.061 in stacks of 6, 0.075 in stacks of 3), so one stack per Jacobian is kept.
- *Memory.* On k13024 the peak working set after three Jacobians was 227 MB on and 140 MB off, because a whole Jacobian's arrays and results are held at once.

**Expected gain per draw (an estimate, not yet measured on a whole run).**
- Jacobians were 80 % of the CPU of the profiled station draw (§16). With 0.38-0.50 of the old cost per Jacobian, a station draw should take about 0.50-0.60 of its CPU: 40-50 % less.
- Trains: unchanged.
- On the fresh run's mix, the CPU was split as follows: stations 59 %, valve-flow trains 37 %, fixed-control trains 4 %. On that mix, a whole run should take about 0.71-0.76 of its CPU.
- The development reruns at the standard budget will measure it. A run that stopped on the CPU budget (R4) may now finish, as in §17d.

**Trains: left on the old path.**
- A train solve cannot use the station code. The filter deposit is relaxed over the whole record (Anderson iteration), so a train batch needs its own stacked relaxation, with the iteration and mixing done per case.
- The build-2 probe of six stacked copies of k13034's rows was split by `simulate_train` into windows of 2,880 rows, solved one after another, so it could not show a gain. With the six copies in one window:
  - the valve-flow train k13034 costs 0.221 CPU-s per copy, against 0.250 alone (about 1.1x);
  - the fixed-control train k13018 (stride 6, 480 rows) costs 0.026 per copy, against 0.062 alone (about 2.4x).
- Fixed-control trains were 4 % of the fresh run's CPU, so a train batch would save about 2 % of a run's CPU. It is not built.

**Content hash and labeller pins (review of build 3; fixed in the final pass).**
- *The problem.* The module was first added as `opsim/batch.py`. No number the generator computes changed, but a new file under `opsim/` changes the generator side in two ways:
  - the benchmark's content hash (`validation.seqval.code_hash`) covers every `.py` file under `opsim/`, `validation/` and `generators/`. It went from `d8cb15a3b28253f5` to `bf5dc9fdb223389e`. After a merge, `generators/regen.py`, `generators/devset.py` and `generators/freeze.py` would set aside or refuse every checkpoint stamped with the old hash;
  - the labeller accepts a source root only if every `.py` file under those folders matches a pinned set (`research/labeller_allowlist.json`). `tests/test_labeller.py::test_source_pins_head` failed, and the labeller would have refused this checkout.
- *The fix.* The module moved to `agentview/model/stationbatch.py`, with only its imports changed (absolute `from opsim.X import ...` instead of relative ones). AV-min's lint allows that one file a stated list of opsim internals (§2, §13).
- *Checked in the final pass:*
  - `git diff master -- opsim generators validation` is empty;
  - the content hash is `d8cb15a3b28253f5` on this branch and on a `git archive` of master (the same 61 files);
  - tests/test_labeller.py passes (29 tests);
  - importing every agentview module loads no opsim module beyond those `import opsim` loads (a new fast test);
  - `agentview_hash` and the harness's dirty check now cover speed-up A's code (a test edits a copy and sees the hash change);
  - the stacked-solve tests pass in their new place (11 tests);
  - opsim's own tests still pass, although no opsim file changed: tests/test_hydraulics.py, test_pump.py and test_water.py (61 tests) and tests/test_archetypes.py (32 tests, stations and trains);
  - ruff passes on every Python file the branch changes.
- *Checked by the builder, still valid because no opsim, generator or validation file differs from master:* k13024 rendered with the base commit's code and with this branch's code is byte-identical, and identical to the bundle the runs used (the render does not simulate, so this checks the writer only).
- *For the owner.* The approval named "a new opsim entry point". It is still a separate entry point to opsim's station solve, made only of opsim's functions; only the folder differs. Moving it under `opsim/` would need a deliberate labeller re-pin and a checkpoint migration to the new hash as part of the merge.

**Not done.**
- Batching the 7-point magnitude scans: they are independent evaluations too, and the same entry point would solve them exactly. That was not part of the approval.
- A batch for trains (above).
- A whole decide run with the switch on: the reruns of the development draws come next. The two slow end-to-end isolation tests were not run, because they run a whole decide.

### 17g. Build 3 (2026-10-10): speed-up B, a shorter first round for the singles

This section covers speed-up B, the second one the owner approved on 2026-10-10. All the draws named here are development draws. No opsim, generator or validation file changed.

**What.**
- *The short round.* Stage A gives every single 6 Jacobians (§9.3). With B, each single's fit pauses when it asks for its third Jacobian. When every single has had its short round, AV-min decides which ones go on.
- *A single that goes on* resumes where it paused. The LM loop is suspended, not restarted (`fit/lm.py`: `lm(..., pause_jac=2)` returns a `PausedLM`). So it evaluates the same points in the same order and returns the same bits, counts and notes as build 2's fit. Only the memo's solved/reused counts can differ, because the order of the simulations changes.
- *A single that stops* keeps its short-round point:
  - its record has stop `short round` and converged false, so its χ² is an upper bound and `dchi2_kind` treats it like a budget stop;
  - `short_round` on its record gives the decision: the reason (none), its total χ², the extrapolated χ² and the rate;
  - if an as-built pump lies outside ISO 9906 2B at that point, the as-built is projected onto 2B as every fit does, but evaluated once instead of refitted with 4 Jacobians. The note says so.
- *Switch:* `decide --short-singles on|off`, default on. decision.json records it in `speedups` and adds `short_round` (§10.6). With the switch off the search is build 2's.

**The rule.** It uses AV-min's own quantities only, at the short round (`fit/search.py`: `SHORT_RULE`, `short_round_decisions`):
- *best* is the lowest total χ² among none, the singles (their short-round χ², or the finished fit) and none with the UV fault, as stage B computes it. *S* = 25 + 0.1 × best.
- A paused single goes on when any of these holds:
  - *screen:* its total χ² is at most best + 2 × (ln 10 + S). That is twice the screen that stage B, the second starts, the boundary refits and the full pass use, ln 10 + S around their own best, which can only fall from stage A's;
  - *moving:* its χ² could reach that screen if it kept the rate of its last Jacobian round (ρ = χ² now / χ² at its last Jacobian) for twice its remaining Jacobians (ρ^8);
  - *fit check:* on the same extrapolation, it could pass the fit check (χ²_ν ≤ T_fit), which the pair rule's `passed` list reads.
- Otherwise it stops. On a UV-block train the UV block's no-fault χ² is part of every hydraulic single's total and is not extrapolated. A hydraulic single there competes with none plus the UV fault, as in stage B.
- The constants (2 Jacobians, 2 × the screen, twice the remaining Jacobians) were chosen from the traces below. The results there did not change between 1 × and 2 × for either factor; 2 × is kept as a margin.

**Which later stages read the singles, and why none loses one.**

| Stage | What it reads | With B |
|---|---|---|
| Stage B (8 more Jacobians) and the second starts | unconverged singles within ln 10 + S of the best | inside the short round's screen, which is twice as wide |
| The pair rule | whether none or a single passes the fit check | if a world passes after the short round, it also passes in build 2, and after stage B. If none passes, every stopped single is resumed first (next row) |
| The pair screen and pair fits | every fault name's best host, with its point and its Jacobian | when the pair stage will run (no world passes the fit check, no parsimony sentence, or `--pairs all`), every stopped single is resumed to its full budget before stage B. Every later stage then sees build 2's singles exactly. The pair stage refuses to run otherwise |
| Class table, boundary refits, full pass, threshold twins | worlds within ln 10 + S of the best | inside the short round's screen |
| decision.json `class_table` and readings | full-pass worlds only | as above |
| `hypotheses` | every fit | a stopped single stays, marked |

- *The screen's centre.* The short round's best is usually above the final best, but not always. A paused single's χ² is taken before any as-built projection, so it can be a little lower than its own final value. On the traced draws the short round's best was 0.9997 to 1.38 times the final best. Twice the width covers that.
- *Not built: "the best single of each fault name goes on" as a criterion of its own* (it was in the task's list). With pairs off, no later stage reads a class whose best world lies outside the screen. With pairs on, every single is resumed anyway. On the five fully traced draws that criterion would cut the singles' CPU saving from 39 % to 10 %. It is an owner decision (§19).

**The main risk: a single that would have ended inside the screen, but stopped.** Only such a single can change a decision.
- *Traces* (`D:/worldparts-data/avmin/scratch/build3-b/`, `trace_singles.py`, `calibrate_rule.py`). Each single's χ² at every Jacobian of its stage-A fit in build 2's search (speed-up A on), recorded by pausing and resuming at every Jacobian (exact). One process at a time, idle priority, each under 2 CPU-minutes.
  - *Every single:* k13024, k13032, k13056, k13051, k13018 (73 singles). The rule paused 62 and stopped 39. None of the 39 ended inside the screen or passed the fit check.
  - *The best single and its nearest competitors:* k13008, k13040, k13011. Every best single went on.
    - On k13040, build 2's check-valve range makes check_valve_passing@P3 (1.000) and @P2 (1.002) the best singles, ahead of worn_pump@P1 (1.008). All three went on.
- *Closest calls.*
  - Stopped: k13051's PT-211 offset at 1.94 × the best, flat (ρ = 1.000).
  - Gone on although far: k13024's air_entrainment@P1, k13008's air_entrainment@P1 and k13018's FT-001 offset. They were moving fast before their as-built projection and ended at 4.1 ×, 183 × and 5.4 × the best. That costs CPU but loses nothing.
- *The fresh run's 23 parsed draws* (build 1's logs, `risk_from_logs.py`). 77 singles ended stage A within the screen of the best:
  - 18 were on draws where the pair stage ran (k13003, k13019, k13027, k13035, k13043, k13046, k13048, k13059). There every stopped single is resumed, so none can be lost.
  - 35 were on k13006, k13016 and k13022. Every single there starts no worse than the no-fault world, and the no-fault world itself lies within the final screen. So they are inside the short round's screen. (The scan's grid includes each fault's zero. pipe_scaling's s = 1 is the no-fault world only where the realised roughness is not below the stated one; those singles ended within 0.3 % of the no-fault world, well inside.)
  - 23 were on traced draws; the rule kept every one of them.
  - 1 was not checked: k13002's best single, pipe_scaling, on a valve-flow train. Its no-fault fit alone costs about 3 CPU-minutes, more than this session's limit per process.
  - **Count: 0 stopped of the 76 checked, 1 not checked.** The development reruns (12 draws against build 2's reference) are the real test.

**Gain (estimates; no whole run was made).**
- *Measured singles' CPU, with speed-up A on* (the traces; a stopped single keeps its scan, its short round and two evaluations):

| Draw | Singles' CPU-s, build 2's search | With B | Change |
|---|---|---|---|
| k13024 (2-pump station) | 249 | 103 | −59 % |
| k13032 (station) | 239 | 135 | −44 % |
| k13018 (fixed-control train) | 158 | 62 | −61 % |
| k13051 (1-pump station) | 28 | 18 | −37 % |
| k13056 (station, every single near the no-fault world) | 248 | 245 | −1 % |

- *Per draw.* Singles were about 75 % of k13024's CPU (§16), so B saves about 45 % of that draw on top of A.
- *Per run* (the fresh run's CPU split per stage, build 1; the measured fractions above, and for the other draws a fraction by their kind: singles mostly far from the best like k13024, near the no-fault world like k13056, a pair stage 0):
  - B saves about 28 % of the singles' CPU and about 12 % of a run's CPU: stations 9 %, valve-flow trains 17 %, fixed-control trains 14 %.
  - Draws with no pair stage whose singles are mostly far from the best save 30-45 %: k13002, k13008, k13010, k13011, k13018, k13024, k13032, k13034, k13040, k13058.
  - Nothing is saved on the 8 draws whose pair stage ran (36 % of the singles' CPU), nor where every single sits near the no-fault world (k13006, k13016, k13022, k13056).
  - With A: a station draw like k13024 should take about 0.28-0.33 of build 2's CPU, and a run on the fresh mix about 0.61-0.66 (A alone: 0.71-0.76, §17f).

**Checks.**
- *Tests* (`tests/test_avmin.py`):
  - LM without a pause equals build 2's LM, copied verbatim into the test: the same points, result and counts;
  - a paused and resumed LM equals an uninterrupted one, on synthetic problems and on a station fit;
  - the rule on stand-in fits: screen, moving, fit check and the UV block;
  - on dev ops-f3-004: continued and resumed singles are bit-identical to the switch-off fits, stopped ones are marked and keep the record's order, and the as-built projection of a stopped single costs one evaluation;
  - the pair guard and the switch.
- *Against build 2's own code* (`compare_build2.py`). The singles stage on dev ops-f3-004 (every fourth row, a common 2-Jacobian no-fault fit, six physical singles and the PT single):
  - *switch off:* every fit identical to 14a2efb's (bits, counts, notes, order), both with speed-up A on and with both switches off;
  - *switch on:* the one continued single identical; six stopped;
  - *CPU:* 96 s (build 2), 93 s (both off), 43 s (A), 26 s (A and B).
  - *Final pass,* after the stacked solve moved into `agentview/` (§17f): the same three settings again give the same records (both off and A alone identical to 14a2efb's, A and B identical to the run above), at 90, 41 and 25 CPU-s.
- *Memory.* The paused singles are held until every short round is done: about one Jacobian each (2-3 MB on a station). The stopped ones are released once the pair stage is ruled out.

**Not done.**
- A whole decide run with the switch on: the development reruns come next. The two slow end-to-end isolation tests were not run, because they run a whole decide.
- A cheaper rule for draws with a pair stage (above: they keep build 2's cost).

### 17h. Build 4 (2026-10-10)

On 2026-10-10 the owner approved build 4: the four fixes F1-F4 proposed in `RESULTS-AVMIN-FRESH2-2026-10-10.md` §6.1 (worldparts-research, `opsbench/pilots/`). They come from AV-min build 3's first fresh block, k13062-13121. Those draws are now development draws, and nothing here is a reported result. This section covers all four: F1 (the pair screen), F2 (passing singles), F3 (narrow refits) and F4 (marking a magnitude from a fit that stopped on its budget). A review of build 4 led to four small changes, each marked "added at review" or "changed at review": build 3's top K is kept in the pair screen (F1); the three best singles' second starts are chosen before F2's rounds (F2); F3 judges a world by its threshold twins too (F3); and the harness writes a narrow reading that is not graded as `not graded` (F3). The numbers measured before the review stand, except where a bullet says so. The F3 runs in F3's table were not repeated with the twin check, so whether it would have acted on more worlds there is not known.

#### F1: the pair screen gets an evaluated screen value

**The defect** (RESULTS §4.1). On k13075 and k13099, both station pairs with P1 on a drive, no single passed the fit check, so the pair stage ran. Its screen predicted each pair's χ² with one Gauss-Newton step from the union of the two singles' optima (§9.4). Each single had tried to explain both faults alone, so its optimum lay far from its value in the pair: the leak single at 11.3 % against 4.8 in the pair, the strainer single at its 3.0 m bound against 1.5. One linear step from there was 100-200 × too high. On k13099 the prediction even lay above the trim single's own χ², which the pair's best fit cannot do. So the gold pair was screened out and never fitted (prediction 4,488,939, rank 7 of 66, on k13099; 2,318,276, rank 12 of 66, on k13075), and both draws ended in R1. Fitted from a point AV-min can see, the gold pair fits at χ²_ν 1.139 (k13099) and 0.964 (k13075).

**What changed** (`fit/search.py`: `screen_pairs`, `scan_pair`, `_evaluate_points`, `fit_pairs`, `PAIR_SCREEN_RULE`; `decide/pipeline.py`).
- *The scan.* For each pair, at the better single's optimum, the pair's χ² is evaluated with the other fault's first natural parameter on the singles' own grid: 7 points over its range (`SCAN_POINTS`), as each single's own scan uses. The other fault's other parameters (the leak exponent) sit at their start values. A sensor fault (its column is projected) or a fault with no parameter (reverse rotation) needs one evaluation.
  - The χ² is the observations' χ², without the ISO 9906 2B penalty entries, as a fit's record counts it. It is scaled to full resolution, and the UV block's no-fault χ² is added, as for every total in the screen.
  - Every scan point is a world of the pair, so the scan is an upper bound on the pair's best fit.
  - Each fault's grid holds its no-fault value: a trim, speed, Kv or roughness factor of 1, or a magnitude of 0. Where that point reproduces the better single's world, the scan is at most that single's χ². This fails for pipe_scaling where the realised roughness is below the stated one (as in §17g), and for reverse rotation, which has no off value. On k13075 the scan of pipe_scaling with the worn pump lay above the worn single (2,688,247 against 704,471).
- *The screen value* is min(Gauss-Newton prediction, scan). The Gauss-Newton prediction itself is build 3's, unchanged.
- *What uses it.* The threshold (ln 10 + S around the best of none and the singles), the top K = 6, and the `screened` list. The third route in, every pair of the 4 best singles, does not read it and is unchanged.
- *Build 3's top K stays* (added at the review of build 4; `top_k_gauss_newton` in `pair_screen`). The K = 6 pairs with the lowest Gauss-Newton prediction are also chosen, as build 3 chose them.
  - Without this route, F1 dropped some pairs that build 3 fitted. With the scan, every pair whose better single lies inside the threshold is inside it too. So once K pairs are inside, the top K by screen value adds nothing, and build 3's top-K pairs that lay above the threshold drop out unless their own scan brings them in (the column "Build-3 pairs outside that bound" below: 3 on k13075, 1 on k13091, 3 on k13099).
  - Those are the pairs build 3's top K was there to catch: predicted low, but above the threshold.
  - Now the chosen set always holds build 3's. The threshold route only widens (a screen value is never above its prediction), the best-singles route is unchanged, and the top K by prediction is build 3's own, in build 3's order.
- *The start.* A chosen pair's fit (8 Jacobians, as before) starts from the point that gave its screen value: the Gauss-Newton point, as in build 3, or the scan's best point.
- *A pair whose union point cannot be evaluated.* Build 3 dropped it without a record. It now keeps its scan. A pair with neither number is listed in `pair_screen.not_evaluated`. Pairs that are not formed (two sensor faults on one tag) are unchanged.
- *Records.* `screened` keeps `pred_chi2` (the Gauss-Newton prediction) and adds `scan_chi2` and `screen_chi2`. The new `pair_screen` record lists every pair in rank order with both numbers, the scan's point, the start, why the pair was chosen and whether it was fitted (§10.6). The log line of each pair fit gives both numbers too.
- *A second pair stage starts a fresh record.* `decide --pairs all` on a draw whose pair rule already ran the stage runs it again with every pair. Build 3 left the first run's `screened` list in place, so it listed pairs that were then fitted. Now each run of the stage writes its own list.

**The speed-ups.**
- *A (batched Jacobians).* On a station with the switch on, a pair's scan points go through one stacked station solve, the entry point the Jacobians use (`Problem.call_many`). With the switch off, each point is its own `simulate_station` call. The numbers are the same bits either way (test below). If the stacked call raises (for example when the first point fails before any residual size is known), the points are evaluated one by one, as with the switch off. `cost.batch_calls` now counts these stacked scans as well as the Jacobians.
- *B (short singles).* Unchanged. The screen still refuses to run while a single stopped after its short round has not been resumed.

**What does not change.** When the pair stage does not run, nothing runs that build 3 did not run, and decision.json has no `pair_screen`. When it runs, the Gauss-Newton predictions, S, the threshold's form, K, the 4-best-singles rule and build 3's top K are build 3's, so every pair build 3 fitted is fitted. Pairs are added, and starts move to the scan's point, only where a scan is lower than its pair's prediction. Where no scan is, every screen value is its prediction, and the chosen set, the starts and the fits are build 3's. (Before the review this did not hold: the top K by screen value could push out pairs that build 3 fitted.)

**The optional item, not built:** "a pair predicted at exactly its better single's χ² does not take a top-K slot ahead of pairs with a gain".
- With the scan, every pair of the best single whose other fault has its no-fault value on the grid gets a screen value at most the best single's χ². So it is inside the threshold anyway.
- The top K adds a pair only when fewer than K pairs lie inside the threshold. That needs fewer than K + 1 such partners of the best single. The pair-stage draws seen have 11-13 fault names.
- So on the draws seen the item changes nothing. Built, it would also need a tolerance for "exactly", a new constant to freeze. It is listed in §19 for the owner.
- Build 3's top K by prediction, kept at review, can still give a slot to such a pair, as it did in build 3. On k13099 two of its six were (a sensor fault with the trim, predicted at the trim single's χ²), but both lie inside the threshold anyway, so they cost no extra fit.

**A cost the proposal did not count.** RESULTS §6.1 costed F1 as the scan's evaluations only: about +25 to +50 CPU-s per draw with a pair stage. But the scan also brings more pairs inside the threshold. Every pair whose better single lies within ln 10 + S of the best now has a screen value at most that single's χ², so it is fitted with 8 Jacobians. In build 3 many of these had a Gauss-Newton prediction above the threshold.
- *Estimate from the saved build-3 records* (singles' χ² and the logged predictions only; a lower bound on the pairs F1 fits):

| Draw | Pairs fitted, build 3 | Under F1, at least | Of these, new | Build-3 pairs outside that bound | Build 3: pair-stage CPU-s (per fit) |
|---|---|---|---|---|---|
| k13075 | 12 | 12 | 3 | 3 | 319 (27) |
| k13083 | 9 | 12 | 3 | 0 | 164 (18) |
| k13091 | 12 | 11 | 0 | 1 | 71 (6) |
| k13099 | 12 | 13 | 4 | 3 | 110 (9) |
| k13115 | 9 | 20 | 11 | 0 | 122 (14) |

- The last but one column counts build 3's top-K pairs that lay outside the threshold. Under F1 as first built, the top K fell inside the threshold, so they dropped out unless their own scan brought them in. With build 3's top K kept (added at review), they are fitted again: about 3 more pair fits on k13075 (about +80 CPU-s at 27 per fit), 1 on k13091 (+6) and 3 on k13099 (+27); none on k13083 and k13115. The pairs fitted then number at least 15, 12, 12, 16 and 20.
- On k13099 the run below found 13, 4 and 3, as estimated.
- On k13115 that is about 11 more pair fits, about +150 CPU-s (about +32 % of that draw). On the other four the count stays within ±3.
- On k13099 the three new pairs besides the gold show no gain in their scan: the minimum is the no-fault point, that is, the trim single itself. On k13115 this is not measured. Whether a pair with no gain should be fitted at all is a design choice for the owner (§19). The gold pairs of k13075 and k13099 do show a gain, so leaving such pairs out would not undo F1 there.

**Evidence.**
- *Tests* (`tests/test_avmin.py`):
  - `test_the_pair_screen_value_is_an_evaluated_chi2` (fast, dev ops-f3-004 at every fourth row, 5 singles, 10 pairs). Every pair's screen value is min(prediction, scan). The scan is at most the lower of its two singles' χ² (to 1e-9 relative). The value is scanned at the better single's optimum, with 7 points, or 1 for a sensor fault. The start follows whichever number is lower. A prediction spoiled the way k13075's and k13099's were (150 × too high) no longer screens its pair out: the pair is chosen by the threshold, from the scan's point. A prediction below every evaluated point stays the screen value, and its pair starts from the Gauss-Newton point. Each fit starts exactly at its point: re-evaluated there, the scan's point gives the scan's χ² bit for bit. `screened` lists exactly the pairs not fitted, with both numbers. A second pair stage with every pair starts a fresh record.
  - `test_the_pair_screen_still_fits_every_pair_build_3_fitted` (fast; added at review; a stand-in search with scripted predictions and scans). 14 of 15 pairs lie inside the threshold by their scan; the one outside has the lowest prediction of all. It is still fitted, chosen by `top_k_gauss_newton` only, from the Gauss-Newton point. Build 3's choice, computed from the same predictions, is inside the chosen set. The test above also checks `top_k_gauss_newton` on every pair. Both failed before the route was added.
  - `test_the_pair_scan_goes_through_the_stacked_solve_and_changes_no_number` (fast). With speed-up A on, there is one stacked call per pair with more than one point. With it off, there are none. The screen record, the choice and every start are the same bits either way. The solves are the same, only split differently.
  - `test_the_pair_screen_keeps_the_gold_pair_on_the_fresh_r1_draws` (slow; skipped when the fresh-block bundles are absent). None, the singles and stage B run as decide runs them, both speed-ups on. Then the screen runs alone, with no pair fit. The gold pair must be chosen by the threshold, with its value from the scan, and below every single. k13099 costs about 100 CPU-s. k13075 costs about 500 CPU-s (its singles alone took about 420 s): written, not run.
- *k13099, run once* (the slow test above; idle priority, BLAS 1 thread, 102 s wall, the search 101 CPU-s). **The gold pair is chosen.**
  - The gold pair `blocked_suction_strainer@P1+wrong_impeller_or_trim@P1` now ranks **1st of 66**, against 7th in build 3.
  - Its screen value is 359,364.4 from the scan: the strainer at 1.0 m at the trim single's optimum. That is the value the R1 diagnosis found, so its fit starts from the diagnosis's point. From there the diagnosis fitted χ² 20,090 in the pair stage's 8 Jacobians, stopped on its budget (χ²_ν 1.139; strainer 1.496, trim 6.25), against a gold of 1.5 ± 0.3 and 6.09 ± 1.
  - Its Gauss-Newton prediction is build 3's to the last digit (4,488,938.769).
  - It is chosen by the threshold (1,541,622) and is far below the best single (the trim, 1,401,447.5).
  - 13 of 66 pairs are chosen, against 12 in build 3. New: the gold pair and the trim with a leak, with pipe scaling and with the throttled valve. Gone: three top-K pairs with air entrainment that lay outside the threshold.
  - With build 3's top K kept (added at review, after this run), those three come back: 16 of 66. This is derived from the run's record and build 3's log (the Gauss-Newton predictions are build 3's to the last digit); the screen was not rerun.
  - The screen took 24 CPU-s (66 predictions and 282 scan evaluations). The proposal expected +25 to +50.
  - Pairs were not fitted, so the decision itself is not measured here. RESULTS §4.1 expects a likely ACCEPT from this start.

**Not done.**
- Other limits of the pair stage are unchanged: each fault name enters with its best host and variant only (§8), and each chosen pair gets one fit from one start.
- The scan uses one direction, the better single's optimum, as proposed. The R1 diagnosis also scanned from the worse single's optimum. On k13099 the gold pair's minimum came from the better single.
- Whole decide runs on the affected draws (RESULTS §6.2) wait for the owner's go-ahead.

#### F2: a single that passes the fit check is never dropped by the refinement screen

**The defect** (RESULTS §4.2). k13064 is a 2-pump station with P1 on a drive; the gold is a trim of 5.388 % on P1.
- The trim single passed the fit check (χ² 24,707.9, χ²_ν 1.095) but stopped on its stage-A budget.
- Stage B refines only the unconverged singles within ln 10 + S of the best: here 22,247.7 + 4.6 + 2,249.8 = 24,502.1. The trim lay 206 outside. So it got no refinement, no second start and no boundary refit, and no trim world reached the class table.
- The best world was air entrainment at 2.49 %, below its 3 % minimum, so it was graded no fault: R2a, labelled "interior witness" at the time ("sub-minimum excluded" in today's words).
- The reviewer's continuation, 8 Jacobians at a time from inputs AV-min can see, gave 25,969.5, then 21,994.9, then a converged 21,959.0 at 4.156 %. That is below the air world.

**What changed** (`fit/search.py`: `passing_outside_screen`, `refine_passing`, `second_start`, `passing_kept`, `F2_RULE`, `F2_JAC`, `F2_ROUNDS`; `fit/classes.py`: `boundary_refits(..., keep)`; `decide/pipeline.py`).
- *Which singles.* Before stage B, every single whose stage-A record passes the fit check and lies outside stage B's screen.
  - The fit check is read as the pair rule reads it: total χ²_ν ≤ T_fit.
  - The screen is build 3's: ln 10 + S above the best of none, the singles and none with the UV fault.
- *Refinement until it converges.* If such a single has not converged, it is refined in rounds of 8 Jacobians (`F2_JAC`, stage B's budget).
  - Each round starts where the last one ended: its point and its last Jacobian. That holds even when the last round fitted worse. On k13064 the first round did (the as-built was projected back onto ISO 9906 2B), and the next two went on to the converged fit. Restarting from the best point instead would only repeat the first round.
  - The rounds stop when a round stops for any reason other than its Jacobian budget (converged, or no decrease at a fresh Jacobian), when a round changes the χ² by less than 0.02 (it stalled), or after 4 rounds (`F2_ROUNDS`).
  - The stall stop was added after a probe on k13072 (below). There the air single's as-built was projected back onto 2B to the same point every round: 24,650.610, .619, .620, .620, at 18 CPU-s a round. 0.02 is the LM's own convergence threshold (`fit/lm.py`, `CONV_DCHI2`), not a new number.
- *Its record* is the lowest χ² of stage A and the rounds, as stage B keeps the better of its two. Rounds that are not kept leave no record in `hypotheses`, as stage B's worse refits do not. The kept record's note gives the number of rounds and which one was kept. If the CPU budget runs out between rounds (R4), the lowest record so far stays in `hypotheses`.
- *A second start of its own.* One Latin-hypercube start (6 Jacobians), as the three best singles inside the screen get.
  - Those three are chosen as build 3 chose them: after stage B, before F2's rounds (changed at the review of build 4). So a refined single never takes one of their places, and every other single keeps the second start build 3 gave it.
  - Before the review, the three were chosen after F2's rounds, inside a screen around the best as F2 had lowered it. On k13064 the trim then took one of the three, and a single near the old screen's edge could have lost its second start. None was there: every other single lay at 3.36 million or more. The numbers in this section are the same either way; only the order of the fits and the label `by` change.
- *Its boundary refit.* The class stage gives each such single its boundary refit, whatever its distance from the best. A refit made only for this reason says so in its note.
- *The class stage and the full pass read the best as F2 left it.* Their screens (ln 10 + S around the best candidate) move with it. That is how the refined trim reaches the class table on k13064, as the best world, with its tie. A class within ln 10 + S of build 3's best but not of the new one then gets no boundary refit and does not enter the full pass: it lies more than ln 10 + S behind a world AV-min found.
- *The full-resolution pass keeps its own rule:* the best world and every class-best within ln 10 + S of it. A refined single that is still far from the best does not enter it.
  - A class more than ln 10 + S above the best cannot matter for R3, whose widest margin is ln 10, unless the pass's 4 Jacobians lowered it by more than S.
  - Adding it would give some ACCEPTs a "nearest other class" thousands of χ² away, with an indeterminate kind and a flag.
- *Records.* decision.json gains `passing_singles` (§10.6). The log names each such single, how far outside the screen it lay, and each round.

**The speed-ups.**
- *A (batched Jacobians).* F2's rounds are ordinary fits, so on a station their Jacobians go through the stacked solve. The rounds are the same bits with A on and off (test below).
- *B (short singles).*
  - F2 reads the singles' records after the short round. A paused single whose short-round χ² already passes the fit check always goes on, because its extrapolated χ² can only be lower. So B never stops a single that already passes after its short round. This is a property of B's rule, unchanged since build 3, and it follows from the rule's algebra. A test checks it on 200 random cases, but that test is not evidence about F2 and could not fail through it.
  - The other direction is B's known risk, and no test covers it: a single that B stops, because its projected χ² misses the fit check, but that would have passed by the end of its stage A. With B on it is then not on F2's list; with B off it is. B's "fit check" criterion (go on when the projection passes) narrows this risk but does not remove it. The only evidence is the 10 saved B-off draws (next bullet).
  - On the 10 fresh-block draws run with B off (§17g, RESULTS §4.5), the saved records give the same passing singles, and the same singles outside the screen, with B on and off: k13064's trim and k13114's air.
  - One edge is not covered. A stopped single whose record passes only after its as-built is projected onto 2B and evaluated would be refined from its short-round point, not from its stage-A end. It has not been seen.

**F1 and F2.**
- F2 acts only when a single passes the fit check. With a parsimony sentence, a passing single switches the pair stage off. So F1's pair screen and F2 never act on the same draw.
- Without a parsimony sentence, or with `--pairs all`, the pair stage runs after F2. Its screen takes each fault name's best single as it stands, F2's refined world included, and the best that F2 lowered (test below). So do the class stage's boundary-refit screen and the full pass (above). Only the three second starts are chosen before F2's rounds.
- F2 cannot change the pair rule: it refines only singles that already pass, and it keeps the lowest χ².

**What does not change.** When no passing single lies outside stage B's screen, every fit, record and class-stage step is build 3's, and decision.json only gains `passing_singles`, with an empty `refined` list. A test runs build 3's `refine_competitive` (copied verbatim) beside the new one and compares every fit call, every record and every class-stage call. When such a single exists, the other singles' fits (stage B and the three second starts) are still build 3's; only F2's single gets more fits, and the later stages read the best as it then stands (a second test).

**Where F2 acts.** A scan of the saved build-3 records (the 20 fresh-block draws past the parser and the 12 development reruns) finds 4 of 32 draws with a passing single outside stage B's screen. On each, the search was run as decide runs it (both speed-ups on), but with only the singles that pass the fit check in build 3's record. Every other single there lies far outside every screen (on k13064 at χ² ≥ 3.36 million; on the others at least 1.4 times the screen), so it changes neither the best, S, a screen, the pair rule nor the class stage. Each run reproduced build 3's stage-A records and short-round best exactly. Then came the class stage and the full pass (wide setting only). No gold was read, and the rules were not run.

| Draw | Build 3 | Passing singles outside the screen (how far) | F2's rounds | Class table, wide, ticket reading | What the rules should give |
|---|---|---|---|---|---|
| k13064 | REJECT R2a (interior witness; "sub-minimum excluded" in today's words) | trim@P1 (206) | 3: 25,969.5; 21,994.9; 21,959.0, converged at 4.156 % | trim 21,959.0, now the best; no fault +0.931 (the trim's boundary refit at 3.9999 %, stopped on its budget, so an upper bound); air entrainment +306.7 | R2b (4.156 against 5.388 ± 1) and R3, a twin tie (0.931 ≤ ln 3). As RESULTS §4.2 expected. Still a REJECT |
| k13072 | ACCEPT; no other class in the pass | worn@P1 (43), air@P1 (5,905) | worn: 1 round, converged at 17,658.4 (1,135 lower), 4.26 %; air: 2 rounds, stalled at 24,650.6 | check valve 17,011.8 (unchanged); no fault +646.5 (the worn world, below its 5 % minimum); worn pump +679.7 (its boundary refit at 5.02 %) | ACCEPT stays. The nearest other class is now measured, at +646.5 (indeterminate: the best stopped on its budget) |
| k13032 (development) | ACCEPT | worn@P1 (1,757), air@P1 (1,583), both converged | none needed; second starts did not improve | unchanged: check valve only | ACCEPT stays |
| k13114 | REJECT R2b | air@TP1 (4,212) | 1 round, worse (no decrease at a fresh Jacobian); its second start lowered it to 22,017.8 | unchanged: worn pump only | R2b stays |

- On k13064 the trim's threshold twin at 3.9999 % (the free fit with only the trim moved) gave 25,080.0. So the tie comes from the boundary refit, which F2 now makes.
- The boundary refits of the four singles that stayed far cannot reach the class table: k13072's air (496,249.0), k13114's air (541,530.9), and k13032's air (23,847.0) and worn pump (24,261.2) against a best of 20,189.6. They are made because the proposal asks for them.

**Cost.**
- *Measured,* the refine stage (stage B, F2 and the second starts) against build 3's record of the same draw:

| Draw | Build 3, CPU-s | With F2 | Of which F2's rounds |
|---|---|---|---|
| k13064 | 21 | 92-107 | 57-67 (3 rounds, 562 simulations; three runs) |
| k13072 | 34 | 115 | 16 (worn) + 36 (air) |
| k13032 | 31 | 72 | 0 (two second starts and their records) |
| k13114 | 41 | 75 | 16 |

- *Not measured:* F2's boundary refits (6 Jacobians each, about 10-15 CPU-s on these draws) and the full-pass and narrow refits (4 Jacobians each) of worlds that now enter the pass (2 on k13064, 2 on k13072).
- *Estimate per draw:* about +100 CPU-s on k13064 (457, so +22 %), +115 on k13072 (171, +65 %), +60 on k13032 (224, +27 %) and +45 on k13114 (215, +21 %). That is about 320 CPU-s on the 32 draws, all of it on these 4.
- RESULTS §6.1 expected about 24 more Jacobians on k13064 (three rounds of 8). The measured rounds took 57-67 CPU-s.

**Evidence.**
- *Tests* (`tests/test_avmin.py`):
  - `test_a_passing_single_outside_the_refinement_screen_is_refined_and_gets_its_boundary_refit` (fast; a real Search on a stand-in station with simulated fits). Only the passing singles outside the screen are refined. Each round starts at the last round's point and Jacobian, also after a worse round. The lowest record is kept, and only it stays in `hypotheses`. A converged one gets no round. Both get their own second start, also the one that is now the best. The failing single outside the screen is left alone. Both get their boundary refit, the far one with its F2 note. The far one does not enter the full pass. The `passing_singles` record survives a JSON round trip.
  - `test_f2_rounds_stop_at_convergence_another_stop_a_stall_or_the_cap` (fast; 4 cases). It also checks that when every round is worse, the stage-A record stays, once.
  - `test_f2_keeps_the_single_on_record_when_the_cpu_budget_runs_out` (fast).
  - `test_without_a_passing_single_outside_the_screen_the_search_is_build_3s` (fast). Build 3's `refine_competitive`, copied verbatim, against the new one, through the class stage and the full pass: the same fit calls, records and singles.
  - `test_the_short_round_never_stops_a_single_that_passes_the_fit_check` (fast; a property check of B's rule, unchanged since build 3, on 200 random cases; not evidence for F2, above).
  - `test_f2_leaves_the_other_singles_second_starts_as_build_3_chose_them` (fast; added at review). F2's rounds lower the best so far that a single near the old screen's edge falls outside a screen around the new best. The three second starts are still build 3's, that single keeps its second start, the refined single gets its own, and every fit of the other singles is build 3's. It failed before the change.
  - `test_f2_and_the_pair_stage` (fast). With a parsimony sentence F2 means no pair stage. Without one, the pair screen reads F2's refined single and the lowered best.
  - `test_f2_rounds_on_a_station_follow_the_last_round` (about 30 CPU-s; real fits on dev ops-f3-004 at every fourth row, with short budgets). The first round starts at the stage-A record and its Jacobian, and each later round at the last round's point and Jacobian. The kept record is the lowest. Speed-up A on and off give the same bits. The run covers a stop on "no decrease at a fresh Jacobian" and a stop at the cap.
  - `test_f2_brings_the_trim_class_into_the_class_table_on_k13064` (slow; skipped when the fresh-block bundles are absent). The reduced run above. It must reproduce build 3's stage A, refine the trim to convergence below the air world, make its boundary refit, and put the trim's class in the class table. Run three times, the last on the final code: the same numbers each time, and 236-259 CPU-s of search.
- *Also run:* the checks on the final code, at the end of this section.

**Not done.**
- Whole decide runs on k13064, k13072, k13114 and the development draw k13032 (RESULTS §6.2) wait for the owner's go-ahead. The reduced runs leave out the narrow reading, the leak check and the far singles.
- **A narrower reading than the approved text; the owner should confirm it before the reruns.** RESULTS §6.1 says: "Every single with χ²_ν ≤ T_fit goes on: refinement until it converges (not a single 8-Jacobian pass), a second start, and the boundary refit of its class." Build 4 does this only for the passing singles outside stage B's screen.
  - Inside the screen, a passing single that has not converged still gets stage B's one 8-Jacobian pass, a second start only if it is among the three best, and a boundary refit only if its class lies within ln 10 + S of the best. So a k13064-like cut-off can still leave its class out of the table, at the class stage, when the best falls.
  - Why the narrower reading: the proposal's title ("never dropped by the refinement screen"), its unit test ("a passing single outside the screen"), its cost (about 24 Jacobians, on k13064) and its expected effect all concern singles outside the screen.
  - The wider reading would refine the best single of most draws (14 of the fresh block's 20 best worlds stopped on their budget) by up to 3 more rounds of 8 Jacobians. It would change those fits and add CPU on most draws. None of that has been measured.
  - Listed in §19, F2's scope (a).
- The boundary refit of a protected single that stays far from the best cannot reach the class table (above). Whether to make it only when the single ends within the screen is listed in §19.

#### F3: narrow refits from two starts, in rounds, and a narrow reading that is not graded when a refit stopped far above its wide world

**The defect** (RESULTS §4.5). Build 3 refitted each world of the full pass inside the narrow boxes from one start, the wide world clipped into the narrow box, with 4 Jacobians. Where the wide world sits on wide-only values (DOL frequency −0.5 Hz, u_main 1.3, roughness 0.25), that start is poor. The narrow best lay far above narrow worlds that exist:
- k13104: 28,887 (χ²_ν 2.91) against 10,011.5;
- k13083: the gold class's world stopped at 49,256, so the wrong class won the narrow reading;
- k13114: 12,956 against 12,908.8.

Those narrow worlds were found from starts at the truth, which AV-min cannot use.

**What the probes showed first** (agent-visible inputs only: the bundle through AV-min's parser, and the wide worlds build 3 saved in decision.json; scripts in `D:/worldparts-data/avmin/scratch/build4-f3/`: `narprobe*.py`, `f3_probe.py`, the record scans `f3_scan*.py` and `f3_flag_scan.py`):
- *k13104: more Jacobians in one fit do not help.* The clipped start is at 1,536,587. The fit stops after 2 Jacobians at 12,329 ("no decrease at a fresh Jacobian") with P2's as-built just outside ISO 9906 2B. The projection onto 2B jumps to 57,651. The refit inside the shrunk box (each as-built parameter held between the catalogue and the projected point) reaches 28,887 with 4 Jacobians and 27,834 with 12. A narrow refit with a budget of 8 or 12 gives the same 28,886.7, because the first fit stops before its budget.
- *A new fit from where the last one ended does help,* because it searches the whole narrow box again: from the clipped start, rounds of 4 Jacobians gave 28,886.7, 37,015.2, 10,030.7, 10,038.0.
- *k13083: the centre start fixes the gold class's world:* 10,662.4 in its first round, against 49,255.8.
- *k13114: rounds from the clipped start help:* 12,956.0, then 12,930.9.

**What changed** (`fit/search.py`: `narrow_pass`, `narrow_could_matter`, `_narrow_f3`, `narrow_centre`, `NARROW_RULE`, `NARROW_JAC`, `NARROW_ROUNDS`, `NARROW_FAR`; `decide/pipeline.py`: `full_pass`, `rules`, `narrow_unresolved`; `fit/classes.py`: `in_reading`, a twin's `twin_of`, and `threshold_twins`'s `log`; `decide/report.py`; `research/avmin_harness.py`: `summarize`).
- *Build 3's refit first.* Every world of the full pass gets build 3's narrow refit, unchanged.
- *The comparison.* The narrow box lies inside the wide box, so a narrow world can fit better than its wide world only where the wide search stopped short. Each narrow refit is compared with the wide world it came from. "Far above" means more than ln 10 above it (`NARROW_FAR`, the widest margin AV-min reports; no new number).
- *When F3 acts.* On a refit that ends far above its wide world, if the world could change a narrow reading. That means: lowered by its gap, one of its candidates, or one of its threshold twins' candidates, would come within ln 10 of the best of the ticket or the labeller reading, as the narrow refits stand. Worlds are taken in order of their wide χ². This is the test under which an unresolved world keeps a reading from being graded (below). The readings' bests in F3's test leave the twins out and only fall as F3 goes on. So a world F3 leaves alone can never keep a reading from being graded.
  - *Threshold twins* (added at the review of build 4). A narrow twin carries the gap of the world it was made from, and the not-graded test takes it as one of that world's candidates. F3's first test took the world's own candidates only. So a world F3 called "cannot matter", and never refitted, could still keep a reading from being graded through its twin. Two routes: a twin that fits below its unconverged source; and the present-side twin of a world whose fault lies just below its minimum (the world is outside the labeller reading, its twin is inside it).
  - Now, when a far world's own candidates cannot matter, its twins are evaluated from it, as the full pass will make them, and judged with its gap. That is one evaluation per twin, no fit, off the record (`twin_check` in `narrow_refits`). `matters_by` says which route made F3 act. How often the twin route acts on real draws was not counted: it needs a far world with a fault within 10 % of its minimum whose twin matters while the world itself does not.
  - A first draft compared each world with the lowest narrow χ² over all worlds. On k13062 that skipped the labeller reading's best: the no-fault world, 35.3 above its wide world. The ticket reading's best there is a sensor world below its minimum, which the labeller reading leaves out. A test covers this case.
- *The centre start.* Every nuisance of the narrow world at its documented centre: as-built at the catalogue curve, roughness and minor-loss factors 1, biases and held levels 0, DOL frequency 0, filter share and deposit terms at their start values. The fault parameters are the wide world's. 4 Jacobians.
- *Rounds.* The lower of the two first fits goes on in rounds of 4 Jacobians (`NARROW_JAC`), each from the last round's point and its Jacobian, as F2's rounds do. The rounds stop when a round:
  - stops for any reason other than its budget (converged, or no decrease at a fresh Jacobian);
  - stalls (changes the χ² by less than 0.02, the LM's own threshold);
  - ends within ln 10 of its wide world;
  - or after 4 rounds in all (`NARROW_ROUNDS`).

  So a world gets at most 5 narrow fits (20 Jacobians), against 1 fit (4 Jacobians) in build 3. The ISO 9906 2B projection inside each fit is as before.
- *The record.* The narrow world is the lowest χ² of the two starts and the rounds. It takes build 3's place in `hypotheses`, with a note. The other fits leave no record there, as F2's rounds do not; `narrow_refits` lists them all (§10.6).
- *Unresolved.* A narrow world that did not converge and still lies more than ln 10 above its wide world. AV-min cannot tell a narrow box that costs that much from a refit that stopped short. A converged refit far above its wide world gets the centre start (a converged fit can sit at a box edge), but it is not unresolved.
- *Not graded.* A narrow reading is not graded when an unresolved world could change it (the condition above, on the reading's own candidates). A threshold twin carries the gap of the world it was made from.
  - The reading's `grade` then has `correct: null` and the reason. The reading gains `graded: false` and `unresolved` (the worlds, their gaps and stops), and a flag says so.
  - R1 and R3 are still computed and reported.
  - Every narrow reading also has `refit`: its best world against its wide world.
- *The primary (wide) reading and the decision do not change.*

**How "a feasible narrow point" is read.** RESULTS §6.1 asks not to grade "a narrow reading whose refit stopped far above a feasible narrow point".
- AV-min has no narrow point of its own to compare with: the narrow worlds the diagnosis found came from starts at the truth.
- The one comparison it can make is with the wide world the refit came from. That world is not itself a narrow point, but the narrow box lies inside the wide box.
- On the three draws of RESULTS §4.5, the narrow worlds that exist lay within 1 χ² of the wide world, or below it: k13104 −0.3, k13083 +0.7, k13114 −26.7.
- An alternative (comparing the two starts' ends) is listed in §19.

**The speed-ups.**
- *A (batched Jacobians).* Narrow refits are ordinary fits, so on a station their Jacobians go through the stacked solve. The centre start and the rounds are the same bits with A on and off (test below).
- *B (short singles).* It does not touch the narrow pass.

**What does not change.** A world whose build-3 narrow refit ends within ln 10 of its wide world, or that cannot change a narrow reading, keeps build 3's refit and record exactly, and no other fit is made (test below). For a far world that cannot, its threshold twins are evaluated once each, off the record. decision.json gains `narrow_refits`, and each narrow reading gains `refit`, `unresolved` and `graded` (and `magnitude_kind`, F4).

**Where F3 acts, and what it gives.**
- *Scan of the saved build-3 records* (the 20 fresh-block draws past the parser and the 12 development reruns; 61 narrow worlds):
  - 43 narrow refits end more than ln 10 above their wide world; 36 of them are unresolved;
  - on build 3's own values, before any F3 fit, 18 of the 32 narrow readings would not be graded. 11 of those 18 were narrow accepts.
- *F3 run on 7 of those draws,* from the wide worlds build 3 saved (the best and the nearest other class of each wide reading), both speed-ups on. On all 7 the narrow reading would have been ungraded on build 3's values.

| Draw | World | Wide χ² | Build 3's narrow refit | Centre start; start that went on; rounds | Kept (gap) | Unresolved | Narrow readings |
|---|---|---|---|---|---|---|---|
| k13104 | trim@P1 | 10,011.8 | 28,886.7 | 36,453.0; clipped; 37,015.2, 10,030.7, 10,038.0 | 10,030.7 (+18.9) | yes | not graded |
| k13083 | pipe scaling + trim (the gold's class) | 10,648.9 | 49,255.8 (no decrease) | 10,662.4; centre; 10,661.7, 10,661.6 (stalled) | 10,661.6 (+12.7) | yes | not graded; the gold's class now leads |
| | throttled valve + trim | 10,655.0 | 10,698.3 | 10,754.5; clipped; 10,698.1, 10,697.0, 10,696.5 | 10,696.5 (+41.5) | yes | |
| k13114 | worn@TP1 | 12,935.5 | 12,956.0 | 12,973.9; clipped; 12,930.9 | 12,930.9 (−4.5) | no | graded: worn 9.47 against 11.30 ± 1, R2b |
| k13088 | trim@P1 | 8,281.1 | 8,297.9 (no decrease) | 8,320.0; clipped; no round (its stop is not the budget) | 8,297.9 (+16.8) | yes | not graded (build 3: narrow accepts) |
| k13115 | check valve@P2 + worn@P1 | 12,163.3 | 12,171.7 | 12,180.5; clipped; 12,171.6, 12,169.9 (converged) | 12,169.9 (+6.6, converged) | no | graded: accepts, as in build 3 |
| k13107 | throttled valve | 19,614.7 | 19,962.6 | 19,663.4; centre; 19,621.4, 19,616.0 | 19,616.0 (+1.3) | no | graded |
| k13062 | FT-002 offset | 15,573.5 | 15,581.3 | 15,667.0; clipped; 15,573.1 | 15,573.1 (−0.4) | no | both graded |
| | no fault | 15,583.8 | 15,619.1 | 15,673.3; clipped; 15,618.0, 15,582.4 | 15,582.4 (−1.4) | no | |

- After F3, 4 of these 7 narrow readings are graded and 3 are not.
- The centre start went on in 2 of the 9 worlds (k13083's gold-class world, k13107). Rounds from the clipped start resolved 4 more.
- On k13104 the narrow world drops from 28,886.7 to 10,030.7 but stays 18.9 above its wide world: RESULTS §6.1's regression ("within a few χ² of 10,011.5 or flagged") is met by the flag.
- On k13088 the refit stopped with "no decrease at a fresh Jacobian", 16.8 above its wide world. The centre start was worse, and rounds do not follow that stop. Whether the narrow box costs 16.8 there is unknown, so the reading is not graded.

**Cost.**
- *Measured,* the narrow pass on the worlds run above (CPU-s, F3 included, against build 3's narrow refits of the same draw): k13104 about 55 (10); k13083 47 for its two near worlds (build 3: 34 for its four); k13114 76 (24); k13088 14 (13); k13115 45 (17); k13107 45 (10); k13062 about 140 (37).
- On these 7 draws F3 added about 300 CPU-s to the 2,964 that build 3 spent on them (about +10 %). Per world it acted on, F3 cost 1.5 to 5 times build 3's narrow refit.
- *Estimate per run:* F3 makes up to 4 more narrow fits for each world it acts on. On the 32 saved records it would act on about 28 worlds on 21 draws, whose build-3 narrow refits took about 310 CPU-s. That gives about +500 to +1,500 CPU-s on 12,648 (+4 to +12 %; about +10 % at the ratio measured above), most of it on trains, whose narrow fits are slow.
- This is for a reading that does not decide.
- *The twin check* (added at review) costs one evaluation per threshold twin of a far world whose own candidates cannot matter: seconds per draw. A world it brings in costs what any world F3 acts on costs.

**Evidence.**
- *Tests* (`tests/test_avmin.py`):
  - `test_f3_the_narrow_refit_also_starts_from_the_narrow_box_centre` (fast; real `Search.fit`, Problem and LM on an analytic stand-in world). The wide optimum sits on wide-only values (DOL frequency −0.5, u_main 1.3). Build 3's refit converges at the narrow box's edge, 37 above its wide world. The centre start reaches the narrow optimum (χ² 1.0) and is kept, in build 3's place. A world whose build-3 refit ends within ln 10 of its wide world gets build 3's refit, bit for bit, and no other fit.
  - `test_f3_rounds_records_and_a_narrow_reading_that_is_not_graded` (fast; a real Search, full pass and rules on a stand-in station with scripted refits). The order of the fits, both starts' points, each round's start and Jacobian, the kept world in build 3's place, a world within ln 10 and a world that cannot matter left alone, both narrow readings not graded (`correct: null`, `graded: false`, the flag, the twin's gap), the wide reading untouched, decision.md, and a JSON round trip.
  - `test_f3_rounds_stop_and_resolved_readings_are_graded` (fast; 4 cases): the centre start resolves the world; a stall; another stop; a converged refit far above its wide world (the centre start runs; the reading is graded).
  - `test_f3_acts_on_a_world_that_matters_to_the_labeller_reading_only` (fast; the k13062 case). It fails under the first draft's rule.
  - `test_f3_judges_a_world_by_its_threshold_twins_too` (fast; 2 cases; added at review): a twin 5 below its source, which stopped 90 above its wide world; and the present-side twin, in the labeller reading, of a narrow world whose fault ends just below its minimum. In both, F3 acts through the twin, the centre start resolves the world and both narrow readings are graded. The twins evaluated for the test leave no record. Both cases failed before the change: F3 called the world "cannot matter" and the reading was then not graded because of it.
  - `test_harness_marks_a_narrow_reading_that_is_not_graded` (fast; added at review). The harness wrote a reading that is not graded as `ok` in `results.jsonl` and in summary.md's narrow column, because its grade's `kind` is null. It now writes `not graded`, and carries `graded` and `magnitude_kind` (§14). The research repo's scorer for the fresh block (`opsbench/pilots/results-avmin-fresh2-2026-10-10/score/tabulate2.py`, `narrow()`) has the opposite problem: it counts `correct: null` as wrong. It is outside this repository and was not changed.
  - `test_f3_keeps_the_narrow_world_on_record_when_the_cpu_budget_runs_out` (fast).
  - `test_f3_narrow_rounds_on_a_station_are_the_same_with_speed_up_a_on_and_off` (real fits on dev ops-f3-004, every fourth row, short budgets; about 30 CPU-s). The wide world's χ² is lowered by 10^6 so that F3 acts.
  - `test_f3_narrow_refits_of_the_saved_wide_worlds_on_the_fresh_block` (slow; k13104 and k13083; skipped when the bundles or the build-3 records are absent). k13104: the narrow world ends within ln 10 of 10,011.5 or is unresolved. k13083: the gold class's narrow world ends below the other one. Run on the final code: both pass, with the numbers in the table below, in 120 CPU-s for the two.

**Not done.**
- The ISO 9906 2B projection inside each fit is unchanged: a refit inside the shrunk box, 4 Jacobians. On k13104 it is what traps the refit. A narrow-only change, a fit inside the whole narrow box from the projected point, gave 10,012.5 in 4 Jacobians there, and its end was inside 2B. It would go beyond F3 as approved and change build 3's fits, so it is listed in §19.
- Whole decide runs on the affected draws (RESULTS §6.2) wait for the owner's go-ahead.

#### F4: an R2b reason carries the best world's stop

**The defect** (RESULTS §5.2, §6.1). 14 of the fresh block's 20 best worlds stopped on their budget, so their magnitudes are where the fit stopped. On k13114 and k13082, AV-min's best lay 26 and 44 above worlds found later. The R2b reason did not say so; only `dchi2_kind` said it, for the Δχ².

**What changed** (`decide/pipeline.py`: `rules`, `magnitude_kind`).
- An R2b reason now carries `best_stop`, `best_converged` and `magnitude_kind`. `magnitude_kind` uses `dchi2_kind`'s words: `exact` when the best world converged, `indeterminate (best stop: …)` otherwise.
- Every reading carries `magnitude_kind`.
- A flag repeats an R2b whose best world did not converge.
- Other reasons keep their two fields, `rule` and `detail`. The detail text is unchanged. No decision changes.
- *On the fresh block's six R2b* (RESULTS §4.3): k13083 and k13112 converged (`exact`); k13104, k13115, k13114 and k13082 stopped on their budget (`indeterminate (best stop: budget)`).

**Evidence.** `test_f4_an_r2b_reason_carries_the_best_worlds_stop` (fast): a budget-stopped R2b, a converged R2b, an ACCEPT whose best stopped, and an R2a; the fields, the flag, the unchanged decision and the unchanged R2a reason.

#### Checks on the final code (after the review of build 4)

All at idle priority, BLAS at 1 thread, one process at a time.
- `tests/test_avmin.py -m "not slow"`: 116 passed, 7 slow tests deselected (about 140 CPU-s). This includes the lint, import and isolation-audit tests, and every fast test of F1-F4.
- `tests/test_stationbatch.py`: 11 passed. `tests/test_labeller.py`: 29 passed.
- `ruff check` passes on every Python file the branch changes.
- Slow tests: `test_f2_brings_the_trim_class_into_the_class_table_on_k13064` passed again on the code with the review's F1 and F2 changes (about 250 CPU-s). The other slow tests (the pair screen on k13099 and k13075, the narrow refits on k13104 and k13083, and the two end-to-end isolation tests, each a whole decide) were not rerun after the review.
- No whole decide run was made. The reruns of RESULTS §6.2 wait for the owner's go-ahead.
- No switch turns F1-F4 off. The two speed-up switches (`--batch-jacobian`, `--short-singles`) are unchanged and still work. With speed-up A on and off, F1's scans and F2's and F3's rounds give the same bits (tests above). Speed-up B does not touch F3, F1 refuses to run while a single it stopped is not resumed, and for F2 see F2, "The speed-ups".

### 17i. Build 5 (2026-10-11)

On 2026-10-11 the owner approved build 5, proposed in `RESULTS-AVMIN-B4-GATE-2026-10-10.md` §3 (worldparts-research, `opsbench/pilots/`). It has two parts:
- **(a)** grade with the gate's own tolerance when it is known;
- **(b)** a reason of its own for a magnitude that cannot be pinned down from the agent's view.

Part (a) was built first (commit d7e016e), part (b) after it (commit 1a721fc, and the commit that adds this text). Nothing here is a reported result: the fresh block k13062-13121 is development data.

#### Why

- **The placeholder tol.** On census draws the harness graded magnitudes against a placeholder: the gate's A5.1 floor (`harness_tol_floor`). Those draws never went through the original gate, so the gate's own tol, max(3 SD, floor), was not known. Real tasks carry the gate's tol in their answer key.
- **The gate has now been run on two of the fresh block's seven R2b draws** (RESULTS-AVMIN-B4-GATE §1):
  - **k13104.** The gate admits the task, with a trim tol of 2.42 against the floor's 1.0. AV-min's R2b (trim 7.92 against 10.21, a miss of 2.29) was a false rejection.
  - **k13112.** The gate does not admit the task. Its screen finds the trim's exact 95 % profile interval too wide: W = 0.322 > 0.2. AV-min's rejection was right, but under a label (R2b) that does not say why. That is part (b)'s case.

#### Part (a): what changed

- **AV-min is unchanged.** Nothing under `agentview/` changed, so agentview_hash is build 4's, and a decision changes only through the gold it is handed.
- **The harness hands AV-min the gate's own tol** when a finished gate run of the same draw gives one (§14, "Build 5, part a: the gate's own tol"):
  - in the harness's `run` and in `avmin_calibrate`;
  - `tol_source: gate`, with the run recorded in the gold (§10.6) and in each `results.jsonl` row;
  - otherwise the floor, as before (`tol_source: harness_tol_floor`; R2b provisional);
  - a draw the gate does not admit keeps the floor, and the gate's verdict is recorded;
  - `--gate-run <run>` names a run; `--no-gate-tol` turns the lookup off.
- **A regrade tool** (`research/avmin_regrade.py`, §14) recomputes the grading of saved decisions under another tol without rerunning AV-min. Given the record's own gold, it must reproduce the record exactly, and each line says whether it does.

#### Part (a): evidence

*Tests* (`tests/test_avmin.py`, all fast). They were written first, and all 9 failed before the code existed.
- `test_gate_tol_lookup_takes_a_finished_gate_run_of_the_same_draw`. A full run is preferred to a tol-stage run. A run in progress (no `DONE.json`) or of another draw is not read. With the lookup off, the gold is the floor. The gold handed in is not changed.
- `test_gate_tol_needs_the_same_draw_and_an_explicit_run_must_be_it`. These runs are skipped, with the reason: a bundle file that differs; a run whose own identity checks failed; a gold value that differs; a pickle that differs. A named run is used for its own draw, also with the lookup off. A named run that is not finished, or not the draw, stops the run. A named run of another draw does not apply.
- `test_a_draw_the_gate_does_not_admit_keeps_the_floor_with_the_gates_verdict`. A screen rejection (tol stage or full) keeps the floor and records the verdict. A full gate that computed its tol and then rejects on an estimator rule gives its tol, with `admitted: false`. A no-fault gold only gains the verdict.
- `test_calibrate_and_harness_hand_avmin_the_gate_tol_and_record_it`. Through `avmin_calibrate`, the gold AV-min is handed carries the gate's tol, and the row records `tol_source`, `gate`, `gate_lookup` and `provisional_R2b: false`. `--no-gate-tol` gives the floor and `provisional_R2b: true`. `--gate-run` works with the lookup off. The harness's parser takes both options. A truth-file gold is never changed.
- `test_gate_tol_from_the_real_gate_runs_on_k13104_and_k13112` (skipped when the gate runs are absent). It uses the census bundles AV-min read. k13104 gets the full gate's tol, 2.4228. k13112 keeps the floor, with the screen's W rejection recorded.
- `test_regrade_is_the_rules_under_another_tol`. Six stand-in cases through the real `rules()`, each at four tols: an R2b from a stopped best with an unconverged competitor near; a converged R2b; R1 with R2b; R2b with R3; R2a; a pair with one magnitude off. Each record is reproduced under its own gold. Its regrade under each other tol equals `rules()` under that tol: grades, reasons with F4's fields, decision, flags and unlogged-input reading. When the R2b becomes correct, the REJECT becomes an ACCEPT, the R2b flag goes, and the "hidden R3" flag of an ACCEPT appears.
- `test_regrade_leaves_a_narrow_reading_that_is_not_graded` (F3's stand-in station). Narrow readings that are not graded stay so, and the regrade still equals `rules()`.
- `test_regrade_reproduces_the_saved_build4_records_and_flips_k13104_with_the_gates_tol` (skipped when absent). All 20 saved build-4 records are reproduced. k13104 under 2.4228 is ACCEPT.
- `test_regrade_writes_a_json_line_per_draw`. Covers the command line: a gate run named, explicit `--tol`, and the lookup.

*Reproduction on every saved record.* All 96 regradable decision.json files on disk from builds 1-4 are reproduced exactly under their own gold: calib-fresh-20261008 22, b2-rerun 12, calib-fresh2-20261010 30, b3-rerun 12, b4-fresh2 20. Another 18 have no readings (17 R0, 1 R4) and are not regradable. The regrade reads F4's fields only where the record has them, so records from before build 4 are reproduced too.

#### The regrade of build 4's fresh block (the check of the tool)

The run is regrade `b4-fresh2-gate-k13104-20261011`, under `D:/worldparts-data/avmin/regrade/`. It covers the 20 draws of `runs/b4-fresh2-20261010-k*`, with the gate run `full-20261010-k13104` named and the lookup off, so that nothing depends on gate runs still in progress.

- **20 of 20 records are reproduced** under their own gold.
- **k13104 changes as expected.**
  - Tol 2.4228: the full gate's own tol (accepted, 75 realisations, gate code bc70aa3, seqval d8cb15a3b28253f5), against a floor of 1.0.
  - The wide best's trim, 7.919 against 10.21, misses by 2.291. That is inside 2.4228.
  - wide/ticket and wide/labeller: R2b → correct.
  - Decision: REJECT → ACCEPT, with no reasons. The R2b flag goes.
  - The narrow readings stay not graded (F3). The unlogged-input reading stays REJECT, because the DOL frequency is profiled.
- **The other 19 do not change.** Each keeps its record's gold.
- **The same run with the lookup on** (regrade `b4-fresh2-gate-lookup-20261011`) gives the same lines.
  - The lookup chose `full-20261010-k13104` over `tol-20261010-k13104` by itself. The tol stage's own tol was 2.4209, from 50 realisations.
  - On k13112 it found `tol-20261010-k13112`, which gives no tol (screen rejection, W = 0.322). The floor stays, and the line records the gate's verdict.
  - `full-20261011-k13062`, in progress, was not read. A full gate run on k13082 (one of the provisional R2b) started after this regrade; once it finishes, the lookup will use it.
- **The fresh block's 20 supported draws, against the gate's tol where it is known:**
  - ACCEPT: 14, against 13.
  - R2b: 6, against 7. k13112 is a draw the gate does not admit. The other 5 are still provisional (floor tol): k13064 (with R3), k13075, k13082, k13114 and k13115.

#### Part (a): cost

- The regrade of the 20 draws: 3.9 CPU-s (4 s wall), nearly all of it reading the decision.json files. No fit is made.
- The lookup, per draw: one read of each finished gate run's summary.json, and the sha256 of two bundles of about 1 MB each. Well under a CPU-second.

#### Part (a): checks on its code

All at idle priority, BLAS at 1 thread, one process at a time.
- `tests/test_avmin.py -m "not slow"`: 125 passed (build 4's 116 and the 9 above), 7 slow tests deselected. About 210 CPU-s in the test process, 4 minutes wall. This includes the lint, import and isolation-audit tests.
- `ruff check` passes on every Python file the branch changes.
- The slow tests were not run: nothing they cover changed (`agentview/` is untouched).

#### Part (a): not done

- **No AV-min run was made for part (a).** It needs none: a saved decision is regraded instead.
- **The gate driver's gold check.** `gate_run.py` (outside this repository) checks that the gold it renders equals the gold in AV-min's decision.json. A decision made with a gate tol has a different gold (its tol, `tol_source`, `source` and `gate`), so the driver would stop on it.
  - This matters only if the gate is rerun on a draw against an AV-min run that already used the gate's tol.
  - Comparing names and values only would fix it.
  - The driver was not changed: gate runs that use it are in progress.
- **Draws the gate does not admit.** The harness keeps `provisional_R2b: true` on such a draw (k13112) and marks the gate's verdict beside it. Whether such a draw should be scored at all is listed in §19.

#### Part (b): why

- On k13112 the gate itself does not admit the task: at its screen the trim's exact 95 % profile interval spans W = 0.322 > DET_W = 0.2 (RESULTS-AVMIN-B4-GATE §1). AV-min rejected it as R2b, "the magnitude is wrong", when the reason is that it cannot be pinned down.
- So AV-min gets the gate's interval from its own model and agent-visible information only, and a reason of its own, R2m, checked before R2b (§9.7, §10.3).

#### Part (b): what changed

- **`agentview/fit/interval.py`** (new): the magnitude intervals (§9.7). The stage runs at step 7, before the gold is read.
- **`agentview/decide/grade.py`:** `grade(..., undetermined=...)`. A magnitude that is not determinable gives R2m and is not graded against the tol. Without intervals the grading is build 4's, field for field.
- **`agentview/decide/pipeline.py`:** the stage and the switch; `rules()` grades each profiled reading with its intervals; `r2_reasons` (R2a, R2m, R2b with F4's fields) and the interval flags, which the regrade tool now calls too.
- **`agentview/fit/project.py`:** a sensor-fault coefficient with equal bounds is pinned: the pinned column is subtracted and only the biases are fitted.
- **`agentview/fit/search.py`:** `_problem` and `_fit_done` take `fixed` (a parameter held at a value; also in the ISO 9906 2B refit). Without it every fit is build 4's.
- **`agentview/__main__.py`:** `decide --magnitude-interval on|off|both` (default on).
- **Harness, calibration tool and regrade tool** (§14).
- agentview_hash changes: the code under `agentview/` changed.

#### Part (b): how the search got its shape

Development on the saved best worlds of k13112 and k13104 (build 4's records, evaluated once in this run's world; no gold read). Scratch outputs: `D:/worldparts-data/avmin/scratch-b5/`.
1. **The gate's own search, copied.** A first step from the linearised profile at the best world (one Jacobian there), one LM fit of 4 Jacobians per point, regula falsi in √Δχ². On k13112 the linearised half-width was 22.75 in trim ratio, far outside the box (the trim column is almost a combination of the as-built pump's columns, so the linear profile is nearly flat). Regula falsi on a profile that is flat and then a wall made tiny steps. Both sides ran out of refits (`iv-k13112-v1.json`).
2. **A coarse first step and safeguarded steps.** The interval came out narrow, [7.13, 7.67] (W 0.033), and every refit had stopped on its budget (`iv-k13112-v2.json`).
3. **The refits checked.** Refits at fixed trims, continued in rounds of 8 Jacobians to convergence (a development script): at trim 8.27, 14.9 above the best world after one round, 0.08 below it after two and 0.13 below after three; at the gold's 9.515, 6.8 above after one round and 0.41 below after four (converged). So k13112's trim profile is flat from 7.17 to past 9.5, and a single round per refit overstated χ² by up to 15.
4. **Refits in rounds** until inside, converged or stalled: k13112's trim came out not determinable (points inside from 7.17 to 10.34; W_inner 0.211; `iv-k13112-v3.json`). But a whole decide spent 411 CPU-s in the stage (236 wide, 176 narrow): steps of 1.1 and 2.2 pp started refits far from their optimum. One point was still falling after 6 rounds, so the interval stayed undecided and its estimate (W 0.151) gave R2b; points at a wall used up to 6 rounds.
5. **The continuation, and the far rule.** Each refit now starts on the line through the two outermost points inside, with steps of at most 0.1 × the box; a refit at a wall stops when its rate cannot reach the level. On k13112 most refits then needed one round, and the stage took 65 CPU-s from the saved world (`iv-k13112-v4.json`).
6. **The far rule's floor.** On k13104's first whole decide the rate rule stopped a point 15 above the level that would have come inside in its next round (below). A refit is now far only when it also lies more than 100 levels above the level (commit 3eea4f6).

#### Part (b): evidence (tests)

`tests/test_avmin.py`, all fast but the last two. The first nine were written before the code and all failed then; the others were added as the search changed.
- `test_profile_search_finds_the_gates_95_interval` (`profile_1d`, scripted profiles): a quadratic profile's ends within the root tolerance; one refit a side when the first step is the exact width; an asymmetric profile; a flat bottom; a wall (bisection, not steps hugging the inside end); the box's edge; a best world far above the profile (refitted first; its own point neither the reference nor a point outside); a side left open when its refits run out; the early stop on W's bounds; an outside point whose refit did not converge does not certify the outer bound.
- `test_the_magnitude_interval_pins_the_fault_and_refits_everything_else` (a stand-in station with an exact profile; the real Search fit, Problem and LM): the pinned parameter stays pinned, the interval is the analytic one within 1 %, W against the ticket's range, both verdicts, the box's edge at m_min; the early stop settles each verdict in no more refits; no fit is added to the search.
- `test_a_profile_refit_runs_in_rounds_until_inside_converged_stalled_or_far` (six cases, χ² scripted per round): how a refit ends (a slow point near the level is not far), and that only a converged one certifies.
- `test_the_interval_stage_runs_on_the_readings_best_worlds_and_records_them`: a world both readings share is profiled once; the record.
- `test_a_pinned_sensor_coefficient_is_not_fitted`: the projection with equal bounds.
- `test_uv_interval_profiles_the_lamp_inside_the_uv_block`.
- `test_r2m_is_checked_before_r2b` (the real `rules()`, stand-in intervals): R2m instead of R2b; R2m within tol; R2b and ACCEPT for a determinable magnitude; R2m with R2b on a pair; R2a only when the names differ; no interval: R2b and a flag; an interval of another world is not used.
- `test_with_the_rule_off_the_outcome_is_build_4s`: build 4's reasons, grade fields and readings.
- `test_regrade_keeps_r2m_and_regrades_the_rest`: records with R2m reproduced under their own gold, and equal to `rules()` under four other tols.
- `test_the_magnitude_interval_switch_reaches_decide_and_the_harness`.
- Slow: `test_the_trim_interval_on_the_saved_best_worlds_of_k13112_and_k13104` (k13112 must be not determinable; k13104's W is printed).
- Slow: the gold-blind isolation test also compares `magnitude_interval`. It was not rerun at first; it was run at the review of build 5 (below).

#### Part (b): k13112 and k13104 (whole decides)

*Made before the review of build 5. On the final code both stay REJECT R2m, but their intervals are `undecided`: the reference fit could not certify the reference ("Review of build 5" below).*

The runs are harness-style runs of the saved census bundles (neutral copy, idle priority, BLAS at 1 thread, one at a time), with build 4's gold for each draw (the floor tol, so that the outcome compares with build 4's), and `--magnitude-interval both`, under `D:/worldparts-data/avmin/runs/`: `b5b-20261011-both/new__k13112` (commit 1a721fc) and `b5b-20261011-both-r2/new__k13104` (commit 3eea4f6). The change between the two commits (the far rule's floor of 100 levels) touches none of k13112's points: its two far points lay more than 44,000 above the level.

| | k13112 | k13104 |
|---|---|---|
| Gold trim; AV-min's best (wide) | 9.515; 7.17 (converged) | 10.21; 7.92 (stopped on its budget) |
| The gate's screen (its oracle: the generator's priors, noise-free data) | [7.13, 11.96], W 0.322: not admitted | [8.62, 11.53], W 0.194: admitted (tol 2.42) |
| AV-min, wide (decides) | refits inside the level from 7.17 to 10.68, the lowest χ² at 10.13: W at least 0.234, not determinable (`bounded`) | inside from 7.74 to 10.76, the lowest at 10.09: W at least 0.201, not determinable (`bounded`) |
| AV-min, narrow (reported) | inside from 7.53 to 10.76: W at least 0.215, not determinable | about [9.38, 11.03], W about 0.11: determinable (`undecided`: one outer point's refit did not converge) |
| Decision, build 4 → build 5 | REJECT R2b → **REJECT R2m** | REJECT R2b → **REJECT R2m** |
| With the gate's tol (part a) | REJECT R2m (R2m does not read the tol) | ACCEPT in part (a) → **REJECT R2m** |
| CPU of the decide; of the stage (wide, narrow) | 372 s; 176 s (70, 106) | 471 s; 216 s (146, 70) |

What they show:
- **k13112 becomes R2m, as expected.** AV-min's own view agrees with the gate: the trim cannot be pinned down. Its wide profile is flat (every refit within 1.74 of the lowest χ²) from 7.17 to 10.68.
- **k13104 becomes R2m too, against the expectation.** From the wide view, refits from trim 7.74 to 10.76 all lie within the level (the lowest at 10.09, near the gold's 10.21), so W is at least 0.201, just over 0.2; the search stopped there, so the interval is likely wider. The narrow view (the generator's priors, the gate's own boxes) pins the trim to about [9.4, 11.0], as the gate does. So R2m on the wide setting makes AV-min stricter than the gate on k13104, a task the gate admits and whose answer is correct under the gate's tol. Which setting R2m should read is an owner decision (§19; options below).
- **On both draws the gold lies inside AV-min's wide interval, and the profile's lowest χ² lies near the gold, not at AV-min's best world.** The best worlds sit at the low end of a flat valley (the profile found χ² 0.40 and 0.54 below them, flagged). This is the build-3 pattern "14 of 14 trim and worn-pump fits low" (RESULTS-AVMIN-B4-GATE §1) seen from inside: the search stops anywhere in the valley.
- **Everything else is build 4's.** Apart from the grades, the reasons, the flags and the new fields, all 33 compared fields of both records equal build 4's (`hypotheses`, `class_table`, `narrow_refits`, the readings' worlds and Δχ²). The regrade tool reproduces the three whole-decide records with intervals (k13112, and both runs of k13104) under their own gold.
- **With the rule off, the record is build 4's.** k13112 rerun with `--magnitude-interval off` (commit 3eea4f6, `b5b-20261011-off`): all 37 compared fields equal build 4's, the decision, reasons, flags and graded readings included; the only new field is `magnitude_interval: {"on": false, "settings": []}`. (The same work took 199 CPU-s against build 4's 173: the machine was shared with a gate run.)
- **The verdict on k13104 depends on the refits' paths.** The first whole decide of k13104 (commit 1a721fc, `b5b-20261011-both`) stopped the refit at trim 8.47 as "far" after three rounds (10033.4, 10027.0, 10026.3); from the saved world the same point had reached 10011.4 in its third round. That cut the interval to [7.82, 8.44] (undecided, so R2b). The far rule now needs a point more than 100 levels out (commit 3eea4f6), and the point reaches 10011.6 in its fourth round. On a flat profile a refit's path still matters; an interval whose outer points did not converge is undecided and decided by its estimate, which errs narrow (§19).

#### Part (b): cost

- **The stage, wide setting** (the default): 70 CPU-s on k13112, 146 on k13104, against about 200 and 255 CPU-s for the rest of the decide in the same runs: about +35 % and +57 %. The narrow setting (`both`) adds 106 and 70.
- **Where it goes.** A refit is one to four rounds of 4 Jacobians, each Jacobian one stacked station solve (speed-up A). A point at a wall costs two rounds (25-30 s on these stations); the continuation keeps most points at one round.
- **Bounds.** At most 30 rounds a magnitude (about 120 Jacobians), and the decide's CPU budget (2,700 s) covers the stage. *Review of build 5:* a budget that runs out inside the stage no longer gives R4. The magnitudes not profiled are graded as in build 4 and flagged (§10.3). *Since owner decision (B) (2026-10-17, §17k): the budget is 2,700 s plus the continued fits' CPU, which is added to it after their stage.*
- **Not measured:** trains (a train simulation is not stacked and costs 0.2-0.3 s; a profile there would cost several times more), pairs (two magnitudes), and the UV lamp on a real bundle (its refits cost a fraction of a second).
- **The development.** About 65 CPU-minutes in all for part (b)'s measurements, one process at a time: nine profile runs from saved worlds (60-160 s each), two runs of the slow test (180-210 s), the refit check (145 s) and five whole decides (200-600 s each).

#### Part (b): how the REJECT classifier reads R2m (note; the research repository is not changed)

The classifier of `PREDICTIONS-AVMIN-FRESH2-2026-10-10.md` §2 is the one of `PREDICTIONS-AVMIN-FRESH-2026-10-08.md` §2, reused unchanged (its pseudo-code is authoritative; its transcription `predictions-avmin-fresh-2026-10-08/classify_rejects.py`, sha256 `b0a320cd…ea154e9b`). It predates R2m and does not name it. Its transcription, run on stand-in records (k13112's build-4 record with its reasons replaced: R2m alone, with R2b, with R1), and its pseudo-code for R2m with R3, give:
- **R2m alone:** step 6 finds no R2a, no R3 and no R2b, so the label is **"other: no rule matched"**.
- **R2m with R2b** (a pair: one magnitude not determinable, the other off tol): **"tolerance"**. The R2m is not mentioned.
- **R2m with R3:** the R3 branch (the witness is the competitor), as for any R3; the R2m is not mentioned. The subtype "also R2b" appears only when R2b fired too.
- **R1 with R2m:** "fit-check failure", as any R1.
- R2m never comes with R2a: it is checked only when the names match.

So, under the frozen classifier, a REJECT labelled "other: no rule matched" whose reasons hold R2m reads as "magnitude not determinable from the agent's view", and the "tolerance" count can hold R2m beside R2b. **Proposed** for the next predictions file (not done here): a category "not determinable", tested after the R3 branch and before R2b (`else if "R2m" among the rules -> "not determinable"`, subtype "also R2b" when R2b fired too), and a subtype "also R2m" on the R3 branch.

#### Part (b): checks on the final code

All at idle priority, BLAS at 1 thread, one process at a time.
- `tests/test_avmin.py -m "not slow"`: 140 passed (part a's 125 and the 15 above: 10 tests, one of them with 6 cases), 9 slow tests deselected. 165 CPU-s in the test process, 3 minutes wall. This includes the lint, import and isolation-audit tests.
- Slow: `test_the_trim_interval_on_the_saved_best_worlds_of_k13112_and_k13104`: 2 passed (k13112: points inside from 7.17 to 10.47, W at least 0.220, 69 CPU-s; k13104: 7.92 to 10.94, W at least 0.201, 89 CPU-s; 181 CPU-s in all).
- The other slow tests (whole decides, or the pair-screen and F3 checks) were not rerun: the search is unchanged with no parameter pinned (the `off` run and the two `both` runs reproduce build 4's fits field for field).
- `ruff check` passes on every Python file the branch changes.

#### Review of build 5: findings and what was done (2026-10-11)

A review of the branch reported 8 findings: 2 major, 6 minor. All 8 were fixed, tests first. The 10 new or changed tests were run on the code before the fixes, and all 10 failed. Three cases were added or changed while measuring, each written before its fix: the tie in item 1, the stop after a reference fit that does not certify (item 1), and a round that converges at its lowest (item 4). The first two were run and failed before their fixes.

1. **(Major) "Not determinable" rested on a reference that was not certified.** A point counted as inside when it lay within 3.841 of the lowest χ² seen. That lowest χ² usually came from a refit that stopped as soon as it got inside, so it was only an upper bound. If the true minimum lay lower, points counted as inside could lie outside, and W_inner was then no lower bound on W. The error was one-sided, towards R2m. On k13104 (whole decide `b5b-20261011-both-r2`) the reference was a one-round refit at trim 10.09, and W_inner was 0.2012 against 0.2.
   - *What changed* (§9.7, "The reference"). W_inner settles "not determinable" only against a certified reference: a converged fit of the world with the fault free. If the reference is not certified when the search would stop, the world is first refitted with the fault free from the lowest point seen (the **reference fit**). If that fit does not converge, the interval is `undecided`: its estimate decides, and a flag says the reference is not certified. Ties go to the certified point. `exact` now also needs a certified reference. Each record carries `ref_certified` and `ref_at`. The "determinable" side was sound and is unchanged: when the reference falls, converged points outside stay outside.
   - *Tests:* `test_not_determinable_needs_a_converged_reference` (scripted flat profiles: a reference fit that confirms, one that finds the minimum 5 lower so the valley's points fall outside, one that does not converge, one that converges where it began, a converged best world, and the UV block), `test_the_interval_entry_reads_w_inner_only_against_a_certified_reference`, `test_the_reference_fit_frees_the_fault_from_the_lowest_point` (stand-in station: a best world stopped 0.1 short; the reference fit converges at the optimum and the interval is the analytic one).
   - *Where the search stops then.* If the reference fit does not certify the reference and the points inside still span more than 0.2, the search stops anyway, and the interval is `undecided`. Going on could not settle the rule, because W_outer ≥ W_inner > 0.2; it would only stretch the estimate, which already says "not determinable". The first version of this fix searched on, and that cost k13112's whole decide 99 more CPU-s (stage 169 against 70) for the same verdict (`runs/b5-review-20261011`, made with that version). *Test:* case (c) of the first test above.
   - *Measured* from the saved best worlds (the slow test `test_the_trim_interval_on_the_saved_best_worlds_of_k13112_and_k13104`, run on the final code: 2 passed, 182 s):
     - **k13112:** the same points as before (inside from trim 7.17 to 10.47). The reference fit from trim 8.27 converged in one round at the same χ², so the reference is certified. W_inner 0.220, `bounded`: not determinable. Stage 68 CPU-s (69 before the review).
     - **k13104:** the same points as before (inside from trim 7.92 to 10.94). The reference fit from trim 10.94 stalled (10,010.75, then 10,010.74), so the reference is not certified. `undecided`; the estimate W 0.201 says not determinable. Stage 96 CPU-s (89 before). An intermediate run that searched on found points inside out to trim 11.49 (W_inner 0.2505), so the open side likely hides a wider interval.
   - *Whole decides on the final code* (harness-style, decide's default switches, the gate's own tol where it exists; `D:/worldparts-data/avmin/runs/b5-review-final-20261011/`, agentview_hash 289a82d6…; the regrade tool reproduces both records with the final code). The commit's agentview_hash differs (f4e0fa02…) by one edit made afterwards: an f-string in the undecided flag rewritten for Python 3.11's syntax, with the same text:
     - **k13104** (the gate's tol 2.4228, from `full-20261010-k13104`): **REJECT R2m**, as before the review, but now `undecided` and flagged. The search took the same 13 points as the earlier whole decide. It did not end on the early stop: its lo side used its 6 refits, still inside at trim 10.76, and its hi side ended in a bracket at 7.73. Then the reference fit ran from trim 10.09 and stalled after 4 rounds (10,011.27, 10,011.24, 10,010.93, 10,010.93). The reference fell by 0.34 but is not certified. W_inner is 0.2012 and the estimate W 0.2016, so R2m rests on an estimate 0.0016 over 0.2. Without R2m the draw would be ACCEPT under the gate's tol (miss 2.29 against 2.42). Decide 396 CPU-s; the stage 155 (146 before the review), of which the reference fit took 10.
     - **k13112** (the floor tol: the gate's `tol-20261010-k13112` rejects the draw at its screen): **REJECT R2m**, as before, now `undecided`. The points are the earlier whole decide's (inside from trim 7.17 to 10.68). The reference fit from trim 10.13 stalled with no decrease at all (18,870.31 in both rounds), so the reference is not certified; W_inner 0.234, the estimate W 0.234. Decide 264 CPU-s; the stage 74 (70 before).
     - So on both draws the verdict is unchanged and is now labelled for what it is: the profile lies within the level over more than 0.2 of the range against the lowest χ² found, which a converged fit did not confirm. Both reference fits ended with the LM's stop "no decrease at a fresh Jacobian": at a fresh Jacobian the Gauss-Newton step predicted a decrease of 0.02 or more, but eight damped steps found none. The LM labels that stop as not converged (k13112's fit ended at exactly the χ² it started from).
   - *An open choice for the owner (§19):* whether a reference fit that ends with "no decrease at a fresh Jacobian", or stalls, should certify the reference. That would give `bounded` back on both draws at no extra CPU. The alternative is to require W_inner to clear 0.2 by a margin: that would hold on k13112 (0.234) but not on k13104 (0.2012). As built, an `undecided` interval is decided by its estimate (§19).
2. **(Major) The gold-blind isolation test had never been run, and could not pass.** The readings' intervals carried `cpu_s`, which differs between runs, and the test compares the readings exactly. *Changed:* the readings carry no CPU time (it stays in `magnitude_interval`). *Run:* see "Checks after the review" below.
3. **(Minor) A CPU budget running out inside the stage gave R4.** Build 4 would have graded that draw. *Changed:* the magnitude has no interval (`error`, `budget: true`), is graded as in build 4, and is flagged; §10.3's R4 says so. *Test:* `test_a_profile_out_of_cpu_budget_is_an_error_not_r4`.
4. **(Minor) A refit was "resolved" when its last round converged,** but its point is its lowest round. *Changed:* a point is resolved only when its converged round lies within 0.02 (the LM's own tolerance) of its lowest round. Requiring the lowest round itself to converge was too strict: on ops-f3-003 a fourth round converged at the third round's χ² (6,470.86 to two decimals) and would not have counted. *Tests:* two new cases of the refit test (a round that converges far above an earlier one; one that converges at it).
5. **(Minor) The gold AV-min opens carried the gate's verdict.** That is the screen's rejection text on k13112, the gate's own answer to R2m's question; the gold also named the run and the draw. No decision read it (the gold is read at step 8), but nothing guarded it. *Changed:* the harness hands AV-min a gold without `gate` (`avmin_gold`), and for a gate tol its `source` does not name the run. The row and `run_provenance.json` keep the record. A floor gold is handed as in build 4. *Test:* `test_avmin_is_handed_a_gold_without_the_gate_record`.
6. **(Minor) The text presented W_inner as a hard lower bound.** *Changed:* §9.7, §10.3, §19 and the rule's text now say when it is one.
7. **(Minor) calibration.json kept only W.** With the early stop, a `bounded` not-determinable W sits just above 0.2 by construction, so it would push DET_W down. *Changed:* the row and calibration.json carry W with its kind, W_inner, W_outer, outer_certified and ref_certified. A new switch, `decide --interval-early-stop on|off` (default on; harness and calibration tool too), searches both ends when off. *Tests:* `test_calibration_records_the_bounds_of_w_not_only_its_estimate`; the switch test and the stage test.
8. **(Minor) `UV_SIDE_EVALS` was missing from §19.** Added.

Also: the undecided flag keeps its earlier wording unless the reference is not certified, so the regrade tool still reproduces the saved build-5 records.

#### Checks after the review

All at idle priority, BLAS at 1 thread, one process at a time.
- **The gold-blind isolation test** (`test_same_output_without_task_json_or_plant_inp_and_gold_blind`, slow; §13 items 4-5): **1 passed**, in 1,124 s wall. It made four decides of dev ops-f3-003: the plain bundle, without plant.inp, with plant.inp garbled, and with another gold. They took 270-276 CPU-s each; build 4's decides of the same bundle took 177-184. The magnitude interval stage took 103-106 CPU-s of that (two magnitudes, strainer and throttle; both determinable, W 0.034 and 0.006, `undecided` because their outer points did not converge). The first three runs gave the same decision, reasons, class table, best world, readings (intervals included) and hypotheses (apart from CPU). The run with the other gold gave the same hypotheses, class table and `magnitude_interval` (apart from CPU), and the decision R2a. These decides were made before four late edits: the rule's text, the undecided flag's wording (and its f-string form), the 0.02 tolerance of item 4, and the stop after a reference fit that does not certify (item 1). None of them reads the gold or changes when it is read; the test was not run again (19 CPU-minutes).
- **The regrade tool** still reproduces all four saved build-5 whole-decide records (`b5b-*`) under their own gold, with the final flag wording.
- `tests/test_avmin.py -m "not slow"`: **148 passed**, 9 slow deselected (part b's 140 and 8 new: 6 tests and 2 cases), 166 s wall. Of these, the harness, regrade, gate and calibration tests (`-k "harness or regrade or gate or calibrat or switch_reaches or handed_a_gold"`): 22 passed; the saved build-4 and build-5 records were present, so the reproduction tests ran.
- The slow test on the saved best worlds of k13112 and k13104: 2 passed (182 s; above).
- `tests/test_labeller.py`: 29 passed.
- `ruff check` passes on every Python file the branch changes.
- **CPU effect of the review's changes** (the reference fit, and the stop after it): the magnitude interval stage of a whole decide went from 70 to 74 CPU-s on k13112 and from 146 to 155 on k13104 (a reference fit cost 8.5 and 10.8 CPU-s there: 2 and 4 rounds, 4 and 6 Jacobians). From the saved best worlds: 69 to 68 and 89 to 96. On dev ops-f3-003 (a pair, two magnitudes) the stage takes about 104 CPU-s of a 275 CPU-s decide; build 4's decide took 177-184. The stage as a whole adds 39 % (k13112), 61 % (ops-f3-003) and 64 % (k13104) to the rest of the decide.

#### Part (b): not done, and choices for the owner

- **Which setting R2m decides on** (§19). Built: wide, AV-min's primary setting. On k13104 that rejects a task the gate admits and whose answer is correct under the gate's tol (part a); the narrow setting (the generator's priors, the gate's own boxes, privileged) agrees with the gate on both draws. Options:
  1. keep wide (as built): R2m means "an agent who knows only the stated tolerances cannot pin this magnitude down";
  2. decide on narrow, reporting wide (closer to the gate, but a privileged input);
  3. R2m only when both settings agree that the magnitude is not determinable.
- **No fresh-block rerun.** Only k13112 and k13104 were run; rerunning its 20 supported draws would take about 3 CPU-hours and waits for the owner. The block's other trim and worn-pump draws (14 of 14 fitted low in build 3) are likely to show the same flat profile from the wide view; how many R2m there are, and their cost, is open.
- **The narrow readings** are profiled only with `--magnitude-interval both` (their cost is about the wide stage's again), and stay reported only.
- **Not built:** the profile in the ticket magnitude itself for worn pump, leak, check valve and clogged filter (their result is the range along the natural parameter's profile); a quasi-likelihood level; R3m (still not built); intervals for the narrow readings by default.
- **Only two station trims were measured.** The UV lamp's profile, a pinned sensor-fault coefficient and the rules for pairs were checked by tests on stand-ins only. Trains (no stacked solve: a train profile would cost several times more), a sensor fault's whole profile, and the faults whose magnitude depends on refitted nuisances were not checked at all.
- **An undecided interval** is decided by its estimate (§19). When its outer points' refits did not converge, the estimate errs narrow, so R2m errs towards not firing. Since the review it can also be undecided because its reference is not certified; then the estimate errs wide, so R2m errs towards firing. Continuing such a point's refit in more rounds before trusting it is not built: it would cost more rounds on exactly the slow points.
- **The gate driver's gold check** (part a, not done) is unchanged.

**Owner decisions, 2026-10-11** (after the review; `fit/interval.py`: `BORDER_W`, `borderline`; `decide/pipeline.py`: `r2_reasons`):
- **A, the setting:** R2m reads the wide setting, the agent's view, as built. The narrow intervals are reported (`--magnitude-interval both`).
- **B, the borderline band:** an interval whose W lies within `BORDER_W` = 0.02 of DET_W is labelled borderline. An undecided interval far from the line is not: most intervals are undecided, and the band already covers the line.
  - The R2m reason carries `borderline: true`.
  - A determinable magnitude in the band gets a flag.
  - The decision is unchanged.
  - Results report borderline cases apart, as they report twin ties.
  - Test: `test_borderline_magnitude_intervals_are_labelled`.
  - The regrade tool applies the same code, so saved build-5 records can be relabelled without rerunning.

**Fresh-block rerun (2026-10-11, at `24d5797`, `--magnitude-interval both`; 20 supported draws).** Against build 4:
- **k13082 becomes ACCEPT.** The gate's tol of 2.67 replaces the floor.
- **k13112 and k13115 become R2m.** These are the two draws the gate's screen rejects; k13115 also keeps R2b on the worn pump.
- **k13104, k13067 and k13099 become R2m** at W 0.2016, 0.203 and 0.211. All three are borderline.
- **k13088 stays ACCEPT** at W 0.191, which is also borderline.
- **ACCEPT: 12 of 20** (build 4: 13).
- **CPU: 2.11 → 3.92 CPU-h (+86 %).** This is more than the two-draw estimate. On trains the stage has no stacked solve: k13114 went from 309 to 1,686 CPU-s.
- **Proposed for a later build** (not done): stop a profile early once a determinable W is certain, and certify references more often. Most intervals here are `undecided`.

### 17j. H3b preparation (2026-10-17): the narrowed guards, the calibration walk and the T_fit rule

These are item A4 and the first parts of items A5 and A7 of the H3b work plan (research repository, `opsbench/paper/H3B-WORKPLAN-2026-10-16.md`). They need no owner decision; N, the T_fit rule's constants and the calibration rules file (A7) wait for OD7-OD9 and OD11. Nothing under `agentview/` changed, so agentview_hash is unchanged and no decision can change. No AV-min run, draw or gate run was made.

#### The guards (A4; PREREG-H3A 3.1 and 3.3.6)

- **`avmin_harness.check_k(k, new=False, calibration=False)`:**
  - census k < 10000: refused, as before;
  - a new draw (`new`: a draw is made, not a pickle read again): only k 13122-13499 (`NEW_K`). The fresh blocks 13000-13121 were all drawn before H3b (61 in-scope pickles under `calib/draws`); they are read again, never drawn;
  - the calibration block 13500-13999 (`CAL_K`): only with `calibration=True`, also to read or render a draw again, and `calibration=True` only on that block. So in the harness and the calibration tool, the calibration uses 13500-13999 and nothing else does: for the k label here, and for the pickle in `render_pickle`.
- **`render_pickle(..., calibration=False)`** checks the k and the pickle (`check_pickle`) before it imports or reads anything. The file must be `k<k>.pkl`, or run 1's `<PILOT>/draws/k<k>/{clean,M1_<dose>,M1b_<dose>}.pkl`. A pickle under `<data>/avmin-cal` is rendered only with `calibration=True`, and a calibration draw only from there. Once the pickle is loaded, its task id must be `census_slot`'s for k (`ops-f3-c<k>`), checked before anything is written. Before the review the label alone was checked, so any pickle could be rendered under a development k.
- **`avmin_calibrate`.** A `new:LO-HI` source is checked before anything is drawn or written (`check_new_source`). First `check_k` runs on every k, so a range that touches 13500-13999 or lies below 10000 is refused whole, before any slot is built. Then each in-scope k with no pickle under `calib/draws` must be a new k (13122-13499). `draw_new` reads a k whose pickle is there and draws only a new k. `--calibration-from` is the only way into the block, and a run folder that holds a walk takes no other source.
- **`gate_run.py`** (`D:/worldparts-data/avmin/gate/gate_run.py`, outside this repository; not changed). SHA-256 `41f09d80ad89e2b5ed695c80ace2257805162d84b35ca1ada317488fc8e6b31a`, 42,314 bytes, last modified 2026-10-11 13:32 local time. **Its own k guard stays 13000-13999** (`NEW_K`, its line 81), as PREREG-H3A 3.3.6 records: it is not narrowed. The consequences:
  - It imports `avmin_harness` from the worktree it is pinned to (`--expect-root`; the default, `_work/avmin-fresh2-run`, no longer exists). It never reads a pickle that is already there: its `draw()` draws the k again through that harness's `check_k(k, new=True)`, with no calibration flag, and then renders it with `render_pickle` (k<k>.pkl, so `check_pickle` passes).
  - Pinned to a worktree with this change, a gate run can draw only 13122-13499. It is refused on every fresh-block k (13000-13121), not only on the calibration block. A gate run on a fresh-block k needs an older pin (origin/master or the frozen H3a worktree), and that pin also lets it draw 13500-13999.
  - **Rule proposed for the H3b record:** a gate run is made only with `--expect-root` at a worktree whose commit contains this `check_k`. A gate run on a fresh-block k at an older pin needs its own rule in the H3b record, written before the run.
  - The 3.3.6 k scan (C2) reads folder names under `D:/worldparts-data/avmin`, `avmin/gate` included, and gate run folders are named by k (`full-20261011-k13062`). So a gate draw in 13500-13999 would show up there.
  - OD7(b) (DET_W calibrated against gate screens on the calibration draws) would be refused at the new pin, because gate_run.py passes no calibration flag. If OD7(b) is chosen, it needs its own path, written before the run.
  - Its gold check (§17i, part a, not done) is unchanged.

#### The calibration walk (A5, first part)

`avmin_calibrate.py --name <run> --calibration-from K --calibration-n N`, with the harness's switches and no `--sources`:
- **The walk** (`calibration_walk`). From k = K, in increasing k over k mod 8 in {0, 2, 3, 6} (`IN_SCOPE_J`, the harness's in-scope templates), inside 13500-13999. 13500 itself is k mod 8 = 4, so a walk from 13500 starts at 13502. Each k is drawn by `draw_calibration` as `draw_new` draws (the first clean attempt of 10, census stream), pickled to `<data>/avmin-cal/draws/k<k>.pkl`, with its plant record beside it (`k<k>.plant.json`). A k with a plant record is read again, never drawn twice.
- **The plant record** has SCOPE-H3A's keys (`census_reported.PAIRING_KEYS`): cell, k, attempt, status, archetype, control, drive (one flag per unit), version (the worktree commit) and n_redraws, plus the redraw reasons. `plant_fields` is `census_x.pairing_record`'s rule; a test checks it against `pairing_record` on two saved fresh-block pickles.
- **Counting** (`supported`, PREREG-H3A 6.5.2):
  - counted: a station, with or without a drive, or a train with no unit on a drive and a control other than vfd_flow;
  - listed, not counted and not run: a drive train (a unit on a drive, or vfd_flow; R0 in this build, §18), and a k with no clean draw;
  - any other status stops the walk (an error, never a skip);
  - the walk stops at the N-th supported draw, or at 13999 (then `complete` is false).
  Which k count follows from plant types alone.
- **Order.** The whole walk (draws and plant records) is done and written (`slots.jsonl`, `walk.json`) before AV-min runs on any draw. Then the counted draws are rendered (`bundles/avmin-cal/k<k>`, `render_pickle(..., calibration=True)`) and run in order, by the same path as every other source, the gate-tol lookup included. Their ids are `cal/k<k>`.
- **Records.**
  - Each `results.jsonl` row gains `plant` (archetype, control, drive).
  - calibration.json gains `walk`: the rule, start, N, the counted k and ids, `complete`, the last k walked, the unsupported slots with their plant fields and why, the k without a clean draw, and the slot count. Each per-draw entry gains `plant`. The statistics cover the walk's counted draws only.
  - calibration.md gains a walk line and a plant column.
- **Resuming.** A rerun with the same name and start draws nothing again and reruns no finished AV-min record. A larger N continues the same walk. The recorded walk only grows, so these are refused: a smaller N (it would drop the later draws from walk.json and calibration.json), another start, a run folder that holds results but no walk, and a run of other sources into a folder that holds a walk.
- **Size.** N is a parameter (OD8). At the work plan's supported share of 0.67-0.73, N = 30 takes about 41-45 in-scope slots, about k13500-13589. The A7 rules file fixes the start (13500) and N, and the T_fit script checks both.

#### The T_fit rule script (A5)

`research/avmin_tfit_rule.py <run folder or calibration.json> --grid 1.25,1.5,2,3 | step:0.05 --expect-start K --expect-n N [--rate 0.05] [--floor F] [--cap C] [--missing exclude|above] [--out FILE]`, or `--no-walk` in place of the two `--expect` options for a calibration.json without a walk. It reads one calibration.json, runs nothing and changes no decision.
- **The draws.** The walk's counted draws, from the walk the rules fix: with a walk, `--expect-start` and `--expect-n` are required and must equal its start and N. A walk that is not complete, or a counted draw without its decision, is refused. A calibration.json without a walk is refused unless `--no-walk` is given (a development look); then every draw that is not a development item is read.
- **The reading.** Each draw's χ²_ν is its decision's best world, from decide's primary reading: wide/ticket as built (`avmin_calibrate.CHI2_NU_READING`), the documented reading once A2 is wired in, and the name has to move with it. calibration.json names the reading (`chi2_nu_reading`). It also lists the rows whose χ²_ν is not that reading's best world (`chi2_nu_reading_mismatch`), which happens when the name is stale. The script refuses a calibration.json with such rows, and its output names the reading.
- **What the result is.** T_fit here is R1's threshold read over the search as built. R1 at T is χ²_ν > T on the recorded best world, as decide records R1 at {1.25, 1.5, 2, 3, ∞} (`decide/pipeline.py` `T_FIT_READINGS`, OD8's grid). In agentview, `T_FIT` (`fit/search.py`, 1.5) also drives the search: the stop target (its line 682), the F2 single rule (line 878) and the parsimony rule that pairs are not candidates (line 1124). Setting T_fit to 1.25 by editing `T_FIT` would change worlds and parsimony, not R1 alone. It would also be an agentview change after the calibration (A15's "later change"; OD9: a 6-9 CPU-h rerun). **The A7 rules file must say which is meant:** R1 read at T_fit over the frozen search, or a new `T_FIT` constant and the rerun.
- **The rule** (§19). With n draws and rate r, T_rule is the smallest grid value, up to the cap, with at most floor(r × n) draws whose χ²_ν lies above it (R1 fires at χ²_ν > T_fit). T_fit = max(T_rule, floor). If no grid value up to the cap qualifies, T_fit is the cap (`cap_binds`), and the draws above it are listed for the precondition check (`to_precondition_check`).
- **A draw without a finite χ²_ν** (R0, R4, no record): left out of n and listed (`--missing exclude`, the default), or counted above every value (`above`).
- **Output:** T_fit, T_rule, `floor_binds`, `cap_binds`, n, the count allowed above, the draws above T_fit, the count above each grid value, the χ²_ν ranking, the walk's start, N and last k, the reading (`chi2_nu_reading`), what the result is (`reads_as`) and the input's SHA-256. `--out` writes under `D:/worldparts-data/avmin/` only.
- **The defaults are not a decision.** Rate 0.05, no floor, and the cap at the grid's largest value are the script's defaults only; H3b's calibration rules file (A7) states every parameter, the walk's start and N included.
- **Tested on fake inputs only.** On a fake calibration shaped like the fresh block (20 draws; max 1.139, next 1.082), the grid {1.25, 1.5, 2, 3} gives 1.25. A 0.05 grid gives 1.1 (one draw allowed above), or 1.15 with 19 draws (none allowed).

#### The REJECT classifier (A7, first part): not changed here

`classify_rejects.py` is not in this repository. It is `opsbench/pilots/predictions-avmin-fresh-2026-10-08/classify_rejects.py` in the research repository (sha256 `b0a320cd3deef2d1865e7ec8d98cc29c230fbcc3686213c5251bd162ea154e9b`, commit 0bcd997), frozen with its predictions file, and it was not edited. Its R2m reading and the proposed "not determinable" category are in §17i, part (b). They belong in the calibration predictions file (A7), as a new transcription beside it. The proposal was checked on the 20 saved build-5 records of the fresh block (b6m-fresh2-20261013), each against the label the proposal's text gives it. The 15 records without R2m keep the frozen label. The 5 with R2m become "not determinable", with their subtypes. **Open for the owner or the A7 rules file:** the work plan names "R2m and 'not determinable' categories". The proposal makes these one category, for R2m, with borderline and undecided as subtypes. A separate "not determinable" label for records the classifier cannot place would be a small addition.

#### Tests

All fast, in `tests/test_avmin.py`:
- `test_harness_seed_guards_are_narrowed_to_the_h3b_sub_blocks`: every boundary of the three ranges, with and without `new` and `calibration`; `render_pickle` refuses before it reads.
- `test_render_pickle_renders_only_the_labels_own_pickle`: `check_pickle` takes k<k>.pkl and run 1's pickles of k. It refuses another k's pickle, another name, run 1's names outside its folder, a pickle under `avmin-cal` without `calibration`, and a calibration draw from another folder. `render_pickle` refuses a pickle whose task id is another k's, before anything is written.
- `test_calibrate_reads_drawn_k_again_and_draws_only_new_k`: a fresh-block k with its pickle is read, not drawn; one without is refused; 13122 is drawn (draw_task faked). Refused before anything is drawn or written: `new:` ranges that touch the block, and ranges with an in-scope k that has no pickle outside 13122-13499 (the refusal below 10000 is `test_harness_seed_block_refusal`'s). A range of read-again, out-of-scope and new k passes.
- `test_the_calibration_templates_are_the_harness_in_scope_slots`: `IN_SCOPE_J` against `F3_TEMPLATES`, and `census_slot`'s template on k 13500-13515 (the slot only: nothing is drawn).
- `test_plant_fields_and_supported_follow_scope_h3a`, and `test_plant_fields_equal_census_x_pairing_record_on_a_saved_draw` (k13062, a no-fault train, and k13064, a station; skipped when absent).
- `test_calibration_walk_counts_supported_draws_lists_drive_trains_and_stops_at_n`: a stand-in block (draw_task, the render and AV-min faked) with a drive train, a k with no clean draw, a redraw, a station on a drive and a valve-flow train. It checks the counted k, the records, the stop, resuming and a larger N. It also checks the order: every draw comes before the first render and the first AV-min run, and each AV-min run finds slots.jsonl and walk.json on disk. A smaller N, and a run of other sources into the folder, are refused and leave its files byte-equal.
- `test_calibration_walk_refusals`: starts outside the block, missing or mixed options, another start, a folder that is not a calibration, a record of another status, and the block's end.
- `test_calibration_report_names_the_chi2_nu_reading`: `chi2_nu_reading`, and the rows whose χ²_ν is not that reading's are listed.
- `test_tfit_rule_on_stand_in_calibrations` and `test_tfit_rule_refusals_and_command_line`, with the expected walk (start and N), `--no-walk` and the reading check.
- `test_harness_seed_block_refusal` (changed): 13000 is no longer a new draw; 13122 is.
- Three older tests that run a `new:13003-13003` source (the sigma, speed-up switch and gate-tol tests) now place a stand-in pickle for k13003 first (`_fresh_drawn`). A fresh-block k is read again, and without its pickle `check_new_source` refuses it as a new draw.

#### Review (2026-10-17): findings and what was done

The review found nothing blocking. Its nine minor points were all applied, none rejected:
- **P1, gate_run.py.** The consequences of the unnarrowed guard are spelled out above: a gate run at this pin can draw only 13122-13499, a fresh-block gate run needs an older pin that reopens 13500-13999, the C2 scan covers `avmin/gate`, and OD7(b) needs its own path. The rule for gate runs is proposed for the H3b record.
- **P2, the label only.** `render_pickle` checked the k label, not the pickle. Fixed with `check_pickle` and the task-id check (above).
- **P3, the walk could shrink.** A smaller N overwrote walk.json, and the T_fit script checked neither start nor N. A smaller N is now refused, and `--expect-start` and `--expect-n` are required with a walk.
- **P4, mixed folders.** Other sources could be run into a calibration's folder, and the T_fit script read a calibration.json without a walk silently. Both are refused now; `--no-walk` reads a development look.
- **P5, the up-front check.** It applied the block rule only; a new draw outside 13122-13499 was refused only after earlier k were drawn. Fixed with `check_new_source`.
- **P6, the order was not tested.** The walk test now asserts that every draw comes first and that each AV-min run finds the walk on disk.
- **P7, what T_fit means.** The script, this section and §19 say what the result is (R1 read over the search as built), what a new `T_FIT` constant would change, and which reading the χ²_ν comes from. calibration.json now records the reading and checks it per row.
- **P8, the classifier check.** An operator-precedence slip let any R2m record with R1, R0 or R4 pass, whatever its label. The check now asserts the exact label from the proposal's text: the same result, 0 failures. The check and the proposal are outside this repository. The open reading of the work plan's two categories is noted above.
- **P9, process notes.** These cover the first commit's test values, the branch's upstream, and two slips in the build session. They concern the H3b record and the owner's push, not this file.

#### Checks after the review

At idle priority, BLAS at 1 thread, one process at a time:
- `tests/test_avmin.py -m "not slow"`: 165 passed, 9 slow deselected, 175 s wall.
- `ruff check` passes on every Python file the branch changes.
- The slow tests were not run: nothing they cover changed (`agentview/` is untouched, and none of them calls the harness's render or the calibration tool).

#### Not done

- **A2 and A3** (the documented table and the primary margin) wait for OD1 and OD2.
- **The rest of A5:** reading the primary reading in the calibration once the documented table is wired in (A2). `CHI2_NU_READING` moves with it, and the per-row check catches a stale name.
- **A7's rules file:** N and the start (13500), the T_fit parameters, whether T_fit is applied as an R1 reading over the frozen search or as a new `T_FIT` constant (which forces a rerun), the calibrated and as-built rows of §19, the precondition test, and the classifier's new categories, with the reading of "R2m and not determinable".
- **`gate_run.py`'s own guard** is not narrowed (the file is outside git and was not edited); its SHA-256 is recorded above. The rule for gate runs goes in the H3b record.
- **The unsupported slots are not run.** AV-min's R0 on them is assumed from §18, not confirmed per draw.

### 17k. H3b build (2026-10-17): the expected Δχ², the documented setting primary, the per-claim margin and the band check

These are items A3, A2 and the rest of A5 of the H3b work plan (research repository, `opsbench/paper/H3B-WORKPLAN-2026-10-16.md` §2.1), built on the owner's decisions of 2026-10-17:
- **OD1 (b).** The documented-only table is AV-min's primary reading. It is fitted once, at the EN 50160 band (one supply offset within ±0.5 Hz) with the IEC slip (declared slip × 0.8-1.2, or 0.7-1.3 below 1 kW), and β 0.5-2.79. A tight-band refit (±0.05 Hz, slip at print) runs only for the worlds behind an R2 or R3 rejection whose |Δf| exceeds 0.05 Hz. A rejection that does not survive it is "band-dependent", reported apart. An ACCEPT that a G row could bind is marked censored. R2m, the R-rules and parsimony move from wide to documented. This revisits owner decision A of 2026-10-11 (R2m on wide).
- **OD2 (c).** Per-claim margins. An R3 rejection needs a competitor within power 0.10, an ACCEPT needs none within ln 3, and anything between is "margin-dependent", reported apart. The comparison uses the expected Δχ² when it is built and tested in time, otherwise the observed Δχ² with a flag.

The expected Δχ² was built first, as its own module with its own tests. Then the documented setting, then the rules, then the A5 follow-up. The commits on `claude/avmin-h3b` are:
- c68d343, the build;
- b0f3207, decision.md and one log line;
- a2d8471, the 2B projection of an expected-Δχ² refit, found on the second smoke decide;
- 433f39c, this section;
- 945f3ec, the review's changes, with the section "Review of the H3b build" below;
- 6d5bcca, the follow-up of 2026-10-17 (T_fit as a grading setting, the wide and narrow refits behind an option), with the section "Follow-up (2026-10-17)" at the end;
- 703108f, the review of the follow-up, with the section "Review of the follow-up (2026-10-17)" after it;
- cb6bfa8, the A6 fixes (the band check grades the band's lowest world, and five smaller fixes), with the section "A6 fixes (2026-10-17)" at the end;
- the review of the A6 fixes (a profile point records every magnitude of its world; a CPU-budget stop in the check's profile or margin makes it incomplete; four smaller fixes), with the section "Review of the A6 fixes (2026-10-17)" after it.

agentview/ changed, so agentview_hash changed and decisions can change. Nothing here is frozen. The fresh-block rerun (A6) is the owner session's.

#### The expected Δχ² (A3, built first; `agentview/fit/expected.py`)

**What it is.** The observed Δχ² between the best world w and a world of another class is one draw of the noise. Its SD is about 2√Δχ², so at the power-0.10 margin (0.132) it is noise (DOCONLY-DESIGN §6 item 7). The expected Δχ² puts w's noise-free prediction μ_w in place of the record and fits the other class c to it:
- D(w, c) = min over the worlds w′ of class c of Σ_rows ((μ_w − μ_w′)/σ)².
- σ is the per-row noise SD AV-min estimated from the data. It is the same in both worlds.
- For Gaussian rows with a common variance, KL(N(a, s²) ‖ N(b, s²)) = (a − b)²/(2s²) per row. So D = 2·KL(P_w ‖ P_w′), the labeller's metric in data units (`families.json` margins: Δχ² = 2·KL).
- It is gold-blind: it runs at step 7, after the full-resolution pass and before the gold is read.

**How it is computed** (`expected_table`, for the primary reading, documented/ticket):
- **The target.** The best world's readings plus its projected biases and sensor-fault columns, on the full-resolution rows: μ_w = y − r·σ at its point, r the projected residual (`noise_free`). On a train, the UV block's prediction too (`UVBlock.noise_free`) when the two worlds' UV fits differ.
- **Which classes.** Every other class of the reading whose observed Δχ² lies within `EXP_WINDOW` = ln 3 + 4 × 2√ln 3 = 14.06 of the best: the ln 3 margin plus four noise SDs at that margin. Classes outside it are listed (`outside_window`), not computed.
- **The refit.** Each class's class-best world is first evaluated against the target at its own point, with the biases re-projected (`unrefit`). Then it is refitted to the target with the search's own bounded LM, in rounds of `EXP_JAC` = 4 Jacobians, at most `EXP_ROUNDS` = 2 rounds, from its own point and Jacobian. Every fault is held on its own side of its minimum (`class_bounds`), so the refit stays in its class. D is the lower of the two values.
- **Why refit.** At its own point a competitor has also fitted the record's noise, along the directions the best world's own fit does not share (its fault's, and wherever its own fit stopped short). So its value against the target is only an upper bound. On k13102 (below) the pipe-scaling class was 3.03 at its own point and 2.62 refitted, with 2.36 observed.
- **An as-built pump that leaves ISO 9906 2B in the refit** is projected onto 2B and refitted inside the shrunk box, as every fit is (`Search._fit_done`; since a2d8471, found on the second smoke decide). The entry counts it (`projected`).
- **A refit that is not used:** one that leaves its class, or stays outside 2B. D is then the value at its own point, an upper bound.
- **Kind** of each entry:
  - `converged`: a converged refit. It is a local minimum of the refit from the competitor's own point, so D is still an upper bound on the class's minimum (another start could lie lower), as every fit's χ² is, but not one the LM can lower. *Corrected at the review: this said "exact up to the LM's 0.02".*
  - `upper bound`: the refit stopped on its budget, or was not used. *Since the review* an unconverged refit goes on past `EXP_ROUNDS`, up to `EXP_ROUNDS_MAX` = 6 rounds, while its D lies between power 0.10 and ln 10 (`EXP_RESOLVE`), where an upper bound decides nothing;
  - `observed`: no expected value. The comparison failed, or the decide's CPU budget ran out at step 7. The observed Δχ² stands in, and the margin record flags it (OD2's fallback).
- **The record.** `decision.json: expected_dchi2`: the rule, the window, each entry (class, world, observed and expected Δχ², the value at the competitor's own point, the UV block's share, kind, rounds, Jacobians, simulations, CPU-s), and the classes outside the window. Its CPU is `cost.stage_cpu_s.expected_dchi2`. Each entry's `df` and `ks` are the competitor's class-best world's, fitted to the record. *Since the review* it also records the world D rests on: `refit_setting`, `refit_source` (the refit, or the competitor's own point), `refit_df`, `refit_ks` and `refit_rows`, the rows that world presses on. The band check and the censor mark read them. *Corrected at the review: this section said the entry held the competitor's Δf and slip factors as if they were the refit's.*
- **The setting of the refit.** The competitor's own setting, or one the caller names. The band check names `tight`, so a competitor there is refitted inside ±0.05 Hz with the slip at print (since the review).
- **Hooks.** `Problem.data(tag)` returns the record's rows; `TargetProblem` overrides it with the target. `UVBlock.residual` takes data in place of the log; `UVBlock.fit_to` fits the block to it.

**Tests:**
- `test_the_expected_delta_chi2_is_twice_the_kl_divergence_on_a_hand_built_pair`: five rows with their own σ. D equals 2 × KL taken by numerical integration of the two Gaussian densities, row by row, to 1e-8. The closed form and the per-tag form agree.
- `test_the_expected_delta_chi2_refits_the_other_class_to_the_noise_free_prediction`: a linear stand-in station through the real Problem, LM and Search, with one tag that has a profiled offset. The target includes the projected offset, and the best world fits its own target exactly. The trim class's refit reaches the bounded least-squares minimum (to 1e-4), which equals 2 × KL between the target and the refit's prediction. The value at the competitor's own point is reproduced and lies above it. A class 20 above the best falls outside the window.
- `test_the_expected_delta_chi2_falls_back_to_the_observed_one_with_a_flag`: a failing comparison, and one stopped by the CPU budget.
- `test_an_expected_refit_that_leaves_iso_2b_is_projected_and_refitted`: the target is met exactly outside 2B, and D is the minimum inside it.

#### The documented setting (A2; `agentview/families.json`, `model/nuisance.py`, `model/world.py`)

**The numbers.** `settings.documented` copies `research/labeller_documented.json` (labeller-documented/1, sha256 16c2f49f…; copied, never imported, and the labeller's files are unchanged):
- the as-built boxes, the small-pump widening, roughness 0.25-4, minor losses 0.7-1.3;
- β 0.5-2.79 (wide: 0.5-1.0);
- the slip factor k_s 0.8-1.2, or 0.7-1.3 below 1 kW;
- the two bands: EN 50160's ±0.5 Hz with the IEC slip (absence claims), and the grid code's ±0.05 Hz with the slip at print (second answers);
- the stated-accuracy bias rule and the doubled drift range.

A test compares them with the labeller's file (`test_the_documented_setting_copies_the_labellers_documented_table`), as the families test does for narrow and wide.

**Basis codes.** Every row AV-min fits carries one (DOCONLY-DESIGN §2.2 and §6 item 5). The rows only AV-min has keep AV-min's own wide numbers. The basis codes come from the design and the documents; no number comes from the generator side.

| Row | Box | Basis |
|---|---|---|
| f_q, f_h (row 2) | 0.92-1.08, 0.95-1.05 (small pumps wider) | J |
| s_h, f_l, s_l (row 3); a strictly falling curve (row 4) | ±0.05, 0.85-1.30, ±0.15 | G |
| ISO 9906 2B at the guarantee point (row 1) | required | D+C |
| DOL supply offset (row 5a) | ±0.5 Hz (EN 50160); tight: ±0.05 Hz | D+C |
| slip factor per running motor (row 5b) | 0.8-1.2 (0.7-1.3 below 1 kW); tight: 1 | D+C |
| roughness ratio (row 6), minor-loss multipliers (row 7) | 0.25-4, 0.7-1.3 | G |
| leak exponent (row 8) | 0.5-2.79 | C, its lower edge G |
| output and input biases (row 9) | stated accuracy | D |
| held levels | ±0.005 m | D |
| UV window drift (row 10, carried by the sleeve rate) | 0 to −10 % per 30 d | G |
| filter underdrain share, UV sleeve rate and initial state | as wide | J |
| irreversible fraction f_irr | as wide, [0, 0.1]: twice the narrow setting's generator prior | G (since the review; it was J). *A6 fixes (2026-10-17): the upper edge 0.1 G; the lower edge 0, the physical limit of a fraction, J (`f_irr_lo_basis`)* |
| deposit law a_dep, b_dep | as wide | G |
| c_tss × capture (held, `fixed`) | the generator's midpoints | G |
| noise | estimated from the data | no box |

**The tight setting.** `settings.tight` is derived from documented (`setting_family`): the second-answer band (±0.05 Hz, slip at print), every other row the same. With the documented setting primary, a Context also builds the tight world, so the model-based masks and the VFD input variance reach it. Only the band check fits in it.

**The slip leaf.** It is documented only. Each running motor gets `ks@<unit>`, with n_fl = n_sync(f_nom) − k_s (n_sync(f_nom) − n_fl,print), the labeller's leaf. This covers DOL and VFD motors, and on a station each motor has its own leaf. At k_s = 1 a world is bit-identical to one without the leaf (`motor_at` returns the printed motor). On a lone DOL motor k_s and Δf are nearly degenerate. Both are free in the fit (the labeller instead fits one speed parameter first, its Default 29). The bounded LM's damping handles the near-singular direction. Convergence there is untested at scale; A6 measures it.

**The primary setting.**
- `decide`'s settings are now (documented, wide, narrow), and documented decides. `Search.primary` replaces every hard-coded "wide" in the search, the class stage and the full pass. So the singles, the pair rule (parsimony), the boundary refits, the threshold twins, the full-resolution pass, the magnitude intervals (R2m) and the rules all run on documented. *Since the follow-up (2026-10-17, owner decision) the default is documented alone; wide and narrow run with `--refit-readings on`.*
- **Wide is now a refitted reading**, like narrow. The full pass's documented worlds are refitted inside the wide boxes by `Search.narrow_pass(worlds, "wide")`: build 3's refit, then F3's rounds where a refit ends far above its documented world. The record is `decision.json: wide_refits`. A wide reading is graded only when no unresolved world could change it. Both narrow and wide are reported only. *Since the follow-up both refit passes run only with `--refit-readings on`.*
- In `narrow_refits` and `wide_refits`, the field `wide_chi2` (and `gap`) is now the source world's χ², in documented. `source_setting` says so.
- `decide --setting documented` is the default. `--setting both` is build 5's run, wide primary and narrow reported, with build 5's rules (`rules_wide`, unchanged; every older test passes on it). `--magnitude-interval on` profiles the primary readings; `both` profiles every setting's (*since the follow-up: every setting that runs*).
- `test_the_documented_worlds_on_a_dev_station` (dev ops-f3-004: two simulations, no fit) checks the leaf, the boxes, the bit-identity at k_s = 1 against the wide world, and that the biases are the wide ones.

#### The rules (OD1 (b), OD2 (c); `decide/pipeline.py: rules_documented`, `decide/band.py`, `fit/censor.py`)

`rules()` builds every reading as before. *(2026-10-17, follow-up: every reading of the settings that ran; by default the documented readings alone.)* With the documented setting primary it then applies `rules_documented` to documented/ticket. `decision.json: primary` names the setting, the reading and the rule set ("h3b: …").

**R1 and R2.** Unchanged, on the documented reading: R1 at T_fit, then R2a, R2m before R2b.

**The margin (OD2 (c); `margin_verdict`).**
- The nearest other class is the one with the smallest expected Δχ² (not the nearest by the observed Δχ²).
- Its verdict:
  - `R3`: D ≤ 0.1319884 (power 0.10);
  - `margin-dependent`: D above that and at most 2.1972246 (ln 3);
  - `clear`: above ln 3, or no other class in the window.
- Without an expected record, the observed Δχ² decides, flagged.
- *Since the review:* `clear` also needs every entry at or below ln 10 to be more than an upper bound. An upper bound can only fall, so it cannot show that no class lies within ln 3. With one, the verdict is `margin-dependent`, reason `upper bound` (`margin.reason`, `margin.unresolved`). An upper bound within power 0.10 still shows R3. The observed fallback (OD2's) stays allowed, with its flag.
- An entry that is an upper bound between power 0.10 and ln 3 is flagged: the class may lie nearer.
- Recorded as `margin`, also in the reading.

**The band check (OD1 (b); `decide/band.py`).** It runs after the gold, only for an R2 or R3 rejection without R1 (R0 and R4 come earlier):
- **The worlds behind the rejection:**
  - the best world (any R2 or R3);
  - the competitor R3 names (by the expected Δχ²);
  - for R2m, the profile points inside its not-determinable interval. Each profile point now records its Δf.
- **The world R3 rests on** is the one its expected Δχ² rests on (`refit_df`, `refit_ks`), not the competitor's class-best world (since the review).
- **The trigger** (`band_need`, `BAND_TRIGGER`). Since the review the default is `df+slip`: a world behind the rejection with |Δf| > 0.05 Hz, or with a slip factor more than `KS_TOL` = 0.01 from 1, calls for the check. Under `df`, OD1's literal trigger, only |Δf| counts, and a rejection whose worlds lie inside the band by Δf but off print is `slip-dependent`: not confirmed at the band, so BAND_DEPENDENT. The record holds the trigger and which worlds lie off the band (`need.off_band`) and off print (`need.off_print`).
- **When nothing triggers**, the check is not needed and the rejection stands.
- **Otherwise, the tight table:**
  - Each class-best world of the documented table that lies within `EXP_WINDOW` of the table's best and is not yet a world of the band is refitted inside the tight band (`refit_tight`). Since the review this includes the documented worlds inside ±0.05 Hz, so their slip goes to print too. The refit starts from its own point, with Δf clipped and the slip at print. It runs in rounds of 4 Jacobians until it converges, stops for another reason, stalls (0.02) or has had 4 rounds, and the lowest χ² is kept. *A6 fixes (2026-10-17): after an ISO 9906 2B projection the next round fits in the whole band box from the projected point, and a start that ends unconverged on a stop other than its budget is followed by a second start at the band box's centre (section "A6 fixes" below).*
  - This repeats while the tight table's best, or a class near it, is still a documented world, at most 4 times. A table that still holds one after that is `incomplete` (since the review). A documented world's χ² is at most its class's χ² at the band, so the tight best is then the band's best. *A6 fixes (2026-10-17): this premise failed on k13104 and k13088, where a band refit stopped above band worlds the check's own profile then found. The check now grades the lowest band world of the class it found, or reports itself incomplete (section "A6 fixes" below).*
- **The tight table's R2.** Its best world is graded against the gold. When its names match the gold's, it is profiled at the tight band first (refitted into the band if it is a documented world inside it). R2m therefore also needs its interval at the band. *A6 fixes (2026-10-17): R2 grades the lowest band world of the tight best's class the check found, its own profile points included; a tight best with χ²_ν above T_fit is a failed refit (incomplete).*
- **The tight table's R3.** OD2's rule on the expected Δχ² of the tight best against the other classes, each competitor refitted to the tight best's prediction inside the band (`expected_table(..., setting="tight")`, since the review).
- **The outcome.** The rejection survives when the tight table still gives R2 or R3. Otherwise the decision is **BAND_DEPENDENT**, with the tight table's own outcome (ACCEPT or MARGIN_DEPENDENT) recorded. A check stopped by the CPU budget is `incomplete`, and band-dependent too, because the rejection is not confirmed at the second-answer band. Since the review so is a check that fails for any other reason (it gave ERROR). *Review of the A6 fixes (2026-10-17): the profile and the expected Δχ² catch the budget's stop, so a stop there had left the check "done"; now a profile at the band that the budget cut, or an expected Δχ² at the band that it cut where the margin decides, makes the check incomplete.*
- **Its CPU.** The check runs after step 7, with `BAND_BUDGET_S` = 900 CPU-s beyond the decide's budget.
- **Its fits** are not worlds of the search: they are not in `hypotheses` or the class tables. The record is `decision.json: band_check` (status, the worlds behind, refits, the tight table, its best, its expected Δχ², margin and intervals, survives, the tight reasons and outcome, CPU).
- **What the gold decides.** The gold decides only whether a check runs, and grades the tight best. The tight table is gold-blind.

**The censor mark (OD1 (b), framework §6; `fit/censor.py`).**
- An ACCEPT is an absence claim, and a G box can only have removed worlds. So an ACCEPT that a G row binds is marked `censored: true`, with a flag, and is never counted as evidence that a task is valid.
- **What "binds" means here.** A world the ACCEPT rests on sits on the edge of a G box (`BaseWorld.binding_rows`, `UVBlock.binding_rows`):
  - a free parameter at an end of its box;
  - an as-built curve within 1e-3 of failing "strictly falling";
  - the UV sleeve-rate box at its upper end, which carries the window drift (its lower end is the sleeve rate's own J bound; both ends were G before the review);
  - the leak exponent at its lower edge, which equals the generator's.
- **The worlds the ACCEPT rests on:** the best world of the primary reading, the class-best world of every other class of its table at any distance, and, since the review, the worlds the margin's expected Δχ² rests on (each entry's `refit_rows`): a G box that stops one of those refits binds the margin itself.
- The record is `decision.json: censor`, gold-blind and computed before step 8 for every decision.

**The outcomes.**
- `decision` is one of ACCEPT (with `censored`), REJECT, MARGIN_DEPENDENT, BAND_DEPENDENT, OUT_OF_SCOPE or ERROR.
- `reasons` lists the rules that fired at the EN 50160 band. A BAND_DEPENDENT record keeps them, and `band_check` says why they do not stand. A MARGIN_DEPENDENT record has none.
- `outcome_detail` says, in one line, why.
- The command's exit code is 0 for all four outcomes and OUT_OF_SCOPE.
- The unlogged-input reading lists the DOL offset as "one constant offset within EN 50160's ±0.5 Hz".

**The regrade (`research/avmin_regrade.py: regrade_documented`).**
- A record decided by these rules is regraded with decide's own pure functions: `documented_reasons`, `band_outcome`, `documented_outcome` and `documented_flags`.
- R1 and the margin are gold-blind and kept. R2 is regraded.
- A band check in the record is regraded under the new gold.
- The need for a check is recomputed from the regraded reasons, with decide's own `behind_rejection` and `band_need` on the record (since the review; a recorded check was reused whatever worlds stood behind the regraded rejection). No world off the band: "not needed". Otherwise a recorded check is regraded. A check the record does not hold is "not in the record". So is, in effect, a recorded check whose tight best now matches the gold's names when the record holds no intervals at the band (the decide profiled it only when its names matched the record's gold). Both give `needs_rerun` and the regrade's own outcome **NEEDS_RERUN**, never a REJECT (it was REJECT, flagged, before the review).
- Under its own gold a record is reproduced: decision, reasons, flags, the outcome's detail, the censor mark and the band check's verdict.
- The gate's tol (OD22) is at least the floor, so a regrade from the floor to the gate's tol turns rejections into ACCEPTs, not the reverse, and needs no new check. The other direction does: the harness's floor reading (gate's tol to the floor) can turn an ACCEPT into an R2b that needs a check. Since the review that floor reading carries `needs_rerun` and its NEEDS_RERUN or BAND_DEPENDENT decision, and the ACCEPT is labelled `accepted_under_grader_tol`.
- Build 5's records are regraded by build 5's code, unchanged.

**The harness and the report.**
- Each `results.jsonl` row names its reading (`primary_reading`) and carries `margin`, `band_check` (status, survives, tight outcome, slip-dependent worlds, refits, CPU), `censored`, `censor_binding` and `outcome_detail`.
- `summary.md` shows the primary reading's best world. Since the review it labels a censored ACCEPT "ACCEPT (censored)" and has a margin column (verdict, D, the competitor's kind) and a band-check column. decision.md's title does the same.
- `avmin_compare_runs.py` compares the documented readings first and lists the primary reading, the margin, the band check and the censor mark of each draw. Since the review a censored ACCEPT is "ACCEPT (censored)" there too, and each line names where each reading came from (`sources`: the search, or a refit of the primary setting's worlds), with `source_changed` for a reading whose source differs between the runs. Against build 5 that is wide and narrow: their verdicts then change with the refit method, not with the code under test.

**Tests** (stand-in searches, no simulation unless stated):
- `test_the_margin_rule_is_per_claim`: the three verdicts at and around both margins; the nearest class by the expected value; the upper-bound flag; the observed fallback.
- `test_a_rejection_that_does_not_survive_the_tight_band_is_band_dependent` (the synthetic case). The best world, a trim graded wrong against a throttled-valve gold, needs 0.3 Hz. Refitted inside ±0.05 Hz it loses 10 in χ², so the gold's class fits best there with nothing within ln 3: BAND_DEPENDENT, its tight outcome ACCEPT. Losing only 1, the rejection survives (REJECT). A best world inside the band needs no check, and with k_s 0.85 it is flagged slip-dependent. A check the CPU budget stops is band-dependent.
- `test_an_r3_rejection_is_checked_at_the_band_and_r1_is_not`. An R3 that is margin-dependent at the band is band-dependent; one that stays within power 0.10 survives. With R1 nothing is refitted.
- `test_margin_dependent_outcomes_are_reported_apart`: the expected Δχ² decides, not the observed one (0.05 observed, 1.0 expected: MARGIN_DEPENDENT); R2 rejects whatever the margin.
- `test_an_accept_a_g_row_binds_is_censored`: the competitor's roughness at 4 censors the ACCEPT; a J box at its edge does not; a REJECT is never marked.
- `test_the_binding_rows_carry_their_basis_codes`, `test_a_band_refit_stays_inside_the_second_answer_band_and_off_the_record` (a linear stand-in with a Δf term: the real refit), `test_the_regrade_applies_the_h3b_rules_to_a_documented_record`, `test_decision_md_names_the_primary_reading_the_margin_and_the_band_check`.
- Changed, because the default moved: `test_the_magnitude_interval_switch_reaches_decide_and_the_harness` (it now also checks `--setting both`), and the two calibration-report tests.

#### The A5 follow-up

- `avmin_calibrate.CHI2_NU_READING` is `documented/ticket`, decide's primary reading (a test checks it against `DEFAULT_SETTINGS`). A row decided on another reading, such as build 5's wide/ticket, is listed in `chi2_nu_reading_mismatch`, and the T_fit script refuses the calibration.
- calibration.json's per-draw entries gain the margin verdict and its Δχ², the band check's status and verdict, `censored` and `primary_reading`.
- **The T_fit script takes the new rows.** Every decision a documented decide gives counts: ACCEPT, REJECT, MARGIN_DEPENDENT and BAND_DEPENDENT, since R1 reads χ²_ν alone, before the margin and the band check. The output counts the draws by decision (`decisions`). A decision no AV-min run gives is refused. `--expect-reading documented/ticket` refuses a calibration of another reading; the A7 rules file should name it. Test: `test_the_tfit_rule_takes_the_documented_calibrations_rows`.

#### Choices made in this build (open for the owner or the A7 rules file)

- **The refit trigger** (changed at the review; see there). The build had |Δf| alone, as OD1 wrote it, and flagged a rejection resting on a world inside ±0.05 Hz with a slip factor off print. The default is now `df+slip`. `BAND_TRIGGER = "df"` gives OD1's literal trigger, under which such a rejection is band-dependent (slip-dependent), not a REJECT. **Owner choice, taken (2026-10-17): `df+slip`, the owner's session's choice; kept in the follow-up.**
- **"A G row could bind" is read as "a fitted world sits on its edge".** The labeller states every absence claim as censored by its G rows. Under that reading every ACCEPT would be censored, and the mark would tell nothing apart. A G box that no fitted world presses on is taken here not to bind, though an unfitted world could still need it. The worlds checked are every class of the primary table, at any distance, and the worlds the margin's expected Δχ² rests on (since the review). A narrower set (those within the window) would censor fewer ACCEPTs; it was not taken (see the review).
- **Which worlds the tight table refits:** every class within `EXP_WINDOW` of its best that is not a world of the band (since the review: also those inside ±0.05 Hz), not only the one or two worlds behind the rejection. Otherwise a class held at its EN-band χ², or at a slip off print, could decide the tight table. This costs more refits than the two-world reading, and is still bounded by the window.
- **R2m at the band** re-profiles the tight best world, which costs a magnitude stage (about 70-400 CPU-s on the fresh block's trims).
- **An incomplete band check is band-dependent**, not REJECT and not R4. `BAND_BUDGET_S` = 900 CPU-s is a new number.
- **R4 still covers the reported readings.** The CPU budget running out during the wide or narrow refits gives R4, as the narrow refits did in build 4. Wide is now one more refit pass. *Since the follow-up this holds only with `--refit-readings on` (and in `--setting both` for narrow): the default runs neither pass.*
- **New constants** for §19: `EXP_WINDOW` 14.06 (four SDs), `EXP_JAC` 4, `EXP_ROUNDS` 2; `BAND_JAC` 4, `BAND_ROUNDS` 4, `BAND_STEPS` 4, `BAND_BUDGET_S` 900, `KS_TOL` 0.01; the censor test's edge tolerance (1e-6 of the box) and the falling-curve tolerance (1e-3). Since the review also `EXP_ROUNDS_MAX` 6, `EXP_RESOLVE` ln 10 and `BAND_TRIGGER` `df+slip`.
- **The slip leaf and Δf are both free on a lone DOL motor**, not fitted as one speed parameter first (labeller Default 29).

#### Checks

At idle priority, BLAS at 1 thread, one process at a time:
- `tests/test_avmin.py -m "not slow"`: 182 passed, 9 slow deselected (165 before this build; 17 new), at a2d8471.
- `ruff check` passes on every Python file the build changes.
- The slow tests were not run.

#### The two smoke decides (development draws; not a reported result)

Two fresh-block draws were decided once each, from their rendered bundles (`D:/worldparts-data/avmin/bundles/calib/k<k>/r1`, every file's sha256 equal to build 5's record). Each ran with the gold build 5 was handed and decide's defaults (`--magnitude-interval on`: the documented readings are profiled, so the wide and narrow readings carry no intervals here; build 5 ran with `both`). They ran in a neutral scratch folder, one process at a time. The comparison is with build 5's records, `b6m-fresh2-20261013` (ae799a8).

**k13112** (station: P1 on a drive and P2 direct on line running; gold: trim 9.515 ± 1.0, the floor). Code: c68d343.
- **Decision.** REJECT on R2m in both builds.
- **The best world.** The trim on P1 in both. In the documented setting it sits at Δf −0.5 Hz (the edge of the EN 50160 band) with k_s 0.953 on P1 and 1.2 on P2 (the edge of IEC 60034-1). Its trim is 8.42 (build 5: 7.17 at Δf −0.479), χ²_ν 0.9611 (build 5: 0.9607).
- **W.** 0.215 `bounded`, now flagged borderline (build 5: 0.234 `undecided`).
- **The margin.** Only one class lies in the table, so no other class is within the window: `clear`.
- **The band check ran.** The best world lies outside ±0.05 Hz. Refitted inside the band with the slip at print, it converged 8.9 higher in χ², at Δf −0.050. Profiled there, its trim's W is 0.232 (`bounded`), so R2m survives and the decision is REJECT. The check cost 94 CPU-s.
- **The other readings.** The wide and narrow readings are not graded. Their refits from the documented world stopped 9.0 and 11.5 above it without converging, so F3 marks them unresolved. In build 5 both were graded R2m.
- **CPU.** 767 s against 343 s (+124 %): none 66 against 29, singles 190 against 101, stage B 45 against 10, intervals 289 against 161, the band check 94, the wide and narrow refits about 34.

**k13102** (fixed-control DOL train; gold: no fault). Code: b0f3207 (b0f3207 differs from c68d343 in decision.md and one log line only).
- **Decision.** ACCEPT in both builds. **Now marked censored**: the best world's suction minor-loss multiplier sits at its edge, 1.3 (row 7, G). The pipe-scaling, worn-pump, air and UV worlds also sit on G edges (rows 7, 3, 3, and 10 with 7).
- **The best world.** The same, a sub-threshold pressure-sensor offset (class no fault), χ²_ν 1.0405 in both. Its Δf is +0.024 and k_s 0.980.
- **The class table changed.** Pipe scaling is now the nearest other class, at observed Δχ² 2.36 (build 5: 55.2), with Δf −0.10 and k_s at 1.2. The worn pump moved from 5.9 to 28.2, and air from 21.5 to 53.3. The slip leaf is what lets pipe scaling come that near.
- **The expected Δχ² of pipe scaling.** In the smoke it was 3.03, an upper bound: its refit had left ISO 9906 2B and was not used. That is fixed in a2d8471, where such a refit is projected and refitted as every fit is. With the fix, the same comparison on the two worlds the smoke saved (not a decide: 18 CPU-s) converges at **2.62**. That is beyond ln 3 (2.197), so the margin is `clear` and the ACCEPT stands, about 0.4 from margin-dependent.
- **The other readings.** The wide and narrow readings are graded (correct).
- **CPU.** 719 s against 472 s (+52 %): the narrow refits about 270, the wide refits about 90, the expected Δχ² 15.

**What the two show:**
- On both draws the decision is unchanged.
- Free slip factors go to the edge of their IEC box: k13112's best world on P2, and k13102's pipe-scaling and worn-pump worlds. Δf goes to the edge of the EN 50160 band (k13112).
- The slip leaf brings another class nearer: on k13102 the margin to the nearest other class fell from 5.9 (worn pump, observed) to 2.62 (pipe scaling, expected).
- The band check works on a real rejection, and the rejection survives it.
- On k13112 the wide and narrow readings went ungraded, because their refits from the documented world stopped short.
- The cost rises by 50-125 %, above the work plan's 30-50 %. A6 measures it on the whole block.

#### Review of the H3b build (2026-10-17): findings and what was done

Two reviews of the build at 433f39c: one of the design (the numbers and the rules against DOCONLY-DESIGN and OD1/OD2), one of the code. Every blocking and major point was applied, and the minor points that were clearly right. One half of one minor point was not, for the reason given. Two points are owner choices; the build now takes one reading of each, says so, and can switch.

**Blocking: R3 at the band was not decided at the band** (design B1, code 1).
- **What was wrong.** The expected Δχ² entry kept the competitor's class-best Δf and slip factors, not those of the refit world its D rests on. The trigger read the class-best world. So R3 could rest on a refit world outside ±0.05 Hz while the check said "not needed". In the band check, competitors that lay inside the band stayed documented worlds, and their expected Δχ² was refitted in the documented setting, Δf free to ±0.5 Hz. The reviewer's stand-in shows it: a trim whose own point is at Δf 0.02 is refitted to the no-fault prediction at Δf 0.067 with D = 0.
- **Done.**
  - Each entry records the world D rests on: `refit_setting`, `refit_source`, `refit_df`, `refit_ks` and `refit_rows`.
  - The trigger reads that world for R3. So does the regrade, with decide's own `behind_rejection` and `band_need`.
  - In the band check every class within the window becomes a band world (next point). Each competitor's expected Δχ² is refitted inside the band (`expected_table(..., setting="tight")`): its Δf within ±0.05 Hz, its slip at print.
- **Tests.** `test_the_expected_delta_chi2_records_the_world_it_rests_on_and_refits_inside_the_band` is the reviewer's stand-in through the real Search: documented D = 0 at Δf 0.067, with the entry's `df` 0.04; at the band Δf stays within 0.05 and D lies above power 0.10. `test_the_band_check_refits_the_competitor_inside_the_band` runs the real `primary_expected`, `refit_tight` and `expected_table` through `rules()`. The old code gave REJECT there; it is now BAND_DEPENDENT.

**Blocking: an ACCEPT on an upper bound** (design B2, code 4).
- **What was wrong.** A nearest entry of kind `upper bound` above ln 3 gave `clear`, with a flag only. An upper bound can only fall, so it cannot show "no class within ln 3". This happened on smoke k13102: an ACCEPT on 3.03, which converged at 2.62 after a2d8471.
- **Done.**
  - `clear` needs every entry at or below ln 10 (`EXP_RESOLVE`, the build's own flag threshold) to be more than an upper bound. Otherwise the verdict is `margin-dependent`, reason `upper bound`, and the outcome MARGIN_DEPENDENT says why.
  - An unconverged refit goes on past `EXP_ROUNDS` = 2, up to `EXP_ROUNDS_MAX` = 6 rounds, while its D lies between power 0.10 and ln 10. The entry records its `rounds` and whether it `went_on`.
  - An upper bound within power 0.10 still shows R3. The observed fallback stays, as OD2 allows, with its flag.
  - The word "exact" for a converged refit is corrected: a converged refit is a local minimum from one start.
- **Tests.** In `test_the_margin_rule_is_per_claim` the 3.0 upper bound now gives margin-dependent, as the review asked. It also covers a resolved nearest class with an unresolved one behind it, an upper bound beyond ln 10, one within power 0.10, and the observed fallback. `test_an_unconverged_expected_refit_goes_on_while_its_value_decides_the_margin` covers the extra rounds.

**Major: the slip at print, and the trigger** (design M1, code 7). **Owner choice.** *Taken 2026-10-17: `df+slip`, the owner's session's choice (kept in the follow-up).*
- **What was wrong.** OD1 (b) names the second-answer band as ±0.05 Hz with the slip at print, and B2 (i) asks a rejection's fits to keep the printed slip (design §6 items 3-4). But the trigger read |Δf| alone. On a lone DOL motor Δf and k_s trade almost exactly (design Default 29), and both went to their box edges on the smokes. So a world inside ±0.05 Hz with k_s 1.2 has the speed of one outside it at print, and skipped the check. Such a rejection still counted as REJECT, with a flag. The tight table also kept in-band documented worlds at the IEC slip.
- **Done.**
  - The trigger is a named switch, `decide.band.BAND_TRIGGER`. The default is now `df+slip`: a world behind the rejection with |Δf| > 0.05 Hz, or with a slip factor more than 0.01 from 1, calls for the check.
  - Under `df` (OD1's literal trigger) a rejection whose worlds lie inside the band by Δf but off print is `slip-dependent`. It is not refitted, so it is not confirmed at the band: BAND_DEPENDENT, never a REJECT. That follows design §2.1: a label backed only by worlds with k_s ≠ 1 is reported as slip-dependent, and the labeller's claim rule does not count one.
  - The tight table refits every class-best world within the window that is not yet a band world, the in-band documented ones included, so the deciding worlds are all at print.
  - The record says which worlds lie off the band by Δf (`need.off_band`) and off print (`need.off_print`). A6 can therefore count the checks that ran only because of the slip.
- **Why `df+slip` is the default, and why it is the owner's call.** OD1 (b) says the refit "runs only for the worlds … whose |Δf| exceeds 0.05 Hz", so the default departs from its words. Its stated reason, though, is that it applies B1 (a) and B2 (i) claim by claim (work plan §4), and on a DOL motor the |Δf| test alone does not apply B2 (i). The literal trigger with slip-dependent rejections reported apart is the other reading consistent with the design. It costs no refits, but it would likely put most DOL rejections into BAND_DEPENDENT without a check: on both smoke draws every free slip factor of the best world lay more than 0.01 from 1 (k13112: 0.953 and 1.2; k13102: 0.980). A `df+slip` record holds what `df` needs (`behind`, `need`), so the literal reading can still be applied from the record. The reverse is not true. The cost is about one refit per affected class within the window.
- **Tests.** `test_a_rejection_that_does_not_survive_the_tight_band_is_band_dependent` now has a best world inside the band at k_s 0.85. Under `df+slip` it is checked and survives (REJECT). Under `df` it is slip-dependent (BAND_DEPENDENT), with nothing refitted. The test also checks that both class-best worlds are refitted.

**Major: the censor mark did not read the worlds the margin rests on** (design M2).
- **What was wrong.** The ACCEPT's claim, no class within ln 3, rests on the expected Δχ²'s refit worlds. A G box that stops one of those refits binds the ACCEPT. The censor test read only the class-best worlds fitted to the record.
- **Done.** `censor_record` also reads each expected entry's `refit_rows`. The entry records the rows its refit world presses on, the UV fit's included.
- **Not applied: the window restriction** (code point 5, first half; design M2 called it defensible once the refit worlds are read). On k13102, freeing one box that is not G, the slip leaf, moved the pipe-scaling class from observed 55.2 (build 5) to 2.36. So a class far outside the window can come within ln 3 when a box is freed. Restricting the class-best check to the window would therefore not be conservative. The class-best worlds of every class are still checked, at any distance. The reading is written down for the A7 rules file.
- **Tests.** `test_an_accept_a_g_row_binds_is_censored` adds a refit world on a G edge, which censors, and the observed fallback, which has no refit world. It also adds a class 500 above the best on a G edge, which still censors.

**Major: the stacked station solve fell back on every slip column** (code 2, design m6).
- **What was wrong.** The stacked station solve compared the motors between cases. A Jacobian column of a slip factor changes that motor's full-load speed, so the whole batch fell back to single calls. On k13112 only 1,045 of 5,700 solved simulations were stacked, against 3,047 of 3,997 in build 5. That is most of the smoke's +124 % CPU.
- **Done.**
  - The stacked solve carries each motor's n_fl and its full-load slip per element. The speed iteration and its derivative read them per element: the same float64 values the single call takes from its own motor, in the same order of operations. The motor is neutralised in the structure comparison.
  - `cost.batch_fallback` counts the cases of stacked calls that fell back, by reason, so A6 can measure the share.
- **Tests.**
  - The bit-identity test of §17f (`tests/test_stationbatch.py`) gains two motor variants (k_s 1 + 10⁻⁶ on one unit, 0.8 on another). Every case is still bit-identical to its own call, and the batches stack.
  - `test_the_station_batch_stacks_a_slip_factor_column_on_a_dev_station` (dev ops-f3-004, three cases, no fit) checks that a batch with slip-factor columns is stacked and gives the bits of the single calls.
  - Measured on k13112 below.

**Major: the wide refit pass** (code 3). **Owner choice.**
- **What it is.** With documented primary, wide is no longer build 5's search. It is a refit pass from the documented worlds, as narrow is. On k13102 the wide and narrow refits took most of the extra CPU, and on k13112 both readings went ungraded.
- **Done.** The pass is kept, since dropping a reported reading is the owner's choice. `avmin_compare_runs.py` names each reading's source and lists the readings whose source changed (`source_changed`). Against build 5's records these are wide and narrow, which are not comparable.
- **Owner decision (2026-10-17), built in the follow-up:** the wide and narrow refit passes leave decide's default run and stay behind `--refit-readings on`.
- **Not done here.** One `--setting both` decide diffed against its b6m record, and one run of the slow gold-blind test. Both would exceed this session's two smoke decides; the gold-blind test alone runs four. Both are due before A8.

**Minor points applied.**
- **The tight table not completed** (design m1). After `BAND_STEPS` it was still `done` even when class-best worlds within the window were still documented worlds. It is now `incomplete`, so band-dependent.
- **f_irr's basis** (design m2). Its box [0, 0.1] is twice the narrow setting's generator prior [0, 0.05], so it is numerically tied: now G. `families.json`'s source line no longer says the AV-min-only numbers are "never the generator's". It now says they are judgments made knowing the generator's ranges (design §8 item 1), two of them tied (G).
- **A free UV fit** (design m3). It was refitted in the whole lamp box, so it could leave its class. It is now held on the side its magnitude is on, inside the free fit's own box, and a refit that crosses is not used.
- **The regrade** (design m4, code 8). The need for a check is recomputed from the regraded reasons. A check that is not in the record now gives the regrade's own outcome NEEDS_RERUN, not REJECT. So does a recorded check whose tight best matches the new gold's names when the record holds no intervals at the band. The harness's floor reading carries `needs_rerun`, and an ACCEPT the floor alone does not accept is labelled `accepted_under_grader_tol`.
- **The summaries** (design m5). `summary.md`, decision.md and `avmin_compare_runs.py` label a censored ACCEPT "ACCEPT (censored)". `summary.md` adds the margin (verdict, D, the competitor's kind) and the band check.
- **The UV sleeve-rate edges** (code 5, second half). The lower edge is the sleeve rate's own bound (J); only the upper edge carries the window drift (G).
- **A failure in the band check** (code 6). Any exception, not only the CPU budget, now gives `incomplete` (band-dependent), with its type and message. It gave ERROR.
- **The tight margin's flags** (code 7). These are now in the decision's flags.
- **AVMIN.md** (code 9). P10 has a dated note; the "converged" wording, the entry's field description, the basis table and the §19 rows are corrected; this section gives the batching cause.
- **Tests** (code 10).
  - A stand-in run of `full_pass` and `rules()` with the documented setting primary: documented, wide and narrow readings, their refit records and source settings, the expected Δχ², the censor record and the band check. A "wide" hard-coded back into the full pass or the rules fails it.
  - The band check with the real refits.
  - `iso_bars`, `monotone_required` and `sensor_fault_x_accuracy`, now in `families.json` and compared with the labeller's file.
  - The slow gold-blind test now also compares `expected_dchi2` and `censor` (not run).

#### Checks after the review

At idle priority, BLAS at 1 thread, one process at a time, on the code committed with this section:
- `tests/test_avmin.py -m "not slow"`: 190 passed, 9 slow deselected (182 before the review; 8 new, 7 changed; the slow gold-blind test extended). `tests/test_stationbatch.py`: 11 passed. `ruff check` passes on every changed Python file.
- The slow tests were not run.

**The two smoke decides again.** These use the same bundles and golds as above, on development draws, at agentview_hash 2d0c090b… (the code of this commit); they are not a reported result. Outputs: the scratch folder `avmin-doc/apply/smoke/`.

**k13112.**
- **Decision.** REJECT on R2m, as before.
- **The search's fits** (`hypotheses` without CPU) are identical, bit for bit, to the build's smoke. So the stacked solve's change is exact at scale.
- **The band check** ran on both triggers: Δf −0.5, and the slip factors. Its result is the same: refitted at −0.05 Hz, 8.9 higher, W 0.232, so R2m survives.
- **The margin and the other readings.** The margin has no other class. Wide and narrow are still ungraded.
- **CPU 458 s**, against 767 s at c68d343 and 343 s in build 5 (+34 %). By stage: none 34, singles 107, stage B 24, intervals 153, the band check 82.
- **Stacking.** 4,571 of 5,700 solved simulations were stacked (c68d343: 1,045; build 5: 3,047 of 3,997). No stacked call fell back (`batch_fallback` is empty).

**k13102.**
- **Decision.** ACCEPT, censored, as before.
- **The search's fits** are identical to the build's smoke.
- **The margin.** The pipe-scaling class's expected Δχ² now converges in its first round at **2.618** (the smoke at b0f3207 had 3.03, an upper bound). That is beyond ln 3, so `clear`, about 0.42 from margin-dependent.
- **The world it rests on.** It sits at Δf −0.093 and k_s 1.2, at the edge of its IEC box. It presses on two G boxes, the roughness ratio at 0.25 and the suction minor-loss multiplier at 1.3, so it censors the ACCEPT as well.
- **The UV class** no longer censors on the drift row: its sleeve rate sits at the lower end, which is J. It still censors on u_minor.
- **CPU** 673 s (b0f3207: 719 s; a train does not stack).

#### Not done after the review (for the owner, or before A8)

- **Owner choices:**
  - the band trigger, `df+slip` (built default) or `df` (OD1's words). *Taken 2026-10-17: `df+slip`.*
  - the wide refit pass: keep it (built), or drop it and get wide from a `--setting both` run where it is needed. *Taken 2026-10-17: out of the default run, wide and narrow behind `--refit-readings on` (follow-up).*
  - the censor mark's world set: every class at any distance plus the margin's refit worlds (built), or a narrower set. *Still open.*
  The A7 rules file should name all three.
- **Before A8:** one `--setting both` decide of a development draw diffed against its b6m record (only the profile points' `df` key should differ), and one run of the slow gold-blind test, which now also compares `expected_dchi2` and `censor`.
- **The regrade's trigger.** The regrade applies the record's trigger. Reading a `df+slip` record under `df` needs a one-line option (`band_need(..., trigger="df")`), which is not built.
- **Cost.** The `df+slip` trigger and the tight table's refits of the in-band classes add refits to DOL rejections. A6 measures them (`band_check.need`, `band_check.cpu_s`) and the fallback share (`cost.batch_fallback`).

#### Not done

- **A6, the fresh-block rerun** (k13062-13121 at the branch head, the cost pilot under the documented setting) is the owner session's.
- **The A7 rules file:** the reading (`--expect-reading documented/ticket`), N, the T_fit parameters, and the choices above.
- **`classify_rejects.py`** (research repository, frozen with its predictions) does not know BAND_DEPENDENT or MARGIN_DEPENDENT. A transcription for the calibration predictions should report them apart, like R2m.
- **The expected Δχ² for the other readings** (documented/labeller, wide, narrow) is not computed: their R3 at the three margins stays on the observed Δχ², reported only.
- **Δf and k_s near-degeneracy on lone DOL motors** is untested at scale (A6). On both smoke draws some slip factors went to the edge of their box.
- **The refitted readings.** The wide and narrow readings can go ungraded when their refits from the documented world stop short (k13112). More rounds, or a start of their own, would cost CPU on every draw. *Since the follow-up they run only with `--refit-readings on`.*
- **The `why` texts** in `narrow_refits` and `wide_refits` keep build 4's words ("its wide world"). With the documented setting primary, they mean the source world in the documented setting. *Done in the A6 fixes (2026-10-17): they name the primary setting's world.*

#### Follow-up (2026-10-17): T_fit as a grading setting, and the refit readings behind an option

Two owner decisions of 2026-10-17, built on 945f3ec. Work plan items A5 and A9 (OD8b); the wide refit pass of the review's "Not done after the review". No decide was run on a development draw (the fresh-block rerun, A6, is the owner session's).

**OD8b: T_fit is a setting applied when decisions are graded, not a code constant.** The calibration (A8, 30 draws) sets T_fit after its run, and that must change no code and no agentview_hash.
- **decide applies R1 at `--t-fit T`** (default: the search's constant `T_FIT`, 1.5). R1 is `r1_reasons` (pure): the pooled χ²_ν of the primary reading's best world above T. Its text is build 5's (`chi2_nu 1.351 > 1.25`).
- **The record:**
  - `t_fit`: the value applied, the default, its source (`default` or `setting`), the search's T_FIT and the rule (`T_FIT_RULE`), written at the start of every decide;
  - `fit_check` (`fit_check_record`, pure): the statistic (`chi2_nu`), the reading (documented/ticket), χ²_ν, the T_fit applied, whether R1 fires and the search's T_FIT, beside χ², n, k and the per-tag χ²/n;
  - decision.md names both.
- **The search does not change.** Its own `T_FIT` (`fit/search.py`: the stop target, the F2 single rule and the parsimony rule that pairs are not candidates) stays the constant 1.5, whatever T_fit R1 applies; `parsimony.search_T_fit` names it in the record. `T_FIT_READINGS` (R1 reported at 1.25, 1.5, 2, 3 and ∞ in every reading) is unchanged. *(Review of the follow-up, m3:)* the text of `parsimony.reading` ("passes the fit check (chi2_nu <= T_fit)") is unchanged, so that a `--setting both` record still diffs cleanly against build 5's. The T_fit it names is the search's `T_FIT`, 1.5 (`parsimony.search_T_fit`), not R1's.
- **The regrade: `research/avmin_regrade.py --t-fit T`.** It re-applies R1 at T to each record from its recorded χ²_ν, with no refit, and then everything downstream of it as decide does:
  - the reasons;
  - whether a band check is needed (`needs_band_check`). None needed: decide's own record of that (`band_not_run`). One needed: regraded from the record, or NEEDS_RERUN when the record does not hold it (as under a new gold);
  - the outcome, the flags, the unlogged-input reading and `fit_check`.
- **Without `--t-fit`** a record is regraded at its own T_fit (`record_t_fit`: `fit_check.T_fit`; build 5's records 1.5). A `--t-fit` equal to the record's own is the same as none, byte for byte. Each line records `t_fit` (the record's and the one applied) and the regraded R1; summary.md names the T_fit.
- **Which way the regrade can go.**
  - Lowering T_fit can only add R1. R1 rejects whatever else holds, so no band check is needed and none is missing: the regrade equals a decide at the lower T_fit, byte for byte.
  - Raising it can remove R1. A rejection that then rests on R2 or R3 needs the band check that R1 kept the decide from running. When a world behind it lies off the band or off print (the trigger `df+slip`), the outcome is NEEDS_RERUN; the check's `why` says that R1 at the record's T_fit kept the decide from running it (review of the follow-up, m1). When none does, the check is "not needed" and the rejection stands.
  - So byte identity with a decide holds at the record's own T_fit and when lowering it. When raising it, the decision, reasons, flags and detail are a decide's. A "not needed" check is then decide's own record (`band.band_unneeded`, with `rule`) but for `cpu_s`, which is 0.0 because the regrade fits nothing (review of the follow-up, m1: it was a record of the regrade's own, without `rule`).
  - On a line with a gate tol, the floor reading and the `accepted_under_grader_tol` label are graded at the same T_fit (review of the follow-up, M1).
- **A build 5 record** (wide primary) keeps its recorded R1 without `--t-fit`, as before; with it, R1 is `r1_reasons` on wide/ticket.
- **The tools.** The harness's `run` and `avmin_calibrate` pass `--t-fit` (and `--refit-readings`) to decide (`add_grading_options`, `decide_extra`). Each results.jsonl row carries `t_fit` and `readings_run`; calibration.json gains `t_fit_applied` and each draw's `t_fit` and `refitted_readings`. `avmin_tfit_rule.py` says how its result is applied (`reads_as`).
- **For A7 and A9.** The calibration runs at the default T_fit. The T_fit rule script gives T_fit from calibration.json's χ²_ν, and `avmin_regrade.py --t-fit <T_fit>` applies it to the calibration's records (and to any later run). So the answer to §17j's question ("R1 read at T_fit over the frozen search, or a new `T_FIT` constant and the rerun") is the first: the rules file names a T_fit, not a code change.

**Two regrade fixes, found while building it** (both needed for "exactly as decide would"):
- **A rejection that needs no check.** When the regraded reasons needed no check (R1 at a lower T_fit, or a gold under which the best world grades correct), the regrade kept the record's band check. decide records "not run" then; so does the regrade now (`band_not_run`). Before, a check the record held stayed in the regrade, and its tight margin's flags came with it.
- **A check of status "not needed" or "slip-dependent"** was written anew by the regrade, with a "regrade:" reason. It is now kept when the regraded rejection rests on the same worlds (`behind` and `need` equal). So a regrade at the record's own gold and T_fit gives its band check byte for byte.

**The wide and narrow refit passes leave the default run.** They are secondary readings now. Their refits from the documented worlds cost CPU (k13102: about 360 of 719 CPU-s at b0f3207) and can stop ungraded (k13112).
- **The default** (`DEFAULT_SETTINGS` = documented alone, `--setting documented`):
  - the Context builds no wide or narrow world (documented and tight only);
  - `full_pass` makes no wide or narrow refit (`Search.narrow_pass` is not called);
  - the record holds no wide or narrow reading, refit record or flag.
- **`--refit-readings on`** (`REFIT_SETTINGS` = documented, wide, narrow) restores both passes and readings as the H3b build ran them, for a stage-2 sensitivity run. It goes with `--setting documented` only.
- **`--setting both`** (wide primary, narrow refitted from it) still runs build 5's narrow refits and build 5's rules (`rules_wide`, R1 at 1.5 by default).
- **The record says which readings ran:** `readings_run` (the primary setting, the refitted ones, those not run, and the option), and decision.md lists them. *(Review of the follow-up, m4:)* `requested` lists the refit passes asked for, and `refitted` those that finished (set after the full pass). When the decide stops before they finish (OUT_OF_SCOPE, R0, or R4 or ERROR before or inside the full pass), `stopped` gives the decision, its rules, the passes not finished and those begun (`partial`).
- `--magnitude-interval both` profiles the settings that run, so with the default it profiles documented alone.
- The R4 note under "Choices made in this build" (the CPU budget running out in the wide or narrow refits) now applies only with `--refit-readings on`, or to narrow under `--setting both`.
- A default run at this commit has no wide or narrow readings. `avmin_compare_runs.py` then lists no source for them.

**`BAND_TRIGGER` stays `df+slip`**, the owner's session's choice of 2026-10-17 (the review's owner choice, now taken; §19).

**agentview_hash** changes (`decide/pipeline.py`, `decide/report.py`, `__main__.py`): 7c43a00c… at this commit. The documented reading's rules are the same at the default T_fit. A decision can still differ from 945f3ec's in two ways: through the CPU budget, since the wide and narrow refits ran at step 7 before the expected Δχ² and the intervals, so an R4 there is gone and later stages have more budget; and through the flags of ungraded wide or narrow readings, which are gone.

**Tests** (stand-ins; no simulation except the Context build of dev ops-f3-004):
- `test_t_fit_is_a_grading_setting_the_regrade_reapplies_from_the_record`. Four documented stand-ins with χ²_ν 1.351 are decided at T_fit 1.5 (ACCEPT, BAND_DEPENDENT, MARGIN_DEPENDENT, a REJECT that needs no check) and at 1.25 (each an R1 REJECT, with no band check run). The regrade of the 1.5 record at 1.25 equals the decide at 1.25 byte for byte: decision, reasons, flags, outcome detail, censor mark, unlogged-input reading, band check, fit check and readings. A regrade at each record's own T_fit is byte-identical to the record and to the regrade without `--t-fit`. Back from 1.25 to 1.5, the ACCEPT and MARGIN_DEPENDENT are the 1.5 decide's byte for byte, the in-band REJECT stands ("not needed"), and the BAND_DEPENDENT is NEEDS_RERUN.
- `test_a_regrade_at_the_records_own_t_fit_keeps_its_band_check_byte_for_byte`: a slip-dependent check (trigger `df`) and a "not needed" check, regraded under their own gold; a rejection the new gold removes gets "not run".
- `test_t_fit_in_build_5s_rules_and_the_regrade_of_a_wide_record`: `rules_wide` at 1.25 and the regrade of a 1.5 record at 1.25, both ways.
- `test_r1_as_a_grading_setting_reproduces_build_5s_saved_records`: on the 20 saved build-5 records (b6m-fresh2-20261013), `r1_reasons` at 1.5 gives every recorded R1 reason byte for byte, each record is reproduced with and without `--t-fit 1.5`, and at 1.25 R1 fires exactly where χ²_ν > 1.25 (skipped when the records are absent; they were present).
- `test_decide_records_its_t_fit_and_the_tools_pass_it`: decide's `t_fit` record (default, 1.25, inf), the refusal of 0, −1 and nan; the harness's and the calibration tool's pass-through and their records; `avmin_regrade.py --t-fit` on two record folders, where the lines at the records' own T_fit are byte for byte the lines without it.
- `test_the_default_decide_runs_no_wide_or_narrow_refit_and_the_option_restores_them`: the default full pass calls no `narrow_pass` and its record has documented readings only; `REFIT_SETTINGS` calls it for wide and narrow and has both readings; the default Context builds documented and tight only; `readings_run` for the default, `--refit-readings on`, `--setting both` and `--setting wide`; `--refit-readings on` with `--setting both` is refused.
- `test_setting_both_still_runs_build_5s_narrow_refits_and_rules`: the F3 stand-in with (wide, narrow) runs the narrow refits and `rules_wide` (no `primary`, margin or band check; R1 at 1.5).
- Changed: `test_the_magnitude_interval_switch_reaches_decide_and_the_harness` (`--magnitude-interval both` with the default profiles documented alone; with `--refit-readings on`, all three).

**Checks.** At idle priority, BLAS at 1 thread, one process:
- `tests/test_avmin.py tests/test_stationbatch.py -m "not slow"`: 208 passed (197 and 11), 9 slow deselected, 181 s wall. Before the follow-up: 190 and 11; 7 tests are new.
- `ruff check` passes on every changed Python file.
- The slow tests were not run.

**Not done:**
- No decide on a development draw: the fresh-block rerun (A6) at this commit is the owner session's.
- The review's two checks before A8 are still due: one `--setting both` decide diffed against its b6m record, and one run of the slow gold-blind test.
- The regrade's trigger option (`band_need(..., trigger="df")` from a `df+slip` record) is not built; with `df+slip` taken it is not needed.
- The censor mark's world set is still an open owner choice.

#### Review of the follow-up (2026-10-17): findings and what was done

The review of the follow-up (6d5bcca) found it sound, with one major point. All five minor points were applied too.
- **M1 (major): the regrade line's floor reading ignored `--t-fit`.** `regrade_line` called `avmin_harness.floor_reading(gold, rec)`, which regraded at the record's own T_fit. So under `--t-fit` the floor reading (decision, reasons, `needs_rerun`) and `accepted_under_grader_tol` were not those of a decide at the applied T_fit. The review's probe showed both directions: a false rerun signal at 1.25, and a label blaming the tol at 1.5. **Done:** `floor_reading(gold, rec, t_fit=None)` passes its T_fit to `regrade_record`, and `regrade_line` passes the line's. The harness's own rows keep the default (the record's own T_fit).
- **m1: a regrade to a higher T_fit was not decide's record in `band_check`.** **Done:** the "not needed" and "slip-dependent" records are built by one pure function, `decide/band.py: band_unneeded`. `band_check` uses it, and so does the regrade, with `cpu_s` 0.0. The "not in the record" `why` names its cause: R1 at the record's T_fit when the record's reasons hold R1, else the record's gold. The byte-identity statement is under "Which way the regrade can go".
- **m2: no test showed `--t-fit` reaching `rules()` through `decide()`.** **Done:** a test with decide's stages after the parse stubbed (below).
- **m3: outdated statements.** **Done:** dated notes in the §3 status, §8, "The rules" and the §19 header (parsimony reads the search's `T_FIT`, not R1's), a note on `parsimony.reading` under "The search does not change", and "off the band or off print (df+slip)" under "Which way the regrade can go".
- **m4: `readings_run` listed requested refits as done.** **Done:** `requested`, `refitted` set after the full pass, and `stopped` (`finish_readings_run`).
- **m5: the calibrated T_fit has no carrier besides command-line flags.** **Done:** the harness's `run` and `avmin_calibrate` check `--t-fit` before anything starts (`t_fit_arg`: a positive number, inf allowed). The results rows carry `t_fit_source`. summary.md and calibration.md say "R1 at T_fit 1.5 (the default: no --t-fit given)" or "(--t-fit)", and name the regrade command that applies a calibrated T_fit. **For A7 and A15 (not in this repository):** the A7 rules file and the A15 frozen record must name the T_fit and the exact command that applies it, `research/avmin_regrade.py --name <name> --runs <run folders> --t-fit <T_fit>`, over the calibration's records and every later run's.

**agentview_hash** changes again (`decide/band.py`, `decide/pipeline.py`, `decide/report.py`): a84353cc… at this commit (it was 7c43a00c… at 6d5bcca). The decisions and the band check of a decide are unchanged: `band_unneeded` writes the same keys in the same order. `readings_run` gains `requested` and `stopped`, and `refitted` now holds only the passes that finished.

**Tests** (stand-ins; the parse of dev ops-f3-004 in one of them):
- New: `test_the_regrade_lines_floor_reading_follows_t_fit` (M1). A gate-tol documented stand-in (χ²_ν 1.351, the gate's tol 5, its floor 0.01) is decided at 1.5 (ACCEPT; floor reading NEEDS_RERUN, labelled) and at 1.25 (R1). The regrade line of either record at the other's T_fit has the floor reading and label the harness gives the other decide. At the record's own T_fit the line equals the line without `--t-fit`.
- New: `test_decide_passes_its_t_fit_to_the_rules_and_records_the_refit_passes_that_finished` (m2, m4). With the Context, Search, class stage, full pass, expected Δχ², intervals, censor mark and leak check stubbed, `decide(..., t_fit=T)` and `agentview decide --t-fit T` (also with `--refit-readings on` and `--setting both`) hand T to `rules()` (1.5 when none is given). `readings_run` lists the passes requested and finished. An R4 inside the wide refits gives `refitted` [] and `stopped` (R4; not finished: wide, narrow; partial: wide), and decision.md says so.
- New: `test_the_tools_check_t_fit_up_front_and_name_a_default_t_fit` (m5).
- Changed: `test_t_fit_is_a_grading_setting_the_regrade_reapplies_from_the_record` (a "not needed" check after raising T_fit is decide's but for `cpu_s`; the NEEDS_RERUN `why` names R1), `test_decide_records_its_t_fit_and_the_tools_pass_it` (`t_fit_source`, calibration.md) and `test_the_default_decide_runs_no_wide_or_narrow_refit_and_the_option_restores_them` (an OUT_OF_SCOPE decide lists the requested passes as `stopped`).

**Checks.** At idle priority, BLAS at 1 thread, one process: `tests/test_avmin.py tests/test_stationbatch.py -m "not slow"`: 211 passed (200 and 11), 9 slow deselected, nothing skipped, 180 s wall. `ruff check` passes on every changed Python file. The slow tests were not run, and no decide ran on a development draw.

**Still due before A8** (unchanged): one `--setting both` decide of a development draw diffed against its b6m record, and one run of the slow gold-blind test.

#### A6 fixes (2026-10-17): the band check grades the band's lowest world it found, and five smaller fixes

These are items 1-4 of §10 of the A6 note, built on 703108f (research repository, `opsbench/pilots/RESULTS-AVMIN-H3B-A6-2026-10-17.md`; its §9 lists the defects D1-D7). Nothing else changed: no other rule, box, constant or reading.
- **Not part of this commit:** the k13064 R2a pattern (F2 does not continue a stalled single inside the screen), the open question of grading a budget-stopped main best world, the A7 and A11 text (§10 item 5), and the process items (§10 item 6: D7's dated correction, the compare tool, the wide worlds in the documented setting).
- **Not changed:** the narrow and wide refits and every other fit keep the shrunk box after an ISO 9906 2B projection. Only the band refits fit in the whole band box from the projected point.

**D1: the band check graded a world that its own record showed is not the band's best** (`decide/band.py`, `decide/pipeline.py: band_outcome`).
- **What was wrong.**
  - On k13088 a one-round band refit left the trim at 4.377 ("no decrease at a fresh Jacobian", not converged), and the check graded it R2b. Its own profile at the band then found the reference fit 2.99 lower, at trim 6.344, inside the tol.
  - On k13104 the band refit stopped after an ISO 9906 2B projection at χ² 17,284 (χ²_ν 1.743), 7,273.6 above the band world its profile found. The check graded the failed world and found "there ACCEPT".
  - `refit_tight` ended on the first unconverged stop that was not a budget stop, from one start. The tight best was checked neither against the band worlds the check found nor against T_fit. So the premise "the tight best is then the band's best" failed, and the record still said status "done".
- **The refit** (`refit_tight`, `_band_start`):
  - After a round whose as-built left ISO 9906 2B (projected and refitted inside the shrunk box, as every fit is), the next round fits in the whole band box from the projected point, with a fresh Jacobian. This is §19's not-built row, built for the band refits only. `Search._fit_done` now keeps the projected point on the fit (`HFit.projected`). Only the band refits read it, and no record holds it.
  - After any other round that stopped on its budget, the next goes on from its point and Jacobian, as before.
  - A start ends when a round that was not projected converges or stops for another reason, when a round stalls (0.02), or after `BAND_ROUNDS` rounds.
  - When the first start ends unconverged on a stop that is not its budget, a second start goes on by the same rounds: the band box's centre with the world's fault parameters (`Search.narrow_centre`, F3's second start for the narrow refits).
  - The lowest χ² of every round is kept. The record lists each round (its start, where it came from, whether it was projected, whether it stalled), the round kept and the second start.
- **The grade** (`band_outcome`, pure, so the regrade applies it from the record; `lowest_band_world`):
  - R2 at the band grades the lowest band world of the tight best's class that the check found. That is the tight best, or a lower point of its own magnitude profile at the band: the refit of the best world's point, a point with the magnitude held, or the reference fit. Every such point is a world of that class (the profile holds the magnitude on its present side and the other fitted faults on their class's side). Points are compared by the hydraulic χ², as the profile measures it. The comparison is strict, with no tolerance.
  - A profile point's record gives its profiled magnitude only, plus the UV lamp's, which the UV block fits apart from the hydraulic world. When the magnitudes the record gives there reject (R2m or R2b), the rejection survives whatever the others are. When they do not, and another magnitude graded against a tol is not in the record there, the check is incomplete. *Review of the A6 fixes (2026-10-17): a profile point now records every magnitude of its world and its answer names, so a lower world is graded on all of them; this rule now acts only on records made at cb6bfa8 or before (section "Review of the A6 fixes" below).*
  - R3 at the band rests on the tight best's prediction (its margin's target). When the check found a lower band world of that class and the survival would rest on R3 alone, the check is incomplete.
  - A tight best world whose χ²_ν is above T_fit, while the documented best world's is not, is a failed refit: the check is incomplete. `band_outcome` takes R1's T_fit (decide's `--t-fit`, and the regrade's), so a regrade at another T_fit gives a decide's band verdict from the record.
  - An incomplete check is band-dependent, as before.
- **The record** (`decision.json: band_check`):
  - `fits_status`: whether the check's fits finished (done) or were stopped by the CPU budget, the steps or a failure (incomplete);
  - `status`: the check's verdict, done or incomplete. It is incomplete when the fits stopped, or when they finished but the rejection cannot be confirmed;
  - `incomplete`: why; `primary_chi2_nu`: the documented best world's χ²_ν;
  - `graded`: the world graded (id, where the check found it, χ², how far below the tight best, the magnitudes its record gives, those it does not, and its grade).

**D2: the check's flags reach the decision's flags.**
- `documented_flags` adds: "band check incomplete: …" with each reason; the tight best's stop when it did not converge, with the round kept; the graded world when it is not the tight best; and the tight intervals' flags (`interval_flags`). The last three are prefixed "at the second-answer band:", as the tight margin's flags already were.
- `outcome_detail` says, for a surviving rejection, which rules survive and which world was graded ("R2b (survives the second-answer band: there R2b; graded: …)"); for a band-dependent one, the world graded; and for an incomplete check, why ("its band check is incomplete (…)").

**D3: the margin record keeps its target world's stop.** `margin_verdict` records `target` (the id, converged and stop of the world the expected Δχ² is measured from) and, beside a competitor, flags a target that did not converge: "the margin's delta chi2 is measured from …, which did not converge (best stop: budget) …". This is build 5's "best stop: budget" flag; k13083's margin had lost it. The band check's tight margin names the tight best as its target.

**D5: f_irr's lower edge is J.**
- `families.json` adds `f_irr_lo_basis` J. The lower edge 0 is the physical limit of a fraction, which cannot be negative, so freeing it adds no world. It takes the row's own basis: design §6 item 5 lists the irreversible fraction as J.
- The upper edge 0.1 stays G: it is twice the narrow setting's generator prior (the review).
- `BaseWorld.binding_rows` reads any row's `<row>_lo_basis`. Before, only the leak exponent's lower edge (G) had one.
- In A6 this changes no mark: k13082 is censored by rows 3 and 7 as well.

**D4: calibration.md** (`research/avmin_calibrate.py`).
- The decision column labels a censored ACCEPT "ACCEPT (censored)" (the harness's `decision_label`, as summary.md does).
- A new column, "margin: verdict, D (kind)" (the harness's `margin_cell`), stands beside the observed Δχ², which is now headed "competitor, observed dchi2 (kind)". For k13102 that reads "clear, 2.62 (converged)" beside the observed 2.362. *Review of the A6 fixes (2026-10-17): the column is now "margin: verdict, [class,] D (kind)" (`avmin_calibrate.margin_cell`): D as the record gives it, as the observed column prints its value, and the margin's competitor class when it is not the observed column's. summary.md keeps the harness's cell (D to 3 significant figures).*
- calibration.json's per-draw entries gain `margin_kind`.

**D6: the slow gold-blind test's last assertion.**
- 48e2046 wrote `e == REJECT and a != e or e == REJECT`, which reduces to `e == REJECT` by operator precedence.
- Its intent is that the gold changes the grade only. The test now asserts that the other gold's decision is REJECT on R2a, and that the plain run's decision differs and holds no R2a.
- Checked against the saved records of A6's run of the slow test (plain, no plant.inp and garbled: ACCEPT; the other gold: REJECT on R2a, band check survived): the new assertions hold. The slow test itself was not run.

**Cosmetic.**
- Step 7's label names the refit passes that run: "full-resolution pass" by default. Build 5's run (`--setting both`) keeps "full-resolution pass and narrow refits".
- The `why` texts of `narrow_refits` and `wide_refits`, and F3's note, say "its <primary setting> world". In build 5's run that is "its wide world", unchanged.

**Tests** (fast, stand-ins; no simulation):
- `test_a6_the_band_refit_goes_on_after_a_2b_projection_and_after_an_unconverged_stop`, on scripted fits:
  - k13104's pattern: a projected round at 17,284.3 is followed by a fit from the projected point with a fresh Jacobian, kept at 10,012.5;
  - k13088's pattern: an unconverged "no decrease" round is followed by the centre start, whose rounds go on and are kept where they fit lower;
  - a second start that fits worse; a stall that ends a start and takes no second start. No fit stays in `search.fits`.
- `test_a6_the_band_check_grades_the_lowest_band_world_of_the_class_it_found`, through `rules()`:
  - k13088's pattern: the profile's reference fit, 2.99 below, inside the tol: BAND_DEPENDENT, there ACCEPT (the old code gave REJECT), with the graded world, the outcome detail and the D2 flags;
  - k13114's pattern: the lower world also misses the tol, so the rejection survives on it;
  - no lower world: the tight best is graded;
  - a pair whose lower world's record lacks the throttle's magnitude: incomplete; with the throttle not determinable at the band: it survives on R2m;
  - an R3 at the band resting on a tight best with a lower band world below it: incomplete; without one, it survives.
  - Each regrade at the record's own gold and T_fit gives the record back.
- `test_a6_a_band_refit_above_t_fit_is_a_failed_refit_and_the_check_incomplete`: k13104's pattern. The check is incomplete at T_fit 1.5 (χ²_ν 1.730). The regrade at 2.0 and a decide at 2.0 give the same complete check, graded on the profile's lowest point.
- `test_a6_the_margin_record_keeps_its_target_worlds_stop` (D3) and `test_a6_calibration_md_labels_a_censored_accept_and_shows_the_margin` (D4).
- Changed: `test_the_binding_rows_carry_their_basis_codes` and `test_the_documented_setting_copies_the_labellers_documented_table` (D5); `test_a_band_refit_stays_inside_the_second_answer_band_and_off_the_record` (the new record fields); the slow gold-blind test (D6).
- Every new test fails on 703108f's code (checked in a scratch export of that commit with only the new test file).

**Smoke: the band check alone on two saved A6 worlds.** These are development draws; it is not a decide and not a reported result. A driver in the session's scratch folder (`avmin-a6fix/build/smoke_band.py`) did, for each draw:
- rebuilt the Context from the rendered bundle (`bundles/calib/k<k>/r1`, every file's sha256 equal to the A6 record's);
- replayed `Search.run`'s first no-fault fit, so the masks and the VFD input variance equal A6's (checked);
- evaluated the record's documented best world at its saved point (its χ² equal to the record's, difference 0.0) and made its threshold twins as the full pass does;
- ran `band_check` with the record's reasons, margin, gold, documented intervals and T_fit.

Results:
- **k13104.** Round 1 was projected and stopped at 17,284.3 ("no decrease"). Round 2, from the projected point in the whole band box, reached 10,016.46 (budget; projected again). Rounds 3-4 fitted higher. Kept: round 2, χ²_ν 1.010 (A6: 17,284.33, 1.743). The profile at the band found its lowest point at trim 11.916, χ² 10,010.94, 5.52 below; the check graded it. The interval is [9.054, 12.060], W 0.2004, undecided and decided by the estimate: not determinable, R2m at the band (borderline). **The rejection survives: REJECT on R2m.** A6 had BAND_DEPENDENT ("there ACCEPT") on the failed refit.
- **k13088.** Its own point stopped at 8,294.64 ("no decrease"). The second start from the band box's centre made four rounds (8,338.5, projected; 8,310.6; 8,335.8; 8,335.4) and did not fit lower, so the first round is kept. The profile is A6's, point for point. The check graded its reference fit, trim 6.344 at 8,291.65 (2.99 below), inside 6.442 ± 1: no R2b. W 0.131, undecided, determinable by the estimate: no R2m. The margin is clear. **BAND_DEPENDENT, there ACCEPT.** A6 had REJECT (R2b survives).
- **CPU.** The band check took 126.6 CPU-s on k13104 (A6: 98.5) and 128.3 on k13088 (A6: 110.6). The refits took 48.4 and 31.6 CPU-s (A6: 11.2 and 3.5). The two runs took 278 CPU-s in all.
- The smoke ran on this code before two text-only edits: a flag's wording and a docstring.

**agentview_hash** 734b756b… at this commit (a84353cc… at 703108f).
- Decisions can change only through the band check of a rejection.
- An ACCEPT's censor mark can change through f_irr's lower edge; none does in A6.
- Flags and `outcome_detail` change where the check ran, and where a margin's target did not converge.

**Checks.** BLAS at 1 thread, one process (normal priority):
- `tests/test_avmin.py tests/test_stationbatch.py -m "not slow"`: 216 passed (205 and 11), 9 slow deselected, 187 s wall. Before: 200 and 11; 5 tests are new.
- `ruff check` passes on every changed Python file.
- The slow tests were not run.

**Choices made here (for the owner or the A7 rules file):**
- The second start is F3's: the band box's centre. There is no far test: it runs on every unconverged stop that is not a budget stop.
- After a projection, the next round starts from the projected point even when the shrunk-box refit converged, since that converged in the shrunk box only.
- A lower band world whose record lacks a graded magnitude makes the check incomplete when the known magnitudes do not reject. The UV lamp's magnitude is taken from the tight best. *Review of the A6 fixes: since a profile point records every magnitude, this acts only on records made at cb6bfa8 or before.*
- An R3 at the band that rests on a tight best with a lower band world of its class below it is incomplete. The note named R2 grading; this applies the same rule to R3. *Review of the A6 fixes: kept, and open for the owner (section "Review of the A6 fixes", point 1).*
- A tight best above T_fit is incomplete even when the profile found a band world below T_fit.

**Still due (not done here):**
- **The A6 rerun of the fresh block at this commit** needs the owner's OK: about 3.5 CPU-h, plus what the extra band refits add on the rejections (the smoke: about +20-30 CPU-s a check).
- **The `--setting both` regression decide and the slow gold-blind test**, again, since agentview changed. Step 7's label and the `why` texts keep build 5's words in that run, so its diff should still be clean.
- **A7 and A11 text** (§10 item 5) and the process items (item 6).
- *Review of the A6 fixes (2026-10-17):* a regrade by this commit's `avmin_regrade.py` does not reproduce a record made at 703108f or before that holds a band check. D2 changed its flags and `outcome_detail` on all 8 of A6's band-checked records, and D1 changes k13088's decision and k13104's `survives` and `tight_outcome`; the tool then says "the record is not reproduced under its own gold". So compare runs record against record (`avmin_compare_runs.py` on the rerun), not by regrading old records.

#### Review of the A6 fixes (2026-10-17): findings and what was done

Two reviews read cb6bfa8: one the band check (D1, D2), one the rest (D3-D6 and the cosmetic edits). Neither found a blocking point. Both found the fixes inside the task, with no other rule, box, constant or reading changed. One point was major, eight minor. The changes below are in one commit on cb6bfa8. Nothing else changed: no rule, box, constant or reading beyond these points.

**1 (major): "incomplete" could turn on χ² differences of hundredths.**
- **The finding.** `lowest_band_world` takes any profile point strictly below the tight best, and a point's record gave only its own magnitude. On a gold with two magnitudes, a lowest point in one magnitude's profile left the other "unknown", so the check was incomplete (BAND_DEPENDENT) whenever the known magnitude graded correct. An unconverged tight best's profile almost always has a "best refit" point a little below it. On A6 the graded world is a profile point on k13067 (0.032 below), k13075 (0.017), k13115 (0.040) and k13112 (0.096). k13075 kept its REJECT only because worn_pump's best-refit point (0.0174 below) lies below leak's (0.0003 below). Moving leak's point to 0.0175 below flips k13075 to BAND_DEPENDENT, though worn_pump at that world (about 14.50) is still R2b. No A6 decision changes: R2m or the profiled magnitude rejects.
- **What was done (the review's option (a), no tolerance).** Each profile point now records its world's answer names and every magnitude (`fit/classes.py: world_answer`, read by `fit/interval.py: hyd_interval`). These are computed as `make_cands` computes a candidate's: every fitted fault's magnitude, counted or not, and a low level read from the logged source level when it counts. `lowest_band_world` grades every magnitude at the lowest band world, so "unknown" is empty. A point whose answer is not the tight best's is not a world of the class and is not taken. The profile holds the fitted faults on their class's side, but not the low level read from the logged level, which can cross its minimum. A record made at cb6bfa8 or before keeps the old reading: the profiled magnitude only, the others "unknown".
- **Records.** Every profile point in `decision.json: magnitude_interval` (the documented reading's and the band check's) gains `answer` and `mags`. The `--setting both` regression decide will show them as added leaves. The fits and the intervals do not change.
- **Not done: R3 at the band, an owner choice.** An R3 that rests on the tight best, below which the check found a band world of the class, still makes the check incomplete, however small the difference. Recording the magnitudes does not help here: the margin is measured from the tight best's prediction. With a profiled, unconverged tight best that is nearly always the case. The review's options:
  - (i) keep the rule (as built; kept here);
  - (ii) recompute the margin from the graded world: new fits, in a new code path;
  - (iii) count a world as lower only beyond the LM's tolerance (`CONV_DCHI2` 0.02): a tolerance, which the rule for lines may exclude.
  On A6 no R3 at the band rests on a profiled tight best: k13064's tight best names no fault the gold names (R2a) and is not profiled. So no A6 outcome depends on this choice.

**2 (minor): a CPU-budget stop in the check's profile or margin left the check "done".** `hyd_interval` and `expected_table` catch `BudgetExceeded`, so their fits recorded "done", and the tight best was graded with no lower band world searched for. The module docstring, `BAND_RULE` and this file say a check the budget stops is incomplete. That held only for the refits. Now `band_outcome` (pure) makes the check incomplete in two cases: a magnitude profile at the band that the budget cut (its `budget` flag), whatever R2 gives; and an expected Δχ² at the band that the budget cut, when no R2 at the band rejects, since the margin then decides. On A6 no band check came near its budget (at most 797 of about 3,000 CPU-s), so nothing changes there.

**3 (minor): the regrade printed "-" for the documented best's χ²_ν.** A record made before the A6 fixes has no `primary_chi2_nu`. `avmin_regrade.band_from_record` now fills it from the primary reading's `chi2_nu`. k13104's regrade now reads "while the documented best world's is 1.010". The verdict is unchanged.

**4 (minor): the second start's record paired one round's χ² with another round's stop.** `second_start` now gives its lowest round's `chi2`, `stop`, `converged` and `round` together, and its last round's ending apart (`last_stop`, `last_converged`). Which world is kept is unchanged.

**m1 (minor): calibration.md's margin cell.** The harness's `margin_cell` printed D to 3 significant figures (2.62 beside the observed 2.362) and did not name the margin's class, which can differ from the observed column's class. `avmin_calibrate.margin_cell` now prints D as the record gives it, and names the margin's competitor class when it is not the observed column's. summary.md keeps the harness's cell. On A6 the classes are the same on every record.

**m2 (minor): old records and the new regrade.** Added to "Still due" above: compare runs record against record.

**m3 (minor, left as is): two flags for one fact.** When the tight best did not converge and the tight table has a competitor, D2's flag ("the tight best world … did not converge") and the relayed margin flag ("the margin's delta chi2 is measured from …, which did not converge") both appear. Both are reported only. They say different things: which round was kept, and that the margin is measured from where the fit stopped. So both are kept.

**m4 (minor, no code change): the D6 assertion rests on a path the saved records did not run.** In the slow test's other-gold run, the tight best stopped unconverged, so the second start now runs there. The new assertions held on A6's saved records, but the slow test has not run since cb6bfa8. It stays under "Still due".

**m5 (minor, not amended): cb6bfa8's message** says "5 new, 3 changed" tests. Four changed: three fast ones and the slow gold-blind test. This section lists all four.

**Tests** (fast, stand-ins):
- New: `test_a6_review_a_profile_point_records_every_magnitude_and_the_answer_of_its_world` (real Search, Problem and LM on the stand-in station: every point's `answer` and `mags`; `world_answer` equal to `make_cands` for a counted, a sub-threshold and a low-level world). `test_a6_review_a_lower_band_world_is_graded_on_every_magnitude_its_point_records` (k13075's two best-refit points: an old record gives BAND_DEPENDENT, the new one REJECT on R2b at 30.5; a lower point of another answer is not taken; each regrade gives the record back). `test_a6_review_a_cpu_budget_stop_in_the_band_profile_or_margin_leaves_the_check_incomplete`.
- Changed: the band-refit test (the second start's fields, with a case where its last round is not its lowest), the T_fit test (a record without `primary_chi2_nu`) and the calibration.md test (D at the record's precision, the margin's class).
- Each new or changed test fails on cb6bfa8's code (a scratch export of that commit with the new test file): the k13075 test on its decision (BAND_DEPENDENT for REJECT), the budget test on its decision, the profile-point test on the missing `world_answer`, and the three changed tests on their records.

**Checks.** BLAS at 1 thread, one process (normal priority):
- `tests/test_avmin.py tests/test_stationbatch.py -m "not slow"`: 219 passed (208 and 11), 9 slow deselected, 182 s wall. Before: 205 and 11; 3 tests are new.
- `ruff check` passes on every changed Python file. The slow tests were not run.
- **agentview_hash** e867c58c… at this commit (734b756b… at cb6bfa8). Decisions can change only through the band check of a rejection: a lower band world graded on every magnitude, a point of another answer not taken, a budget-cut profile or margin at the band.
- The pure regrade of A6's eight band-checked records (no fit) gives the same band outcomes as at cb6bfa8: k13088 BAND_DEPENDENT (graded on the reference fit), k13104 BAND_DEPENDENT (incomplete, the failed refit), the other six unchanged.
- **Smoke: the band check alone on A6's saved k13088 world**, as before (the driver `avmin-a6fix/build/smoke_band.py`, copied). The profile matches cb6bfa8's smoke point for point (every χ²). Every point records `answer` ['wrong_impeller_or_trim'] and its `mags`. The outcome is unchanged: BAND_DEPENDENT, there ACCEPT, graded on the reference fit at trim 6.344. The second start now reads round 3, 8,310.6, budget. CPU: band check 129.9 CPU-s, 137.0 in all. With cb6bfa8's two smokes, the A6 fixes have used 415 CPU-s of smoke.

**Still due**, as above: the A6 rerun at this commit (the owner's OK), the `--setting both` regression decide and the slow gold-blind test, the A7 and A11 text, and the owner's choice on R3 at the band (point 1).

#### The world R2 grades (owner decision of 2026-10-17, (a))

Two words first. A *world* is one fitted explanation of the data (a fault class with its magnitudes and nuisances). The *lowest* world is the best-fitting one, with the smallest χ².

The A6 note (research repository, `opsbench/pilots/RESULTS-AVMIN-H3B-A6-2026-10-17.md`, §9) left one question to the owner. On the primary reading, R2b graded the best world even when the decide's own magnitude profile had then found a lower world of the same class. On k13075 (A6, 703108f) the best world, a worn pump at 13.926, had stopped on its budget. Its profile found a world 12.99 below it, with the worn magnitude at 15.644, inside the tol, and the R2b still graded 13.926. The A6 fixes had already stopped the band check doing this (D1). The owner chose (a): the main reading follows the same rule.

**The rule** (`decide/pipeline.py: GRADED_WORLD_RULE, graded_world, apply_graded, primary_graded_world, profile_owner`; `decide/band.py: lowest_world_found`).
- R2 on the primary reading grades the lowest world of the best world's class that the decide found. That is the best world, or a point of its own magnitude profile (step 7) with a lower hydraulic χ²: a refit of the best world's point, a point with the magnitude held, or the reference fit.
- A point is taken only when its answer is the best world's and its record gives every magnitude of its world (`answer`, `mags`, since the review of the A6 fixes). The comparison is strict, by the hydraulic χ², as in the band check. The UV lamp's magnitude is the best world's.
- `lowest_band_world` is now `lowest_world_found` on the tight best. The band check keeps taking an older record's points, which give their profiled magnitude only; the primary reading does not, since no older record carries its rule.
- **Gold-blind.** The profiles run before the gold is read, and the choice reads χ² and answer names only.
- **"Found" means found by the profiles.** They stop by their own rules (the early stop on W, the margin stop), so they search only part of the class. `profiled` and `cut` name hydraulic magnitudes only: the UV lamp's profile is never searched for a lower world. A profile that the CPU budget cut, or that failed, keeps no points: `hyd_interval` drops the whole profile on a budget stop, lower worlds included. The record names those magnitudes (`cut`), and a flag says when an R2b was graded after such a cut. The band check makes the same case incomplete; the main reading has no "incomplete" outcome, so it grades the lowest world found.
- **No noise floor.** Any point strictly below the best world is taken, as in the band check since D1. A converged best world can be beaten by less than the LM's tolerance (0.02); the magnitudes graded then differ by convergence noise only, and the flag reads "0.00 below". Requiring a margin (for example 0.02) on both readings would be a separate choice.

**What reads the world graded, and what does not.**
- **R2** grades it. R2a is unchanged: the world has the best world's names. R2m is unchanged: it reads W, not the world's magnitudes.
- **The censor mark** reads it. An ACCEPT whose R2 grades a profile point rests on that world too, so `censor_record` reads the rows its point recorded. `hyd_interval` now records, at each point, the rows its world presses on (`fit/censor.py: point_rows`). A point with no rows recorded is taken as binding.
- **The band trigger** reads it behind an R2b. `behind_rejection` adds the world graded ("R2b: the world graded, …") when it is not the best world, so an R2b graded at a point off the second-answer band triggers the check. The check itself still refits the class-best worlds.
- **The labeller reading** of the primary setting follows the same rule (review of the rule). It usually has the same best world, and grading that world two ways would make the two readings differ for no reason of their own. On a UV train the two best worlds can differ by their UV option only (the ticket's with a sub-threshold lamp, the labeller's without). Step 7 profiles a hydraulic world once, under the ticket best, so the labeller reading reads those records (`profile_owner`; verification below). decision.md's "World R2 graded" line is the ticket reading's.
- **Not changed:** R1 and the margin (the expected Δχ² is measured from the best world's prediction), the band check's tight table (refitted from the class-best worlds, from the best world's own point), and `--setting both` (build 5's wide rules).
- **R3 on the main reading still rests on the best world's prediction,** even when its profile found a lower world of its class: the rejection stands, with the flag. At the band the same case makes the check incomplete (the A6 fixes, option (i), still an owner choice). The two readings treat it differently on purpose: the main reading has no "incomplete" outcome.

**The record.**
- `readings[<primary>/ticket]["graded_world"]` and `readings[<primary>/labeller]["graded_world"]`: the world graded (`id`, `of`, `at`, `chi2`, `below`, `mags`, `unknown` (always empty here), `converged`, `stop`, `df`, `ks`, `rows`, `profiled`, `cut`, `rule`). Every H3b record that reaches the rules has them (not R0, R4, OUT_OF_SCOPE or an ambiguous gold). Where the world graded is the best world, `at` is "the best world", `below` is 0 and the grade is the best world's, unchanged. Where it lies below, `best_world_grade` keeps the best world's own grade.
- **R2b reasons.** On a reading with `graded_world`, every R2b carries `graded_world_id`, `graded_below`, `graded_converged`, `graded_stop` and `graded_magnitude_kind` ("exact" when that world converged), whichever world it is. A converged point can be one whose magnitude the profile held (the best world's own point refitted, or a "lo"/"hi" point): "exact" then means every other parameter converged with that magnitude held. `graded_world.at` says which kind of point it is, and the interval's `ref_certified` says whether a free fit settled the profile. A precondition test that separates the two reads those. F4's `best_stop`, `best_converged` and `magnitude_kind` still describe the best world: read the `graded_*` fields for the world the R2b rests on. An R2b graded below the best world also says so in its detail ("at …, the lowest world of its class the decide found, … below the best world").
- **Flags.** A flag names the world graded when it is not the best world, and adds that R1 and the margin read the best world. F4's flag then speaks of the world graded ("R2b from …, a fit that did not converge"), and there is none when that world converged. A flag says when an R2b was graded after a profile was cut.
- decision.md has a line "World R2 graded" (only when that world lies below the best world, with its stop). Each harness row has `graded_world` (with `profiled` and `cut`); calibration.json's per-draw entries have `graded_at`, `graded_below`, `graded_converged`, `graded_stop` and `graded_cut`, but their reasons are rule names only, so a test of what a rejection rests on reads the harness rows or decision.json. The regrade's `misses` read the world graded and name it (`world`). `avmin_compare_runs.py` gives each line the world graded on both sides, and counts the draws graded below their best world whose decision changed with the best world the same.
- The band check's `graded` record gains `of`, `df`, `ks` and `rows` (the same function). Its rule text names the world graded behind an R2b.
- **Every profile point gains `rows`,** on every run, including the wide-primary `--setting both` regression decide: like `answer` and `mags`, it shows there as an added leaf, not a change.
- **The regrade** grades the world the record graded (`apply_graded`, on the record's `graded_world`: gold-blind, so it holds under any gold). A record without one (made before this rule) is graded at its best world, as its decide did, so it is still reproduced byte for byte. A record made at e1610e5 (the k13075 smoke) is not: its R2b fields have other names, and its labeller reading has no `graded_world`. Compare such records record against record.

**Tests** (fast, stand-ins): `test_a_main_reading_r2_grades_the_lowest_world_of_its_class_the_decide_found`:
- a stand-in of k13075's pattern (k13088's trim numbers, k13075's 12.99) gives an ACCEPT, where the same decide without the profile gives R2b;
- under a gold the lower world also misses, R2b fires there, naming it;
- the reverse: a best world inside the tol and a lower world outside it and off the band, which triggers the band check;
- three profiles with no world below the best world (a point above it, a point of another answer, a point of an older record);
- each regrade gives the record back, and a regrade under another gold grades the world the record graded.

`test_a_main_reading_world_graded_below_the_best_is_read_by_the_censor_mark` covers a G row at the point (censored), a J row (not censored), and no rows recorded (taken as binding). The profile-point test now also checks that points record their rows. The decide stub's censor takes the new argument.

**Reviews (2026-10-17), two independent reviewers of e1610e5: no major defect in the rule; the fixes, in the next commit:**
- the R2b fields: `graded_world` renamed `graded_world_id`; every R2b on a reading with the rule carries the `graded_*` fields and `graded_magnitude_kind`, since a count of `magnitude_kind` (the best world's) would have put rejections made at a converged world down to a budget-stopped one (the A11 test reads them);
- `best_world_grade` kept; the labeller reading graded by the same rule; `profiled` and `cut` recorded, with the flag on a cut;
- the regrade's `misses` and calibration.json read the world graded; decision.md's line in its own paragraph, with its stop; the censor keeps an error row's note; the band rule text names the world graded;
- tests: `test_a_main_reading_review_of_the_rule_records_and_cases` (the old rule's grade; the labeller reading; a cut profile; R2m with an off-tol magnitude inside the tol at the point; R3 with a lower world; a record without `graded_world`; decision.md and the harness row; strict comparison and the UV magnitude on dicts; the censor and another world's graded record) and `test_decide_hands_the_censor_mark_the_world_r2_will_grade` (decide's call before the gold, stubbed after the parse of dev ops-f3-004).
- Left as they are, for the owner: no noise floor on "lower"; the points a budget-cut profile had found are lost; the band check's tight refit starts from the best world's point, not the world graded.

**Smoke (2026-10-17, at e1610e5):** one decide of k13075 under the courtesy runner, 1,376 CPU-s (1,543 in A6). A6's REJECT (R2b on the budget-stopped best world, worn pump 13.926) is now an ACCEPT, censored. R2 graded the worn pump's profile point 3 ("hi", 15.644), 12.99 below the best world and inside the floor tol. The censor mark comes from u_minor (G) at the best world itself, and at the point too (its recorded rows). The labeller reading there still graded the best world (R2b): that was review finding B6, fixed in 565c45f. The regrade at 565c45f reproduces the record. A development draw, not a reported result.

**Verification of the fixes (2026-10-17): a workflow of 10 agents on 565c45f.** One checker per review confirmed each fix, or that it was left for the owner with this section's note. Two hunters looked for new defects, and a skeptic tried to refute each claim. No defect that changes a decision. Fixed in the next commit:
- the labeller reading of a UV train did not see the profile of the hydraulic world it shares with the ticket reading (`profile_owner`, `lowest_world_found(profile_of=...)`);
- `profiled` and `cut` counted the UV lamp, and `cut` a profile that kept its points;
- calibration.json and the harness row lacked what a provenance test reads; the compare tool did not report the world graded;
- two test assertions that could not fail (`and`/`or` precedence) are split; the cut flag's text is asserted;
- `GRADED_WORLD_RULE` names both readings and the kinds of point; this section names `apply_graded`, and records made at e1610e5.
- One claim was refuted: `graded_magnitude_kind` "exact" at a held point matches the stated contract (the note above says how to tell held from free points). Test: `test_a_main_reading_labeller_of_a_uv_train_reads_the_profile_of_its_hydraulic_world`.

**Still due:** the reviews, then the A6b rerun of the fresh block at the commit that freezes this (Sun Oct 18, OD5), the `--setting both` regression decide and the slow gold-blind test. The A7 rules file and the A11 precondition test must say which world R2 grades: a rejection now traces to the world graded, not to the best world.

#### Continued fits (owner decision (B) of 2026-10-17)

**Why.** The calibration's predictions (research repository, the A7 draft of 2026-10-17) expected the precondition to exclude about 3 of the 5 plant types, mostly through known issue 2: best worlds that stopped on their Jacobian budget. On A6's block, 15 of the 20 best worlds stopped that way, after only 3 or 4 Jacobians (a Jacobian costs about 1-21 CPU-s), and 6 of the 7 REJECTs rested on one. The precondition's continued-fit diagnostic continues such a world after the run and would change many of those outcomes, and each change excludes its plant type. The owner chose (B): fix the issue in the decide before the A6 rerun, rather than run as planned (A) or loosen the precondition (C).

**The rule** (`decide/pipeline.py: continue_fits, CONT_RULE, CONT_JAC, CONT_ROUNDS, CONT_BUDGET_S`; called by `full_pass`).
- With the documented setting primary, every world of the full-resolution pass whose fit stopped on its Jacobian budget goes on, after the full pass's own refit and before the threshold twins are made. These are the best world and every class-best world within ln 10 + S of it, in both readings: the worlds the class table, the margin and R2 read.
- Rounds of 4 Jacobians (`CONT_JAC`), at most 6 rounds (`CONT_ROUNDS`), from the last round's point and Jacobian.
  - When the full pass's own refit of a world fitted worse and was set aside, that refit counts as round 1 and is not repeated.
  - **ISO 9906 2B.** A round whose as-built left 2B is projected and refitted inside the shrunk box by `Search.fit`, as every fit is (`Search._fit_done`). The next round starts from that refit's point and Jacobian in the world's own box. That is how the main search's later fits go on (stage B, F2, the full pass's own refit, F3). A projected round whose refit converged ends the world. A world that starts projected and stopped on its budget goes on the same way, and the full pass's own refit of it is exactly that round 1. *Verification of the review's fixes (2026-10-17): the fix had kept the rounds inside a shrunk box. No other loop does that. It dropped an earlier pump's box when a second pump was projected, and it risks k13104's trap, where a shrunk box held a band refit far above a band world. So it was reverted to the main search's way.* The band refits keep their own rule: the whole band box from the projected point.
- A world ends (`ended`) when one of these holds. After each round they are checked in this order: a crossing, then convergence, then a stall, then another stop; then the round cap. The allowance is checked before each round.
  - a round crosses into another class ("crossed", below), a converged round included;
  - a round converges: "converged" when that round is the world kept, else "converged, not kept (above the lowest round)";
  - a round stalls (its χ² changes by less than the LM's 0.02): "stalled", a round that stopped on "no decrease at a fresh Jacobian" included;
  - a round stops for another reason than its budget (`ended` is that stop);
  - it has had its rounds ("rounds");
  - or the stage's CPU allowance runs out ("allowance"): 1,200 CPU-s from the stage's start (`CONT_BUDGET_S`). It is checked before each round, so one round can overrun it. The worlds not reached then stay as the full pass left them (`not_reached`).
  - *Final review (2026-10-18): this list said a round's convergence was "checked first". A crossing is checked first: a converged round that crosses ends "crossed".*
- **The world kept** is the lowest round of the world's own class (its answer's names). A converged round within the LM's 0.02 of the lowest is kept in its place: a round that converged at the same χ² is the certified optimum. A round whose answer crossed into another class (a magnitude across its minimum) ends the world. It is recorded in `crossed` (its round, answer, χ² and how far below the world kept it lay), flagged on the decision, and not kept. So no class loses its only world, and the other class keeps its own worlds, as before (B). A crossed round lower than the best world is not seen by the class table either; the flag gives its χ². Every round is a fit of the search (in `hypotheses`).
- **The budget.** The stage's use is added to the decide's budget afterwards, so the later stages (the expected Δχ², the magnitude intervals) keep the budget they had. The stage never raises: it is never R4. It is skipped (`skipped`) when the decide's budget is already spent (the full pass's last refit can overrun it). The decide still goes on to a decision. A threshold twin, when one is due, raises R4. Otherwise the expected Δχ² falls back to the observed one (`budget: true`), each hydraulic magnitude interval records `budget: true`, the band check runs on its own allowance (`BAND_BUDGET_S`), and the outcome rests on the full pass's budget-stopped worlds as they stopped (for A11, every budget-stopped full-pass world of a skipped stage). An R4 raised later keeps the record. *Final review (2026-10-18): this said the stage was skipped "since the later stages could not run anyway". They run, cut by the budget, and a decision follows.*
- **Not continued:** a converged world (one converged inside its shrunk box included); one that stopped on "no decrease at a fresh Jacobian" (a fresh Jacobian from the same point gives the same stop); twins; a wide-primary run (`decide --setting both`, build 5's), which stays as it was for its regression check.
- **Gold-blind.** It runs at step 7, before the gold. The slow gold-blind test now also compares `continued_fits`.
- **Timing.** Where the allowance binds, the number of rounds depends on CPU timing, as the decide's budget and the band check's do.

**What it changes.** Every reading of the primary setting now reads continued worlds: the class tables, R1's χ²_ν, R2 (with the graded-world rule above), the expected Δχ² and the margin (measured from the continued best world's prediction, against every class in its window), the magnitude intervals (profiled from it), the censor mark (every class-best world, at any distance) and the band check (from the continued worlds). F4's flag ("R2b from a best world that did not converge") should now be rare. *Final review (2026-10-18): not on the two smokes (below). Each best world stalled at round 1, not converged, and each R2b carries the flag in its graded-world form. Both draws were picked as budget-stopped A6 REJECTs, so they do not show the rate on the block.* A6's ACCEPTs and REJECTs can both change; the A6 rerun at the calibration commit shows by how much.

**The A6 rerun's go conditions** are those of the research repository's A6 note, section 10.1, a dated entry written before the rerun. Section 10.1 was committed and pushed as 15d1fa7 (worldparts-research, branch `claude/avmin-h3b-calibration-predictions`, 2026-10-18 06:00 EDT), before the rerun. Quoted in short:
1. Every band check grades the band's lowest world it found, or reports itself incomplete.
2. A draw where neither decision acts (no continued world with a nonzero gap, the best world graded) has A6's decision and reason rules. Any difference is listed and explained. (Its `hypotheses` gain the continuation's rows, and a crossing adds a flag: those are not differences.)
3. Any other draw may change. Each change is listed with the continued or graded world behind it.
4. The `--setting both` regression decide and the slow gold-blind test pass.
5. No continued fit raises an error or an R4, and no draw loses its magnitude intervals to the continuation's CPU.

Condition 2's parenthetical is this file's note, not section 10.1's. `research/avmin_compare_runs.py` gives conditions 2 and 3 (section 10.1: "gives the counts"):
- each line has the draw's continued worlds and whether each decision acts on it: `acts_a` (rule (a): the world graded lies below the best world) and `acts_B` ((B): a continued world with a nonzero gap);
- the summary counts the draws where neither, (a) only, (B) only or both act, and lists condition 2's draws (neither acts);
- condition 5's line lists the new run's R4 and ERROR draws: an exception inside a continued fit ends the decide as an ERROR, before `continued_fits` is written. A decide that stopped before its readings (OUT_OF_SCOPE, R0, R4 or ERROR, `stopped`) is counted apart from the records made before (a) or (B).

By section 10.1's words a gap under the LM's 0.02 is nonzero too (the k13088 smoke's -0.011): such a draw falls under condition 3.

**For the precondition (A11): known issue 2 at this build.** An outcome rests on known issue 2 when a world it rests on has a kept fit with `converged` false. Read the entry's `converged` field, not `ended`: an entry can end "converged, not kept" or "crossed" with its kept fit unconverged. That is:
- a `continued_fits` entry whose `converged` is false, whatever its `ended` (a world reached with 0 rounds on the allowance included);
- a world in `not_reached`, and every budget-stopped full-pass world of a `skipped` stage;
- a full-pass world not continued because it stopped on "no decrease";
- a threshold twin;
- an unconverged graded profile point (*since owner decision 1 and reading R1, certified_reference's, not continued_fit's: below*);
- the band check's worlds;
- a margin refit that is an upper bound.

The rejection traces to issue 2 when the continued-fit diagnostic changes it. The diagnostic continues by the same procedure, with its caps raised. The A7 predictions get a dated revision before the run for this build. *Superseded in part (2026-10-18, below): the diagnostic that applies decides, continued_fit or certified_reference. The revisions were made (PREDICTIONS-AVMIN-H3B-CALIBRATION.md section 6.5: 2026-10-17 evening, and two of 2026-10-18).*

**Which diagnostic takes which world** (owner decision 1 of 2026-10-17, about 22:30 EDT, and the owner's session's reading R1 of 2026-10-18; PREDICTIONS-AVMIN-H3B-CALIBRATION.md section 1.1). The definition is the predictions' `precondition_read.py`, not this section: its `continued_fit_worlds`, `graded_points` and `certified_reference_targets`. `research/avmin_diagnostics.py` is the runner. Its `resting_on`, `graded_points` and `cr_targets` transcribe the reader, and `tests/test_avmin_diagnostics.py` checks them against the pinned reader (`READER_SHA256`). In short:
- **certified_reference (R1):** every unconverged graded profile point an outcome rests on. That is an R2b's `graded_world` below the best world, a MARGIN_DEPENDENT's R2 graded point, the band world graded when it is a profile point at the band (not the tight best), and an R2b read from its reason's `graded_*` fields. The diagnostic refits freely from the point to convergence, runs the frozen profile from there, and grades again.
  - A refit that ends less than the LM's 0.02 below its start is `unmoved` (R2): the frozen profile stands.
  - *Owner decision of 2026-10-18:* a refit that falls further and then stalls (a call falling by less than 0.02) or sticks (no decrease) is `stalled`. Its lowest point is kept, not converged, the frozen profile runs from it, and the decide grades again: finished, noted (`STALL_RULE`; K5 and K5a, as for continued fits). Before it, such a refit was failed.
  - A refit still falling by 0.02 or more a call when its cap stops it is unresolved.
- **continued_fit:** the other worlds of the list above, by the reader's roles: a continued fit not converged, a world not reached, a skipped stage, the best world when not continued, the band check's tight best (graded or not), its band refits and fits, the band margin's competitor and unresolved entries, the margin's target, the margin's competitor (an upper bound or a threshold twin) and the margin's unresolved entries.
- Under decision 1, an end the frozen procedure repeats counts as finished (`unmoved`): "no decrease at a fresh Jacobian", "crossed", "converged, not kept", a threshold twin, an expected Δχ² refit not used.
- An outcome read (REJECT, BAND_DEPENDENT, MARGIN_DEPENDENT) traces when a diagnostic that applies finishes and gives another decision.
- The runner applies the same rule to a re-decide's own outcome (departure 12 in `research/avmin_diagnostics.py`, `_own_points`; for the owner's confirmation). Its new unconverged graded points go to certified_reference inside continued_fit's account, as a second re-decide in the same process, before the line finishes or traces. Among them is an ACCEPT's world R2 graded, censored or not, when it lies below the best world and did not converge (the k13075 smoke's pattern), which the reader's `graded_points` does not list. certified_reference reads its own re-decide's points the same way: listed after a reference certified at their setting (R3) or at their target's unmoved fit (R2), and failed when no certified reference covers them.
- Example: the k13114 smoke (below), a REJECT on R2b graded at the worn pump's profile point 4, not converged. The list above, as written at 8359d83, sent it to continued_fit. The reader sends it to certified_reference.

**CPU.** A continued world costs at most 24 Jacobians, or 48 when every round is projected (the shrunk-box refit after a projection runs 4 Jacobians of its own; a round's `njac` counts that refit's only, its `nsim` and CPU both): about 25-1,000 CPU-s. On the two smoked A6 draws (at 9237e05) it cost 11 and 6 CPU-s: each best world stalled at its first round. Most draws have one or two such worlds, and the stage stops at 1,200 CPU-s from its start (plus one round). Expected on the calibration: about +0.5-2.5 CPU-h over the 30 draws. The A6 rerun measures it.

**Review of (B) (2026-10-17): a workflow, two reviewers and a skeptic per claim, on d3996a6.** All eight claims checked were confirmed, and fixed in the next commit:
- (major) The allowance was the decide's remaining budget plus 1,200 CPU-s, not 1,200 (a fake-clock check ran 12 rounds, 3,600 CPU-s). Now 1,200 from the stage's start.
- (major) A round that converged at the same χ² was dropped as a stall, and "stalled" was tested before "converged". Now "converged" is tested first and kept within 0.02.
- (major) A world that leaves 2B on every round restarted from its projection each round and could never converge (A6's k13107, an uncensored ACCEPT under issue 2). Now it goes on inside its shrunk box.
- (major) A round that crossed a magnitude's minimum took its class's only world into another class. In a scripted case a near class then vanished, and the margin read a farther class: a false ACCEPT is possible. Now a crossing is recorded and flagged, not kept.
- (major) The A6 go conditions ("no change outside the band check and the flags") would fail on most draws. Revised above.
- (minor) Round 1 repeated the full pass's set-aside refit; an R4 raised after the stage lost its record; the slow gold-blind test did not compare `continued_fits`; the A11 wording missed several unconverged ends; a source projected and stopped on its budget was skipped. All fixed (the source is continued inside its shrunk box).
- (text) `HFit.projected`'s comment now names the continued fits.
- Tests: the continuation test gains the tie, the set-aside refit, the crossing, the allowance from the stage's start and the skip; the wiring test checks the set-aside refit as round 1; `test_continued_fits_reach_the_flags_and_an_r4_record` is new.

**Verification of those fixes (2026-10-17): a workflow of 9 agents on 9dca24f.** It confirmed fixes 1, 2, 3 (but for the box), 4, 6, 7a, 7b and 8, and found the rest, all minor or text, fixed in the next commit:
- the shrunk box kept across rounds (reverted, above);
- a crossing let the rounds go on from the other class's point, using the shared allowance (now it ends the world);
- `ended` said "converged" when the converged round was not kept;
- A11's list keyed on `ended` (now on `converged`, with a `skipped` stage's worlds);
- AVMIN.md's paraphrase of the go conditions did not hold (now quoted);
- the crossing flag's path through decide and the regrade tool was untested;
- the slow test passed when `continued_fits` was absent;
- stale text (the allowance comment, the Tests paragraph, a test docstring, section 10.6's field list).

**Tests** (fast, scripted fits): `test_the_decide_continues_a_world_that_stopped_on_its_budget` (rounds from the last point and Jacobian until converged; the lowest round kept; converged and "no decrease" worlds not continued; a stall; the round cap; after a projected round, its refit's point and Jacobian in the world's own box, and a projected round that converged ends the world; a later worse round not kept; the tie; the set-aside refit as round 1, and a converged round not kept; a crossing ends the world; the allowance from the stage's start, the next world not reached, the later stages' budget kept; the skip; the record), `test_the_full_pass_continues_its_worlds_only_with_the_documented_setting_primary` (the wiring, the set-aside refit as round 1, and none in a wide-primary run) and `test_continued_fits_reach_the_flags_and_an_r4_record` (the crossing flag, through the rules and the regrade tool's reproduction; the R4 record; and a normal run's record, final review). 228 fast tests pass (`tests/test_avmin.py` 217, `tests/test_stationbatch.py` 11) at the last commit of this section.

**Smoke:** two A6 draws at 9237e05 (k13114, a train REJECT on R2b at a budget-stopped worn pump; k13088, a station REJECT on R2b at the EN band), development only. Results are added below when they finish. *The results, added at the final review (2026-10-18).* 9237e05 is (B)'s first build, before the review's fixes. In both draws the best world stalled at round 1, not converged, and R2 graded a profile point below it:
- k13114: REJECT on R2b, as in A6. R2 graded the worn pump's profile point 4 (hi, 12.86), 8.02 below the best world, not converged (stop: budget). The best world's round 1 left its χ² as it was (gap 0.00). The continuation cost 11.3 CPU-s.
- k13088: BAND_DEPENDENT on R2b (A6: REJECT). R2 graded the trim's profile point 1 (best refit, 4.381), 0.74 below the best world, not converged ("no decrease at a fresh Jacobian"). The best world's round 1 kept a fit 0.011 lower (gap -0.011). The continuation cost 6.1 CPU-s.

---

## 18. Out of scope for build 1 (reported as such, never as ACCEPT)

The following return OUT_OF_SCOPE:
- F1, F2 and F4 tickets. The F4 region check is designed in §12, not built.
- F3 filtration plants.
- G-epa F3 (the harness decides; AV-min cannot tell from the files).
- Ambiguous golds, and the resolving-measurement choice.

The following return R0 until seen in files:
- vfd_flow trains and trains with a drive ("Hz command" events, SC-101): unverified from files.

The following are not built:
- deadband-crossing reconstruction of SC frequencies;
- per-leaf hidden roughness and u values;
- physical-fault onsets beyond the R1 rescue;
- same-name pairs (not representable in the answer format).

---

## 19. Thresholds and readings H3 must freeze

Each is a provisional value (§10.4) plus how the calibration tool informs it. All are frozen together, because the parsimony shortcut depends on T_fit. *(2026-10-17, follow-up: since OD8b the parsimony shortcut reads the search's constant `T_FIT` (1.5), not the T_fit R1 applies. R1's T_fit is a grading setting, set after the calibration run with no code change (`avmin_regrade.py --t-fit`); the rest are still frozen together.)*

| Item | Provisional | Informed by |
|---|---|---|
| T_fit (pooled χ²_ν) | 1.5 | Clean-block χ²_ν distribution: the rule is fixed before the block is opened (e.g. the smallest value giving ≤ 5 % clean false R1 on the 20-30 calibration draws, rounded up), with the misfit power shown on D1's single (5,605) and M1b beyond 2B. *H3b (§17j):* `research/avmin_tfit_rule.py` applies the rule to a calibration.json, with the grid, rate, floor, cap, the rule for draws without a χ²_ν and the walk (start, N) as parameters. On the fresh block (max 1.139, next 1.082) the grid {1.25, 1.5, 2, 3} gives 1.25. The result is R1's threshold read over the search as built; `T_FIT` (`fit/search.py`) also drives the search's stop target, the F2 single rule and parsimony, so a new constant would be an agentview change and force a rerun. The A7 rules file says which is meant. **Owner decision OD8b (2026-10-17, built, §17k follow-up): R1 read over the frozen search.** T_fit is a grading setting: decide applies `--t-fit` (default 1.5) and records the statistic and the value (`fit_check`, `t_fit`); `research/avmin_regrade.py --t-fit` re-applies R1 and every rule after it from the record, with no refit. The search's `T_FIT` stays 1.5. The calibrated T_fit changes no code and no agentview_hash. *Review of the follow-up (2026-10-17):* the regrade's floor reading follows `--t-fit` too, and summary.md says when a run was graded at the default 1.5. Its only carrier is the regrade command, so the A7 rules file and the A15 frozen record must name the T_fit and `avmin_regrade.py --t-fit <T_fit>` over the runs it grades. |
| Per-tag fit check (whether used) | reported only | per-tag χ²_ν quantiles |
| Parsimony reading (absolute vs relative "as well") | absolute | `--pairs all` runs on HEAD draws |
| What the parsimony rule counts on a plant with a logged low source level (§8, build 2 fix) | fitted faults; the logged low level is not counted. **Owner decision 2026-10-10: keep this reading.** | draws with a logged low level where a one-fitted-fault world beats the low level alone by more than the margin |
| Pair screen S, K | 25 + 0.1·χ²_best,single; 6 | screen misses against `--pairs all` (since build 4 `pair_screen` records every pair's numbers); the fresh block's two R1s (k13075, k13099) were screen misses |
| Pair screen value (build 4, F1, §9.4, §17h; `fit/search.py`: `PAIR_SCREEN_RULE`, `scan_pair`): min(Gauss-Newton prediction, scan); the scan at the better single's optimum only, on the singles' grid (`SCAN_POINTS`) of the other fault's first natural parameter, its other parameters at their start values, the observations' χ² without the ISO 9906 2B penalty entries; the fit starts from the point that gave the value; build 3's top K by prediction stays a route of its own (added at review), so the chosen set always holds build 3's | min of the two; one direction; 7 points; penalty excluded; build 3's top K kept | screen misses against `--pairs all`; how often the scan, not the prediction, decides the chosen set |
| Pairs whose screen value shows no gain over their better single (build 4, F1; the scan's minimum is the no-fault point): whether they may take a top-K slot ahead of pairs with a gain (F1's optional item, not built), and whether the threshold should choose them at all | they count like any other pair (not built: the optional item; no exclusion; build 3's top K by prediction can also give one a slot, as in build 3) | the `pair_screen` records: how often such a pair's fit beats its single by more than the margin, and its cost (the saved records suggest about 11 more pair fits, about +150 CPU-s, on k13115) |
| Passing singles outside stage B's screen (build 4, F2, §9.3, §17h; `fit/search.py`: `F2_RULE`, `F2_JAC`, `F2_ROUNDS`): which singles (the stage-A record passes the fit check, total χ²_ν ≤ T_fit, and lies more than ln 10 + S above the best); rounds of `F2_JAC` Jacobians, each from the last round's point and Jacobian; the rounds stop on any stop but the budget, on a stall (the χ² changes by less than the LM's `CONV_DCHI2`) or after `F2_ROUNDS` rounds; the lowest χ² is kept; one second start of its own, while the three best singles' second starts are chosen as in build 3, before F2's rounds (changed at review); the boundary refit whatever the distance; the class stage's screen and the full pass by their own rules, on the best as F2 left it | 8 Jacobians; 4 rounds; 0.02; as listed | the `passing_singles` records: how often the rounds converge, stall or reach the cap, and where the refined singles end against the best. Fresh block and development reruns: 4 of 32 draws; k13064's trim converged in 3 rounds |
| F2's scope (owner choices, not built): (a) **to confirm before the reruns:** build 4 reads RESULTS §6.1's "every single with χ²_ν ≤ T_fit goes on" as the passing singles outside stage B's screen only (§17h, F2, Not done). Passing singles inside it still get stage B's one 8-Jacobian pass, a second start only among the three best, and a boundary refit only within ln 10 + S, so a later screen can leave their class out of the table when the best falls; (b) the boundary refit of a protected single that stays outside the screen cannot reach the class table: make it only when the refined single ends within ln 10 + S; (c) whether a protected single that stays far should also enter the full pass | (a) as build 3; (b) made; (c) no | the `passing_singles` and `hypotheses` records; (b) would save 6 Jacobians per fault on 3 of the 4 draws above (k13032, k13072, k13114) |
| Narrow refits (build 4, F3, §9.6, §17h; `fit/search.py`: `NARROW_RULE`, `NARROW_JAC`, `NARROW_ROUNDS`, `NARROW_FAR`): build 3's refit first; a refit more than ln 10 above its wide world, of a world that could change a narrow reading, also starts from the narrow box's documented centre with the wide world's fault parameters ("could change": its own candidates or its threshold twins', the twins evaluated off the record, added at review); the lower start goes on in rounds of `NARROW_JAC` Jacobians, each from the last round's point and Jacobian, until a round stops for any reason but its budget, stalls (the LM's 0.02), ends within ln 10 of its wide world, or `NARROW_ROUNDS` rounds in all; the lowest χ² is kept | 4 Jacobians; 4 rounds; ln 10; 0.02; the documented centre. Since 2026-10-17 a documented decide runs the narrow and wide refits only with `--refit-readings on`; `--setting both` runs the narrow refits as build 5 did | the `narrow_refits` records: how often F3 acts, which start goes on, how often the rounds resolve the world, and its CPU (estimated +4 to +12 % of a run, about +10 % at the measured ratio). On 7 fresh-block draws: the centre start went on for 2 of 9 worlds, rounds resolved 4 more |
| The narrow reading's grade (build 4, F3): a narrow world is unresolved when it did not converge and lies more than ln 10 above its wide world; a narrow reading is not graded when an unresolved world could change it (lowered by its gap, one of its candidates, or of its threshold twins', would come within ln 10 of the reading's best; F3 acts under the same test). RESULTS §6.1 asked for a comparison with "a feasible narrow point", which AV-min does not have, so the reference is the wide world. Owner choices: (a) a looser "far" (S is not usable: on pair draws it is huge, 1.29 million on k13083); (b) comparing the two starts' ends instead of the wide world; (c) whether a refit that stops with "no decrease at a fresh Jacobian" far above its wide world counts as unresolved (k13088, 16.8) | ln 10; the wide world; any stop but `converged` | the `narrow_refits` and readings' `graded` fields. On build 3's values 18 of 32 narrow readings would not be graded; after F3, 3 of the 7 draws run (k13104, k13083, k13088) |
| Narrow refit after an ISO 9906 2B projection (not built): a fit inside the whole narrow box from the projected point, instead of the shrunk box | the shrunk box, 4 Jacobians, as every fit. *A6 fixes (2026-10-17): built for the band refits only (`decide/band.py: _band_start`): after a projected round the next fits in the whole band box from the projected point (`HFit.projected`), fresh Jacobian. The narrow and wide refits and every other fit keep the shrunk box* | k13104: 10,012.5 in 4 Jacobians from the projected point (inside 2B at its end), against 28,887 in the shrunk box. It would change build 3's fits. *Band refit, smoke on A6's saved world: 17,284.3 in the shrunk box, then 10,016.46 from the projected point* |
| Primary margin and Δχ² kind (observed vs expected at the best fit, quasi-likelihood) | ln 3, observed. **Owner decision OD2 (c), 2026-10-17 (built, §17k):** per claim on the expected Δχ² (R3 at power 0.10, ACCEPT beyond ln 3, margin-dependent between; the observed Δχ² with a flag where no expected value is computed) | expected/observed spread on clean draws |
| The expected Δχ² (§17k; `fit/expected.py`: `EXP_WINDOW`, `EXP_JAC`, `EXP_ROUNDS`, `EXP_ROUNDS_MAX`, `EXP_RESOLVE`) | classes within 14.06 (ln 3 + 4 × 2√ln 3) of the best, refitted to its noise-free prediction in rounds of 4 Jacobians, 2 rounds, and up to 6 while an unconverged value lies between power 0.10 and ln 10 (since the review); an upper bound at or below ln 10 makes an ACCEPT margin-dependent. *A6 fixes (2026-10-17, D3): the margin record keeps its target world's stop (`margin.target`) and flags a target that did not converge (build 5's "best stop: budget"); reported only* | how often a refit converges, how often an ACCEPT is margin-dependent on an upper bound, the gap between its own point and the refit, and the classes outside the window on the calibration draws |
| The band check (§17k; `decide/band.py`: `BAND_TRIGGER`, `BAND_JAC`, `BAND_ROUNDS`, `BAND_STEPS`, `BAND_BUDGET_S`, `KS_TOL`) | the trigger `df+slip` since the review: |Δf| > 0.05 Hz or |k_s − 1| > 0.01 for a world behind the rejection (`df`, OD1 as written: |Δf| alone, a slip-only rejection band-dependent); every class within the window of the tight table's best that is not a band world refitted; each competitor's expected Δχ² refitted inside the band; 4 Jacobians a round, 4 rounds, 4 steps (a table not completed is incomplete); 900 CPU-s beyond the budget; an incomplete or failed check band-dependent. **Owner choice: the trigger** (§17k, review). *Taken 2026-10-17: `df+slip`, the owner's session's choice.* *A6 fixes (2026-10-17): 4 rounds a start; after a 2B projection the next round in the whole band box from the projected point; a start ending unconverged on a stop other than its budget followed by a second start at the band box's centre (F3's); no new constant* | how often the check runs, and on which trigger (`need.off_band`, `need.off_print`), how often a rejection survives, its CPU (A6). *After the A6 fixes: how often the second start and the projection rounds act, and their CPU (the smoke: +37 and +28 CPU-s of refits on k13104 and k13088)* |
| The band check's grade (A6 fixes, 2026-10-17, D1; `decide/pipeline.py: band_outcome`, `decide/band.py: lowest_band_world`) | R2 at the band grades the lowest band world of the tight best's class the check found (the tight best or a lower point of its own profile at the band; hydraulic χ², strict); a lower world whose record lacks a magnitude graded against a tol, when the magnitudes it gives do not reject, makes the check incomplete (the UV lamp's magnitude is the tight best's); an R3 at the band resting on a tight best below which the check found a band world of its class is incomplete; a tight best with χ²_ν above R1's T_fit, the documented best's not, is a failed refit (incomplete); an incomplete check is band-dependent. Read from the record, at the regrade's T_fit. *Review of the A6 fixes (2026-10-17): a profile point records its world's answer and every magnitude (`fit/classes.py: world_answer`), so the lower world is graded on all of them, and a point of another answer is not taken; the "lacks a magnitude" rule acts only on records made at cb6bfa8 or before. A profile at the band, or an expected Δχ² at the band where the margin decides, that the CPU budget cut makes the check incomplete. **Owner choice: R3 at the band** when a lower band world of the class lies below the tight best (keep incomplete, as built; recompute the margin from the graded world; or a tolerance)* | how often the graded world is not the tight best, how often a check is incomplete and why (`band_check.incomplete`, `graded`), on the A6 rerun and the calibration draws. The smoke: k13104 REJECT on R2m at the band (A6: BAND_DEPENDENT on a failed refit), k13088 BAND_DEPENDENT (A6: REJECT). *How often an R3 at the band is incomplete for a lower world, and by how much it lay below* |
| The censor mark (§17k; `fit/censor.py`) | a fitted world of any class of the primary table (any distance), a world the margin's expected Δχ² rests on, or (owner decision of 2026-10-17, (a)) the world R2 grades when it is a profile point below the best world, on the edge of a G box (1e-6 of the box; the falling curve within 1e-3). *A6 fixes (2026-10-17, D5): an edge takes its row's `<row>_lo_basis` where one is given: f_irr's lower edge 0 is J (a physical limit), its upper edge G; the leak exponent's lower edge G, as before* | the share of ACCEPTs censored on the calibration draws; the labeller's reading would censor every one |
| The world R2 grades on the primary reading (§17k, "The world R2 grades"; `decide/pipeline.py: graded_world`) | the best world, to A6. **Owner decision of 2026-10-17, (a) (built):** the lowest world of the best world's class that the decide found, its own magnitude profile's points included (the band check's rule since D1); the labeller reading of the primary setting too. R1 and the margin still read the best world. Strictly lower, no noise floor (an owner option) | how often the world graded is a profile point, how far below the best world, and how often that changes R2 (the calibration draws; A6b on the fresh block) |
| Continued fits (§17k, "Continued fits"; `decide/pipeline.py`: `CONT_JAC`, `CONT_ROUNDS`, `CONT_BUDGET_S`) | **Owner decision (B) of 2026-10-17 (built; reviewed):** with the documented setting primary, every full-pass world that stopped on its Jacobian budget goes on in rounds of 4 Jacobians, at most 6, from the last point and Jacobian (after a 2B projection from its refit's point, in the world's own box), until converged (kept within 0.02 of the lowest), another stop, a stall (0.02), a crossing into another class (flagged, not kept) or 1,200 CPU-s from the stage's start; the lowest round of its own class kept; the later stages keep their budget; never R4. None in a wide-primary run | how often a continued world converges, stalls or uses its rounds or the allowance; its CPU; how often an outcome changes from the A6 records (the A6 rerun) |
| R3m magnitude rule (2·tol disjointness) as a reject reason | reported only | |
| Sub-threshold reading (plausible range vs [m_min, m_max]) | ticket reading | M1 at 1 Hz contrast |
| Primary setting | wide; since build 4 the narrow reading is graded only when no unresolved narrow world could change it (F3). **Owner decision OD1 (b), 2026-10-17 (built, §17k): documented**, fitted at the EN 50160 band with the IEC slip; a rejection checked at the second-answer band; wide and narrow refitted and reported. **Owner decision 2026-10-17 (built, §17k follow-up):** wide and narrow are secondary readings, out of the default run; `decide --refit-readings on` refits and reports them (a stage-2 sensitivity run), and `--setting both` is build 5's run. The record names the readings that ran (`readings_run`) | a stage-2 sensitivity run: how often the wide and narrow readings (reported only) grade differently from the documented one |
| W_D "assumption" rows without a labeller counterpart (filter, deposit, sleeve wide boxes) | §7 | σ ratios and clean χ²_ν |
| σ estimator, floor, deadband term, VFD input-variance term | §6 | σ_est/σ_gen per kind |
| L_meas, L_cmd, event mask, outlier z | 10, 60, ±2, 8 | mask counts against clean χ²_ν |
| Frozen SC runs ending in an unexplained jump (rule 5c, build 2): minimum run, jump threshold, the "pump steps only" assumption | L_meas, 2 deadbands, event mask. **Owner decision 2026-10-10: keep the rule, with the assumption stated.** | mask counts against clean χ²_ν on stations with a drive; whether L_cmd is still needed beside it |
| Null-effect margin | 0.132 | |
| Natural-parameter margin past the ticket's plausible maximum (worn_pump, leak, check_valve_passing; AV-min's own, stated by no document; build 2 flags `out_of_range`, no refit) | 1.25 ×. **Owner decision 2026-10-10: keep it, with the flag; tighten before H3 only if a flagged case changes a decision.** | how often a best or competing world is `out_of_range` on clean and mutant draws; whether a refit with the bound active changes any decision |
| Repeated autumn hour: drivers inside the fold rows (a within-pass step is not placed, §3) | values as assigned | records with a stop, a drive or valve step, or an event inside a repeated hour |
| Biases profiled (AV-min necessarily) vs shared (labeller H3 decision 1) | profiled | |
| Search budgets (max_nfev, LHS starts, CPU cap) | 12, 2, 2,700 s | cost pilot |
| Speed-up B's short round (build 3, §17e, §17g; `fit/search.py`): its length (`SHORT_JAC`), the screen's width (`SHORT_SCREEN`), the extrapolation (`SHORT_RATE`); and whether the best single of each fault name must always go on | 2 Jacobians; 2 × (ln 10 + S); 2 × the remaining Jacobians; no | the development reruns against build 2's reference (stopped singles that would have ended within the screen). Since build 4, B's "fit check" criterion also guards F2's list of passing singles (§17h); a single that passes after its short round always goes on |
| Unlogged-input reading | reported only | |
| Harness gold tol for pickled draws (build 5, part a, §14, §17i): the gate's own tol, max(3 SD, floor), when a finished gate run of the same draw gives one (`tol_source: gate`); otherwise the gate's A5.1 floor (`harness_tol_floor`) | gate tol where known; else floor, R2b provisional | the gate run on more draws (a full run took about 1.3 CPU-h on k13104, minutes when the screen rejects); the regrade tool shows what each new gate run changes, without rerunning AV-min |
| Accepts that hold only under the gate's tol (**owner decision 2026-10-12**, `paper/VALIDITY-FRAMEWORK.md` §6 in the research repo) | the gate's tol decides where known. An ACCEPT that would be R2b against the floor alone is labelled `accepted_under_grader_tol`, and the floor reading (decision and reasons) is reported next to every count. **Built (2026-10-13, harness only; AV-min itself unchanged):** `avmin_harness.floor_gold` and `floor_reading` regrade the record (the regrade tool's `regrade_record`, decide's own R2 code) against the gate run's A5.1 floor. Each `results.jsonl` row with a gate tol gains `floor_reading` (decision, reasons) and `accepted_under_grader_tol`; summary.md marks the label, calibration.json's per-draw entries gain `accepted_under_grader_tol` and `floor_decision`, and `avmin_regrade.py` adds both to a line regraded with a gate tol. Golds from a truth file carry no floor, so they get no floor reading yet Why it is safe enough: R2m is checked before R2b and uses no tol, so a generous tol can only accept a magnitude the agent's view pins down | how many ACCEPTs carry the label. On the fresh block, build 5: 1 of 12 (k13082, worn pump, 7.36 against 9.34, gate tol 2.67, floor 1.0). k13075's floor R2b (a miss of 2.33) is provisional |
| Which gate run gives the tol (build 5, part a; `avmin_harness.with_gate_tol`): only finished runs (`DONE.json`); full before the tol stage, the latest first; the identity checks (the run's own checks, every bundle file, the gold's names and values, the pickle when known); a full gate that computed its tol and then rejects the draw on another rule still gives its tol, with `admitted: false` | as listed | whether the tol stage's tol (50 realisations) may stand in for the full gate's (k13104: 2.4209 against 2.4228); whether a draw the gate does not admit should be scored at all, or reported as "the gate drops the task" (k13112) |
| R2m's threshold (build 5, b, §9.7; `fit/interval.py`: `DET_W`): a magnitude is not determinable when its 95 % profile interval spans more than DET_W of the plausible range | 0.2, the gate's own `DET_W`, adopted as AV-min's | W on fresh draws against the gate's own screen verdicts (§17i: k13112, gate 0.322, AV-min wide at least 0.234, narrow at least 0.215; k13104, gate 0.194, AV-min wide at least 0.201, narrow about 0.11; after the review: from the saved best worlds, k13112 at least 0.220 against a certified reference, k13104 undecided at 0.201; in whole decides both undecided, k13112 0.234, k13104 0.2016). Read W with its kind and bounds, or from runs with `--interval-early-stop off`: an early stop cuts a not-determinable W just above 0.2 |
| Which setting R2m decides on (build 5, b) | wide, the primary setting (stated tolerances and physical ranges); the narrow intervals are reported with `--magnitude-interval both`. **Owner decision A (2026-10-11): wide, the agent's view; narrow reported.** | **owner decision (taken, A).** On k13104 the gate admits the task (its W 0.194 with the generator's priors); AV-min's wide view does not pin the trim down (W at least 0.201; since the review's reference fit, which did not converge, W 0.2016 by its estimate, `undecided`), its narrow view (the generator's priors, privileged) does (about 0.11). On k13112 both settings and the gate agree (not determinable). Options in §17i. **OD1 (b), 2026-10-17, revisits A: R2m now reads the documented setting (§17k).** |
| The interval's level and scaling (build 5, b) | Δχ² 3.841 (the χ²(1) 95 % quantile), no reduced-χ² scaling, as the gate's screen | a quasi-likelihood reading (level × max(1, χ²_ν)), computable from the recorded points |
| Borderline magnitude intervals (owner decision B, 2026-10-11; `fit/interval.py`: `BORDER_W`, `borderline`) | |W − DET_W| ≤ 0.02: labelled borderline (an undecided interval far from the line is not) (the R2m reason carries `borderline: true`; a determinable magnitude in the band gets a flag). The rule still applies; results report borderline cases apart, as twin ties are | the share of R2m that is borderline; the W distribution of trims around 0.2 (fresh block, build 5: 0.191, 0.2016, 0.203, 0.211 on four trim draws) |
| R2m when the fitted magnitude lands within the tol (build 5, b) | fires: the gate drops such a task whatever the answer | how often R2m fires on draws whose magnitude would grade correct |
| R2m only when the names match (build 5, b) | yes: with R2a no magnitude is graded | – |
| The profile search (build 5, b, §9.7; `fit/interval.py`: `FIRST_FRAC`, `STEP_FRAC`, `SIDE_EVALS`, `MIN_SIDE_EVALS`, `UV_SIDE_EVALS`, `ROOT_TOL`, `END_TOL`, `HUG`, `WALL`) | first step 0.05 × the box; outward steps at most 0.1 × the box; 6 refits a side (the UV lamp: 20, with no early stop, as its refits cost a fraction of a second), at least 1 before the early stop; an end within 2 % of √3.841 or a bracket under 0.01 × the box; bisection when a point would lie within 0.1 of the bracket from its inside end below a wall (√Δχ² more than 4 √3.841) | the `magnitude_interval` records: how often a side ends open, how often an interval is undecided |
| The early stop (build 5, b; `decide --interval-early-stop`, on or off, added at the review) | on: a profile stops once W's bounds settle R2m | the stage's CPU with it off; how often W from a run with it off differs in verdict from W_inner/W_outer with it on |
| The margin stop (**owner decision 2026-10-13**, research PR #82; `fit/interval.py`: `MARGIN_W`, `w_margin`; `decide --interval-margin-stop on|off`, default on) | with the early stop on, a profile also stops once every side has a point outside, a root or an edge, and the outer range out to them (certified or not) spans less than DET_W - MARGIN_W = 0.15 of the plausible range. Once bracketed, later refits lie inside each bracket, so the estimate the full search would give lies within that range: the verdict (determinable) cannot change. Recorded as `stopped_on_margin` with `margin_outer`, and flagged. **Changed from the proposal:** the proposal read W's early estimate. In development that estimate erred narrow with outer refits that stop short (a toy trim-like profile: 0.147 early against 0.198 in full), so it could have turned a not-determinable magnitude into a determinable one. The outer range cannot do that. Not-determinable intervals already stop early (w_settled's inner bound) | 0.05 | the stage's CPU against build 5 on the 20 fresh-block draws (b6m-fresh2-20261013), with every decision and R2m verdict compared; how often a stop acts, and how far W moves. **Measured 2026-10-13 (code ae799a8; predictions written before the run): all four predictions met.** Decisions and reason rules: 20 of 20 the same. R2m verdicts: 99 of 99 the same (every graded magnitude in all four readings). Best worlds: 20 of 20 the same. The stop acted on 24 of 50 profiles (13 of 20 draws). The stage's CPU fell from 6,286 to 3,894 s (-38 %; the whole decide -17 %); on the 7 draws with no stop it moved +3 %, so the saving is the stop's. W moved on 48 reading entries, all on stopped profiles, by at most 0.033, and none crossed 0.2. **So a stopped profile's W is not the full search's W.** The readings now carry `stopped_on_margin` and `margin_outer` (`COMPACT`), and a calibration of DET_W itself must use `--interval-margin-stop off` or leave the flagged entries out. Compare: `research/avmin_compare_runs.py b5-fresh2-20261011 b6m-fresh2-20261013` |
| The profile refits (build 5, b; `REFIT_JAC`, `REFIT_ROUNDS`, `FAR_LEVELS`, `FAR_RATE`, `MAG_ROUNDS`; the continuation start) | rounds of 4 Jacobians until inside the level, converged, stalled (0.02) or far (more than 100 levels out, and the last round's rate kept up for twice the rounds left falls short); 6 rounds a refit; 30 a magnitude; each refit starts on the line through the two outermost points inside | the records' `ended` and `rounds`, and the stage's CPU per draw (§17i) |
| What shows a point lies outside (build 5, b) | a converged refit only: one that stalled, was far or used all its rounds may still lie inside | how often an interval stays undecided for want of a converged outside point |
| An undecided interval (build 5, b) | decided by the estimate W from both ends, and flagged. It errs both ways. Outer points that did not converge make it err narrow (R2m too seldom). A reference that is not certified makes it err wide (R2m too often): points read as inside may lie outside | whether it should count as not determinable, as determinable (build 4's grading), or as R4 (incomplete) |
| The interval's reference (build 5, b; `REF_FITS`, the reference fit, added at the review) | the lowest χ² seen: the best world's, or a refit's (the best world is refitted first when it did not converge). W_inner settles "not determinable" only against a certified reference: a converged fit with the fault free (the best world, or a reference fit from the lowest point, at most 2 a magnitude, never from a reference fit's own point). Of equal lowest χ², the certified point is the reference. A stalled reference fit does not certify; with W_inner > 0.2 the search then stops all the same, `undecided` (W_outer ≥ W_inner, so going on could not settle the rule) | records whose reference fell far below the best world (`lowered`); how often a reference fit stalls or ends with "no decrease at a fresh Jacobian" (both whole decides of §17i's review: k13104 after a fall of 0.34, k13112 with none); whether such a fit, or W_inner with a margin, should settle the rule |
| The CPU budget inside the magnitude intervals (build 5, b, review) | no R4: the magnitudes not profiled are graded as in build 4, flagged (`budget: true`). *Review of the A6 fixes (2026-10-17): inside the band check, a profile the budget cut makes the check incomplete (band-dependent)* | how often a decide runs out there (the stage adds 39 % to 64 % to the rest of a decide on the three stations measured, §17i) |
| Faults whose ticket magnitude also depends on refitted nuisances (worn pump, leak, check valve, clogged filter) | the magnitude's range along the natural parameter's profile | a profile of the ticket magnitude itself (a constrained refit) on such draws |
| A low level read from the logged source level (build 5, b) | not profiled: W bounded by the input-bias box's width over 3 m | – |
| Mask and model constants developed on reported items: offset_db = 5 (frozen-run offset rule), L_cmd, L_meas, the deadband-hold prediction, the VFD reconstruction | as built | frozen before the H3 calibration block is opened; never changed after |
| Budget stops and twins in R2/R3 (`dchi2_kind`, since build 4 an R2b's `best_stop` and `magnitude_kind` (F4), `flags`) | flagged only | whether a non-exact Δχ² within ln 10 under an ACCEPT becomes R4; whether an R2b from a best world that did not converge becomes "magnitude not determined" (RESULTS §6.5, R2b against an interval). On the fresh block 4 of the 6 R2b were `indeterminate (best stop: budget)` |
| Record-start sensor offset against the bias box: whether a sensor fault whose total error (bias + fault) is within ±1 × the stated accuracy counts as a fault (the ticket's "larger than twice the stated accuracy") | counts (as fitted) | the dev ops-f3-002 tie (§17a) |
| Generator-derived wide rows (deposit a_dep, b_dep; c_tss·capture held; UV window drift 2×) | §7 | a stated physical range, or the narrow reading only |
| Pair coverage: only the best variant of each name enters the pair stage | best variant | re-screen every sensor host × form × onset (and pump host) by projection at each pair's optimum; keep variants within ln 10 + S |

---

## 20. Build order (one sitting)

1. **Parsers and `parse-dump`** on the dev bundles, D1 and the census renders. Write `test_avmin_parse` (round trip) and the lint tests first.
2. **Model build, observe and drivers.** Check that the none-hypothesis simulation from the parsed bundle reproduces the clean twin's error-free export, to well under σ, when the hidden leaves are set to the truth in a harness test.
3. **Noise and masks, then projection and LM**, with the none fit on dev ops-f3-002.
4. **Hypotheses, converters and `test_avmin_convert`.**
5. **Search** (singles, UV block, pair screen, boundary refits, full pass, narrow refits).
6. **Grade, rules, report, and the isolation tests.**
7. **Harness render and run, then the cost pilot** (5 draws).
8. **The checks C1-C9, then the calibration first look**, after an owner OK if it runs over about 2 h.

---

## 21. Machine and data rules

- **CPU:** 1 process by default (at most 2), BLAS at 1 thread, idle priority. Check free RAM before any run longer than a few minutes.
- **No Docker.**
- **Never open** `D:/worldparts-data/h2/secrets` or any codex-home folder.
- **Never write into** `worldparts-opsbench/{sealed,truth,work}` or `opsbench-bundles`.
- **Seeds:** never census k < 10000, never the test stream. *H3b (§17j):* new development draws come only from census k 13122-13499 (13000-13121 are read again, never drawn), and the calibration block 13500-13999 serves the calibration only.
- **Scratch and outputs** go under `D:/worldparts-data/avmin/`.
- **Git:** no push, no PR.
