#!/bin/bash
# Step 60 on a SLURM cluster: 150 more simulated surveys from each of nine models, about 60 seconds a survey.
# Run from the repo root after hpc/setup.sh, passing any sbatch options the cluster needs, for example:
#   bash hpc/submit_step60.sh --account=ACCOUNT
# 135 tasks of 10 surveys, one core each. When the queue is empty:
#   .venv/bin/python scripts/60_more_stability_surveys.py --part collect --results results_cal
set -euo pipefail
mkdir -p logs/slurm
.venv/bin/python scripts/53_saved_models.py --part restore --results results_cal
for model in three_scales four_scales three_scales_linked smooth_linked3 smooth_linked4 four_groups eight_groups linked_groups linked_second; do
    # Tasks 10 to 24 of 10 surveys each are surveys 100 to 249.
    sbatch "$@" --job-name="s60_$model" --array=10-24 --time=01:00:00 --mem=4G hpc/shard.sbatch 10 \
        scripts/60_more_stability_surveys.py --model "$model" --replicates @PER@ --results results_cal
done
echo "watch with: squeue -u \$USER"
