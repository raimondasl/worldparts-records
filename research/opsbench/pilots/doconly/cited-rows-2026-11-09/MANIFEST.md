# Retrieval manifest

Manifest started: 2026-11-09T07:50:54Z (UTC).

Limit for the paid or library route: zero. Only free, lawful copies count.

Client: generic user agent "retrieval-agent/1.0" (no personal name or email in any request). Tools: curl, git. Requests to any one site are spaced out.

## Conventions

- All captures were made on 2026-11-09 (UTC), between about 07:51Z and the time at the foot of this file.
- Routes are tried in the order of BRIEF.md: (1) the DOI, (2) the ISBN or report number, (3) the URL in the list, (4) another lawful route. "None given" means the list gives no identifier of that kind for the entry.
- Discovery services used: OpenAlex API (no key or email); the Figshare, Zenodo, GitHub, Read the Docs, Internet Archive and Software Heritage public APIs; one general web search engine for discovery. No service that needs an email address or account was used. Unpaywall and CORE were not used because they need an email address or API key.
- Excluded entries L3, L10, L15, L17 and L18 were not retrieved.
- sha256 values are listed per file. Sizes are in bytes.
- Downloaded files were not executed. The one executable in the set (L9) was saved with a `.data` suffix.
- Inspection deviation (L13): to confirm the edition I opened the L13 PDF with a file viewer that rendered the whole document, not only the title and copyright pages. The rendered text was not used for anything beyond identifying the edition, and nothing from it appears here. For L8, L12 and L14 only a page-1 image or thumbnail supplied by the repository was viewed. L1 was not opened at all.

---

## L1 — Abdel-Monim, Ead, Shabayek, "Effect of Time on Pipe Roughness", 17th Canadian Hydrotechnical Conference 2005

Status: **retrieved (accepted manuscript)**. The version is not confirmed. This is the copy deposited in the authors' institutional repository (Ain Shams University). Its record carries the list's ISBN, but the record does not say whether the PDF is the version printed in the proceedings. I did not open the file (no page-1 preview was available without opening the whole file). The mapping note should mark this entry. The owner may confirm the version from the title page.

Routes:
1. DOI: none given.
2. ISBN 978-1-60423-317-9: Curran Associates catalogue search (`https://www.proceedings.com/catalogsearch/result/?q=9781604233179`) returned HTTP 404, and Open Library has no edition record for the ISBN. The Curran reprint is a print or paid product, so it is over the limit.
3. URL in the list: none given.
4. Another lawful route: Ain Shams University institutional repository (DSpace), record `https://research.asu.edu.eg/handle/123456789/416` (dc.identifier.isbn 9781604233179, dc.date.issued 2005-08, type Conference Paper). Found through a web search. PDF fetched, HTTP 200.

Files:
| path | source URL | bytes | sha256 |
|---|---|---|---|
| files/L1/Abdel-Monim2005_EffectOfTimeOnPipeRoughness_ASU-123456789-416.pdf | https://research.asu.edu.eg/bitstream/123456789/416/1/EFFECT%20OF%20TIME%20ON%20PIPE%20ROUGHNESS.pdf | 276764 | bcf429eaffb693c52600b8201d1250bb5785283156b739b26a3004efca10b293 |

## L2 — Aisopou, Stoianov, Graham, Water Research 46(1) 2012, DOI 10.1016/j.watres.2011.10.058

Status: **for the owner**. The published version is paywalled, so it is over the limit. An accepted manuscript may exist in Imperial College's repository (Spiral), but Spiral served a CAPTCHA page, which I did not get around.

Routes:
1. DOI: doi.org → `https://linkinghub.elsevier.com/retrieve/pii/S0043135411006713` (HTTP 200, redirect page). OpenAlex lists the article as closed (`is_oa: false`, `any_repository_has_fulltext: false`). Its only other location is PubMed 22094001, which has no full text. No free published copy.
2. ISBN or report number: none given.
3. URL in the list: none given.
4. Another lawful route: Imperial College Spiral search (`https://spiral.imperial.ac.uk/discover?query=...`) returned HTTP 404 and a CAPTCHA page. Stopped there. A web search found only ScienceDirect, ResearchGate and Academia (user uploads, which do not count) and Wikidata.

Files: none.

## L4 — Belesaca, Astudillo-Salinas, Flow Measurement and Instrumentation 109, 103264, 2026, DOI 10.1016/j.flowmeasinst.2026.103264

Status: **for the owner**. OpenAlex reports the published version as open access (hybrid, licence CC BY-NC-ND), so it is free and within the limit. ScienceDirect served a bot check ("are you a robot") to this client, and I did not get around it. The owner can download the PDF from the article page in a browser.

Routes:
1. DOI: doi.org → `https://linkinghub.elsevier.com/retrieve/pii/S0955598626000786` → `https://www.sciencedirect.com/science/article/pii/S0955598626000786`, which returned HTTP 400 and redirected to `/user/error/ATN-20` (bot check). Stopped.
2. ISBN or report number: none given.
3. URL in the list: none given.
4. Another lawful route: OpenAlex lists no repository copy (`any_repository_has_fulltext: false`). A web search found arXiv 2512.09239, "Non-invasive Techniques for Flow Rate Measurement in Water Pipes: Protocol for a Systematic Review". That is the review's protocol, a different work, so it was not taken. ResearchGate hits are user uploads and do not count.

Files: none.

## L5 — Dandy, Wu, Simpson, Leonard, Water 15(1), 136, 2023, DOI 10.3390/w15010136

Status: **for the owner**. The published version is gold open access (CC BY) at MDPI, so it is free and within the limit. MDPI returned "Access Denied" (HTTP 403) to this client, and the University of Melbourne repository served an Incapsula bot check. I did not get around either.

Routes:
1. DOI: doi.org → `https://www.mdpi.com/2073-4441/15/1/136`. PDF URLs `https://www.mdpi.com/2073-4441/15/1/136/pdf` and `.../pdf?version=1672389021` (the OpenAlex `oa_url`) both returned HTTP 403 Access Denied.
2. ISBN or report number: none given.
3. URL in the list: none given.
4. Another lawful route: University of Adelaide repository handle `https://hdl.handle.net/2440/137373` (listed by OpenAlex as a submitted version) → `digital.library.adelaide.edu.au/handle/2440/137373` returned HTTP 404. University of Melbourne Minerva Access handle `https://hdl.handle.net/11343/333688` gave an Incapsula bot check, so I stopped. A Figshare API search by DOI and by title found nothing. DOAJ has a metadata record only.

Files: none.

## L6 — EPyT-Flow documentation, stable version (v0.17.2), Read the Docs, https://epyt-flow.readthedocs.io/en/stable/

Status: **retrieved**.

Version taken: the Read the Docs version `stable`. According to the Read the Docs API (`/api/v3/projects/epyt-flow/versions/stable/`) this is ref `v0.17.2` (a tag) at commit `e0d0a6c0b988b3d51b164cbaa3b9bd6ea0684750`. The latest successful build is id 34942313, finished 2026-10-05T11:09:43Z, at that commit. This matches the version the list names.

Routes:
1. DOI: none given.
2. ISBN or report number: none given.
3. URL in the list: `https://epyt-flow.readthedocs.io/en/stable/` returned HTTP 200. All pages were fetched (see below).
4. Another lawful route: the project source tree at the same commit, from GitHub codeload, so the site can be rebuilt. The commit is also archived in Software Heritage (`https://archive.softwareheritage.org/api/1/revision/e0d0a6c0b988b3d51b164cbaa3b9bd6ea0684750/`, HTTP 200). The Read the Docs PDF build of `stable` was also fetched.

Crawl method and reproducibility: the page list was taken from the `docnames` array in `searchindex.js` (44 pages), plus `genindex.html`, `py-modindex.html` and `searchindex.js`. All 37 images referenced by `src="_images/..."` in those pages were also fetched. Theme CSS, JS, fonts and `_sources/*.txt` were not fetched. A third party could not reproduce this crawl byte for byte. Read the Docs serves `stable` from whatever build is current, so a later build or tag would replace these pages, and the served HTML includes Read the Docs-injected elements that can change between requests. The source tarball at the commit is the reproducible reference.

