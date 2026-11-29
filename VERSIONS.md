# Logged versions of three growing files

A SHA-256 is a 64-character fingerprint of a file's exact bytes. Three of the study's files grew over time by dated additions. One is the predictions file of the documented-only study. The other two are the files of dated amendments to the study's two pre-registered plans, H3a and H3b. Each time one of them grew, we logged the SHA-256 of the whole file. `README.md`, in its section "Words used here", explains these terms.

Most logged versions are a **byte prefix** of the later ones. That means the later file starts with exactly the bytes of the earlier one, and new text was only added at the end. So one released file can check several logged versions: cut it after the logged number of bytes and hash what is left.

```sh
head -c <bytes> <released file> | sha256sum
```

`head -c` prints the first `<bytes>` bytes of a file. The printed SHA-256 must equal the logged one. A few logged versions are drafts that were edited again before they were accepted into the main copy, so they are not prefixes. Each of those is released as its own file and is checked with `sha256sum <file>`.

Run every command below from the root of the release. Where this file says "the public log", it means `benchmarks/operations/FREEZES.md` in the public repository `raimondasl/worldparts`, at commit `6c46726c5334def7f72aa41908ace640ccd25768`. Line numbers refer to that commit.

## 1. The documented-only study's predictions file

The file is `LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`. The documented-only study is a short study of our checker on task D1 and four other tasks. It counts only worlds that agree with what the task's documents say. The paper describes it in Appendix F.5, and its check against published ranges in Appendix F.6.

This file is not released yet. All seven logged versions are held back until a pending decision on their release is taken (`WITHHELD.md`, section 1). This section gives their lengths and hashes now, and the commands that will check them.

*Table 1. Logged versions of the predictions file.*

