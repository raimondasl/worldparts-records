# PRISMA-style counts (PROTOCOL.md section 6)

Status on 2026-10-09: **screening is final.** S1 screened every record, S2 checked a blind sample at stage 1 and assessed every stage-2 group, and J (adjudicator-1) settled every disagreement (DEVIATIONS.md, items 41 to 52).

Machine-readable counts:
- `prisma-counts-final.json`, built by `make_stage2_final.py`, is the final set.
- `prisma-counts.json`, built by S1's `make_stage2.py`, is S1's provisional set. It is kept unchanged as the record of S1's own screening.

Sampling (step 5) has not run on the final list yet.

## Search (step 2)

Records per source and query (`search/records.csv`; exact query strings and times in `search/LOG.md`):

| Source | Query | Records |
|---|---|---|
| arXiv | Q1 | 88 |
| arXiv | Q2 | 103 |
| arXiv | Q3 | 72 |
| arXiv | Q4 | 39 |
| arXiv | Q5 | 320 |
| arXiv | Q6 | 627 |
| Semantic Scholar | SS1 | 97 |
| Semantic Scholar | SS2 | 68 |
| Semantic Scholar | SS3 | 21 |
| Semantic Scholar | SS4 | 41 |
| Semantic Scholar | SS5 | 503 |
| Semantic Scholar | SS6 | 46 |
| GitHub | G1 | 100 |
| GitHub | G2 | 100 |
| GitHub | G3 | 100 |
| GitHub | G4 | 100 |
| GitHub | G5 | 84 |
| Web | W1 | 10 |
| Web | W2 | 9 |
| Web | W3 | 9 |
| **Total** | | **2,473** |

By source: arXiv 1,219; Semantic Scholar 761; GitHub 465; web 28.

## Deduplication

- Unique records (deduplication groups, as built): **2,020**.
- By the protocol's rule: **2,013**. Seven Semantic Scholar records named their arXiv paper only through the arXiv DOI and kept their own groups (DEVIATIONS.md, item 4). Five of the seven were excluded at stage 1 together with their twins; D1939 and D2004 were merged at stage 2.

## Stage 1 (title and abstract)

- S1 screened all 2,020 groups. Every one of the 2,473 records carries its group's decision in `stage1.csv`.
- S1 sent **358** groups to stage 2: 195 include, 163 unsure.

**S2's blind check** (`stage1-check.csv`): 248 records, a seeded 10 % sample drawn with the protocol's formula.

Agreement, counting include or unsure against exclude:

| | S2 include or unsure | S2 exclude |
|---|---|---|
| **S1 include or unsure** | 46 | 0 |
| **S1 exclude** | 7 | 195 |

- 241 of 248 agree: **97.2 %**, Cohen's kappa **0.91**.
- In all 7 disagreements, S2 included a record that S1 had excluded. Under section 6 they went on to stage 2: D0596, D0999, D1115, D1149, D1439, D1665 and D1694.

**Excluded at stage 1:** **1,655** groups. That is S1's 1,662 exclusions less the 7 that the check sent on.

| Code | Groups |
|---|---|
| X-type | 1,410 |
| X-gen | 83 |
| X-interactive | 81 |
| X-gold | 48 |
| X-model | 21 |
| X-dup | 10 |
| X-withdrawn | 1 |
| X-date | 1 |

## Stage 2 (paper and code)

**Assessed:** **365** groups, holding **519** records:
- the 358 groups S1 passed;
- the 7 groups from the check.

**Agreement before adjudication** (eligible against excluded). It covers the 358 groups that both screeners assessed. S1 did not assess the 7 check groups at stage 2.

| | S2 eligible | S2 excluded |
|---|---|---|
| **S1 eligible** | 189 | 16 |
| **S1 excluded** | 25 | 128 |

- 317 of 358 agree: **88.5 %**, Cohen's kappa **0.76**.
- Merged duplicates count as excluded here. Two of the 41 disagreements are only about duplicate handling: D0901 and D2004.
- In 27 more groups both screeners excluded the benchmark, but with different codes.

**J's rulings** (`stage2-final.csv`; the reasons are in the column `J_reason`):

| Kind | Groups | Result |
|---|---|---|
| Eligible against excluded | 41 | J's ruling matches S1 in 24 and S2 in 17. 15 of the 41 end eligible, 26 excluded |
| Both excluded, different codes | 27 | J records the first code that applies, in section 5 order |
| Both eligible, different ids | 7 | The arXiv id of the introducing paper (section 4.3). TimelineQA is `arxiv:2306.01069` (owner default 5) |
| Check additions | 7 | Both screeners exclude: S1 at stage 1, S2 at stage 2. S2's stage-2 code is kept |

**Group decisions:** 204 eligible, 161 excluded:

