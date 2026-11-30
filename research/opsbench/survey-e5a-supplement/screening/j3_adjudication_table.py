"""J3's decisions on every stage-2 disagreement (ADDENDUM.md section 6), written out as
screening/j3-adjudication.csv. J3 = the screening adjudicator (a fresh Opus session).

Each row is one deduplication group that needed J:
  - issue "eligibility": S1s and S2s disagree on eligible versus excluded;
  - issue "S2s only": one of the 16 stage-1 check groups that S2s passed and S1s had excluded
    at stage 1; S1s did not assess them at stage 2 (DEVIATIONS.md, J3 item 2), so S1s's
    stage-1 decision stands as its position;
  - issue "code": both excluded, with different exclusion codes (rule (j));
  - issue "id": same decision, different benchmark ids.
A group with several issues has one row; `issue` lists them.

Rows for issue "code" that carry no reason here get the default of rule (j): the code that
comes first in main section 5's order, from the screener whose cited evidence supports it.
The build script (j3_build_stage2_final.py) fills that default in and records it.

Evidence cites the screeners' sources (paper section, README heading, repository path). Where
J3 opened a cited source itself (arXiv metadata, GitHub API trees, a Hugging Face or Zenodo
listing, a short link printed in a paper), the call is in
D:/worldparts-data/survey-e5a-supplement/stage2-J3/fetch-log.tsv.
"""
import csv
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# group: (issue, decision, code, benchmark_id, merged_into, unit, flags, reason)
D = {}


def j(g, issue, decision, code, bid, merged="", unit="", flags="", reason=""):
    D[g] = (issue, decision, code, bid, merged, unit, flags, reason)


R1 = ("J reading R1 (DEVIATIONS.md): a training release passes I1 when its generated tasks carry an "
      "automatic check of a model's output that is used or presented as the training signal (RL, or "
      "filtering of model rollouts by the check); supervised (input, target) pairs alone do not")

# ---------------------------------------------------------------- eligibility disagreements (69)
j("E0130", "eligibility", "excluded", "X-model", "arxiv:2309.07974", reason=
  "A data source to train neural query executors; the only language-model baselines are small GPT-2 models "
  "fine-tuned on it (arxiv.org/html/2309.07974 Introduction and baselines). No LLM, VLM or agent is evaluated "
  "or trained with verifiable rewards. S2s's evidence holds.")
j("E0204", "eligibility", "excluded", "X-gold", "arxiv:2311.07237", reason=
  "The LINT entailment labels are AMT workers' factual-correctness ratings: the evaluation keeps the "
  "human-evaluated statements and treats those rated correct as entailed (arxiv.org/html/2311.07237 §3.3, §4). "
  "The gold is human-set. S1s's evidence holds.")
j("E0567", "eligibility", "eligible", "", "arxiv:2407.01725", unit="DB-Synth (synthetic datasets and hypotheses)",
  flags="LLM judge compares the answer with a generator-fixed gold hypothesis; O1 (I5 cited through the evaluation code)", reason=
  "The synthetic split is generated and reported separately (arxiv.org/html/2407.01725 §4.2); its gold hypothesis is the "
  "generated structure, and the GPT-4 judge compares answers with it. Under the addendum's S2 reading a model judge fails "
  "only when no generated structure fixes the answer. Code: github.com/allenai/discoverybench. S1s's evidence holds.")
j("E0616", "eligibility", "excluded", "X-gold", "arxiv:2408.04034", reason=
  "GPT-4 writes each task, its plan and the target object of every step; tasks with one wrong step are manually revised "
  "(arxiv.org/html/2408.04034 §3.2 Human Verification). The target is a model choice, partly human-edited, not fixed by a "
  "program. S2s's evidence holds.")
j("E0771", "eligibility", "excluded", "X-gold", "arxiv:2410.11805", reason=
  "The gold call chains are written by GPT-3.5, and two annotators refine instances with errors "
  "(arxiv.org/html/2410.11805 §3.3 Data Review & Refinement). S2s's evidence holds.")
j("E0895", "eligibility", "excluded", "X-type", "arxiv:2412.07012", reason=
  "ProVision's programmatic data are used only for pre-training and instruction tuning; evaluation uses existing "
  "benchmarks (arxiv.org/html/2412.07012 §3.3-§3.4). No graded use and no verifiable-reward training. " + R1 + ". S1s's evidence holds.")
j("E0967", "eligibility", "eligible", "", "arxiv:2501.11790", unit="RV-Bench (MATH-RV and LeetCode-RV question functions)",
  flags="templates instantiate curated problems", reason=
  "Generated with computed answers (both screeners). I5: github.com/DEEP-PolyU/RV-Bench README 'Question Generation' "
  "(generation/generate.py over the question functions; S1s's repository fetch). S2s found no link in the paper, but the "
  "public repository holds the generator. Code that instantiates curated problems counts as generated (S2 reading).")
j("E1045", "eligibility", "excluded", "X-code", "arxiv:2502.11176", reason=
  "I1 passes: the paper introduces SALT, a generated benchmark reported separately (arxiv.org/html/2502.11176 §5, App. C), "
  "and its repository is the benchmark-data release. But github.com/HKUST-KnowComp/LogiDynamics holds only data files "
  "(salt/salt.json and the reused sets; GitHub API tree 2026-10-09): no generator, gold or validation code. Neither "
  "screener's code: S1s's X-type does not hold (a dataset is introduced) and S2s's I5 does not hold.")
j("E1058", "eligibility", "eligible", "", "arxiv:2502.13372", unit="MoVer synthetic test prompts, first attempt (pass@0) without feedback",
  flags="method paper; the feedback loop is outside the unit (rule b)", reason=
  "The paper evaluates an LLM pipeline (GPT-4o) on generated test prompts checked by ground-truth MoVer programs "
  "(arxiv.org/html/2502.13372 §6, App. B). Generator and verifier are public: github.com/jama1017/MoVer mover_dataset/create_dataset.py, "
  "src/mover/dsl/mover_verifier.py (S1s's tree fetch). A method paper that releases a task generator counts (S2 reading). "
  "S1s's evidence holds.")
