# Deviations from PROTOCOL.md

PROTOCOL.md is not edited. Every departure from it is listed here, dated, with the reason. Results report all of them.

## 2026-10-09: search run (step 2)

1. **Raw file names carry a page suffix.** The protocol names raw files `<source>-<query id>-<UTC date>.<ext>`. A query can need several pages, so the runner adds a suffix after the date: `-start00000` (arXiv offset), `-page000` (Semantic Scholar page) or `-000` (metadata lookup). Nothing else differs. The hashes are in `search/RAW-HASHES.txt`.

2. **Web search times are approximate.** The agent's web search tool returns no timestamp. The three web queries ran once, in a row, at about 04:55 UTC; `search/LOG.md` gives that time and says it is approximate. The tool returns a list of titles and URLs, which was saved as the raw file for each query.

3. **One metadata lookup, not a search.** Some Semantic Scholar and web records name an arXiv paper but carry no first-version date or abstract. One arXiv API call by id list (`id_list=`, 68 ids) fetched those fields. It is logged in `search/LOG.md` as a lookup. It added no records.

4. **Seven duplicates were missed by the deduplication script.** The protocol deduplicates first by arXiv id. Seven Semantic Scholar records name their arXiv paper only through the arXiv DOI (`10.48550/arXiv.<id>`), and the script did not read the id from the DOI. So they stayed in their own groups:
   - D1744 is the same paper as D0153 (arXiv 2503.12931);
   - D1827 = D0394 (2509.04731);
   - D1939 = D0514 (2510.21244);
   - D1956 = D0009 (2309.16120);
   - D1966 = D0175 (2504.08525);
   - D2002 = D0205 (2505.12135);
   - D2004 = D0074 (2409.14302).

   `search/records.csv` is left as built (2,020 groups) so that group ids stay stable. The seven pairs are merged at stage 2. Counted by the protocol's rule, there are 2,013 unique records.

5. **File names in the orchestrating task.** The task that started this run asked for `hits.csv`, `screening.csv`, `prisma.md`, `eligible.csv` and `draw_sample.py`. The protocol's own names (`search/records.csv`, `screening/stage1.csv`, `screening/PRISMA.md`, `sample/eligible.txt`, `sample/sample.py`) were used instead, because the protocol is fixed.

6. **Pilot files not read.** The orchestrating task asked the screener to read files that section 7 bars screeners from reading (the second-domain scoping files, OBJECTIONS, LITERATURE-CHECK, DIRECTION and the September survey). S1 did not read them. S1 read only PROTOCOL.md, the records, and the public papers and repositories.

## 2026-10-09: stage 1 (step 3)

7. **Only S1 ran.** Section 6 needs S1 and S2 to be separate Claude sessions, and J a third one (section 10). This run was a single session, and it could not start other sessions. It acted as S1 only. What follows:
   - `screening/stage1-check.csv` lists the 248 records for S2's check, drawn with the protocol's formula. It shows no S1 decisions. S2 has not done the check, so stage-1 agreement and kappa are not yet reported.
   - Stage 2 was assessed by S1 alone (`screening/stage2-S1.csv`). `stage2-S2.csv` and `stage2-final.csv` do not exist yet, and no disagreements have gone to J.

8. **S1 screened unique records.** S1 judged each deduplication group once, since a group holds copies of one record. In `screening/stage1.csv` every record carries its group's decision. The S2 check sample is drawn over all 2,473 record ids, as the protocol says (10 % rounded up, so k = 248).

9. **GitHub records were screened from a compact view.** For the 465 GitHub-only records, S1 saw the description and the first 100 README lines in a compacted form: badges, images and HTML tags were removed, and the text was cut after about 1,100 to 2,200 characters. The full first-100-line files are kept in `D:/worldparts-data/survey-e5a/readmes/` for S2. Stage 2 used the full README.

## 2026-10-09: stage 2, known-item check and provisional sampling (steps 4 and 5)

10. **Stage 2 by S1 only, so the eligible list is provisional.** S1 assessed all 358 stage-2 groups, as follows.
    - The decisions are in `screening/stage2-S1.csv`. Each I-field is "y: evidence", "n: evidence" or "-" (not reached). Criteria were checked in section 5 order, and the first failing one gives the code.
    - Without S2 and J there is no `stage2-final.csv` and no `sample/eligible.txt`.
    - The 205 benchmarks S1 found eligible are in `sample/eligible-provisional-S1.txt`.

11. **How papers were read.** Paper pages were fetched by script, 3 seconds apart, and kept in `D:/worldparts-data/survey-e5a/stage2/`:
    - arXiv abstract and HTML pages;
    - repository metadata and READMEs;
    - Semantic Scholar records.

    S1 worked from per-group digests that hold:
    - headings;
    - sentences found by keyword;
    - links.

    Where a criterion was not settled by the digest, S1 searched or read the relevant section of the cited source. Evidence cites the section or README heading. Code was found by:
    - links in the paper or on its project page;
    - `gh api` repository searches, logged with their date in the I5 evidence.

12. **GitHub access.** The local `gh` token is refused by the `microsoft` and `microsoftarchive` organisations (SAML). Their public repositories were read with unauthenticated GitHub API calls and raw files. `microsoft/promptbench` has moved to `microsoftarchive/promptbench`.

13. **Anonymous GitHub not machine-checkable.** `anonymous.4open.science` answers scripts with a bot check, which was not bypassed. For three eligible benchmarks, I5 rests on the code link printed in the paper; the contents were not listed:
    - LLM-BabyBench (D0205);
    - BloomAPR (D0443);
    - FireFly (D0938).

    The known item TelemetrySuffBench is in the same position.

14. **Pages refused or closed.**
    - The MDPI article page of ClaimPilot (D1864) returned HTTP 403 to scripts. The decision uses the Semantic Scholar abstract and the repository README.
    - Several records were judged from the abstract alone, because no full text was readable:
      - no arXiv HTML: D0767, D0865, D1127;
      - closed or conference-only papers: D1690, D1803, D1826, D1916, D1953, D1954, D1964.

    Their notes say so.

15. **Semantic Scholar rate limits.** Paper lookups for records without an arXiv version got HTTP 429. Their abstracts were taken from the raw search files saved at step 2, which were not re-queried.

16. **Duplicates merged at stage 2 (X-dup).**
    - D0752 is merged into D0414 (Reasoning Core suite paper).
    - D0862 is merged into D0639 (Ghost-100, 800-image version). The benchmark is judged on its versions: its later version grades automatically, so Ghost-100 is eligible.
    - D0901 is merged into D0502 (Forge is NP-Engine, with the same tasks and repository).
    - D1622 is merged into D1150 (VBVR-Pro repository record).
    - D2004 is merged into D0074 (PretextTrans).
    - D1939 has the same paper as D0514. D0514 was excluded at stage 1, so this benchmark counts once, as X-dup.

17. **Benchmark ids corrected.** Before sampling, eligible benchmarks were checked for an introducing arXiv paper:
    - S1 searched each `gh:` id's README for an arXiv link;
    - S1 looked up the names of open cases by title in the arXiv API.

    These lookups are not part of the search and added no records. Five ids changed:
    - D0140 FineCops-Ref became arXiv:2409.14750;
    - D1264 EnterpriseBench became arXiv:2510.27287;
    - D1375 PuzzleClone became arXiv:2508.15180;
    - D1651 DRE-Bench became arXiv:2506.02648;
    - D0585 lost a `#name` suffix, since its paper has one benchmark.

18. **Sampling run on the provisional list, twice.**
    - `sample/sample.py` is Appendix C as written, with the protocol commit filled in. It was run through `sample/run_provisional_S1.py`, which changes only the input path.
    - The first run was made before the corrections in item 17 had been applied to four of the ids. Because the shuffle depends on the sorted id list, that run is void. Its output is kept unchanged as `sample/sample-provisional-S1-discarded-run1.json`.
    - The second run, after the corrections, is `sample/sample-provisional-S1.json`.
    - The official sample is drawn once, on `sample/eligible.txt`, after S2 and J. Any change to the eligible set will change it.

