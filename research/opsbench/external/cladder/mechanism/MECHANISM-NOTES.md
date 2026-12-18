# Why CLadder's answer key disagrees with exact computation on graphs with loops

> **Copy note (integration, 2026-10-08).** Copied from `D:/worldparts-data/external/cladder-work/mechanism/`; only this note was added. The sha256 of every script here matches `results.json`. Paths inside the scripts still point to that D: folder, where `out/values.jsonl` (8 MB) stays. Scripts `09_` to `12_` and `../lib_prompt_check.py` were added by the integration, which re-ran the core check and extended it to the prompt numbers and the witnesses; see `../BUILD-NOTES.md`, D12. One count differs slightly: section 5 reports 270 v1.5 items whose printed percent changes under exact inference, counting only the first candidate model of each item; counting every candidate gives 271 (item 2535 has two candidates; `../lib_prompt_check.py`).
>
> **Addendum (final review, 2026-10-08).** Its "only cross the 0.005 cut" class (8 v1.5 flips) includes 4 flips whose sign also changes; see `../BUILD-NOTES.md`.

**Date:** 2026-10-08. **Status:** development finding. No sealed data was opened.

**Verdict: CONFIRMED.** The answer key was produced by loopy belief propagation (BP), which is approximate on graphs with loops. CLadder's own code, run with the pinned library (pomegranate 0.14.8), reproduces every stored key value **bit for bit**, on graphs with and without loops. Exact enumeration matches the key only where BP is exact.

- **Environment:** Python 3.9.25, pomegranate 0.14.8, numpy 1.26.4.
- **CLadder:** commit 3d2d1169.
- **Inputs:** `data/cladder-v1-meta-models.json`, `data/cladder-v1-questions.json` and `full_v1.5_default.csv`. Their hashes are in `results.json`.
- **Provenance:** every number below comes from the scripts in `scripts/`. Logs are in `out/`.

## 1. How a released meta-model becomes a stored answer value

All paths are in `D:/worldparts-data/external/cladder-repo/causalbenchmark/`.

1. **Building the model.**
   - `generator.py:321` builds the model with `builder.generate_scm`. For the "difficulty" and "random" builders, that call is `ParameterBuilder.generate_scm_example` (`graphs/builders.py:110-117`), which runs `graph_type(params=...)`.
   - `BayesNet.__init__` (`graphs/bayes.py:555-559`) assigns the parameters by variable name.
   - `generator.py:336` releases them as `params`.
2. **The stored values.**
   - **Per model:** `generator.py:339-348` stores the `groundtruth` block: `model.ate('X')['Y']`, `ett`, `nde`, `nie`, `marginals(X=1)`, `marginals(X=0)` and `marginals()`.
   - **Per question:** `generator.py:352-354` calls each query's `generate_questions`. That call stores `meta.groundtruth`:
     - ate: `interventional.py:125`;
     - ett: `ett.py:104`;
     - nde and nie: `mediators.py:65`;
     - marginal: `associative.py:109`;
     - correlation: `associative.py:244-258`.
   - These go through `ate_bounds` and the other bound methods (`graphs/base.py:249-268`) to `full_*_bounds` (`bayes.py:423-454`), which return point values.
3. **The definitions,** in `graphs/bayes.py`:
   - ate: 351-355;
   - ett: 358-363, using `counterfactual` at 333-348;
   - nde: 388-402;
   - nie: 405-418.
   - Each is built from `interventional` (326-330). That calls `intervene` (458-463), which replaces the intervened mechanism with an independent Bernoulli (`IndependentBernoullis`, 590-592), and then `marginals`.
4. **The single inference call.**
   - `marginals` (`bayes.py:320-324`) runs `net = self.as_pom()` and then `net.predict_proba(conditions)` at **line 322**, with the library's default settings.
   - `as_pom` (`bayes.py:257-275`) builds a `pg.BayesianNetwork` (line 267) from the conditional tables (246-254) and calls `bake()`.
   - **Exceptions:** `probability` (`bayes.py:295-304`, used by the correlation query) multiplies the tables of complete assignments, so it is exact.
   - The numbers shown in prompts come from `distribution` (`bayes.py:307-316`), which also calls `marginals`. See section 5.

**What pomegranate 0.14.8 does.** Paths are in `.venv/Lib/site-packages/pomegranate/`.
- **`BayesianNetwork.bake`** (`BayesianNetwork.pyx:272-346`):
  - builds a `FactorGraph` (293);
  - adds one variable node per variable, starting from a uniform distribution (310);
  - adds one factor node per conditional table (319).
