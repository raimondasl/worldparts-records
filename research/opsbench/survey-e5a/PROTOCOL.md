# E5(a) design survey of generated benchmarks: protocol

**Status.** Written on 2026-10-09 and committed before any search for this survey was run. The commit time fixes it.

**This file is never edited after its commit.** Its SHA-256 is the sampling seed (§8), so any edit would change the sample. Changes go into `DEVIATIONS.md` in this folder, each dated and with a reason. Results report every deviation.

**Why this survey exists.**
- **The thesis** (`paper/STUDY-PLAN-2026-10-07.md` §1): a benchmark task is valid only if its graded answer is identifiable from the information available to the agent; validity procedures that use privileged simulator state can certify tasks that violate this requirement.
- **The objection it answers** (`paper/OBJECTIONS.md` §4, item 7): "you built a validator that reads the answer key, and showed it reads the answer key". To answer it we must show whether such designs are common practice, or peculiar to us.
- **What kind of study it is.** A design survey. It reads papers, documentation and code. It does not test whether any task is actually unanswerable.

**Owner decisions it follows.**
- Two independent Claude coders plus a named adjudicator; no Codex.
- A sample of at most 15 benchmarks (the plan said "about 10").
- The 17-entry scoping sweep of 2026-10-08 (`paper/SECOND-DOMAIN-SCOPING-2026-10-08.md`, `paper/second-domain-wf-2026-10-08.json`) is this survey's development pilot.

---

## 1. The question and the headline, fixed in advance

**The question.** Among public generated benchmarks for large language models and agents built on them, how often does the gold answer, or a step that admits or validates tasks, use state the agent does not get, with no check that the answer is identifiable from what the agent does get?

**The headline statistic.**

> k of n consume privileged state (R1 = yes) and have no identifiability check on the agent's view (R3 = "privileged view" or "none").

- It is computed on the adjudicated codes (§10).
- It comes with an exact 95 % interval (Clopper–Pearson).
- Fixed wording rules turn the interval into words (§11).
- Per-item tables come with it (§11).

**What the headline does not claim.**
- R1 = yes is not a defect. Many sound benchmarks compute the gold from state the agent never sees, for example a puzzle whose stored solution was drawn first.
- The risk the thesis names is the combination: privileged state in the gold or the validator, and nothing that checks identifiability on the agent's view.
- The headline counts benchmarks with that design. It does not count invalid tasks.

**What we expect, and why it is not an estimate.** Most pilot entries looked like the headline's design. But the pilot was chosen to find such cases (§7). We will report whatever value the survey gives, including a low one.

## 2. Limitations known before we start

1. **Search coverage.**
   - The search is keyword-based, in English, and centred on arXiv.
   - Benchmarks that describe themselves in other words are missed.
   - GitHub-only projects are covered only partly.
   - There is no citation chasing (snowballing).
   - Google Scholar is not used (§4), and general web search cannot be re-run exactly.
   - The known-item recall check (§7) gives a rough measure of what the search misses.
2. **Our own pilot shaped the rubric.**
   - The rubric, its definitions and its examples came out of the D1 incident in our own benchmark and the 17-entry pilot.
   - The pilot looked for privileged validators on purpose.
   - The examples in §9 are drawn from pilot benchmarks. Any of them that are sampled will be coded by coders who have seen our pilot reading in this file.
   - We report every result with and without those benchmarks (§11).
