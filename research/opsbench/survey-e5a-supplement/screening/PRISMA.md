# E5(a) supplementary search: PRISMA-style counts

**What this is.** The flow of records and benchmarks through this round's search and screening (ADDENDUM.md section 6). Written by J3, the screening adjudicator, on 2026-10-09. The machine-readable version is `prisma-counts.json`. Both are produced by `j3_build_stage2_final.py`, which also writes `stage2-final.csv`, `overlap-benchmarks.csv`, `known-items-supp.csv`, `agreement.json` and `../sample/eligible-new.txt`.

**This round is a declared supplement.** It was designed after the main results were known, and it is reported separately from the main survey (ADDENDUM section 1).

## 1. Identification

Every query and list ran once on 2026-10-09 (`search/LOG.md`).

| Source | Records |
|---|---|
| arXiv API (QA1-QA8) | 3,247 |
| Semantic Scholar bulk search (QS1-QS8) | 1,631 |
| GitHub repository search (QG1-QG8) | 766 |
| Web search (QW1-QW4) | 38 |
| Curated lists (L1-L5) | 1,553 |
| **Total** | **7,235** |

**Records per query and list:**

| Query or list | Records | Query or list | Records |
|---|---|---|---|
| QA1 | 119 | QS1 | 150 |
| QA2 | 210 | QS2 | 349 |
| QA3 | 202 | QS3 | 249 |
| QA4 | 1,973 | QS4 | 171 |
| QA5 | 312 | QS5 | 400 |
| QA6 | 142 | QS6 | 165 |
| QA7 | 371 | QS7 | 85 |
| QA8 | 106 | QS8 | 128 |
| QG1 to QG8 | 100 each | QW1, QW2, QW3, QW4 | 10, 9, 10, 9 |

**The five lists.** All were reachable. None was renamed or missing.

| List | Repository | Commit | Entries taken |
|---|---|---|---|
| L1 | MLGroupJLU/LLM-eval-survey | `b6cb329` | 234 |
| L2 | onejune2018/Awesome-LLM-Eval | `5b43a7e` | 531 |
| L3 | zhangxjohn/LLM-Agent-Benchmark-List | `66b7dde` | 85 |
| L4 | TsinghuaC3I/Awesome-RL-for-LRMs | `3c4bb69` | 567 |
| L5 | lyy1994/awesome-data-contamination | `57a4a70` | 136 |

## 2. Deduplication and record-level overlap

- **After deduplication:** 5,999 groups.
- **Removed as record-level overlap** with the main frame (ADDENDUM 4.1): 399 groups.
  - By source: arXiv and Semantic Scholar 150, arXiv alone 60, GitHub 100, list 49, Semantic Scholar alone 26, and 14 in other combinations.
  - By arm: queries 336, lists 49, lists and queries 11, lists and web 2, queries and web 1.
- **Left for stage 1:** 5,600 groups.

## 3. Stage 1: title and abstract

- **S1s screened all 5,600 groups:** 125 include, 338 unsure, 5,137 exclude.
- **S2s's blind check:** 560 groups (a seeded 10 %).
  - Agreement, include or unsure against exclude: **97.1 %**, Cohen's kappa **0.83**.
  - The table: both pass 43, both exclude 501, S2s pass and S1s exclude 16, S1s pass and S2s exclude 0.
- **Sent on to stage 2 from the check:** 16 groups that S2s passed and S1s had excluded.
- **Excluded at stage 1:** 5,121 groups.

| Reason | Groups |
|---|---|
| X-date | 156 |
| X-type | 4,055 |
| X-model | 266 |
| X-gen | 391 |
| X-gold | 129 |
| X-interactive | 107 |
| X-lang | 2 |
| X-access | 2 |
| X-dup | 13 |

## 4. Stage 2: paper and code

- **Groups assessed:** 479.
  - 463 by both screeners.
  - 16 by S2s only. These are the check groups above; S1s did not assess them at stage 2 (DEVIATIONS.md, J3 item 1).
- **Agreement before adjudication,** over the 463 groups both assessed, eligible against excluded: **85.1 %**, Cohen's kappa **0.69**.
  - Both eligible 156, both excluded 238.
  - S1s eligible and S2s excluded 41; S1s excluded and S2s eligible 28.
  - Where both excluded, they gave the same code for 157 of 238 groups.
  - Where both found the benchmark eligible, they gave the same id for 153 of 156, after writing `gh:` ids in lower case.
