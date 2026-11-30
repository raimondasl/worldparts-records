#!/usr/bin/env bash
# Run 2, component 1 (CENSUS.md section 1): fresh exports of the two generator versions and the proof that the
# census draws them unchanged. Development only; scratch under D:/worldparts-data/census; one process at a time,
# BLAS at one thread, idle priority (the Python tools set it themselves).
#
#   bash research/census_export.sh export     # git archive 0bc65c2 and 6613304, verify every blob
#   bash research/census_export.sh identity   # plain path vs census path, both versions, then the pairing table
#   bash research/census_export.sh all
#
# The exports are `git archive` of the committed trees (no CRLF conversion: core.autocrlf=false), never the old
# D:/worldparts-data/h1 copies (CRLF line ends, an ablated validation/realise.py). Every exported file's blob id
# (git hash-object --no-filters) must equal the commit's blob id; the check runs before anything imports the
# export, because validation/bins.py writes a deadband cache into validation/_cache at run time.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"           # this worktree (shares the object database of worldparts-opsbench)
ROOT=/d/worldparts-data/census
PY=/d/worldparts-data/mutation/venv-branch/Scripts/python.exe
VERSIONS=(0bc65c2 6613304)
CELLS=(F1/G-ind F1/G-epa F2/G-ind F3/G-ind F3/G-epa F4/G-ind F4/G-epa)
KS=(11000 11001 11002)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONIOENCODING=utf-8

win() { cygpath -m "$1"; }   # Windows Python cannot open /d/... paths

do_export() {
  for c in "${VERSIONS[@]}"; do
    local dst="$ROOT/src-$c"
    if [ -e "$dst" ]; then
      echo "export $c: $dst exists (not rewritten)"
    else
      mkdir -p "$dst"
      git -C "$REPO" -c core.autocrlf=false archive --format=tar "$c" | tar -x -C "$dst"
      git -C "$REPO" rev-parse "$c^{commit}" > "$dst/.census-commit"
      echo "export $c: written to $dst"
    fi
    # blob check: every tracked path, its exported bytes hashed without filters
    local tmp; tmp="$(mktemp -d)"
    git -C "$REPO" ls-tree -r "$c" | awk '$2 == "blob" {print $3 "\t" $4}' > "$tmp/tree.tsv"
    cut -f2 "$tmp/tree.tsv" > "$tmp/paths.txt"
    (cd "$dst" && git hash-object --no-filters --stdin-paths < "$(cygpath -m "$tmp/paths.txt")") > "$tmp/got.txt"
    cut -f1 "$tmp/tree.tsv" > "$tmp/want.txt"
    local n bad
    n=$(wc -l < "$tmp/want.txt")
    bad=$(paste "$tmp/want.txt" "$tmp/got.txt" | awk '$1 != $2' | wc -l)
    echo "export $c: $n blobs checked, $bad differ"
    rm -rf "$tmp"
    [ "$bad" -eq 0 ] || { echo "export $c: BLOB MISMATCH"; exit 1; }
  done
}

do_identity() {
  for c in "${VERSIONS[@]}"; do
    local src; src="$(win "$ROOT/src-$c")"
    local base="$ROOT/identity/$c"
    if [ -e "$base" ]; then echo "identity $c: $base exists (not rewritten)"; continue; fi
    mkdir -p "$base"
    local draws=()
    for cell in "${CELLS[@]}"; do for k in "${KS[@]}"; do draws+=("census:$cell:$k:0"); done; done
    # 1. the plain path: research/mutation_compare.py, unmodified, run through runpy with its scratch guard
    #    rebound to the census folder (its own guard only allows D:/worldparts-data/mutation)
    local t0=$SECONDS
    PYTHONPATH="$src" "$PY" -P - "$(win "$REPO/research/mutation_compare.py")" "$(win "$base/plain")" \
        "${draws[@]}" <<'EOF' 2>&1 | tee "$base/plain.log"
import runpy, sys
tool, out, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
g = runpy.run_path(tool, run_name="mc")
g["main"].__globals__["SCRATCH"] = "D:/worldparts-data/census"  # run_path returns a copy of the globals
sys.argv = ["mc", "draw", "--out", out, "--stream-index", "census=3", "--realisations", "1,2"] + sum(
    [["--draw", s] for s in specs], [])
sys.exit(g["main"]())
EOF
    echo "identity $c: plain path $((SECONDS - t0)) s"
    # 2. the census module's draw path (same specs, same layout, plus the pairing records)
    t0=$SECONDS
    "$PY" -P "$(win "$REPO/research/census_x.py")" draw --version-src "$src" --out "$(win "$base/census")" \
        --cells all --k 11000-11002 --attempt 0 --realisations 1,2 2>&1 | tee "$base/census.log"
    echo "identity $c: census path $((SECONDS - t0)) s"
    # 3. file-by-file comparison (timing.jsonl and the census path's pairing.jsonl are not draws)
    "$PY" -P "$(win "$REPO/research/mutation_compare.py")" diff "$(win "$base/plain")" "$(win "$base/census")" \
        2>&1 | grep -v "pairing.jsonl" | tee "$base/diff.log"
  done
  # 4. pairing: the same census k at both versions (plant per k; attempts; what differs)
  "$PY" -P "$(win "$REPO/research/census_x.py")" pair --left "$(win "$ROOT/identity/0bc65c2/census")" \
      --right "$(win "$ROOT/identity/6613304/census")" --out "$(win "$ROOT/identity/pairing.json")"
}

case "${1:-all}" in
  export) do_export ;;
  identity) do_identity ;;
  all) do_export; do_identity ;;
  *) echo "usage: $0 export|identity|all"; exit 2 ;;
esac
