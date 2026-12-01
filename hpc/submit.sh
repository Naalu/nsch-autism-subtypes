#!/bin/bash
# Submit every cluster run as its own job array. Run from the repo root after
# hpc/setup.sh, passing any sbatch options the cluster needs, for example:
#   bash hpc/submit.sh --account=ACCOUNT
# Times are set from single-core timings of one piece: about 45 seconds per
# step 15 survey, under a minute per four-scale clumping survey, and up to
# 6 minutes to fit the two-bell model in the four age and era cells.
set -euo pipefail
mkdir -p logs/slurm
extra=("$@")

# run NAME TASKS PER TIME MEM SCRIPT ARGS...  (write @PER@ where the piece's survey count goes)
run() {
    local name=$1 tasks=$2 per=$3 time=$4 mem=$5
    shift 5
    local id
    id=$(sbatch --parsable ${extra[@]+"${extra[@]}"} --job-name="$name" --array=0-$((tasks - 1)) --time="$time" --mem="$mem" hpc/shard.sbatch "$per" "$@")
    printf "%-26s job %-10s %3d pieces of %3d surveys\n" "$name" "$id" "$tasks" "$per"
}

S15=(scripts/15_replication_calibration.py --results results_k4 --k 4)
S18=(scripts/18_smooth_nulls.py --results results)

# 1. Four types moved toward each other: replication (100 surveys) and clumping (100 surveys) at each separation.
for s in 0.6 0.7 0.8 0.85 0.9 0.925 0.95; do
    run "sep${s}_replication" 10 10 02:00:00 4G "${S15[@]}" --types-k 4 --depend-on age-year --separation "$s" --replicates @PER@
    run "sep${s}_clumping" 1 100 01:00:00 4G "${S18[@]}" --class-k 4 --depend-on age-year --separation "$s" --replicates @PER@
done

# 2. Two bells and the blurred copy fitted by age and era, on the two-scale clumping measure (50 surveys each).
run twobells_clumping 5 10 01:00:00 4G "${S18[@]}" --mixture-2d @PER@ --depend-on age-year
run blurred_clumping 5 10 01:00:00 4G "${S18[@]}" --blurred-2d @PER@ --depend-on age-year

# 3. Clumping on four scales for every matched kind (50 surveys each).
run types_measure4 10 5 02:00:00 8G "${S18[@]}" --class-k 4 6 8 --depend-on age-year --measure-scales 4 --replicates @PER@
run bell_measure4 5 10 02:00:00 8G "${S18[@]}" --scales-k 4 --depend-on age-year --measure-scales 4 --replicates @PER@
run twobells_measure4 5 10 02:00:00 8G "${S18[@]}" --mixture-2d @PER@ --depend-on age-year --measure-scales 4
run blurred_measure4 5 10 02:00:00 8G "${S18[@]}" --blurred-2d @PER@ --depend-on age-year --measure-scales 4

echo
echo "watch with: squeue -u \$USER    then, when the queue is empty: bash hpc/merge.sh"