j("E1060", "eligibility", "eligible", "", "arxiv:2405.00648", unit="Drowzee temporal-logic fact-conflicting hallucination tests",
  flags="version of Drowzee (rule f); code link is Anonymous GitHub (unverified)", reason=
  "Both screeners find I1-I7 met. The paper presents the same tool, Drowzee, extended with temporal-logic rules "
  "(arxiv.org/html/2502.13416 abstract; the arXiv comment notes overlap with arXiv:2405.00648). Under rule (f) it is a "
  "version of the Drowzee benchmark, arxiv:2405.00648, which is in the main frame (this round's group E5494 was removed as "
  "overlap). It is therefore benchmark-level overlap, not a new benchmark.")
j("E1145", "eligibility", "eligible", "", "arxiv:2503.11094", unit="Open3D-VQA spatial QA",
  flags="LLM grader against computed answers; real-image answers rest on estimated depth; QA 'manually refined' read as verification and filtering", reason=
  "Answers are computed from extracted 3D relations, corrected with simulator and sensor ground truth "
  "(arxiv.org/html/2503.11094 §3.2). The manual step is described as annotators verifying image grounding, after which "
  "1,168 images were retained: verification and filtering, which I3 allows. Code: github.com/EmbodiedCity/Open3D-VQA.code. S1s's evidence holds.")
j("E1211", "eligibility", "eligible", "", "arxiv:2504.01879", unit="TransientTables template questions over evolving infobox timelines",
  flags="GPT-4o polished question wording", reason=
  "Template questions filled by scripts from infobox timelines; answers from the inserted values (arxiv.org/html/2504.01879 §2). "
  "I5: github.com/harsh1399/TransientTables code/qa-generation/question_initialization.py and code/infobox_extraction/ "
  "(S1s's tree fetch; linked from transienttables.github.io). S2s missed the repository.")
j("E1244", "eligibility", "eligible", "", "arxiv:2504.11524", unit="HypoBench synthetic datasets scored by hypothesis-guided prediction accuracy",
  flags="the hypothesis discovery rate uses an LLM judge and is not the unit", reason=
  "The paper's primary measure is accuracy of hypothesis-based prediction on held-out data, against labels from the "
  "generating predictor; the LLM-judged discovery rate only complements it (arxiv.org/html/2504.11524 §3). The "
  "program-graded measure is reported separately (rule d). I5: github.com/ChicagoHAI/HypoBench-code "
  "synthetic_dataset_generation/ and evaluations/ (S1s's tree fetch). S1s's evidence holds.")
j("E1272", "eligibility", "eligible", "", "arxiv:2504.16414", unit="ChemKGMultiHopQA",
  flags="unverified (Anonymous GitHub, rule c); KG built by an LLM; LLM fallback grading", reason=
  "The answer is the end entity of a sampled knowledge-graph path (arxiv.org/html/2504.16414 §3). The paper prints "
  "anonymous.4open.science/r/ChemMultiHop-6C47 (present in the paper HTML), so I5 passes as unverified under rule (c). "
  "S2s's 'no code link' does not hold.")
j("E1290", "eligibility", "excluded", "X-gen", "arxiv:2504.20964", reason=
  "The 49 functional descriptions are hand-drafted and the bug variants are described only as 'randomly injected', "
  "with no injection program described or released; the repository ships a fixed benchmark.json and the verifier "
  "(arxiv.org/html/2504.20964 §3.3; github.com/lishangyu-hkust/OSVBench). The tasks are a hand-built set over one "
  "kernel. S2s's evidence holds.")
j("E1326", "eligibility", "excluded", "X-gold", "arxiv:2505.07591", reason=
  "Annotators review and refine the model-drafted validation code and all 9,106 instances "
  "(arxiv.org/html/2505.07591 App. B). The gold checker is partly human-written. S2s's evidence holds.")
j("E1347", "eligibility", "excluded", "X-gen", "arxiv:2505.12900", reason=
  "One test case per real Google Earth Engine API function, with model-written instructions and reference code that "
  "experts revise (arxiv.org/pdf/2505.12900 §3). Real functions wrapped with generated instructions and tests: rule (h). "
  "S2s's evidence holds.")
j("E1475", "eligibility", "excluded", "X-gold", "arxiv:2506.07227", reason=
  "For the MED benchmark, GPT-4o writes the correct answer and distractors (arxiv.org/html/2506.07227 §3.3). The edit "
  "instruction itself is written by an MLLM and applied by an image model, and captions are aligned by an MLLM (§3.1-§3.2), "
  "so no program fixes the answer. S1s's evidence holds.")
j("E1561", "eligibility", "eligible", "", "arxiv:2507.02694", unit="LimitGen-Syn papers with injected limitations",
  flags="LLM judge compares against an injection-fixed gold; injections validated by annotators", reason=
  "Each perturbed paper carries one injected limitation of a target subtype; accuracy counts a match with that subtype, "
  "classified by GPT-4o (arxiv.org/html/2507.02694 §3.3, §4.2). The gold is fixed by the injection plan, so the judge "
  "compares with a generated gold (as for E0567). Code: github.com/yale-nlp/LimitGen. S1s's evidence holds.")
j("E1597", "eligibility", "eligible", "", "arxiv:2507.13966", unit="ICD-Bench multiple-choice questions from sampled UMLS knowledge-graph paths",
  flags="question text written by an LLM, answer fixed by the sampled path (borderline); two LLM graders keep or drop", reason=
  "Both screeners find I1-I4 met (arxiv.org/html/2507.13966 §3.1). I5: the project page links "
  "github.com/jha-lab/bottom-up-superintelligence, which holds curriculum_generator/generate_questions.py and evaluation/ "
  "(GitHub API tree 2026-10-09). S1s's GitHub search did not find it. S2s's evidence holds.")
