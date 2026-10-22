# E5(a) supplementary search: declared addendum

**Status.** Written on 2026-10-09 and committed before any search for this round was run. The commit time fixes it.

**What this is.** A declared addendum to the E5(a) design survey ("the main survey", protocol `opsbench/survey-e5a/PROTOCOL.md`, "the main protocol"). The owner approved it on 2026-10-09. It is run and reported separately from the main survey.

**This file is never edited after its commit.** Its SHA-256 is this round's seed (section 9), so any edit would change the draws. Changes go into `DEVIATIONS.md` in this folder, each dated and with a reason. This round's results report every deviation.

**What does not change.**
- The main protocol, the main frame, the main sample and the main results stay as they are. This round adds a separate result; it does not revise the main one.
- This round uses, as written in the main protocol:
  - the question and the headline statistic (main §1);
  - the terms (main §3);
  - the eligibility criteria I1-I7 and the exclusion codes (main §5);
  - the rubric (main §9) and the coding sheet (main Appendix B);
  - the coding procedure (main §10) and the analysis rules (main §11).
- Where the main survey had to settle open readings, this round uses the same readings, fixed in section 5 below.

---

## 1. Why this round exists, and when it was designed

**Weak known-item recall in the main search.**
- The main search retrieved 2 of the 12 eligible list-1 known items and 0 of the 3 eligible list-2 items (main Appendix A; main `screening/known-items-final.csv`).
- Its queries combined a few fixed phrases ("procedurally generated", "synthetic benchmark", "simulator" with "ground truth", and so on), most of them with the word "benchmark". Benchmarks that describe themselves in other words are therefore under-represented in its frame.

**What this round does.**
1. It runs broader queries over the same sources and the same date window (section 3).
2. It adds public benchmark lists, named in advance (section 3.6).
3. It removes everything already in the main frame (section 4).
4. It screens the rest with the main criteria (sections 5 and 6).
5. It codes a seeded random 10 of the new eligible benchmarks with the main rubric (sections 9 and 10).
6. It reports that result on its own, and the known-item recall of both searches together (sections 7 and 11).

**This round was designed after the main results were known. That is a limitation.**
- **What the author knew.** Before writing this file, its author had read:
  - the main RESULTS.md: the headline, its interval and wording, the recall table with the list of missed known items, and the limitations;
  - the main DEVIATIONS.md;
  - the main search log, and the names and ids of the known items in `known-items-final.csv`.

  The orchestrating task that commissioned this round, and proposed example query terms, was written with the same knowledge.
- **The risk.** The queries could, in principle, be shaped toward the missed known items, or toward a wanted result.
- **What limits that risk:**
  1. The queries contain only words about how tasks are made or checked, and what kind of artefact is released. They contain no task-domain word, no benchmark name, and none of the main protocol's outcome words (section 3.1).
  2. While writing this file, the author did not open the paper, abstract or repository of any known item, did not open any list named in section 3.6, and ran no query.
  3. There is no seeding from known items and no citation chasing of any kind (section 3.7).
  4. This round's result is reported on its own. A pooled figure appears only as a labelled sensitivity row (section 11).
  5. The rubric, the eligibility criteria and the headline are those of the main protocol, unchanged.
- **What remains.**
  - The known-item recall of this round is not a blind measure of coverage, and it may be optimistic.
  - This round's frame is "generated benchmarks that the broader search finds and the main search did not reach". That is a different population from the main frame, not a random extension of it.
- **The main headline value is not repeated in this file,** so that this round's coders, who read this file, do not see it.

## 2. Pins: the main survey files this round relies on

- **Main protocol.** `opsbench/survey-e5a/PROTOCOL.md` at commit `2b2f73e`. SHA-256 `93a6a7f79eaa9fdd4543825da235d8969e6336badc5178bb910ab62b7666ff90`.
- **Main survey, final state.** Commit `805f62a` on branch `claude/e5a-survey`, in this same repository. This round's branch (`claude/e5a-supplement`) does not carry the main folder. Main files are read with `git show 805f62a:opsbench/survey-e5a/<path>`.
- **Main frame files,** with their SHA-256 at `805f62a`:

| File | Use in this round | SHA-256 |
|---|---|---|
| `search/records.csv` | record-level overlap (section 4.1) | `52978ae8959fd08993ca56cc71712a286b6727576542ccf8f6ae3c717ffaffac` |
| `screening/stage1.csv` | counted in the main frame; not re-read for decisions | `4f61869ed7fb908853415ed9bcb7fab74f28371a711b6b6820fe3fbb8fc56e71` |
| `screening/stage2-final.csv` | benchmark-level overlap (section 4.2) | `0e1335c23240d887e8526127d07467b78d46f4943bcd05cc7c54da8c73ab4280` |
| `sample/eligible.txt` | benchmark-level overlap (section 4.2) | `043470bfa0a103a512e15d796b5f0c6d0163ec83b8b7d6635f5d7c3c13fb6beb` |
| `screening/known-items-final.csv` | known-item eligibility and main retrieval (section 7) | `5d39b87569eaa59f14c57c0cf044abbfed6d90ac71a66456cf0b8f6af9d6ed96` |
| `DEVIATIONS.md` | source of the readings in section 5 (already copied there) | `8a307a05a50ae73d71798e316614dd02bd1343c4fef0e2f2509cbfc10106000f` |

If any of these files reads back with a different hash, the step stops and the difference goes into `DEVIATIONS.md`.

## 3. Search

### 3.1 Rules for every query

- **Sources.** The main protocol's four sources, in the same roles: the arXiv API (primary), Semantic Scholar bulk search (secondary), GitHub repository search (tertiary), and general web search (supplementary). Section 3.6 adds named lists.
- **Date window.** As in main §4: the first public version falls between **2023-01-01 and 2026-09-30**, inclusive. arXiv records are also filtered afterwards on `<published>`.
- **When.** Every query and list fetch runs once, on or after this file's commit. Each call's date and time (UTC) are logged.
- **Vocabulary.**
  - **Main outcome words, still barred:** hidden, privileged, unique, uniqueness, identifiable, identifiability, leak, valid.
  - **Also barred in this round:**
    - task-domain words (for example causal, logic, puzzle, math, code, statistics, physics, time series, root cause, operations, science);
    - benchmark names, including the known items' names and any coined term from them;
    - words tied to rubric items: solver, solvable, solvability, oracle, ambiguous, unanswerable, "cannot be determined".
  - The queries name only how tasks are made or checked (generated, procedural, programmatic, rule-based, template, simulation, generator, synthetic, verifiable) and what is released (benchmark, dataset, evaluation, tasks, environments).
