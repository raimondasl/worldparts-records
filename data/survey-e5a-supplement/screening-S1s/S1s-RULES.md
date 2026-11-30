# S1s working memo (screener S1s, E5(a) supplement). Not a protocol; my reading aid.

Sources allowed: ADDENDUM.md, main PROTOCOL.md (git show 805f62a), this round's search/ folder and raw files, public sources.
NOT allowed: any other main survey file; S2s's sheets; any coding/sample/results file.

Files:
- view batches: D:/worldparts-data/survey-e5a-supplement/screening-S1s/view/batch-NNN.txt (232 batches, index.json)
- decisions: D:/worldparts-data/survey-e5a-supplement/screening-S1s/stage1-decisions.tsv
  one line per group: group<TAB>I|U|X<TAB>code(or -)<TAB>short reason
- progress: last batch done = last group in decisions file.

Stage 1 rule: exclude only clear cases; when in doubt include (I) or unsure (U). First code in order:
X-date, X-type, X-model, X-gen, X-gold, X-interactive, X-code, X-lang, X-access, X-dup, X-withdrawn.

Readings (ADDENDUM s5):
- I1: introduces/main release of benchmark, dataset, task suite or task generator; auto-graded outcome; for evaluating LLM/VLM/agents or RLVR training. Method papers that release a task generator or a verifiable-reward training-data generator COUNT. Pure studies, harnesses, surveys, position papers, methods that only use benchmarks -> X-type. Training data for SFT/distillation with model-written answers, no verifiable reward -> X-type (not eval, not RLVR) unless doubt.
- X-model: not for LLMs/VLMs/agents on them (classic ML, small task models, robotics policies w/o LLM, recommenders, vision-only models, time-series models...).
- I2 generated: program draws/enumerates parameters (template, procedural, simulator, solver, scripted LLM pipeline; transforms of real material count, e.g. injected bugs). Human-written/curated or mined collections fail (X-gen). Paraphrases/context rewrites of curated items fail. Mined functions/commits wrapped with generated tests/instructions fail (rule h). Templates instantiating curated problems count.
- I3 automated gold: from generator state, solver, checker, tests. Human/dataset labels carried over fail (rule g). LLM-written answers/LLM judges fail unless a generated structure fixes the answer. LLM-written tests checked by execution count (flag). Mixed program+LLM judge: program part must be most of grade or separate split (rule d).
- I4 static: fixed info; reading/querying/running/editing fixed material is static even over many tool calls. FAIL: live web, user simulators, counterpart agents/opponents, simulators answering experiments, hidden rule systems to probe, tool outputs invented by a model, running services with live traffic, step-by-step revealed content, grader feedback on resubmission, step rewards from hidden truth shown.
- I5 public code (stage 2 mostly). Public scorer implementing grader rule counts (flag O1). Anonymous GitHub link = pass, "unverified" (rule c). Third-party reimplementation is not the benchmark's code.
- I6 English paper or README. I7 first public version 2023-01-01..2026-09-30.
- Rule (e): passes if at least one separately reported family passes I2-I4 -> record unit.
- Rule (f): later paper extending same generator, same repo, same name = version (X-dup).
- Rule (j): third-party wrapper of a benchmark is X-type (not X-dup) when no record introduces it.
- Rule (k): GitHub-only record whose README links its arXiv paper -> id is arxiv:<id>.

Stage-1 practical conventions I use:
- Survey/review/position/tutorial/thesis overview -> X-type.
- Method/model/training-technique paper with no new task set or generator -> X-type.
- Generic "synthetic data generation for training" (SFT/instruction data, LLM-written answers) -> X-type.
- Question generation (QG) systems for education/QA -> X-type (method), unless it releases an auto-graded eval set.
- Human-annotated or curated benchmark (exam questions, expert-written, crowd) -> X-gen.
- LLM-generated QA where answers are model-written and judged by LLM/human, nothing fixes it -> X-gold only if clear; else U.
- Agentic env with user simulator / game / embodied sim / live web -> X-interactive (if clear the whole thing is interactive).
- RLVR environments/gyms of procedurally generated puzzles -> I.
- GitHub repos: personal profiles, apps, tools, course work, model code with no task set -> X-type.
- Awesome-list entries for a known curated benchmark (MMLU-like) -> X-gen; for model releases/papers about methods -> X-type.
- Non-English paper/README with no English -> X-lang (only if clear).
- Unknown date (list entry without paper) -> judge by content; date checked at stage 2.