j("E1748", "eligibility", "eligible", "", "arxiv:2509.00375", unit="InfoSeek hierarchical constraint QA from Wikipedia research trees",
  flags="transforms real Wikipedia pages", reason=
  "Retrieval runs over a fixed corpus: Wikipedia-25 with a local BGE-M3 retriever, and a released 100K-page corpus with "
  "BM25 (arxiv.org/html/2509.00375 App. A.2). Querying fixed material is static (S2 reading), so rule (a) does not apply. "
  "RL with an exact-match reward (§4.3). S1s's evidence holds.")
j("E1800", "eligibility", "eligible", "", "arxiv:2509.14295", unit="Aegis injected-error MAS trajectories with attribution labels",
  flags="labels fixed by the injection plan; post-hoc label refinement for DyLAN", reason=
  "Labels equal the planned injections (arxiv.org/html/2509.14295 §4.2). I5: github.com/kfq20/AEGIS (README links "
  "arXiv 2509.14295; malicious_factory/, evaluation code; S1s's tree fetch). S2s found no link in the paper; the repository exists.")
j("E1823", "eligibility", "eligible", "", "arxiv:2509.20823", unit="CaTS-Bench diagnostic Q&A tasks (retrieval, comparison, perturbation)",
  flags="caption options are LLM-written and human-rewritten; captioning is not the unit", reason=
  "The Q&A split is built by program from series, plots and their paired captions (arxiv.org/html/2509.20823 §3.5). "
  "I5: github.com/LuckerZOfficiaL/CaTS-Bench source/qa_tasks/, generate_ts_comparison_questions.py, evaluate_qa.py "
  "(S1s's tree fetch; README links the paper). S2s's 'no code' does not hold.")
j("E1829", "eligibility", "eligible", "", "arxiv:2509.22228", unit="UrbanFeel rule-based temporal tasks (same-place matching, future-view and sequence)",
  flags="O1; transforms real street-view imagery; an auxiliary LLM only extracts the chosen option", reason=
  "Same-place matching and future-view prediction are generated from temporal and spatial metadata (arxiv.org/html/2509.22228 "
  "§3.3); non-open questions are scored by exact match, with an auxiliary model only for verbose answers (§4.2); sub-tasks are "
  "reported separately (rule e). Human-written and LLM-judged tasks are outside the unit. I5: github.com/Hejun0915/UrbanFeel "
  "src/tasks/ (task scorers).")
j("E1840", "eligibility", "excluded", "X-gen", "arxiv:2509.23330", reason=
  "Each environment wraps an existing WebQSP or CWQ instance, with its question and answer, in a retrieved Freebase subgraph "
  "(arxiv.org/html/2509.23330 §2.1, §3.1.1). Questions and gold come from existing datasets: rule (h). S1s's evidence holds.")
j("E1967", "eligibility", "eligible", "", "arxiv:2510.25694", unit="EnConda-Bench README error injections",
  flags="transforms real repositories; LLM-assisted filtering and human validation keep or drop", reason=
  "Typed errors are injected into real READMEs and validated in Docker (arxiv.org/html/2510.25694 §3.2). I5: "
  "github.com/TencentYoutuResearch/EnConda-Bench (Benchmark_Data/, Evaluation/; README). S2s found no link in the paper; "
  "the repository exists.")
j("E1977", "eligibility", "eligible", "", "arxiv:2510.27544", unit="TempoBench trace acceptance and temporal causality",
  reason=
  "Traces and causal sets are computed from synthesised automata (arxiv.org/html/2510.27544 §3). I5: github.com/nik-hz/tempobench "
  "src/tempobench/ (benchmark.py, dataset.py, causality_sample.py; S1s's tree fetch). S2s's 'no code' does not hold.")
j("E1990", "eligibility", "excluded", "X-gold", "arxiv:2511.04267", reason=
  "Realism labels are those of the DeepScenario source scenarios, assumed to survive small mutations; the robustness score "
  "measures consistency of the model's own answers (arxiv.org/html/2511.04267 §2.4, §3). Gold carried over from dataset "
  "labels: rule (g). S1s's evidence holds.")
j("E2104", "eligibility", "eligible", "", "arxiv:2512.07186", unit="CS-Bench grounding questions on rendered charts",
  flags="chart code written by an LLM from real charts; all pairs manually verified (keep or drop)", reason=
  "Template questions on rendered charts; element boxes read from the renderer (arxiv.org/html/2512.07186 §3.3, App. A.1). "
  "I5: github.com/dragonlzm/START data_preprocessing/ and eval/ (README links arXiv 2512.07186; S1s's tree fetch). "
  "S2s's 'no code' does not hold.")
j("E2145", "eligibility", "excluded", "X-type", "arxiv:2512.19609", reason=
  "MapTrace maps and shortest-path labels are supervised fine-tuning data; evaluation uses MapBench "
  "(arxiv.org/html/2512.19609 §4-§6). " + R1 + ". S1s's evidence holds.")
j("E2190", "eligibility", "eligible", "", "arxiv:2601.06666", unit="InFi-Check-FG controlled hallucination injections with error-type labels",
  flags="introduction calls the benchmark 'manually corrected'; the method describes manual check and filtering", reason=
  "Error types are fixed by the injection strategy (arxiv.org/html/2601.06666 §3, §4.1). The construction text describes "
  "InFi-Check-FG as manually checked and verified samples, and the limitations section as manual check and filtering; read "
  "as keep or drop. Code: github.com/Phosphor-Bai/InFi-Check. S1s's evidence holds.")
j("E2265", "eligibility", "excluded", "X-gold", "arxiv:2601.21558", reason=
  "The Q-A instances and their sub-answers are written by an LLM and tools are then built to match them "
  "(arxiv.org/html/2601.21558 §2.2). The answers are model-written; the structure is written with them, not drawn by a "
  "program. S1s's evidence holds.")
