# Scoring notes: documented-only stage DA

**Written 2026-10-15, before any stage-DA output existed.**
- The writer had no access to any run of the new code on a listed draw. The build's tests and smoke runs are listed in the predictions file's addendum 1.
- The scorer is `score_doconly.py`. Its cells are `cells-DA.json`, transcribed from `../LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (frozen c9cb216).
- A second agent checked the transcription and the scorer's reading of each cell. Its points are applied: CC-10, PD-5's void case, PD-1.2's count and missing values, CC-3's tolerance, CC-12's pairing, CC-4's two faults, the KL edges, the `--band` collision, PD-7's overrides, PD-1.1's two bars, and robust readers.

## Inputs (the stage's run folders under `D:/worldparts-data/labeller/runs/`)

- **Step 0:** two `--recheck` processes, one per source root.
  - `src-0bc65c2` serves D1's, D3's and D3-H1's certificates; `src-d877b26` (`--verify-root`) serves the HEAD certificates.
  - Each writes `recheck.jsonl`, `recheck-draws.jsonl` and `recheck-trades-verify.jsonl`.
  - All 141 certificates of the predictions file's §1 are passed, and no other.
- **CC-11:** one `--recheck` of D1's claim certificate with `--trade-to band:0.2 --trade-to k:0.8`, in its own folder (`--claim-trades`).
- **Band refits:** the six PD-5 `--band-refit` processes on D1's claim certificate, each in its own folder.
  - **Only these six folders go to `--band`.** Each entry names its overrides, and the scorer matches each PD-5 cell to exactly one entry by (dol_band, slip).
  - Trade-failure refits, if any, go to `--band-extra`, which is read for CC-10 only.
- **β refits:** `--beta-refit` with `--doc-override dol_band=0.5 --doc-override slip=iec`. The scorer checks every β folder's `run.json` for these overrides; any other voids PD-7 as a defect.
  - The records refitted are those of design §4.1 step 4, all at setting `wide`:
    - D1 from 10-08 (`dev-20261008-review`);
    - the four M1 draws of k10022 and k10042 from 10-08 (`dev-20261008-review-B`);
    - k10022 clean, k12000 and k12006 from stage B;
    - k10046 clean, k13006, k13014, k13016, k13024 and k13064 from stage C.
- **Verification:** one `--verify` process over every certificate the stage wrote: traded certificates and band-refit certificates. Its stdout is passed as `--verify-json`. Use a plain `>` redirect from Git Bash; stderr is not needed.

## What each cell reads (predictions §2 and §7)

| Cell | Reads | Hit when |
|---|---|---|
| PD-1.1 | the step-0 entry of D1's claim certificate (own verification passed) | TP1's vertical and horizontal bar margins (`iso_bars`) are both ≥ 0, the cell's "both bars of the cross". The efficiency margin and the recorded `iso_both_bars` are reported beside it |
| PD-1.2 | every step-0 entry whose certificate is deciding. The flag is read from the entry, or from the certificate when the entry lacks it (a crash or a failed own verification) | no running unit (`running_units`) has `iso_both_bars` false |
| PD-5.* | the band-refit entry for that (dol_band, slip) | a certificate was written; it has the role `interior-hi`; its KL is ≤ 0.0659942; its membership is ok; and it passed `--verify` in the separate process |
| PD-7 | every finished start of every β refit | no start is a member with KL ≤ 2.3025851 |

**When these cells are void or a miss:**
- **PD-1.2:** void, as a defect, when the number of deciding certificates is not 82. Void also when a both-bar value was not computed and none is false. Unfinished entries are listed.
- **PD-5.*:** "no certificate written" is a miss. A missing entry, an error, or an entry with no finished start is void.
- **PD-7:** void only if no start finished. Starts and records that did not finish, and "none in the record", are listed.

**KL edges.** The cells' "within power 0.10" and "ln 10" are the families file's margins, 0.0659942 and 2.3025851. The frozen §2 item 7 and PD-7 round them to 0.0660 and 2.3026. A value between the two is flagged as `edge_window` in the cell's detail and reported if it occurs.

**Construction checks** (never hits):

| Check | Passes when |
|---|---|
| CC-1 | there are 141 entries, and each passes its own verification |
| CC-2 | every finished entry is a member at 0.5 Hz |
| CC-3 | D1's `recheck-draws` entry lists `f_dol_in_band` at 48.0 Hz (the value rounded to 0.1 Hz) and the slow line, at both 0.5 and 0.05 Hz |
| CC-4 | the claim certificate is a member at 0.5 Hz, is not forced, and has exactly two faults, both counted |
| CC-10 | every certificate written in the stage appears in the separate `--verify` output, and every one there passes. The traded certificates come from the step-0 and claim folders, the band-refit certificates from `--band` and `--band-extra`. The same-process results in `recheck-trades-verify.jsonl` are reported as detail only. Nothing written means pass |
| CC-11 | both of the claim's trades are members within power 0.10 |
| CC-12 | k10022 clean's single threshold twin, and the world its `twin_of` names, traded to the 0.05 Hz edge, are both members within ln 3. Another count of twins, or a `twin_of` not among the rechecked certificates, fails |

For CC-11 and CC-12, a member outside its margin is a "trade failure", not a defect. A non-member is a failure (§2 item 10).

## Report

- Hits over scored cells per confidence band, and the Brier score.
- The void cells with their reasons.
- The construction checks apart.
- The defect checklist (predictions §3) is applied to every DA cell before the results are reported.