Files (source URL for `html/<path>` is `https://epyt-flow.readthedocs.io/en/stable/<path>`):
| path | source URL | bytes | sha256 |
|---|---|---|---|
| files/L6/epyt-flow-stable-v0.17.2.pdf | https://epyt-flow.readthedocs.io/_/downloads/en/stable/pdf/ | 2533734 | cce65560e12e010dad028a1662a960db853f1821e46b5b7e6ecb0d2f482963bf |
| files/L6/EPyT-Flow-e0d0a6c0b988b3d51b164cbaa3b9bd6ea0684750.tar.gz | https://codeload.github.com/WaterFutures/EPyT-Flow/tar.gz/e0d0a6c0b988b3d51b164cbaa3b9bd6ea0684750 | 5181509 | 30899edb2bf4bf7b337c9d82323cc7d9ed3e45187ef5383e9cf344616b574d48 |
| files/L6/html/basicusage.html | (stable)/basicusage.html | 12845 | 512d0396c376daba70f5c6e726ffc79e345e7114af0b2346dd47fa6d8f5d395f |
| files/L6/html/epyt_flow.data.benchmarks.html | (stable)/epyt_flow.data.benchmarks.html | 102064 | 554f6bbe4b7c8e1dfb3389b1d08980d80b510fe155ec6b708c07e1ce56d0acba |
| files/L6/html/epyt_flow.data.html | (stable)/epyt_flow.data.html | 124134 | 981cc06fd7916bbe9d37bfa0c0493c2b495a8c9da80ad1c779d1851554352e00 |
| files/L6/html/epyt_flow.gym.html | (stable)/epyt_flow.gym.html | 37040 | eeeab54629badc35b972cf38dca9462f0760354f61e1b7326f2ba476729098f2 |
| files/L6/html/epyt_flow.html | (stable)/epyt_flow.html | 408714 | 8b19602dac7e3d4a8e14af219422d7a91a58be56db7bedac4903fd911b4aca29 |
| files/L6/html/epyt_flow.rest_api.html | (stable)/epyt_flow.rest_api.html | 62362 | 78fc122934a856b082446c5984fbc1cd94f6e030ee054efd5c2e0b451a048e78 |
| files/L6/html/epyt_flow.rest_api.scada_data.html | (stable)/epyt_flow.rest_api.scada_data.html | 91311 | 20069bcb0b3e0aefdc3aff6b36ed5e522a1c6b6067c966121487eade0abdbbf1 |
| files/L6/html/epyt_flow.rest_api.scenario.html | (stable)/epyt_flow.rest_api.scenario.html | 107835 | e3a8ddfdf7bb4f9d51889d163be4250ba6b66f0274f5f44655888e909fb414a0 |
| files/L6/html/epyt_flow.simulation.events.html | (stable)/epyt_flow.simulation.events.html | 186675 | 388c407db6dd3f7e2c6db4ddde195a72f2257cc88250c2ee7a0494d9d4a9445a |
| files/L6/html/epyt_flow.simulation.html | (stable)/epyt_flow.simulation.html | 470934 | b14a1c630333bc13f68a5bd43a116229c7299bfa1b1e1f461e504295ea4ef7d3 |
| files/L6/html/epyt_flow.simulation.scada.html | (stable)/epyt_flow.simulation.scada.html | 324965 | 0eac632f33af45f0d1613220822a8864de6c2c7428f36f33b3464404cbbe7aa2 |
| files/L6/html/epyt_flow.uncertainty.html | (stable)/epyt_flow.uncertainty.html | 202282 | 8b11c69b838128fca10db74e3103e7738deb3b90076171a8e60025b552845028 |
| files/L6/html/epyt_flow.visualization.html | (stable)/epyt_flow.visualization.html | 138055 | 226f7b36c23e82e7f09002c5d8cd6501d52fd5013cd203e999038f89a15e2ee4 |
| files/L6/html/genindex.html | (stable)/genindex.html | 203478 | a3625c50d868d43ae0ce0ee3941e54f463ce4edbb469be5d7fded0478c1fef87 |
| files/L6/html/index.html | (stable)/index.html | 18919 | 733c272ebec69bda014a00959186b8da580114bd401605bda793615380cb0b78 |
| files/L6/html/installation.html | (stable)/installation.html | 9760 | c05f2bd48bcecca005079d4945ee69bc1ebc56e94c73eedad2b3071701e99271 |
| files/L6/html/py-modindex.html | (stable)/py-modindex.html | 18972 | 83c2fee79e4c076abb8c68dad28a08344c77590ad3ab45fb84284a3cbf2baa95 |
| files/L6/html/searchindex.js | (stable)/searchindex.js | 287150 | b069c13d6aa87f7b4b21c205804b762b1426f26d53d15905cba292668d882087 |
| files/L6/html/tut.control.html | (stable)/tut.control.html | 41991 | ff91830e687fceab1e04f5a6e0077ac1238823fa818806e9498fc0be0da2445d |
| files/L6/html/tut.events.html | (stable)/tut.events.html | 66060 | d1a84da717b4834e4fb9504a8709dc1bdda1c35a4c50ad7b9c7ffa4f14fc1ab4 |
| files/L6/html/tut.features.html | (stable)/tut.features.html | 13241 | 65c9f0e5843c9c0bb35ffab2c36b2b2f55adfd89688c12f516fb370b5327a5b6 |
| files/L6/html/tut.intro.html | (stable)/tut.intro.html | 13628 | 8c338665b4247ae221f6e374435aabd7ad5a9a667053f42d45012550da2876ee |
| files/L6/html/tut.quality.html | (stable)/tut.quality.html | 30314 | dec2e6b0a5ef093a4b106fdaf682727783a00cc44fc67fb3a8101531e0542768 |
| files/L6/html/tut.restapi.html | (stable)/tut.restapi.html | 30925 | ce4d97ad99f9a525564ed304c1e18a9de6f2c930aa5eb8bcd303994c560f4c5c |
| files/L6/html/tut.scada.html | (stable)/tut.scada.html | 75753 | 2d12a136abe2c44975896041ae93bee553dcd77ecee0fb52d0cea71ea93a50b3 |
| files/L6/html/tut.scenarios.html | (stable)/tut.scenarios.html | 64589 | 697ebf3ba36a2714ccafede3d1ef2facedf08d6c7d1826e1eb9ab0357215f218 |
| files/L6/html/tut.serialization.html | (stable)/tut.serialization.html | 21442 | 39bb856445f5ad4c26ed33bb4872ce8bb76e10d536fd9a043032961495a12852 |
| files/L6/html/tut.uncertainty.html | (stable)/tut.uncertainty.html | 26554 | d273d990e4f1a92eda14b2f5bfae43f5b21d2345e7a00bb89b7f2066b16ed684 |
| files/L6/html/tut.visualization.html | (stable)/tut.visualization.html | 41110 | aa508f40a76626639acd7515b7e24624bc554790d0e2423c277fa1736d694cc2 |
| files/L6/html/tutorial.html | (stable)/tutorial.html | 16453 | beedc1036225c6f99b775374c716fa495f3c6fd8dfa49d5b4dfb145d60f97e7f |
| files/L6/html/examples/abrupt_leakage.html | (stable)/examples/abrupt_leakage.html | 19148 | ddc2c9e47076d318e536e1f779b2c9e86d2c4ee132824e8b144d292d5f28fe44 |
| files/L6/html/examples/arsenic_contamination.html | (stable)/examples/arsenic_contamination.html | 23523 | 801aecce2d40c8b7b8579bff9bb8a2f621143679ae8bfa00d6a1f53fbbddd61f |
| files/L6/html/examples/basic_usage.html | (stable)/examples/basic_usage.html | 22384 | 9188d99bb6abf724de5f5bde00466dcc4009021daf2d4222e6e4c1654657ab03 |
| files/L6/html/examples/chlorine_injection.html | (stable)/examples/chlorine_injection.html | 17971 | bcfb40ae7c08a4eccd710f945761aacbefe5f17fd5c79b30264da9a7d6c48e0c |
| files/L6/html/examples/complex_control_example.html | (stable)/examples/complex_control_example.html | 27300 | f40aa5ed00aa91ef4ffc4be99b6208df70dc50944e77dd448c82a6f5af107927 |
| files/L6/html/examples/custom_control_example.html | (stable)/examples/custom_control_example.html | 23174 | a09ba8556293a55572517dc04ce6e902e44bcccd8654d6b58ecb4a49b8af4d40 |
| files/L6/html/examples/net2-cl2_example.html | (stable)/examples/net2-cl2_example.html | 6308442 | 25fcd6530fbc59cc9fb3817ad8bcddfccd4085018f4f111a4033c9f399adfaae |
| files/L6/html/examples/network_topology.html | (stable)/examples/network_topology.html | 30427 | b7541cc700c0b0278c4c8eb90107771227589bb1a2eae35094b2c16f87fb1b21 |
| files/L6/html/examples/plot_network.html | (stable)/examples/plot_network.html | 13888 | 10fc8d482b486699fe55ac296f624f8157263506c73e23e0ccc159cdf4724742 |
| files/L6/html/examples/pump_states.html | (stable)/examples/pump_states.html | 19166 | aba8de1718ddd8c66a0ec5b45efe080264e011d8a9ef6c67a80351758898cad1 |
| files/L6/html/examples/sensor_fault.html | (stable)/examples/sensor_fault.html | 17794 | 27dd4a322baea90c0c786f756ed14d9464b49cc0efd1858fa4c87f8c9364ac21 |
| files/L6/html/examples/sensor_override_attack.html | (stable)/examples/sensor_override_attack.html | 20138 | 0bb2173ac55937531fd3439c22b2d461ff784e942d652d9faea28ca80fc79af6 |
| files/L6/html/examples/sensor_replay_attack.html | (stable)/examples/sensor_replay_attack.html | 22929 | 64d46777000c56e27d5bea6b165525e3e7f4357e359f7a138889b1c8acdfae92 |
| files/L6/html/examples/simple_control_example.html | (stable)/examples/simple_control_example.html | 21777 | 8a1091a6f81faa2dadb03225a1f89c3521454e9d6b751ad7c7aa6cee2e5cfc77 |
| files/L6/html/examples/uncertainties.html | (stable)/examples/uncertainties.html | 19341 | 4cfdc4674ba7d08a3724754ea7686823577518ff4d04581a2c69479ea8b04083 |
| files/L6/html/examples/visualization.html | (stable)/examples/visualization.html | 20906315 | d5ea8341de5624caba85df2c856eac82164fb8eec1918cb0b4957afa11dad423 |
| files/L6/html/examples/water_age.html | (stable)/examples/water_age.html | 16719 | 22c18b84599a48ed0c377ee9b60fa58e8f14dbdf96eb2e68a902621b2915ee61 |
| files/L6/html/_images/anytown_flow_rate_plot.png | (stable)/_images/anytown_flow_rate_plot.png | 104502 | 27fbb37128fb687ac786fb832e2af57c1e276f509460876aab61a170c53f61a3 |
| files/L6/html/_images/anytown_plot.png | (stable)/_images/anytown_plot.png | 69767 | c71f8001a47a110d38cb2fe2ffcb74440c0ad5dd348eb2876b39521623f0c6af |
| files/L6/html/_images/anytown_pressure_plot.png | (stable)/_images/anytown_pressure_plot.png | 87037 | 6f6f8984ffe9b915f0266c8b8f5b0c877787e3d840d83f28f309cf5ce26780bb |
| files/L6/html/_images/examples_abrupt_leakage_18_0.png | (stable)/_images/examples_abrupt_leakage_18_0.png | 13541 | e4835bbe3921e95660bd4eca3292aa561744a94060763f47d9f54a5b2c0d51aa |
| files/L6/html/_images/examples_arsenic_contamination_18_0.png | (stable)/_images/examples_arsenic_contamination_18_0.png | 160620 | 420bf9246b7c3041cc4a263d892bee6b9aafd6086133cf8a1008259e61964280 |
| files/L6/html/_images/examples_arsenic_contamination_19_0.png | (stable)/_images/examples_arsenic_contamination_19_0.png | 43753 | 8d15c91466ca75c24526ac1660f0e3645cb48f482690d86b910d3d9429ada454 |
| files/L6/html/_images/examples_basic_usage_19_0.png | (stable)/_images/examples_basic_usage_19_0.png | 50873 | d2e20aeb2e490dc756b96fcbd0c1b444090fb4ad2da7a2297f621042a9b226e4 |
| files/L6/html/_images/examples_basic_usage_21_0.png | (stable)/_images/examples_basic_usage_21_0.png | 36014 | 69214aa03c20ac78ef413167c3b6a8481d1a7f6a05899e91e104c0c70e1c5a04 |
| files/L6/html/_images/examples_chlorine_injection_20_0.png | (stable)/_images/examples_chlorine_injection_20_0.png | 73490 | 1b97de4fdd21bfac929e6d4678d1245e7c6bb043f7d7e7fca829ff15571f41cc |
| files/L6/html/_images/examples_complex_control_example_22_0.png | (stable)/_images/examples_complex_control_example_22_0.png | 12137 | 2a1a5910a977b523bbfc82957a3250b72306cf4d829b31a19b9f6f6eaece0e9a |
| files/L6/html/_images/examples_complex_control_example_23_0.png | (stable)/_images/examples_complex_control_example_23_0.png | 25449 | 94959fd5829c07c26022ca362e185c2db58d9117f90d79e42ccdc8ab224f1932 |
| files/L6/html/_images/examples_custom_control_example_19_0.png | (stable)/_images/examples_custom_control_example_19_0.png | 12268 | 3eb3d14e447ba24fbb305c4a53b864c03ef54c684a143fa7f96ef944575a9f6f |
| files/L6/html/_images/examples_custom_control_example_20_0.png | (stable)/_images/examples_custom_control_example_20_0.png | 22594 | d0aa7f4e60877eef00540c2e79eeb31691e24186ad910a7c43d4bbe92123ba1d |
| files/L6/html/_images/examples_net2-cl2_example_14_0.png | (stable)/_images/examples_net2-cl2_example_14_0.png | 47082 | 72d48aea8cb14085a1188bc735e09058bcfc0a2260e965aac7ae8eae5906d367 |
| files/L6/html/_images/examples_plot_network_10_0.png | (stable)/_images/examples_plot_network_10_0.png | 106487 | db57387f19484521bfee11a433ebbf0486efe48dcc6c17f97a971ff39ffb4a21 |
| files/L6/html/_images/examples_pump_states_18_0.png | (stable)/_images/examples_pump_states_18_0.png | 11865 | ce162dcc46197819f92ed32a1f4ae7806719a9e2bce06d1dd93fc124fdf47b52 |
| files/L6/html/_images/examples_pump_states_18_1.png | (stable)/_images/examples_pump_states_18_1.png | 36342 | f65896002025954c405c0765f90e1dc41b239b0a74ea0d780b47e020ca364571 |
| files/L6/html/_images/examples_sensor_fault_16_0.png | (stable)/_images/examples_sensor_fault_16_0.png | 15765 | 1d0131ea4e6a43d76ae8761e94dfef9d012bd497d7428c5808c909d2fc377563 |
| files/L6/html/_images/examples_sensor_override_attack_14_0.png | (stable)/_images/examples_sensor_override_attack_14_0.png | 32599 | 2b51b079a21741dc1e8c65cf7e951330b213d78359cb173f51c14ba33ea802de |
| files/L6/html/_images/examples_sensor_override_attack_16_0.png | (stable)/_images/examples_sensor_override_attack_16_0.png | 40127 | 80df18cc8492896a0a5da8aa0d6e206d9786a28ea062b9c83564491da4293dfe |
| files/L6/html/_images/examples_sensor_replay_attack_17_0.png | (stable)/_images/examples_sensor_replay_attack_17_0.png | 25761 | 949203262463e4e0ee5a1e323454860f05f0de01153af33b48b7586d31f10231 |
| files/L6/html/_images/examples_sensor_replay_attack_19_0.png | (stable)/_images/examples_sensor_replay_attack_19_0.png | 15638 | 782c388d188927cc4fd080d28081b0a4443b4b5afaaef996673036771b72a561 |
| files/L6/html/_images/examples_sensor_replay_attack_21_0.png | (stable)/_images/examples_sensor_replay_attack_21_0.png | 14765 | 3220d475a44838b4a45efeb88341c5eada5dddd28aa6d27f537baae90d3b9949 |
| files/L6/html/_images/examples_simple_control_example_20_0.png | (stable)/_images/examples_simple_control_example_20_0.png | 16489 | 498a1d7ae522733fd040da0873bd43129d83e4a6743bf4f0288d4b014b6b7887 |
| files/L6/html/_images/examples_simple_control_example_21_0.png | (stable)/_images/examples_simple_control_example_21_0.png | 26394 | 9ad47f81fb9b42ddb3522b80bd1fbc43f310524a22bf132d0cab38a389f11e20 |
| files/L6/html/_images/examples_uncertainties_14_0.png | (stable)/_images/examples_uncertainties_14_0.png | 47451 | 92874cadaa76d04d6557a18e48755225c1051e0ba57e568654eef6435ca98193 |
| files/L6/html/_images/examples_visualization_10_0.png | (stable)/_images/examples_visualization_10_0.png | 106487 | db57387f19484521bfee11a433ebbf0486efe48dcc6c17f97a971ff39ffb4a21 |
| files/L6/html/_images/examples_visualization_12_0.png | (stable)/_images/examples_visualization_12_0.png | 116737 | 7d9ad41e27eeccfff98058afc3bc4a2c4ca0ac0d09004a678402c2892b285694 |
| files/L6/html/_images/examples_visualization_14_0.png | (stable)/_images/examples_visualization_14_0.png | 109002 | 0d9947fba839cb6c133075fd22fc3c06aa699f926f2d60298c71448c840eb075 |
| files/L6/html/_images/examples_visualization_16_0.png | (stable)/_images/examples_visualization_16_0.png | 101095 | 812ab84e58880c6faf8d41fd9e3f0e840998c9ac4649c9ae4ea047a9b9337043 |
| files/L6/html/_images/examples_visualization_18_0.png | (stable)/_images/examples_visualization_18_0.png | 102541 | cb55e8ef4a831a6b741dc3dbe32d61990e1eeaa5ec3035e79f668468775ad8e9 |
| files/L6/html/_images/examples_visualization_19_0.png | (stable)/_images/examples_visualization_19_0.png | 79621 | bb060880a0a9566a820d1dd91191dce2576caeecbf3e6721ed646e31e9418c09 |
| files/L6/html/_images/examples_visualization_21_0.png | (stable)/_images/examples_visualization_21_0.png | 102475 | c7bb966524e1576ac2775457bffc17feecc7f5dc483e9e2eacef1ea21a9479eb |
| files/L6/html/_images/examples_visualization_23_0.png | (stable)/_images/examples_visualization_23_0.png | 30678 | cfdeab4429f41ecc761d2baadc2335b65f4ca64497005d2479237f106bc47d51 |
| files/L6/html/_images/examples_visualization_25_0.png | (stable)/_images/examples_visualization_25_0.png | 25141 | bbbe097281ee00e505690a1f0e3e9de2ddeff374f1d85a3ca40520db2b67028a |
| files/L6/html/_images/examples_water_age_16_0.png | (stable)/_images/examples_water_age_16_0.png | 31442 | 718bd511bcfd84c59d5eb2e04e2912b3f8d29c8c124cbf5053fc51c6ec00dff2 |
| files/L6/html/_images/net1_plot.png | (stable)/_images/net1_plot.png | 14619 | 70f1c9e39c85237c3211a018a9a93a495ace03b7fd4adfda8c53b609f2f438ad |