- **Nothing is added later.** No source, query or list is added after any result of this round has been seen.
- **Access.**
  - Public pages and APIs only. Nothing is signed into, and no bot check is bypassed.
  - Every request uses its tool's default User-Agent. No request carries a name, an email address, contact details, an API key or an access token. That includes the `gh` CLI's stored token.
  - So GitHub is called through its REST API without credentials, within the unauthenticated rate limits. When a limit is hit, the runner waits for the reset and logs the wait. This differs from the main search, which used `gh api`.
  - Calls to the same host are at least 3 seconds apart.
- **Failures.** A source that still fails after 10 retries with backoff is logged as unreachable, with the error, and the search goes on without it.
- **Not used.** Google Scholar (it blocks scripts). Papers with Code (the main search found it unreachable).
- **Size.** There is no cap: every record returned is kept.
  - If more than 6,000 deduplication groups remain after the overlap step (section 4.1), the runner stops before stage 1 and asks the owner.
  - The owner decides from the counts per query and per list only, and the decision goes into `DEVIATIONS.md`.

### 3.2 arXiv (primary)

The model block M and the filter block F are the main protocol's, unchanged:

```
(abs:LLM OR abs:LLMs OR abs:"language model" OR abs:"language models" OR abs:"language agents" OR abs:VLM OR abs:VLMs)
```

```
(cat:cs.CL OR cat:cs.AI OR cat:cs.LG OR cat:cs.SE OR cat:cs.MA OR cat:cs.CV) AND submittedDate:[202301010000 TO 202609302359]
```

Each query below is sent as `<query> AND M AND F`, as written before URL encoding. In the block, a line holding only an id is followed by that query, on one line.

```
QA1
(abs:"procedurally generated" OR abs:"procedural generation" OR abs:"programmatically generated" OR abs:"programmatic generation" OR abs:"programmatically generate") AND (abs:dataset OR abs:datasets OR abs:evaluation OR abs:evaluate OR abs:tasks OR abs:"test suite" OR abs:"test set")
QA2
(abs:"rule-based generation" OR abs:"template-based generation" OR abs:"generated from templates" OR abs:"automatically constructed" OR abs:"automatic construction" OR abs:"automatically synthesized") AND (abs:benchmark OR abs:benchmarks OR abs:dataset OR abs:datasets OR abs:evaluation)
QA3
(abs:"simulator-based" OR abs:"simulation-based benchmark" OR abs:"simulation-based evaluation" OR abs:"simulation-based dataset" OR abs:"simulated data" OR abs:"simulation data" OR abs:"simulation outputs") AND (abs:benchmark OR abs:benchmarks OR abs:dataset OR abs:datasets OR abs:evaluation OR abs:tasks)
QA4
(abs:"task generator" OR abs:"task generators" OR abs:"environment generator" OR abs:"environment generators" OR abs:"instance generator" OR abs:"instance generators" OR abs:"problem generator" OR abs:"problem generators" OR abs:"question generator" OR abs:"question generators" OR abs:"data generator" OR abs:"data generators")
QA5
(abs:verifiable OR abs:verifier OR abs:verifiers OR abs:"rule-based reward" OR abs:"rule-based rewards") AND (abs:"synthetic tasks" OR abs:"synthetic environments" OR abs:"synthesized tasks" OR abs:"generated tasks" OR abs:"task synthesis" OR abs:"environment synthesis" OR abs:"data synthesis" OR abs:"synthetic data")
QA6
(abs:"reasoning environments" OR abs:"reasoning environment" OR abs:"training environments" OR abs:"RL environments" OR abs:"verifiable environments" OR abs:"synthetic environments") AND (abs:generated OR abs:generator OR abs:generators OR abs:procedural OR abs:procedurally OR abs:synthesized OR abs:scalable)
QA7
(abs:"synthetic tasks" OR abs:"synthetic task" OR abs:"synthetic dataset" OR abs:"synthetic datasets" OR abs:"synthetic evaluation" OR abs:"synthetic problems" OR abs:"fully synthetic") AND (abs:benchmark OR abs:benchmarks OR abs:evaluation OR abs:evaluate) AND (abs:generator OR abs:generators OR abs:procedural OR abs:procedurally OR abs:programmatic OR abs:programmatically OR abs:"rule-based" OR abs:template OR abs:templates OR abs:parameterized OR abs:parametric OR abs:configurable)
QA8
(abs:"configurable difficulty" OR abs:"difficulty control" OR abs:"difficulty-controllable" OR abs:"controllable complexity" OR abs:"tunable complexity" OR abs:"scalable complexity" OR abs:"controlled complexity" OR abs:"complexity levels" OR abs:"arbitrary difficulty" OR abs:"unlimited instances" OR abs:"infinitely many" OR abs:"arbitrarily many") AND (abs:generated OR abs:generator OR abs:generators OR abs:synthetic OR abs:synthesized OR abs:procedural)
```

**Paging,** as in main §4.2: `max_results=500`, with `start` raised until fewer than 500 records come back, and 3 seconds between calls. Every record returned is kept.

### 3.3 Semantic Scholar (secondary)

- **Endpoint and filters,** as in main §4.2: `api.semanticscholar.org/graph/v1/paper/search/bulk`, no key, with:
  - `publicationDateOrYear=2023-01-01:2026-09-30`
  - `fieldsOfStudy=Computer Science`
  - `fields=title,abstract,year,publicationDate,externalIds,venue,url`
- **Paging.** Each query is paged with `token` until it is exhausted, and every record is kept.
- **Syntax.** `+` is AND and `|` is OR. Quotes mark phrases and parentheses group. Bulk search matches title and abstract.
- **Hyphens.** Hyphenated terms appear only inside quotes, so that `-` is never read as negation.

The model block SM is the main protocol's:

```
(LLM | LLMs | "language model" | "language models" | "language agents" | VLM | VLMs)
```

Each query below is sent as `<query> + SM`. In the block, a line holding only an id is followed by that query.

