#!/bin/bash
# One piece of a simulation run. Array task t makes sets t*PER to t*PER+PER-1
# of the command given, writing <stem>_from<start>.* (see scripts/merge_shards.py).
#
# Usage, from the repo root (hpc/submit.sh does this for every run):
#   sbatch --array=0-19 --job-name=NAME hpc/shard.sbatch PER scripts/STEP.py ARGS...
# Write @PER@ in ARGS where the piece's set count goes (for example
# "--replicates @PER@" or "--mixture-2d @PER@"); --replicate-start is added here.
#SBATCH --output=logs/slurm/%x_%a.out
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=04:00:00

set -euo pipefail
per=$1
shift
start=$((SLURM_ARRAY_TASK_ID * per))
args=()
for a in "$@"; do args+=("${a//@PER@/$per}"); done

# One thread per task: the cluster runs the pieces side by side instead.
threads=${SLURM_CPUS_PER_TASK:-1}
export OMP_NUM_THREADS=$threads OPENBLAS_NUM_THREADS=$threads MKL_NUM_THREADS=$threads

echo "$(date) task $SLURM_ARRAY_TASK_ID on $(hostname): sets $start to $((start + per - 1))"
.venv/bin/python "${args[@]}" --replicate-start "$start"
echo "$(date) done"