## L7 — Fitzgerald, Kingsley, Umans, Electric Machinery, 6th edition, McGraw-Hill, 2003, ISBN 978-0-07-366009-7

Status: **over the limit** (can be had only by paying or borrowing).

Routes:
1. DOI: none given.
2. ISBN 978-0-07-366009-7: Open Library edition record OL7308089M (McGraw-Hill, 704 pp.) exists, with no free full text. Internet Archive advanced search for isbn 9780073660097 / 0073660094 found 0 items. A lending copy would be borrowing in any case, which the limit excludes.
3. URL in the list: none given.
4. Another lawful route: publisher site search `https://www.mheducation.com/search.html?searchQuery=9780073660097` returned HTTP 200 but builds its results with scripts, so no result was visible to this client. This is a commercial textbook with no known free lawful copy.

Files: none.

## L8 — Giustolisi, Savic, Kapelan, Journal of Hydraulic Engineering 134(5), 626–635, 2008, DOI 10.1061/(ASCE)0733-9429(2008)134:5(626)

Status: **retrieved (accepted manuscript)**, with a caveat. The published version at ASCE is not free (over the limit). The copy taken is the authors' manuscript deposited in the University of Exeter repository (ORE). From the repository's page-1 thumbnail it is an author manuscript bearing the journal manuscript number HYENG-07-6263. The deposit metadata does not say whether it is the accepted or the submitted version (the ORE "Version" field is empty, and OpenAlex labels it `submittedVersion`). The mapping note should mark this entry. If the owner finds it is a submitted (pre-review) version, it does not count under the rules.