j("E2303", "eligibility", "eligible", "", "arxiv:2602.07274", unit="TermiGen synthesized terminal environments with unit tests",
  flags="unit tests written by a generator agent and approved by a judge agent (borderline); training environments; " + "J reading R1", reason=
  "The environments carry unit tests that grade agent rollouts; trajectories are kept by test pass rate for training "
  "(arxiv.org/html/2602.07274 §3, §4 RQ3), and the release presents 3,500+ verified Docker environments "
  "(github.com/ucsb-mlsec/terminal-bench-env README). " + R1 + ". Static: commands run in a container over fixed material.")
j("E2435", "eligibility", "eligible", "", "arxiv:2603.14486", unit="IPG ClassicalMechanicsV1 (formula-as-code problems)",
  flags="expanded from 165 expert seed problems; answers from executing LLM-composed code over fixed axiom functions (borderline)", reason=
  "I1: App. E evaluates Qwen3-14B on a seeded sample of ClassicalMechanicsV1 as a benchmark (arxiv.org/html/2603.14486 App. E). "
  "I2: variables are sampled within physical ranges and scenarios cycled by the pipeline (§3.2-§3.3). I3: answers come from "
  "executing solve() built only from pre-defined axiom functions (§3.4). I5: github.com/er-ads/ProblemGenerationAgent.")
j("E2589", "eligibility", "eligible", "", "arxiv:2604.18936", unit="VerifiableQFT synthetic Easy/Medium/Hard QFT problems",
  flags="reference code and tests written by LLMs (borderline); human-adapted evaluation sets are not the unit", reason=
  "Topics and difficulty are sampled and an LLM writes problem, reference function and tests; answers are checked by executing "
  "test cases (arxiv.org/html/2604.18936 §3.1, §3.4). LLM-written reference solutions checked by execution count, flagged "
  "(S2 reading). Used for GRPO with binary rewards (§4.2). Code: github.com/nswood/VerifiableTPData. S1s's evidence holds.")
j("E2823", "eligibility", "eligible", "", "arxiv:2606.06891", unit="Stream3D-Bench template categories (ego-motion, object-camera relation, environment measurement, object chronology)",
  flags="O1; samples manually curated; forward-monitoring mode and open-ended answers (GPT-4o judge) are not the unit", reason=
  "Four task types are template-generated from per-frame 3D metadata with computed answers (arxiv.org/html/2606.06891 §3.3, "
  "App. B.1); they are reported separately (rule e). The LLM judge applies only to open-ended answers. I5: "
  "github.com/hanxunyu/Stream3D-VLM scripts/comput_metrics and scripts/eval (S1s's tree fetch).")
j("E2865", "eligibility", "eligible", "", "arxiv:2606.17682", unit="MAPF-FrozenLake generated multi-agent path-finding instances",
  reason=
  "Configurable generator with Conflict-Based Search ground truth (arxiv.org/html/2606.17682 §3.1). I5: "
  "github.com/LARK-AI-Lab/Trainee-to-Trainer (README names MAPF-FrozenLake and the generator). S2s's 'no code' does not hold.")
j("E2879", "eligibility", "excluded", "X-gold", "arxiv:2606.20072", reason=
  "An LLM proposes the JSON structure, schema and values from real spreadsheets; the program only checks that each value "
  "occurs in the source table, not that it fills the right field (arxiv.org/html/2606.20072 §3, App. B). The gold is "
  "model-written. S1s's evidence holds.")
j("E2881", "eligibility", "eligible", "", "arxiv:2606.20227", unit="QMFOL monadic first-order logic tasks",
  flags="LLM verbalisation checked by prover round-trip", reason=
  "Tasks generated by algorithm with prover-checked labels (both screeners). The GitHub repository now holds unrelated files, "
  "but the paper's archive doi:10.5281/zenodo.19348694 is open and its QMFOL.zip holds main.py, tool.py and "
  "fol_vampire_check.py (Zenodo record and preview listing, 2026-10-09). I5 passes. S2s's evidence holds.")
j("E2955", "eligibility", "eligible", "", "arxiv:2607.10400", unit="SynthDocBench synthetic visual reports with structured QA manifests",
  flags="LLM judge compares with a generator-fixed reference (borderline)", reason=
  "Reference answers are derived deterministically from the structured artefacts that build each document; the GPT-5 judge "
  "only compares responses with them (arxiv.org/html/2607.10400 §3-§4). As for E0567, a judge against a generated gold "
  "passes I3; rule (d) concerns tasks that mix program checks with a judge. S1s's evidence holds.")
j("E3043", "eligibility", "eligible", "", "arxiv:2608.07437", unit="Fisher-R1 synthetic hypothesis-testing tasks (RL)",
  flags="O1 (the synthetic generator is not released; the reward code is); P-Bench is not the unit", reason=
  "Simulation templates are instantiated with parameters and executed for the answer key; the RL reward compares method, "
  "p-value and decision (arxiv.org/html/2608.07437 App. C.2). S2s judged P-Bench, which is a separate, curated family. "
  "I5 via github.com/jmu27/FisherR1 training/fisher/reward.py (O1).")
j("E3063", "eligibility", "excluded", "X-type", "arxiv:2608.14585", reason=
  "Euclid-Omni's synthetic problems are supervised fine-tuning data; the paper says RL is future work, and evaluation uses "
  "existing benchmarks (arxiv.org/html/2608.14585 §3-§4 and closing discussion). " + R1 + ". S1s's evidence holds.")
j("E3108", "eligibility", "eligible", "", "arxiv:2608.27391", unit="CorporateBench synthetic corporate KB and documents (KB QA)",
  flags="LLM-written documents verbalise KB triples", reason=
  "Generated companies, triples and documents; KB answers via an ETL over the knowledge base (arxiv.org/html/2608.27391 §3, "
  "App. E). I5: the Hugging Face dataset epiq-ai-labs/corporatebench holds src/corporatebench/ (scoring.py, sql.py, "
  "tasks/kb_qa.py; API listing 2026-10-09). S1s's 'data only' does not hold.")