| Code | Groups |
|---|---|
| X-code | 64 |
| X-gold | 38 |
| X-gen | 24 |
| X-interactive | 14 |
| X-type | 11 |
| X-dup | 6 |
| X-model | 4 |

**Benchmarks assessed: 360.**
- Five X-dup groups are duplicates or versions of another stage-2 benchmark and merge into it: D0752, D0862, D0901, D1622 and D2004.
- OutboundEval (D1939) counts once, under X-dup. Its twin was excluded at stage 1.

**Benchmarks excluded, per reason** (one reason each: the first that applies, in section 5 order):

| Code | Benchmarks |
|---|---|
| X-code | 64 |
| X-gold | 38 |
| X-gen | 24 |
| X-interactive | 14 |
| X-type | 11 |
| X-model | 4 |
| X-dup | 1 (OutboundEval) |
| **Total** | **156** |

**Benchmarks eligible: 204.** They are listed in `sample/eligible.txt`.

The list differs from S1's provisional list of 205 (`sample/eligible-provisional-S1.txt`).

Ten ids are out:
- **Now excluded:** FineCops-Ref (`arxiv:2409.14750`), FTRL, DyReMe, Graph2Eval, EnterpriseBench, FireFly, GST-Bench, VBVR-Pro and FindingDory.
- **Id corrected:** TimelineQA, from `arxiv:2306.01061` to `arxiv:2306.01069`.

Nine ids are in:
- TimelineQA under its corrected id;
- TRAVELER;
- LogicPuzzleRL;
- SSMR-Bench;
- Spatial-CAPTCHA-Bench;
- ReasonOrderQA;
- the arithmetic procedural-execution benchmark;
- SYNCR;
- DynCode-Bench.

**Eligible benchmarks whose I5 rests on a reading:**
- **Owner default 1** (a public scorer counts as gold code). Eleven benchmarks. The strict reading would make them X-code, and the analysis reports it as a sensitivity row:
  - `arxiv:2311.15930` WorldSense
  - `arxiv:2504.01805` SpaceR
  - `arxiv:2506.11128` PyETR problems
  - `arxiv:2506.23139` HERB
  - `arxiv:2507.07313` procedurally generated simple reasoning tasks
  - `arxiv:2512.19683` OSI-Bench
  - `arxiv:2601.05073` GeoGoal
  - `arxiv:2604.12312` CompliBench
  - `arxiv:2605.10141` FormalRewardBench
  - `arxiv:2605.31584` LongTraceRL
  - `gh:cad-kernel/fllumaone-100k`
- **Unverified.** Four benchmarks whose only code link is an Anonymous GitHub repository. That site serves scripts a bot check, which was not bypassed. The owner can open the links in a browser:
  - `arxiv:2509.04059` SSMR-Bench
  - `arxiv:2509.25465` BloomAPR
  - `arxiv:2510.03863` Spatial-CAPTCHA-Bench
  - `arxiv:2605.00817` arithmetic procedural execution

## Sampling (step 5)

- **Final:** not run yet. `sample/eligible.txt` is committed first, as section 6 requires.
- **Benchmarks sampled, replaced and coded:** none yet on the final list.
- **The provisional run** on S1's list (`sample/sample-provisional-S1.json`, DEVIATIONS.md items 18 to 28) stays as it is.
  - Two of its 15 ids are not in the final list: `arxiv:2306.01061` (TimelineQA's wrong id) and `arxiv:2510.00507` (Graph2Eval, X-gold).
  - Its first reserve id, `arxiv:2510.27287` (EnterpriseBench), is now X-gold too.

## Known-item recall check (section 7)

Details are in `known-items-final.csv`. S1 and S2 judged the items independently, and J settled four differences:
- R2E-Gym: X-gen.
- ITBench: X-gen.
- SREGym: X-interactive.
- Reasoning Gym: not retrieved.

ZebraLogic is on both lists, as Appendix A says, so list 2 has seven items.

| List | Items | Eligible | Eligible and retrieved | Recall |
|---|---|---|---|---|
| 1 (pilot benchmarks) | 26 | 12 | 2 (SynLogic, Enigmata) | 2/12 |
| 2 (agent-view checks) | 7 | 3 (TelemetrySuffBench, CausalDS, ZebraLogic) | 0 | 0/3 |

What the search did and did not retrieve:
- It missed most eligible known items: CLadder, LLM-SRBench, Reasoning Gym, the DiscoveryBench synthetic split, SWE-smith, MuSR, StatQA, TimeSeriesExam, ZebraLogic, Corr2Cause, TelemetrySuffBench and CausalDS.
- For Reasoning Gym it retrieved only a third-party wrapper (D1340, X-type) and the Multilingual Reasoning Gym, which is its own eligible benchmark (`arxiv:2603.10793`).
- TRACE was retrieved but is X-code.

Per section 7, none of these is added to the frame. Both lists are hand-picked, so this is a rough guide to coverage, not an estimate.