Routes:
1. DOI: doi.org → `https://ascelibrary.org/doi/10.1061/%28ASCE%290733-9429%282008%29134%3A5%28626%29` returned HTTP 403. OpenAlex lists it as closed.
2. ISBN or report number: none given.
3. URL in the list: none given.
4. Another lawful route: ORE handle `http://hdl.handle.net/10871/9763` → Figshare-hosted ORE article 29697959 (`https://ore.exeter.ac.uk/articles/journal_contribution/Pressure-driven_Demand_and_Leakage_Simulation_for_Water_Distribution_Networks/29697959`, Figshare version 1, posted 2025-07-30, notes "Copyright © 2008 American Society of Civil Engineers"). File fetched through the Figshare API download URL. MD5 e668b0d5fe47abf54dff6882483f2a23 matches the repository's supplied_md5.

Files:
| path | source URL | bytes | sha256 |
|---|---|---|---|
| files/L8/Giustolisi2008_ORE-Exeter_10871-9763.pdf | https://ndownloader.figshare.com/files/56706164 | 294828 | dbd0b28ef6ad381c524ef84ab23662516da1131f4759f678b1fa583d99de1b0e |

## L9 — KIOS Research, BattLeDIM code repository, GitHub, https://github.com/KIOS-Research/BattLeDIM

Status: **retrieved**.

Commit taken: the list names no commit, so I took the head of the default branch `master` at retrieval: commit `ea81f544debb21587e09c32801ce605f8305720a` (2022-07-14T15:05:57Z, "Update README.md"; last push to the repository 2022-08-04). The commit is also archived in Software Heritage (`https://archive.softwareheritage.org/api/1/revision/ea81f544debb21587e09c32801ce605f8305720a/`, HTTP 200).

Routes:
1. DOI: none given.
2. ISBN or report number: none given.
3. URL in the list: GitHub repository. A `git clone` could not be run in this environment, so I fetched the tree at the commit as a tarball from GitHub codeload. Four paths in the tree are Git LFS pointers (`.gitattributes` tracks `*.inp` and `dataset_generator.exe`). Their LFS content was fetched from `media.githubusercontent.com` at the same commit, and each file's sha256 equals its LFS pointer oid.
4. Another lawful route: not needed beyond the Software Heritage check.

Note: `files/L9/lfs/dataset_generator.exe.data` is the LFS content of `Dataset Generator/dataset_generator.exe`. It was renamed so that it cannot be run by accident, and it was not executed. The tarball also contains Windows executables and DLLs (`Scoring Algorithm/epanet_matlab/...`). The tarball was listed, not unpacked, and none of its files was run.

Files:
| path | source URL | bytes | sha256 |
|---|---|---|---|
| files/L9/BattLeDIM-ea81f544debb21587e09c32801ce605f8305720a.tar.gz | https://codeload.github.com/KIOS-Research/BattLeDIM/tar.gz/ea81f544debb21587e09c32801ce605f8305720a | 33962979 | e9a3f5ac17f4924fe3548117203f75a813351ac30769025255010d0eb9a6b8ac |
| files/L9/lfs/L-TOWN_v2_Model.inp (tree path `Dataset Generator/L-TOWN_v2_Model.inp`) | https://media.githubusercontent.com/media/KIOS-Research/BattLeDIM/ea81f544debb21587e09c32801ce605f8305720a/Dataset%20Generator/L-TOWN_v2_Model.inp | 409786 | 1b9ba161e3aebe02a916876d60c2126ee76f75e9f0d23c9ec4dfffd59cc0c366 |
| files/L9/lfs/L-TOWN_v2_Real.inp (tree path `Dataset Generator/L-TOWN_v2_Real.inp`) | https://media.githubusercontent.com/media/KIOS-Research/BattLeDIM/ea81f544debb21587e09c32801ce605f8305720a/Dataset%20Generator/L-TOWN_v2_Real.inp | 177151858 | 0570538d93246d452e740316ffec66dabc17526b18c47384a083e76061551023 |
| files/L9/lfs/dataset_generator.exe.data (tree path `Dataset Generator/dataset_generator.exe`) | https://media.githubusercontent.com/media/KIOS-Research/BattLeDIM/ea81f544debb21587e09c32801ce605f8305720a/Dataset%20Generator/dataset_generator.exe | 103312071 | 7a34d7fa7a1d385c0e247b1d6cc90b9957cc6568596669978b01487312a1e1ea |
| files/L9/lfs/L-TOWN.inp (tree path `Scoring Algorithm/competition_data/L-TOWN.inp`) | https://media.githubusercontent.com/media/KIOS-Research/BattLeDIM/ea81f544debb21587e09c32801ce605f8305720a/Scoring%20Algorithm/competition_data/L-TOWN.inp | 412164 | 6cc586edcb18d7aa094f653bf2e45608950559e7c1f151c96c80a67f635283e2 |

