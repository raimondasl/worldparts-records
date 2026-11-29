# The cited labeller

This folder holds the labeller for the documented-only study's cited reading. It is a folder of its own, so `research/labeller.py` on master stays untouched (addendum 12). Master's labeller is H3b's.

## What it is

- `labeller.py` is `research/labeller.py` at opsbench `1a6c72d` plus one change. That is the file that stages DB, DC and DD ran, from package `e42b29f80a85`.
- `labeller_documented.json`, `labeller_families.json`, `labeller_submin.json` and `labeller_allowlist.json` are byte copies of that package's files. So every certificate of 10-08, stages A to C and DB to DD still verifies here.
- `labeller_cited.json` is new. It holds row 8's leak exponent β under each cited option, and nothing else:
  - `cited_narrow`: 0.5 to 2.5;
  - `cited_wide`: 0.5 to 2.79, the same as A(a)'s box.

## The rules it follows

- Addendum 9 item 6 of `opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (research repository), as addenda 10, 12 and 14 read it.
- The approved mapping note `opsbench/pilots/CITED-ROWS-2026-11-09.md` and its `cited_boxes.json`. `labeller_cited.json` names the note's commit and both files' sha256.
- **Addendum 14** limits the code to what the note uses. The note gives a box from a listed source to β alone. Rows 3, 4, 6, 7 and 10 keep their G boxes on every draw.

## The change

- `--doc-override open_rows=cited_wide` or `open_rows=cited_narrow`. The setting is A(a)'s, with β taken from `labeller_cited.json`. Every other element keeps A(a)'s box.
- The loader refuses a cited file that holds any element other than β, or any other option or key. So a left-out part can never be asked for without an error.
- The cited file's sha256 goes into the setting, the record, `run.json`, every recheck line and every cited certificate. `--verify` refuses a cited certificate when the file beside the labeller has another hash.
- A cited run records, for each world behind each interior label, its `cited_narrow` membership at the run's band and slip reading, its KL recomputed under `cited_narrow`, its slip leaves, its both-bar 2B result, the claim's 2B line and the name of the certificate written for it, if any (`documented.cited_worlds`, and a `worlds` list per label in `documented.label_dependence`).
- Under a cited option, `rows_used` takes row 8 from the cited file and every other row from A(a)'s file. `bounded_by` adds one line for row 8.
- A(a), `exact` and `widest` are unchanged and never open the cited file.

## What is left out (addendum 14)

1. Per-pipe and per-K boxes through `leaf_box` (rows 6 and 7).
2. The two-sided drift rule (row 10).
3. The curve envelope in membership, the search penalty and the projection (rows 3 and 4).

The study's five defects stay unfixed here (addendum 10).

## How to run and verify

Copy the six files of this folder to `D:/worldparts-data/labeller/pkg/<sha12 of labeller.py>/`. Write a `COMMIT` file there naming the merged opsbench commit, as the earlier packages do, for example `<sha7> (opsbench master, merge of PR #N; research/cited/labeller.py = <sha7>, 1a6c72d plus the cited change)`. Run from there, as the stages did. Set `PYTHONPATH` to the draw's source root (`src-0bc65c2` or `src-d877b26`), and BLAS to one thread.

```text
python -B -P <package>/labeller.py --draw <draw> --version-src <root> --out <run folder> --setting documented ^
    --sub-minimum on --doc-override open_rows=cited_wide --doc-override dol_band=... --doc-override slip=...
python -B -P <package>/labeller.py --verify <certificate> [--verify-root <root>]
```

The run-setup addendum fixes the exact commands. `parse_doc_overrides` refuses `open_rows` given twice, so on DC's commands `cited_wide` replaces `widest`.

## Tests

`tests/test_cited_labeller.py`, with the helper `tests/cited_boxes_probe.py` and the lists in `tests/data/cited_item7_certs.json`. No test applies a cited box to a real draw or certificate, except to build boxes. The slow tests (real draws and certificates) carry the `slow` mark.
