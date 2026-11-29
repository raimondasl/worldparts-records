# Files this release does not hold

The paper's records promise that the study's files will be published. The public log's entry of 22 October 2026 adds a rule: a release may withhold a file if it names the file and gives the reason. This file names every such file. It also names files that are lost, and files that we left out because no result needs them to be re-checked. Section 1 names files that are held back for now.

`README.md`, in its section "Words used here", explains the terms used below, such as H3a, H3b, truth, our gate and our checker.

For each file this file gives:
- **File**: its path as it would be in this release, or a description;
- **Logged in**: the frozen list, log line or file that holds its hash, if one does. "Public log" means `benchmarks/operations/FREEZES.md` in the public repository `raimondasl/worldparts`, at commit `6c46726c5334def7f72aa41908ace640ccd25768`;
- **SHA-256**: the hash of its exact bytes, a 64-character fingerprint, or a file count and size for a folder;
- **Reason**, in a few neutral words.

A hash in this file lets a reader check the file if it is released later.

## 1. Held back for now

Some files are held back until a pending decision on their release is taken. Most of them are records of the paper's survey, described below. All but one of the rest belong to the documented-only study. One is its predictions file, which holds the study's rules and predictions, in all seven logged versions. Another is its list of published sources, which was fixed before the check against published ranges (paper, Appendix F.6). The others are these:
- the study's design note, which has no logged hash;
- the mapping note of that check, which turns the sources' printed numbers into ranges, in both of its logged versions;
- three files beside the mapping note: the brief of the session that wrote it, the second session's own mapping, and that session's check of the note;
- the table of every examined hit of the first scan of the AI sessions' transcripts, which `research/opsbench/paper/PREREG-H3B.md`, section 3.3, sums up and pins by hash.

Some records of the paper's survey are held back on the same terms. A task-level observation is a note on a possible defect or cue in one benchmark, beyond the survey's classification. The survey's plan keeps such notes private (`research/opsbench/survey-e5a/PROTOCOL.md`, section 12). So the survey files that hold one, or may hold one, are held back for now (`README.md`, "The survey's records"). The survey's `DEVIATIONS.md`, item 70, applies that rule to its two JSON coding sheets. The survey's classification records are the classifying sessions' sheets and the settlement records. In this file, a classifying session is called a coder, such as coder A or coder B3. A settlement record gives one benchmark's final classification. In both studies, all of them are held back for now, alike. Some hold such notes, and the rest are held with them. Three more held survey files repeat long passages of public lists of benchmarks, copied with the lists' entries. One more is coder B3's fetch log.

Each file will then be released byte for byte, or stay withheld with a reason, in a dated update of this release. Until then, four released scripts that read the mapping note cannot run in full. They are `research/opsbench/pilots/doconly/run_cited_queue.py`, `report_cited.py` and `test_report_cited.py`, and `opsbench/tests/test_cited_labeller.py`. Some released survey scripts read held files, so they cannot run in full either. In the survey, they are `sample/make_to_code.py` and every script of `analysis/` but `audit_logs.py`. In the second search, they are `analysis/headline.py`, `analysis/kappa.py`, and the scripts that read its search records or its screening files held here.

The hashes below let a reader check each file once it is released. `VERSIONS.md`, sections 1 and 4, says how the versions of the predictions file and of the mapping note relate to each other.