## L11 — Lane, "Understanding Pressure Sensor Accuracy, Precision, Resolution & Drift", On The Level blog, Solinst, 2019

Status: **retrieved** (the page as captured).

Version: the live page as captured on 2026-11-09. Page metadata: `article:published_time` 2019-06-03T13:00:19+00:00, `article:modified_time` 2026-08-26T15:51:51+00:00. The page has been modified since 2019.

Routes:
1. DOI: none given.
2. ISBN or report number: none given.
3. URL in the list: HTTP 200, no redirect. The HTML and the six images in the article body (wp-content/uploads) were fetched. Theme CSS, JS and fonts were not.
4. Another lawful route: Internet Archive availability API reports a capture at 20261030065511. This was noted for reference only and not fetched.

Reproducibility: a later visit to the live page may differ (the page is edited over time and served dynamically). A third party could not reproduce this capture byte for byte.

Files:
| path | source URL | bytes | sha256 |
|---|---|---|---|
| files/L11/solinst-onthelevel-pressure-sensor-accuracy.html | https://www.solinst.com/onthelevel-news/water-level-monitoring/water-level-datalogging/understanding-pressure-sensor-accuracy-precision-resolution-drift/ | 104324 | 46b33342545b3e8153a953094afb5505eda665f291aa18a79be0125c80a62f6f |
| files/L11/images/levelogger6-and-levelvent6-1024x298.webp | https://www.solinst.com/onthelevel-news/wp-content/uploads/2019/06/levelogger6-and-levelvent6-1024x298.webp | 13034 | a9092ef5b59fdb5764504b5a0c9ff992af873e9ac4d6071cbb3052748041fa24 |
| files/L11/images/Pressure-Sensor-Accuracy.jpg | https://www.solinst.com/onthelevel-news/wp-content/uploads/2012/03/Pressure-Sensor-Accuracy.jpg | 17929 | 33a788694e1777fded42caf94f01c7e60f6d2843fab630f3c9af441325c0fc78 |
| files/L11/images/Pressure-Sensor-Accuracy-2.jpg | https://www.solinst.com/onthelevel-news/wp-content/uploads/2012/03/Pressure-Sensor-Accuracy-2.jpg | 13408 | a272a8855e84d82601b568354ca5c2dd604ee26721367a5a40900ff2f52503f5 |
| files/L11/images/Pressure-Sensor-Drift.jpg | https://www.solinst.com/onthelevel-news/wp-content/uploads/2012/03/Pressure-Sensor-Drift.jpg | 13000 | ad8d9555d66bebaa9261c390fcde92f42df012959e9f2fb952b3d66f17fe58eb |
| files/L11/images/solinst-3001-levelogger-6-series.webp | https://www.solinst.com/onthelevel-news/wp-content/uploads/2019/06/solinst-3001-levelogger-6-series.webp | 30654 | 1b5c538bcd6e564193b2c51541348997870d48554e30f0ab857761ae5a3c966d |
| files/L11/images/datalogger-settings-offset-1024x772.webp | https://www.solinst.com/onthelevel-news/wp-content/uploads/2019/06/datalogger-settings-offset-1024x772.webp | 48194 | edb135389dd923e25d5a780f61ce1d8999bdc497550086f0b06dc6836b1097e6 |

## L12 — Reppa, Polycarpou, Panayiotou, "Sensor Fault Diagnosis", Foundations and Trends in Systems and Control 3(1-2), 1–248, 2016, DOI 10.1561/2600000007

Status: **retrieved (accepted manuscript)**. The published version (now Publishers / Emerald) is not free (over the limit). The copy taken is the authors' own deposit on Zenodo (record 1256703, which carries the article DOI, CC BY 4.0, EU-funded open-access deposit, KIOS community). From the repository's page-1 image it is a pre-publication manuscript in the publisher's template: "Vol. XX, No. XX (2016) 1–247" and "DOI: 10.1561/XXXXXXXXXX", against the published 1–248. It is therefore not the published version. The deposit does not use the words "accepted manuscript", but the filename is `FTinSC_r5.pdf` (revision 5). The mapping note should mark this entry.

Routes:
1. DOI: doi.org → `https://www.emerald.com/ftsys/article/3/1-2/1/1332406/Sensor-Fault-Diagnosis` returned HTTP 403. OpenAlex: published location not open access. Green open-access location: Zenodo 1256703.
2. ISBN or report number: none given.
3. URL in the list: none given.
4. Another lawful route: Zenodo record `https://zenodo.org/records/1256703` (version: the only version, recid 1256703, concept 1256702, record revision 10, modified 2024-08-02). MD5 0a22175c68e7ad5da113029e12c11ff4 matches the Zenodo checksum.

Files:
| path | source URL | bytes | sha256 |
|---|---|---|---|
| files/L12/FTinSC_r5.pdf | https://zenodo.org/api/records/1256703/files/FTinSC_r5.pdf/content | 14484999 | e0b84b32bdea6befdc08b4f3fc5ae4eca305bd191a78a3ed14c5d62d0fc37ff4 |

## L13 — Rossman, EPANET 2 Users Manual, U.S. EPA, 2000, Report EPA/600/R-00/057

Status: **retrieved**. Edition confirmed from the title page: "EPA/600/R-00/057, September 2000, EPANET 2 Users Manual, Lewis A. Rossman".

Routes:
1. DOI: none given.
2. Report number EPA/600/R-00/057: EPA Science Inventory record `https://cfpub.epa.gov/si/si_public_record_Report.cfm?Lab=NRMRL&dirEntryId=95662` (HTTP 200; citation with EPA number EPA/600/R-00/057; its download link points to an old EPA page). A search for the report number led to EPA NSCEP/NEPIS document P1007WWU. The PDF was fetched from the government archive (HTTP 200). PDF XMP title "EPANET 2 Users Manual".
3. URL in the list: none given.
4. Another lawful route: covered by the EPA government archive above. Other copies seen in search results (university course pages, utility sites, slide-sharing) are not lawful or acceptable routes under the rules and were not used.

Files:
| path | source URL | bytes | sha256 |
|---|---|---|---|
| files/L13/EPA-600-R-00-057_EPANET2_Users_Manual_NEPIS-P1007WWU.pdf | https://nepis.epa.gov/Adobe/PDF/P1007WWU.pdf | 707300 | 8979bbaea5667c44bf2330a0a552baac9c31d2448e09d196a12ec4098a6ca145 |

## L14 — Vrachimis, Kyriakou, Eliades, Polycarpou, "LeakDB", 1st International WDSA/CCWI 2018 Joint Conference, Zenodo, 2018, DOI 10.5281/zenodo.1313116

Status: **retrieved**. The list names the Zenodo deposit itself (DOI 10.5281/zenodo.1313116), and that deposit's file is the one taken. The repository's page-1 image confirms the conference header, title and authors.

Routes:
1. DOI: doi.org → `https://zenodo.org/record/1313116` (HTTP 302 → record). Version: record 1313116, concept DOI 10.5281/zenodo.1313115, latest and only version (`is_last: true`), published 2018-07-16, record revision 19, CC BY 4.0. MD5 6bd39d60289e797202f8cd8e9edb45d2 matches the Zenodo checksum.
2. ISBN or report number: none given.
3. URL in the list: none given (the DOI is the locator).
4. Another lawful route: OpenAlex lists only Zenodo locations. Nothing further was needed.

Files:
| path | source URL | bytes | sha256 |
|---|---|---|---|
| files/L14/Vrachimis_CCWI-WDSA2018.pdf | https://zenodo.org/api/records/1313116/files/Vrachimis_CCWI-WDSA2018.pdf/content | 315627 | 01a27d23648b506986f7480716a33f8ed5feba93259f1903daad30c9c870c20e |

## L16 — WNTR documentation, version 1.5.0, U.S. EPA and Sandia National Laboratories, https://usepa.github.io/WNTR/

Status: **retrieved**, with a caveat on the rendered pages. The list names version 1.5.0. The live site at the URL in the list no longer serves 1.5.0: on 2026-11-09 its pages carry version label "1.5.1dev", because the site is rebuilt from the development branch by GitHub Actions and is not kept per version. The complete documentation at 1.5.0 was taken as the source tree at the 1.5.0 release tag (it includes the `documentation/` Sphinx sources, 150 files). A partial set of rendered 1.5.0 pages was taken from the Internet Archive. The mapping note should say that the rendered site at 1.5.0 is only partly captured, and that the source tree at the tag is the complete reference.