19. **Family lists and pins deferred.** Section 8 asks for these before coding, in `sample/sample.json`:
    - task-family lists;
    - family draws;
    - paper and code pins.

    The provisional sample will be redrawn, so they were not recorded for it. They belong to the official sampling step. `run_provisional_S1.py --families FILE` applies `sample.py`'s own `draw_family` when the lists exist.

20. **Known-item recall check by S1 alone, mostly from abstracts.**
    - The result is in `screening/known-items-S1.csv`.
    - S2 has not judged these items.
    - The search retrieved 2 of the 12 list-1 items S1 judged eligible, and 0 of 2 from list 2.
    - Per section 7, none were added to the frame.

## 2026-10-09: coding, agreement, adjudication and analysis (steps 6 to 9)

Items 21 and 22 restate what the coders reported in `coding-A.md` section 3 and `coding-B.md` ("Deviations"); they asked for them to be logged here. Items 23 to 31 are the adjudicator's (J, "adjudicator-1", model `claude-opus-5-5`).

21. **Coding ran on the provisional sample, with coder-made family lists.**
    - There is no `sample/sample.json`. Both coders coded the 15 ids in `sample/sample-provisional-S1.json`.
    - Each coder made its own family lists and pins and drew with `sample.py`'s `draw_family`. Section 8 gives this to the sampling step, before coding.
    - Output: `coding-A.json` and `coding-A.md`, `coding-B.json` and `coding-B.md` in this folder, committed separately (a653e14 for B, d7ef6be for A). Section 10 asks for per-benchmark YAML outside the repository and one joint commit. Copies are in `D:/worldparts-data/survey-e5a/coding/A/` and `.../B/`.
    - Coder A printed S1's stage-2 rows for the 15 ids to find names and repositories. Those rows hold eligibility notes, not rubric codes.
    - Both coders say they did not open the files section 7 bars, and coder A says it did not open coder B's files.
22. **No log audit.** Section 10 asks for each coder's tool-call log to be archived in `D:/worldparts-data/survey-e5a/logs/`, hashed in `coding/LOG-HASHES.txt`, and searched for the other coder's folder and the barred files. No such folder exists. Independence rests on the coders' own statements.
23. **File names and order.**
    - Kappa: `analysis/kappa.py` and `analysis/kappa.txt`, as section 10 names them. They were committed (33b304f) before any adjudication file was written. J had already opened some cited evidence for the three disagreements. That cannot affect kappa, which is computed from the two sheets alone.
    - Adjudication: one file, `adjudication.json`, built by `analysis/build_adjudication.py`, next to the coders' JSON sheets. Section 10 asks for `coding/adjudication/<id>.yaml`.
    - Analysis: `analysis/headline.py` and `analysis/headline.txt`.
    - `kappa.txt` adds supplementary rows: R4a and R4b, and the 12 benchmarks where both coders coded the same family.
24. **Family rule set by J.** The two coders drew different families for three benchmarks: SIBB, Hyperphantasia and Graph2Eval.
    - J applied one rule to all 15: family names come from the paper's task table when there is one, and from the repository's registry otherwise. Section 8 names the paper's task table first.
    - The rule changes only Hyperphantasia's draw: Seven Segments (coder A) instead of Linear Trajectory (coder B).
    - J knew both coders' codes when it set the rule. The other family's codes are reported as sensitivity E3.
25. **Two units where neither coder coded the protocol's family.**
    - **TimelineQA.** The sample id `arxiv:2306.01061` is the PostText paper. TimelineQA is `arxiv:2306.01069` (arXiv API, 2026-10-09). No eligible id sorts between the two, so the sample is unchanged. But the corrected id draws the `atomic` family, and both coders coded `multi-hop`.
    - **SIBB.** Coder A dropped three Notes generators because the app was unavailable, which is not an I2–I4 reason. Coder B dropped nothing, although the three "ambiguous" generators answer the agent's clarifying questions (a simulated user, so they fail I4). Without those three, the draw is `gen_notes_word_range`, which neither coder coded. Other SIBB generators may also fail I4.
    - In both cases the coders' agreed codes are kept as a flagged stand-in, and sensitivity E4 drops them. The official sampling step must fix these lists and use the corrected id.
26. **Graph2Eval is ineligible (I3, X-gold), confirmed by J.**
    - Every document-task gold is free text written by the generating LLM.
    - Its replacement under section 8 is the first reserve id, `arxiv:2510.27287`. It has not been coded, so the headline uses n = 14.
    - The sample is provisional (item 18), so the official draw may make this replacement unnecessary.
27. **I5 reading for HERB, CompliBench and OSI-Bench.**
    - Each public repository holds the scorer and the released data, but not the generator or task-validation code.
    - J counted the scorer as gold code under section 3, which defines the gold as the graded answer or the grader's rule for accepting answers.
    - The stricter reading excludes all three. That is sensitivity E2.
28. **Sensitivity rows added by J.** Rows E1–E7 in `analysis/headline.txt` cover questions the protocol did not foresee: eligibility, family choice, stand-ins, and the DARG decision.
29. **Barred files not read; study plan read late.**
    - The orchestrating task asked J to read `paper/OBJECTIONS.md`, `paper/SECOND-DOMAIN-SCOPING-2026-10-08.md` and `paper/second-domain-wf-2026-10-08.json`. Section 7 bars the adjudicator from these, so J did not open them. Objection 7 is quoted from the protocol's own header.
    - J read `paper/STUDY-PLAN-2026-10-07.md` §E5 only after the adjudication commit (09db70b), to write RESULTS.md.
30. **Incidental notes not moved.**
    - The coders listed task-level observations in `coding-A.md` section 5 and at the end of `coding-B.md`. Section 12 wants them in a private `coding/INCIDENTAL.md`.
    - J did not move them; that is left to the owner. RESULTS.md keeps to design-level statements and does not use them.
31. **The adjudicator is the same model as the coders and S1** (`claude-opus-5-5`), in a separate session. The protocol asks for an Opus session distinct from the coders, which this is. The shared model is a limitation, not a departure.

## 2026-10-09: S2 screening, run late (step 3)

Items 32 to 40 are S2's (screener 2, model `claude-opus-5-5`, a separate session from S1, the coders and J).

32. **S2 ran after the provisional sample, coding and adjudication.**
    - Section 6 puts S2's blind stage-1 check and its stage-2 assessment before sampling. S2 ran on 2026-10-09, after steps 6 to 9.
    - Commits: 753a5c1 (blind stage-1 check, 248 records) and ad7056a (`screening/stage2-S2.csv` and `screening/known-items-S2.csv`).
    - The provisional sample, coding and adjudication rest on S1's screening alone. Stage-2 agreement (section 6) and J's rulings on S1–S2 disagreements are still to do. S2 did not compare its decisions with S1's.
33. **Owner decisions of 2026-10-09, as S2 applied them.**
    - The owner set five defaults:
      1. For I5, a public scorer that implements the grader's rule counts as gold code. The strict reading becomes a sensitivity row.
      2. Families come from the paper's task table first, then from the repository's registry.
      3. Stand-in families are replaced by the official sample's families.
      4. J's DARG ruling stands.
      5. TimelineQA's id is `arxiv:2306.01069`.
    - Default 1 decides I5 for 11 groups, which S2 marks eligible: D0168, D0273, D0305, D0661, D0845, D0908, D0986, D1236, D1290, D1348 and D1803. Each one's evidence says so; under the strict reading they would be X-code. The known-item check uses the same default for ZebraLogic.
    - Default 5 sets the id for D1346 (`gh:facebookresearch/personal-timeline`).
    - Defaults 2 to 4 concern sampling and coding, not screening. S2's DARG row (D0053, eligible) is S2's own reading. J's ruling governs DARG's final status.
34. **Pages S2 did not open.**
    - anonymous.4open.science gave a bot check (HTTP 403) to both curl and WebFetch. S2 did not bypass it.
    - Four groups whose only code link is such an archive are marked I5 yes, "unverified": D0392, D0443, D0464 and D0881. A fifth, D0640, also has a public GitHub mirror, which S2 checked.
    - The publisher page for `doi:10.3390/fi18090465` (D1864) returned 403. S2 did not bypass it either.