```
QS1
("procedurally generated" | "procedural generation" | "programmatically generated" | "programmatic generation" | "programmatically generate") + (dataset | datasets | evaluation | evaluate | tasks | "test suite" | "test set")
QS2
("rule-based generation" | "template-based generation" | "generated from templates" | "automatically constructed" | "automatic construction" | "automatically synthesized") + (benchmark | benchmarks | dataset | datasets | evaluation)
QS3
("simulator-based" | "simulation-based benchmark" | "simulation-based evaluation" | "simulation-based dataset" | "simulated data" | "simulation data" | "simulation outputs") + (benchmark | benchmarks | dataset | datasets | evaluation | tasks)
QS4
("task generator" | "task generators" | "environment generator" | "environment generators" | "instance generator" | "instance generators" | "problem generator" | "problem generators" | "question generator" | "question generators" | "data generator" | "data generators")
QS5
(verifiable | verifier | verifiers | "rule-based reward" | "rule-based rewards") + ("synthetic tasks" | "synthetic environments" | "synthesized tasks" | "generated tasks" | "task synthesis" | "environment synthesis" | "data synthesis" | "synthetic data")
QS6
("reasoning environments" | "reasoning environment" | "training environments" | "RL environments" | "verifiable environments" | "synthetic environments") + (generated | generator | generators | procedural | procedurally | synthesized | scalable)
QS7
("synthetic tasks" | "synthetic task" | "synthetic dataset" | "synthetic datasets" | "synthetic evaluation" | "synthetic problems" | "fully synthetic") + (benchmark | benchmarks | evaluation | evaluate) + (generator | generators | procedural | procedurally | programmatic | programmatically | "rule-based" | template | templates | parameterized | parametric | configurable)
QS8
("configurable difficulty" | "difficulty control" | "difficulty-controllable" | "controllable complexity" | "tunable complexity" | "scalable complexity" | "controlled complexity" | "complexity levels" | "arbitrary difficulty" | "unlimited instances" | "infinitely many" | "arbitrarily many") + (generated | generator | generators | synthetic | synthesized | procedural)
```

### 3.4 GitHub (tertiary)

- **The call.** Repository search, `GET https://api.github.com/search/repositories`, without credentials (section 3.1).
- **Parameters.** `q=<query>` and `per_page=100`, with the default "best match" order. Only the first page of 100 is kept, as in the main search.
- **The query.** Each query below is followed by `in:name,description,readme created:2023-01-01..2026-09-30`.

```
QG1
"programmatically generated" LLM
QG2
"procedurally generated" dataset LLM
QG3
"environment generator" LLM
QG4
"reasoning environments" LLM
QG5
"synthetic tasks" LLM
QG6
"rule-based generation" LLM
QG7
"simulation-based" benchmark LLM
QG8
verifiable generator LLM
```

### 3.5 Web search (supplementary)

The agent's web search tool, each query run once, every result recorded. The tool reports no time, so the log gives an approximate one. Results report how many new eligible benchmarks came only from web search.

```
QW1
programmatically generated evaluation tasks for language models
QW2
task generator with automatically checked answers for LLM reasoning
QW3
simulation-based benchmark for language model agents synthetic tasks
QW4
rule-based generated dataset for evaluating large language models
```

### 3.6 Curated lists, named in advance

| Id | Repository | File |
|---|---|---|
| L1 | `MLGroupJLU/LLM-eval-survey` | `README.md` |
| L2 | `onejune2018/Awesome-LLM-Eval` | `README.md` |
| L3 | `zhangxjohn/LLM-Agent-Benchmark-List` | `README.md` |
| L4 | `TsinghuaC3I/Awesome-RL-for-LRMs` | `README.md` |
| L5 | `lyy1994/awesome-data-contamination` | `README.md` |

**Why these.**
- They are general public lists of LLM evaluation benchmarks: evaluation broadly, agent benchmarks, reasoning and RL environments, and dynamic or contamination-resistant evaluation.
- They were named from the author's general knowledge, before any list was opened.
- No list was chosen because it holds a known item, and none was checked to see whether it does.

**Fetching.**
- **The commit.** For each list, the runner reads the default branch from `https://api.github.com/repos/<owner>/<repo>`, and its HEAD commit from `https://api.github.com/repos/<owner>/<repo>/commits/<default branch>`. Both calls are unauthenticated.
- **The file.** It is fetched from `https://raw.githubusercontent.com/<owner>/<repo>/<commit>/<file>`.
- **Renames.** A rename that GitHub redirects is followed and logged.
- **Missing lists.** A repository that does not exist, or whose file is missing, is logged as unreachable. Nothing replaces it.
- **Logging.** The commit is logged. The file is saved as `D:/worldparts-data/survey-e5a-supplement/raw/list-<id>-<UTC date>.md`.

**Which entries are taken.** All of them, by this rule, with no judgement.
- **What an entry is.** Either of these, in the file at that commit:
  - a Markdown list item: a line whose first non-space characters are `-`, `*`, `+`, or digits followed by `.` or `)`, and then a space;
  - a table body row: a line starting with `|` that is neither the header row nor the separator row.

  Nested items are separate entries. An item's continuation lines belong to it.
- **An entry is taken** when it holds at least one `http://` or `https://` link (a Markdown link, a bare URL, or an HTML `href`) that is none of these:
  - an image or a badge: Markdown image syntax, `<img>`, the host `img.shields.io` or `badge.fury.io`, or a path ending in `.png`, `.svg`, `.jpg`, `.jpeg` or `.gif`;
  - a link into the list's own repository, or an in-page anchor.
- **Meta sections are skipped.** Entries are skipped when the nearest heading above them contains, in any case, "contributor", "acknowledg", "citation", "cite", "license", "star history" or "contents".
- **One record per entry.** Its primary link is the first of these that the entry holds:
  1. an `arxiv.org` link;
  2. a `doi.org` link;
  3. a link to `openreview.net`, `aclanthology.org`, `proceedings.neurips.cc`, `proceedings.mlr.press`, `openaccess.thecvf.com`, `dl.acm.org`, `ieeexplore.ieee.org`, `link.springer.com` or `aaai.org`;
  4. a `github.com/<owner>/<repo>` link;
  5. a `huggingface.co` link;
  6. any other link.

  The entry's other links are stored in the record. They help at stage 2, but they are never followed to find new records.
- **The record's title** is the text of the primary link if that text has at least 3 words. Otherwise it is the entry's text with the links removed, cut at 300 characters.
- **Language and date are not checked here.** A list or entry in another language is still taken; I6 and I7 are judged at screening.

### 3.7 What is not done

- **No seeding from known items.**
  - No query uses a known item's name, title words or authors.
  - No known item, and no record built from one, is added to the records.
  - Known items enter this round's frame only if this search retrieves them (section 7).
- **No citation chasing,** from known items or from anything else:
  - no reference lists, no "cited by", no "related papers";
  - no new records from a list entry's other links (they may be read only to screen that entry);
  - no use of the main frame's papers to find new ones.
- **No snowballing from the main frame's eligible benchmarks.**

### 3.8 How hits are recorded

- **Raw responses.**
  - They go to `D:/worldparts-data/survey-e5a-supplement/raw/<source>-<query id>-<UTC date>-<page suffix>.<ext>`.
  - The page suffix is `start00000` (arXiv offset), `page000` (Semantic Scholar page) or `000` (other). This is the main search's practice (main DEVIATIONS item 1).
  - Their SHA-256 values are listed in `search/RAW-HASHES.txt`.