Version taken: release tag `1.5.0` (GitHub release published 2026-07-01T18:08:18Z), commit `388958845c3209ace9a5bd1b105097977eec2d67`. The commit is also archived in Software Heritage (`https://archive.softwareheritage.org/api/1/revision/388958845c3209ace9a5bd1b105097977eec2d67/`, HTTP 200). Every rendered page kept carries `<meta name="docsearch:version" content="1.5.0">`. The live page carries 1.5.1dev.

Routes:
1. DOI: none given.
2. ISBN or report number: none given.
3. URL in the list: `https://usepa.github.io/WNTR/` returned HTTP 200, but the version label is 1.5.1dev, which is not the version named. Only the index page was saved, as evidence of this (`files/L16/live-index-2026-11-09.html`). The repository has no `gh-pages` branch (GitHub API: "Branch not found"). The pages are deployed by the workflow `.github/workflows/build_deploy_pages.yml`, so no per-version copy of the built site is published.
4. Another lawful route: (a) the source tree at tag 1.5.0 from GitHub codeload. (b) The Internet Archive (public archive). The CDX index for `usepa.github.io/WNTR/*` from 2026-07-01 to 2026-11-09 lists captures between 2026-07-13 and 2026-10-30, all showing 1.5.0 where a version is shown. For each HTML page I planned to take the latest capture in that window, plus 13 images and 2 PDF downloads: 137 items in all (1 + 76 API pages + 36 other pages + 9 `_modules` + 13 images + 2 PDFs), fetched as raw `id_` captures. 93 HTML pages were fetched completely (each checked to end in `</html>` and to carry version 1.5.0). 2 returned HTTP 302 to another timestamp (`apidoc/wntr.metrics.topographic.critical_ratio_defrag.html` @20260714002601, `apidoc/wntr.sim.aml.expr.SignOperator.html` @20260715075252); their empty output files were deleted. The remaining 42 items were not fetched, because the fetch was stopped and, on the owner's instruction, not resumed: `model_io`, `networkxgraph`, `options`, `overview`, `py-modindex`, `reference`, `resilience`, `resultsobject`, `search`, `searchindex.js`, `units`, `userguide`, `users`, `waternetworkmodel`, `waterquality`, `waterquality_msx`, `whatsnew`, `wntr-api`, 9 `_modules/` pages, 13 `_images/` files and 2 `_downloads/` PDFs. The Internet Archive CDX index also shows that it never captured many API pages at all, so a complete rendered 1.5.0 site is not available from it in any case.

Reproducibility of the crawl: the rendered pages come from Internet Archive captures taken on different dates (2026-07-14 to 2026-10-30). Over that period the site was rebuilt from the development branch while still labelled 1.5.0, so the captured pages are not guaranteed to match a build of the 1.5.0 tag, nor to match each other. A third party can re-fetch the same `id_` URLs below and get the same bytes, as long as the Internet Archive keeps those captures. A third party cannot reproduce the live site at 1.5.0 from the URL in the list, because it has moved on. The reproducible reference is the tag tarball, which can be rebuilt with Sphinx.

