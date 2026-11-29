# The walk of H3a amendment 2 (WALK-E3)

Written by `opsbench/paper/h3b/walk_e3.py run` (H3a amendment 2, items 2.1-2.7; PREREG-H3B 3.7 and 7.5). Positions are 0-based positions in the E3-sub order.

## Inputs

| File | SHA-256 |
|---|---|
| `E3-SUB-ORDER-H3A.json` | `55b0ef08798cf11cc141487e8c0cef28649e10d3b4ba6bfff3cbaed2aeff3378` |
| `SCOPE-H3A.jsonl` | `8a0daa75b06114ac0b92361312239112c64ffcdaf92144703856ddbb47e2e826` |
| `SUBSAMPLE-H3A.json` | `ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549` |
| `SCOPE-H3A-REPL-b02.jsonl` | `59c7bea9a583538f0d30b59250c6f77eb049e958d34ef521468c895cc26dc382` |

`KLISTS-H3A.json` (not available to H3b): SHA-256 `d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9`, digest `83adf7f2ac0e3b16bb11f81906bb6ed553343ec427e62f70a67d8d71d1eee702`, round 33231412, as handed over. H3a's `klists.py` SHA-256 `7ca044a68494c11eb1ea990a75eac2900fccaf0cb723067e242d699198cdc7fc`. The writer: its six files at the SHA-256 pinned for opsbench 1bb176001bf9e60e5f2db71d75df3e01bd68b77b (amendment 2, 1.1); the checkout's HEAD and clean status are checked outside the script.

The latest scope file is the one the walk read. The SHA-256 of the earlier `SCOPE-H3A-REPL-b<II>.jsonl` (2.9) come from the hand-over, not from the walk. The default SHA-256 of `SCOPE-H3A-REPL-b02.jsonl` is the hand-over's value: neither PREREG-H3B nor amendment 2 gives it, and the addendum fixes it.

Checks beyond amendment 2, made on the input files' structure: every line of both scope files (not only the lines the walk reads) is in cell F3/G-ind, with an integer k and a string status, sorted by k; the order file has exactly its five keys and an integer round. A k that would be taken with a drive that is not one true/false per unit stops the walk, since the writer's `scope_type` would refuse it.

## Kept types (2.1)

"station, every pump on a drive" and "DOL train, valve_flow", as given; equal to `KEPT` of `research/e4_scope.py` at 1bb1760.

## The subsample (2.2, 2.3)

Re-derived with H3a's `subsample_record`: its bytes have the SHA-256 of `SUBSAMPLE-H3A.json`. The last subsample k is at position 25.

| # | Position | k | Type | Kept or dropped |
|---|---|---|---|---|
| 1 | 0 | 2448 | station, mixed | dropped (drop 1) |
| 2 | 1 | 1126 | DOL train, fixed | dropped (drop 2) |
| 3 | 2 | 1306 | DOL train, valve_flow | kept |
| 4 | 3 | 1152 | station, mixed | dropped (drop 3) |
| 5 | 4 | 2163 | station, mixed | dropped (drop 4) |
| 6 | 5 | 2982 | DOL train, valve_flow | kept |
| 7 | 6 | 2027 | station, every pump on a drive | kept |
| 8 | 7 | 1854 | DOL train, valve_flow | kept |
| 9 | 8 | 1891 | station, every pump on a drive | kept |
| 10 | 9 | 2760 | station, every pump on a drive | kept |
| 11 | 10 | 1054 | DOL train, valve_flow | kept |
| 12 | 11 | 1702 | DOL train, fixed | dropped (drop 5) |
| 13 | 13 | 2147 | station, every pump DOL | dropped (drop 6) |
| 14 | 14 | 2824 | station, mixed | dropped (drop 7) |
| 15 | 15 | 2542 | DOL train, fixed | dropped (drop 8) |
| 16 | 16 | 2683 | station, mixed | dropped (drop 9) |
| 17 | 17 | 1072 | station, every pump DOL | dropped (drop 10) |
| 18 | 18 | 2976 | station, mixed | dropped (drop 11) |
| 19 | 19 | 2512 | station, mixed | dropped (drop 12) |
| 20 | 20 | 1182 | DOL train, valve_flow | kept |
| 21 | 21 | 2155 | station, every pump on a drive | kept |
| 22 | 24 | 2896 | station, mixed | dropped (drop 13) |
| 23 | 25 | 2474 | DOL train, fixed | dropped (drop 14) |

n = 14

## The walk (2.4)

Latest scope file `SCOPE-H3A-REPL-b02.jsonl`: 3 batches, positions 0-179. Walked positions 26-90 (65 k): 14 taken; skipped: 0 no clean draw, 21 unsupported, 30 type not kept.