- **`search/LOG.md`** has one line per call: the source, the query or list id, the exact string, URL or command, the UTC time, the HTTP status, the number of records, and any wait or retry.
- **`search/records.csv`** has the main protocol's columns (`record_id`, `source`, `query_ids`, `title`, `first_author`, `first_version_date`, `arxiv_id`, `doi`, `url`, `repo_url`, `dedup_group`), plus:
  - `arm`: `query`, `web` or `list`;
  - `list_id`, `list_commit` and `entry_no` (list records only);
  - `entry_text` and `other_links` (list records only).

  For a list record, `query_ids` holds `L<n>#<entry number>`.
- **Metadata lookups are not searches.**
  - Some records name an arXiv paper but carry no first-version date or abstract: list entries, Semantic Scholar and web records.
  - For these, the runner may call the arXiv API by id list (`id_list=`, at most 100 ids per call).
  - It may also fetch a GitHub record's description and README (unauthenticated).
  - Each lookup is logged as a lookup and adds no record.
- **Deduplication within this round,** in this order:
  1. by arXiv id without version, read from the `arxiv_id` field, from any arXiv URL (`abs`, `pdf` or `html`), or from an arXiv DOI (`10.48550/arXiv.<id>`). Reading the DOI fixes the slip in main DEVIATIONS item 4;
  2. by DOI, in lower case;
  3. by normalised title (lower case, letters and digits only), only when the normalised title has at least 20 characters;
  4. by repository, as `github.com/<owner>/<repo>` in lower case, without `.git` or any further path, only for records that carry neither an arXiv id nor a DOI. Two papers that share a repository are not merged here; stage 2 and rule (f) in section 5 settle versions.

  Records joined by any of these keys form one deduplication group.
- **`repo_url`** holds the record's repository: for GitHub records, the repository itself; for list records, the entry's first `github.com/<owner>/<repo>` link; for papers, the code link the source gives, if any.
- **Benchmark ids** follow main §4.3: `arxiv:` first, then `doi:`, then `gh:`, then `url:`, with `#<name>` for papers that introduce several named benchmarks.

## 4. Overlap with the main frame

**The main frame** is:
- every record in the main `search/records.csv` (2,473 records), whatever its screening decision;
- every benchmark id in the main `screening/stage2-final.csv`: the `benchmark_id`, `S1_benchmark_id`, `S2_benchmark_id` and `merged_into` columns;
- every id in the main `sample/eligible.txt`.

**Rule.** A benchmark already in the main frame is out of this round's sample. It is counted and reported as overlap. Its main decision is not re-examined, whatever it was.

### 4.1 Record level, before stage 1 (by script)

- **Who.** The search runner, by script.
- **The match.** Each of this round's deduplication groups is compared with every main record, and with the main benchmark ids read as keys. An `arxiv:` id gives an arXiv id, a `doi:` id a DOI, and a `gh:` id a repository.
- **The keys.** Those of section 3.8: arXiv id (including arXiv DOIs), DOI, normalised title (at least 20 characters), and repository. As in section 3.8, the repository key is used only for groups of this round that carry neither an arXiv id nor a DOI.
- **A group with any match** is overlap. It is not screened.
- **A paper that only shares a repository with the main frame** is not removed here. It is screened, and section 4.2 decides whether it is the same benchmark.
- **Output.** `search/overlap-records.csv`: this round's group, the matched main record or benchmark id, and the key that matched.

### 4.2 Benchmark level, after stage 2

- **What is compared.** Each benchmark this round finds eligible is compared again with the main frame, by script:
  - its benchmark id;
  - the arXiv id, DOI, title and repository of its introducing paper and code, as the stage-2 evidence gives them.
- **Versions.** Where only a repository or a name matches, J decides from evidence whether it is the same benchmark or a version of it, under rule (f) in section 5.
- **A match is overlap.**
- **Output.** `screening/overlap-benchmarks.csv`, which also records:
  - whether the main survey found the benchmark eligible, excluded it, or excluded its record at stage 1;
  - whether this round found it eligible.
- **Disagreements with the main survey** are counted and reported, but not settled. The main decision stands for the main survey, and the benchmark is out of this round either way.
- **Found late.** If an overlap is found after sampling, J confirms it from evidence, and the benchmark is replaced as in section 9.

**New eligible benchmarks** are those eligible after J that are not overlap. They are listed in `sample/eligible-new.txt`.

## 5. Eligibility

**The criteria.** I1-I7, the exclusion codes and their order are exactly those of main §5. The terms are those of main §3.

**Fixed readings.** The main survey settled these readings on 2026-10-09 (main DEVIATIONS items 33, 40, 41, 45, 46, 47, 49, 54, 55, 63 and 64). This round applies them as stated here. Screeners and J use this section, and do not need the main DEVIATIONS.md. Where two readings conflict, the owner's defaults come first, then J's rules, then S2's readings.

**The owner's defaults of 2026-10-09** (main DEVIATIONS item 63; also items 33, 41 and 53):

| # | Default | In this round |
|---|---|---|
| O1 | For I5, a public scorer that implements the grader's rule counts as gold code | Applies. Benchmarks that pass I5 only this way are flagged. The strict reading, under which they are X-code, is a sensitivity row (section 11) |
| O2 | Task families come from the paper's task table first, then from the repository's registry | Applies at sampling (section 9) |
| O3 | Stand-in families are replaced by the official sample's families | Nothing to replace: this round has no provisional sample. Coders code only the family drawn in `sample/sample.json` |
| O4, O5 | Two rulings on single benchmarks of the main frame | Do not apply. Main-frame benchmarks are outside this round (section 4) |

**J's rules from the main screening (main DEVIATIONS item 45, with items 46, 47 and 64):**
- **(a) I4.** Live web content is not static, because main §3 requires the agent's information to be fixed when the task is generated. Such benchmarks are X-interactive.
- **(b) I4.** Information that appears in response to the agent's actions fails I4. Examples:
  - logs drawn at random on each call;
  - tool outputs invented by a model;
  - a running service with live traffic or scheduled jobs;
  - content revealed step by step;
  - grader feedback on a resubmission;
  - a step reward computed from the hidden truth and shown to the agent.