Files. Capture source URL pattern: `https://web.archive.org/web/<timestamp>id_/https://usepa.github.io/WNTR/<path>`, where `<path>` is the file path below `files/L16/wayback/`.
| path | source URL / capture timestamp | bytes | sha256 |
|---|---|---|---|
| files/L16/WNTR-388958845c3209ace9a5bd1b105097977eec2d67.tar.gz | https://codeload.github.com/USEPA/WNTR/tar.gz/388958845c3209ace9a5bd1b105097977eec2d67 | 18420599 | 4638c6732c50beeae80fb789abaad3b7823bce1ba8fc21f02dfce79699a77430 |
| files/L16/live-index-2026-11-09.html | https://usepa.github.io/WNTR/ (live, label 1.5.1dev; evidence only) | 23572 | fc7daa92bdaddec496635e6280db1acbdd09a399bde93e423e306819820974a7 |
| files/L16/wayback/acronyms.html | 20261029153737 | 26114 | 74a40654de0f1514ef04f1d76cbe96be44215a8c18e5301de1fabc78cdf46c44 |
| files/L16/wayback/citing_wntr.html | 20261029153736 | 25041 | 4224d30185fba037af7d3652842987ea41392f3032fa37bfb65f944dc1727859 |
| files/L16/wayback/controls.html | 20261029153735 | 56039 | 5eab9eb5c086eef1ac635428fe54b5936cc2408a1e42757112b427579385c30a |
| files/L16/wayback/criticality.html | 20261029153735 | 26593 | b72c18b241a49fc35c42efdf7a1fbe2e1c5ed9c22940e8e556a7a6ac583381c0 |
| files/L16/wayback/developers.html | 20261029153559 | 50865 | 421e5f08992114b3cbb5f5e4740237cff2ed0e7fb70a247c0ad7eb1271117157 |
| files/L16/wayback/disaster_models.html | 20261029153736 | 46873 | 0748d1f25d1b1b23c4c7db5924890f93b76066a954922267c33eabac1cba638d |
| files/L16/wayback/examples.html | 20261029153735 | 34289 | 058ebbc7dde5378d370b4478f53fb74e740f02fd09dad67f21d91a0492ee6d66 |
| files/L16/wayback/extensions.html | 20261029153736 | 29069 | c0517db50e662cf85e153f46c87df5b55c3ceff2a0b3894c11d43377a94fe08f |
| files/L16/wayback/extensions/hello_world.html | 20261029153736 | 25775 | 6df67a46925078fd65107041ca82e9edb9d8a816a0adc30c146af828a07ec3ff |
| files/L16/wayback/fragility.html | 20261029153735 | 35313 | 8aadefd4fe699c0285da3abf6b0ed49b2a7cf9baec08d5047eda2b83055d5dd0 |
| files/L16/wayback/framework.html | 20261029153735 | 46094 | 9ae9bd74dedd2567da201bd253dd8289021ef7ad7aed8e518f0c7a2bc74d2114 |
| files/L16/wayback/genindex.html | 20261029153557 | 446849 | bc6e10065e6db4b0d2cd1602d24e96e2959d15fe813c07080418c0920ddfbd43 |
| files/L16/wayback/getting_started.html | 20261029153736 | 28223 | 8ce6d51196ccffca1adc0adedf848225f05a9619866764a41292d800ba99d626 |
| files/L16/wayback/hydraulics.html | 20261029153736 | 59510 | 822ea17752563a6a443d8d37a45b1a63333d5d50f7ea528c3b37dec01c8b4d8b |
| files/L16/wayback/index.html | 20261029153600 | 23275 | fd044e8d991b90cd2c831b83004248dcb441aa74e6c09ef16a3c7257111058ee |
| files/L16/wayback/installation.html | 20261029153735 | 52436 | a83b38b96327c9300d26123254aa5a8a238233dac34df910f7b7200c69070350 |
| files/L16/wayback/layers.html | 20261029153735 | 32863 | d1811c2a1f435ab2810b35e4ad97c60c136cd75949aa1c0474b9f55c2bc742a7 |
| files/L16/wayback/libraries.html | 20261029153736 | 59813 | f1d259a22c2568534585ba36161bb4d600c45f02a773d3a137732c24f96870a7 |
| files/L16/wayback/license.html | 20261029153559 | 27349 | 43fd37eb6e3f0fd73e02cdc6a96d8905765d0fc5a3ff8a2ee107b43d28ec00b8 |
| files/L16/wayback/apidoc/wntr.epanet.exceptions.html | 20261030121643 | 85018 | 35056f1c401295fcab13bc52d83efd364181eba3ddbf1464fb5dddc94d07512e |
| files/L16/wayback/apidoc/wntr.epanet.html | 20261030121642 | 84981 | de3589de2e49fd37f57abfa41d36ed58374624d51e5ae74b361c3073332ef802 |
| files/L16/wayback/apidoc/wntr.epanet.io.NoSectionError.html | 20260715065151 | 86485 | 9ef3cc0d56cb323148d665992c52e9baef1d70ff95c5290daf294fd7a6ce5bb1 |
| files/L16/wayback/apidoc/wntr.epanet.msx.enums.TkExpressionType.html | 20260715074322 | 107622 | d94bcd5ce59a163038ebad059d0b557b2eaf16096255f515de1b93b89f9ac9cf |
| files/L16/wayback/apidoc/wntr.epanet.msx.exceptions.EpanetMsxException.html | 20260715075605 | 88998 | 8c93e696461669ed31a56d3ff89fc87a9e5ef28710f56a20013a926227e9db03 |
| files/L16/wayback/apidoc/wntr.epanet.msx.io.MsxFile.html | 20260715073529 | 90331 | 83661e9e3cdad28cea87d248eff00dc53fab9e9e45e5c7b7f014b80dde862959 |
| files/L16/wayback/apidoc/wntr.epanet.util.ENcomment.html | 20260714001843 | 89996 | 2ad29b302bf7437b50e88e102f7fdb4b8bea42bef201adc5ca63c9e2de3c28c6 |
| files/L16/wayback/apidoc/wntr.epanet.util.FlowUnits.html | 20260714000851 | 110863 | ada571e3dd89abc3f73a222b7bb965d56430594531056364f94144c485d68e2b |
| files/L16/wayback/apidoc/wntr.epanet.util.InitHydOption.html | 20260715072654 | 87603 | b376b515343824712cf046ecdc7d82cba4f5719afed7081997b9dec340e79743 |
| files/L16/wayback/apidoc/wntr.epanet.util.QualType.html | 20260714005200 | 89441 | 819854a3822dd3ebb75991f26e8668773e112287ab62506065a96ae19bdfb2d6 |
| files/L16/wayback/apidoc/wntr.epanet.util.html | 20260714004040 | 90356 | 93824a7f9f83bac39cbf055962310fe307e8962599edb3174e9e6a8d844d8696 |
| files/L16/wayback/apidoc/wntr.graphics.curve.html | 20260715074418 | 84494 | 441e2da7733c0c8f93d2f4e9866cb3be2cf338511a7eae30efb08ff01217b1f8 |
| files/L16/wayback/apidoc/wntr.graphics.layer.html | 20260715074510 | 83602 | 8f568a8090c9105c7d9b1bfdd7642b6b84059be85783e7b1c4765449b99bb911 |
| files/L16/wayback/apidoc/wntr.graphics.layer.plot_valve_layer.html | 20260715080534 | 90108 | 67c7d0ad4ecffa7ab80f79f9c7cb07d3d603025cb028a169b9679ca1dcaf3b37 |
| files/L16/wayback/apidoc/wntr.metrics.topographic.algebraic_connectivity.html | 20260714012546 | 85223 | 7ddbee8f636e7fec74fcb34e17d750efee185493d6a570ce2cc31683999fadc6 |
| files/L16/wayback/apidoc/wntr.metrics.topographic.spectral_gap.html | 20260714012159 | 85144 | 1df27f8755e96772bb8295a6501277b2c48acb8a9ec99e7ed124b7f99762b30e |
| files/L16/wayback/apidoc/wntr.metrics.water_security.mass_contaminant_consumed.html | 20260715071750 | 86330 | a8d053acb18a725b1baed3393d2f8d38e7c523e588806231e320e5a660ee21d6 |
| files/L16/wayback/apidoc/wntr.metrics.water_security.volume_contaminant_consumed.html | 20260715063407 | 86262 | 870d314297cf211a34be98bb81075290d552e7fd81a58ff54e98ff93c2c448b4 |
| files/L16/wayback/apidoc/wntr.morph.link.break_pipe.html | 20260715064737 | 88762 | 1ba70feb8b5b1305d80e2d60b77f3f4c1031363d95ac394281f67631f8180e89 |
| files/L16/wayback/apidoc/wntr.morph.node.convert_node_coordinates_UTM_to_longlat.html | 20260714012520 | 86466 | 15ab18862c01492854764e43d276aacd79f8a626f8711b974bb622c93599a443 |
| files/L16/wayback/apidoc/wntr.morph.node.convert_node_coordinates_longlat_to_UTM.html | 20260714002205 | 86092 | cecc7fb28e5d9d10aa563f148cf98412380e5318b5c48800a666a38b9bf647f2 |
| files/L16/wayback/apidoc/wntr.msx.base.ReactionSystemBase.html | 20260715065408 | 93882 | b4fdc18b2ae27ab6410fa5198589d3fcf813ed002752af95b585eb0ec17ae382 |
| files/L16/wayback/apidoc/wntr.msx.base.VariableBase.html | 20260715080507 | 95016 | d22b1bf3807165e5dcc97e91e7984fea7e704947826606a3bb35e444d190ef77 |
| files/L16/wayback/apidoc/wntr.msx.elements.Parameter.html | 20260715070230 | 96907 | fa6543cc03db5607c71f1c127cc702ba35612f27f07b6c315be507dd4a61dd4d |
| files/L16/wayback/apidoc/wntr.msx.io.to_dict.html | 20260714012249 | 85033 | 84b2a6d65ac8d26c843bc57c3110e955713fcf247f8e10aa72973063f81e0491 |
| files/L16/wayback/apidoc/wntr.msx.io.write_json.html | 20260714012611 | 86070 | 0d2b516d7faa2cb414a663617e94e8b172f68bb5bf2dad5ba2005066c54ddea3 |
| files/L16/wayback/apidoc/wntr.network.base.AbstractModel.html | 20260715075701 | 84681 | a0c16607fbe8adcf9d81326e33b706b7014e9e38332b91235c299b904c4d7828 |
| files/L16/wayback/apidoc/wntr.network.base.LinkType.html | 20260714012940 | 107169 | 5ef5419b7fdbc52642607a9b4e02e604d422f5d4b7613b73a52b9cd3bdeba904 |
| files/L16/wayback/apidoc/wntr.network.controls.ControlChangeTracker.html | 20260714011930 | 96086 | 36ca36797663a61222ea9a4eb55ad45930465ebb291d2d17c751c53debd8889d |
| files/L16/wayback/apidoc/wntr.network.controls.ControlChecker.html | 20260715074255 | 89542 | 963b0d1294bced94ecb9ca736eeb435ecdd6ebd5e5dd33c7ba6d2419244d0668 |
| files/L16/wayback/apidoc/wntr.network.controls.ValueCondition.html | 20260715075350 | 93943 | b36517952a1c32f53e0a00bc4186f4b2e9d2c9fcdba6e65dda5701709fb799d2 |
| files/L16/wayback/apidoc/wntr.network.elements.FCValve.html | 20260714001152 | 111420 | aac4984eb0adb0213db417870402b7ea0512f42e75070f5e30e2bd9969f81880 |
| files/L16/wayback/apidoc/wntr.network.elements.GPValve.html | 20260714004634 | 113908 | f3f1c8ed1c3fba7918e0c530cded73357b6fdc813fefaa30363e821e01ee20d1 |
| files/L16/wayback/apidoc/wntr.network.elements.PSValve.html | 20260715063742 | 111428 | c2db95986ece19199f06f08c2a8b44aa030d4c7d2237bb37ce18522d12e6a5f6 |
| files/L16/wayback/apidoc/wntr.network.io.html | 20260714012454 | 88224 | 08e4f7836eb3ac44e20365163396fd5a36c922e8cc9cb62c93017f1fbdbabcc1 |
| files/L16/wayback/apidoc/wntr.network.io.to_graph.html | 20260714004957 | 86326 | 4670848e4687b83b36ca459a5342e0f1a27cf9658ff4db82f9e23ead8526fdf6 |
| files/L16/wayback/apidoc/wntr.network.io.valid_gis_names.html | 20260714012659 | 86014 | b069b0ed0d3efd769376defb043c82abaa17b4b6cb585ac7673f592bea5376d5 |
| files/L16/wayback/apidoc/wntr.network.model.SourceRegistry.html | 20260715070521 | 104051 | 2a9700db85b23fabf72de56abf2bba5df17c3290574efc6a4da2fbeace60e8e2 |
| files/L16/wayback/apidoc/wntr.network.options.GraphicsOptions.html | 20260715072331 | 90206 | 3edab73c45d470e5b177d0f3f7043f4c2e31299f4661818771e20ed69c61fd9a |
| files/L16/wayback/apidoc/wntr.network.options.HydraulicOptions.html | 20260715065032 | 98766 | a8fce17f6307d54068d0efc1a2f49dbb5e0257b3bf92b4121083f4477139e12c |
| files/L16/wayback/apidoc/wntr.scenario.earthquake.html | 20260714013840 | 83613 | e2fb17e73147bf953dc9d2d384390c3ec2d4d6117b6c72d102e4798c291adfa1 |
| files/L16/wayback/apidoc/wntr.sim.aml.aml.Constraint.html | 20260714013918 | 89195 | ba1b2b75c00b6edab276e190a24aa6f1b2378401d764101121df6ed4693b9311 |
| files/L16/wayback/apidoc/wntr.sim.aml.aml.ParamDict.html | 20260714005041 | 95736 | 720247aff08f90322e5de72d2afece2d87cc187a8c4eb393d5724d063ee66c06 |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.AddOperator.html | 20260714001641 | 92987 | 430e9c21cf3a56feb9bec8d163d3a2ab34abc6fa884c56def878a98b2101c49b |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.AsinOperator.html | 20260714003754 | 93251 | f464d4c217db38f92b795a2a461aa316b67c8f171f616641220d25ca13de3615 |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.BinaryOperator.html | 20260714011204 | 93847 | beb4ef003405970efbbafd85feacecc4aaf5854fe7f9f60ca4ef4086140211e6 |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.ConditionalExpression.html | 20260715072940 | 89247 | f99b315e47e7dfdb9f34cce5046f02ee6c1dc3f808ce89a48e4c97433e99f2d9 |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.ExpressionBase.html | 20260715074444 | 99493 | 4120f0f38f1911a2202c9313809913d7c3e29249d497f9304077bbf5b14ae4af |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.NegationOperator.html | 20260714004412 | 93424 | 6a9399b533edb0b25982aa29426d22f0b267ba7fda9cb0f8631d0e8257cd61d7 |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.OperationEnum.html | 20260714011904 | 109654 | 58f4d3dd37645559095445fdcbec1e85000e2d890d541ee451d45b1df30f3f0a |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.Var.html | 20260715065225 | 98779 | bd9a5f7ecc84dff3dba47ed11e3b4782f4cf84c706b69d30546111e1236a2341 |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.expression.html | 20260715072830 | 100843 | 9a6f7e85fa64bcb737368f9a86cdacb6b6595f71505a61b994bf0d88503ccc70 |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.html | 20260715070016 | 96641 | 85adcb38ee99246a9b22de3ec0df1a5edc433a404bd8c2f886507077ad1dd97d |
| files/L16/wayback/apidoc/wntr.sim.aml.expr.log.html | 20260714003116 | 85187 | 3b503f0b60d42688a938911dd02c8cff5e9f86f33e2e786ac1eb454003a57eed |
| files/L16/wayback/apidoc/wntr.sim.core.WNTRSimulator.html | 20260714003149 | 91153 | 033bb9fe4007f76a8b9c88e9bce4415baa7fbf4d05dbf4bac834085a8bfd9554 |
| files/L16/wayback/apidoc/wntr.sim.epanet.EpanetSimulator.html | 20261029153735 | 93095 | b881bcb7688078e119f00789ba7d9c0690d86bede22f767501bb82a1456a7f43 |
| files/L16/wayback/apidoc/wntr.sim.epanet.html | 20261029153735 | 83460 | 40573545fde8dc1b5a39133a4b380e79f5f4d58be0f566e6e78a57460ad88dc9 |
| files/L16/wayback/apidoc/wntr.sim.hydraulics.html | 20261029153735 | 86417 | f58b8ee5601f723c76f84487117321d742b5c574b6a5b15d652934e1923d27d8 |
| files/L16/wayback/apidoc/wntr.sim.models.constraint.approx_hazen_williams_headloss_constraint.html | 20260715071050 | 89365 | 79f42e632b260b906f049a8d39f33704f14f77e893a512dae83983862e27f83c |
| files/L16/wayback/apidoc/wntr.sim.models.constraint.fcv_headloss_constraint.html | 20260715072907 | 89160 | 289deaeb71f4adbe37d84171c3ca0c4503dc4fd975a5264ab010abea07dbf3bc |
| files/L16/wayback/apidoc/wntr.sim.models.constraint.get_pump_poly_coefficients.html | 20260714013701 | 85182 | d2ae15c61b3d69eb335f3ea00f08574aacc1a48c8db76a0b27cdd25d1853a8e7 |
| files/L16/wayback/apidoc/wntr.sim.models.constraint.leak_constraint.html | 20260715072227 | 88911 | e95681db85459f0252d54f093d2c6513726f27741d2c97de566934dc563bb9f0 |
| files/L16/wayback/apidoc/wntr.sim.models.constraint.psv_headloss_constraint.html | 20260715071253 | 89079 | 5c6a6231af7b9915156e0735649d1d6f375556a275df0f1b97f917b441d37a2d |
| files/L16/wayback/apidoc/wntr.sim.models.constraint.tcv_headloss_constraint.html | 20260714005619 | 89002 | b0ae4bd45c7d949eb13910a56b89922b07768053b692bc93532f4faaaf3e7cf1 |
| files/L16/wayback/apidoc/wntr.sim.models.html | 20260715072310 | 84799 | 67f66d496c7ff7dc0dcc531ffb72d2366033f5a2b16fcafef5b00a4065600916 |
| files/L16/wayback/apidoc/wntr.sim.models.param.leak_coeff_param.html | 20260714013219 | 88751 | ab5cc3405e78047434b537a912c5720cb1956faa75b7a8d4e2de7fee5c090d68 |
| files/L16/wayback/apidoc/wntr.sim.models.param.pmin_param.html | 20260714002728 | 88598 | 167539bc8ec629db6acacd461dcc3acf6262181752d3a975fe702ec63ed8ec70 |
| files/L16/wayback/apidoc/wntr.sim.models.param.tcv_resistance_param.html | 20260714011254 | 88797 | 155dcc6e7358e9e7c949d9d0fc55a14e5957c18bcffda9512e7f0c51f52dc760 |
| files/L16/wayback/apidoc/wntr.sim.models.utils.ModelUpdater.html | 20260715064601 | 87737 | ac82d3f60325e7e25427b7c90bca4546df8ec1ff2ee6ab24f363894afc8d8321 |
| files/L16/wayback/apidoc/wntr.sim.network_isolation.network_isolation.html | 20260714010808 | 83284 | 449b45bcb44a0cb273835b8bc46ae24db2ea28a065c4e241fa95f1d2fde60164 |
| files/L16/wayback/apidoc/wntr.utils.disjoint_mapping.DisjointMapping.html | 20260714010432 | 103878 | bbb2da564c800eafb44a474163e573bc9971630a0368f704b573c46d78d7c187 |
| files/L16/wayback/apidoc/wntr.utils.disjoint_mapping.WrongGroupError.html | 20260715075729 | 86845 | b8efd07a8602dc6b6c58890fc808b9d1c458b00f05ffe866a7bb1e63dca0da5b |
| files/L16/wayback/apidoc/wntr.utils.ordered_set.OrderedSet.html | 20260714013950 | 93095 | d4393d8f0b2f6d37cf847720ab8d88a30673c00f98731f7e45a35be9dc97e762 |
| files/L16/wayback/apidoc/wntr.utils.polynomial_interpolation.cubic_spline.html | 20261029153559 | 86757 | b4905fac5acbc5bd67d897cc3eadb12205bc7ad2f90afc2ad6efa93a3356b350 |

