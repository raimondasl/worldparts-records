# The documented-only study's cited reading: results (2026-11-10)

This file reports the cited reading of the documented-only study. Addendum 9 of `LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` planned it, addenda 10 to 14 changed parts of the plan, and addendum 15 fixed the run setup. No cell of the study is rescored. Each line of the cited reading is reported beside the frozen reading, as item 8 requires.

## In short

The approved mapping note gives one element a range from a published source: row 8's leak exponent β. Its narrow cited box is 0.5 to 2.5, and its wide cited box is 0.5 to 2.79, which equals the frozen box. Every other element in scope (rows 3, 4, 6, 7 and 10) keeps its box tied to the generator, and so does row 8's lower edge.

Every result of the frozen reading stands under the cited reading:
- D1's second answer stands. Its labels at hi are interior in the cited reading at all three margins, and both claim lines are met. The draw has no leak, and no world behind its labels holds one, so the narrow box could not touch them.
- On D3 no second answer was found (bounded by the search), as frozen. Its class after the leak step is not computed, because defect 5 acts there, as frozen.
- D3-H1, k10022 clean and k13064 have absence claims at all three margins, as frozen. Each claim is still censored by the rows without a source and by row 8's lower edge, which stays tied to the generator.
- All 84 rechecked certificates give the same membership under both cited boxes. None rests on values outside the published range.

The narrow box differs from the frozen one only for a leak exponent above 2.5. Every world behind an interior label passes the narrow box, and none of the 84 rechecked certificates holds a leak (read from the certificates themselves; the report does not print this). So the narrow box rules out nothing that a result rests on.

## What ran

All steps used the package `D:/worldparts-data/labeller/pkg/9dedfe61b2bb/` (opsbench master `da67579`), the mapping note at research commit `fcc6fae`, and the commands of addendum 15 (research commit `d844fd2`, merged as `f6fa8ff`). The public FREEZES entry that lists addendum 15 and the reporting script was merged at 06:54:34Z on 2026-11-10, before the smoke run.

The queue script ran each step, and its log is `cited.queue.log`. Every command ended with exit code 0.

| Step | When (2026-11-10, UTC) | CPU-s | Certificates written | Separate verify |
|---|---|---|---|---|
| smoke run (development draw, attempt 7; not a result) | 06:55 to 07:02 | 412.5 | 3 | 3 passed |
| D1, as stage DB | 14:30 to 15:28 | 3,357.8 | 13 | 13 passed |
| D3, as stage DD | 15:28 to 16:16 | 2,832.0 | 8 | 8 passed |
| D3-H1, as stage DD | 16:16 to 16:35 | 1,138.2 | 5 | 5 passed |
| k10022 clean, as stage DC | 16:35 to 17:06 | 1,786.6 | 3 | 3 passed |
| k13064, as stage DC | 17:06 to 17:34 | 1,651.1 | 12 | 12 passed |
| four recheck folders (84 certificates under each box) | 17:34 to 17:36 | 153.6 | none (no trade) | not needed |
| report | 17:37 | under 10 | | |

The five runs used 10,765.7 CPU-s (2.99 CPU-hours), against 2.89 for the five matching frozen runs. With the smoke run, the verifies and the rechecks, the cited reading used about 3.2 CPU-hours.

The smoke run checked the code end to end before the runs. Its record carries the cited file's hash, `open_rows` `cited_wide` and a `cited_worlds` block. That block held no world, because the development draw had no interior label. So the per-world test of the narrow box ran first in the real runs.

## The report

The reporting script `doconly/report_cited.py` (sha256 `447005709a8f…`) computed every line below. It was pushed with addendum 15, before any cited output existed. Its output is copied in `doconly/cited-report-2026-11-10/`:
- `cited-report.txt`, 888 lines (sha256 `b24b78432c35…`);
- `cited-report.json` (sha256 `f71823b0d275…`).

Its first lines confirm every input's hash, that `cited_wide` equals A(a) on every element, that both step-0 folders are stage DA's, and that all four recheck folders passed their setup checks with 53, 31, 53 and 31 lines. Every run's line 1 reads "1 setup: ok".

The lines below are quoted from `cited-report.txt`. Each gives the cited reading first and the frozen reading in brackets.

### D1 (grid-code band, print slip: second answers)