| Position | k | Status | Type | Outcome |
|---|---|---|---|---|
| 26 | 1728 | ok | station, every pump DOL | skipped: type not kept |
| 27 | 2664 | ok | station, every pump DOL | skipped: type not kept |
| 28 | 2718 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 29 | 2427 | ok | station, mixed | skipped: type not kept |
| 30 | 1874 | ok | - | skipped: unsupported (train, control valve_flow, drive [True] (klists.supported false)) |
| 31 | 2328 | ok | station, mixed | skipped: type not kept |
| 32 | 1598 | ok | - | skipped: unsupported (train, control valve_flow, drive [True] (klists.supported false)) |
| 33 | 1446 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 34 | 2296 | ok | station, mixed | skipped: type not kept |
| 35 | 1688 | ok | station, mixed | skipped: type not kept |
| 36 | 2667 | ok | station, mixed | skipped: type not kept |
| 37 | 2886 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 38 | 1312 | ok | station, mixed | skipped: type not kept |
| 39 | 1050 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 40 | 1064 | ok | station, mixed | skipped: type not kept |
| 41 | 1802 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 42 | 2904 | ok | station, every pump DOL | skipped: type not kept |
| 43 | 2035 | ok | station, mixed | skipped: type not kept |
| 44 | 1430 | ok | DOL train, valve_flow | taken, replaces 2448 (drop 1) |
| 45 | 1491 | ok | station, mixed | skipped: type not kept |
| 46 | 2314 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 47 | 1515 | ok | station, every pump on a drive | taken, replaces 1126 (drop 2) |
| 48 | 1176 | ok | station, mixed | skipped: type not kept |
| 49 | 1354 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 50 | 2838 | ok | DOL train, fixed | skipped: type not kept |
| 51 | 1864 | ok | station, mixed | skipped: type not kept |
| 52 | 2650 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 53 | 2170 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 54 | 1846 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 55 | 1843 | ok | station, mixed | skipped: type not kept |
| 56 | 1038 | ok | - | skipped: unsupported (train, control valve_flow, drive [True] (klists.supported false)) |
| 57 | 1587 | ok | station, every pump on a drive | taken, replaces 1152 (drop 3) |
| 58 | 2038 | ok | DOL train, valve_flow | taken, replaces 2163 (drop 4) |
| 59 | 1662 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 60 | 2563 | ok | station, mixed | skipped: type not kept |
| 61 | 2534 | ok | DOL train, fixed | skipped: type not kept |
| 62 | 1918 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 63 | 1443 | ok | station, mixed | skipped: type not kept |
| 64 | 2686 | ok | DOL train, valve_flow | taken, replaces 1702 (drop 5) |
| 65 | 2426 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 66 | 1784 | ok | station, every pump on a drive | taken, replaces 2147 (drop 6) |
| 67 | 1872 | ok | station, mixed | skipped: type not kept |
| 68 | 2040 | ok | station, every pump on a drive | taken, replaces 2824 (drop 7) |
| 69 | 2738 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 70 | 1418 | ok | DOL train, fixed | skipped: type not kept |
| 71 | 1288 | ok | station, mixed | skipped: type not kept |
| 72 | 1382 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 73 | 2726 | ok | DOL train, fixed | skipped: type not kept |
| 74 | 2086 | ok | DOL train, valve_flow | taken, replaces 2542 (drop 8) |
| 75 | 2118 | ok | DOL train, valve_flow | taken, replaces 2683 (drop 9) |
| 76 | 2370 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 77 | 2651 | ok | station, mixed | skipped: type not kept |
| 78 | 1248 | ok | station, every pump DOL | skipped: type not kept |
| 79 | 2678 | ok | DOL train, valve_flow | taken, replaces 1072 (drop 10) |
| 80 | 2098 | ok | DOL train, valve_flow | taken, replaces 2976 (drop 11) |
| 81 | 1386 | ok | DOL train, fixed | skipped: type not kept |
| 82 | 1627 | ok | station, mixed | skipped: type not kept |
| 83 | 1984 | ok | station, mixed | skipped: type not kept |
| 84 | 2456 | ok | station, every pump on a drive | taken, replaces 2512 (drop 12) |
| 85 | 2394 | ok | DOL train, fixed | skipped: type not kept |
| 86 | 2944 | ok | station, every pump on a drive | taken, replaces 2896 (drop 13) |
| 87 | 1224 | ok | station, mixed | skipped: type not kept |
| 88 | 2138 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 89 | 2490 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 90 | 1424 | ok | station, every pump on a drive | taken, replaces 2474 (drop 14) |

## The two files (2.6)

- `REPLACEMENTS-E3.json`: SHA-256 `320626e6d364fc8207f372395fa16b23432244fcec1b21ab44378196c4bc89a7`
- `SUBSAMPLE-EXT.json`: SHA-256 `5db18cf2dd9ea561268835c00e347791498902d601ceb75767e20e6222f0e031` (the writer's `ext_bytes`)

## Checks

- The writer's own checks, none refused: load_klist(SUBSAMPLE-H3A.json, E3-sub, its SHA-256); read_digest and load_scope(the latest scope file); scope_type for the 23 subsample k; load_replacements(REPLACEMENTS-E3.json, on the latest scope file); load_klist(SUBSAMPLE-EXT.json, E3-sub, its own SHA-256); check_k for the 14 replacement k.
- The run operator's k checks of 2.7, made first, all hold: in_order_after_last_subsample_k, not_in_subsample, k_mod_8_in_0_2_3_6, replaces_distinct, replaces_in_subsample, replaces_in_subsample_order, status_ok_in_latest_scope, supported, ext_sub_is_replacements_in_order.
- Not computed: which replacement k are outside H3a's X sample needs the e3_x lists of KLISTS-H3A.json, which H3b does not have (the run operator's check 5 of amendment 2, 2.7).