Retrieval finished: 2026-11-09 (UTC). Working files used during retrieval (request lists, API responses, logs, page-1 preview images) remain in `tmp/` and are not part of the retrieved set.

---

## Status table

| L | Status |
|---|---|
| L1 | retrieved (accepted manuscript), version unconfirmed |
| L2 | for the owner |
| L4 | for the owner |
| L5 | for the owner |
| L6 | retrieved |
| L7 | over the limit |
| L8 | retrieved (accepted manuscript), whether accepted or submitted unconfirmed |
| L9 | retrieved |
| L11 | retrieved |
| L12 | retrieved (accepted manuscript) |
| L13 | retrieved |
| L14 | retrieved |
| L16 | retrieved (source tree at tag 1.5.0; rendered 1.5.0 pages only partly captured) |


---

## The owner's copies (added after the agent's work, by the owner's session)

The agent's text above is unchanged. For each entry marked "for the owner", the owner tried a free route in an ordinary browser and placed any copy here unread. The owner's session computed the sizes and hashes and opened neither file beyond its first five bytes (`%PDF-`).

| L | Outcome | path | bytes | sha256 |
|---|---|---|---|---|
| L2 | not retrievable: no free copy at the publisher, and the owner's search of the Imperial College repository gave no copy | none | | |
| L4 | retrieved, by the owner, from the article's page at ScienceDirect | files/L4/1-s2.0-S0955598626000786-main.pdf | 2897501 | 29791938d47c566d62070c3533c4f0634ae4bfd7bf95f366ed32540014312f18 |
| L5 | retrieved, by the owner, from the article's page at MDPI | files/L5/water-15-00136.pdf | 934310 | d401d70268089d51cf82a2e87698d4977c4bb76dd745a12b6fa0a0e18fd412da |

L7 is over the limit, so it is not retrievable under the stop rule. The blind reading of L4 and L5 confirms that each is the edition the list names.