35. **S2 reused S1's raw page cache, but not S1's notes.**
    - For stage 2, S2 read paper HTML, abstracts and README snapshots from `D:/worldparts-data/survey-e5a/stage2/` through its own dossier script. These are the pages `fetch_stage2.py` saved. The script shows no S1 decision or note.
    - When the cache was empty, S2 fetched pages itself:
      - arXiv HTML for 11 papers;
      - the arXiv API, for ids and dates;
      - the GitHub API, for repository trees and head commits, and GitHub search, for code by title and by arXiv id;
      - the Hugging Face API, for dataset file lists.
    - S2 did not read `stage2-repo-checks.json` or the output of `verify_repos.py`.
36. **Stage-1-check additions in stage 2.**
    - S2 read S1's stage-1 decisions after its own blind check was committed. It read only the group id and the include, unsure or exclude letter, which it needed to build the stage-2 list.
    - S2 included seven groups that S1 had excluded: D0596, D0999, D1115, D1149, D1439, D1665 and D1694. Under section 6, these go on to stage 2.
    - S2 assessed all seven and excluded all of them:

      | Group | S2 code |
      |---|---|
      | D0596 | X-model |
      | D0999 | X-type |
      | D1115 | X-interactive |
      | D1149 | X-code |
      | D1439 | X-type |
      | D1665 | X-gen |
      | D1694 | X-gold |

    - S1 has not assessed these seven at stage 2.
37. **What S2 saw of later steps before its own commit.**
    - Before ad7056a, S2 searched this file for "TimelineQA" and "DARG", to check the owner's defaults 4 and 5.
    - The hits showed two lines, in items 25 and 28. They say that TimelineQA was in the provisional sample and that J made a DARG decision.
    - S2 had decided DARG earlier (D0053). The owner's default 5, which named TimelineQA, had already reached S2 with the task.
    - S2 did not open `stage2-S1.csv`, `known-items-S1.csv`, `sample/`, `coding-*`, `adjudication.json` or `RESULTS.md`. It read the rest of this file only after ad7056a.
38. **Benchmark ids S2 found for GitHub-only records.**
    - For `gh:` records whose paper exists, S2 used the arXiv id found by title search or the README, following the rule arxiv > doi > gh. These are D1259, D1264, D1343, D1348, D1351, D1362, D1375, D1390, D1452, D1459, D1461, D1490, D1494, D1511, D1532, D1562, D1572, D1591, D1628, D1639, D1659, D1662 and D1680.
    - None of these ids is a record in the set, so the dedup groups are unchanged.
    - D1591 (OrgForge, `arxiv:2603.14997`) and D0810 (OrgForge-IT) share a repository, because `aeriesec/orgforge` redirects to `tenurehq/orgforge`. S2 kept them as two benchmarks.
39. **Known-item check.**
    - Section 7 says ZebraLogic is on both lists, but list 2 as printed has six entries, so S2 counted it on both.
    - Reasoning Gym is marked "indirect". Only a wrapper (D1340, merged as X-dup) and a multilingual extension (D1259) were retrieved, not the paper or its main repository.
    - S2's recall:
      - List 1: 2 of the 13 items S2 judged eligible were retrieved, or 3 counting Reasoning Gym.
      - List 2: none of the 3 eligible items was retrieved. TRACE was retrieved but is X-code.
40. **S2's readings where the protocol is silent** (for J). Each one is flagged in the `S2_borderline` column of `stage2-S2.csv`.
    - **I4.** Reading, querying, running or editing fixed material counts as static, even over many tool calls, in a container, or in desktop and mobile apps over seeded data. These fail I4:
      - tools that invent outputs when called;
      - simulators that answer experiments;
      - user simulators and counterpart agents;
      - hidden rule systems that the agent must probe;
      - grader feedback on resubmissions.

      Live web reading is static but not frozen, which is borderline.
    - **I2.**
      - Templates or code that instantiate curated problems count as generated.
      - Paraphrases or context rewrites of curated items do not (X-gen).
      - Hand-written task suites do not.
    - **I3.** Tests or reference solutions written by an LLM and validated by execution count as checkers, which is borderline. Labels fixed by an injection plan or a generation prompt count when the generated structure fixes the answer. LLM-written answers and LLM judges without such a structure fail.
    - **I1.** Method papers that release a task generator or a training-data generator for RLVR count. Pure studies and harnesses do not (X-type).

## 2026-10-09: J's screening adjudication (step 4)

Items 41 to 52 are J's (adjudicator-1, model `claude-opus-5-5`). This is a new session. It is not S1, S2, either coder, or the agent that wrote PROTOCOL.md. The files are:
- `screening/stage2-final.csv`, `screening/known-items-final.csv` and `sample/eligible.txt`;
- the scripts that build them, `screening/make_stage2_final.py` and `screening/make_known_items_final.py`;
- `screening/prisma-counts-final.json` and the rewritten `screening/PRISMA.md`.

41. **Owner decisions of 2026-10-09.** The owner set five defaults for questions J raised during coding. J applies them as follows.
    1. **I5.** A public scorer that implements the grader's rule counts as gold code. The strict reading is reported as a sensitivity row.
       - Eleven eligible benchmarks rest on this default. They are listed in `screening/PRISMA.md`.
       - J added GeoGoal (D0635) to S2's list, and kept HERB and OSI-Bench (item 27) on it.
    2. **Task families.** The paper's task table comes before the repository registry when families are listed. This applies at sampling (step 5).
    3. **Stand-in families.** Stand-in families (item 25) are replaced by the official sample's families. This applies at sampling and coding.
    4. **DARG.** J's DARG ruling stands. That ruling concerns R3, not eligibility; both screeners found DARG (D0053) eligible.
    5. **TimelineQA.** Its id is `arxiv:2306.01069`, confirmed by the arXiv API. `2306.01061` is the PostText paper.

42. **The 7 check groups had no stage-2 assessment by S1.**
    - Section 6 has S1 and S2 each assess every stage-2 record. S1's session was not available for the 7 groups that S2's stage-1 check sent on (item 36).
    - J took S1's stage-1 exclusion as S1's position. S2 excluded all 7 after reading the papers, so the two screeners agree on the outcome. S2's stage-2 codes are kept.
    - The 7 are outside the stage-2 agreement figures, which cover the 358 groups both screeners assessed.

43. **How agreement was computed.**
    - **Stage-1 check.** Computed over the 248 checked records: include or unsure, against exclude.
      - S1 judged groups and S2 judged records. Each record carries its group's S1 decision.
      - Result: 241 of 248 agree, 97.2 %, kappa 0.91.
    - **Stage 2.** Computed over the 358 groups, eligible against excluded, with merged duplicates counted as excluded.
      - Result: 317 of 358 agree, 88.5 %, kappa 0.76.
      - Two of the 41 disagreements are only duplicate handling: D0901 and D2004.

44. **What J read.**
    - **Sources.** J read both screeners' sheets after both were committed, and the sources they cited:
      - paper HTML from the stage-2 cache on D:;
      - arXiv HTML that S2 had fetched itself, re-fetched once each (EnterpriseBench, Graph2Eval, ClawEnvKit, M3-Bench), 3 s apart;
      - repository trees and READMEs (`gh api` or the GitLab API);
      - Hugging Face dataset metadata.
    - **Beyond section 6.** Section 6 says J decides "from the cited evidence only". When the cited section did not settle a question, J read the rest of the cited document. Examples:
      - the release paragraph of unix-ctf;
      - App. A.2 of PhysicsMind;
      - the test-split paragraph of MCP-RiskCue;
      - the scorer inside GeoGoal's cited repository.
    - **Three lookups outside any screener's citations:**
      - one arXiv API call by id list, to confirm the DRE-Bench, TimelineQA and CUA-Gym ids;
      - the Hugging Face API for Spatial-CAPTCHA-Bench's dataset link;
      - GitLab's full tree for TRAVELER. S1's listing had stopped at the first page.
    - **Not read.** J opened none of the files that section 7 bars, and no coding file. Anonymous GitHub and the MDPI page were not opened, because both serve bot checks.
    - **Kept.** The four arXiv pages J fetched are in `D:/worldparts-data/survey-e5a/stage2/J/`.