*Table 1. Files held back for now.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| `research/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (65,933 bytes) | `MANIFEST-CATCHUP-2026-10-22.sha256`, line 29 | `e02ccc4ed3273b9890a2e1ec03b3101f295d89bd432c65805b3fd983779db748` | release pending |
| `research/versions/c9cb216/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (22,637 bytes) | `INDEX-CATCHUP-2026-10-22.md`, line 150, in short form; in full, this release's log entry | `924337dac88106b65b621c5cbc867a408f9b3a0ece73547bfbbeb43d72a4299b` | release pending |
| `research/versions/cffdb37/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (74,407 bytes) | public log, line 621; `FREEZE-H3B.sha256`, line 68 | `a4cd0ec15c05066e8966d2e04ff1d0aa892f54e867d201436bae99704f9946e4` | release pending |
| `research/versions/f4a967a/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (85,373 bytes) | public log, line 646 | `6211c959ec597bd716035beaf88e87ce13c5910bb48b3def1fa4e9b2604cd0c0` | release pending |
| `research/versions/c5f5779/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (87,113 bytes) | public log, line 666 | `42e25681edfa7c0562bf53379a9b020ce76336cdb073331473b22ab9e3d6c612` | release pending |
| `research/versions/fcc6fae/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (91,923 bytes) | public log, line 690 | `d2a229aae8588d9f0c4624793b345cfd45f83a8b0785ccd5c41cc26a182c4416` | release pending |
| `research/versions/d844fd2/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (108,618 bytes) | public log, line 708 | `c3a74a48856919b8ce4177f148c04b73af5171aa21d1d71856336536262241ce` | release pending |
| `research/opsbench/pilots/DOCONLY-CITED-SOURCES.md` (4,145 bytes) | public log, line 620 | `9519e38ce4e12d342c970c3bd442121503facc99d2cd6e747463f3e1b77d6af3` | release pending |
| `research/opsbench/pilots/DOCONLY-DESIGN-2026-10-15.md` (136,882 bytes), the design note | none | `4f1cf1e853576ae9752b5022d69f319041073071377db919d7304de5480b24e5` | release pending |
| `research/opsbench/pilots/CITED-ROWS-2026-11-09.md` (38,882 bytes), the mapping note | public log, line 682 | `702e25cda6f824752663e127e768d9ef6e2e3a557b0b5eee76b89004cb61bdd6` | release pending |
| `research/versions/7e405a2517a2/opsbench/pilots/CITED-ROWS-2026-11-09.md` (32,627 bytes), the mapping note's first version | public log, line 682 | `7e405a2517a2bf4aff2d89988182178dec3474fe423d8f6bc69bc39d2e7358b0` | release pending |
| `research/opsbench/pilots/doconly/cited-rows-2026-11-09/BRIEF-MAPPING.md` (5,645 bytes) | public log, line 689 | `b57f6e55a126e363a50c239c8636457a57c347d1f15f2de23a03be8bffdc0988` | release pending |
| `research/opsbench/pilots/doconly/cited-rows-2026-11-09/MY-MAPPING.md` (24,080 bytes) | public log, line 686 | `f8dcac44a57725a72e70cc6d1e626a47cd410c2efc3fc9c69e9a47c37926669f` | release pending |
| `research/opsbench/pilots/doconly/cited-rows-2026-11-09/CHECK-2026-11-09.md` (18,098 bytes) | public log, line 687 | `4d187f9dfedef5248de7321332363bbb59c860840815f4657cae6888821cb8b2` | release pending |
| `research/opsbench/paper/h3b/SCAN-INTERIM-EXAMINATION-ROWS-20261022.md` (93,701 bytes), the table of examined hits | `research/opsbench/paper/PREREG-H3B.md`, line 379 | `d326fac8ab0f3c9c9c7d56d18b91eba6b74290f2e2a93933a44b3b4d83c5cd8f` | release pending |
| `research/opsbench/survey-e5a/coding/INCIDENTAL.md` (7,720 bytes), the survey's notes on single tasks | none | `34dd5b0235ef8b672946be9e6e253310bfe905663417d31bedf43bc0519fc8ca` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/INCIDENTAL.md` (3,246 bytes), the second search's notes on single tasks | none | `747c46acd90ed724d6d9ddaf51e6f155b2e07d413801cfe8674911d307df1f97` | release pending |
| `research/opsbench/survey-e5a/coding-A.json` (132,038 bytes), coder A's JSON sheet | `research/opsbench/survey-e5a/analysis/kappa-official.txt`, line 4 | `ce706d42d38c76e6f7e987255418ddd11c265772a43a1e071c31de9fb6e4f6f1` | release pending |
| `research/opsbench/survey-e5a/coding-B.json` (140,291 bytes), coder B's JSON sheet; the same bytes are at `data/survey-e5a/coding/B/coding-B.json` | `research/opsbench/survey-e5a/analysis/kappa-official.txt`, line 5 | `2839f42f4b25f204c262fa35b0cc818efc5574ec455ec687329527028e76829a` | release pending |
| `research/versions/d7ef6be/opsbench/survey-e5a/coding-A.json` (73,371 bytes), coder A's sheet of the provisional round | `research/opsbench/survey-e5a/adjudication.json`, line 11, which is held back for now too | `744e926526e5eb773edd8db9a3730470decdc3335973eae83116cc9bc29a447b` | release pending |
| `research/versions/a653e14/opsbench/survey-e5a/coding-B.json` (71,007 bytes), coder B's sheet of the provisional round | `research/opsbench/survey-e5a/adjudication.json`, line 12, which is held back for now too | `bf6c51826e30c5550a509bcf99877c90858706a5412b84c57f2fbc12c3beb9ac` | release pending |
| `data/survey-e5a/coding/A/`, coder A's sheets as written, one per benchmark | none | folder: 26 files, 122,628 bytes | release pending |
| `research/opsbench/survey-e5a-supplement/coding/A3/coding-A3.json` (48,183 bytes), coder A3's JSON sheet; the same bytes are at `data/survey-e5a-supplement/coding/A3/coding-A3.json` | `research/opsbench/survey-e5a-supplement/coding/SHEET-HASHES.txt`, line 2 | `b881c9ff51eb2e64040947e5ef43d2eb6c0833e39a5d3ca07ca50f1d9412a231` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/A3/coding-A3.md` (6,580 bytes), coder A3's sheet in prose; the same bytes are at `data/survey-e5a-supplement/coding/A3/coding-A3.md` | `research/opsbench/survey-e5a-supplement/coding/SHEET-HASHES.txt`, line 3 | `4eb33f55cbf1efe522bad4654865905575dc56788448a38bbf47f9a04c4e3db9` | release pending |
| `research/opsbench/survey-e5a-supplement/DEVIATIONS.md` (31,240 bytes), the second search's log of departures from its plan | none | `a3bc57cb1ff613a36834868060a62593934268d3ca98bac83bb3226ba0af7978` | release pending |
| `research/opsbench/survey-e5a-supplement/search/records.csv` (2,403,293 bytes), the second search's records | none | `ce6f4265362355dc7ad7d5d999bc197bc5c8e943a93a5ebf25526d02c87943c9` | release pending; repeats entries of five public lists |
| `research/opsbench/survey-e5a-supplement/screening/stage1-S1s.csv` (1,260,645 bytes), the first screener's stage 1 decisions | none | `d64153dfa19296d62414c9904605b5902131ac1d03b3faff0f38bad4d189bf33` | release pending; repeats entries of five public lists |
| `research/opsbench/survey-e5a-supplement/screening/stage2-final.csv` (214,798 bytes), the final stage 2 decisions | none | `f6ff31ee8cb823d4d86c28f9f8cd8781228385c53fc88b3be6c5c98a3df4d04b` | release pending; repeats entries of public lists |
| `research/opsbench/survey-e5a/coding-A.md` (33,560 bytes), coder A's sheet in prose | none | `2c988c7b918d3ba5379082cd89cc1b4acd9f54337b26f9675f5670d57d198c8b` | release pending |
| `research/opsbench/survey-e5a/coding-B.md` (118,597 bytes), coder B's sheet in prose | none | `d57e19495bb5db6f4ebdff9c04b7c0abab3a14e15700d6e5b563823f0212fd76` | release pending |
| `research/opsbench/survey-e5a/coding/recode-A2.json` (37,012 bytes), the JSON sheet of coder A2, who classified five benchmarks again | `research/opsbench/survey-e5a/analysis/kappa-recode.txt`, line 4 | `d332a67f4987fd0453a1c3eb9d54f333601962e798b2a3a56aa0bd0674376e59` | release pending |
| `research/opsbench/survey-e5a/coding/recode-A2.md` (10,632 bytes), coder A2's sheet in prose | none | `6498609ce1feb6c3624775440f158df58176eb8c4cce5ca11a9b660dda2aaa61` | release pending |
| `research/opsbench/survey-e5a/coding/recode-B2.json` (33,682 bytes), the JSON sheet of coder B2, who classified the same five benchmarks again | `research/opsbench/survey-e5a/analysis/kappa-recode.txt`, line 5 | `a8af6519c293649a7901fddf08a46700891449dd4a2b7d865d93c734ed391ffc` | release pending |
| `research/opsbench/survey-e5a/coding/recode-B2.md` (9,709 bytes), coder B2's sheet in prose | none | `47f9bd5b5482bb6feeb8a6831d68ad473a88a3178ad5d6810c472d505d395056` | release pending |
| `research/opsbench/survey-e5a/adjudication.json` (43,117 bytes), the settlement file of the provisional round | none | `736da57949ac66dbf7c4292bc4f75b25ca0684031b6b172591b53260775def18` | release pending |
| `research/opsbench/survey-e5a/adjudication-official.json` (113,599 bytes), the settlement file of the official round, since replaced | the second search's `DEVIATIONS.md`, line 208, which is held back for now too | `e6c1437c852ef0e589a133f5bfc2e0dcaa32c317e6e19af3a96d1b51088bb2ec` | release pending |
| `research/opsbench/survey-e5a/adjudication-final.json` (162,107 bytes), the final settlement file of the 15 benchmarks | none | `ed13f28d08cbd421e73a3b4db4a7944c77588774be4b19479d3de72a04a50a00` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/AUDIT.md` (10,564 bytes), the survey's check of agreed classifications | none | `1150579b680e5402c91d111737894f3800501d32912fa0aeeb03bac5b7d00af1` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2306.01069.yaml` (6,526 bytes), a settlement record of the survey | none | `f5b6602dcdd8d793becc79cc7cf421dc25e886b91c97b8f22965331a99c3f580` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2406.17271.yaml` (6,573 bytes), a settlement record of the survey | none | `d5c25b9ece64f62f1c01ea75738d8ac4ba525963b282fb3591c69c6d32febc51` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2505.19914.yaml` (14,807 bytes), a settlement record of the survey | none | `3cd3f47d063161b1833f8d77a564be2c3f8a7e281e9cf5e5671d5f027d4f3ff1` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2506.23139.yaml` (8,498 bytes), a settlement record of the survey | none | `3eac434b235d995489a3c09e499df11330cf0439865a3d77022beada41442d74` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2507.04023.yaml` (7,193 bytes), a settlement record of the survey | none | `a2b6760dee0510f72b2504298ed1607aa84974a33ec0c93304346ee45c0fcfbb` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2507.05515.yaml` (11,356 bytes), a settlement record of the survey | none | `47dd1a3b56447a2cc588f8fc85525e4eb380e34f9ade4af460a88f3ed32b374a` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2507.11932.yaml` (8,452 bytes), a settlement record of the survey | none | `67a9e34a49749ecff787def4f4607770cd22d97ff77e7440ed0bb732e4a95427` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2510.02356.yaml` (6,675 bytes), a settlement record of the survey | none | `4796ae622bdc26050d9ba54b043a5867f662b2b94ac8ba8b771d0f287cef503f` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2510.16476.yaml` (8,317 bytes), a settlement record of the survey | none | `018f4d7bd4f87d9071e4c2a8d9dbaeb9cfc5889904741ab2b3cd21cf32f665fc` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2601.04809.yaml` (11,823 bytes), a settlement record of the survey | none | `88f6a46e3a5495d872c0f9c401018599b0d409446635c8f974c960dfb2ab07ac` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2602.13218.yaml` (8,006 bytes), a settlement record of the survey | none | `98c7058333d8e33872fb1de7596a876d9316a32c3a98cf4737f88da916a71ef3` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2603.20133.yaml` (7,776 bytes), a settlement record of the survey | none | `3da4b975492776f2f8268e9e376a7de58388597e942f3093086d8424cd767fb8` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2604.02118.yaml` (5,852 bytes), a settlement record of the survey | none | `c12e2dd6d3239503c8da966cbeaf5c5991cfe59d8e1fc376c5095e2d47e652f5` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2604.12312.yaml` (20,150 bytes), a settlement record of the survey | none | `5daccc3474d6994cc954acea78bb23595d31ff4676de34ea8de7120c15e00a56` | release pending |
| `research/opsbench/survey-e5a/coding/adjudication/arxiv_2604.14144.yaml` (7,258 bytes), a settlement record of the survey | none | `f5d57b89df6c4983b0e55c149be9e7ebf012190db03b9b2044242950f3c3499a` | release pending |
| `research/opsbench/survey-e5a/analysis/build_adjudication.py` (28,440 bytes), the script that built the provisional round's settlement file | none | `47e76c3afed1743c7a0b66a46172f2be6a23543753af28800ceaeb9bdce94604` | release pending |
| `research/opsbench/survey-e5a/analysis/build_adjudication_official.py` (16,750 bytes), the script that built the official round's settlement file and records | none | `f6ab0355970ee9c39f4393edff7005ad6830a150e4a92f63f4ba49c96f89bb23` | release pending |
| `research/opsbench/survey-e5a/analysis/build_adjudication_final.py` (16,881 bytes), the script that built the final settlement file and the records of the five benchmarks classified again | none | `0ecf02134622f4a195965aa762b0d2fe17dd4c70abc22645e6edb12c186a8be8` | release pending |
| `research/opsbench/survey-e5a/RESULTS.md` (53,394 bytes), the survey's results | none | `cbe822a09cade2542f20040595301e0b0b73081269369b48956cf21b4531f07e` | release pending |
| `research/versions/805f62a/opsbench/survey-e5a/RESULTS.md` (41,201 bytes), the survey's results as of commit `805f62a` | the second search's `DEVIATIONS.md`, line 206, which is held back for now too | `f8b405f416c9a923ba654649c19cc1059e53c783231f2ccd0eaa7e015f3eb9c6` | release pending |
| `research/opsbench/survey-e5a-supplement/RESULTS.md` (36,215 bytes), the second search's results | none | `0d8cb2c06db085b1d7cb0981ce2a9d7359a2b1b26551f03a93ec102e5879e417` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/B3/coding-B3.json` (50,725 bytes), coder B3's JSON sheet; the same bytes are at `data/survey-e5a-supplement/coding/B3/coding-B3.json` | `research/opsbench/survey-e5a-supplement/coding/SHEET-HASHES.txt`, line 4 | `d0684ce725d43055f3941f1d5477c8ad6fb350ae54689650792163af9b753508` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/B3/coding-B3.md` (8,362 bytes), coder B3's sheet in prose; the same bytes are at `data/survey-e5a-supplement/coding/B3/coding-B3.md` | `research/opsbench/survey-e5a-supplement/coding/SHEET-HASHES.txt`, line 5 | `176912d4c9edb9cd441e138350b525909910aa415bb80c201db6091ae59ffde8` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/AUDIT.md` (6,149 bytes), the second search's check of agreed classifications | none | `1c24addeea5e6024f314c7ed55bdfc9e84ce57f2314270e156d336cd35cea802` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2305.10355.yaml` (1,234 bytes), a settlement record of the second search | none | `9dce7151196cbfc82a0d7ce40890ccf0c1c4f2b77adeff266fdb2bd6bdda11ba` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2310.16049.yaml` (1,144 bytes), a settlement record of the second search | none | `3153de796a25cddc826a412b919b20520fdf8945dcffae5b9e4fbace0495420c` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2402.19450.yaml` (1,149 bytes), a settlement record of the second search | none | `3448a005082c669b634127bb0db692edd82b8c7070a6ae05f68cc9c1f520569a` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2406.13945.yaml` (1,174 bytes), a settlement record of the second search | none | `48e66d2eb6c381f08314a152d04a70c59f78b702a5350eaa1ac4693f234d460a` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2409.20163.yaml` (2,598 bytes), a settlement record of the second search | none | `d9ac155a579eebfd32a7e4f7a0c067037bdad4d92d34c459ecd0c67f7503e669` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2505.24701.yaml` (1,296 bytes), a settlement record of the second search | none | `0426d4ee0f96b8e63dc3338365c8561bc7494049cd45519457ae52d291cc97f5` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2506.05746.yaml` (1,241 bytes), a settlement record of the second search | none | `de2a968a5f6536c1b665a8fd76a4f9c486e5de068744767d5b0d51a5e9961bdf` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2605.19341.yaml` (3,000 bytes), a settlement record of the second search | none | `f382946d2a7be042e1bfc0cac54815b6cb428e2a13f0d559f53b4f37fadad8c5` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/arxiv_2609.37918.yaml` (1,152 bytes), a settlement record of the second search | none | `9d6dabf48871a2dfd3488ffcf13a499aff07e92dd5ffa31c5f1a0053bee8b823` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/doi_10.1609_aaai.v40i37.40358.yaml` (1,213 bytes), a settlement record of the second search | none | `23aa1cd6aa341c2cc120a40ead0fffe710474e748cb3650d8f91e8d8b7b2f632` | release pending |
| `research/opsbench/survey-e5a-supplement/coding/adjudication/build_adjudication.py` (8,841 bytes), the script that built the second search's settlement records | none | `001bd26b3c0ce56f19281ab8dae9fef0c4fa65a367d2426ea9a46ec003d773e5` | release pending |
| `data/survey-e5a-supplement/coding/B3/LOG.md` (27,332 bytes), coder B3's fetch log | none | `991884b57bc1b4a8886b552d473133186b71ae652177014ef0ed14a1b807abbb` | release pending |

## 2. Not kept

These files were named by their hash in a frozen record, but were never kept.

*Table 2. Files that were not kept.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| `SCOPE-JOBS-03.json`, a job list of H3a | `AMENDMENTS-H3A.md`, line 225 (in the released version `8cd2cba0…3789`) | `8ff8e87912852f6a3aa80e3716343d34516cdf404b4f160ace63f444f55a9ffa` | not kept; never committed, and the batch it set up never ran |
| `SCOPE-JOBS-04.json`, a job list of H3a | `AMENDMENTS-H3A.md`, line 226 (in the released version `8cd2cba0…3789`) | `2be9599bfe9ee3ec0106eb70c2ace15960e180832bd65140c9aad0d0f87cb579` | not kept; never committed, and the batch it set up never ran |
| `SCOPE-JOBS-05.json`, a job list of H3a | `AMENDMENTS-H3A.md`, line 227 (in the released version `8cd2cba0…3789`) | `645c1d15de3119abe15f5140d5bd82dd51507d453be9f0ad3bcf343082aba1f6` | not kept; never committed, and the batch it set up never ran |
| `SCOPE-JOBS-06.json`, a job list of H3a | `AMENDMENTS-H3A.md`, line 228 (in the released version `8cd2cba0…3789`) | `4a22cd657f0c1dd5f6abcc722484928afa2dc6594ec9b2d5b659af9c767a6f47` | not kept; never committed, and the batch it set up never ran |
| the checked draft of `x_view.py`, a script of H3b's amendment 3 | `AMENDMENTS-H3B.md`, line 474 (in the released version `2881b1d7…c3f3`) | `98e46fbd6cc9ce0033ae7ea84754256b21b7983511d70615453b3f5a2b696225` | not kept; the accepted script is released at `research/opsbench/paper/h3b/x_view.py` (`8c82cc75…b025`) |

## 3. AI working-session transcripts

AI sessions took part in the study's work, as the paper says (for example in Appendices B.1, C.8 and F.6). Their transcripts are working records, not results. Frozen records pin some of them by hash, so we name them here.

*Table 3. AI working-session transcripts.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| one transcript (1,290,892 bytes) | `AMENDMENTS-H3B.md`, line 814, in the versions `b4340ab1…8c1e` and `597575b2…b2e3` | `80036baa762236c0f6605129018e761c69578bdcf082d8ade284bbd119240704` | AI working-session transcript |
| 67 transcripts, 323,007,498 bytes in all | each listed with its SHA-256 in `data/h3b-handoff/transcripts-snapshot-20261022T160624Z.txt`, a list pinned by `PREREG-H3B.md`, line 373 | the list holds them | AI working-session transcripts |
| 167 transcripts, 422,429,679 bytes in all | each listed with its SHA-256 in `data/h3b-handoff/transcripts-snapshot-20261025T012128Z.txt`, a list pinned by `PREREG-H3B.md`, line 400 | the list holds them | AI working-session transcripts |
| the survey's 22 transcripts and workflow logs, 74,113,806 bytes in all, from `data/survey-e5a/logs/` (12) and `data/survey-e5a-supplement/logs/` (10) | each listed with its SHA-256 in `research/opsbench/survey-e5a/coding/LOG-HASHES.txt` (12) and `research/opsbench/survey-e5a-supplement/coding/LOG-HASHES.txt` (10) | the lists hold them | AI working-session transcripts |
| 9 small files beside the second search's transcripts, each naming a session's role, 1,457 bytes in all | none | 9 files in `data/survey-e5a-supplement/logs/` | AI working-session transcripts |

## 4. Works of others

The survey's sessions downloaded search results, papers, web pages, code and data in order to read them. These copies stay in the survey's working folders and are not released. The last five rows of Table 4 name them by kind, 9,624 files and 1,112,578,164 bytes in all.

*Table 4. Copies of published works.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| the copies of published sources retrieved for the check of the paper's Appendix F.6 | each listed with its SHA-256 in `research/opsbench/pilots/doconly/cited-rows-2026-11-09/MANIFEST.md` | the list holds them | works of others; the public log, line 696, says they are not published |
| the survey's raw search responses, and the pages of the five lists that the second search read: 80 files, 30,870,929 bytes | 79 of them, each with its SHA-256, in `search/RAW-HASHES.txt` of the two survey folders | the lists hold those 79 | copies of others' work |
| the survey's full search records, which hold each record's abstract: 3 files, 20,359,203 bytes | one of them in `research/opsbench/survey-e5a-supplement/search/RAW-HASHES.txt` | the list holds that one | copies of others' work |
| the repositories' README files that the survey read: 1,445 files, 45,304,535 bytes | 980 of them in `research/opsbench/survey-e5a-supplement/search/RAW-HASHES.txt` | the list holds those 980 | copies of others' work |
| the papers, web pages, code, data and documents fetched for screening, classifying and settling: 7,706 files, 985,654,140 bytes | many of them are named in the released fetch logs and fetch manifests in `data/survey-e5a/` and `data/survey-e5a-supplement/` | none in a list | copies of others' work |
| the screening views, which put records' abstracts and passages of their papers side by side: 390 files, 30,389,357 bytes | none | none in a list | copies of others' work |

## 5. Run state of the benchmark repository

These files were left in the benchmark repository by runs and tools. They are not needed to re-check any result, and the code rebuilds what it needs. The first eight are also inside archive trees of frozen benchmark commits (section 6).

*Table 5. Run state and tool state.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| `opsbench/.isitdone.json` (160 bytes) | none | `771ace5f23ec07ec4369d37bf4710b46f35bb0bca6f91cc5b00f5614dc33c357` | settings of a local test tool; not needed to re-check |
| `opsbench/work/cpu_watch.py` (1,933 bytes) | none | `3778a408f7fb237f82fbb4011282b1e69e387cfcb0f3ac2033ad692646552e4a` | run script for one machine; not needed to re-check |
| `opsbench/work/pause.py` (1,680 bytes) | none | `dd13394faf6a9c3046990b6d10e622ad828b15552099bcaf9b3000cccedcf3d1` | run script for one machine; not needed to re-check |
| `opsbench/work/run_accept_f12.sh` (223 bytes) | none | `38dc982a665f8c90b70d8ce3311431e44d0a7d559304dbdc80851eab9597c59a` | run script for one machine; not needed to re-check |
| `opsbench/work/run_accept_screens.sh` (529 bytes) | none | `5ae595b626af9140784735934c5a4b323a31c9034a30c2e84a069a9340cc61d4` | run script for one machine; not needed to re-check |
| `opsbench/work/run_phase_b.sh` (737 bytes) | none | `46a9c644955f3490d6e41e2e8f33439982dc37a1033e76f17174b97f35332096` | run script for one machine; not needed to re-check |
| `opsbench/work/run_queue.sh` (1,562 bytes) | none | `a47afe9eed6a21a323f01b7281b1c38dffdd3aad79ddb62d48ff1f651f7c96ff` | run script for one machine; not needed to re-check |
| `opsbench/work/summ.py` (1,136 bytes) | none | `4100ef916bb1904c74dbc0de076d8efa5693fe59f23a5d92a439c21929fc2495` | run script for one machine; not needed to re-check |
| `opsbench/work/checkpoints/` | none | folder: 878 files, 1,393,810,479 bytes | run state, not needed to re-check; it holds pickled fits |
| `opsbench/work/regen/` | none | folder: 996 files, 208,705,837 bytes | run state of a regeneration check, not needed to re-check; the public log gives its result |
| `opsbench/work/accept/` | none | folder: 1,291 files, 1,169,460 bytes | run state, not needed to re-check |
| `opsbench/work/profile/`, `public-updates/` and `rewrite/` | none | folders: 59 files, 96,307 bytes | run state, not needed to re-check |
| the other 70 files directly in `opsbench/work/` | none | 8,208,416 bytes | run logs and a log of the machine's processes; not needed to re-check |
| `opsbench/.isitdone/` | none | folder: 6 files, 10,951 bytes | state of a local test tool; not needed to re-check |
| `opsbench/.venv/`, `.pytest_cache/`, `.ruff_cache/` and `validation/_cache/` | none | folders: 8,743 files, 326,869,012 bytes | the local software environment and caches; rebuilt by installing the environment |

## 6. Benchmark files outside the selected copy

Five frozen commits of the benchmark repository are fixed by an **archive hash**: the SHA-256 of the whole tree, packed by `git archive`. Three of these hashes are in the public log, at lines 23 (commit `5a9cafd`), 67 and 281 (`0bc65c2`) and 345 (`72068c7`). Two are in frozen files of the plans: `research/opsbench/paper/h3a/OPSBENCH-RUN-COMMIT.txt` (`c009b9e`) and `research/opsbench/paper/h3b/OPSBENCH-H3B-COMMIT.txt` (`bd96ffa`). This release holds a fresh copy of selected files, not those trees. So readers can check every per-file hash, but not the five archive hashes.

The trees hold these files, which the selected copy leaves out, besides the eight of Table 5. No frozen list hashes them one by one.

*Table 6. Files only the whole trees would add.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| `opsbench/reports/timing/after/ops-f1-003_R-a.json` (8,427 bytes) | none (inside the archive trees) | `47273dc299e785cd10a638f330a17f0fb9eccb74ca7e6b6c4898b5f88e7ba14e` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f1-003_R-b.json` (8,693 bytes) | none (inside the archive trees) | `fa97a5482bcab9cfdcf5f5323be5688d16fb75b2ce1615ca90acb834d8e348f1` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f1-003_R2.json` (8,542 bytes) | none (inside the archive trees) | `0e16539a857aabd9eaed46c454f8d7e6ce86dd798c67878a70fa50b25d2fb04b` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f1-003_naive.json` (7,046 bytes) | none (inside the archive trees) | `4d704248d0a2b22ab5524f7177e2f2001b6aa6d5295a119b52887c179d6cfb40` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f1-003_oracle.json` (8,456 bytes) | none (inside the archive trees) | `31d218cd621c7e621074c77b0838c797f3ff18a47852dd25e3183698b9f4f136` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f2-003_R-a.json` (8,404 bytes) | none (inside the archive trees) | `489332ce0ff49ea233498c9ba431409a6aae2760a3e209a1625393bdbb577e15` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f2-003_R-b.json` (8,404 bytes) | none (inside the archive trees) | `bfdf7b2ea4696e591d660408450929b0896f0bc5edbc1aa5aff43c8f81478050` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f2-003_naive.json` (6,989 bytes) | none (inside the archive trees) | `7cf2c6e5bdb8ca04ba6cda211a55ba1676a0bb7b1ae150ebc10fc9945a1b26b0` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f2-003_oracle.json` (8,580 bytes) | none (inside the archive trees) | `b8bdb511715f0e1a8066db0f44521534790a80b9425823a046e5f5f2d75da555` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f3-004_R-a.json` (8,644 bytes) | none (inside the archive trees) | `47e50f05b3f7b1744b4a9af8ae09d0b2de6366e09a6fa8fba73ec7ba7e080d20` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f3-004_R-b.json` (8,784 bytes) | none (inside the archive trees) | `9d351da19bd6ce05ca89382c9caa6573de8f2ffc7026b3a47406877397ee21d8` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f3-004_R2.json` (8,533 bytes) | none (inside the archive trees) | `7197406b561cd2ef9e558b9765356f445811845706f7046c37992f3034519e8f` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f3-004_naive.json` (8,193 bytes) | none (inside the archive trees) | `4c0e2aa2124aedd15654bf38109e2a11f342451a985a2eb59f3ce499151bc3f0` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/after/ops-f3-004_oracle.json` (8,529 bytes) | none (inside the archive trees) | `68ab661c6c3ceb796c01b1816efbf9cf49860ff908555ae846b982e28f3597fb` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f1-003_R-a.json` (8,448 bytes) | none (inside the archive trees) | `29ec2b999a0b56761a42e6ac2f533de0df491b523a6f7a7250caf37e8c796872` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f1-003_R-b.json` (8,797 bytes) | none (inside the archive trees) | `86a3503d851d3beb8cbbd8b6d0041fb9c417eafa81fd6b1edf3ded66792da79d` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f1-003_R2.json` (8,637 bytes) | none (inside the archive trees) | `930622618e0ecd370d31554fed9d944deac8a731f0c414dc4bede2e3e8d39f8c` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f1-003_naive.json` (7,081 bytes) | none (inside the archive trees) | `67a1b28a868fd3bcc7289305dbe8a95fb21ff707423232d0eb7abf801049eece` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f1-003_oracle.json` (8,446 bytes) | none (inside the archive trees) | `91a9e99c1c1eacf13ac738cef1ab14f680b07f065ad660abdbf4f4afcf48a02f` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f2-003_R-a.json` (8,349 bytes) | none (inside the archive trees) | `7ba9c23b0c210a3fe0ff753d3dece69c4eca60b7097c71f2d5b31122fe75f8db` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f2-003_R-b.json` (8,392 bytes) | none (inside the archive trees) | `f73f8fff48ff9249fda940e02a9c7b0d9695c2c5bd6b824a9433221a82c917f2` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f2-003_naive.json` (6,999 bytes) | none (inside the archive trees) | `2ff087a7595dd2b1c3015a71485a7b87bfef2f467267083af199ce58969bc4ce` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f2-003_oracle.json` (8,447 bytes) | none (inside the archive trees) | `4d7cda80cb751c435c7f62a1e4ed2ded3b881273bfd5c572f6c4d2f40b187160` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f3-004_R-a.json` (8,593 bytes) | none (inside the archive trees) | `26fb414f8dc87fbcc7fa96df031d0631869b56bd01b99c58e3fbff8251b2b2c3` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f3-004_R-b.json` (8,742 bytes) | none (inside the archive trees) | `2e928680e0ed2969f2949886e6c047ade02bd558345e52f5d2c724c591c588c2` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f3-004_R2.json` (8,480 bytes) | none (inside the archive trees) | `efec7a823fef1be071072261a6aa7f411ad23b15243b8dd51642126abac1e248` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f3-004_naive.json` (8,132 bytes) | none (inside the archive trees) | `cda111cc814d4485120997cbf68b1a076e7fb8e49897675e28fb74e9641e12ce` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/reports/timing/before/ops-f3-004_oracle.json` (8,545 bytes) | none (inside the archive trees) | `3d246c5716c528d1f60a4de754a0642f1a584eae99f47d4bc1c7c2c4c13dfb02` | a speed measurement of one estimator; not needed to re-check |
| `opsbench/research/design-decision-first.md` (40,228 bytes) | none (inside the archive trees) | `5ec06c17814caea2ca929c76e26362392b6fe4a88c2a31c12eb7a35a4798b4f9` | an early draft of the benchmark's plan; not needed to re-check |
| `opsbench/research/design-fairness-first.md` (54,454 bytes) | none (inside the archive trees) | `370a3f65af0b0e7be937dca6544e6d902b33a47f669701a00d368cad1ac575ea` | an early draft of the benchmark's plan; not needed to re-check |
| `opsbench/research/design-realism-first.md` (53,940 bytes) | none (inside the archive trees) | `a41bbcf71811372bf11f3873b34276cfca14b1b840b19442876c9fa9312d3da0` | an early draft of the benchmark's plan; not needed to re-check |
| `opsbench/research/research-result.json` (437,289 bytes) | none (inside the archive trees) | `71143b3d3b13eaf6c6dd2a78726d987d78c76c44592363dfa2bd573b42dbf2e7` | design-stage research notes; not needed to re-check |