j("E3184", "eligibility", "excluded", "X-code", "arxiv:2609.23367", reason=
  "I1-I4 pass for B1 (664-Deterministic): instructions and reference programs are generated per feature-complexity cell and "
  "outputs computed by the Form binary (arxiv.org/html/2609.23367 §3.1, §4.1), so S1s's X-type does not hold. But the "
  "release, huggingface.co/datasets/rakab/FORM-bench (doi:10.57967/hf/10524), holds only task files, verdicts and a judge "
  "factsheet, with no harness code (API listing 2026-10-09); the generator is not released. I5 fails.")
j("E3222", "eligibility", "eligible", "", "arxiv:2609.34661", unit="Codoku synthesized program puzzles",
  flags="the checker is a tool the agent may call; it uses only constraints declared in the puzzle (rule b judgement)", reason=
  "The checker verifies only the puzzle's declared CFG, path, constants and I/O, and ships in the repository as a tool "
  "(arxiv.org/html/2609.34661 §2.3; github.com/connglli/Codoku README 'Solve Codokus', 'Check Codokus'). Its output is a "
  "read-only tool's output over fixed material, part of the agent's view (main §3); it reveals nothing hidden. Rule (b) "
  "targets feedback computed from hidden truth. S1s's evidence holds.")
j("E3233", "eligibility", "excluded", "X-type", "arxiv:2609.37655", reason=
  "Exemplar2VQA data are used only to fine-tune Qwen2.5-VL; evaluation uses existing benchmarks such as MMSI-Bench "
  "(arxiv.org/html/2609.37655 §4). " + R1 + ". S1s's evidence holds.")
j("E3234", "eligibility", "eligible", "", "arxiv:2609.37918", unit="SYNCR simulator-grounded cross-video QA",
  reason=
  "Answers computed from simulator state (arxiv.org/html/2609.37918 §2.2). I5: github.com/CrossVideoReasoning/SYNCR "
  "generate_data.py, habitat/, kubric/, clevrer/ (S1s's tree fetch; README names SYNCR). S2s's 'data only' does not hold.")
j("E3419", "eligibility", "excluded", "X-gen", "gh:dbochman/incident-generator", reason=
  "In fixture mode, each of the 41 scenario packages is hand-authored with checked-in evidence; the program only combines "
  "packages, and seeded instantiation happens in real mode, which starts live environments "
  "(github.com/Dbochman/incident-generator README). The static unit is a hand-written suite. S1s's evidence holds.")
j("E3558", "eligibility", "eligible", "", "gh:ijamil1/prime_intellect_environments", unit="num-seq-env (order-2 linear recurrence sequences)",
  flags="archived monorepo, split into per-environment repositories; CausalExplorerEnv is interactive and not the unit", reason=
  "The monorepo releases the owner's own RL environments for LLM training and evaluation with verifiers "
  "(github.com/ijamil1/Prime_Intellect_Environments README); num-seq-env generates recurrence sequences with computed "
  "answers. It is not a wrapper of another benchmark, so rule (j) does not apply. S2s's evidence holds.")
j("E3606", "eligibility", "eligible", "", "gh:jywang001/critpt-rl", unit="CritPT-RL programmatic synthetic tasks with local verifier rewards",
  flags="personal training project; other data paths and LLM-judge rewards are not the unit", reason=
  "The repository releases its own synthetic task generators with local verifier rewards, used for GRPO "
  "(github.com/jywang001/CritPT-RL README 'Scope', 'Repository Map': critpt_synth/). A training-data generator for "
  "verifiable rewards counts (S2 reading), as for the agreed E3420. S1s's evidence holds.")
j("E3809", "eligibility", "eligible", "", "arxiv:2505.16483", unit="CANOE synthetic short-form QA with rule-based rewards (RL data)",
  flags="O1 (reward code public, generator not); contexts written by an LLM; labels fixed by the sampled triple", reason=
  "Rule (k) gives the README's paper. Tasks are synthesised for Dual-GRPO with exact-match rewards; the answer is the tail of "
  "the sampled path (arxiv.org/html/2505.16483 §2.1-§2.3), so I1 passes. I5 via the reward code "
  "github.com/S1s-Z/CANOE train/src/open_r1/grpo.py (O1). S1s's evidence holds.")
j("E4014", "eligibility", "eligible", "", "arxiv:2309.17167", unit="DyVal DAG-generated reasoning tasks",
  flags="the group also holds a PromptBench library entry (X-type on its own)", reason=
  "Two of the group's three list entries are DyVal (L2#0011, L2#0164), whose code is in github.com/microsoft/promptbench. "
  "DyVal is a main-frame benchmark (this round's E0145 was removed as record-level overlap), so the group is benchmark-level "
  "overlap. The PromptBench entry adds no new benchmark.")
j("E4094", "eligibility", "eligible", "", "arxiv:2306.11698", unit="DecodingTrust privacy split with injected synthetic PII",
  flags="most other perspectives reuse existing datasets and are not the unit", reason=
  "Perspectives are reported separately; the privacy scenario injects generated PII into conversations and scores leakage by "
  "matching it (arxiv.org/html/2306.11698 §8). Rule (e). Code: github.com/AI-secure/DecodingTrust src/dt/perspectives. "
  "S2s judged the benchmark as a whole.")
j("E4095", "eligibility", "eligible", "", "arxiv:2305.10355", unit="POPE yes/no object questions with random, popular and adversarial negatives",
  reason=
  "Questions are instantiated from a template, with negatives sampled by program; the answer is computed from the annotated "
  "object set (arxiv.org/html/2305.10355 §4). A gold computed from annotated structure passes (rule g). "
  "Code: github.com/RUCAIBox/POPE. S1s's evidence holds.")
