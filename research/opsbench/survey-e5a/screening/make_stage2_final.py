"""Step 4 of PROTOCOL.md section 13: J (adjudicator-1) compares S1 and S2 and writes the final screening.

Reads (all in this folder unless noted):
  stage1.csv, stage1-check.csv          S1's stage-1 decisions and S2's blind check
  stage2-S1.csv, stage2-S2.csv          the two independent stage-2 assessments
  ../search/records.csv                 records per deduplication group
Writes:
  stage2-final.csv                      one row per stage-2 group: both screeners, J's ruling, final id
  prisma-counts-final.json              the counts behind PRISMA.md
  ../sample/eligible.txt                one benchmark id per line (the input of sample/sample.py)
Prints the agreement figures (section 6).

J's rulings are the RULINGS table below. Every ruling cites the evidence J opened; the reasons are
copied into stage2-final.csv. Text only; no network, no heavy computation. Run from anywhere:
    uv run --no-project --python 3.12 python opsbench/survey-e5a/screening/make_stage2_final.py
"""
import csv, json, pathlib
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
SAMPLE = HERE.parent / "sample"


def read(name):
    with open(HERE / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def kappa(c, pos, neg):
    """Cohen's kappa and percent agreement for a 2x2 Counter keyed by (rater1, rater2)."""
    n = sum(c.values())
    po = (c[(pos, pos)] + c[(neg, neg)]) / n
    p1 = (c[(pos, pos)] + c[(pos, neg)]) / n
    p2 = (c[(pos, pos)] + c[(neg, pos)]) / n
    pe = p1 * p2 + (1 - p1) * (1 - p2)
    return n, po, (po - pe) / (1 - pe) if pe < 1 else None


# ---------------------------------------------------------------------------------------------
# J's rulings. Keys are deduplication groups. Fields:
#   d    final decision: "eligible" or "excluded"
#   code exclusion code (section 5), or "" when eligible
#   id   final benchmark id, when the screeners' ids differ or J changes it (else S1's id is kept)
#   into for X-dup: the benchmark id the group is merged under
#   side "S1", "S2" or "both" (whose value J's ruling matches) -- for the log only
#   why  the reason, with the evidence J opened
#   unit unit or family note for sampling
#   i5   "default-1" (I5 rests on the owner's default 1, scorer as gold code) or "unverified"
# ---------------------------------------------------------------------------------------------
R = {}


def rule(g, d, code="", side="", why="", id=None, into=None, unit="", i5=""):
    R[g] = dict(d=d, code=code, side=side, why=why, id=id, into=into, unit=unit, i5=i5)


# A. The 41 stage-2 groups where S1 and S2 disagree on eligible vs excluded.
rule("D0140", "excluded", "X-type", "S2", id="arxiv:2502.20104",
     why="arXiv 2502.20104 §I and §III: FineCops-Ref was introduced in the authors' earlier conference paper; this "
         "journal record proposes Specialist-MLLM methods evaluated on it, so it neither introduces nor is the main "
         "release of the benchmark. The introducing paper (arXiv 2409.14750) was not retrieved, so FineCops-Ref is not "
         "in the frame (section 7).")
rule("D0191", "eligible", side="S2",
     why="GitLab API (2026-10-09): the public project s.kenneweg/TRaVelER holds src/create_events.py, "
         "src/create_questions_gt.py and src/evaluateLLMAnswers.py besides the JSON data; S1's listing stopped at the "
         "first page.", unit="explicit and referential (implicit) categories; the vague category uses survey "
                           "probabilities and fails I3")
rule("D0256", "eligible", side="S2",
     why="The arXiv HTML of 2506.04821 links github.com/wongzhenhao/GameRL (public), which holds per-puzzle "
         "generators (data/*/data_gen.py, data/nonogram/generate.py).")
rule("D0270", "excluded", "X-gold", "S1",
     why="arXiv 2506.09942 §3.1 and App. A: soft constraints (77.7 % of all constraints) are verified by an LLM "
         "(QwQ-32B); only length and keyword constraints get code checks, and they are not a separately reported "
         "split. Most of the grader's rule is an LLM judgement with no generated structure fixing it.")
rule("D0288", "eligible", side="S1", i5="default-1",
     why="arXiv 2506.23139 §3.2: specific queries are instantiated by program from 41 templates over product context "
         "and metadata (I2, template engine). §3.3 'Query Grounding and Answer Generation': answers come from a "
         "structured, query-specific inference over the generated artefacts linked to each query, not from an LLM "
         "(I3). I5 by owner default 1 (public scorer and data, no generator), as in DEVIATIONS item 27.",
     unit="people, artifact and customer search; content-based queries are Likert-judged against a free-text "
          "answer and may fail I3 when families are listed")
rule("D0357", "excluded", "X-gen", "S2",
     why="arXiv 2508.08791 §3.1 and §4: the user inputs, each a question with its answer, are constructed manually "
         "for each scenario; GPT-4o only builds the tool environment around them.")
rule("D0392", "eligible", side="S2", i5="unverified",
     why="arXiv 2509.04059 reproducibility statement: code and generated data at an Anonymous GitHub repository. "
         "Both screeners' stated rule passes such a link without machine verification (S1 applied it to D0205, D0443 "
         "and D0938 but not here).")
rule("D0464", "eligible", side="S2", i5="unverified",
     why="arXiv 2510.03863 §6.1: all code and prompts are in an Anonymous GitHub repository. The GitHub link in the "
         "reproducibility statement returns 404 and the Hugging Face dataset is not public (API, 2026-10-09). Passed "
         "unverified under the same rule as D0392.")
rule("D0478", "excluded", "X-gold", "S2",
     why="arXiv 2510.09275 §2.1 and §4: DyGen adds distractors to seed questions from DxBench, DDXPlus and Dxy and "
         "keeps the seed's original diagnosis as the gold. The gold is a carried-over dataset label, not computed "
         "(S1's own I3 reading excludes such labels).")
rule("D0547", "excluded", "X-interactive", "S1",
     why="arXiv 2511.05867 §3.3: at each MCP call a system log is drawn at random from the pool; 'Test split and "
         "Metrics': the evaluated model generates its chat histories against these servers. New information is "
         "drawn in response to each call, so the agent's information is not fixed when the task is generated.")
rule("D0605", "excluded", "X-interactive", "S1",
     why="arXiv 2512.16553 §3-4: agents search the live web. Section 3 defines static information as fixed when the "
         "task is generated; the live web is not. J applies this to every live-web case (also D0839, D1895, D2014).")
rule("D0635", "eligible", side="S1", i5="default-1",
     why="github.com/FrontierX-Lab/SGVR holds MM-EUREKA/examples/scripts/sgvr_reward.py, which scores each sub-goal "
         "against the stored ground truth; arXiv 2601.05073 §3 says this reward equals the Skeleton Rate metric. It "
         "counts as gold code under owner default 1; the strict reading gives X-code.")
rule("D0639", "eligible", side="S1",
     why="Judged across versions with D0862 (same name, authors and repository gh:bli1/tone-matters; the later paper "
         "arXiv 2604.18803 extends 600 to 800 images and six to eight categories). v1 grades hallucination by human "
         "annotators, but the later version's H-Rate is rule-based against a null gold fixed by construction "
         "(2604.18803 §3.5-3.6), and the repository holds that scorer (evaluation/). J reads 'a changed generator' "
         "(section 4.3) as a replaced generator, not an extension in the same repository; both screeners merged "
         "Reasoning Core (D0752) on the same reading.",
     unit="the H-Rate track of the 800-image release; pin both papers")
rule("D0660", "excluded", "X-gen", "S1",
     why="arXiv 2601.15737 §3.1 and §4: the 250-item test set is a split of lemmas mined from PhysLean; generated "
         "conjectures are 2,608 of 5,541 training items, not most and not a separately reported split.")
rule("D0661", "excluded", "X-gold", "S1",
     why="arXiv 2601.16007 App. A.2: VQA answers are LLM drafts that experts review and revise; App. C's "
         "simulator-based metrics score video generators, which are not language models.")
rule("D0672", "eligible", side="S2",
     why="github.com/fengsxy/ThinkOutofOrder holds data/generate_reasonorderqa.py; its README links and cites arXiv "
         "2601.22035 as its paper.")
rule("D0759", "eligible", side="S1",
     why="arXiv 2603.05578 §2.2 and App. A.3: Level-3 unit tests compare the built tool's output with the recorded "
         "output of the reference tool (key-path F1 plus embedding similarity), so the gold is recorded by program; "
         "the LLM judge is used only at Level 4.", unit="Level 3 (unit tests)")
rule("D0839", "excluded", "X-interactive", "S1",
     why="arXiv 2604.10261 §3-4: agents read live Wikipedia and call live APIs; not fixed when generated (as D0605).")
rule("D0881", "eligible", side="S2", i5="unverified",
     why="arXiv 2605.00817 §1 links anonymous.4open.science/r/arithmetic-procedural-reasoning-FC16 as the code; "
         "passed unverified (as D0392).")
rule("D0896", "eligible", side="S2",
     why="github.com/CrossVideoReasoning/SYNCR (the organisation of the paper's Hugging Face dataset) holds "
         "generate_data.py and per-simulator generators (gh api, 2026-10-09).")
rule("D0901", "excluded", "X-dup", "S1", id="arxiv:2510.16476", into="arxiv:2510.16476",
     why="Forge (arXiv 2605.08905) has the authors, the 10 tasks and the repository of NP-Engine (D0502); the "
         "repository README calls it an update of NP-Engine with new training and more RL algorithms. The generator "
         "is unchanged, so this is a version of arxiv:2510.16476.")
rule("D0938", "excluded", "X-interactive", "S2",
     why="arXiv 2605.17558 §3.3.1: for calls without an exact cache hit, an LLM selects or generates a new tool "
         "output (57.8 % of calls in training, §4); a hidden process produces new information in response to "
         "actions.")
rule("D0977", "excluded", "X-code", "S1",
     why="arXiv 2605.29115 'Dual-use and release': the authors withhold the artefact. Metta-AI/cogame-unixctf "
         "describes itself as an implementation of the paper's mechanics by another organisation, so it is not the "
         "benchmark's generator, gold or validation code.")
rule("D1109", "excluded", "X-gold", "S1",
     why="arXiv 2607.28545 §3-4, App. E and G.1.1: the accepted root causes are GPT-5.4 plausibility marks over "
         "scheduled candidates, symptom rubrics are curated by expert SREs, and reports get a 0-3 score from a "
         "GPT-5.4 judge against those rubrics.")
rule("D1119", "excluded", "X-code", "S2",
     why="github.com/qwerirwq/GST-Bench holds only the project web page (index.html, CSS, JS, sample question files); "
         "no generator, gold or validation code.")
rule("D1150", "excluded", "X-model", "S2",
     why="arXiv 2608.26105 abstract and §4: the suite compares more than 30 image, video and interleaved generators "
         "whose outputs are images or videos, scored by vision scorers; it is a benchmark for visual generation "
         "models, not for language or vision-language models.")
rule("D1180", "excluded", "X-code", "S1",
     why="arXiv 2609.19088 §3.1-3.2: 11 of 12 tasks take their gold from annotator labels (fail I3); Jigsaw Puzzle, "
         "reported separately in Table 2, has a program-computed gold. The public archive (Hugging Face "
         "Cyn7hia-Z/MUSE, code/generate_prompts.py) only renders prompts from finished records; it holds no "
         "generator, gold or validation code.")
rule("D1236", "excluded", "X-interactive", "S1",
     why="Repository README 'Architecture': a FastAPI server 'simulates the environment'; investigate, use_item and "
         "tool_call reveal scenario content only as the agent advances through the DAG, so its information depends "
         "on its actions.")
rule("D1264", "excluded", "X-gold", "S2",
     why="arXiv 2510.27287 §3.3.4 and App. A.1: ground truth is LLM-generated, iteratively refined and human-"
         "validated; §4.3 scores answers with a Prometheus-2 rubric judge (GPT-4, Gemini).")
rule("D1304", "eligible", side="S1",
     why="Repository README 'Overview': make_synthetic_benchmarks.py is one of the four main components and the "
         "generated data ship in data/; the record releases a task generator, which I1 admits. Gold is the computed "
         "product.", unit="the generated multiplication sets")
rule("D1342", "excluded", "X-interactive", "S1",
     why="Repository README 'What the agent sees': during the episode the service runs, synthetic traffic flows, a "
         "collector scrapes metrics every 10 s and cron runs; new evidence appears in response to time and actions.")
rule("D1351", "excluded", "X-interactive", "S2",
     why="Repository README 'Evaluation' note: the offline frame-list metrics are for checkpoint selection; the "
         "benchmark's results come from simulator-in-the-loop evaluation in Habitat.")
rule("D1626", "eligible", side="S2",
     why="Repository README 'The Three Tasks': identify_condition and resolve_blind are single-turn over fixed "
         "generated code; resolve is multi-turn with test feedback (fails I4). server/generator.py and "
         "server/graders.py are public.", unit="identify_condition and resolve_blind; resolve removed (I4)")
rule("D1643", "excluded", "X-gold", "S1", id="arxiv:2604.18543",
     why="Repository README 'Scoring': most tasks mix rule checks with LLM-judge components, 40-60 % of the score; "
         "no separately reported rule-only split.")
rule("D1662", "excluded", "X-gold", "S2",
     why="arXiv 2510.00507 §4 and App. F: document-task reference answers are written by the generating LLM and "
         "scored by F1, ROUGE-L and an LLM judge; the same ruling as J's coding adjudication (DEVIATIONS item 26).")
rule("D1764", "excluded", "X-gen", "S1",
     why="arXiv 2508.07180 §2.1: tasks are real functions mined from recent repositories; only instructions and "
         "property-based tests are generated. A mined collection (as R2E-Gym in the known-item check).")
rule("D1803", "excluded", "X-type", "S1",
     why="Semantic Scholar abstract: a QLoRA fine-tuning method paper that trains and tests on MathTEC-Bench; the "
         "repository README says all data come from MathTEC. The record does not introduce the benchmark.")
rule("D1809", "excluded", "X-gen", "S1",
     why="arXiv 2609.28449 §IV-B2: each instance's test, question, tracing configuration and parser are authored and "
         "curated by the authors; generated variants appear only in the RQ3 experiment.")
rule("D1864", "eligible", side="S1",
     why="github.com/TinyAnts/ClaimPilot (README: reference implementation for the paper) holds "
         "dataset/generate_corpus.py, which builds the corpus from a policy grammar and seed, and the oracle's "
         "ground_truth.json.")
rule("D1934", "eligible", side="S1",
     why="Hugging Face dataset codezakh/NuminaMath-1.5-EFA-Subset (public, not gated, tagged arxiv:2504.09763) holds "
         "the efa_code generator programs, each with sample() and solve methods.")
rule("D2004", "excluded", "X-dup", "S1", into="arxiv:2409.14302",
     why="Semantic Scholar record of arXiv 2409.14302 (DOI 10.48550/arxiv.2409.14302), the same paper as D0074.")

# B. Both excluded, but with different codes. J records the first code that applies, in section 5 order.
rule("D0013", "excluded", "X-model", "S2", why="Releases robot simulation tasks for policy training: a task release, "
     "so not X-type, but not for language models.")
rule("D0040", "excluded", "X-code", "S2", why="Abstract: 'we develop a synthetic benchmark', so I1 holds; no code link "
     "and none found.")
rule("D0099", "excluded", "X-gen", "S1", why="§3.1: hand-picked images; QA proposed by GPT-4o, then reviewed and "
     "corrected one by one by annotators (I2 fails before I3).")
rule("D0139", "excluded", "X-gen", "S1", why="§4.1: knowledge items are a collected and manually reviewed set "
     "(I2 fails before I3).")
rule("D0172", "excluded", "X-gold", "S2", why="§3.4: pass/fail rests on tests written during evaluation and checked "
     "by LLM agents; no fixed program gold (I3 fails before I5).")
rule("D0255", "excluded", "X-gen", "S2", why="§3.2.1 and App. C.2.2: test items are drawn from existing annotated GUI "
     "datasets (I2 fails before I3).")
rule("D0373", "excluded", "X-code", "S1", why="§3.3: answers are read programmatically from the generator's source of "
     "truth (I3 holds; the GPT-4o judge compares with that gold); no generator or validation code public.")
rule("D0422", "excluded", "X-gen", "S1", why="§3 and App. B.1: prompts curated from cultural sources and refined by "
     "annotators (I2 fails before I3).")
rule("D0862", "excluded", "X-dup", "S1", into="arxiv:2601.06460", why="The 800-image version of Ghost-100; merged "
     "under arxiv:2601.06460 (see D0639).")
rule("D1186", "excluded", "X-code", "S2", why="§2.2: the privacy family is a template fill of planted PII, so I2-I4 "
     "hold for that family; no code found.")
rule("D1196", "excluded", "X-gen", "S1", why="§3.1-3.3: existing QA data translated and synthesised to speech "
     "(I2 fails before I3).")
rule("D1242", "excluded", "X-gen", "S2", why="README: a tool that makes surface reformulations of existing datasets; "
     "it is a task generator (I1), but the tasks are rewrites of curated items (I2).")
rule("D1340", "excluded", "X-type", "S1", id="gh:envcommons/reasoninggym", why="README: a third-party environment "
     "wrapper around the reasoning-gym package; not the main release of Reasoning Gym, and no record in the frame "
     "introduces Reasoning Gym, so it cannot be merged (X-dup) under it.")
rule("D1343", "excluded", "X-gen", "S2", why="arXiv 2511.17729 §3: 'a curated suite of 28 multimodal MCP tasks', each "
     "with a human instruction fixing intent and tools (I2 fails before I4).")
rule("D1381", "excluded", "X-type", "S1", why="README: an evaluation harness shown on two case-study repositories; no "
     "released task set.")
rule("D1400", "excluded", "X-model", "S2", id="doi:10.1016/j.dib.2026.112586", why="README: the systems evaluated are "
     "de-identification tools (baseline Amazon Comprehend Medical), not language models (I1 before I3).")
rule("D1427", "excluded", "X-gen", "S2", why="scripts/generate_dataset.py samples and formats hand-written sentence "
     "banks (I2).")
rule("D1498", "excluded", "X-gold", "S2", why="README 'Data Synthesis Method': a task-generation framework (I1 holds); "
     "answers are LLM-written from collected observations (I3).")
rule("D1622", "excluded", "X-dup", "S1", into="arxiv:2608.26105", why="GitHub record of VBVR-Pro (D1150); merged.")
rule("D1822", "excluded", "X-gen", "S2", why="§III-A: actions are predicted on an existing offline dataset of "
     "recorded Procgen trajectories; this release has no generator (I2 before I3).")
rule("D1895", "excluded", "X-interactive", "S1", why="§4.1: agents search and browse the live web (as D0605).")
rule("D1939", "excluded", "X-dup", "S1", into="arxiv:2510.21244", why="Same arXiv paper as D0514, excluded at stage 1 "
     "(X-interactive).")
rule("D1947", "excluded", "X-gen", "S2", why="§3: LLM agents rewrite the context of seed problems and keep their logic, "
     "tests and canonical solutions (I2 before I3).")
rule("D1953", "excluded", "X-code", "S1", why="Abstract only (full text closed): I3 cannot be settled from it; no code "
     "found.")
rule("D1954", "excluded", "X-type", "S1", why="Abstract: a tutoring-system study; the 200 tasks are an internal "
     "evaluation set with no stated release.")
rule("D2013", "excluded", "X-type", "S1", why="Publication page: synthetic tasks serve to sample teacher trajectories "
     "for supervised training, not verifiable-reward training; evaluation uses MLGym.")
rule("D2014", "excluded", "X-interactive", "S1", why="§3.1: the answer is chosen first from the source content "
     "(I3 holds); §4.1: tasks need live web search and browsing (I4).")

# C. Both eligible with different ids: section 4.3 gives the arXiv paper that introduces the benchmark.
for g, bid, src in [("D1329", "arxiv:2605.19769", "README links arXiv 2605.19769"),
                    ("D1389", "arxiv:2606.13020", "README links arXiv 2606.13020"),
                    ("D1424", "arxiv:2605.21748", "README links arXiv 2605.21748"),
                    ("D1425", "arxiv:2606.03461", "README links arXiv 2606.03461"),
                    ("D1645", "arxiv:2605.25624", "README links arXiv 2605.25624"),
                    ("D1651", "arxiv:2506.02648", "arXiv API: 2506.02648 is the DRE paper (dynamic reasoning "
                                                  "evaluation), v1 2025-06-03")]:
    rule(g, "eligible", side="S1", id=bid, why=f"Benchmark id (section 4.3): {src}.")
rule("D1346", "eligible", side="S2", id="arxiv:2306.01069",
     why="Owner default 5: TimelineQA is arXiv 2306.01069 (arXiv API: 'TimelineQA: A Benchmark for Question "
         "Answering over Timelines'); 2306.01061 is the PostText paper.")
# Both excluded with different ids and the same code (D0752, D1241, D1526, D1546): S1's id is kept; the id of an
# excluded benchmark does not enter the sampling frame.

# D. The seven groups S2 included in its blind stage-1 check against S1's exclusion (section 6). S2 assessed
#    them at stage 2 and excluded all seven; S1 did not assess them at stage 2. Both screeners exclude.
ADDITIONS = {"D0596", "D0999", "D1115", "D1149", "D1439", "D1665", "D1694"}

# I5 flags carried for groups both screeners found eligible (S2's notes, owner default 1; DEVIATIONS 27, 33).
DEFAULT1_AGREED = {"D0168", "D0273", "D0305", "D0610", "D0845", "D0908", "D0986", "D1290", "D1348"}
UNVERIFIED_AGREED = {"D0443"}


def main():
    s1_stage1 = read("stage1.csv")
    check = read("stage1-check.csv")
    a = {r["dedup_group"]: r for r in read("stage2-S1.csv")}
    b = {r["dedup_group"]: r for r in read("stage2-S2.csv")}
    with open(HERE.parent / "search" / "records.csv", encoding="utf-8", newline="") as f:
        recs_per_group = Counter(r["dedup_group"] for r in csv.DictReader(f))

    # Stage-1 check agreement: include or unsure against exclude, over the 248 checked records.
    s1rec = {r["record_id"]: r for r in s1_stage1}
    c1 = Counter()
    for r in check:
        x = "in" if s1rec[r["record_id"]]["S1_decision"] in ("include", "unsure") else "ex"
        y = "in" if r["S2_decision"] in ("include", "unsure") else "ex"
        c1[(x, y)] += 1
    n1, po1, k1 = kappa(c1, "in", "ex")

    # Stage-2 agreement before adjudication: eligible against excluded, over groups both assessed.
    c2 = Counter()
    for g in a:
        x = "el" if a[g]["S1_decision"] == "eligible" else "ex"
        y = "el" if b[g]["S2_decision"] == "eligible" else "ex"
        c2[(x, y)] += 1
    n2, po2, k2 = kappa(c2, "el", "ex")

    rows = []
    for g in sorted(set(a) | set(b)):
        x, y = a.get(g), b[g]
        s1d = x["S1_decision"] if x else "excluded at stage 1"
        s1c = x["S1_exclusion_code"] if x else next(r["S1_exclusion_code"] for r in s1_stage1 if r["dedup_group"] == g)
        s2d, s2c = y["S2_decision"], y["S2_exclusion_code"]
        ru = R.get(g)
        if g in ADDITIONS:
            agree = "S2 only at stage 2 (check addition)"
            fd, fc, by = "excluded", s2c, "both exclude (S1 at stage 1, S2 at stage 2)"
            bid, why, side, into, unit, i5 = y["benchmark_id"], "S1 excluded at stage 1; S2 assessed the paper at " \
                "stage 2 and excluded it; S2's stage-2 code is kept.", "S2", "", "", ""
        else:
            agree = "agree" if (s1d == "eligible") == (s2d == "eligible") else "disagree"
            if ru:
                fd, fc = ru["d"], ru["code"]
                by = "J" if agree == "disagree" else ("J (code)" if s1c != s2c else "J (id)")
                bid = ru["id"] or x["benchmark_id"]
                why, side, into, unit, i5 = ru["why"], ru["side"], ru["into"] or "", ru["unit"], ru["i5"]
            else:
                assert agree == "agree" and s1c == s2c, g
                fd, fc, by = s1d, s1c, "agreed"
                bid = x["benchmark_id"]
                why, side, into, unit, i5 = "", "", "", "", ""
                if fc == "X-dup":
                    into = x["benchmark_id"]
            if fd == "eligible" and not i5:
                i5 = "default-1" if g in DEFAULT1_AGREED else ("unverified" if g in UNVERIFIED_AGREED else "")
        name = (x or y)["name"]
        rows.append({
            "dedup_group": g, "record_ids": y["record_ids"], "n_records": recs_per_group[g],
            "route": y["route"], "name": name,
            "S1_decision": s1d, "S1_code": s1c, "S2_decision": s2d, "S2_code": s2c,
            "S1_benchmark_id": x["benchmark_id"] if x else "", "S2_benchmark_id": y["benchmark_id"],
            "outcome_agreement": agree, "final_decision": fd, "final_code": fc,
            "benchmark_id": bid, "merged_into": into, "decided_by": by, "J_matches": side,
            "I5_note": i5, "unit_note": unit, "J_reason": why,
            "S1_notes": x["notes"] if x else "",
        })

    # Benchmarks: X-dup groups merge into another benchmark; OutboundEval's twin was excluded at stage 1, so it
    # counts once here, as in S1's PRISMA (reason X-dup).
    ids_in_stage2 = {r["benchmark_id"] for r in rows if r["final_code"] != "X-dup"}
    bench = {}
    for r in rows:
        if r["final_code"] == "X-dup" and r["merged_into"] in ids_in_stage2:
            continue
        key = r["merged_into"] if r["final_code"] == "X-dup" else r["benchmark_id"]
        prev = bench.get(key)
        assert prev is None or prev == (r["final_decision"], r["final_code"]), (key, prev, r["dedup_group"])
        bench[key] = (r["final_decision"], r["final_code"])
    eligible = sorted(k for k, v in bench.items() if v[0] == "eligible")
    assert len(eligible) == len(set(eligible))
    excl = Counter(v[1] for v in bench.values() if v[0] == "excluded")

    cols = list(rows[0])
    with open(HERE / "stage2-final.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(SAMPLE / "eligible.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(eligible) + "\n")

    elig_rows = [r for r in rows if r["final_decision"] == "eligible"]
    counts = {
        "stage1_check": {"records": n1, "agree": c1[("in", "in")] + c1[("ex", "ex")],
                         "percent_agreement": round(100 * po1, 1), "kappa": round(k1, 3),
                         "table_S1_x_S2": {f"S1 {p} / S2 {q}": c1[(p, q)] for p in ("in", "ex") for q in ("in", "ex")},
                         "S2_include_S1_exclude_sent_to_stage2": sorted(ADDITIONS)},
        "stage2_agreement_before_adjudication": {
            "groups_assessed_by_both": n2, "agree": c2[("el", "el")] + c2[("ex", "ex")],
            "percent_agreement": round(100 * po2, 1), "kappa": round(k2, 3),
            "table_S1_x_S2": {f"S1 {p} / S2 {q}": c2[(p, q)] for p in ("el", "ex") for q in ("el", "ex")},
            "both_excluded_with_different_codes": sum(1 for r in rows if r["outcome_agreement"] == "agree"
                                                       and r["S1_decision"] == "excluded"
                                                       and r["S1_code"] != r["S2_code"])},
        "stage2_groups": len(rows), "stage2_records": sum(r["n_records"] for r in rows),
        "stage2_groups_final": dict(Counter(r["final_decision"] for r in rows)),
        "stage2_groups_excluded_by_code": dict(Counter(r["final_code"] for r in rows if r["final_code"])),
        "J_rulings_on_disagreements": {
            "groups": sum(1 for r in rows if r["outcome_agreement"] == "disagree"),
            "matches_S1": sum(1 for r in rows if r["outcome_agreement"] == "disagree" and r["J_matches"] == "S1"),
            "matches_S2": sum(1 for r in rows if r["outcome_agreement"] == "disagree" and r["J_matches"] == "S2"),
            "eligible_after_J": sum(1 for r in rows if r["outcome_agreement"] == "disagree"
                                    and r["final_decision"] == "eligible")},
        "benchmarks_assessed": len(bench),
        "benchmarks_excluded_by_reason": dict(sorted(excl.items(), key=lambda kv: -kv[1])),
        "benchmarks_eligible": len(eligible),
        "eligible_I5_default1": sorted(r["benchmark_id"] for r in elig_rows if r["I5_note"] == "default-1"),
        "eligible_I5_unverified": sorted(r["benchmark_id"] for r in elig_rows if r["I5_note"] == "unverified"),
    }
    with open(HERE / "prisma-counts-final.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(counts, f, indent=2)
        f.write("\n")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
