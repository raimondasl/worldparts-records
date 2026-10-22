# An outside check that our identifiability test does not over-flag: what a benchmark must have (preparation, 2026-10-12)

**What this is.** The owner approved, on 2026-10-12, a search after the credit reset for an outside benchmark. Its purpose is to show that our test (two witnesses that print the same numbers but give different answers) finds nothing on items whose answers really are fixed by what is shown. This note fixes the selection criteria **before** the search, so the search cannot be steered by what is found.

**It is not a blocker.** The CLadder result stands on its own checks. This check adds independence for reviewers.

## 1. What we already have, and what is missing

| Check | What it rules out | What it does not |
|---|---|---|
| Internal: question types that are identified give 0 C1 (CLadder confirmatory: 0) | A test that flags whatever it sees | It runs on the same generator, and the same reading, as the main finding |
| Internal: graphs without loops give 0 C2 (0 of 3,311) | Over-flagging of wrong keys | Same as above |
| Corr2Cause (0 certificates on 1,162 items) | Code faults: its answers depend only on the premise, by construction | It is from the same research group as CLadder, and its form (graph statements, not printed probabilities) is far from CLadder's |
| **Missing** | An over-flag on a **different** generator, in CLadder's form (printed probabilities, a stated graph, a graded yes/no or numeric answer), where answers are provably fixed | |

## 2. Criteria

**Must have.** A candidate that fails any of these is out.

1. **A declared space.** The task states its model family: the causal graph, and what kind of variables and quantities are involved. Without it, a flag is class C and tells us nothing (`paper/VALIDITY-FRAMEWORK.md`).
2. **Answers provably fixed by what is shown,** established **without our test**. Either:
   - the benchmark computes each answer only from the quantities it prints; or
   - each item's query is identified by a known result (for example, back-door or front-door adjustment with every needed probability printed).

   Only then is a zero informative, and any certificate a real over-flag.
3. **The printing and grading rules are stated or recoverable:** the precision of printed numbers (rounding), the answer format, and any cut or tolerance. Otherwise rounding cases cannot be told apart from over-flags.
4. **Independent of us and of the CLadder group.** Built by others, not with our test in mind.
5. **Public and pinned:** a fixed revision, no sign-in, and a licence that allows research use. A download needs the owner's approval first.
6. **Our test applies without new modelling.** A small adapter maps an item onto our model (graph, binary variables, printed probabilities, question). The adapter is written, tested on a few items, and frozen before the run. It lives outside the frozen CLadder folder and imports the frozen code read-only.
7. **Enough items.** With 0 flags among n items, the 95 % upper bound on the over-flag rate is about 3/n. So n ≥ 300 gives about 1 % or less.

**Good to have.**
- **Items near the answer's threshold.** They test that we do not flag more than the printed precision allows.
- **Queries identified only through a formula** (an adjustment), not through a printed quantity. They test that our test recognises identification.
- **Released hidden models.** They would also allow a class-B check of the keys, reported separately.

**Out:**
- benchmarks without a declared space;
- free-text answers judged by a model;
- answers that depend on world knowledge;
- anything whose items we have already seen.

## 3. The run (to pre-register once a candidate is chosen)

**Fixed beforehand:**
- the candidate and its revision;
- the adapter and its tests;
- the sample: all eligible items, or a stated random sample with its seed;
- the prediction: **0 certificates**;
- what a certificate triggers:
  - look for a code fault or a misread contract;
  - report it either way;
  - never drop it.

**Settings:**
- the same criterion as the CLadder confirmatory run: two verified witnesses, both readings where they apply, the benchmark's own settings where it states them;
- one process, idle priority.

**Reporting:**
- n, certificates (expected 0) and the 95 % upper bound on the over-flag rate;
- what the adapter could not parse;
- items whose key disagrees with the shown numbers, reported as a description (class B), not as over-flags.

## 4. Where to look (after the reset; nothing checked yet)

**Causal-reasoning question sets with printed probabilities and a stated graph.** Names to screen against section 2, none of them verified yet: CaLM, CLEAR, and other causal-inference QA sets that print numbers.
- Some may reuse CLadder's generator or items. That fails criterion 4.

**A fallback, if nothing passes:**
- items generated with a third-party identification library, which says which queries are identified and computes them;
- printed with stated rounding.

It is less independent: we would build the items. But the "fixed" label would come from that library, not from our code. Report it as such.

**The search is light:** reading descriptions and papers, no downloads. The owner approves any download.