45. **Rules J applied where the protocol is silent.** One rule per question, applied to every disagreement it touches.
    - **(a) Live web is not static (I4).** Section 3 requires the agent's information to be "fixed when the task is generated". This gives X-interactive for D0605 Needle in the Web, D0839 The Amazing Agent Race, D1895 VERITAS and D2014 TaskCraft.
    - **(b) Information that appears in response to the agent's actions fails I4.** Examples:
      - logs drawn at random per call (D0547);
      - LLM-generated tool outputs (D0938);
      - a running service with traffic and cron (D1342);
      - escape-room content that is revealed step by step (D1236);
      - grader feedback on resubmission (the `resolve` task of D1626).
    - **(c) An Anonymous GitHub link printed in the paper passes I5, unverified.** Both screeners stated this rule. It covers D0392, D0443, D0464 and D0881. The owner can open these links in a browser. A sensitivity row without them is advised.
    - **(d) Mixed grading within each task.** When each task mixes code checks with an LLM judge, I3 holds only if the program-graded part is most of the grade or a separately reported split.
      - VerIF (D0270): 77.7 % of constraints are LLM-judged, so X-gold.
      - ClawEnvKit (D1643): 40 to 60 % of the score is LLM-judged, so X-gold.
      - MOSAIC (D0668) was found eligible by both screeners with the unit "rule-checked constraints". J did not reopen an agreed decision. MOSAIC would pass this rule only if its rule-checked constraints are reported separately. **For the owner to check.**
    - **(e) Families.** A benchmark passes I2 to I4 if at least one separately reported family passes. This was S1's "unit" practice, and section 8 removes failing families at sampling.
      - It applies to TRAVELER, HERB, Tool-Genesis and DynCode-Bench (units in `stage2-final.csv`).
      - It applies to MUSE (D1180): only its Jigsaw task has a computed gold. MUSE then fails I5.
    - **(f) Versions.** A later paper that extends the generator in the same repository, under the same name, is a version of the same benchmark. It is not a "changed generator" (section 4.3).
      - Ghost-100 is one benchmark, `arxiv:2601.06460`. It is eligible through the 800-image release, whose H-Rate is rule-based. S2 had read that release as a separate, ineligible benchmark.
      - Forge is a version of NP-Engine (`arxiv:2510.16476`).
      - Reasoning Core's second paper (D0752) was already merged by both screeners. S2 asked J whether it might be a new benchmark; under this reading it is not.
      - The other reading would give Ghost-100 the id `arxiv:2604.18803` and add `arxiv:2603.02208` to the frame.
    - **(g) Gold carried over from human or dataset labels fails I3.** A gold computed by program from annotated structure passes (the SpatialRGPT precedent, which both screeners accepted).
      - DyReMe (D0478) keeps each seed's diagnosis, so X-gold.
      - Most MUSE tasks copy annotator labels.
    - **(h) Mined collections fail I2.** Real functions or commits wrapped with generated instructions and tests do not count as generated: Code2Bench (D1764), and R2E-Gym in the known-item check.
    - **(i) A third-party reimplementation is not the benchmark's code (I5).** unix-ctf (D0977): the authors withhold the artefact.

46. **Exclusion codes.** In 27 groups both screeners excluded the benchmark with different codes. J recorded the first code that applies in section 5's order; each row gives the reason.
    - Two rulings follow J's own rules: D1340, the Reasoning Gym wrapper, is X-type, and D0862, Ghost-100's later version, is X-dup.
    - D1340 is not X-dup, because no record in the frame introduces Reasoning Gym. So the frame does not gain Reasoning Gym through a wrapper.

47. **Benchmark ids.** For 7 eligible groups the screeners gave different ids.
    - J used the arXiv paper each README links: D1329, D1389, D1424, D1425 and D1645.
    - DRE-Bench (D1651) is `arxiv:2506.02648`, the DRE paper, confirmed by the arXiv API.
    - TimelineQA (D1346) is `arxiv:2306.01069` (owner default 5).
    - For excluded groups the id does not enter the frame. S1's id is kept unless J changed it in `stage2-final.csv`.

48. **The final eligible list has 204 benchmarks.** That is 189 agreed and 15 after J. It differs from S1's provisional 205: ten ids out and nine in (`screening/PRISMA.md`).
    - The provisional sample and the coding on it (items 18 to 28) stay provisional.
    - Two of the provisional sample's ids are not in the final list: TimelineQA's wrong id and Graph2Eval. Its first reserve id, EnterpriseBench, is now X-gold.
    - **Format.** `sample/eligible.txt` has one id per line, sorted, with LF line endings. `sample.py` strips each line, so the line ending does not change the sample.
    - **Not run.** J did not run the sampling script. Section 6 requires `eligible.txt` to be committed before it runs; step 5 runs it.

49. **Known-item check.** J's table is `screening/known-items-final.csv`. J settled four differences:
    - **R2E-Gym:** X-gen, as rule 45(h). S2 had found it eligible.
    - **ITBench:** X-gen. Its 94 scenarios are authored, and I2 comes before I4.
    - **SREGym:** X-interactive. The abstract shows a live system, but does not show that its 90 problems are hand-written.
    - **Reasoning Gym:** not retrieved. Only a wrapper and an extension were found; S2 had marked it "indirect".

    ZebraLogic counts on list 2 too, as Appendix A says, so list 2 has seven items.

    Recall:
    - List 1: 2 of 12 eligible items were retrieved.
    - List 2: 0 of 3 were retrieved.

50. **The exclusion count at stage 1 changes from 1,662 to 1,655 groups.** The 7 check groups moved to stage 2. Stage 2 now holds 365 groups and 519 records.
    - S1's `prisma-counts.json` and `make_stage2.py` are left unchanged as S1's provisional record.
    - The final counts are in `prisma-counts-final.json`.

51. **Borderline rulings for the owner's spot-check.** Each has its reason in `stage2-final.csv`:
    - Ghost-100's version reading (D0639 and D0862), rule 45(f);
    - GeoGoal's I5 under default 1 (D0635); its repository holds only the training reward that equals the Skeleton Rate;
    - neuro-san-benchmarking (D1304), a harness repository whose generator J counted under I1;
    - VBVR-Pro (D1150), X-model, although its interleaved generators include multimodal language models;
    - MUSE (D1180), X-code through the Jigsaw unit, rule 45(e);
    - the four unverified Anonymous GitHub links, rule 45(c);
    - MOSAIC, rule 45(d).

52. **No agreed decision was reopened** except where a screener referred it to J (D0752), or where it was tied to a disagreement at the benchmark level (D0862, through D0639). Section 6 gives J disagreements only. The 1,655 stage-1 exclusions outside the check sample were not re-examined.

## 2026-10-09: official sampling (step 5)

Items 53 to 60 are the sampling step's (a separate session, model `claude-opus-5-5`; it is not a screener, a coder or J). Files: `sample/sample-run-stdout.json`, `sample/family-lists.json`, `sample/draw_families.py` and `sample/sample.json`. Raw pages, repository trees and fetched files are in `D:/worldparts-data/survey-e5a/sampling/`.

53. **Owner decisions of 2026-10-09, as the sampling step applied them.** The five defaults are those in items 33 and 41.
    1. **I5 (public scorer counts as gold code).** No sampled benchmark was dropped on I5. HERB and CompliBench are sampled and rest on this default; under the strict reading (sensitivity row) they would be X-code.
    2. **Families: the paper's task table first, then the repository's registry.** Every list in `family-lists.json` names its source. PeerGuard has no paper, so its list is the repository's registry.
    3. **Stand-in families are replaced.** The provisional coders' families do not carry over unless both coded the family drawn here (see `sample/to-code.json`).
    4. **J's DARG ruling stands.** It concerns R3, not eligibility. DARG is in the official sample (items 55 and 61 on its family).
    5. **TimelineQA is `arxiv:2306.01069`.** That id is in `eligible.txt` and was sampled.

54. **One family for pipeline-synthesized benchmarks.** SCALER makes 2,739 environments, and SSLogic 953 "task families", each with its own machine-written generator. One synthesis pipeline makes all of them, and one rule grades and validates them. Section 3 defines a family by one generator and one gold-and-validation rule, so the reading is open.
    - Neither paper has a table of them, and neither repository has a registry at the pin. SCALER's list sits inside a 56 MB data file; SSLogic's synthesized families are not in its repository.
    - The sampling step therefore records one family for each: the pipeline's output. Coders read the pipeline, and may look at example environments.
    - The other reading would list every environment and draw one. The owner may choose it; the draw would then be redone for these two only.