## 7. Records of the benchmark's first evaluation

Stage 0 was the benchmark's first evaluation, in which AI sessions tried the development tasks. The benchmark's plan publishes these records after a decision that has not been taken. They are not due yet. They are folders in our working copy of the public repository `raimondasl/worldparts`. Its `.gitignore` excludes them, and they were never committed.

*Table 7. Session records of Stage 0.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| `benchmarks/operations/results/stage0/` | none | folder: 999 files, 35,628,092 bytes | not due yet |
| `benchmarks/operations/results/stage0-fix-2a/` | none | folder: 121 files, 5,734,022 bytes | not due yet |
| `benchmarks/operations/results/stage0-replace-f1-004/` | none | folder: 75 files, 3,375,427 bytes | not due yet |

## 8. Run files and certificates left out

*Table 8. Run files and certificates left out of three folders.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| the other files of `data/avmin/reported/` | none | 3,340 files, 323,443,699 bytes | run files behind no released certificate or gate record; not needed to re-check |
| the other files of `data/mutation/reported/` | none | 1,709 files, 472,346,240 bytes | run files behind no released certificate; not needed to re-check |
| the other files of `data/labeller/runs/` | none | 529 files, 13,243,754 bytes, 251 of them certificates | certificates and run files that no released result needs; not needed to re-check |