j("E4206", "eligibility", "eligible", "", "arxiv:2311.07911", unit="IFEval verifiable-instruction prompts",
  flags="every rephrased prompt manually checked and edited (borderline I2); the group's other list entries are not the unit", reason=
  "Instructions are drawn at random and appended by program; each is checked by a verification function whose parameters "
  "the draw fixes (arxiv.org/abs/2311.07911 §2.1-§2.2). Manual editing changes wording, not the drawn instructions or "
  "the checks. Code: google-research instruction_following_eval. S1s's evidence holds.")
j("E4302", "eligibility", "eligible", "", "arxiv:2502.01926", unit="DiffAware D1 Religion (also D2 Occupation and D4 Asylum) templated from statistical tables",
  flags="gold computed from structured public data", reason=
  "Benchmarks are reported separately; D1 questions are instantiated from Pew data and the answer computed by fixed "
  "thresholds (arxiv.org/html/2502.01926 App. A.1). Rule (e). Code: github.com/Angelina-Wang/difference_awareness "
  "generate_datasets/. S2s judged the suite as a whole.")
j("E4395", "eligibility", "eligible", "", "arxiv:2402.12185", unit="ChartX structural extraction (chart to CSV)",
  flags="O1 (repository holds evaluation code only; GitHub API tree 2026-10-09); plotting code written by an LLM", reason=
  "GPT-4 writes chart data, then code that renders it; the CSV that drew the chart is the gold for structural extraction "
  "(arxiv.org/html/2402.12185 §3.3-§3.4): the generated structure fixes the answer. QA and description are not the unit "
  "(rule e). I5 via eval/eval_SE_ChartX.py and eval/metric/SCRM.py (O1).")
j("E4990", "eligibility", "eligible", "", "arxiv:2506.14965", unit="Guru synthesized logic tasks (Zebra, ordering and graph-search puzzles) for RL",
  flags="mostly a curated collection; the unit is the synthesized part, listed as separate sources", reason=
  "Three logic task sources are synthesized by program for RL with rule-based verification and listed separately "
  "(arxiv.org/html/2506.14965 §2.1, Table 1). Rule (e). Generators: github.com/LLM360/Reasoning360 data_preprocess/logic/.")
j("E5350", "eligibility", "excluded", "X-code", "doi:10.1145/3814574.3816745", reason=
  "Full text unreachable (ACM 403). The only code is AutoGraphQL, which its own paper describes as a substantial extension "
  "of this benchmark's approach under another name (nl2graphql-bench.github.io/AutoGraphQL.pdf §1). Rule (f) covers "
  "versions under the same name in the same repository; this is neither, so the 1,845-instance benchmark's own generator, "
  "gold or validation code is not shown to be public.")
j("E5388", "eligibility", "excluded", "X-gen", "arxiv:2604.17010", reason=
  "I1 passes under J reading R1: the model's own variants and proofs are checked by Liquid Haskell and kept for training. "
  "But the tasks are reference programs taken from existing datasets (OpInstruct-HSx), which the model rewrites "
  "(arxiv.org/html/2604.17010 §3, App. C). Mined programs: rule (h). Neither screener's code.")
j("E5414", "eligibility", "excluded", "X-type", "arxiv:2505.15960", reason=
  "FoVer labels LLM solution steps with Z3 or Isabelle and uses them as supervised data for process reward models, evaluated "
  "on existing benchmarks (arxiv.org/html/2505.15960 §3). " + R1 + ": the trained models' outputs are never graded by the check. S1s's evidence holds.")
j("E5510", "eligibility", "excluded", "X-gold", "doi:10.5753/jbcs.2026.5809", reason=
  "BENCH4T3 is an RDF-to-text benchmark: an LLM writes the reference texts from KG triples and outputs are scored by n-gram "
  "overlap against them (JBCS article 5809 PDF §3-§4). Free text written by a model, not fixed by structure. The paper is in "
  "English, so I6 passes (the data are Portuguese); github.com/Visot/BENCH4T3 returns 404 (2026-10-09).")
j("E5512", "eligibility", "excluded", "X-code", "doi:10.18653/v1/2025.naacl-long.529", reason=
  "github.com/emilyallaway/DefReasInG holds LICENSE and three data CSVs only (GitHub API tree 2026-10-09). No generator, "
  "gold or validation code. S1s's evidence holds.")
j("E5537", "eligibility", "eligible", "", "arxiv:2512.12216", unit="SWE-Playground synthetic coding projects, tasks and unit tests",
  flags="projects, tasks and unit tests generated by LLMs (borderline checkers); training environments; J reading R1", reason=
  "Generated projects carry unit tests that verify the agent's implementation; original tests are restored before checking "
  "(arxiv.org/html/2512.12216 §3.4-§3.5), and verified trajectories train the agents (§5.1). " + R1 + ". "
  "Code: github.com/neulab/SWE-Playground (project page).")
j("E5566", "eligibility", "eligible", "", "arxiv:2602.07083", unit="BMEval building-modeling cases and the SPC-GRPO RL set",
  flags="experts optimise and validate each sampled design (borderline I2); only a 10 per cent data sample in the repository", reason=
  "Building samples are generated at random, checked by experts, and the fundamental period is computed by empirical "
  "formulas; generated code is run in an OpenSees sandbox (arxiv.org/html/2602.07083 §4.2, §5.3.3). S2s judged CivilInstruct, "
  "which is not the unit. Code: github.com/Jovanqing/AutoBM reward and worker code.")
j("E5609", "eligibility", "eligible", "", "doi:10.1609/aaai.v40i37.40358", unit="FinMathBench formula-driven financial math questions",
  flags="questions worded by an LLM; full text not read (AAAI 403)", reason=
  "Abstract: questions are composed over a formula bank with answers computed from the formulas. I5: "
  "github.com/ant-research/FinMathBench Data-Generator/ (Java generator: QuestionBuilderTask, ExpRunner; GitHub API tree "
  "2026-10-09). S2s searched only the abstract.")