55. **Families removed at sampling (section 8: "removed first: families that fail I2–I4").** Each removal cites its evidence in `family-lists.json`.
    - HERB: content-based queries (I3, LLM Likert judge against a free-text answer). J's unit note had foreseen this.
    - LEGO Co-builder: T1 (I2, I3) and T2 (I3, coordinates written by MiniGPT-v2). Both screeners had named T3 as the unit.
    - Enigmata: the 6 tasks drawn from existing datasets (I2).
    - Hyperphantasia: Connect the Dots (I2, I3, DomainNet labels), as S1 had noted.
    - TSQueryBench: Explanation Generation (I3, human-graded), as S2 had noted.
    - EAPrivacy: Tiers 2 and 4 (I3, human ratings) and Tier 3 (I2, I3: 65 hand-written seeds, each with its answer written in).
    - **DARG: Social Reasoning (BBQ), I3.** The gold is the original BBQ answer, carried over; the added attributes are filtered to leave it unchanged (DARG `BBQ/README.md` line 44, `BBQ/polarity_increase.py` line 226). This follows J's rule 45(g) (DyReMe). **It changes the draw:** with BBQ removed DARG draws Spatial Reasoning (BBH Navigate); with BBQ kept it would draw Symbolic Reasoning (BBH Dyck Language). **For the owner's spot-check.**
    - **PeerGuard: all five tasks, I4.** See item 56.

56. **PeerGuard (`gh:bhavishya011/research-integrity-gym`) looks ineligible on inspection (I4).** Its harness shows the agent a step reward after every action (`inference.py` line 196, `baseline.py` line 171; `env/environment.py` line 311). The reward is computed from the hidden ground truth. It tells the agent whether a section it read holds a planted flaw and whether a flag it raised is correct; in task 2 it also says when an intermediate metric is within 20 % of the truth (`env/reward.py` lines 21-30, 96-118). That is information produced in response to the agent's actions, which fails I4, as in J's rule 45(b). Both screeners had read I4 from the README only.
    - Section 8 replaces a sampled benchmark only when J confirms from cited evidence. The sampling step is not J, so **the replacement is proposed, not made.**
    - **Proposed replacement:** the first unused reserve, SSLogic (`arxiv:2602.13218`). Its family list and pins are prepared in `sample.json` (`reserve_units_prepared`).
    - **If J does not confirm,** PeerGuard keeps all five registry tasks and draws `task5_fda_approval` (recorded in `sample.json`).
    - PRISMA counts: 15 sampled; 1 replacement pending J.

57. **What the sampling step read.**
    - **Read:** PROTOCOL.md; this file; `eligible.txt`; the three stage-2 sheets (rows of the 15 sampled ids and the first reserve: names, repository links, unit notes); the papers, repositories and dataset cards; the arXiv API (one id-list call for the 14 sampled arXiv ids, one for SSLogic).
    - **Seen before the lists were fixed:** this file's items 24 and 25 name the families the provisional coders drew for Hyperphantasia and TimelineQA. The lists here follow the paper's tables, and the draws follow from the lists.
    - **Not read before `sample.json` was committed:** any coding sheet, `adjudication.json`, RESULTS.md, or any file barred by section 7. The coders' family fields were read after that commit, only to write `to-code.json`.

58. **How the sample was drawn.**
    - **The sampling run.** `sample/sample.py` ran once, unchanged, on `sample/eligible.txt` (204 ids), at 2026-10-09T16:04:57Z, with CPython 3.12.13. Its standard output is saved unchanged as `sample/sample-run-stdout.json`.
    - **The family draws.** `sample.py` runs its shuffle every time it runs, so it was not run again to draw families. `sample/draw_families.py` does the draws instead. It recomputes the seed, checks it against the run's output, and applies section 8's formula, copied verbatim from `draw_family`, to the lists in `family-lists.json`. Then it writes `sample/sample.json`. It shuffles nothing.

59. **Pins.**
    - **Paper:** the latest arXiv version on 2026-10-09 (arXiv API, 16:05 UTC). Every cached stage-2 page matched that version.
    - **Code:** the default branch's HEAD (`gh api`, 16:05 UTC). No sampled repository has a tag or a release.
    - **TimelineQA's code pin** is `facebookresearch/TimelineQA`, which the paper links. The screening record's repository, `facebookresearch/personal-timeline` (archived), is recorded as a companion pin.
    - **SpatialEvo** also has a dataset pin: the Hugging Face revision of SpatialEvo-160K, the offline QA set that is the unit.

60. **The official sample differs from the provisional one in 6 of 15 ids.**
    - **Out:** `arxiv:2512.19683`, `gh:maziars/sibb`, `arxiv:2510.10390`, `arxiv:2606.03461`, `arxiv:2510.00507` (Graph2Eval) and `gh:asoncode/se3env`.
    - **In:** SCALER, SpatialEvo, NP-Engine, TSQueryBench, EAPrivacy and PeerGuard.
    - **The shuffle.** The seed is the same, but the sorted list changed: 204 ids instead of 205, with ten ids out and nine in (item 48). So the shuffle changed too. Nine of the provisional 15 were drawn again, each in the same position.
    - **TimelineQA** stays with its corrected id.
    - **The provisional codes for the six dropped ids** are not part of the official results.

## 2026-10-09: what carries over from the provisional coding

Items 61 and 62 are the sampling step's. They were written after commit 289b18f (the sample), when it read the `family` and `pins` fields of `coding-A.json` and `coding-B.json`, and nothing else in them. The list is `sample/to-code.json`, built by `sample/make_to_code.py`.