- Classes before the leak step: non-identifiable for main and primary at all three margins [frozen: the same]. No leak step: the draw has no leak [frozen: the same].
- Primary's labels at hi: "interior in the cited reading (world 0 passes the cited_narrow test)" at power 0.10, ln 3 and ln 10 [frozen: "interior (an interior world within the margin)"]. World 0 is throttle plus air entrainment (`Ifebd7815H19bufhi`), "a cited_narrow member, KL under cited_narrow 0.004118 within the margin". The trim world `H16bufhi` also passes, with KL 0.006424.
- D1's claim rule: "line 1 (Default 24 as frozen, with the cited_narrow test): in (world 0)" [frozen: in]; "line 2 (with addendum 5's 2B line): in (world 0)" [frozen: in].
- At the second-answers band: "a second answer (interior in the cited reading)" at all three margins [frozen: "a second answer (interior)"].

### D3 (grid-code band, print slip: second answers)

- Classes before the leak step: non-identifiable at all three margins [frozen: the same].
- After the leak step: "not computed (defect 5)" at all three margins [frozen: the same, DD results §4]. The record's rescued_by_leak (power 0.10, ln 3) and non-identifiable (ln 10) rest on V_full candidates that start from another world: the rows `I8587a624H17T` and `I7dba3ee6H20T` (at ln 10 only the first), as the frozen ones rested on `H17T` and `H20T`.
- Primary's labels at hi: "threshold_tie (the twin lies within the margin)" at all three margins [frozen: the same].
- At the second-answers band: "no second answer found (bounded by the search)" at all three margins [frozen: the same].

### D3-H1 (EN 50160 band, IEC slip: absence)

- Classes before the leak step: non-identifiable at all three margins [frozen: the same].
- After the leak step: "rescued_by_leak (every V_full candidate starts from its own world)" at all three margins [frozen: rescued_by_leak, defect 5 did not act, DD results §4]. The candidate that the frozen record could not place, H02's stage-1 fit, is placed through `cited_worlds` and starts from its own world.
- Primary's labels at hi: "interior in the cited reading" at all three margins [frozen: interior]. World 0 is `H02` (throttle), with KL 5.74e-23.
- Absence claims: at each margin, the label is interior, so it is not an absence claim, and the rescue is one [frozen: the same]. "each claim is still censored by the elements that keep a G edge: row 3 …; row 4 …; row 6 …; row 7 …; row 10 …; row 8's lower edge 0.5 (tied to the generator, G)". Each is also bounded by the T rows, the X rows, the cited boxes themselves, the J rows and edges, the slip held at k_s = 1, the search, and V_full's limits (8 candidates, one per label and kind, 15 function evaluations).

### k10022 clean (EN 50160 band, IEC slip: absence)

The frozen reading here is stage DC under `open_rows=widest`. The cited run uses `cited_wide` in its place (item 7), which keeps A(a)'s boxes for rows 2 to 4, 6, 7 and 10. So a difference in the rows that censor a claim comes from leaving `widest`, not from the cited boxes.

- Classes before the leak step: main absorbed at power 0.10 and non-identifiable at ln 3 and ln 10; primary absorbed at all three [frozen: the same]. No leak step [frozen: the same].
- Primary's labels at hi: "no label (primary's class is absorbed)" at all three margins [frozen: the same].
- Absence claims: "an absence claim: no interior primary label at hi" at all three margins [frozen: the same]. Each is still censored by rows 3, 4, 6, 7 and 10 and by row 8's lower edge, and bounded as for D3-H1, V_full's limits apart. On the slip: no listed world moves it, and a lone running direct-on-line motor's k_s was free in stage 1 (f_speed is in 2 of the 4 search spaces the record's certificates hold). Whether stage 2 ran cannot be told from the record.

### k13064 (EN 50160 band, IEC slip: absence)

The frozen reading is again stage DC under `open_rows=widest`, as for k10022 clean.