- **(c) I5.** An Anonymous GitHub link printed in the paper passes I5, marked "unverified". Its pages serve a bot check, which is not bypassed. A sensitivity row drops these benchmarks (section 11).
- **(d) I3.** When each task mixes program checks with a language-model judge, I3 holds only if the program-graded part is most of the grade, or is reported as a separate split.
- **(e) I2-I4.** A benchmark passes I2 to I4 if at least one separately reported family passes. The screener records that family or split as the "unit".
- **(f) Versions.** A later paper that extends the generator in the same repository, under the same name, is a version of the same benchmark. It is not a new benchmark.
- **(g) I3.** A gold carried over from human or dataset labels fails I3. A gold that a program computes from annotated structure passes.
- **(h) I2.** Mined collections fail I2: for example, real functions or commits wrapped with generated instructions and tests.
- **(i) I5.** A third-party reimplementation is not the benchmark's code.
- **(j) Exclusion codes.** When both screeners exclude a benchmark for different reasons, J records the first code that applies in main §5's order. A third-party wrapper of a benchmark is X-type, not X-dup, when no record in the frame introduces that benchmark.
- **(k) Benchmark ids.** When a GitHub-only record's README links its introducing arXiv paper, the id is that paper's `arxiv:` id (arxiv, then doi, then gh).

**S2's readings from the main screening (main DEVIATIONS item 40), where they do not conflict with the rules above:**
- **I4.** Reading, querying, running or editing fixed material is static, even over many tool calls, in a container, or in desktop and mobile apps over seeded data. These fail I4:
  - simulators that answer experiments;
  - user simulators and counterpart agents;
  - hidden rule systems the agent must probe.
- **I2.**
  - Templates or code that instantiate curated problems count as generated.
  - Paraphrases or context rewrites of curated items do not (X-gen).
  - Hand-written task suites do not.
- **I3.**
  - Tests or reference solutions written by a language model and checked by execution count as checkers. This is borderline and is flagged.
  - Labels fixed by an injection plan or a generation prompt count, when the generated structure fixes the answer.
  - Answers written by a language model, and language-model judges, fail when no such structure fixes the answer.
- **I1.**
  - Method papers that release a task generator, or a training-data generator for verifiable rewards, count.
  - Pure studies and evaluation harnesses do not (X-type).

**Readings from the main sampling step (main DEVIATIONS items 54 and 55):**
- **One family per pipeline.** When one synthesis pipeline makes many environments or generators, grading and validating all of them with one rule, the pipeline's output is one family.
- **Failing families removed first.** At sampling, families that fail I2-I4 are removed before the draw. Each removal cites its evidence.

## 6. Screening

**Roles.**
- Screeners S1s and S2s are separate Claude agent sessions, started only for this round.
- They are not the main survey's screeners, not this round's coders or J, and not this file's author.
- Section 8 lists what each may read.

**The unit of screening.** One decision per deduplication group (a "record" below). In the main survey, S1 also judged groups (main DEVIATIONS item 8).

**Stage 1: title and abstract.**
- **What the screener sees for each record:**
  - for papers, the title and abstract;
  - for GitHub-only records, the description and the first 100 lines of the README, with badges, images and HTML tags removed, and not cut further;
  - for list records, also the entry's text and links.
- **S1s screens every record:** include, exclude (with a code from main §5), or unsure. Unsure goes on to stage 2.
- **When in doubt, include.** Stage 1 excludes only clear cases.
- **S2s checks a sample, blind to S1s.**
  - The sample is drawn with `random.Random(f"{sha}:stage1-check").sample(sorted(group_ids), k)`.
  - `k = min(N, max(100, ceil(N / 10)))`, where N is the number of groups screened at stage 1. That is 10 % rounded up, at least 100, and all of them if there are fewer than 100.
  - S2s sees no S1s decision, total or count before its check is committed.
- **Agreement.** Reported over the checked groups, include or unsure against exclude, as percent agreement and Cohen's kappa.
- **Disagreements.** Any checked group that S2s includes (or marks unsure) and S1s excluded goes on to stage 2. There, both S1s and S2s assess it.

**Stage 2: paper and code.**
- **Who.** S1s and S2s each assess every stage-2 group independently.
- **How.**
  - Each criterion I1-I7 is checked in main §5's order, using the readings of section 5.
  - Each decision cites evidence: a URL with a section, a file:line, or a README heading.
  - The screener records the benchmark id (section 3.8), and the unit where rule (e) applies.
- **Disagreements** about eligibility, the exclusion code or the benchmark id are decided by J, from the cited evidence.
  - J may read the whole cited document, not only the cited section. This was the main J's practice (main DEVIATIONS item 44).
  - J may look up arXiv and GitHub metadata to confirm an id or a date. It does no new search.
- **Agreement.** Reported over the groups both screeners assessed, eligible against excluded, as percent agreement and kappa.