61. **Family names decide the draw.** The draw sorts the names, then picks a position fixed by the seed and the number of families. So two spellings of the same list can draw different families.
    - **BOULDER.** Coder A listed the paper's section 3.1 sub-headings and coder B the repository file names. Both drew "Shortest walking path". The paper's Table 1 names, which owner default 2 requires, draw "Distance".
    - **DARG.** Both coders drew GSM8K from four families. With BBQ removed (item 55), the draw is Spatial Reasoning (BBH Navigate). Owner default 4 (J's DARG ruling stands) applies to the provisional GSM8K codes; the official DARG family has not been coded.
    - **HERB.** Both coders listed five families, adding "unanswerable" and keeping content-based. The official list has three and draws customer-search, not people-search.
    - **TimelineQA.** The corrected id draws Atomic QA, as item 25 foresaw.
    - **The sensitivity row.** The provisional codes for these four can be reported as sensitivity rows, as E3 and E4 were. They are not part of the official headline.

62. **What carries over, and what is new.**
    - **4 units carry over.** Both coders coded the drawn family at the official pins: CompliBench (its single family), LEGO Co-builder T3, LLMThinkBench Median and Enigmata Crypto KKA. Their codes and J's adjudication of them stand. So do items 21 and 22: the coders made their own family lists, and there was no log audit.
    - **11 units need new coding.**
      - Six benchmarks were not in the provisional sample: SCALER, SpatialEvo, NP-Engine, TSQueryBench, EAPrivacy, and SSLogic or PeerGuard (item 56).
      - Four drew a different family: BOULDER, HERB, DARG and TimelineQA.
      - Hyperphantasia's family, Seven Segments, was coded by coder A only (item 24). It needs a coder B sheet. A's sheet can be kept, or both coders can recode it for uniformity; the orchestrator or the owner decides.
    - **Kappa (section 10) and J's adjudication** must be redone over the official 15 units. The provisional figures in `analysis/` cover a different set.

## 2026-10-09: final adjudication by J on the official sample (steps 7 to 9)

Items 63 onwards are J's (adjudicator-1, model `claude-opus-5-5`). This is a new session. It is not S1, S2, either coder, the sampling step, or the agent that wrote PROTOCOL.md. J read PROTOCOL.md, this file, `sample/sample.json` and `sample/to-code.json`, both coders' sheets (after both official-round commits, af21016 and b22dac6), and the sources the coders and the sampling step cite. J did not open any file that section 7 bars.

63. **Owner decisions of 2026-10-09, as J applied them in the final adjudication.** These are the owner's five defaults (items 33, 41 and 53 record how earlier steps applied them).
    1. **I5: a public scorer that implements the grader's rule counts as gold code.** Two of the 15 official units rest on it: HERB and CompliBench. The strict reading (they would be X-code) is reported as sensitivity row S-I5 in `analysis/headline-official.txt`.
    2. **Task families: the paper's task table comes before the repository registry.** Applied at sampling. J used the families in `sample/sample.json` unchanged.
    3. **Stand-in families are replaced by the official sample's families.** No provisional stand-in code enters the headline. The provisional codes of the four benchmarks whose family changed (BOULDER, HERB, DARG, TimelineQA) are reported only as sensitivity row S-FAM.
    4. **J's DARG ruling stands.** It concerns the provisional GSM8K family (R3 = none). The official DARG unit is BBH Navigate, so the ruling enters only row S-FAM, unchanged. The owner may spot-check it later.
    5. **TimelineQA's id is `arxiv:2306.01069`.** Both coders coded it under that id.

64. **PeerGuard is replaced by SSLogic, confirmed by J (section 8).**
    - **What J checked.** The sampling step's cited lines (item 56), fetched at the pin `c9c486f`:
      - `env/environment.py` line 311 builds the observation with the step reward, and line 595 puts it in the observation;
      - `inference.py` lines 191-196 and `baseline.py` lines 166-171 add "Step reward" to the agent's next message;
      - `env/reward.py` lines 90-122 compute that reward from the hidden ground truth: whether a read section holds a planted flaw, and whether a raised flag is a real flaw.
    - **The finding.** After each action the agent gets information computed from hidden state. A hidden process produces new information in response to its actions, so the benchmark fails I4 (section 3, "Static information"). This holds for all five tasks, because task 5 combines tasks 1 to 4 (`tasks/task5_fda_approval.py` lines 42-45).
    - **The replacement.** SSLogic (`arxiv:2602.13218`) is the first unused id in the reserve. J recomputed the shuffle from `eligible.txt` and the seed, and it matches `sample.json`. SSLogic's family and pins are those in `sample.json` (`reserve_units_prepared`).
    - **The contingency sheet is not used.** Coder A's PeerGuard sheet (`task5_fda_approval`) stays in `coding-A.json` but is not used.
    - **PRISMA counts.** 15 sampled, 1 replaced, 15 coded.

65. **The coders' departures in the official round** (restated from `coding-A.md` section O4 and the "Deviations" list in `coding-B.md` round 2; both asked for them to be logged here).
    - **Output and commits.** Both coders appended their items to `coding-A.json`/`.md` and `coding-B.json`/`.md` and committed separately (B in af21016, A in b22dac6). Section 10 asks for per-benchmark YAML outside the repository and one joint commit.
      - Copies are on D:: coder A's per-unit files in `D:/worldparts-data/survey-e5a/coding/A/official-2026-10-09/`, and coder B's JSON in `.../coding/B/`.
    - **Exposure through `to-code.json`.** Each coder read `sample/to-code.json`, which shows the other coder's provisional family names, but no codes.
    - **Own earlier sheets.** Each coder re-read its own provisional sheet to append to it.
    - **No log audit.** There is again no archive of tool-call logs (item 22), so independence rests on the coders' own statements.
    - **Contingency coding.** Coder A also coded PeerGuard as a contingency, and coder B did not (item 64 makes it unused).
    - **Example data.** Both coders looked at public static example data. Nothing was run.

66. **Kappa on the official 15, committed before any final adjudication.**
    - **Files.** `analysis/kappa_official.py` and `analysis/kappa-official.txt`. The provisional `analysis/kappa.py` and `kappa.txt` stay as the record of the provisional round, which covered a different set.
    - **Which sheet item each unit uses.**
      - The 4 carry-over units (`to-code.json`) use both coders' provisional items. Both coders coded the official family at the official pin, so these items are the coders' codes for the unit, made under item 21's conditions.
      - Hyperphantasia uses coder A's provisional Seven Segments item (the official family, at the official pin) and coder B's official-round item.
      - The other 10 units use both coders' official-round items.
    - **Supplementary row.** It covers those 10 units.
    - **What J read first.** Before the kappa commit, J had read the coders' notes, family-list concerns and paper-code conflicts, and had checked the PeerGuard evidence (item 64). Kappa is computed from the two sheets alone, so this cannot change it.

67. **Final adjudication: files and what J decided.**
    - **Files.**
      - `coding/adjudication/<id>.yaml`: one file per official unit, the location section 10 names.
      - `adjudication-official.json`: the same content in one file.
      - Both are built by `analysis/build_adjudication_official.py`.
      - The provisional `adjudication.json` stays as the record of the provisional round, which covered a different set.
    - **Two disagreements, both settled for coder B.**
      - SCALER R2 is "no": the reference solutions read the raw input string and the full statement, not the agent's view.
      - NP-Engine R1 is "yes": the average-ratio score divides by a hidden, randomised heuristic value. This changes H from 0 (coder A) to 1. It is a borderline reading and is flagged for the owner (sensitivity row J3).
    - **Carry-over units.** The four carry-over units had no disagreement in the provisional round, so their codes carry over unchanged.
    - **Fields J filled where the protocol is silent.**
      - R1's state, place and use are the union of the two coders' lists when they agree on R1 = yes. They are descriptive and do not enter the headline.
      - Domain, kind of generator, year and the flags for the sensitivity rows are J's descriptive fields.

68. **Audit of agreed codes.**
    - **Draw.** It used section 10's formula over the 15 official ids: Enigmata, TSQueryBench and EAPrivacy.
    - **Result.** No mismatch (`coding/adjudication/AUDIT.md`).
    - **Enigmata was drawn in the provisional audit too.** It is a carry-over unit with the same pin, and J checked it again.
    - **One note for the owner.** EAPrivacy's R4b is read against the paper's primary metric. A secondary metric credits any list that contains the gold object.

69. **Analysis on the official sample: files, the pool and the added rows.**
    - **Files.** `analysis/headline_official.py` and `analysis/headline-official.txt`. The provisional `analysis/headline.py` and `headline.txt` stay as the record of the provisional round.
    - **The secondary interval's pool** is 203: the 204 ids in `eligible.txt`, less PeerGuard, which was found ineligible after sampling. Taking the first 15 eligible ids in the shuffled order is a simple random sample of those 203.
    - **J added sensitivity rows J1 to J7** for questions the protocol did not foresee. Section 11's rows S1 to S4 are all reported unchanged.
      - J1 is the strict-I5 row that owner default 1 asks for.
      - J2 and J2b replace the official families by the provisional ones, where those differ.
      - J3 reverses J's one H-changing decision (NP-Engine).
      - J4 and J5 read each judgement call that a coder flagged in its notes toward H = 0 or H = 1.
      - J6 and J7 are the lowest and highest combinations.
    - **J5 and J7 depart from the codes both coders gave.** BOULDER and Hyperphantasia were coded R1 = no by both coders. Coder A (BOULDER) and coder B (Hyperphantasia) flagged the other reading in their notes.
    - **Wording.** Only J6, the lowest combination, moves the wording to "cannot say whether this design is common". J2, J2b, J5 and J7 move it to "most".

70. **Incidental notes moved to `coding/INCIDENTAL.md`.** This settles item 30.
    - **What moved.** The task-level observations in `coding-A.md` (sections 5 and O5) and `coding-B.md` (the two "Incidental observations" sections) are now in `coding/INCIDENTAL.md`, with the code locations the coders gave. Each source section now holds a one-line pointer.
    - **Also collected.** Task-level points from the coders' paper-code conflict notes for the official units are in the same file.
    - **The JSON sheets are not edited.** They are hashed records, so their `notes` and `paper_code_conflicts` fields still hold some of these observations. INCIDENTAL.md says so.
    - **Privacy.** The repository is private. Neither INCIDENTAL.md nor the JSON sheets may be published as they stand before maintainers are told (section 12). No maintainer has been told; that is the owner's decision.
    - **Results.** RESULTS.md uses none of these notes.

71. **RESULTS.md rewritten as final; one count added.**
    - **The rewrite.** RESULTS.md now reports the official sample. The provisional result (8 of 14) is superseded and is named only as a record.
    - **The added count.** Section 4.2 asks how many eligible benchmarks came only from web search. No earlier step had counted this. J added the count to `analysis/headline_official.py`, from `search/records.csv` and `screening/stage2-final.csv`.
      - Two eligible benchmarks came only from web search: ARC-GEN and EnvSimBench. Neither was sampled.
      - Stage-1 duplicates of an eligible benchmark are not in the stage-2 sheet, so they are not counted. A record of that kind could only add a source, which would make a benchmark not web-only. So the true count is at most 2.
    - **Other new text.** J wrote the explanation of weak recall in RESULTS.md section 4. It adds no new data.

## 2026-10-09: log audit (section 10)

Items 72 to 74 are the log auditor's (a separate session, model `claude-opus-5-5`; it is not a screener, a coder, J or the sampling step). Files: `analysis/audit_logs.py`, `analysis/audit_logs.txt` and `coding/LOG-HASHES.txt`. The transcripts are in `D:/worldparts-data/survey-e5a/logs/`, outside the repository.

72. **The log audit ran after the results, and on more sessions than section 10 names.** This settles the "no log audit" in items 22 and 65.
    - **Order.** Section 10 puts the audit with the coding step. It ran after J's final adjudication and RESULTS.md, because no transcript had been archived before.
    - **What was archived.** The full transcripts of ten sessions, identified by the role labels in each workflow run's journal: S1, S2, the three J sessions, the four coder sessions (two rounds), and the sampling step. Both journals are archived too; this run's journal is a snapshot taken while the audit ran. Section 10 asks only for the coders' logs.
    - **What was searched.** Every tool input (Read, Grep, Glob, Bash, PowerShell, and the targets and script bodies of Write and Edit), the tool outputs and the task prompts. Section 10 asks for a search of the other coder's folder and the section 7 files. The audit also checks screening decisions and adjudication outputs for the coders, S1's decisions for S2 before its own commits, and the sampling step's timing.
    - **How hits were judged.** The script finds and classes each hit; each hit was then checked by hand against the transcript. The verdicts are in the script's `REVIEW` table and in `audit_logs.txt`, which holds paths and times only.
    - **Owner decisions of 2026-10-09.** The five owner defaults (items 33, 41, 53 and 63) concern screening, sampling and coding. None of them bears on the log audit.

73. **Findings that earlier items did not record.**
    - **Coder B, provisional round, read S1's stage-2 rows.** Like coder A (item 21), coder B printed S1's stage-2 rows for the 15 provisional ids: S1's decision and its I1-I7 evidence. Coder B did not say so, and item 21 names coder A only. The rows hold eligibility notes, not rubric codes.
      - **What it can affect.** Both coders saw the same S1 notes for the provisional units. Four official units carry over from that round (CompliBench, LEGO Co-builder T3, LLMThinkBench Median, Enigmata Crypto KKA), and so does coder A's Hyperphantasia sheet. Shared notes may raise agreement on those units. They cannot change a code by themselves. The 10 units coded in the official round are not affected.
    - **Both provisional coders read DEVIATIONS.md items 1-20** at the start, and coder A searched the plan file `paper/PLAN-MID-NOVEMBER-2026-10-09.md` (in the plan worktree) for survey lines. These hold search, screening and schedule notes, no codes. Section 10 does not list them among the files a coder sees.
    - **S2 saw S1's stage-1 totals before its blind check.** Before commit 753a5c1, S2 printed S1's stage-1 commit message, which gives S1's totals (195 include, 163 unsure, 1,662 exclude). It saw no decision on any record. Between 753a5c1 and ad7056a it also printed the column names of S1's two sheets, with no rows. Item 37 records the rest of what S2 saw.
    - **J's screening session searched coding files for DARG.** To apply owner default 4, it searched RESULTS.md, DEVIATIONS.md, both screening sheets and the provisional `adjudication.json` for DARG. Item 44 says J opened no coding file. The protocol does not bar J from these files.
    - **What the audit did not find.** No session read a file that section 7 bars. No coder saw any content of the other coder's sheet or folder, in either round. Where a coder saw the other's file names, it was in a folder listing or `git status`. The sampling step read the coders' sheets only after its sample commit, and only their family and pin fields. J's final session read only what section 10 allows.

74. **Launch prompts and shared folders.**
    - **The first run's prompts.** The prompts that started S1, both provisional coders and the provisional J named the section 7 files and asked the session to read them. None did (items 6, 21 and 29). These prompts also stated objection 7 as something to prove: that such validators are common practice. PROTOCOL.md asks whether they are. So the provisional coders got a hint of the expected answer outside any file. The prompts of the second run (S2, J, the sampling step and both official coders) did not carry this framing.
    - **Shared folders.** All sessions share one scratchpad folder and one folder of saved tool outputs.
      - The scratchpad also holds copies of barred material (a copy of `DIRECTION-2026-10-07.md` and of the pilot's workflow file). One official-round coder listed the first lines of the scratchpad and saw such a file name. No session opened them.
      - Each session read only its own saved tool outputs. No coder used a scratchpad name that a session of the other coder used.

## 2026-10-09: fresh re-coding of the five first-round units, and adjudicator J2

Items 75 to 82 are J2's. J2 is a fresh Claude session (model `claude-opus-5-5`), the adjudicator for the re-coded units only. It is not J, not a coder in any round, not a screener, not the sampling step and not the log auditor. Items 75 and 76 restate what the re-coders report in `coding/recode-A2.md` and `coding/recode-B2.md`; coder B2 asked for its departure to be logged here.

75. **Five units were re-coded from scratch.**
    - **Which units.** The official results took five units' codes from the first coding round (items 62 and 66):
      - the four carry-over units: CompliBench, LEGO Co-builder T3, LLMThinkBench Median and Enigmata Crypto KKA;
      - Hyperphantasia Seven Segments, through coder A's first-round sheet.
    - **Why.** The log audit found two problems with the first round:
      - its launch prompts were not neutral: they stated objection 7 as something to prove (item 74);
      - first-round coder B read S1's screening notes without saying so (item 73).
    - **Who.** Two fresh coder sessions, model `claude-opus-5-5`:
      - A2 starts from the paper (coder A's role); commit d027d01;
      - B2 starts from the code (coder B's role); commit 869563a.
    - **How.** Both used the families and pins in `sample/sample.json`, PROTOCOL.md section 9 and Appendix B.
    - **Not opened, by their own statements:** any first-round or official-round coding sheet, the adjudication files, RESULTS.md, `analysis/`, the screening decision files, this file, `coding/INCIDENTAL.md` and `paper/`.
    - **Not in the protocol.** The protocol does not foresee a second coding of the same unit. This item records it. The 10 units coded in the official round keep their codes.

76. **The re-coders' departures.**
    - **Output.** Each coder wrote a JSON sheet and a Markdown note in `coding/`, and committed them separately. Section 10 asks for per-benchmark YAML outside the repository and one joint commit.
    - **Example data.** B2 looked at more public Enigmata data than "a few example tasks": dataset-viewer rows 650-1149 of Enigmata-Eval and four byte ranges of the training file, to see which ciphers were released. A2 viewed rows 850-999 and read nine byte ranges of the same training file. Nothing was run.
    - **What both saw.** Both read `sample/to-code.json`, which names the first-round coders' families but holds no codes. Both started on a worktree that already held RESULTS.md, with the first-round codes; both say they did not open it.
    - **CompliBench.** Its synthesis code is not in its repository, so both coded the generator and the validators from the paper and from fields in the released data.
    - **No log audit of A2, B2 or J2.** The log audit (items 72-74) covered ten earlier sessions. These three sessions rest on their own statements.

77. **Kappa on the five units, committed before adjudication.**
    - **Files.** `analysis/kappa_recode.py` and `analysis/kappa-recode.txt`, commit a9f492b. That commit came before any decision file. The script uses the functions of `kappa_official.py`.
    - **The five units** (coders A2 and B2):

      | Item | Agreement | Kappa |
      |---|---|---|
      | R1 | 4 of 5 | 0.62 |
      | R2 | 5 of 5 | 1.00 |
      | R3 | 5 of 5 | 1.00 |
      | R4 | 4 of 5 | 0.00 (chance agreement 0.80) |
      | H | 4 of 5 | 0.62 |
      | R4a | 5 of 5 | undefined (chance agreement 1) |
      | R4b | 4 of 5 | 0.00 |

    - **The disagreements.** Enigmata R1 (A2 no, B2 yes), which changes H, and CompliBench R4 and R4b (A2 no, B2 yes).
    - **Supplementary, all 15 official units** (the five re-coded pairs in place of the first-round pairs; the other 10 keep their official-round pairs): R1 13 of 15, kappa 0.71; R2 14 of 15, 0.89; R3 15 of 15, 1.00; R4 14 of 15, 0.76; H 13 of 15, 0.71. The superseded figures were R1 0.84, R4 1.00 and H 0.84 (item 66).
    - **Each sheet before adjudication.** A2 gives H = 1 for 2 of 5 and B2 for 3 of 5. Over all 15 units, coder A's sheet gives 9 and coder B's 11.

78. **What J2 read, and when.**
    - **Before deciding.** J2 read:
      - PROTOCOL.md and this file (items 1-74);
      - RESULTS.md and `analysis/headline-official.txt`, and the first 60 lines of `analysis/kappa-official.txt`;
      - `sample/sample.json` and `sample/to-code.json`;
      - the analysis scripts;
      - both re-coding sheets and the sources they cite.

      RESULTS.md and `headline-official.txt` show the superseded codes of all five units. Section 10 lets the adjudicator see only the protocol, the two sheets and the cited sources. J2 needed RESULTS.md to update it, but it read it before adjudicating. So J2 knew the superseded codes when it decided.
    - **Only after the decisions were written.** The keys of `adjudication-official.json`, the header of J's YAML file for Enigmata, and `coding/adjudication/AUDIT.md`. These show the superseded codes and J's audit of Enigmata.
    - **Not opened.** `coding-A.json`, `coding-B.json`, `coding-A.md`, `coding-B.md`, `coding/INCIDENTAL.md`, or any file that section 7 bars. Two scripts read the two JSON sheets: `kappa_recode.py`, for the supplementary block, and `headline_final.py`, for row S4. They print only the 10 official-round units' agreement and counts.
    - **Sources.** All read without signing in:
      - the cited files at the pinned commits, from raw GitHub;
      - the two papers' arXiv HTML at the pinned versions;
      - Enigmata-Eval rows 850-999, through the Hugging Face dataset-viewer API. Both coders cite these rows.

      While finding the cited sections of the Enigmata paper, J2 also saw section 3.4 (Enigmata-Eval), which no coder cites. The decision does not rest on it.
    - **How the decisions compare with the superseded codes.** One matches them: Enigmata R1 = yes. One departs from them: CompliBench R4, from no to yes.

79. **J2's decisions** (`adjudication-final.json`, `analysis/build_adjudication_final.py`). J2 settled only the three items where A2 and B2 disagree, from the evidence they cite.
    - **Enigmata R1 = yes (follows B2).**
      - **The facts both coders agree on.** The generator and the task README define Crypto KKA over nine ciphers. The repository-wide generation script and the released evaluation set (150 items) produce Caesar only. For Caesar the gold is a fixed function of the view. For Playfair it is not: the gold keeps J and has no filler X, but decryption with the shown key returns I and the inserted X letters.
      - **What decides it: which tasks make up the coded family.** J2 applied the protocol's definitions:
        - the family was drawn from the paper's task table (owner default 2), and that table's Crypto KKA row lists the encryption method as a parameter;
        - section 3 makes variants that differ only in parameters one family;
        - section 9 counts a procedure if the code implements it or the paper describes it specifically. The generator at the pin implements the Playfair gold, and the README documents it.
      - **So R1 = yes**, and with R3 = none (agreed), H = 1.
      - **This is borderline.** Every task the authors released or evaluated is Caesar. Row J8 gives the headline under A2's reading, and Enigmata is added to rows J4 and J6.
    - **CompliBench R4b = yes, and so R4 = yes (follows B2).**
      - On violation turns, the violation-detection metric (VDA) accepts any guideline once the flag is true (`metrics.py` L200-L205; README line 126). The code's conversation-level headline field uses the same rule.
      - Distinct full answers are therefore accepted. Section 9 excludes only tolerances, normalisation and different forms of one answer.
      - **Why this differs from EAPrivacy.** VDA is one of CompliBench's three headline metrics. J read EAPrivacy's R4b against its primary metric, because there only a secondary metric accepts several answers (AUDIT.md). So the two rulings are consistent.
      - R4 does not enter H.
    - **Owner decisions of 2026-10-09.**
      - Default 2 (families from the paper's task table) is part of the Enigmata reasoning.
      - Default 1 (the I5 scorer reading) still decides CompliBench's eligibility (row J1).
      - Defaults 3 to 5 do not bear on these five units.

80. **Files, and how the analysis was rebuilt.**
    - **New files.**
      - `adjudication-final.json`, built by `analysis/build_adjudication_final.py` (commit 6d0b733). It holds all 15 units. The 10 units coded in the official round are copied unchanged from `adjudication-official.json`, including J's two decisions. The file also lists, for each re-coded unit, what changed.
      - `analysis/headline_final.py`, a copy of `headline_official.py` with the new inputs; the lines that differ are marked. Its output is `analysis/headline-final.txt`.
    - **Changed files.** The five re-coded units' `coding/adjudication/<id>.yaml` files are rewritten, with J2 as adjudicator. The other ten are unchanged.
    - **Kept as the record of the superseded codes:** `adjudication-official.json`, `analysis/headline-official.txt`, `analysis/kappa-official.txt` and the scripts that made them.
    - **Sensitivity rows.**
      - S4 takes A2's and B2's items for the five units.
      - J4 and J6 add Enigmata, which both re-coders flagged.
      - J5 keeps Hyperphantasia's "drawn first" reading for comparison. It was flagged in the earlier rounds, but not by A2 or B2.
      - J2 and J2b still use first-round codes for the families that changed at sampling, so they are now the only rows that rest on the first round.
      - New row J8: Enigmata R1 as A2 coded it.
      - A comparison row gives the superseded codes.

81. **The audit of agreed codes, Enigmata re-checked.** The seeded draw (item 68) includes Enigmata, and its agreed codes now come from A2 and B2 (R2, R3 and R4).
    - J2 checked their cited evidence in the same way as J and found no mismatch. The addendum is at the end of `coding/adjudication/AUDIT.md`.
    - TSQueryBench and EAPrivacy were not re-coded, so J's audit of them stands.

82. **What changed in the results.**
    - **Headline: unchanged.** 11 of 15 (73 %), exact 95 % interval 45 % to 92 %, wording "common". No unit's H changed.
    - **Rubric codes.** One unit changed: CompliBench R4 went from no to yes, through R4b. The descriptive R1 fields of CompliBench and LEGO Co-builder changed too.
    - **The basis of one code.** Enigmata's R1 = yes is now an adjudicated disagreement, not an agreed code. Row J8 gives 10 of 15, still "common".
    - **Agreement before adjudication fell.** Kappa on H went from 0.84 to 0.71, and coder A's sheet from 10 to 9 of 15.
    - **Lower sensitivity rows.** J4 went from 8 to 7 of 15. J6, the lowest combination, went from 6 to 5 of 13 and still reads "cannot say".
    - **The first round's place in the results.** No primary code now comes from it. It enters only rows J2 and J2b. The "8 of 10" orientation figure in RESULTS.md section 17 is no longer needed.

83. **Two departures reported by coder B2, logged by the main session (2026-10-09). The first is also recorded under item 76.** B2 could commit only its own sheets, so it reported these in its return message instead:
    - To find which ciphers Enigmata released, B2 read rows 650–1149 of the public Enigmata-Eval set and four byte ranges of the public training file. That is more than "a few example tasks". Nothing was run.
    - CompliBench's generation code is not in its public repository, so B2 coded that unit's generator and validators from the paper and the released data fields.

    Neither changes a code beyond what J2 already adjudicated (Enigmata R1 is flagged as borderline; row J8 gives 10 of 15 under the Caesar-only reading).
