# Checker for the water-plant certificates

This folder re-checks the water-plant certificates of the study with the program that wrote them. It also writes
"both worlds' exports": the numbers behind each certificate's agreement test, in a plain format.

This checker needs the released simulator and the released whole worlds. The study's plan for the release, decision
D7 of `research/opsbench/paper/PREREG-H3B.md` (section 13, item 1), also named a standalone checker. That is a
program that re-checks the certificates from both worlds' exports alone, with no simulator. The release has no
standalone checker, a departure from D7. `verify_certs.py` still calls itself "Layer 2 of the standalone checker",
a name written while a standalone checker was planned. The section "Both worlds' exports" below gives the formula
of the agreement test. With it, a reader can recompute the test's number from the released exports and
certificates, without the simulator.

## Words used here

- **Certificate.** A JSON file that writes out one world found by our search program. It gives the world's settings,
  the agreement number we computed for it, and its right answers.
- **Whole world.** Everything the task generator drew for one task, including the part a solver never sees. Each
  whole world is stored as a Python pickle (`task.pkl`).
- **Pickle.** Python's own file format for stored objects. Loading a pickle can run code (see "Pickles: a warning").
- **Bundle.** The files a solver is shown for a task: the task text, the plant documents, the tables and the
  historian (the log of sensor readings).
- **Certificate world.** The world a certificate describes: the whole world with the changes the certificate lists.
- **Agreement number (KL).** How far apart two worlds' noise-free sensor readings are, measured in units of the
  sensors' noise. A small number means the shown files cannot tell the two worlds apart.
- **Power.** The chance that a standard test at the 5 % level would tell the two worlds apart. It follows from KL.
- **Grades.** Each world's right answer graded against the other world with the benchmark's own grader.
- **Labeller package.** A frozen copy of our search program, `labeller.py`, with its rule files. Each certificate
  records the SHA-256 hash of the `labeller.py` that wrote it. The package folder is named by the first 12
  characters of that hash.
- **Source tree.** A frozen copy of the simulator (`opsim`), the task generators (`generators`) and the grader
  (`validation`), at one commit of the benchmark.
- **Census number (k).** The number of a drawn task. Tasks below k 10000 are the ones the study's results report.
- **Setting.** The ranges inside which a search could vary each hidden quantity, for example the ranges that the
  task's documents give.
- **Counting threshold.** The smallest size at which a fault counts in a world's right answer.
- **Tolerance bracket.** The grader accepts a fault size that is close enough to the right one. "lo" and "hi" are
  the narrower and the wider of the two tolerances we used.
- **Sub-minimum rule.** A rule of the later searches. Under it, a world may hold a fault below its counting
  threshold. Such a fault does not count in the world's right answer.