- **What J3 decided** (`j3-adjudication.csv`, reasons in `stage2-final.csv`):
  - **69 eligibility disagreements.** Of the 41 that S1s alone found eligible, 34 are eligible and 7 excluded. Of the 28 that S2s alone found eligible, 10 are eligible and 18 excluded.
  - **16 groups that only S2s assessed.** 1 eligible, 15 excluded.
  - **81 exclusion-code disagreements.** 69 take the first code in main section 5's order (rule (j)). 12 are decided one by one.
  - **4 benchmark-id disagreements.**
- **Final decisions on the 479 groups:** 201 eligible, 278 excluded.

## 5. Benchmarks

- **Benchmarks assessed:** 473. The 6 groups excluded as X-dup are folded into the benchmark they duplicate.
- **Benchmarks excluded:** 272.

| Reason | Benchmarks |
|---|---|
| X-date | 5 |
| X-type | 39 |
| X-model | 7 |
| X-gen | 44 |
| X-gold | 78 |
| X-interactive | 16 |
| X-code | 83 |

- **Benchmarks eligible:** 201.

## 6. Benchmark-level overlap with the main frame

Nine eligible benchmarks are already in the main frame (ADDENDUM 4.2; `overlap-benchmarks.csv`). They are out of this round.

| Benchmark | This round's group | How it matched | Main survey |
|---|---|---|---|
| DyVal, arxiv:2309.17167 | E4014 | arXiv id | eligible |
| Drowzee, arxiv:2405.00648 | E1060 | J3: a version under rule (f) | eligible |
| CHASE, arxiv:2502.14678 | E5984 | arXiv id | eligible |
| SynLogic, arxiv:2505.19641 | E3683 | arXiv id | eligible |
| Enigmata, arxiv:2505.19914 | E3372 | arXiv id | eligible |
| OMEGA, arxiv:2506.18880 | E3878 | arXiv id | eligible |
| Unpuzzles, arxiv:2507.07313 | E3505 | arXiv id | eligible |
| Loong, arxiv:2509.03059 | E3376 | arXiv id | eligible |
| Reasoning Gym, arxiv:2505.24760 | E3732 | arXiv id | in the main stage 2 sheet only as a screener's id, not eligible |

- **Split by the main decision:** 8 eligible in the main survey, 1 not.
- **Disagreement with the main survey:** 1, Reasoning Gym. It is counted and not settled (ADDENDUM 4.2).
  - It is in the main frame only because one main screener gave its id to another record.
  - The main known-item file says the main search did not retrieve it.
  - Under the frame rule it is still out of this round.

## 7. New eligible benchmarks

- **New eligible:** **192** (`../sample/eligible-new.txt`).
- **By how they were found:**

| Arm | Benchmarks |
|---|---|
| Only queries | 165 |
| Only lists | 22 |
| Only web search | 1 |
| More than one arm | 4 (lists and queries 3, queries and web 1) |

- **Flags for the sensitivity rows** (ADDENDUM section 11):
  - 24 pass I5 only through a public scorer (owner default O1).
  - 6 rest I5 on an unverified Anonymous GitHub link (rule (c)).
- **Sampled, replaced, coded:** not yet. This is step 5 onwards.

## 8. Known-item recall

- The items and their eligibility come from the main `known-items-final.csv`: 12 eligible items on list 1 and 3 on list 2. ZebraLogic is on both lists.
- A known item counts as retrieved when one of this round's records is its introducing paper or its main repository, before any overlap is removed (ADDENDUM section 7).
- Details are in `known-items-supp.csv`.

| | Main search alone | This round alone | This round by arm (queries / lists / web) | **Both searches combined** |
|---|---|---|---|---|
| List 1 (12 eligible items) | 2 | 7 | 6 / 4 / 0 | **7 of 12** |
| List 2 (3 eligible items) | 0 | 1 | 1 / 0 / 0 | **1 of 3** |

- **Retrieved by this round:**
  - List 1: Reasoning Gym, DiscoveryBench, SWE-smith, MuSR, TimeSeriesExam, SynLogic, Enigmata.
  - List 2: CausalDS.
- **Not retrieved by either search:**
  - List 1: CLadder, LLM-SRBench, StatQA, ZebraLogic, Corr2Cause.
  - List 2: TelemetrySuffBench, ZebraLogic.
- **Known items in this round's new eligible pool:** DiscoveryBench, SWE-smith, MuSR, TimeSeriesExam and CausalDS. Reasoning Gym, SynLogic and Enigmata are overlap.
- **Caveat.** This round was designed knowing which items the main search missed (ADDENDUM section 1). Combined recall says how much the two searches find together for items we already knew. It is not a blind estimate of coverage.
