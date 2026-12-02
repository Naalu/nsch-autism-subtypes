#!/bin/bash
# Second round of cluster runs, for the paper's second review. Run from the repo
# root after `git pull` (the cluster copy must have this commit), passing any
# sbatch options the cluster needs, for example:
#   bash hpc/submit_round2.sh --account=ACCOUNT
# Three analyses, all with every model fitted within age band and survey era as
# before, and all split into pieces that scripts/merge_shards.py joins:
#   A. The stability rule for K applied inside every simulated survey (step 15
#      --select-k), so the whole pipeline is calibrated: choose K, then replicate.
#   B. A tuned setting for a scale model too: the two bells moved apart by a gap
#      factor g (steps 15 and 18 --bell-gap), the counterpart of the groups'
#      separation sweep.
#   C. The fit score calibrated by simulation (step 26): fit four scales, four
#      groups and eight groups to surveys simulated from groups, tuned groups,
#      one bell and two bells, and see where the real BIC gaps fall.
# Times are generous single-core estimates: about 10 minutes per survey for the
# stability rule (K = 2 up, 50 resamples each), 6 minutes to fit the two-bell
# model in the four cells, and 2 to 3 minutes per survey for step 26.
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

S15=(scripts/15_replication_calibration.py --results results_k4 --k 4 --depend-on age-year)
S18=(scripts/18_smooth_nulls.py --results results --depend-on age-year)
S26=(scripts/26_fit_calibration.py --results results_k4)

# A. Choose K by the stability rule in 100 surveys of each model, two surveys per piece.
run selectk_groups 50 2 04:00:00 4G "${S15[@]}" --types-k 4 --select-k --replicates @PER@
run selectk_tuned 50 2 04:00:00 4G "${S15[@]}" --types-k 4 --separation 0.9 --select-k --replicates @PER@
run selectk_bell 50 2 04:00:00 4G "${S15[@]}" --scales 4 --select-k --replicates @PER@
run selectk_three 50 2 04:00:00 4G "${S15[@]}" --scales 3 --select-k --replicates @PER@
run selectk_twobells 50 2 04:00:00 4G "${S15[@]}" --mixture-scales --select-k --replicates @PER@
run selectk_blurred 50 2 04:00:00 8G "${S15[@]}" --blurred-scales --select-k --replicates @PER@

# B. Two bells moved apart: replication (100 surveys) and bunching on two and four scales (50 each) at every gap.
for g in 1.1 1.2 1.3 1.4 1.5 2; do
    run "gap${g}_replication" 10 10 02:00:00 4G "${S15[@]}" --mixture-scales --bell-gap "$g" --replicates @PER@
    run "gap${g}_bunching2" 5 10 01:30:00 4G "${S18[@]}" --mixture-2d @PER@ --bell-gap "$g"
    run "gap${g}_bunching4" 5 10 02:30:00 8G "${S18[@]}" --mixture-2d @PER@ --bell-gap "$g" --measure-scales 4
done

# C. The fit score under known truth: 50 surveys from each generating model, five per piece.
for gen in groups tuned bell twobells eight; do  # eight reads step 3's lca_k8.npz from results/
    run "fit_${gen}" 10 5 02:30:00 8G "${S26[@]}" --generator "$gen" --replicates @PER@
done

echo
echo "watch with: squeue -u \$USER    then, when the queue is empty: bash hpc/merge.sh"