- **Role.** The job a certificate's world does. For example, "w-hat" is the closest agreeing world the search found.
  An "interior" world is one whose right answer stays apart from the key (the whole world's right answer). It stays
  apart even when each fault moves across its counting threshold. A certificate names its roles in its fields `role`
  and `roles`.
- **Twin.** A world that differs from another certificate's world only in one fault, moved across its counting
  threshold. A twin's certificate names the other certificate's file in its field `twin_of`.
- **Compiled file.** Python turns each `.py` file into bytecode before it runs it. It may keep the bytecode in a
  compiled file (`.pyc`) in a folder named `__pycache__`.
- **Link.** A name in a folder that points to a file or folder elsewhere: a symbolic link, or on Windows a junction.

## What it checks

For each certificate, `verify_certs.py` does the following:

1. It hashes the certificate file. The hash must be in a list of certificate hashes. By default this list is
   `certificates.sha256` in this folder: the 638 released certificates, each named by its path in the release (see
   "How to run it"). You may give another list with `--expect`, or check no hash with `--no-expect`.
2. It maps the certificate's paths to files under the data folder, with exact letter case (see "The path map"). This
   includes the file that a twin's certificate names in `twin_of`. It refuses a link on any of these paths, in the
   bundle folder and in the source tree's three code folders.
3. It checks that the certificate records four hashes. They cover the bundle's files, the historian, the source
   tree's files (the "source pins") and the rule file of the fault families. `verify()` skips a check whose hash is
   missing, so a certificate that lacks one fails. It also checks that a certificate made with the "sub-minimum"
   rule names its role. Without one, `verify()` would run none of its role checks, so such a certificate fails too.
   There is one exception to both checks: a certificate whose own hash is in the list may lack these fields, and
   the report names them. All 638 released certificates record all four hashes, and all 620 sub-minimum
   certificates name their role.
4. It checks each role name against the names that the frozen code knows (see "Roles"). `verify()` ignores a name
   it does not know, so an unknown name fails the certificate. So does a `role` that is not among the `roles`.
5. It compares the package's rule files with the hashes that the certificate records. These are the allow-list,
   the fault families, the documented settings, the sub-minimum rule and, in one package, the cited rows. A
   difference fails the certificate. The frozen `verify()` compares only some of them, and it reports a changed
   allow-list without failing. In the 638 released certificates, every recorded rule-file hash matches.
6. It compares the source tree's commit, in its file `.census-commit`, with the commit that the certificate records
   (`w_star.version`). A difference fails the certificate. One known difference is allowed: see "The path map".
7. It hashes the whole-world pickle. The hash must equal the one the certificate records. Only then may the pickle
   be loaded.
8. It loads the package's `labeller.py` from bytes whose SHA-256 equals the certificate's record. The certificate's
   record must also name the package of the process that checks it.
9. It calls that file's own `verify()`. The frozen `verify()` checks every `.py` file under `generators/`,
   `validation/` and `opsim/` of the source tree: together they must equal one pinned set of hashes. It checks
   every file of the bundle against its hash. It rebuilds the certificate world, simulates it, and recomputes the
   agreement number three ways. Each must equal the recorded value within one part in a billion. It recomputes
   both worlds' right answers and grades them both ways at both tolerance brackets. It checks that the world lies
   inside the ranges of its setting. For certificates made with the sub-minimum rule, it also runs the checks of
   each role (see "Roles"). The checker makes sure that `verify()` reads the very certificate it hashed.
10. It compares more of the recomputed numbers with the recorded ones than `verify()` does. These are power, the
    strict KL, every grade entry, both worlds' right answers and the ISO 9906 grade 2B result (see below). A
    difference fails the certificate. A number the certificate does not record cannot be compared. The report lists
    such fields for each certificate (`compare_skipped_not_recorded`).
11. It prints PASS or FAIL for each certificate, with the reasons and the numbers.

The ISO 9906 standard sets how far a pump's measured curve may be from its guaranteed point. Grade 2B draws a cross
around that point: a bar of 8 % either way in flow and a bar of 5 % either way in head. Our code passes a pump whose
curve crosses either bar ("either bar"). A stricter reading asks that it cross both ("both bars"). The report gives
both readings for every pump, as recorded and as recomputed (`iso9906_2B`). When a pump passes on the either-bar
reading only, the certificate's printed line names that pump, as recomputed and as recorded. The report lists these
certificates (`iso9906_either_bar_only`). Of the 638 certificates, 75 have such a pump as recomputed and 74 as
recorded. The difference is the hand-built certificate, which records no ISO 9906 reading. The four oldest packages
compute no both-bars reading, so for their 44 certificates only the either-bar reading exists.

## Roles

`verify()` runs role checks only for a certificate made with the sub-minimum rule. Seven packages have these checks.
The eighth, the package of the four early certificates and 14 more, has none. For every sub-minimum certificate,
`verify()` checks two things whatever its roles. Each fault size must lie within the bounds the certificate writes.
The tolerance brackets it was checked at must cover those that its roles and labels require. Table 1 gives the
further checks of each role. The role names are the frozen code's own: the checker compares its table with the
package's role constants, and a package with other constants fails.

*Table 1. The role checks of verify() for the 620 sub-minimum certificates.*

| Role | Certificates | What `verify()` checks for this role |
|---|---|---|
| `interior-lo`, `interior-hi` | 87 | The threshold test at each required bracket: moving each fault across its counting threshold keeps the world's answer apart from the key. |
| `threshold-world`, `interior-twin-world` | 98 | The certificate names the faults to move (`S`). Each lies in its pinned interval on its side. The sensor's bounds follow from `S`. The world's answer is apart from the key at each bracket. |
| `threshold-twin`, `interior-twin` | 98 | Its `twin_of` file has the same `S` and a role of the row above. The twin differs from that world only in the faults of `S`. Each of these moved by exactly the step that the rule sets. The twin's answer overlaps the key at each required bracket. |
| `best-overlapping`, `reading-best-overlapping` | 43 | The world's answer overlaps the key at the wider bracket. |
| `gold-near-candidate` | 0 | The world's answer is apart from the key, and the threshold test puts the key near a threshold. |
| `best-disjoint`, `best-tol-dependent`, `w-hat`, `reading-best-disjoint`, `reading-best-tol-dependent` | 406 | No check beyond the two above. |

A certificate may have several roles, so the counts overlap. Of the 620, 297 hold only roles of the last row, so
they get no role check beyond the two general ones. A certificate's roles are its own claim. A role list that was
edited, for example with a role left out, still names known roles. Only the certificate's hash shows such an edit.
This is why the checker compares each certificate's hash with its list by default.

## What it does not check

- **The physics.** The checker uses the same simulator as the search. It shows that the released code and files give
  the recorded numbers. It does not show that the simulator is right.
- **The documents.** `verify()` checks the bundle against its hashes. It does not write the certificate world's own
  bundle and compare the two.
- **Pairs.** It checks certificates one at a time. It does not say which two certificates form a pair.
- **Printed values that are false.** It does not re-check the records of documents that state a wrong value.
- **The threshold test for most roles.** `verify()` moves each fault across its counting threshold only for the
  roles `interior-lo`, `interior-hi` and `gold-near-candidate` (Table 1). For threshold worlds and their twins it
  checks the pinned values and the twin's move instead. The other roles get neither test.
- **Searches that found nothing.** A search that finds no second world proves nothing, so there is nothing to check.
- **Numbers below the tolerance.** `verify()` accepts a recorded KL that differs from the recomputed one by less than
  one part in a billion. A change that small is caught only by the certificate's hash.
- **Certificates with `--no-expect`.** Without a list of hashes, an edited certificate could pass. For example, a
  role left out of its role list removes that role's check. The output then says so at the start and at the end.

## Where it finds its inputs

The checker reads the release's own layout. The data folder is `data/` beside `checker/`. The large files come in
the data archive. Each archive file keeps its `data/...` path, so it unpacks into the same folder.

*Table 2. Where each input is in the release.*

| Input | Where |
|---|---|
| the certificates | the paths listed in `water-certificates.txt`, all under `data/labeller/` |
| their hashes | `certificates.sha256` in this folder, one line per certificate in `water-certificates.txt` |
| the whole worlds and the bundles | `data/<path>`, where `<path>` is the certificate's path after the path map |
| the labeller packages | `data/labeller/pkg/<first 12 characters of the hash of labeller.py>/` |
| the source trees | `data/census/src-<commit>/`, holding the `.py` files under `generators/`, `validation/` and `opsim/`, and the file `.census-commit` |
| the exports | `data/exports/` |

A source tree must hold no other `.py` file under those three folders, because the pinned set must match exactly. A
bundle folder must hold no other file either. `.census-commit` gives the tree's commit. The sub-minimum rule needs
it, and the checker compares it with each certificate's commit. Files and folders beside the three folders play no
part. None is imported (see "How to run it"). The checker never runs git, so a `.git` folder is never read either.
So a full copy of the benchmark at that commit, with `.census-commit` added, can also serve as a source tree,
through `--move`.

`certificates.sha256` was made from the 638 certificate files. Each of its hashes equals the one in the release
manifest. It is in the format of `sha256sum`, so from the folder that holds `data/` the command
`sha256sum -c checker/certificates.sha256` checks the certificates without Python.

## How to run it

You need Python 3.12 with numpy, scipy, pandas, wntr and pyyaml (versions under "Tested setup"). Run this from the
folder that holds `checker/` and `data/`:

```text
python -B -I -X utf8 checker/verify_certs.py --list checker/water-certificates.txt \
    --exports my-exports --report report.json
```

- `--list`: a text file with one certificate path per line, relative to the data folder (a leading `data/` is
  allowed). Each name in these paths must exist with exactly this letter case. You may also name certificate files
  or folders directly. If such a name lies below the data folder, its letter case is checked in the same way.
- The list of hashes: by default, `certificates.sha256` in this folder. It names each certificate by its path in
  the release, `data/...`, and the checker reads these paths below the data folder. So a certificate passes only at
  its own place in the data folder, with its released bytes. A copy elsewhere fails, as not in the list.
- `--expect`: another list in the format of `sha256sum` (a hash, two spaces, a path). Each certificate must be in it
  with its hash. Paths are read relative to the list's own folder. They are compared with exact letter case, on
  every system. A list that gives one path two different hashes is an error.
- `--no-expect`: check no certificate hash. Use it only to try a certificate you changed yourself. An edited
  certificate could then pass, and the output says so plainly.
- `--data-root`: the data folder (default: `data/` beside `checker/`).
- `--pkg-root`: the labeller packages (default: `<data folder>/labeller/pkg`).
- `--move REL=DIR`: look for the data folder's sub-folder `REL` in `DIR` instead, for example a source tree kept
  elsewhere: `--move census/src-6613304=<folder>`. `REL` must match a folder name of the certificates' paths with
  exact letter case. A `--move` that matches no path of the given certificates is an error.
- `--exports`: write both worlds' exports to this folder. Use a new folder, so that the released `data/exports/`
  stays as it is for comparison.
- `--released-exports`: the released exports to compare with (default: `data/exports/`).
- `--report`: write everything the program found to this JSON file.

The checker compares each export it writes with the line of the same file name in the released `SHA256SUMS`, when that
file exists. It prints how many are the same and how many differ. This is information only: on another platform, or with
other versions of Python and its libraries, some bytes may differ. After a run on all certificates,
`my-exports/INDEX.csv` and `my-exports/SHA256SUMS` should also equal the released files. After a run on some
certificates only, they hold fewer lines, so use the printed comparison instead.

Use the flags `-B`, `-I` and `-X utf8`. With `-B`, Python writes no compiled files. With `-I`, Python ignores the
environment variable `PYTHONPATH` and the user's own packages. It also leaves the script's own folder, `checker/`,
off the import path. Without `-I`, a file such as `csv.py` placed in `checker/` would run.

The checker starts each checking process with these flags and one more, `-X pycache_prefix=<folder>`. The folder
is new and empty, and it is deleted afterwards. Python then looks for the compiled form of a `.py` file only in that
folder. It finds none there, so it compiles each such module from its `.py` file. For each group, the report records
the folder and that it was still empty at the end.

Python finds each module it imports through a list of "finders". The source tree is not on Python's import path.
Instead, the checker puts a finder of its own first in that list. It serves only the packages `generators`,
`validation` and `opsim` of the source tree, and only from their `.py` files. So no compiled file that a source
tree holds is ever run, inside or outside a `__pycache__` folder. No other file or folder at the tree's root is ever
imported. The checker loads its own modules, `pathmap.py` and `exports.py`, from the bytes of their `.py` files in
its own folder. It never reads a compiled file for them, so a file in `checker/__pycache__` plays no part. It also
refuses a source tree that holds a compiled file under the three folders, outside a `__pycache__` folder. Such a
file is a `.pyc` or `.pyo` file, or a compiled extension module.

The exit status is 0 if every certificate passes and 1 if any fails. It is 2 for an error in the command line, found
before any certificate is checked. Examples are an unknown option, a malformed `--move`, and a named file or folder
that does not exist. Others are a `--report` that names a folder and an `--expect` list that contradicts itself.
So are `--expect` together with `--no-expect`, and a missing `certificates.sha256` when neither is given. So are a
`--move` that matches no path and an exports folder whose `INDEX.csv` is not in the format this checker writes. A
certificate in a `--list` file that does not exist is not such an error: that certificate fails.

Certificates are run in groups, one group for each package and source tree. Each group runs in its own Python
process, one after the other, because one process can load only one version of the simulator. The processes run
at the lowest priority and use one thread each.

Windows limits a path to 260 characters unless long paths are switched on. Some certificate names are long: the
longest certificate path is 243 characters, counted from the folder that holds `data/`. Without long paths, that
folder's own path may then have at most 15 characters, for example a folder `wp` at the top of a drive. Otherwise,
switch on long paths.

You may put the release in any folder. The frozen code reads census numbers from the folder names of a whole
world's path. The checker gives it that path as the certificate records it, so folder names above `data/` play no
part (see "The path check" below).

## The path map

Certificates name their whole world, bundle and source tree by absolute paths. These paths were written in lower case
on the machine that ran the search. Windows ignores letter case, so they worked there. Linux does not.

`pathmap.py` maps each path with two rules:

*Table 3. The two path rules.*

| Prefix in the certificate | Replaced by |
|---|---|
| `d:/worldparts-data/` | the data folder (`data/` in the release) |
| `c:/users/raimo/world-model/opsbench-labeller` | `data/census/src-6613304` |

The second rule covers the source tree of four early certificates. That tree was a working copy that no longer
exists. Its source files had exactly the hashes of `census/src-6613304`, and `verify()` compares those hashes again.
These four certificates record the working copy's own commit, 13763a7. The checker accepts that commit for them only,
and only with the tree of commit 6613304 (`COMMIT_STAND_INS` in `pathmap.py`). Every other certificate's commit must
be its tree's own.

The rules do not restore letter case. `locators.json` does. For every path the certificates hold, its table
`locators` gives the same path with the letter case it has on disk. The program then looks up each name of that path
in its folder's listing. It requires an exact match, on every operating system. If a name exists only in another
case, the certificate fails, with a message that names both spellings. The program goes on with the next
certificate. It never picks a spelling by itself. A name on the way that is a link fails the certificate too. The
report records, for each path, the exact path it used.

A twin's certificate also names a file, by its name alone, in `twin_of`. The frozen `verify()` opens that name in the
certificate's own folder. `locators.json` has a second table, `twin_of`, for these names. It gives the name as
recorded and the name of the file on disk. Its key is the certificate's SHA-256, so it holds for a copy of the
certificate in any folder. The program requires the name on disk to exist with exactly that case, too. A
certificate that is not in the table must name its file with the right case.

`locators.json` was made by `build_locators.py` on the disk where the certificates were written. Of the 248 distinct
paths that the 638 certificates hold, 75 differ in letter case from the file on disk. `verify()` reads 236 of the
248, and 63 of those 236 differ. Of the 98 `twin_of` names, 1 differs.

## What the program changes in the frozen code

No frozen file is edited. The changes below exist only in the memory of the checking process.

**The census guard.** `check_existing_census_k` refuses every whole world below census k 10000. During development
it kept the search away from the tasks that the results report. The study's own runs on those tasks replaced it in
the same way, with a guard that accepted only the run's own k. A re-check must read exactly those tasks. The
replacement accepts a k below 10000 only when all three of these hold:

1. the certificate's draw id and its pickle path, as the certificate records them, name exactly one census k, and it
   is this k;
2. the pickle hash that `verify()` passes, if any, is the certificate's;
3. the checker has already hashed the pickle file and found the certificate's hash.

Every other k below 10000 is refused. For k of 10000 and above, the replacement calls the frozen guard unchanged.
Of the eight packages, only the package of the study's reported runs, `d014493748e7`, calls this guard inside
`verify()`. The other seven do not.

The frozen code calls the guard once for each census number that the whole world's path names. After loading the
whole world, it calls the guard once more if the world's own id holds a census number. In the run on all 638
certificates, the 496 certificates of that package called it 1,133 times: 355 of them twice and 141 three times.
The replacement accepted every call.

**The path check.** In the package of the study's reported runs, `verify()` calls `precheck_pickle` before it
opens the whole world. That function reads the census numbers from the folder names of the pickle's path and calls
the guard for each. It is wrapped. `verify()` passes it the mapped path, the file on this machine. The wrapper
accepts only that path, and only after the checker has hashed the file. It then runs the frozen function on the path
as the certificate records it, as in the study's own runs. So the folders that hold the release, or a `--move`
target, add no census number. A release placed below folders named `k7` and `ops-f3-c0042` passes.

**The paths.** `_verify_inputs`, the part of `verify()` that reads the input files, is wrapped. Before it runs, the
certificate's three paths and its `twin_of` name are replaced in memory by their exact-case versions. The wrapper
also checks that the certificate `verify()` read is the one the checker hashed. The frozen function then does all
of its own checks.

**Git.** The frozen check of the source tree ran `git status` in the tree, for information only. Git reads a
tree's own `.git` folder, whose settings can name a command to run. The checker replaces that function with one that
runs nothing and returns what the frozen one returns when git fails. Its result was never part of the check. An
audit hook also refuses any attempt to start a program in the checking process. A refused start fails the
certificate.

**Records for the report and the exports.** `Evaluator.report`, `cross_grade` and `member_flags` are wrapped so that
their results can be printed and exported. They return exactly what the frozen functions return.

**The import path.** The checking process keeps only the Python installation's own folders on its import path. A
working copy of the benchmark that a `.pth` file adds is removed, so it can never stand in for the frozen source
tree. The source tree itself is not on the import path. Its three packages come only through the checker's own
finder (see "How to run it").

**Unpickling.** `pickle.load`, `pickle.loads` and Python's unpickler classes are replaced, and an audit hook is
added (see "Pickles: a warning").

## Both worlds' exports

With `--exports`, the program writes one file per certificate. The file is named by the first 16 characters of the
certificate's SHA-256, for example `eba0e4fb7af4c11c.json.gz`. It is JSON, compressed with gzip. It is never a
pickle. The gzip header holds no file name or time. A second run then writes the same bytes, if three things stay
the same. They are the certificate's path under the data folder, the platform, and the versions of Python and its
libraries. The file records the certificate's path in the release (`data/...`). For a certificate outside the data
folder it records the absolute path instead, so that field differs.

For each tag (one sensor signal of the historian) and each export interval (one row of the historian), a file holds:

*Table 4. The fields of an export, per tag.*

| Field | What it is |
|---|---|
| `whole_world_mean` | the whole world's noise-free mean over the interval, as its sensors read it, with any sensor fault the whole world has |
| `certificate_world_mean` | the same for the certificate world, read by the same sensors with the whole world's sensor faults removed; a sensor fault that the certificate fixes is added |
| `whole_world_sigma` | the noise spread that the agreement test divides by |
| `in_bundle` | 1 if the shown historian has this row; only these rows count |
| `exact`, `decimals`, `deadband` | whether the tag is exact (logged without noise, so it is compared to its printed digits), its printed decimals, and its recording deadband in the tag's units |
| `profile` | the columns of the sensor errors that the test may adjust (a bias per segment, a drift, a profiled sensor fault), with their lower and upper bounds |

"Noise-free" means the sensor's reading of the simulated true value, without the random noise of one realisation.
Both means use the whole world's sensor realisations, that is, its sensors' own biases and drifts. A sensor fault
that the test fits instead of fixing (a "profiled" fault) is not in `certificate_world_mean`. It enters only as the
profile column `fault`. The file also gives the time of each interval, the sensor fault that `verify()` used, the
recorded and recomputed numbers, and the agreement number computed from the file itself.

The agreement number can be recomputed from a file alone. For each tag, on the rows where `in_bundle` is 1 and the
sigma is above zero:

```text
z = (certificate_world_mean + profile.columns * x - whole_world_mean) / whole_world_sigma
KL = 0.5 * (sum of z squared over all tags)
```

Here `x` holds the certificate's `profiled_bias` for the tag, in the order of `profile.names`. Exact tags have no
profile columns. A tag with no usable row has columns but no bias, and it adds nothing to KL. The hand-built
certificate records no biases; for it, use the recomputed biases that the file gives.

`INDEX.csv` has one row for each certificate: its path, its SHA-256, its export file, the export's SHA-256 and size,
and PASS or FAIL. A run with `--exports` replaces the rows of the certificates it checks and keeps the others. If a
certificate fails before its export is written, its new row has empty export columns and says FAIL. Its older
export file is then deleted, unless another row names it. So no row says PASS for a certificate that the latest run
failed. A failing certificate whose export was written keeps it, for diagnosis. `INDEX.csv` is a CSV file: a field
that holds a comma or a double quote is put in double quotes. The checker reads an existing `INDEX.csv` the same
way, and it stops with exit status 2 if the file is not in that format. `SHA256SUMS` lists every export file that
`INDEX.csv` names, in the format of `sha256sum`: a hash, two spaces and the file name. Export file names hold only
hex digits and `.json.gz`. The checker hashes each of these files again when it writes `SHA256SUMS`, also the files
of earlier runs. So `SHA256SUMS` gives the files as they are. A file that no longer has the hash its `INDEX.csv` row
records is named in a warning, and so is a missing file.

## Pickles: a warning

**Loading a pickle runs code.** A pickle file can make Python run any program while the file loads. Load our whole
worlds only if you trust these files. A matching hash shows only that the file is the one we hashed. It does not
make the file safe. If you do not want to load pickles, use the exports, which are plain JSON.

The checker unpickles nothing but the certificate's whole world, and only after it has checked that file's hash.
Four guards in each checking process make sure of this:

1. `pickle.load` and `pickle.loads` are replaced. They refuse any bytes whose SHA-256 is not the certificate's
   whole-world hash.
2. An audit hook refuses every other unpickling that looks up a class or a function through Python's own unpicklers
   (their `find_class`). It does so whether numpy, pandas or other code calls them. Python reports each such lookup
   as the audit event `pickle.find_class`. A pickle of plain numbers, strings, lists and dictionaries needs no
   lookup, so it is not refused, and it cannot run code.
3. Python's unpickler classes (`pickle.Unpickler`, `pickle._Unpickler` and `_pickle.Unpickler`) are replaced. Code
   could give an unpickler its own `find_class` or `persistent_load`, and then a pickle could run code without the
   audit event. So the replaced classes refuse to load in three cases, outside the checked whole world. One is a
   subclass. Another is an unpickler given its own `find_class` or `persistent_load`. The third is a class whose
   `find_class` or `persistent_load` was replaced. The checker also refuses to import a second copy of `pickle` or
   `_pickle`, or to reload them, since a new copy would bring unguarded unpicklers.
4. The same hook refuses to open any other pickle file. That is a file whose name ends in `.pkl`, `.pickle`, `.pck`
   or `.pcl`, in any letter case, other than the hashed whole world. A Windows stream suffix (as in
   `task.pkl::$DATA`) and trailing dots or spaces do not hide the name. Nor does a Windows short name: the short
   name of a `.pickle` file ends in `.PIC` and holds a `~`, and such a name is refused too.

These guards defend against data files. A data file cannot choose its own route. The checker and the frozen code
open files only by names from folder listings and the exact-case map. Code that runs in the checking process could
still get around the guards. For example, it could subclass the original unpickler class, which it can reach through
the replaced one. It could also remove a guard before it acts, such as the finder that refuses a second copy of
`pickle`. Opening a hard link to a pickle under another name is not refused either, though unpickling its bytes is.
Such code would have to be in the frozen package or the source tree. The checker runs `labeller.py` only from bytes
whose hash matches the certificate. It compares the source tree's `.py` files with their pinned hashes too, but the
frozen code does that after it has imported them. A changed source file then fails the certificate, but it has
already run. So use only source trees you trust, as with the pickles.

The report counts, for each certificate, the unpickling calls and lookups it allowed, and lists anything it refused.

## Tested setup

The checker was tested on Windows 11 (version 10.0.26300) with CPython 3.12.13, numpy 2.5.3, scipy 1.18.1,
pandas 3.0.6, wntr 1.5.0 and pyyaml 6.0.3. These are the versions the search used. It has not yet been run on Linux
or macOS.

On 28 November 2026 the present version of the checker ran once on all 638 certificates of
`water-certificates.txt`. It read the original disk, whose data folder has the release's layout under another name.
There, each source tree is a full copy of the benchmark, with other folders beside the three code folders. Each
certificate's hash was checked against `certificates.sha256`, the default list.

- 634 passed and 4 failed. The run took 13.0 minutes at the lowest priority, about 1.2 seconds per certificate.
- The 4 failures are the ones the search runs found when they checked their own certificates.
- Two of them are certificates of task k2098. Each records a KL figure of exactly 0 that does not recompute as 0.
  The best-disjoint certificate records `kl_pilot` and `kl_unprofiled` as 0. They recompute as about 1.20 x 10^-23
  and 1.19 x 10^-23. Its main KL figure, 212.28, recomputes exactly. The w-hat certificate records all three
  figures as 0. Its main figure recomputes as about 1.52 x 10^-24, and the other two as above. The frozen check
  measures a difference relative to the recorded number, so any difference from 0 fails.
- The other two, of tasks k3248 and k3418, fail role checks of the sub-minimum rule. In both, the threshold test
  does not give an interior world. The twin certificate of k3248 also fails two overlap checks.
- For each of the 638 certificates, the search run recorded its own check of that certificate. The run's outcome,
  recomputed KL and list of differences are identical to that record, bit for bit.
- Each certificate unpickled exactly one file, its own whole world. No guard refused anything.
- Nothing at the root of a source tree was imported. The checker's finder served only the three packages, and it
  refused no import. The frozen code asked for git status 638 times, and the checker ran nothing.
- In every certificate, each recorded rule-file hash matched the package's file. Each certificate's commit matched
  its tree's `.census-commit`. For the four early certificates, it matched through the one stand-in that
  `pathmap.py` names.
- Every export, and `INDEX.csv` and `SHA256SUMS`, came out byte for byte as the released ones.
- For each export, the agreement number recomputed from the file alone matches the one `verify()` computed to
  within 2 parts in a million million.

We also built copies of the release layout from the release's files. They held only the files the checker needs.
The tests emulated a machine without the original disk and with a file system that keeps letter case. One copy was
placed below folders named `k7` and `ops-f3-c0042`. There, the present version gave the same results as on the
original disk for 12 certificates. They cover all 8 packages and all 3 source trees. Windows long paths were off,
so some certificate files were placed in short folders.

We also damaged or changed copies on purpose. With the present version, we ran 146 such cases, 18 of them new. We also
tried 43 wrong command lines, 5 wrong set-ups of a checking process and 66 ways to unpickle or to start a program. Each
count is of recorded cases; some cases run the checker more than once. All behaved as stated here. The ways to unpickle
that are not refused are the code-only routes that "Pickles: a warning" names. Some of the cases are below.

*Table 5. Some damaged copies and the checker's result.*

| Damaged or changed copy | Result |
|---|---|
| a certificate with its recorded KL changed in the fourth significant digit | FAIL: `verify()` finds the KL differs |
| a bundle file swapped for another task's | FAIL: `verify()` finds the bundle hash differs |
| a whole-world pickle with one bit flipped | FAIL: refused before it was loaded |
| a certificate with its bundle hashes deleted | FAIL: the certificate lacks a hash |
| a whole-world path in the wrong letter case, not in `locators.json` | FAIL: an error names both spellings |
| a `twin_of` name with lost capitals, not in the table | FAIL: an error names both spellings |
| a source-tree file with one line added | FAIL: the tree matches no pinned set |
| a pickle path that names census k 3967 for a draw of k 3966 | FAIL: the guard refuses k 3967 |
| a compiled file in a source tree that raises an error when run | PASS: it is never read |
| a certificate that makes the comparison after `verify()` raise an error | FAIL for it alone; the next certificate in the same process still passes |
| a module planted at the root of a source tree, such as `exports.py` or `scipy.py` | PASS: it is never imported |
| a certificate with its KL changed, and an `exports.py` at the tree's root that would hide the failure | FAIL: `verify()` finds the KL differs; the planted file never runs |
| a file named like a compiled extension module beside a source file | FAIL: refused before any frozen code runs |
| the package's allow-list with one byte added | FAIL: its hash is not the certificate's |
| a sub-minimum certificate with its role fields deleted | FAIL: it names no role |
| a released certificate with one role swapped for another known role | FAIL: its hash is not the one in the list; with `--no-expect`, PASS and a warning |
| a certificate that names a role the frozen code does not know | FAIL, also with `--no-expect` |
| a `.git` folder at a source tree's root whose settings name a command | PASS: the command never runs |
| a compiled `pathmap` module in `checker/__pycache__` | PASS: it is never run |
| a certificate swapped for another between planning and its check | FAIL: the certificate changed |
| two junction loops in a bundle folder | FAIL at once: the checker follows no link |
| a source tree whose `.census-commit` names another commit | FAIL: the commits differ |
| the package folder in the wrong letter case | FAIL: one message names both spellings |
| a release placed below folders named `k7` and `ops-f3-c0042` | PASS |
| an `--expect` list that gives one certificate two different hashes | exit status 2 |