| Bytes | SHA-256 | Where it was logged | How to check it |
|---|---|---|---|
| 22,637 | `924337dac88106b65b621c5cbc867a408f9b3a0ece73547bfbbeb43d72a4299b` | abbreviated in the records index `INDEX-CATCHUP-2026-10-22.md`, line 150; in full in this release's log entry | not a prefix: rebuild it (command 1), or hash its own copy |
| 65,933 | `e02ccc4ed3273b9890a2e1ec03b3101f295d89bd432c65805b3fd983779db748` | `MANIFEST-CATCHUP-2026-10-22.sha256`, line 29 (that manifest's hash is in the public log, line 581) | prefix (command 2) |
| 74,407 | `a4cd0ec15c05066e8966d2e04ff1d0aa892f54e867d201436bae99704f9946e4` | public log, line 621; also `FREEZE-H3B.sha256`, line 68 | prefix (command 3) |
| 85,373 | `6211c959ec597bd716035beaf88e87ce13c5910bb48b3def1fa4e9b2604cd0c0` | public log, line 646 | prefix (command 4) |
| 87,113 | `42e25681edfa7c0562bf53379a9b020ce76336cdb073331473b22ab9e3d6c612` | public log, line 666 | prefix (command 5) |
| 91,923 | `d2a229aae8588d9f0c4624793b345cfd45f83a8b0785ccd5c41cc26a182c4416` | public log, line 690 | prefix (command 6) |
| 108,618 | `c3a74a48856919b8ce4177f148c04b73af5171aa21d1d71856336536262241ce` | public log, line 708 | the whole released file (command 7) |

The first version is the one frozen before the study's first run. The next addendum replaced its last line, `(none yet)`, so it is not a prefix of the later versions. Its first 22,626 bytes are, and adding that line back gives its exact bytes. Once the file is released, these commands check every version from the longest one:

```sh
P=research/versions/d844fd2/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md
(head -c 22626 $P; printf '(none yet)\n') | sha256sum   # 1: 924337da...299b
head -c 65933 $P | sha256sum                            # 2: e02ccc4e...b748
head -c 74407 $P | sha256sum                            # 3: a4cd0ec1...46e4
head -c 85373 $P | sha256sum                            # 4: 6211c959...d0c0
head -c 87113 $P | sha256sum                            # 5: 42e25681...c612
head -c 91923 $P | sha256sum                            # 6: d2a229aa...4416
sha256sum $P                                            # 7: c3a74a48...41ce
```

Each version would also be released as its own file, at the paths that `WITHHELD.md`, Table 1, gives.

## 2. H3a's amendments, `AMENDMENTS-H3A.md`

H3a, the earlier of the two plans, fixed which tasks the study's first runs used, and sealed their outputs (paper, Appendix H.1). `README.md` says what "sealed" means here. Its file of dated amendments has ten logged versions. Four of them are drafts that were checked before they were accepted into the main copy. The file names each of these drafts by its SHA-256. The drafts were then edited again, so they are not prefixes. One more checked draft, of 88,385 bytes, starts with the accepted version of 69,394 bytes. It was edited again before it was accepted.

*Table 2. Logged versions of `AMENDMENTS-H3A.md`.*

| Bytes | SHA-256 | Where it was logged | How to check it |
|---|---|---|---|
| 2,118 | `124752b2571e968586eef167424b55e3f4fc8d84b225705bbeef34187904706b` | `MANIFEST-CATCHUP-2026-10-22.sha256`, line 27 | prefix (command 1) |
| 19,785 | `b102cdaf071bf972a57766cbe45d7008817a5bd049ee12b2679358d4a09fbc76` | named in the version of 89,458 bytes, line 384 (a checked draft) | not a prefix; its own copy (command 2) |
| 45,747 | `0add91aaf122423cdf18948cb9223c407be86408508bf53c440f1fd5d7011c21` | the same, line 385 (a checked draft) | not a prefix; its own copy (command 3) |
| 63,608 | `1ab2a8b8e7036647e39433395fe91e3686764b2e65b1adf68173cdd5b5273327` | the same, line 386 (a checked draft) | not a prefix; its own copy (command 4) |
| 68,605 | `8959c87b8538be95e05a0500f0790117e324242fbe1cb890aba9598011c73fbc` | the same, line 398 (a checked draft) | not a prefix; its own copy (command 5) |
| 69,394 | `c3c832d5bcd2c87b94e004a0bfedf807db98c6b0aab92fdc088bf99e41fa26c4` | `PREREG-H3B.md`, line 434 | prefix (command 6) |
| 88,385 | `c6c82cd73f36732f02d3ca879f6afaa8d660cd415066747a12f1fb2eb9db6621` | named in the version of 89,458 bytes, line 659 (a checked draft) | not a prefix of the later versions; its own copy (command 7) |
| 89,458 | `8cd2cba037ae41adfbe9cfb860963ae1cc3b109c55c8d750bfcdaa5b18b63789` | `FREEZE-H3B.sha256`, line 3 (that manifest's hash is in the public log, line 591) | the whole file of that version (command 8) |
| 90,792 | `e872c3c66635396f43efb81867a20d66ff7e68e7de85c143865462f83be8bf38` | public log, line 645 | prefix (command 9) |
| 91,520 | `250c987adf075553f6f01fd301966d2149efc645678a600e26493618599e3534` | public log, line 665 | the whole released file (command 10) |

```sh
A=research/versions/7b304f3/opsbench/paper/AMENDMENTS-H3A.md
head -c 2118 $A | sha256sum                                              # 1: 124752b2...706b
sha256sum research/versions/6261120/opsbench/paper/AMENDMENTS-H3A.md     # 2: b102cdaf...bc76
sha256sum research/versions/762ef70/opsbench/paper/AMENDMENTS-H3A.md     # 3: 0add91aa...1c21
sha256sum research/versions/bd8f586/opsbench/paper/AMENDMENTS-H3A.md     # 4: 1ab2a8b8...3327
sha256sum research/versions/7d7fddb/opsbench/paper/AMENDMENTS-H3A.md     # 5: 8959c87b...3fbc
head -c 69394 $A | sha256sum                                             # 6: c3c832d5...26c4
sha256sum research/versions/07450a4/opsbench/paper/AMENDMENTS-H3A.md     # 7: c6c82cd7...6621
sha256sum $A                                                             # 8: 8cd2cba0...3789

A2=research/versions/c5f5779/opsbench/paper/AMENDMENTS-H3A.md
head -c 90792 $A2 | sha256sum                                            # 9: e872c3c6...bf38
sha256sum $A2                                                            # 10: 250c987a...3534
```

The other copies: the version of 2,118 bytes is at `research/opsbench/paper/AMENDMENTS-H3A.md`, the path the catch-up manifest names. The version of 69,394 bytes is also at `research/versions/f90afdd/opsbench/paper/AMENDMENTS-H3A.md`. The version of 90,792 bytes is also at `research/versions/f4a967a/opsbench/paper/AMENDMENTS-H3A.md`.

## 3. H3b's amendments, `AMENDMENTS-H3B.md`

H3b, the later plan, fixed the tools, designs, predictions and analyses of the paper's Sections 5 to 7 (paper, Appendix H.1). Its file of dated amendments has four logged versions, and each is a prefix of the next. A fifth version adds a dated note on this release, and it starts with all four.

*Table 3. Logged versions of `AMENDMENTS-H3B.md`.*

| Bytes | SHA-256 | Where it was logged | How to check it |
|---|---|---|---|
| 88,082 | `e070b498ebe1bffb48d3bdc0af0215a17e067c4dbd62188790d6927755acbc09` | public log, line 607 | prefix (command 1) |
| 139,044 | `2881b1d75b1ea73f43ca139c803a141c9ffaf3cced15b77c267763d32b0ec3f3` | public log, line 641 | prefix (command 2) |
| 187,184 | `b4340ab1b1ab2e5bd717edf55256939677d7164466751a5215aba38dab928c1e` | public log, line 644 | prefix (command 3) |
| 205,037 | `597575b28fd0c49e534700e0ac36971ebe53f46e547b9e6bdbc6fb7e6d9bb2e3` | public log, line 664 | prefix (command 4) |
| 214,323 | `c812acd824decb298d997543255cfe8d349307d1969ed091f7fd507847bb8af8` | this release's log entry | the whole released file (command 5) |

```sh
B=research/opsbench/paper/AMENDMENTS-H3B.md
head -c 88082 $B | sha256sum                                             # 1: e070b498...bc09
head -c 139044 $B | sha256sum                                            # 2: 2881b1d7...c3f3
head -c 187184 $B | sha256sum                                            # 3: b4340ab1...8c1e
head -c 205037 $B | sha256sum                                            # 4: 597575b2...b2e3
sha256sum $B                                                             # 5: c812acd8...8af8
```

Each logged version is also released as its own file. The version of 88,082 bytes is at `research/versions/ea13536/opsbench/paper/AMENDMENTS-H3B.md`, and the version of 139,044 bytes at `research/versions/67b533a/opsbench/paper/AMENDMENTS-H3B.md`. The version of 187,184 bytes is at `research/versions/f4a967a/opsbench/paper/AMENDMENTS-H3B.md`, and the version of 205,037 bytes at `research/versions/c5f5779/opsbench/paper/AMENDMENTS-H3B.md`. The plain path holds the version with the note.

## 4. One more logged prefix: the mapping note

The public log's entry of 2026-11-09 (line 682) gives two hashes for the mapping note `CITED-ROWS-2026-11-09.md` of the paper's Appendix F.6. The note's first 32,627 bytes are the text of the two AI sessions that wrote and checked it. The rest is a block added after the sessions' text: statements, corrections, disclosures and identifiers.

The mapping note is not released yet. Both versions are held back until a pending decision on their release is taken (`WITHHELD.md`, section 1). This section gives the commands that will check them once they are released:

```sh
N=research/opsbench/pilots/CITED-ROWS-2026-11-09.md
head -c 32627 $N | sha256sum     # 7e405a2517a2bf4aff2d89988182178dec3474fe423d8f6bc69bc39d2e7358b0
sha256sum $N                     # 702e25cda6f824752663e127e768d9ef6e2e3a557b0b5eee76b89004cb61bdd6 (38,882 bytes)
```

The first 32,627 bytes would also be released as their own file:

```sh
sha256sum research/versions/7e405a2517a2/opsbench/pilots/CITED-ROWS-2026-11-09.md   # 7e405a2517a2...58b0
```
