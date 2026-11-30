# Reporting notes: the cited reading (addendum 9 item 8)

Written 2026-11-09, before any cited output existed. No cited run, recheck or verify had been made, and none was made for this script. AI agents checked it in three rounds, and none of them was given any cited output. In the first round, a second agent checked the script line by line, and its findings were applied. In the second, one agent checked those fixes and another read the script afresh, and their findings were applied. In the third, one agent checked the second round's fixes, one read the script afresh, and one checked the queue script and the run-setup addendum. Their findings were applied by 2026-11-10. A further agent then checked the third round's fixes and found no must-fix. Its eight remaining points were applied the same day, with tests. No agent has checked those last changes; only their author reviewed them.

What the writer read:
- the predictions file, addenda 9 to 14, and §2 item 5;
- CITED-ROWS-2026-11-09.md and cited_boxes.json;
- the cited labeller (opsbench research/cited/labeller.py, branch claude/cited-labeller): decide, label_dependence, CitedNarrowWorlds, write_certificates, documented_cert_fields, v_full, _refit, refit_bounded, fit_from_cert, cert_sensor_arg, candidate_worlds, Search (its stages and stop reasons), Space and split_speed, threshold_world and _pin, SubRule (c_plus, c_minus, eps) and member_flags, printed_references and asbuilt_box, verify, recheck, main and main_documented_tools;
- item 7's list (opsbench tests/data/cited_item7_certs.json);
- the frozen scorers of DB to DD, their notes and the results files;
- frozen records, run.json files, certificates and step-0 recheck lines, for their formats.

## Command
python -B -P report_cited.py --note ../CITED-ROWS-2026-11-09.md --boxes cited-rows-2026-11-09/cited_boxes.json --cited-file <pkg>/labeller_cited.json --documented-file <pkg>/labeller_documented.json --families-file <pkg>/labeller_families.json --submin-file <pkg>/labeller_submin.json --item7 <opsbench>/tests/data/cited_item7_certs.json [--runs-root D:/worldparts-data/labeller/runs] --expect code=... --expect families=... --expect documented=... --expect cited=... --expect note=... --expect boxes=... --expect submin=... --expect item7=... --expect note_commit=... --expect-label d1=<label> ... --expect-label <run or recheck folder name>=<label> ... --run d1=... --run d3=... --run d3h1=... --run k10022=... --run k13064=... (a second --run for a draw adds a block) --verify <name>=<verify stdout> (repeatable) --frozen d1=<DB folder> --frozen d3=... --frozen d3h1=... --frozen k10022=... --frozen k13064=... --recheck cited_narrow=<folder> --recheck cited_wide=<folder> (repeatable) --frozen-step0 <DA step-0 folder> --frozen-step0 <the other> [--json-out FILE] [--out FILE]

The run-setup addendum gives every value: each --expect, each --expect-label (the --label it names for each run and each recheck folder, a recheck folder by its name), and both DA step-0 folders (doconly-20261015-DA-step0-0bc and doconly-20261015-DA-step0-head). A run's expected label is looked up by its folder's name first, then by its draw. So a rerun after an ask is given its label by its folder's name.

The script writes only --json-out and --out. stdout is UTF-8 with LF line ends, as --out is. The results file quotes the --out file.

## Checks before any line
- Inputs:
  - The note, the boxes, the cited file, A(a)'s documented file, the families file, the submin file and item 7's list each have their expected sha256.
  - The cited file names the note's and the boxes' sha256 and the expected note commit.
  - Its beta boxes equal the note's on every draw.
  - Item 7's list has its schema and, for every draw, a pickle hash, an import list and a recheck set.
  - Any failure voids every line.
  - An expected label for a key that names no draw, no run folder and no recheck folder is a note.
