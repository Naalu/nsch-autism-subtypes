#!/bin/bash
# Step 61 on a SLURM cluster: the final runs. Only after the public freeze (docs/planned-procedure-plan.md).
# Run from the repo root after hpc/setup.sh, passing any sbatch options the cluster needs, for example:
#   SIMULATIONS=100 bash hpc/submit_final.sh --account=ACCOUNT
# The runs for children with ADHD also need results_cal/adhd (sample.parquet and five models) from the main computer.
# One core per task. Every task can be submitted again: surveys on file are skipped.
set -euo pipefail
grep -q "^SERIES = 2" scripts/61_final_runs.py || { echo "SERIES is not 2: the code has not been frozen"; exit 1; }
simulations=${SIMULATIONS:-50}
mkdir -p logs/slurm
.venv/bin/python scripts/53_saved_models.py --part restore --results results_cal

# run NAME TASKS PER TIME ARGS...
run() {
    local name=$1 tasks=$2 per=$3 time=$4
    shift 4
    sbatch --parsable ${extra[@]+"${extra[@]}"} --job-name="$name" --array=0-$((tasks - 1)) --time="$time" --mem=6G \
        hpc/shard.sbatch "$per" scripts/61_final_runs.py --results results_cal --replicates @PER@ "$@"
}
extra=("$@")

for model in three_scales four_scales three_scales_linked smooth_linked3 smooth_linked4 four_groups eight_groups; do
    run "a1_$model" 50 1 04:00:00 --part refits --model "$model"
done
run a1_linked_groups 100 1 04:00:00 --part refits --model linked_groups

if [ -f results_cal/adhd/sample.parquet ]; then
    for model in three_scales four_scales smooth_linked3 four_groups linked_groups; do
        run "a2_$model" 40 25 01:00:00 --part adhd --model "$model"
    done
    run a2_real 10 10 01:00:00 --part adhdreal
else
    echo "results_cal/adhd is missing: the ADHD runs were not submitted"
fi

for model in three_scales three_scales_linked smooth_linked4 four_groups eight_groups linked_groups; do
    run "a3_$model" 12 25 01:00:00 --part sizes --model "$model"
done

for model in four_groups linked_groups three_scales smooth_linked4 hybrid; do
    # The large survey is fitted once, and the surveys drawn from it wait for that.
    fitted=$(run "e_fit_$model" 1 0 08:00:00 --part reference --model "$model")
    extra=("$@" --dependency="afterok:$fitted")
    run "e_ref_$model" 20 1 02:00:00 --part reference --model "$model"
    extra=("$@")
done
for model in three_scales smooth_linked4; do
    run "e_$model" 100 1 05:00:00 --part advice --model "$model" --simulations "$simulations"
done
for model in four_groups linked_groups hybrid; do
    run "e_$model" 40 1 05:00:00 --part advice --model "$model" --simulations "$simulations"
done