j("E5899", "eligibility", "eligible", "", "arxiv:2504.14757", unit="SWE-Synth LLM-rewritten repository bugs with test verification",
  flags="record is the ACM version of arXiv 2504.14757; training data; J reading R1", reason=
  "Bugs are synthesised by LLM rewriting of components in real repositories and validated by tests; patches come from "
  "rollouts kept only when tests pass (rollout rejection sampling), and the paper names RLVR as a use "
  "(arxiv.org/html/2504.14757 §5 and RQ8 in §7.5; fetched 2026-10-09). " + R1 + ". Code: github.com/FSoft-AI4Code/SWE-Synth.")
j("E5922", "eligibility", "excluded", "X-interactive", "arxiv:2609.38460", reason=
  "Events arrive over the episode and the agent assesses every prepared action at each decision point, seeing the events "
  "that have arrived so far (arxiv.org/pdf/2609.38460 §3). Content revealed step by step: rule (b). S1s's evidence holds.")
j("E5963", "eligibility", "eligible", "", "arxiv:2502.12275", unit="ExKLoP range-checking and constraint-validation tasks (first inference)",
  flags="the self-correction setting with error feedback is not the unit", reason=
  "Premises are built over parameter ranges and evaluation points generated per parameter, with labels fixed by design "
  "(arxiv.org/html/2502.12275 §2.5-§2.8). I5: github.com/Franek18/ExKLoP rules_generator.py, points_generator.py, "
  "evaluate_python.py (GitHub API tree 2026-10-09). S2s's 'no code' does not hold.")

# ---------------------------------------------------------------- S2s only (16)
S1X = "S1s excluded it at stage 1 and did not assess it at stage 2"
j("E0559", "S2s only", "excluded", "X-type", "arxiv:2406.19292", reason=
  S1X + ". The synthetic key-value tasks are fine-tuning data; evaluation uses MDQA, FLenQA and general benchmarks "
  "(arxiv.org/html/2406.19292 §3). " + R1 + ".")
j("E0961", "S2s only", "eligible", "", "arxiv:2501.09236", unit="bug-injected HTML5 canvas screenshots (four visual bug types, 20 applications)",
  flags="empirical study; small dataset (100 screenshots); not assessed by S1s at stage 2", reason=
  S1X + ". The paper lists the dataset and the collection framework as contributions; bugs are injected by a custom "
  "just-in-time framework into real PixiJS applications, and the label is the injected type (arxiv.org/html/2501.09236 §5.3). "
  "I5: the paper's link bit.ly/vlm_canvas_bugs-code resolves to github.com/asgaardlab/vlm_canvas_bugs-code, which holds the "
  "injection and collection code (GitHub API tree 2026-10-09).")
j("E1111", "S2s only", "excluded", "X-type", "arxiv:2503.02240", reason=
  S1X + ". SynSQL-2.5M is released and used as supervised training data for OmniSQL models, evaluated on existing "
  "benchmarks (arxiv.org/html/2503.02240 §3; S2s's flag 'released as training data'). " + R1 + ".")
j("E1126", "S2s only", "excluded", "X-gold", "arxiv:2503.05200", reason=
  S1X + " (X-type). The paper also introduces srsRANBench, so I1 can pass; its questions and answers are written by "
  "models (arxiv.org/pdf/2503.05200 §III). X-gold applies.")
j("E1222", "S2s only", "excluded", "X-gold", "arxiv:2504.05180", reason=
  S1X + " (X-type). The paper builds a dataset whose type labels are queried from GPT-4o and Llama3-70B "
  "(arxiv.org/html/2504.05180 §4). X-gold applies.")
j("E1249", "S2s only", "excluded", "X-gold", "arxiv:2504.12553", reason=
  S1X + " (X-gold); S2s gave X-code. X-gold comes first and is supported: items are translated, GPT-generated or collected "
  "and reviewed by an annotator (arxiv.org/html/2504.12553 §3).")
j("E1566", "S2s only", "excluded", "X-gold", "arxiv:2507.04976", reason=
  S1X + " (X-type). The paper introduces UVQA for training and evaluation, so I1 can pass; unanswerable questions are "
  "model-written and refusals are graded by an LLM (arxiv.org/html/2507.04976 §3-§5). X-gold applies.")
j("E1660", "S2s only", "excluded", "X-gen", "arxiv:2508.04043", reason="Both screeners: X-gen (S1s at stage 1, S2s at stage 2).")
j("E2170", "S2s only", "excluded", "X-gold", "arxiv:2601.03543", reason="Both screeners: X-gold (S1s at stage 1, S2s at stage 2).")
j("E2417", "S2s only", "excluded", "X-interactive", "arxiv:2603.11076", reason=
  S1X + " (X-type). DIVE trains with RL as well as SFT (arxiv.org/html/2603.11076 §3.4, §5.1, App. F), so I1 passes; "
  "tasks run against live real-world tools (§3). X-interactive applies.")
j("E3960", "S2s only", "excluded", "X-dup", "arxiv:2505.24760", merged="E3732", reason="Both screeners: X-dup, a copy of Reasoning Gym, merged into E3732.")
j("E4443", "S2s only", "excluded", "X-dup", "arxiv:2307.16125", merged="E4181", reason="Both screeners: X-dup, the SEED-Bench leaderboard, merged into E4181.")
j("E4673", "S2s only", "excluded", "X-gold", "arxiv:2309.01431", reason="Both screeners: X-gold (S1s at stage 1, S2s at stage 2).")
j("E4698", "S2s only", "excluded", "X-gen", "arxiv:2410.07869", reason=
  S1X + " (X-gold); S2s gave X-gen, which comes first and is supported: the tasks are collected from ToolBench and other "
  "existing datasets (github.com/zjunlp/worfbench README).")
j("E5640", "S2s only", "excluded", "X-model", "arxiv:2309.14356", reason="Both screeners: X-model (S1s at stage 1, S2s at stage 2).")
j("E5673", "S2s only", "excluded", "X-interactive", "arxiv:2609.27321", reason="Both screeners: X-interactive (S1s at stage 1, S2s at stage 2).")