- **`BayesianNetwork.predict_proba`** (line 555) has `max_iterations=100` by default. Its docstring (559) calls the method "loopy belief propagation", an approximate algorithm. It hands a dict of evidence to `self.graph.predict_proba(X, max_iterations)` (625-626).
- **`FactorGraph.predict_proba`** (`FactorGraph.pyx:193-391`) clamps the observed variables (231-240), then runs the "flooding message schedule" (276), as follows.
  - Factor-to-variable messages come from `JointProbabilityTable.marginal` (310).
  - After each sweep, every belief is compared with the previous sweep's (326). `DiscreteDistribution.equals` (`DiscreteDistribution.pyx:117-149`) does this on log-probabilities rounded to 12 decimals (132).
  - The loop stops when nothing changes (330) or at `max_iterations` (335).
- **Floating-point noise.** `DiscreteDistribution.__mul__` adds machine epsilon to each factor (`eps`, line 25; used at line 94). This explains the differences of about 1e-16 on graphs without loops.

**The labelling rule** (re-implemented in `scripts/cl_common.py: label`; `queries/base.py:98` maps -1/0/1 to no/unknown/yes):

| Query type | Answer "yes" when | Code |
|---|---|---|
| ate, nde, nie | the value is at least 0.005 in absolute size **and** its sign matches the question's direction | ate: `interventional.py:127-136`; nde, nie: `mediators.py:67-73` |
| ett | same 0.005 cut, but the sign is inverted, because the question asks about the counterfactual | `ett.py:106-115` |
| marginal | P(Y=1) is above 0.5, matching the direction | `associative.py:111-120` |
| correlation | same as ate | `associative.py:260-268` |
| exp_away | the sign matches; there is **no** 0.005 cut | `associative.py:443-449` |

The marginal rule has a quirk: the 0.005 cut is applied to P(Y=1) itself (117), not to its distance from 0.5.

**Check of the rule.** Applied to the stored per-question values, the rule reproduces all 7,272 stored answers of the numeric questions in `cladder-v1-questions.json`.

## 2. Recomputation

| Source | What was computed | Script |
|---|---|---|
| **POM** | Each of the 6,440 released Bernoulli meta-models, rebuilt with CLadder's own classes (`create_graph(graph_id, params=released)`), checking that variables, parent order, parameters and the structure string all match. Then CLadder's own `ate`, `ett`, `nde`, `nie`, `marginals` and `probability`. **No replica was needed.** | `02_recompute.py` |
| **EXACT** | An independent enumerator over all 2^n joint states, in exact rational arithmetic (`fractions.Fraction`). It implements the **same definitions** as `bayes.py`; only the inference differs. | `cl_common.py: ExactModel` |
| **KEY** | The meta-model `groundtruth` block, and the per-question `meta.groundtruth` in `cladder-v1-questions.json`. | `03_analyze.py` |

**The v1.5 development file has no model ids and no stored values.** Its numeric items were mapped to meta-models by `05_v15_items.py`, using CLadder's own rendering of the shown percentages, the same story, graph and background, and the printed key value as a prefilter.
- **Coverage:** all 6,794 items were mapped; 0 were unmapped.
- **Check of the mapping:** for every item, the mapped key value under the generator's rule gives the CSV label.

## 3. Results per graph type

**Meta-model level:** all 6,440 Bernoulli models, every value in the `groundtruth` block.

| Graph | Loops | Models | Values | POM = KEY bit-identical | Max \|POM − KEY\| | Max \|EXACT − KEY\| | Median \|EXACT − KEY\| | Models with any \|EXACT − KEY\| ≥ 0.005 |
|---|---|---|---|---|---|---|---|---|
| chain | no | 560 | 5,040 | 5,040 | 0 | 8.9e-16 | 1.4e-16 | 0 |
| fork | no | 680 | 6,120 | 6,120 | 0 | 8.9e-16 | 1.1e-16 | 0 |
| collision | no | 680 | 6,120 | 6,120 | 0 | 4.4e-16 | 1.7e-16 | 0 |
| confounding | yes | 680 | 6,120 | 6,120 | 0 | 0.234 | 1.3e-16 | 293 |
| mediation | yes | 920 | 8,280 | 8,280 | 0 | 0.162 | 1.7e-16 | 305 |
| IV | yes | 800 | 8,000 | 8,000 | 0 | 0.141 | 1.7e-16 | 182 |
| arrowhead | yes | 920 | 9,200 | 9,200 | 0 | 0.216 | 5.3e-4 | 370 |
| frontdoor | yes | 320 | 3,200 | 3,200 | 0 | 0.127 | 1.2e-16 | 78 |
| diamond | yes | 560 | 5,600 | 5,600 | 0 | 0.109 | 1.7e-16 | 112 |
| diamondcut | yes | 320 | 3,200 | 3,200 | 0 | 0.112 | 1.7e-16 | 83 |