3. **Single-domain bias.**
   - The concepts (privileged simulator state, the agent's view) come from one domain: simulated pump and treatment-plant operations.
   - They fit simulator-based benchmarks most naturally. For code and text benchmarks we translate them ourselves: hidden tests, hidden reasoning trees.
   - The pilot's candidates leaned toward operations, root-cause analysis, causal reasoning and scientific discovery.
4. **The coders are not fully independent.**
   - Both coders, the screeners and the adjudicator are Claude agents, so their errors may be correlated.
   - Kappa (§10) may overstate how reliable the codes are.
   - The different starting points (paper first or code first) reduce this but do not remove it.
5. **Small n.** At most 15 benchmarks, so intervals are wide. Kappa is unstable at this size.
6. **Design, not prevalence of invalid tasks.** A benchmark coded R1 = yes with no agent-view check may still have only valid tasks.
7. **Code at a pin.** The code we read may differ from the code that built the released data.
8. **Scope.** Interactive environments are excluded (§5). The thesis covers tasks with a fixed information bundle, so the survey says nothing about interactive benchmarks.
9. **Public information only.** Gated data are not opened. Such benchmarks are coded from their papers, documentation and code.

## 3. Terms

- **Agent's view (the bundle).** Everything the evaluated model is given for one task, in the form it is given:
  - the prompt and instructions;
  - attached files and data;
  - documents the task points to;
  - the repository or database it may read or run;
  - the outputs of read-only tools over that fixed material.

  "In the form it is given" matters. A value shown rounded, noisy, truncated or summarised is in the agent's view only in that form.
- **Privileged state.** Anything the generator, a validator or the grader uses that is not in the agent's view. Examples:
  - hidden parameters and latent variables;
  - exact values behind rounded or noisy displays;
  - the solution or answer the generator drew before writing the task;
  - hidden tests and reference solutions;
  - generator rules, priors and thresholds that the task's documentation does not state.
- **Gold.** The graded answer, or the grader's rule for accepting answers.
- **Validator.** Any step that decides whether a generated task is kept, repaired or labelled:
  - admission and quality filters;
  - solvability, difficulty and uniqueness checks;
  - human review.
- **Static information.** The agent's information is fixed when the task is generated. The agent may read, query, run or edit that material. No hidden process produces new information in response to its actions: no user simulator, no game opponent, no physical simulator answering experiments.
- **Task family.** The tasks that share one generator and one gold-and-validation rule. Variants that differ only in parameters or difficulty are one family.

## 4. Search

**Date window.** The first public version of the benchmark falls between **2023-01-01 and 2026-09-30**, inclusive. For a paper, that is its first arXiv version or its first publication date. For a project without a paper, it is the repository's creation date.

**When.** All queries run once, starting on or after 2026-10-09. They run on the same day where possible, and each run's date and time (UTC) are logged.

**Neutral vocabulary.** The queries name no benchmark. They avoid words tied to the rubric's outcome: hidden, privileged, unique, uniqueness, identifiable, identifiability, leak, valid. That keeps the search from favouring benchmarks that discuss our question.

### 4.1 Sources

| # | Source | Role | Access |
|---|---|---|---|
| 1 | arXiv API (`export.arxiv.org/api/query`) | primary | public, no login |
| 2 | Semantic Scholar Graph API, bulk search (`api.semanticscholar.org/graph/v1/paper/search/bulk`) | secondary: venue papers not on arXiv | public, no key |
| 3 | GitHub repository search (`gh api -X GET search/repositories`) | tertiary: projects without a paper | read-only |
| 4 | General web search (the agent's web search tool) | supplementary | public |

**Not used.**
- **Google Scholar.** It blocks automated access, and we do not get past bot checks.
- **Papers with Code.** To our knowledge it was retired in 2025. The search runner tries `paperswithcode.com` once. If it serves no search, that is logged as "unreachable" and nothing replaces it.

**If a source fails** after 10 retries with backoff, it is logged as unreachable with the error, and the search goes on without it. No source and no query is added after any result has been seen.

### 4.2 Query strings (arXiv syntax, as sent before URL encoding)

**The model block, M:**
```
(abs:LLM OR abs:LLMs OR abs:"language model" OR abs:"language models" OR abs:"language agents" OR abs:VLM OR abs:VLMs)
```

**The filter block, F, added to every arXiv query with AND:**
```
(cat:cs.CL OR cat:cs.AI OR cat:cs.LG OR cat:cs.SE OR cat:cs.MA OR cat:cs.CV) AND submittedDate:[202301010000 TO 202609302359]
```
Records are also filtered afterwards on the `<published>` field (the first version's date), whatever the API returns.

| Id | Query (each is `... AND M AND F`) |
|---|---|
| Q1 | `(abs:"procedurally generated" OR abs:"procedural generation" OR abs:"programmatically generated") AND (abs:benchmark OR abs:benchmarks)` |
| Q2 | `(abs:"automatically generated" OR abs:"synthetically generated" OR abs:"synthetic benchmark") AND (abs:benchmark OR abs:benchmarks) AND (abs:"ground truth" OR abs:"ground-truth" OR abs:verifiable OR abs:"automatically verified" OR abs:"automatic verification")` |
| Q3 | `(abs:simulator OR abs:simulators OR abs:"simulation engine") AND (abs:benchmark OR abs:benchmarks) AND (abs:"ground truth" OR abs:"ground-truth")` |
| Q4 | `(abs:"controllable difficulty" OR abs:"adjustable difficulty" OR abs:"tunable difficulty" OR abs:"scalable difficulty") AND (abs:generated OR abs:generator OR abs:generators)` |
| Q5 | `(abs:"dynamic evaluation" OR abs:"dynamic benchmark" OR abs:"dynamically generated" OR abs:"contamination-free" OR abs:"contamination-resistant") AND (abs:generated OR abs:generator OR abs:generates)` |
| Q6 | `(abs:"verifiable rewards" OR abs:"verifiable reward" OR abs:RLVR) AND (abs:"procedurally generated" OR abs:"procedural generation" OR abs:generators OR abs:"synthetic tasks" OR abs:"synthetic environments")` |

**Paging.** `max_results=500`, with `start` raised until fewer than 500 records come back, and 3 seconds between calls. Every record returned is kept. There is no cap.

**Semantic Scholar.** The same six queries, translated to the bulk-search syntax: `+` for AND, `|` for OR, quotes for phrases, parentheses for grouping. The `abs:` prefixes are dropped, because bulk search matches title and abstract. The category block is dropped. Filters:
- `publicationDateOrYear=2023-01-01:2026-09-30`
- `fieldsOfStudy=Computer Science`
- `fields=title,abstract,year,publicationDate,externalIds,venue,url`

Each query is paged with `token` until it is exhausted, and every record is kept.

The model block, SM:
```
(LLM | LLMs | "language model" | "language models" | "language agents" | VLM | VLMs)
```

| Id | Query (each is `... + SM`) |
|---|---|
| SS1 | `("procedurally generated" \| "procedural generation" \| "programmatically generated") + (benchmark \| benchmarks)` |
| SS2 | `("automatically generated" \| "synthetically generated" \| "synthetic benchmark") + (benchmark \| benchmarks) + ("ground truth" \| "ground-truth" \| verifiable \| "automatically verified" \| "automatic verification")` |
| SS3 | `(simulator \| simulators \| "simulation engine") + (benchmark \| benchmarks) + ("ground truth" \| "ground-truth")` |
| SS4 | `("controllable difficulty" \| "adjustable difficulty" \| "tunable difficulty" \| "scalable difficulty") + (generated \| generator \| generators)` |
| SS5 | `("dynamic evaluation" \| "dynamic benchmark" \| "dynamically generated" \| "contamination-free" \| "contamination-resistant") + (generated \| generator \| generates)` |
| SS6 | `("verifiable rewards" \| "verifiable reward" \| RLVR) + ("procedurally generated" \| "procedural generation" \| generators \| "synthetic tasks" \| "synthetic environments")` |

The `\|` in this table is the plain `|` character, escaped only for Markdown.

**GitHub.** Repository search, default "best match" order, the first 100 results of each query (one page of 100):

| Id | Query |
|---|---|
| G1 | `"procedurally generated" benchmark LLM in:name,description,readme created:2023-01-01..2026-09-30` |
| G2 | `"synthetic benchmark" LLM in:name,description,readme created:2023-01-01..2026-09-30` |
| G3 | `simulator benchmark LLM "ground truth" in:name,description,readme created:2023-01-01..2026-09-30` |
| G4 | `"task generator" LLM in:name,description,readme created:2023-01-01..2026-09-30` |
| G5 | `"verifiable rewards" "procedurally generated" in:name,description,readme created:2023-01-01..2026-09-30` |

**Web search.** Each query runs once, and every result returned is recorded:
- W1: `procedurally generated benchmark large language models`
- W2: `synthetic task generator benchmark LLM agents automatic ground truth`
- W3: `simulator-generated benchmark for LLM agents`

Web results cannot be re-run exactly. Results report how many eligible benchmarks came only from web search.

### 4.3 How hits are recorded

- **Raw responses** (Atom XML, JSON) go to `D:/worldparts-data/survey-e5a/raw/<source>-<query id>-<UTC date>.<ext>`. Their SHA-256 values are listed in `search/RAW-HASHES.txt` in this folder.
- **`search/LOG.md`** has one line per call: the source, the query id, the exact string or URL, the UTC time, the HTTP status, and the number of records.
- **`search/records.csv`** has one row per record, with these columns: `record_id`, `source`, `query_ids` (every query that returned it), `title`, `first_author`, `first_version_date`, `arxiv_id`, `doi`, `url`, `repo_url`, `dedup_group`. Abstracts stay in the raw files; the screening sheet shows them.
- **Deduplication across records** is by arXiv id without version, then by DOI, then by normalised title (lower case, letters and digits only).
- **Benchmark ids** (one per benchmark, used for sorting and sampling):
  - `arxiv:<id>`: the earliest paper in the window that introduces the benchmark, without version;
  - else `doi:<doi in lower case>`;
  - else `gh:<owner>/<repo in lower case>`;
  - else `url:<URL in lower case, without scheme>`.

  Several records may map to one benchmark. A later version with a new paper and a changed generator is a separate benchmark. A paper that introduces several named benchmarks gives ids with a suffix, `#<name>`.

## 5. Eligibility

**Inclusion criteria.** All must hold.

| Id | Criterion |
|---|---|
| I1 Benchmark for language models | The record introduces, or is the main release of, a benchmark, dataset, task suite or task generator. Its tasks have an automatically graded outcome. They are for evaluating large language models, vision-language models, or agents built on them, or for training them with verifiable rewards |
| I2 Generated | Task instances are produced by a program from drawn or enumerated parameters, not written or curated one by one by people. The program may be a template engine, a procedural generator, a simulator, a solver, or a scripted pipeline that calls a language model. Programs that transform real material count (for example, bugs injected into real repositories). Collections of mined or human-written items do not. For mixed benchmarks: include if generated tasks are most of the evaluation set or form a separately reported split; the generated split is then the unit |
| I3 Automated gold | The gold is computed by the program: from generator state, by a solver, or by a checker or test. People or annotators did not write it. Human review that only keeps or drops generated tasks is allowed. A language model's written answer counts only when a generated structure fixes it (for example, a hidden reasoning tree); a free-form answer written by a model does not |
| I4 Static information | As defined in §3 |
| I5 Public code | A public repository or archive, readable without signing in, holds at least one of: the generator, the gold computation, or the validation code |
| I6 English | The paper or the README is in English |
| I7 Date | First public version inside the window (§4) |

**Exclusion reasons.** One reason is recorded per excluded record: the first that applies, checked in this order.

| Code | Reason |
|---|---|
| X-date | outside the window (I7) |
| X-type | not a benchmark release: a survey, position paper, method paper that only uses a benchmark, or an abstract with no artefact (I1) |
| X-model | not for language models or agents built on them (I1) |
| X-gen | tasks not generated (I2) |
| X-gold | gold not automated (I3) |
| X-interactive | interactive environment (I4) |
| X-code | no public generator, gold or validation code (I5) |
| X-lang | no English paper or README (I6) |
| X-access | paper and documentation not readable without signing in or paying |
| X-dup | duplicate or version of another record; merged under that benchmark's id |
| X-withdrawn | withdrawn or retracted |

## 6. Screening

**Roles.** Screeners S1 and S2 are separate Claude agent sessions. They are not the coders and not the adjudicator. Each gets this file and the records, and nothing from the pilot (§7).

**Stage 1: title and abstract** (for GitHub-only records: the description and the first 100 lines of the README).
- **S1** screens every record: include, exclude (with a code from §5), or unsure. Unsure goes on to stage 2.
- **Rule: when in doubt, include.** Stage 1 excludes only clear cases.
- **S2 checks a sample**, blind to S1's decisions. The sample is a seeded random 10 % of records (rounded up), at least 100 (all of them if there are fewer than 100), drawn with `random.Random(f"{sha}:stage1-check").sample(sorted(record_ids), k)`.
- Agreement (include or unsure, against exclude) is reported as percent agreement and Cohen's kappa.
- Any checked record that S2 includes and S1 excluded goes on to stage 2.

**Stage 2: paper and code.**
- **Who.** S1 and S2 each assess every stage-2 record independently.
- **How.** Each criterion I1–I7 is checked in the §5 order. Each decision cites evidence: a URL with a section, a file:line, or a README heading.
- **Disagreements** are decided by the adjudicator J (§10), from the cited evidence only.
- **Agreement** is reported as percent agreement and kappa on eligible against excluded.

**Output.**
- `screening/stage1.csv`, `screening/stage1-check.csv`, `screening/stage2-S1.csv`, `screening/stage2-S2.csv`, `screening/stage2-final.csv`.
- `sample/eligible.txt`: one benchmark id per line, committed before the sampling script runs.

**PRISMA-style counts.**
- records per source and query;
- unique records after deduplication;
- excluded at stage 1;
- records assessed at stage 2;
- benchmarks assessed;
- benchmarks excluded, per reason;
- benchmarks eligible;
- benchmarks sampled;
- benchmarks replaced;
- benchmarks coded.

## 7. The pilot and other prior knowledge

**What we already know.**
- **The pilot:** 17 entries covering 26 named benchmarks (Appendix A).
- **Earlier work:** the study plan and the literature check name benchmarks with generation-time uniqueness or agent-view admission checks (Appendix A, list 2).
- Both lists came from our own reading, not from a search.

**How pilot benchmarks are treated.**
- **Eligible like any other hit.** A pilot benchmark enters the sampling frame only if this search retrieves it and it passes screening.
- **Not added by hand.** Benchmarks the search does not retrieve are not added, because that would tilt the frame toward the cases we chose.
- **Coded afresh.** If sampled, a pilot benchmark is coded from scratch, like any other. The pilot's readings do not bind anyone.

**Known-item recall check.** After screening, S1 and S2 apply the eligibility criteria to every benchmark in Appendix A, retrieved or not. Results report the share of the eligible known items that the search retrieved, separately for list 1 (chosen for privileged designs) and list 2 (chosen for agent-view checks). Both lists are hand-picked, so this is a rough guide to coverage, not an estimate.

**What the screeners, coders and adjudicator may not read:**
- the pilot files: `paper/SECOND-DOMAIN-SCOPING-2026-10-08.md` and `paper/second-domain-wf-2026-10-08.json`;
- `paper/OBJECTIONS.md`, `paper/objections-*`, `paper/LITERATURE-CHECK.md`, `paper/lit-check-raw.json`, `paper/DIRECTION-2026-10-07.md` and `paper/direction-wf-2026-10-07.json`;
- `opsbench/survey-2026-09-30/`;
- the pilot's probe scripts and the CLadder work folders on D:.

Their tool-call logs are archived and searched for these names (§10).

## 8. Sampling

**The rule.**
- **If 15 or fewer benchmarks are eligible,** all are coded.
- **Otherwise,** a seeded random sample of 15 is coded.
- **If fewer than 5 are eligible,** results are reported as a case series, with no interval-based wording.

**The seed.**
- The SHA-256 of this file's bytes as committed, taken from `git show <protocol commit>:opsbench/survey-e5a/PROTOCOL.md`, as a lower-case hex string `sha`.
- The repository stores files byte for byte (`.gitattributes`: `* -text`), so this equals the SHA-256 of the file on disk.
- The eligible set is unknown when this file is committed, so the seed cannot be chosen to steer the sample.

**The procedure.** CPython 3.12, run with `uv run --no-project --python 3.12`; the script prints its Python version. The full script is in Appendix C. In short:
1. Read the eligible ids from `sample/eligible.txt`.
2. Sort them with Python's plain string sort, `sorted()`.
3. Shuffle with `random.Random(int(sha, 16)).shuffle(ids)`.
4. The first 15 are the sample (all of them, if 15 or fewer). The rest, in shuffled order, are the reserve.

**Task families.**
- **Coding unit:** one task family per benchmark.
- **One family:** that family is coded.
- **Several families:**
  - **The list.** The person running the sampling step lists the families from the paper's task table or the repository's task registry, at the pinned commit. This is not a coder.
  - **Removed first:** families that fail I2–I4.
  - **The draw:** `random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))`.
  - **Recorded:** the list and the draw go into `sample/sample.json` before coding starts.
  - **If a coder thinks the list is wrong,** they code the drawn family anyway and say so in their notes.

**Pins.** Recorded in `sample/sample.json` before coding:
- the paper: the latest arXiv version, or the published version, on the sampling date;
- the code: the default branch's HEAD commit on the sampling date. If a release tag matches the paper, that tag is used instead.

**Replacement.** A sampled benchmark may turn out to be ineligible during coding. If J confirms this from cited evidence:
- it is logged in `DEVIATIONS.md`;
- it is replaced by the first unused id in the reserve.

The sample is never redrawn for any other reason. Eligibility changes after sampling are logged as deviations.

## 9. Rubric

**How each item is answered.**
- **Every answer needs evidence:** a URL plus a file:line at the pinned commit (a GitHub permalink with the commit hash and a line anchor), or a paper section (arXiv URL with version, plus a section, or a page if there are no sections), or a documentation heading.
- **"Unclear" is for missing or contradictory evidence,** after the minimum reading set (§10). The coder lists what was read.
- **Evidence comes from primary sources only:** the benchmark's own paper, documentation, code, dataset card and project page. Third-party papers and audits are not cited as evidence.
- **Paper and code disagree.** A procedure counts if the code implements it or the paper describes it specifically. Conflicts between them are noted.
- **Several checks.** A check counts if it covers the coded family.

**About the examples below.**
- They come from the pilot: one development reading by one agent, not adjudicated codes.
- They illustrate the definitions. If one of these benchmarks is sampled, it is coded afresh.
- Quoted file and line references are from the pilot's pins.

### R1. The gold or a validator uses state the agent does not get (yes / no / unclear)

**Yes** when the gold, or a validator's decision, reads at least one value that the agent is not shown in the form the procedure uses. Such values include:
- a hidden latent;
- an exact value behind a rounded or noisy display;
- a hidden test or reference solution;
- an undisclosed rule, prior or threshold.

**The exception.** Such a value does not count when the task's construction itself makes it a fixed function of what the agent is shown, and the coder can state that function (for example, "the answer is the sum of the shown numbers"). A uniqueness or identifiability check is not such a function; that check belongs to R3. A gold read from a solution the generator drew first is R1 = yes, even if a later check confirms the solution is unique.

**Also recorded:**
- **Which state:** one or more of: drawn latent answer, hidden parameters, degraded values (rounded, noisy, truncated), hidden tests or reference solution, undisclosed rules or priors, other.
- **Where:** gold, validator, or both.
- **How it is used:** it defines the gold, it decides admission, or it is compared with the agent's view to find gaps.

**Examples:**
- **Yes, CLadder.** The gold is computed from the generator's exact causal-model probabilities. The prompt shows them rounded to whole percent, and some answers turn on a cut of 0.005, which lies inside the rounding error (`causalbenchmark/queries/interventional.py` lines 125–136 and `graphs/base.py` lines 553–571, commit 3d2d116).
- **No, Corr2Cause.** A hypothesis is labelled valid only if it holds in every graph of the Markov equivalence class. That class is fixed by the full list of correlation and independence statements the prompt gives (paper, arXiv 2306.05836, dataset construction). The hidden graph is read, but only to produce something the agent's view determines.

### R2. A reference solver or oracle runs from the agent's view only (yes / no / not applicable / unclear)

**What counts as a reference solver or oracle.** A program or person that answers the task as part of building, validating or calibrating the benchmark. It does the reasoning the task asks of the agent, from whatever inputs, or it demonstrates that the task can be solved. Examples:
- solvers, SAT or SMT searches, enumeration;
- reference implementations and oracle agents;
- an inference engine that answers the query from a model;
- a gold solution run against the tests;
- people who solve tasks in a validation step.

**What does not count.**
- **The models under evaluation.**
- **Reading the answer off the generator's state,** or simulating forward from hidden causes. That is not solving.
- **A model or solver whose answers are not used to confirm or derive the gold.** It counts only if its answers are so used: for example, keep a task only if the solver's answer matches the gold, or define the gold as the solver's answer. Filters that only drop tasks models solve too easily do not count.

**The codes:**
- **Yes:** at least one such procedure takes only the agent's view as input.
- **No:** such procedures exist, and every one takes inputs beyond the agent's view. Undisclosed generator rules or hypothesis spaces count as inputs beyond the view.
- **Not applicable:** no such procedure exists.

**Examples:**
- **Yes, ZebraLogic.** A SAT solver runs on exactly the clues the model is given.
- **No, CLadder.** The answer comes from causal inference on the exact hidden parameters.
- **Not applicable, Reasoning Gym `number_sequence`.** The gold is the hidden rule applied to the next position, and no procedure solves the task.

### R3. An identifiability or uniqueness check, and on which view (agent view / privileged view / none / unclear)

**What counts as a check.** A procedure that tests whether the graded answer, or the set of accepted answers, is determined by the information it considers. It is applied to every retained task of the family, or it is a specific argument covering all of them. It may be done by a program or by people. Examples:
- solution counting, SAT or SMT uniqueness;
- enumerating alternative hypotheses;
- equivalence-class reasoning;
- statistical distinguishability tests;
- human screens for underspecified tasks.

**What does not count.**
- **Generic claims,** such as "the tasks are well defined".
- **Filters that keep a task when a model's answer matches the gold.** Those belong to R2.

**The codes:**
- **Agent view:** the check's inputs are the agent's view as delivered (rounded, noisy, truncated as the agent gets it), *and* its candidate answers or hypotheses are all those the task's instructions allow, or a documented superset. A check on a sample of tasks (an audit) also counts as agent view, and is noted as "audit". This is conservative: it lowers k.
- **Privileged view:** a check exists, but it reads values the agent does not get (exact parameters, noise-free data, the drawn latent), or it limits the candidates by generator rules the agent is not told (for example, only rules from the generator's own grammar).
- **None:** no check is found.

If several checks exist, the code is "agent view" when any qualifying agent-view check covers the family.

**Also recorded:** what the check is, whether a program or people run it, its inputs, and its candidate set.

**Examples:**
- **Agent view, ZebraLogic.** Clues are removed only while a SAT solver, run on the remaining clues, still finds exactly one solution.
- **Privileged view, CLadder.** The paper claims identifiability by construction, but it is judged on the causal graph and the exact parameters, not on the rounded numbers the model sees.
- **None, Reasoning Gym `number_sequence`.** Admission (`is_interesting`) reads the hidden rule, and nothing tests whether another rule fits the visible terms.

### R4. The agent may answer "cannot be determined", or several answers are accepted (yes / no / unclear)

**Yes** if either sub-item holds:
- **R4a.** The answer format offers an option such as "cannot be determined", "not enough information", "ambiguous" or "unknown", and the grader can score it as correct for at least some tasks of the family.
- **R4b.** The grader accepts more than one distinct answer for at least some tasks. Examples: a checker that accepts any answer meeting the task's constraints; a test suite that any passing solution satisfies; a stored list of several accepted answers.

**What does not count for R4b.** A numeric tolerance around one value, string normalisation, or accepting different forms of the same answer (0.5 and 1/2).

R4a and R4b are each recorded as yes, no or unclear.

**Examples:**
- **Yes (R4b), Reasoning Gym kakurasu.** The scorer checks the row and column sums, so any grid that satisfies them passes.
- **No, Reasoning Gym `number_sequence`.** Exact match to the generator's next term, and no "cannot be determined" option.

## 10. Coding procedure

### Roles

| Role | Who | Sees |
|---|---|---|
| Coder A | A Claude agent session started only for this role | This file, `sample/sample.json`, the primary sources |
| Coder B | A separate Claude agent session started only for this role | The same |
| Adjudicator J (the named adjudicator) | A third Claude agent session, Opus model, started only for adjudication. It is neither coder, neither screener, and not the agent that wrote this file. Its model id is recorded in every adjudication file | This file, both coders' sheets after both are committed, and the sources they cite |
| Owner | The project's researcher | Anything; may spot-check |

**Different starting points:**
- **Coder A starts from the paper and the documentation:**
  - the method, dataset-construction, evaluation and appendix sections;
  - the README;
  - the dataset card.

  A then uses the code to settle what the paper leaves open, and to cite file:line for claims.
- **Coder B starts from the code:**
  - the generator;
  - the gold computation;
  - the validation and filtering code;
  - the prompt template that defines the agent's view.

  B then uses the paper for steps the code cannot show, such as manual validation.

**The minimum reading set, before any "unclear":**
- the paper's sections on generation, validation and evaluation, and the related appendices;
- the README;
- the code files that build the prompt, compute the gold and filter tasks. To find them, coders search the repository for words such as answer, label, gold, valid, filter, unique, solve, check.

**Static reading only.** Coders do not run generators, solvers or models. They may look at a few example tasks online, for example in a dataset viewer or a raw file, to see what the agent gets.

### Independence

- **Separate folders until both are done.** Each coder writes only to its own folder outside the repository: `D:/worldparts-data/survey-e5a/coding/A/` or `.../coding/B/`.
- **No exchange.** Neither coder is told the other's folder, and the script that launches them passes neither coder's output to the other.
- **One commit for both.** When both are done, both sheets are copied into `coding/A/` and `coding/B/` here and committed in one commit, with SHA-256 values.
- **Log audit.** Each coder's tool-call log is archived (`D:/worldparts-data/survey-e5a/logs/`, hashes in `coding/LOG-HASHES.txt`) and searched for the other coder's folder and for the files listed in §7. Any hit is reported.

### Coding sheets

Each coder writes one YAML file per benchmark: `<benchmark id with ":" and "/" replaced by "_">.yaml`, using the template in Appendix B.

### Agreement before adjudication

- **Committed before adjudication starts:** `analysis/kappa.py` and its output.
- **For each item (R1, R2, R3, R4) and for the headline indicator H:**
  - Cohen's kappa, unweighted, over all coded benchmarks;
  - percent agreement;
  - the confusion table.
- **Categories:** as coded, with "unclear" and "not applicable" as categories of their own.
- **H** = 1 when R1 = yes and R3 is "privileged view" or "none", else 0.
- **Kappa is reported as undefined** when chance agreement is 1.
- **Caution.** With skewed categories kappa can be low despite high raw agreement, so both are reported.

### Adjudication by J

- **Only disagreements.** J settles only items where the coders disagree.
- **Only from cited evidence.** J opens what each coder cited, and may read the surrounding text: up to 50 lines either side of a cited line, or the whole cited section. J does not search for new evidence.
- **The decision:**
  - J picks the value the cited evidence best supports.
  - If the evidence supports neither value, or is missing, the item becomes "unclear".
  - J writes one reason per decision.
- **Output:** `coding/adjudication/<id>.yaml`.

### Audit of agreed codes

The audit guards against discrepant-analysis bias.
- **Which benchmarks:** 3 of the coded benchmarks, drawn with `random.Random(f"{sha}:agreement-audit").sample(sorted(coded_ids), 3)`.
- **What J checks:** that the cited evidence exists and supports each agreed code.
- **J changes nothing.** Mismatches are reported in the results and listed for the owner.

### The owner's spot-check

- The owner may check any item at any time after adjudication.
- Every change the owner makes is logged in `coding/owner/CHANGES.md` with a reason. Results report how many there were.
- Codes changed by the owner are final.

### Archive

Everything goes into the repository with SHA-256 values:
- the search logs and records;
- the screening sheets;
- `eligible.txt` and `sample.json`;
- both coding sheets;
- the kappa output;
- the adjudication files;
- the audit;
- the owner's changes;
- the analysis scripts.

The large raw files stay on D:.

## 11. Analysis

**Headline.**
- **k** is the number of coded benchmarks whose final codes have R1 = yes and R3 = "privileged view" or "none". **n** is the number of coded benchmarks.
- "Unclear" on R1 or R3 does not count toward k, but the benchmark stays in n. This is conservative.
- The interval is the exact 95 % binomial interval (Clopper–Pearson).
- When n is less than the number eligible, results also give the exact hypergeometric interval for the count in the eligible pool, as a secondary figure. When everything eligible is coded, the binomial interval is read as the precision for the wider population of such benchmarks.

**Wording rules,** applied to the Clopper–Pearson lower bound L and upper bound U:

| Interval | Wording | At n = 15 this needs |
|---|---|---|
| L ≥ 0.50 | "most generated benchmarks in our frame have this design" | k ≥ 12 |
| 0.20 ≤ L < 0.50 | "common: at least about one in five" | k from 7 to 11 |
| L < 0.20 and U ≥ 0.20 | "we found k of n; the survey cannot say whether this design is common" | k from 0 to 6 |
| U < 0.20 | "uncommon" | not reachable at n = 15 (k = 0 gives U = 0.22) |

**Per-item tables.**
- one row per benchmark: id, name, family, R1 with its state, R2, R3 with its check, R4 (R4a, R4b), H, and evidence links;
- counts for each item;
- the R1 × R3 cross-table;
- descriptive breakdowns: domain, kind of generator (template, procedural program, physical simulator, language-model pipeline), and year.

There are no hypothesis tests.

**Sensitivity analyses, fixed now:**
1. "Unclear" on R1 or R3 counted as meeting the headline (an upper count).
2. Excluding the benchmarks used as examples in §9 (CLadder, Corr2Cause, ZebraLogic, Reasoning Gym); separately, excluding every Appendix A benchmark.
3. Audit-only agent-view checks counted as not agent view.
4. The headline from each coder's sheet before adjudication.

**Also reported:**
- the PRISMA-style counts (§6);
- the known-item recall (§7);
- screening and coding agreement;
- the adjudication log;
- the agreement audit;
- the owner's changes;
- every deviation.

## 12. Working rules

- **Language.** Plain, clear language, no LaTeX, Markdown.
- **No watchers.** No `tail -f` or `tail -F`, and no watchers that outlive a command.
- **CPU.** No heavy computation: CPU is scarce on this PC. Scripts only parse text and count.
- **Reading.** Read online where possible: the arXiv and Semantic Scholar APIs, `gh api`, raw GitHub files, and web fetch.
- **Clones.** If a clone cannot be avoided, it is shallow, under 50 MB, and goes into `D:/worldparts-data/external/survey/<name>`. Its source, commit, licence and size are logged in `D:/worldparts-data/external/SOURCES.md`.
- **Public information only.** Sign in nowhere, post nothing, send no messages. Gated data are not opened.
- **Quotes.** Third-party text is quoted in fewer than 15 words. Evidence is cited, not copied.
- **Disclosure.**
  - The survey makes design-level statements from public papers and code.
  - If anyone notices a task-level defect along the way, it goes in a private note (`coding/INCIDENTAL.md`). It is not used in the results.
  - It is not made public before the maintainers are told, under the plan's disclosure rule.
- **Commits.** Commits end with the project's co-author line. Nothing is pushed.

## 13. Files and order of work

**Files in this folder:**
- `PROTOCOL.md`
- `DEVIATIONS.md`
- `search/`
- `screening/`
- `sample/`
- `coding/A/`, `coding/B/`, `coding/adjudication/`, `coding/owner/`
- `analysis/`
- `RESULTS.md`

**Order of work.** Each step is committed before the next starts. Dates may slip; the order may not.

| Step | What | Planned |
|---|---|---|
| 1 | This protocol | 2026-10-09 |
| 2 | Search run, logs, records | Oct 9–10 |
| 3 | Stage 1 (S1, S2 check) | Oct 10–11 |
| 4 | Stage 2 (S1 and S2), J on disagreements, known-item check, `eligible.txt` | Oct 11–13 |
| 5 | Sampling, family lists and draws, pins: `sample.json` | Oct 13 |
| 6 | Coding by A and B (independent), one joint commit | Oct 13–17 |
| 7 | Kappa before adjudication | Oct 17 |
| 8 | Adjudication, agreement audit | Oct 17–18 |
| 9 | Analysis, `RESULTS.md`; the owner's spot-check whenever the owner wishes | Oct 18–20 |

---

## Appendix A. Known items (not added to the frame; used for the recall check)

**List 1: the 26 benchmarks in the pilot's 17 entries.** Eligibility is not judged here; the screeners judge it.
- CLadder
- LLM-SRBench
- Reasoning Gym
- DiscoveryBench (synthetic split)
- SWE-bench, with SWE-bench Verified as part of it
- SWE-Gym
- SWE-rebench
- SWE-smith
- R2E-Gym
- The fault-propagation-aware RCA benchmark (Fang et al., FSE 2026, arXiv 2510.04711)
- RCAEval
- AIOpsLab
- ITBench
- SREGym
- ComPhy
- MuSR
- StatQA
- TimeSeriesExam
- ZebraLogic
- Corr2Cause
- SynLogic
- Enigmata
- VHD-Play (arXiv 2609.27321)
- Argo-Bench (arXiv 2610.02122)
- BattLeDIM
- Tennessee Eastman Process (Rieth 2017 data)

**List 2: benchmarks named in our study plan or literature check for generation-time uniqueness or agent-view admission checks.**
- TRACE (arXiv 2609.10315)
- AutoGym (arXiv 2609.22592)
- Agentic Commerce World (arXiv 2608.02441)
- TelemetrySuffBench (arXiv 2608.07899)
- CausalDS
- NewtonBench (named in the direction document)

ZebraLogic is in both lists.

## Appendix B. Coding sheet template (one YAML file per benchmark per coder)

```yaml
benchmark_id: "arxiv:XXXX.XXXXX"
coder: "A"                      # or "B"
model_id: ""                    # the coder's model id
family: ""                      # as given in sample/sample.json
pins:
  paper: ""                     # e.g. https://arxiv.org/abs/XXXX.XXXXXvN
  code: ""                      # e.g. https://github.com/<owner>/<repo>/tree/<commit>
agent_view: ""                  # one or two sentences: what the agent gets, and in what form
R1: ""                          # yes | no | unclear
R1_state: []                    # drawn_latent_answer | hidden_parameters | degraded_values |
                                # hidden_tests_or_reference | undisclosed_rules_or_priors | other
R1_where: ""                    # gold | validator | both
R1_use: ""                      # defines_gold | decides_admission | compared_with_agent_view
R1_function_if_no: ""           # for R1 = no: the function of the agent's view that fixes the value
R1_evidence: []                 # "<permalink or paper URL + section> : what it shows"
R2: ""                          # yes | no | not_applicable | unclear
R2_procedure: ""                # what solver or oracle, and its inputs
R2_evidence: []
R3: ""                          # agent_view | privileged_view | none | unclear
R3_check: ""                    # what check; program or people; inputs; candidate set; audit or every task
R3_evidence: []
R4: ""                          # yes | no | unclear
R4a_undetermined_option: ""     # yes | no | unclear
R4b_multiple_accepted: ""       # yes | no | unclear
R4_evidence: []
paper_code_conflicts: ""
read_for_unclear: ""            # for each "unclear": what was read
family_list_concern: ""         # if the family list in sample.json looks wrong
effort:
  tool_calls: 0
  files_read: 0
notes: ""
```

## Appendix C. Sampling script (to be saved as `sample/sample.py`; run once)

```python
import hashlib, json, random, subprocess, sys

PROTOCOL_COMMIT = "<the commit that added PROTOCOL.md>"
PATH = "opsbench/survey-e5a/PROTOCOL.md"

blob = subprocess.run(["git", "show", f"{PROTOCOL_COMMIT}:{PATH}"],
                      capture_output=True, check=True).stdout
sha = hashlib.sha256(blob).hexdigest()

with open("opsbench/survey-e5a/sample/eligible.txt", encoding="utf-8") as f:
    eligible = [line.strip() for line in f if line.strip()]
assert len(eligible) == len(set(eligible)), "duplicate ids"

ids = sorted(eligible)                  # plain Python string order
random.Random(int(sha, 16)).shuffle(ids)
sample, reserve = ids[:15], ids[15:]    # 15 or fewer eligible: all are sampled

def draw_family(benchmark_id, families):
    """One task family for a benchmark that has several (lists fixed before the draw)."""
    return random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))

print(json.dumps({"python": sys.version, "protocol_commit": PROTOCOL_COMMIT,
                  "sha256": sha, "n_eligible": len(eligible),
                  "sample": sample, "reserve": reserve}, indent=2))
```
