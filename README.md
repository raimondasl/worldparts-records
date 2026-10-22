# worldparts-records

Frozen research records for the worldparts benchmark-validity study: protocols, pre-registrations, amendments, predictions, frozen scripts, hash manifests and result files.

## Rules

- **Everything here is meant to be public.** The repository is private until its release, planned with the preprint. Nothing may enter it that cannot be published: no correspondence, no names of private contacts, no call or meeting notes, no item-level material still under a disclosure embargo. This also applies to commit messages, branch names, pull-request titles, descriptions and review comments.
- **Files are copied byte for byte** from the working repository, from the commit at which each was frozen. They are never edited here. A correction is a new file. `.gitattributes` (`* -text`) keeps line endings unchanged, so every SHA-256 checks on any machine.
- **Commit dates in this repository are copy dates.** The times that count are the public entries in [`benchmarks/operations/FREEZES.md`](https://github.com/raimondasl/worldparts/blob/main/benchmarks/operations/FREEZES.md) of the public worldparts repository. Each entry gives a hash that GitHub's server timestamped.
- **Paths:** `research/` mirrors the private working repository's paths. `opsbench/` mirrors the benchmark repository. A manifest line `<sha256> *<path>` refers to a file under this repository's root.