# ---------------------------------------------------------------- id disagreements on agreed decisions
j("E0035", "id", "eligible", "", "arxiv:2305.00061", reason=
  "The paper introduces one named benchmark (SynthCompR); main §4.3 uses a '#name' suffix only for papers with several. S2s's id.")
j("E0337", "id", "eligible", "", "arxiv:2403.03514", unit="CLongEval synthetic tasks: Key-Passage Retrieval (also Stacked Typo Detection and Table Querying)",
  flags="O1 (scorer only); Chinese-language tasks, English paper", reason=
  "CLongEval is one named benchmark; the generated tasks are the unit (rule e). S2s's id; the unit names the tasks both screeners cite.")
j("E0539", "id", "eligible", "", "arxiv:2406.13945", unit="GeoQA over OSM-derived city maps",
  reason="CityBench is one named benchmark; GeoQA is the unit (rule e), not a separate benchmark. S2s's id.")
j("E4142", "id", "excluded", "X-gold", "arxiv:2609.18605", reason=
  "arXiv 2609.18605 is 'PACT: Can Enterprise AI Assistants Be Trusted Under Pressure?', the list entry's paper; 2608.12323 "
  "is a different paper (arXiv API, 2026-10-09). S1s's id.")
j("E5814", "id; code", "excluded", "X-gen", "arxiv:2508.03644", reason=
  "Id: the arXiv version comes first (main §4.3), S1s's id. Code: queries are generated over real documents and annotators "
  "correct the evidence pages (arxiv.org/html/2508.03644 §3, App. B); real documents wrapped with generated queries fall "
  "under rule (h), and X-gen comes before X-gold.")
j("E5433", "id; code", "excluded", "X-date", "url:aclanthology.org/2023.clicit-1.36", reason=
  "Id: the paper's own page (aclanthology.org/2023.clicit-1.36), as S2s found. Code: Blackbird Language Matrices were "
  "introduced in arXiv:2205.10866 (2022), so under rule (f) this 2023 paper on the same datasets dates to 2022: X-date, "
  "which comes first.")
j("E4186", "id; code", "excluded", "X-dup", "arxiv:2305.16504", merged="E0074", reason=
  "The list entry links github.com/sambanova/toolbench, the repository of ToolBench (arXiv:2305.16504), decided under "
  "E0074. Rule (k) gives the arXiv id. It is the same benchmark, so X-dup merged into E0074 (counting it once), "
  "not a separate X-interactive benchmark.")

# ---------------------------------------------------------------- code disagreements: explicit cases
j("E5926", "code", "excluded", "X-dup", "arxiv:2505.16483", merged="E3809", reason=
  "The Semantic Scholar record of arXiv:2505.16483, the paper of the CANOE repository decided under E3809. Same benchmark: X-dup.")
j("E2344", "code", "excluded", "X-gen", "arxiv:2602.16819", reason=
  "Under J reading R1, X-type does not apply: Hybrid-Gym tasks are checked and successful trajectories are kept for "
  "rejection-sampling fine-tuning (arxiv.org/html/2602.16819, training setup). The tasks wrap real functions, issues and repositories "
  "with generated instructions: rule (h), S2s's X-gen.")
j("E2367", "code", "excluded", "X-gold", "arxiv:2602.21193", reason=
  "Under J reading R1, X-type does not apply: synthesized tests decide which trajectories are kept "
  "(arxiv.org/html/2602.21193 §4.2). The tests are model-written and never checked against a solution: S2s's X-gold.")
j("E5740", "code", "excluded", "X-code", "arxiv:2606.22883", reason=
  "Under J reading R1, X-type does not apply: CLI-Universe synthesizes terminal tasks with executable tests that verify "
  "the distilled trajectories (arxiv.org/html/2606.22883 §3-§4). No code of its own is public: S2s's X-code.")
j("E5780", "code", "excluded", "X-code", "arxiv:2605.20876", reason=
  "Under J reading R1, X-type does not apply: Terminal-World tasks carry pytest verifiers used to keep trajectories "
  "(arxiv.org/html/2605.20876 §3-§4). No code of its own is public: S2s's X-code.")
j("E1656", "code", "excluded", "X-code", "arxiv:2508.03117", reason=
  "Under J reading R1, X-type does not apply: teacher demonstrations are filtered automatically against the known optimum "
  "(arxiv.org/html/2508.03117 'Verifiable Synthetic Data Generation Pipeline'). The Anonymous GitHub link in the paper is "
  "the reference LLM4OR (2025), the cleaned third-party evaluation datasets, not this pipeline's code. S2s's X-code.")
j("E2993", "code", "excluded", "X-code", "arxiv:2607.23124", reason=
  "Under J reading R1, X-type does not hold: S1s's own evidence says the synthesized environments feed RL as well as SFT "
  "(arxiv.org/html/2607.23124 §2-§4). No generator, gold or validation code is public: S2s's X-code.")
j("E4870", "code", "excluded", "X-code", "arxiv:2509.06024", reason=
  "X-type does not apply: LogicTree is introduced and used both for RL and for evaluation (arxiv.org/html/2509.06024 §3.2, "
  "App. B). The stated repository returns 404: S1s's X-code.")
j("E4945", "code", "excluded", "X-code", "arxiv:2505.12717", reason=
  "X-type does not apply: the generated Sudoku and Alphametic puzzles are used for RL with a rule-based reward and for "
  "in-distribution evaluation (arxiv.org/html/2505.12717 §2.4, App. B). No generator is released: S1s's X-code.")


def main():
    out = HERE / "j3-adjudication.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["dedup_group", "issue", "J_decision", "J_exclusion_code", "J_benchmark_id", "J_merged_into",
                    "J_unit", "J_flags", "J_reason"])
        for g in sorted(D):
            w.writerow([g, *D[g]])
    print(f"{len(D)} rows -> {out}")


if __name__ == "__main__":
    main()
