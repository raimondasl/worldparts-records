# Corr2Cause: why 33 labels differ from our reading (2026-11-08)

**What this is.** A dated note, added after the results. It is the look that the CLadder confirmatory record left open (`RUN-CONFIRM.md`, choice 8; `RESULTS-CONFIRM-2026-10-12.md`, "descriptive only"). Neither of those files is edited. The control's result does not change: 0 certificates among 1,162 items, because a certificate compares answers recomputed from the premise. It is not an H3b analysis. H3b's amendment 4, item 8 (`paper/AMENDMENTS-H3B.md`) lists it because the paper's Appendix C.9 changes.

**What was done.** On 2026-11-08, before that amendment's merge, a read-only agent of the owner's session recomputed the frozen reading on `test.csv` and `dev.csv` (their hashes match the pins) with `control_corr2cause.py` loaded unchanged. It grouped the mismatches. It rebuilt the authors' generator logic in Python, with switches for the lookup direction and a loop bug, and compared all four settings with every label. One worker, under a minute of CPU.

**What it read.** The two pinned files and the frozen script. It also read, by read-only web fetches beyond the listed local sources, the authors' public `code/data_gen.cpp` and `code/data_verbalize.py`, the paper as HTML, and four public issues of their repository. The fetch tool summarises, so the authors' definitions rest on a summary. The exact match below is what backs the account of the code. In the review of this note, on 2026-11-08, the owner's session also read, through GitHub's public interface and without a summariser, open pull requests 6, 7 and 8 of that repository and the comments on issues 5 and 9. That came after the counts and the grouping above. `train.csv` is not on this PC, so only test and development were checked.

**The counts.** Test: 33 of 1,162, from 15 of the 21 premises. Development: 37 of 1,076, from 11 of the 22 premises. All have 4 to 6 variables.
- **A wrong lookup over renamed graphs:** 17 test, 27 development. The generator stores one graph per shape and a renaming for each copy. To read a fact about a renamed copy it must apply the renaming backwards, and it applies it forwards. These labels are wrong under any reading of the definitions, as far as we read them.
- **A broader relation than the definitions as we read them:** 16 test, 10 development. Colliders tested as any shared descendant: 9 and 9. "But not a direct one" with a direct arrow: 6 and 1. A confounder tested through a chain: 1 and 0.

**The decisive check.** The rebuild reproduces all 2,238 labels, with 0 disagreements. With only the lookup corrected, 18 test and 28 development labels differ from the published ones.

**Whose error.** None of the 33 is a misreading of ours. All trace to the generator's code. The 16 depart from the definitions as we read them. Someone could treat the code as the definition, so they are not called simply errors. The words "common effect" and "common cause" could cover 10 of the 16 if those definitions are ignored.

**One place where our reading is looser than the authors' paper.** For "causes something else which causes", the frozen reading allows a direct arrow as well. A strict reading of their section 3.5, as we read it, would add 12 test and 3 development disagreements. The frozen reading stays.

**What was already known.** The counts 33 and 37, since the confirmatory run. The explanation is new to us, and it was found after the results. Public comments on issues 5 and 9 of the authors' repository report 18 test labels off the generator's logic, and 18 is also our count of test labels that differ from its intended logic. Those comments do not name the lookup direction. Open pull requests 6, 7 and 8 there change the same lookup in `count_relation`. We did not compare the comments' list with ours item by item.

**Where outputs go.** The agent's scripts and `mismatches.json` are in the owner's session's scratch folder. They are copied byte for byte to `opsbench/external/cladder/corr2cause-examination-2026-11-08/` before amendment 4's merge.

**The authors.** The copy of the paper that goes to CLadder's authors carries the text of amendment 4, item 8.