Medians are near zero because most stored quantities are exact even on graphs with loops.

**Which quantities are affected.** Only those whose evidence or intervention leaves a loop open.

| Graphs | Affected quantities | Max \|EXACT − KEY\| | Median \|EXACT − KEY\| |
|---|---|---|---|
| confounding, mediation, IV, frontdoor, diamond, diamondcut | **P(Y=1) only** | 0.109–0.234 | 0.0012–0.0038 |
| arrowhead | ATE, ETT, NDE, NIE, P(Y \| X=x) and P(Y=1). Here the V2–V3–Y loop stays open even when X is set or observed. | 0.199–0.216 | 0.0011–0.0021 |

On every graph, all other stored quantities match exact enumeration to 1.7e-15 or better.

**v1 questions, item level:** every numeric question with a stored value. On the 7 graph types with loops, that is 5,484 items. The 1,788 items on the 3 loop-free types are the controls.

| Graph | Items | POM = KEY bit-identical | Max \|EXACT − KEY\| | Median \|EXACT − KEY\| | Label flips |
|---|---|---|---|---|---|
| chain | 780 | 780 | 5.6e-14 | 1.4e-16 | 0 |
| fork | 672 | 672 | 2.5e-12 | 1.7e-16 | 0 |
| collision | 336 | 336 | 2.4e-15 | 1.7e-16 | 0 |
| confounding | 672 | 672 | 0.234 | 3.3e-16 | 9 |
| mediation | 1,152 | 1,152 | 0.155 | 2.2e-16 | 12 |
| IV | 540 | 540 | 0.097 | 4.4e-16 | 10 |
| arrowhead | 1,152 | 1,152 | 0.206 | 3.7e-3 | 47 |
| frontdoor | 660 | 660 | 0.063 | 2.0e-16 | 4 |
| diamond | 780 | 780 | 0.109 | 2.8e-16 | 2 |
| diamondcut | 528 | 528 | 0.112 | 3.3e-16 | 1 |

The differences of up to 2.5e-12 on loop-free graphs are float rounding in the correlation formula.

**Comparison with the scoping probe.** These figures cover the whole meta-model file. They are larger than the scoping probe's (max about 0.10; 16–166 models per graph type), which was computed over a different, smaller set. For the full file, use these.

## 4. Label flips under the generator's own rule

A flip is an item whose label computed from the EXACT value differs from the key's label.

| Data set | Graphs with loops | Loop-free graphs | Threshold-free flips (sign, or the side of 0.5) | Flips that only cross the 0.005 cut |
|---|---|---|---|---|
| **v1.5 development file** (CSV) | **38 of 5,214** numeric items | 0 of 1,580 | 30 | 8 |
| v1 questions file | 85 of 5,484 | 0 of 1,788 | 71 | 14 |

**v1.5 flips by graph and query type:**

| Graph | Query type | Flips |
|---|---|---|
| arrowhead | nie | 10 |
| arrowhead | nde | 4 |
| arrowhead | ett | 1 |
| arrowhead | marginal | 1 |
| confounding | marginal | 7 |
| frontdoor | marginal | 6 |
| mediation | marginal | 5 |
| diamondcut | marginal | 2 |
| IV | marginal | 1 |
| diamond | marginal | 1 |

The item ids and values are in `results.json` (`v15_items.flips`).

**Every possible question** (every model, every query type asked on its graph, both treated variants, both directions; see `model_level_label_flips`):

| Graph | Query type | Flips | Of |
|---|---|---|---|
| confounding | marginal | 46 | 1,360 |
| mediation | marginal | 40 | 1,840 |
| IV | marginal | 32 | 1,600 |
| arrowhead | ate | 48 | 3,680 |
| arrowhead | ett | 48 | 3,680 |
| arrowhead | nde | 36 | 1,840 |
| arrowhead | nie | 87 | 1,840 |
| arrowhead | marginal | 32 | 1,840 |
| frontdoor | marginal | 16 | 640 |
| diamond | marginal | 6 | 1,120 |
| diamondcut | marginal | 6 | 640 |