The 529 files of `data/labeller/runs/` are of three kinds. First, 98 are certificates of four runs whose run records are released: `dev-20261008-review` (7), `dev-20261008-review-B` (24), `submin-20261014-B` (50) and `submin-20261014-C` (17). Those records name them. From these four runs, the release holds only the certificates that Appendix F.6 re-checked. Second, 326 files belong to 45 runs that hold no released certificate, and 153 of them are certificates. Third, 105 files lie directly in `data/labeller/runs/`, such as run logs and run scripts.

## 9. Working records with no logged hash

*Table 9. Working records left out.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| `research/opsbench/paper/h3b/H3B-RUNLOG.md` (177,425 bytes) | none | `954e0a1a8dc87c7e4f065efa060286e6a8937a61e01f7d3aefe721c40b0d8b8a` | private working log; the lines the paper cites and the run times are released in `research/opsbench/paper/h3b/H3B-RUNLOG-EXCERPT.md` |
| `research/opsbench/paper/h3b/PREREG-H3B-DECISIONS-2026-10-19.md` (25,650 bytes) | none | `f8e615f4817214376972fa876ec7a6b6f77ee3863fff2d712a3cd14e6546bfb5` | holds publication plans; no entry logged its hash |
| `research/opsbench/paper/h3b/SESSIONS.md` (112,562 bytes) | none | `0603a20bf89fe318505958977df258e9739672949216df6cdf033d0da87dbcae` | session bookkeeping; not needed to re-check |