- Classes before the leak step: non-identifiable at all three margins [frozen: the same]. No leak step: the station's network file is written from documented values [frozen: the same].
- Primary's labels at hi: "threshold_tie (the twin lies within the margin)" at all three margins [frozen: the same].
- Absence claims: "an absence claim: no interior primary label at hi" at all three margins [frozen: the same]. Each is still censored by rows 3, 4, 6, 7 and 10 and by row 8's lower edge, and bounded as for D3-H1, V_full's limits apart. On the slip: the search stopped for the budget before stage 2, so the slip leaves that only stage 2 frees (of drive-fed motors, and of more than one running direct-on-line motor) were never freed; the station's drive-fed pump is one of them (DC results §5). A lone running direct-on-line motor's k_s was free in stage 1 (f_speed is in 16 of the 21 search spaces the record's certificates hold).

### No absence claim is free of the in-scope G rows

On every absence draw, every claim names rows 3, 4, 6, 7 and 10, which got no eligible source, and row 8's lower edge 0.5, which stays tied to the generator. So the frozen reading's absences stay censored.

## The rechecks

All 84 certificates of item 7's list were rechecked under `cited_narrow` and under `cited_wide`, at 0.5 and 0.05 Hz with k_s = 1 and no trade: D1 30, D3 12, D3-H1 11, k10022 clean 15 and k13064 16. Each has a line under both boxes.

- Under both boxes, every certificate has the same membership at each band. The boxes differ only in β above 2.5, and none of the 84 holds a leak (read from the certificates themselves; the report does not print this).
- No certificate rests on values outside the published range. The report prints that phrase nowhere.
- 66 certificates are members under `cited_narrow` at both bands. 45 of them back a margin and stay within every margin they back; the other 21 back none. No certificate's KL under `cited_narrow` leaves a margin it backs.
- 18 are not members at some band, under both boxes alike:
  - 13 fail only at 0.05 Hz, through row 5a: the supply frequency lies outside the band, which is out of scope. Step 0's A(a) recheck failed 12 of them in the same way. The 13th was written after step 0, by stage DC's D1 run under `exact`.
  - 5 fail at both bands through rows 6 and 7: pipe roughness ratios and minor-loss multipliers outside their boxes, which have no source. These are 5 of k10022 clean's 6 certificates from stage DC (the sixth, `documented-w-hat-H01-s0`, is a member), written under `widest`, whose boxes for those rows are wider than A(a)'s. Step 0 did not recheck them, because they were written after it.
- Each rechecked certificate stays a certificate of the setting and reading it was written under.

Stage DA's 12 certificates on these draws were not rechecked, for item 7's reason, and the report lists them.

## The study's defects, where they act (item 6)

- **Defect 5** acts on D3, as frozen (above). It does not act on D3-H1.
- **Defect 2** acted on k13064 at 4 of its 6 twin blocks, in 1 refit (`I9207328aI41488d01B01bufloT`). The candidate's trim, 3.999983502, already sat in its c− interval. In the frozen run it acted at 4 of 4 twin blocks, in 2 refits, at the same trim (DC results §4). The labels are the same as frozen. The report could not tell at some blocks on D1, D3 and k10022 clean, because the record does not keep the candidate's row. It did not act on D3-H1.
- **Defect 1** may have acted on k10022 clean, as the report reads it: the three stage-0 sensor-fault imports (`S042`, KL 4,825, 184.4 and 4,825 against a widest margin of ln 10 ≈ 2.30) are recorded as imported but have no hypothesis row, and the record keeps at most 40 rows, so it cannot tell whether they entered them. The run's `log.txt`, which the reporting script does not read, does not settle it either: it names every import once, when it is imported, including the seven imports that do have rows. The mechanism is the frozen run's, where the checklist found that defect 1 acted (DC results §4): the cited change leaves `candidate_worlds`, the function that drops such fits, as in `1a6c72d`, and the same three imports were offered again. All three lie far above ln 10, so no class, label or threshold candidate could use them. On the other draws, every import without a row is not a sensor-fault fit, so defect 1 cannot drop it.

## Departures

None. The smoke run, the five runs, the rechecks and the report ran as addendum 15 fixes them, once each, and every step ended with exit code 0. The reporting script was not changed after the first cited output.

## Files

- `doconly/CITED-OUTPUTS-2026-11-10.sha256`: the SHA-256 of all 104 output files of the cited reading under `D:/worldparts-data/labeller/runs` (the five run folders, the four recheck folders, the smoke run, every log, verify output and report file, and the queue log).
- `doconly/cited-report-2026-11-10/`: the report's text and JSON, as written.