Everything else: 0.

## 5. Mechanism checks

- **Bit-identical reproduction.** CLadder's own code with pomegranate 0.14.8 gives exactly the stored value for all 60,880 meta-model values and all 7,272 per-question values. That is |POM − KEY| = 0, not merely below 1e-15, on graphs with loops too.
- **A closed form without pomegranate** (`06_closed_form.py`).
  - **Why one exists.** With no evidence, every message a factor sends up to a parent is uniform. BP then reduces to a forward pass that treats each node's parents as **independent**.
  - **What it reproduces.** This one-line formula gives the key's P(V=1), ATE, NDE and NIE on all 10 graph types to 1.3e-15 or better, including arrowhead.
  - **Why the key is off.** That independence assumption is exactly what is wrong on graphs with loops, where two parents share an ancestor.
- **Iteration settings** (`04_iterations.py`; a stratified sample of 60 models per graph type with loops and 20 per loop-free type; `max_iterations` = 1, 2, 3, 4, 5, 10, 20, 100, 1000):
  - **Loop-free graphs:** BP reaches the exact values (about 1e-16) after 2–3 iterations.
  - **Graphs with loops:** BP reaches a fixed point after 4 iterations (frontdoor: 5). From there the values are bit-identical to the key up to 1000 iterations. They never move towards the exact values. Fewer iterations are worse; for example, mean \|value − exact\| at 1, 2 and ≥3 iterations was 0.112, 0.0021 and 0.0012 on confounding.
  - **No setting helps.** Iterations cannot fix this, because the error is the BP fixed point itself.
- **Side finding: some prompt numbers are BP values too** (`08_shown_terms.py`). The prompt percentages come from `distribution`, so they are BP outputs. On IV, P(Y | V2) is shown for ATE items; on arrowhead, P(Y | X) is shown for ATE, ETT and marginal items. Neither is exact. In the v1.5 file, 270 items show at least one whole percent that exact inference would render differently: 72 IV items and 198 arrowhead items.
  - **Which terms.** Of the 131 shown terms checked on all models with loops, only 8 differ from exact enumeration (more than 1e-12): the two P(Y=1 | V2=v) on IV, and the two P(Y=1 | X=x) on arrowhead.
  - **How far.** The maximum difference is 0.187–0.206.
  - **How often the displayed number changes.** The whole percent shown changes on 250–271 of 800 IV models and 259–263 of 920 arrowhead models, depending on the term.
  - **Where this lands.** On IV, the ATE key itself is exact, because it is computed by intervention. The prompt, however, shows BP-rounded P(Y | V2), which the worked solution then plugs into the instrumental-variable formula.

## 6. Limits

- **The exact enumerator follows CLadder's own definitions.** Examples are ETT through independent per-source posteriors, and NDE and NIE through mediator marginals used as soft interventions. Whether those definitions match the textbook ones (an open question on arrowhead, for example) is a separate question, not tested here.
- **Deterministic models are not covered.** The 624 deterministic meta-models and the det-counterfactual items were not examined.
- **The v1.5 mapping uses the key side only:** the rendered prompt numbers and the printed key value, never the exact values.
  - **Unique matches:** 6,741 of the 6,794 items matched a single model and treated variant. For those, the key label reproducing the CSV label is a real check, and it held for every one.
  - **Several matches:** 53 items matched several models or variants. For all of them, every candidate gave the CSV label and the same exact label. The CSV label was therefore never needed to choose.

## Files

- `scripts/cl_common.py`: the rebuild through CLadder's classes, the iteration-setting patch, the exact enumerator and the labelling rule.
- `scripts/00_explore.py` and `scripts/01_smoke.py`: structure check and smoke test.
- `scripts/02_recompute.py`: produces `out/values.jsonl` (KEY, POM and EXACT for every model).
- `scripts/03_analyze.py`: produces `out/analysis.json`.
- `scripts/04_iterations.py`: produces `out/iterations.json`.
- `scripts/05_v15_items.py`: produces `out/v15_items_all.json`.
- `scripts/06_closed_form.py`: produces `out/closed_form.json`.
- `scripts/07_results.py`: produces `results.json`.
- `scripts/08_shown_terms.py`: produces `out/shown_terms.json`.
- `out/*.log`: the console output of each run.