- Each cited run must have:
  - labeller.code_sha256, families_sha256 and sub_minimum.sha256 as expected;
  - documented.sha256 in both places;
  - cited_sha256 in documented, in settings.documented.documented and in cited_worlds;
  - both mapping_note_commit fields equal to the cited file's commit;
  - both overrides exactly {frozen band, frozen slip, open_rows: cited_wide}, and open_rows 'cited_wide';
  - a cited_worlds block for cited_narrow at the run's band, slip and 2B bars reading (A(a)'s 'either');
  - the sub-minimum switch on, no failed isolation audit, and task_sha256 equal to item 7's pickle hash;
  - every command in its run.json equal to the frozen stage's, apart from --out, --label and --import-certs, with open_rows=cited_wide added or in place of widest. Path options (--draw, --bundle, --version-src, --verify-root) are compared as paths: absolute, forward slashes, lower case. A difference in --min-ram-gb or --stage1-also-source is only a note;
  - each command's --out equal to the run folder given;
  - the record's label and each command's --label equal to the expected label (by the run folder's name, else by the draw);
  - documented.import_certs equal to item 7's import list, in order, and each import's recorded sha256 (documented.imports) equal to item 7's for that file;
  - against the frozen record of the draw: source_pins.digest and draw.bundle_sha256 equal to its values; and the expected documented, families and submin hashes equal to its values (item 6 keeps those files byte-identical to e42b29f80a85's). A different labeller.allowlist_sha256 is only a note, since item 6 does not name that file and the isolation audit's result is checked above.
  A failure voids that run's lines. Some runs are reported as failed runs (item 7): a run that did not start (its folder does not exist, or is empty), and a run that failed to finish (no records.jsonl, only records.partial.json, or no record line of the draw). Such a run reads 'not computed (...; reported as a failed run, item 7)', and its line 1 reads 'RUN FAILED'. The run-setup addendum fixes each folder, and the queue makes it just before the run starts. So a missing folder is a run that did not start. A setup failure reads 'not computed (setup check failed)'. When a draw has two runs, both are reported, in the order given.
- Each written certificate is checked for its four hashes, w_d and submin_sha256, documented.cited.option and mapping_note_commit, and documented.overrides. A difference is printed as a note. Written certificates are named as on disk, case kept.
- Each recheck folder must have:
  - run.json with the four hashes and submin_sha256, and overrides exactly {open_rows: option};
  - --recheck-bands holding 0.5 and 0.05, with 0.5 first. The labeller builds the fit, the KL, printed_refs and the 2B bars at the first band, and step 0 used 0.5 there. The labeller's default holds both, with 0.5 first;
  - --trade-to exactly 'none';
  - --out equal to the folder given;
  - run.json's label, the command's --label and every line's label equal to the expected label for the folder's name;
  - the cited hash on every line.
  The command is read as argparse reads it. A failing folder makes its lines 'not computed' under its option only. A folder that does not exist, or that holds neither run.json nor recheck.jsonl, is a recheck that did not start. One with run.json but no recheck.jsonl did not finish. So did one whose recheck.jsonl has a line for fewer of the certificates than its last command names: recheck writes one line per certificate as it goes, an error included. Each is reported as a failed run (item 7), not as a setup failure. The lines such a folder did write are still reported. Its certificates read 'not computed (no recheck line)' under its option.
- Each step-0 folder must hold a --recheck run by stage DA's package (item 7's list: da.package) under DA's documented file (da.documented_sha256). It must have no override (A(a)), and --recheck-bands (the default included) with 0.5 Hz first and 0.05 Hz in it. A folder that fails gives no line.

## What each line reads
S is settings.documented of the draw's last record line. The margins are the families file's margins.thresholds.

2 Certificates and verify.
- Record: S.certificates and certs/**/*.json, against the verify objects by cert.
- The queue runs no verify for a run that wrote no certificate. When such a run's verify file is missing, the line says so. When a certificate was written, a missing verify file is printed as unreadable.

3 Classes before the leak step.
- Record: S.readings.main.cls[m] and S.readings.primary.cls[m].
- Frozen: the same fields of the frozen record.

4 The class after the leak step.
- Record: S.class_V_int, S.class, and S.leak (error, leak_present, V_full candidates, checks and survivors).
- The candidates are placed through rows from S.hypotheses, S.documented.cited_worlds.worlds and the run's certificates (search.start, search.stage, metric.kl). Imports are placed through S.documented.imports.
- A V_full check with an error is a constrained search that failed. v_full tests the polished witness first, so only that witness was tested for the candidate. It is flagged, and it is named among a rescue's bounds.
- Sometimes the leak is present and a class before the leak step is non-identifiable, but no V_full block is recorded. Then each such margin is 'not computed (no V_full block is recorded; ...)'.
- Frozen: the frozen reading as reported. That is the record's class with DD results §4's finding: D3 is defect 5; D3-H1 is a rescue where defect 5 did not act. The script's re-reading of the frozen record from the record alone is printed on its own line.

4b Defects 1 and 2 (item 6: each is reported where it acts).
- Defect 1. Record: S.documented.imports (status 'imported', hid) against the hids of S.hypotheses. For an import with no row, its source certificate (search.stage, search.hypothesis, sensor_fault) says whether it is a stage-0 sensor-fault fit. Only that kind can be dropped by defect 1 (candidate_worlds keeps the stage-0 sensor fits with the lowest fit objective; DC results §4 item 1).
- Defect 2. Record: each twin block, S.threshold.readings.<r>.families.<f>.twin.<b>: S, the candidate (hid, start, sides) and T (hid, start). The candidate's row is found by hid and start in S.hypotheses, the cited worlds and the run's certificates. Submin file: ranges (L, U, m_min), eps_rel and pin_rel.
- Frozen: the same defect-1 and defect-2 lines, from the frozen record. DC results §4's findings are quoted for k10022 clean (defect 1) and k13064 (defect 2). DD results §4's sentences on defects 1 and 2 are quoted for D3 and D3-H1, without the file's Markdown bold. They cover the two draws together, and the source tag says so.

5 Labels at hi.
- Record: S.labels['primary/<m>:hi'] with its reason in S.threshold.readings.primary.labels; label_dependence[...].worlds; and cited_worlds (member_cited_narrow, failed_cited_narrow, kl, kl_cited_narrow, kl_error, theta). Backers are the certificates whose backs_labels name the label. A written certificate that cannot be read counts as a possible backer.
- Note: row 8's cited_narrow and cited_wide boxes.
- Submin file: no_effect_abs.
- Frozen: the label as recorded.

6 D1's claim lines.
- Record: line 5, plus slip_away_from_1, both_bars and meets_claim_2b per world, and the backers' verify results.
- Frozen: the label_dependence flags, read as DB's scorer read them.

7a Absence claims (D3-H1, k10022 clean, k13064).
- Record: lines 4 and 5; S.budget (stopped, exhausted); the stages of the rows and certificates; the slip leaves of every world the record lists; and the search spaces (search.space) of the run's certificates and of its imports' source certificates.
- Note: rows_keeping_G, each element's status and wide_lower_edge_is_G, and the cited boxes and sources.
- The T and X rows come from A(a)'s documented file 'held'.
- Frozen: the same lines, from the frozen record and the settled class of line 4. They are printed even when the cited run fails.

7b D1 and D3 negatives.
- Record: line 5.

8 Rechecks.
- Item 7's list: the certificates of each draw with their sha256, step0_folders, stage DA's certificates, and the run folders it excludes, with their reasons (printed at the end). Each certificate is printed by its path in the list, case kept.
- Recheck lines: per option, sha256, membership at 0.5 and 0.05 Hz, kl_documented, bias_fractions, printed_refs, own_verify and trades.
- The certificate: world_delta, backs, backs_labels, backs_readings, metric.kl and setting.
- Note: row 8's box per option.
- Frozen: step 0's A(a) line, from the step-0 folders: error, own_verify, sha256, membership at 0.5 and 0.05 Hz, and kl_documented.

rows_used and bounded_by are never read. Neither is log.txt.

## How lines are decided
1 Defect 5 (V_full's start world).
- V_full builds a stage-2 candidate on its own world. It reads a stage-1 candidate's parameters on the base world. Otherwise it takes the base world with the candidate's magnitudes.
- Start-tag steps:
  - s0 and s<k> are on the base world.
  - +T, +bufhi, +buflo, +band<v> and +leaf refit on the parent's world. That is the base world only for a stage-0 parent.
  - A step ending in * refits from w*'s projection, which is the base world.
  - A reading refit is on the base world.
  - -twin, +F+ and +F- move the parameters with the world.
  - +proj moves the world but keeps the parameters.
- An import is followed into its source certificate only when that certificate has the same draw, band, slip and boxes.
- For a stage-0 candidate, an imported row whose world equals that of a row decided 'own' is 'own', since a stage-0 certificate's x holds its magnitudes.
- An NI stands when one robust survivor within the margin starts from its own world. If none does, any undecided survivor makes it 'not decided'. If every survivor is on another world, it is 'not computed (defect 5)'.
- A rescue, or a tol-dependent NI, rests on every candidate. One on another world gives defect 5. One the record cannot place gives 'not decided'.

2 The cited_narrow test of a world.
- The world passes when it is a recorded member and its kl_cited_narrow is within the margin (inclusive).
- Membership is checked against beta and the note's box, because cited_narrow differs from the run's boxes in beta alone. A leak at or below no_effect_abs has no beta to check.
- These give 'not decided':
  - a disagreement with the note;
  - a member flag that disagrees with the failed list;
  - a non-member that fails anything but magnitudes_in_ticket_range;
  - a missing KL, or one that raised an error;
  - an infinite KL under cited_narrow, since an interior world's KL in the run lies within a margin;
  - a record flag that differs from this test.
- A KL under cited_narrow that differs from the run's KL is flagged, because addendum 14 says the two are equal. A KL that is infinite on one side only differs too. A KL that raised an error is not compared. The test still reads the recomputed KL.
- A label is 'interior in the cited reading' if one world passes. Otherwise it is 'not decided' if any world is undecided, else 'interior under cited_wide only'.
- An interior label that no written certificate backs is flagged, as stage DB flagged it.

3 The claim lines need one world that meets every condition.
- A failing or missing backer, or a written certificate that cannot be read, is an unknown condition on every world.
- A line is 'in' when one world meets every condition. It is 'unknown' when some world fails none outright. Otherwise it is 'out'.
- These give 'unknown': a failed setup, the wrong band or slip, and a void or missing class or label. Another class or label, or 'undecided', gives 'out'.
- An undecided label gives 'out' whatever its reason, the budget included. This is Default 24 as frozen: stage DB's scorer gives 'out' for a label undecided for the budget, and its own test checks this. Predictions §2 item 5 scores cells, and says that the claim rule is reported apart.

4 The elements behind a failure, each with its row:
- beta against the note's box (cited);
- magnitudes: row 13, split from beta through the same world's cited_wide line at the same band;
- as-built values against A(a)'s box: row 2 for f_q and f_h; row 3 (G) for s_h, f_l and s_l. The small-pump box is used when the recheck line's printed_refs p2_w is 10 kW or less. The documents do not print P2: p2_w is the code's p2_max (labeller printed_references), the same value that asbuilt_box compares. When a pump has no printed row, both boxes are kept;
- leaves: row 6 (G) for roughness, row 7 (G) for minor losses;
- row 1 for 2B, row 4 for a curve that does not fall, row 5a for the band, row 5b for the slip, row 11 for a sensor fault, row 14 for the pair rule.
- The verdict is given band by band. 'rests on values outside the published range' is printed at a band only when every element there has a cited box and the KL under cited_narrow cannot add one. That holds when the KL is within every margin the certificate backs, or when the certificate backs no margin.
- A KL that leaves a backed margin is its own line. It names row 9 (out of scope) and row 10 (G), so it never rests on values outside the published range. Those two rows are behind the certificate at both bands, since the KL is computed once, at the reference band. A band whose elements are all cited then reads 'not resting on values outside the published range as a whole: its KL leaves <margins> (rows 9 and 10)'.
- When the KL is not recorded and the certificate backs a margin, the KL may or may not leave it. So such a band reads 'whether it rests on values outside the published range as a whole is not decided: its KL under cited_narrow is not recorded', and the KL line reads 'not decided'. A certificate that backs no margin reads 'it backs no margin'.
- With no cited_narrow line, the JSON gives no causes (None), not an empty list.
- A member under cited_narrow that is not a member under cited_wide at the same band is flagged: cited_narrow's box lies inside cited_wide's.
- A recheck line, or the file, whose sha256 is not item 7's is 'not computed' under that option: it is not the certificate item 7 lists.
- The frozen line beside each certificate is printed whatever the cited side gives:
  - step 0's reading, when a step-0 folder has a line for the certificate. The line must also have no error, a passed own verification, and item 7's sha256. A line with no sha256 cannot show which file it read, so it gives no reading either. A band whose membership is not recorded reads 'not recorded', and so does a missing KL;
  - for any other step-0 line: 'step 0: not rechecked (...)', or 'step 0 rechecked another version of the file (...)', with no reading;
  - 'not rechecked at step 0 (written in <folder>, after step 0)' for a certificate outside item 7's step0_folders;
  - for a certificate in those folders without a line, 'not given' when no step-0 folder is given or one failed its check, and otherwise 'no step-0 line in the step-0 folders given'.
  On the frozen folders, 44 of item 7's 84 certificates are in step0_folders. Each has a step-0 line, and every one passes these checks.

5 Absence claims.
- Each margin can give two kinds of claim:
  - a primary label at hi that the run does not label interior, including no label;
  - a rescue that stands.
- Any label the run records as interior is not a claim: 'interior in the cited reading', 'interior under cited_wide only', and an interior label whose cited_narrow test is not decided. That test bears on second answers only (item 8).
- An undecided label follows predictions §2 item 5. For the budget, or with no recorded reason, it is 'not decided'. For any other reason it counts as not interior, so it is a claim.
- A void or missing class or label is 'not decided'.
- A class after the leak step that is not computed (defect 5) may hide a rescue. So the rescue there reads 'not computed (defect 5)', whatever the record's class. A class after the leak step that is not decided or not computed reads 'not decided' for the rescue.
- The summary depends on what was found:
  - when there is a claim, it prints the censoring and the bounds, and then 'besides the claims: not decided at: ...; not computed (defect 5) at: ...' when some margin is so;
  - when there is no claim and some margin is not decided or not computed, it prints 'no absence claim decided on this run (not decided at: ...; not computed (defect 5) at: ...)';
  - otherwise it prints 'no absence claim on this run'.
- 'free of the in-scope G rows' only when the note gives every element of rows 3, 4, 6, 7, 8 and 10 a box with no G edge.
- The slip bound says how many worlds the record lists and whether any moves the slip. It also says where the run freed the slip leaves (Default 29):
  - at print slip, k_s = 1 throughout;
  - at IEC slip, a lone running direct-on-line motor's k_s is free in stage 1. There the labeller fits one speed parameter, f_speed, which moves k_s beyond the band (labeller Space and split_speed). A search space that holds f_speed proves such a motor. A space without it proves nothing, since an imported row keeps its source's space. So when no space holds it, the line says the record cannot tell;
  - at IEC slip, the slip leaves of drive-fed motors, and of more than one running direct-on-line motor, are freed in stage 2 only. Stage 2 ran when a row or certificate is at stage 2. It was never reached when the search stopped for the budget or an early witness. Otherwise the record cannot tell, since it keeps at most 40 rows.
- For k10022 clean and k13064, the block says that the frozen reading is stage DC under open_rows=widest (A(c)), and that cited_wide keeps A(a)'s boxes for rows 2-4, 6, 7 and 10. So the frozen lines of lines 3 to 7 were read under other boxes for those rows. Section 8's frozen lines are step 0's A(a) rechecks, under the same boxes as cited_wide when the beta boxes are equal. The frozen summary quotes both cells of DD results §5's table: the documented reading and the result.

6 D1 and D3 negatives.
- 'no second answer found (bounded by the search)' for no label or a label that is not interior.
- A label that is interior under cited_wide only reads 'no second answer in the cited reading: the label is interior under cited_wide only (no world behind it passes the cited_narrow test)'.
- An undecided label follows predictions §2 item 5, as in 5. For the budget, it reads 'not decided (the label is undecided for the budget: predictions §2 item 5)'. With no recorded reason, it reads 'not decided'. For another reason, it is a negative that counts as not interior.

7 Defect 2.
- The line uses DC results §4's definition, per twin block: when the candidate already sits at c+ or c-, T is the candidate itself and no refit is made. The frozen package makes the refit all the same.
- The candidate sits at c+ or c- when each fault of S, on the candidate's own side, lies in T's pinned interval. That interval is [c+, c+ + pin_rel eps] when counted, and [c- - pin_rel eps, c-] when sub, with c+- = m_min +- eps and eps = eps_rel (U - L) (labeller threshold_world and _pin).
- Defect 2 acted where the candidate sits there and a refit was made (T is not the candidate's own row). It did not act where the candidate does not sit there. A fill twin, whose T is the candidate itself, makes no refit.
- A block cannot be told when the candidate's row is not among the record's rows, when a fault of S has no recorded magnitude or side, or when the fault's range is not in the submin file. A sensor fault's range is in units of its tag's accuracy, which the record does not give.
- The line counts the blocks and the distinct refits (T rows). On the frozen records, defect 2 acted at all 4 of k13064's twin blocks, in 2 refits: DC results §4's 'twice'. It did not act on D1, D3, D3-H1 or k10022 clean. DD results §4 says the same for D3 and D3-H1.

## Limits
- On the frozen D3-H1 record, H02's s1 fit is hidden by de-duplication. So the re-reading of the frozen record says 'not decided', and the frozen line is the checklist's finding. A cited record can place this fit through cited_worlds.
- Row 13 and beta share one failure name, so splitting them needs the same world's cited_wide line.
- Defect 1 can be settled only beyond the record, where an import has no row. The script says so, and the checklist reports it (item 6).
- Defect 2: the fixed labeller on opsbench master skips a refit only when every other fault of the candidate also lies inside its T bounds. The record does not give those bounds. So the line follows DC results §4's definition, which reads the faults of S only.
- The script does not check the package's COMMIT file or which package ran the separate --verify. The code's sha256 identifies the bytes that ran. The verify output does not name its code, so the run-setup addendum fixes the verify command.

## Tests
set CITED_REPORT_FIXTURES=<folder>; python -B -P -m pytest -p no:cacheprovider -q test_report_cited.py (114 tests).
They cover:
- each input, run and recheck-folder setup failure; the labels (a rerun's by its folder's name); --out; the source pins; the bundle; item 6's identity; and each import's sha256;
- the command and import checks, path options spelled another way, and the reference band;
- failed, repeated and never-started runs (an empty folder included), and rechecks that did not start, did not finish, or were cut off part-way;
- every label and claim branch, including an unreadable backer and an infinite KL;
- defect 5: D3 as frozen; D3-H1 placed through cited_worlds or an import, or left undecided; a projection; a tol-dependent class; mixed NI survivors; stage-0 imports; no V_full block;
- defects 1 and 2, on the frozen k10022 clean, k13064, D1, D3 and D3-H1 records, and on a fill twin, a missing row and a sensor fault;
- the absence claims: undecided labels, interior labels whose test is not decided, a defect-5 rescue, the slip bound, and the G-edge naming (with the free case). The slip bound includes a lone direct-on-line motor freed in stage 1, on the frozen k10022 clean and k13064 certificates and through an import;
- the band-by-band recheck causes, with the KL leaving a backed margin, not recorded, or backing no margin;
- the recheck lines that are not item 7's files, and the step-0 lines, on the real DA step-0 folders too (including lines and folders that give no reading);
- item 7's counts and its excluded folders;
- the frozen quotes;
- a missing verify file when no certificate was written, and certificate names with their case kept;
- the CLI's UTF-8 output, and LF line ends on stdout.
