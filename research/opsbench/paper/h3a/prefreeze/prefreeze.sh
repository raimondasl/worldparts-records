#!/bin/bash
# H3a pre-freeze checks 10.4 (export blob check) and 10.5 (controls at both versions), from the frozen worktree at
# the run commit c009b9e; development k only; one process at a time (census_x lowers its own priority).
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
WT=C:/Users/raimo/world-model/_work/opsbench-h3a
PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
O=D:/worldparts-data/census/controls-h3a
L=D:/worldparts-data/census/prefreeze-h3a.log
cd $WT || exit 2
echo "$(date '+%F %T') START export-check (commit $(git rev-parse HEAD))" >> $L
bash research/census_export.sh export >> $L 2>&1; echo "$(date '+%F %T') END rc=$? export-check" >> $L
for V in 0bc65c2 6613304; do
  test -e $O/$V && { echo "$O/$V exists; refusing" >> $L; exit 2; }
  echo "$(date '+%F %T') START controls $V" >> $L
  PYTHONPATH=$WT $PY -P research/census_x.py controls --version-src D:/worldparts-data/census/src-$V --out $O/$V --checks all > $O-$V.stdout.log 2>&1
  echo "$(date '+%F %T') END rc=$? controls $V" >> $L
done
echo "$(date '+%F %T') PREFREEZE DONE" >> $L