## 10. Files that released lists, logs or certificates name, but this release does not hold

Some rows below belong to the **H1 contest**. That was an earlier study, in which automated auditors looked for known defects in the benchmark's tasks. The paper does not report it. A **realisation** is one copy of a task's shown files; a task's realisations differ only in measurement noise and data artefacts.

The last seven rows are working files of H3a's run. Its run log, `research/versions/e62ea83/opsbench/paper/h3a/H3A-RUNLOG.md`, names each with its SHA-256. Three of them are saved web captures.

*Table 10. Named files not in this release.*

| File | Logged in | SHA-256 | Reason |
|---|---|---|---|
| `AMEND-H1-3.md` of the H1 contest | `research/opsbench/headtohead/FREEZE-H1-v1c.sha256`, line 1 | `1da90e14de9518e7725861796083f7007014fde7bc3bcc53c7edb876c1a2649b` | a file of the H1 contest, which the paper does not report; not due |
| `run_auditor_bb.py` of the H1 contest | `research/opsbench/headtohead/FREEZE-H1-v1c.sha256`, line 2 | `f13b83219f156053f1b4bed5d83b292f25c9f8c62bb7ddd64e754a7200cee6e4` | a file of the H1 contest; not due |
| `AMEND-H1-4.md` of the H1 contest | `research/opsbench/headtohead/FREEZE-H1-v1d.sha256`, line 1 | `3849707aa6e0da8bda1127b286030c90e06bdba602513a59a1897aada4b88a0a` | a file of the H1 contest; not due |
| `ADJUDICATION-H1.md` of the H1 contest | `research/opsbench/headtohead/FREEZE-H1-adjudication.sha256`, line 1 | `ff1ffae3463d2250c2ef189ce0c91c198a209a303ae6b02f876bca469a415b1b` | a file of the H1 contest; not due |
| the realisations `r2/` and `r3/` of the H1 contest's last task, its "item" (26 files) | `research/opsbench/headtohead/d3-bundle.sha256`, lines 14 to 39 | the list holds them | files of the H1 contest; not due. Two of them, lines 14 and 27, are the logs `r2/data/historian.csv` (`8819c6fd…aeff`) and `r3/data/historian.csv` (`d4b5dc44…490a`); the other 24 have the same bytes as files released elsewhere |
| a copy of `validation/seqval.py` made for one run of the single-input ablation | `research/opsbench/headtohead/FREEZE-H1-p9.sha256`, line 3 | `5c6f172ffc86649e62f79ca58c85d49a28a031f16cb797bf2c25db2622cf7f58` | a working copy made for one run of the ablation; no catch-up manifest lists it; not due |
| `research/versions/a150a4e/opsbench/paper/h3a/entry/capture-20261019135421.txt` (288,223 bytes), a saved web capture of the page of pull request 30 of `raimondasl/worldparts` | H3a's run log, line 12 | `60927f281eeb6c9a7c46012289ea7514858f976a21f06528930d58849ac06635` | a saved copy of a web capture of a public page; not needed to re-check |
| `research/versions/a150a4e/opsbench/paper/h3a/entry/capture-20261019135609.txt` (64,310 bytes), a saved web capture of the public log | H3a's run log, line 12 | `563020590ddbc3a839a32b886a2f1640dc8c5d782d8f8cd7545954fa9dde64d7` | the same bytes as the public log at commit `6c9eb73` of `raimondasl/worldparts`, which a reader can check there |
| `research/versions/a150a4e/opsbench/paper/h3a/entry/capture-20261019140126.txt` (64,310 bytes), a saved web capture of the public log | H3a's run log, line 13 | `563020590ddbc3a839a32b886a2f1640dc8c5d782d8f8cd7545954fa9dde64d7` | the same bytes as the public log at commit `6c9eb73` of `raimondasl/worldparts`, which a reader can check there |
| `research/versions/a150a4e/opsbench/paper/h3a/transcript-scan/SCAN-INTERIM-20261022T160624Z.txt` (41,209 bytes), the interim scan's list of hits in AI working-session transcripts; a copy of the same bytes went to `data/h3b-handoff/from-operator/` | H3a's run log, lines 27 and 28 | `92352a6b52861197ec3e5639f4b65a131ef3150c5534d5e215df23e08fc561d3` | a working file of the scan; not needed to re-check; `research/opsbench/paper/PREREG-H3B.md`, section 3.3, sums up the scan |
| `data/h3b-handoff/from-operator/H3A-VALUES-FOR-H3B.txt` (3,067 bytes), a note of H3a's values for the H3b record | H3a's run log, line 28 | `51647d528889d69c75fe06d56ac8852641e006e45a59ce6edf26d2dee26dfdd2` | a working note; not needed to re-check |
| `data/h3b-handoff/from-operator/OPERATOR-ANSWER-20261022.txt` (5,629 bytes), the H3a run's answer to two questions on the interim scan | H3a's run log, line 29 | `e2a3f2aae9b1791b31e546860fde976be9da5f1bd08cf7bd15395447db022d9a` | a working record, which the run log sums up; not needed to re-check |
| `data/h3b-handoff/from-operator/SCOPE-SHA256-20261023.txt` (694 bytes), a note of the SHA-256 of two scope files | H3a's run log, line 39 | `511c8b711ae15ab1cae2f972db25302e18c694abb33fce4aa9febd798067e45d` | a working note; the two files are released in `data/h3b-handoff/from-operator/`, and the run log gives their SHA-256 |