**Output.**
- `screening/stage1.csv` (S1s);
- `screening/stage1-check.csv` (the drawn ids, then S2s's decisions);
- `screening/stage2-S1s.csv` and `screening/stage2-S2s.csv`;
- `screening/stage2-final.csv` (with J's decisions and reasons);
- `screening/overlap-benchmarks.csv` (section 4.2);
- `sample/eligible-new.txt`: one id per line, sorted, LF line endings. It is committed before the sampling script runs.

**PRISMA-style counts** (`screening/PRISMA.md`, `screening/prisma-counts.json`):
- records per source, per query and per list (with each list's commit, or "unreachable");
- unique groups after deduplication;
- groups removed as record-level overlap, per source and arm;
- excluded at stage 1, per reason;
- groups assessed at stage 2;
- benchmarks assessed;
- benchmarks excluded, per reason;
- benchmarks eligible;
- benchmark-level overlap, split by the main decision;
- new eligible benchmarks, also split by arm: found only by queries, only by lists, only by web search, or by more than one;
- sampled, replaced, coded.

## 7. Known-item recall, reported again and combined with the main search

**The items and their eligibility** come from the main `screening/known-items-final.csv` (section 2). They are not judged again here.
- The eligible items are 12 on list 1 and 3 on list 2. ZebraLogic is on both lists.
- The main search retrieved 2 list-1 items and no list-2 item.

**When.** The check runs after this round's search is committed. So it cannot affect any query.

**What counts as retrieved.**
- A known item counts as retrieved by this round when any of this round's records is its introducing paper or its main repository.
- This is judged before the overlap step removes anything. A record that is also in the main frame still counts as retrieved by this round.
- A wrapper, an extension, or a later paper that only uses the item does not count. This follows the main J's Reasoning Gym ruling (main DEVIATIONS item 49).

**Who.**
1. A script lists candidate matches between each eligible known item and this round's records, by arXiv id, DOI, normalised title and repository.
2. S1s and S2s each confirm or reject every candidate, independently. Either may add a match the script missed, by reading `search/records.csv`, but not by searching.
3. J settles disagreements.

**Reported** (`screening/known-items-supp.csv` and RESULTS.md), separately for list 1 and list 2:
- recall of the main search alone (as already reported);
- recall of this round alone, in total and by arm: queries, lists, web;
- **recall of both searches combined:** retrieved by either.

**The caveat.** Combined recall is reported with section 1's limitation. This round was designed knowing which items the main search missed, so its recall is not a blind estimate of coverage.

**Known items in this round's frame.**
- A known item that this round retrieves, that passes screening, and that is not overlap is a new eligible benchmark like any other.
- It may be sampled. A sensitivity row excludes all Appendix A benchmarks (section 11).
- Known items that are not retrieved are never added.

## 8. Roles, and what each may read

Every role is a separate Claude agent session, started only for that role, with its model id recorded. No session takes two roles. J may be one session, or a new session for each of its steps (4, 7 and 8, 10); none of them takes another role. This file's author takes no later role.

**Barred for every role except the log auditor and the owner:**
- the files barred by main §7;
- `opsbench/survey-2026-09-30/`.

| Role | May read | May not read |
|---|---|---|
| Search runner | This file; main PROTOCOL.md; the main `search/` folder (LOG.md, scripts, records.csv); the main `screening/stage2-final.csv` columns `dedup_group`, `record_ids`, `benchmark_id`, `S1_benchmark_id`, `S2_benchmark_id`, `merged_into`; the main `sample/eligible.txt` | Any other main survey file, including RESULTS.md, DEVIATIONS.md, `sample/`, `coding*`, `adjudication*`, `analysis/` |
| S1s, S2s (screeners) | This file; main PROTOCOL.md; this round's `search/` folder and raw files; public sources. For the known-item check only: the main `screening/known-items-final.csv` columns `list`, `item`, `benchmark_id`, `retrieved_by_search`, `final_eligible` | Any other main survey file; the other screener's sheet until both are committed; for S2s, any S1s decision, count or commit message before its stage-1 check is committed |
| J (adjudicator: Opus model, a new session) | This file; main PROTOCOL.md; both screeners' sheets once both are committed; both coders' sheets once the joint commit is made; the sources they cite; the overlap files. When writing RESULTS.md (step 10), also the main RESULTS.md, `analysis/headline-official.txt` and `adjudication-official.json` at `805f62a`, for the pooled sensitivity row | The main coders' sheets; the main DEVIATIONS.md; any coding sheet before the joint commit |
| Sampling step | This file; main PROTOCOL.md; `sample/eligible-new.txt`; the rows of `screening/stage2-final.csv` for the sampled and first reserve ids (names, repositories, unit notes); papers, repositories and dataset cards | Any coding sheet; any main survey file other than PROTOCOL.md |
| Coder C (starts from the paper) and Coder D (starts from the code) | This file; main PROTOCOL.md (§3, §9, §10 and Appendix B are the working parts); `sample/sample.json`; the primary sources | This round's screening sheets, overlap files and DEVIATIONS.md; any main survey file other than PROTOCOL.md; the other coder's folder, sheets and logs |
| Log auditor | Every transcript and journal of this round; both folders | Nothing is barred; the auditor reports names and times, not content |
| Owner | Anything | |

## 9. Seed and sampling

**The seed.**
- `sha` is the SHA-256 of this file's bytes as committed, as a lower-case hex string.
- It is taken from `git show <addendum commit>:opsbench/survey-e5a-supplement/ADDENDUM.md`.
- The repository stores files byte for byte (`.gitattributes`: `* -text`), so this equals the SHA-256 of the file on disk.
- This round's eligible set is unknown when this file is committed, so the seed cannot be chosen to steer the sample.
- It differs from the main seed, so the two rounds' draws are independent.

**The rule.**
- **If 10 or fewer new benchmarks are eligible,** all are coded.
- **Otherwise,** a seeded random sample of 10 is coded.
- **If fewer than 5 are eligible,** results are a case series, with no interval-based wording (as main §8).
- **If none are eligible,** nothing is coded. RESULTS.md reports the counts and the recall.

**The procedure.** CPython 3.12, run with `uv run --no-project --python 3.12`; the script prints its Python version. The script is in Appendix A. In short:
1. Read the ids from `sample/eligible-new.txt`.
2. Sort them with Python's plain string sort, `sorted()`.
3. Shuffle with `random.Random(int(sha, 16)).shuffle(ids)`.
4. The first 10 are the sample, or all of them if there are 10 or fewer. The rest, in shuffled order, are the reserve.

The script runs once. Its standard output is saved unchanged as `sample/sample-run-stdout.json`.

**Task families** (main §8, owner default O2, and the sampling readings in section 5):
- **One family:** it is coded.
- **Several families:**
  - **The list.** The sampling step (not a coder) lists the families: from the paper's task table first, then from the repository's registry, at the pinned commit. Each list names its source.
  - **Removed first:** families that fail I2-I4, each with cited evidence.
  - **Pipelines.** A synthesis pipeline that makes many environments under one grading and validation rule is one family.
  - **The draw:** `random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))`. It is applied by `sample/draw_families.py`, which recomputes the seed, checks it against the sampling run's output, and shuffles nothing.
  - **Recorded.** The lists go in `sample/family-lists.json`. The draws and the pins go in `sample/sample.json`. Both are committed before coding starts.
  - **If a coder thinks the list is wrong,** they code the drawn family anyway and say so in their notes.

**Pins** (main §8), recorded in `sample/sample.json` before coding:
- **The paper:** the latest arXiv version, or the published version, on the sampling date.
- **The code:** the default branch's HEAD commit on the sampling date. If a release tag matches the paper, that tag is used instead.
- **Data:** a dataset revision, when the unit is a released dataset.

**Replacement.**
- A sampled benchmark may turn out, during sampling or coding, to be ineligible, or to be overlap (section 4.2).
- If J confirms this from cited evidence, it is logged in `DEVIATIONS.md` and replaced by the first unused id in the reserve.
- The sample is never redrawn for any other reason.

## 10. Coding, agreement and adjudication

This is main §10, applied with fresh sessions.

**The coders.**
- **Two fresh sessions.** Coders C and D are new sessions, started only for this role. Neither has taken any role in the main survey or earlier in this round.
- **Starting points.** C starts from the paper and the documentation, as main coder A did. D starts from the code, as main coder B did.
- **Rubric.** Main §9 as written, with its examples.
- **Sheet.** Main Appendix B, one YAML file per unit. `coder` is `"C"` or `"D"`, and `model_id` gives the session's model.
- **Minimum reading set,** before any "unclear": as main §10.
- **Static reading only.** Coders do not run generators, solvers or models. They may look at a few public example tasks.

**Independence.**
- **Separate folders.** Each coder writes only to its own folder: `D:/worldparts-data/survey-e5a-supplement/coding/C/` or `.../coding/D/`. Neither is told the other's folder. The launch script passes neither coder's output to the other.
- **No hints in the prompts.** Launch prompts state the question neutrally, as main §1 does. They do not state an expected answer, and they do not name files that section 8 bars.
- **Logs archived at once.** When any session of this round ends (search runner, screeners, J, sampling step, coders), its full transcript is copied to `D:/worldparts-data/survey-e5a-supplement/logs/`. For the coders this happens right after each finishes, before the joint commit. (The main survey archived its logs only at the end, as main DEVIATIONS items 22 and 72 record.)
- **One joint commit.** When both are done, both coders' sheets are copied into `coding/C/` and `coding/D/` and committed together, in one commit. The same commit adds `coding/SHEET-HASHES.txt` and `coding/LOG-HASHES.txt`, each with SHA-256 values.

**Agreement before adjudication.**
- **First commit.** `analysis/kappa.py` and its output `analysis/kappa.txt` are committed before any adjudication file is written.
- **What is reported,** for R1, R2, R3, R4 and the headline indicator H (and for R4a and R4b as extra rows):
  - Cohen's kappa, unweighted;
  - percent agreement;
  - the confusion table.
- **Categories** are as coded. "Unclear" and "not applicable" are categories of their own.
- **H** = 1 when R1 = yes and R3 is "privileged view" or "none", else 0.
- **Undefined kappa.** Kappa is reported as undefined when chance agreement is 1.

**Adjudication by J.**
- **Only disagreements, only from cited evidence.** J opens what each coder cited. It may read up to 50 lines either side of a cited line, or the whole cited section. It does not search for new evidence.
- **The decision.** J picks the value the evidence best supports. If the evidence supports neither value, or is missing, the item becomes "unclear". J writes one reason per decision.
- **Output.** `coding/adjudication/<id>.yaml`.
- **Audit of agreed codes.**
  - Units: `random.Random(f"{sha}:agreement-audit").sample(sorted(coded_ids), min(3, len(coded_ids)))`.
  - J checks that the cited evidence exists and supports each agreed code. It changes nothing, and reports any mismatch in `coding/adjudication/AUDIT.md`.
- **The owner's spot-check.** As main §10. Every change is logged in `coding/owner/CHANGES.md` with a reason. Codes the owner changes are final.
- **Task-level observations** go into a private `coding/INCIDENTAL.md`. They are not used in the results, and are not made public before the maintainers are told (main §12).

**Log audit.**
- **When.** Before RESULTS.md is written.
- **Who.** A separate session.
- **What it searches.** Every session's transcript from this round, for:
  - the other coder's folder;
  - the files section 8 bars;
  - S1s's decisions, read by S2s before its check was committed;
  - coding sheets read before the joint commit.
- **Output.** `analysis/audit_logs.py` and `analysis/audit_logs.txt`. They hold paths and times only.

## 11. Analysis and reporting

**Where.** `opsbench/survey-e5a-supplement/RESULTS.md`. Its first paragraph says:
- that this is a declared supplementary round;
- that it was designed after the main results were known;
- that it is reported separately and does not change the main result.

**This round's headline.**
- **k and n.** k is the number of this round's coded units whose final codes have R1 = yes and R3 = "privileged view" or "none". n is the number of coded units.
- **Unclear codes.** "Unclear" on R1 or R3 does not count toward k, but the unit stays in n.
- **The interval.** The exact 95 % binomial interval (Clopper-Pearson).
- **Secondary interval.** When n is less than the number of new eligible benchmarks, results also give the exact hypergeometric interval for the count in the new eligible pool, as a secondary figure.
- **Wording.** Main §11's wording rules apply to this round's interval alone. At n = 10 they need:

| Interval | Wording | At n = 10 this needs |
|---|---|---|
| L ≥ 0.50 | "most generated benchmarks in this round's frame have this design" | k ≥ 9 (k = 9 gives L = 0.555) |
| 0.20 ≤ L < 0.50 | "common: at least about one in five" | k from 6 to 8 (k = 6 gives L = 0.262) |
| L < 0.20 and U ≥ 0.20 | "we found k of n; this round cannot say whether this design is common" | k from 0 to 5 (k = 5 gives L = 0.187) |
| U < 0.20 | "uncommon" | not reachable at n = 10 (k = 0 gives U = 0.308) |

For another n the same rules are applied to that n's bounds.

**Per-item tables** (main §11):
- one row per unit: id, name, family, R1 with its state, R2, R3 with its check, R4 (R4a, R4b), H, evidence links, and how the benchmark was found (queries, lists or web);
- counts for each item;
- the R1 × R3 cross-table;
- descriptive breakdowns: domain, kind of generator, and year.

There are no hypothesis tests.

**Sensitivity rows for this round:**
1. Main §11's rows 1 to 4:
   - "unclear" on R1 or R3 counted as meeting the headline;
   - excluding the main §9 example benchmarks, and separately excluding every Appendix A benchmark;
   - audit-only agent-view checks counted as not agent view;
   - each coder's sheet before adjudication.
2. **Strict I5** (owner default O1): drop units that pass I5 only through a public scorer.
3. **Unverified code links** (rule (c) in section 5): drop units whose I5 rests on an unverified Anonymous GitHub link.

**The pooled row (labelled "Pooled sensitivity P: not the result of either round").**
- **What it is.** (main k + this round's k) of (15 + n), with a Clopper-Pearson interval. Main k and n are read from the main final codes (`analysis/headline-official.txt` at `805f62a`) only at this step.
- **No wording.** The wording rules are not applied to it, and it is never reported as the headline.
- **Weighted estimate.** Next to it: a point estimate weighted by the two eligible pools, (203 × main share + N_new × this round's share) / (203 + N_new), with no interval, as a description only. 203 is the main pool after PeerGuard (main DEVIATIONS item 69), and N_new is this round's new eligible count.
- **The caveats, stated with it:**
  - the two rounds sample different frames, with different sampling fractions;
  - this round was designed after the main results were known;
  - the main headline stays the main result.

**Also reported:**
- the PRISMA-style counts and the overlap counts (sections 4 and 6);
- the known-item recall: main alone, this round alone (by arm), and combined (section 7);
- screening agreement and coding agreement;
- the adjudication log, the agreement audit and the owner's changes;
- the log audit;
- every deviation.

## 12. Limitations known before this round starts

1. **Designed after the main results** (section 1). The author and the commissioning task knew the main headline and which known items were missed. The rules in sections 1 and 3 limit, but cannot remove, the chance that this shaped the queries.
2. **The recall check is no longer blind.** Combined recall says how much the two searches find together, for items we already knew. It does not estimate coverage of all generated benchmarks.
3. **A different frame.** This round samples benchmarks that the broader search finds and the main search did not reach. Its share may differ from the main share for reasons that have nothing to do with design practice, such as differences in self-description, venue or age.
4. **Search coverage is still keyword-based.** The search is in English, centred on arXiv, and has no citation chasing.
   - The named lists are hand-curated by third parties, with their own selection.
   - Lists that do not exist under the names given here will be logged as unreachable and not replaced, which can shrink the list arm.
5. **Unauthenticated GitHub access** may hit rate limits and slow the run. The search results themselves should not differ.
6. **Small n.** At most 10 units, so the interval is wide (at k = 5 it runs from 19 % to 81 %), and kappa is unstable.
7. **The same model throughout.**
   - Screeners, coders and J are Claude sessions, probably of the same model as in the main survey, so their errors may be correlated.
   - The rubric and its examples come from our pilot (main §2, item 2).
8. **The main survey's other limitations apply unchanged:** design, not defects; code at a pin; interactive environments out of scope; public information only (main §2).

## 13. Working rules

- **Language.** Plain, clear language, Markdown, no LaTeX.
- **No watchers.** No `tail -f` or `tail -F`, and no watchers that outlive a command.
- **CPU.** Scripts only parse text and count. The number of sessions running at once follows the owner's machine limit.
- **Reading.**
  - Read online where possible: the arXiv and Semantic Scholar APIs, the GitHub REST API without credentials, raw GitHub files, and web fetch.
  - Raw pages go to `D:/worldparts-data/survey-e5a-supplement/`, in `raw/`, `readmes/`, `stage2/` and `sampling/`.
- **Clones.** If a clone cannot be avoided, it is shallow, under 50 MB, and goes into `D:/worldparts-data/external/survey/<name>`. Its source, commit, licence and size are logged in `D:/worldparts-data/external/SOURCES.md`.
- **Requests carry no identity.** No name, email address or contact string goes in any request: not in a User-Agent, a From header, a query parameter, or a payload. Default User-Agents only.
- **Public information only.** Sign in nowhere, post nothing, send no messages. Gated data are not opened, and bot checks are not bypassed.
- **Quotes.** Third-party text is quoted in fewer than 15 words. Evidence is cited, not copied.
- **Commits.** Each step is committed before the next starts. Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Nothing is pushed.

## 14. Files and order of work

**Files in this folder** (`opsbench/survey-e5a-supplement/`):
- `ADDENDUM.md` (this file), `DEVIATIONS.md`, `RESULTS.md`;
- `search/`: `LOG.md`, `RAW-HASHES.txt`, `records.csv`, `overlap-records.csv`, and the scripts;
- `screening/`:
  - `stage1.csv`, `stage1-check.csv`;
  - `stage2-S1s.csv`, `stage2-S2s.csv`, `stage2-final.csv`;
  - `overlap-benchmarks.csv`, `known-items-supp.csv`;
  - `PRISMA.md`, `prisma-counts.json`, and the scripts;
- `sample/`: `eligible-new.txt`, `sample.py`, `sample-run-stdout.json`, `family-lists.json`, `draw_families.py`, `sample.json`;
- `coding/`:
  - `C/`, `D/`, `SHEET-HASHES.txt`, `LOG-HASHES.txt`;
  - `adjudication/` (one YAML per unit, and `AUDIT.md`);
  - `owner/CHANGES.md`, `INCIDENTAL.md` (private);
- `analysis/`: `kappa.py`, `kappa.txt`, `headline.py`, `headline.txt`, `audit_logs.py`, `audit_logs.txt`.

**Order of work.** Each step is committed before the next starts. Dates may slip; the order may not.

| Step | What | Who |
|---|---|---|
| 1 | This addendum, committed alone; its SHA-256 is the seed | author |
| 2 | Search: queries, lists, logs, records, record-level overlap | search runner |
| 3 | Stage 1: S1s on every group; S2s's blind check; agreement | S1s, S2s |
| 4 | Stage 2 by S1s and S2s; J on disagreements; benchmark-level overlap; known-item check; `eligible-new.txt` | S1s, S2s, J |
| 5 | Sampling, family lists and draws, pins: `sample.json` | sampling step |
| 6 | Coding by C and D, independently; logs archived; one joint commit | coders C and D |
| 7 | Kappa before adjudication | J |
| 8 | Adjudication; audit of agreed codes | J |
| 9 | Log audit | log auditor |
| 10 | Analysis and RESULTS.md, with the pooled row as a labelled sensitivity; the owner's spot-check whenever the owner wishes | J |

---

## Appendix A. Sampling script (to be saved as `sample/sample.py`; run once)

```python
import hashlib, json, random, subprocess, sys

ADDENDUM_COMMIT = "<the commit that added ADDENDUM.md>"
PATH = "opsbench/survey-e5a-supplement/ADDENDUM.md"

blob = subprocess.run(["git", "show", f"{ADDENDUM_COMMIT}:{PATH}"],
                      capture_output=True, check=True).stdout
sha = hashlib.sha256(blob).hexdigest()

with open("opsbench/survey-e5a-supplement/sample/eligible-new.txt", encoding="utf-8") as f:
    eligible = [line.strip() for line in f if line.strip()]
assert len(eligible) == len(set(eligible)), "duplicate ids"

ids = sorted(eligible)                  # plain Python string order
random.Random(int(sha, 16)).shuffle(ids)
sample, reserve = ids[:10], ids[10:]    # 10 or fewer eligible: all are sampled

def draw_family(benchmark_id, families):
    """One task family for a benchmark that has several (lists fixed before the draw)."""
    return random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))

print(json.dumps({"python": sys.version, "addendum_commit": ADDENDUM_COMMIT,
                  "sha256": sha, "n_eligible_new": len(eligible),
                  "sample": sample, "reserve": reserve}, indent=2))
```

## Appendix B. The other seeded draws

All use the same `sha` (section 9) and CPython 3.12's `random`.

```python
import math, random

# Stage-1 blind check (section 6): group_ids are the groups screened at stage 1
N = len(group_ids)
k = min(N, max(100, math.ceil(N / 10)))
check = random.Random(f"{sha}:stage1-check").sample(sorted(group_ids), k)

# Family draw (section 9), as draw_family in Appendix A
family = random.Random(f"{sha}:{benchmark_id}").choice(sorted(families))

# Audit of agreed codes (section 10)
audit = random.Random(f"{sha}:agreement-audit").sample(sorted(coded_ids), min(3, len(coded_ids)))
```
