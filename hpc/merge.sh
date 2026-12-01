#!/bin/bash
# After every job from hpc/submit.sh or hpc/submit_round2.sh has finished: join the pieces and list
# the merged files to copy back. Run from the repo root.
set -euo pipefail
.venv/bin/python scripts/merge_shards.py --results results_k4 --all
.venv/bin/python scripts/merge_shards.py --results results --all

echo
echo "merged files (copy these back; the _from pieces can be deleted once checked):"
ls results_k4/replication_calibration_*_sep*.csv results_k4/replication_calibration_*_selectk.csv results_k4/replication_calibration_*_gap*.csv \
    results_k4/fit_calibration_*.csv results/lumpiness_*.csv 2>/dev/null | grep -v "_from" || true
echo
echo "pieces that failed, if any:"
grep -L "done$" logs/slurm/*.out 2>/dev/null || echo "   none"
