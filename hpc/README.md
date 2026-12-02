# Running the simulations on a SLURM cluster

Steps 15 and 18 simulate many surveys, and every simulated survey is
independent of the others. These scripts split a run into pieces, run the
pieces side by side as a SLURM job array, and join them into the same files
a single run writes. They were written for NAU's Monsoon cluster but use
nothing specific to it.

A piece run with `--replicates 5 --replicate-start 20` makes simulated
surveys 20 to 24, each from a seed set by its number, so the joined file
holds exactly the surveys a single long run would. `scripts/merge_shards.py`
refuses to join pieces when a survey is missing or appears twice.

## Files

| File | What it does |
|---|---|
| `setup.sh` | Builds `.venv` with uv on a login node; lists the step 3 and real-check files still to copy in |
| `shard.sbatch` | One piece: array task `t` runs surveys `t*PER` to `t*PER+PER-1` of the command it is given |
| `submit.sh` | Submits every run as its own job array |
| `merge.sh` | Joins the pieces in `results_k4/` and `results/` and lists the merged files |

## Steps

1. On a login node, in a folder with room (for example `/scratch/$USER`):
   ```bash
   git clone -b site-mockup https://github.com/Naalu/nsch-autism-subtypes.git
   cd nsch-autism-subtypes
   bash hpc/setup.sh
   ```
2. Step 15 sorts every simulated survey with the same four-group model and
   compares with the real checks, so it needs these files from the computer
   that ran steps 3 to 9 (run this there, from the repo root):
   ```bash
   scp results_k4/{lca_k4.npz,replicate.json,forward_2025.json,age_bands.json,crosscheck_kmeans.json} \
       USER@CLUSTER:/scratch/USER/nsch-autism-subtypes/results_k4/
   ```
   The processed analysis table is in git, so nothing else is needed.
3. Submit, naming the allocation to charge:
   ```bash
   bash hpc/submit.sh --account=ACCOUNT
   squeue -u $USER          # watch the queue
   ```
   Each piece writes `logs/slurm/<run>_<task>.out`.
4. When the queue is empty: `bash hpc/merge.sh`, then copy the merged files
   it lists back into the same folders on the main computer.

## What `submit.sh` runs

| Run | Script and options | Output |
|---|---|---|
| Types moved toward each other, replication | step 15 `--types-k 4 --depend-on age-year --separation s`, 100 surveys for each `s` | `results_k4/replication_calibration_types4_age-year_sep<s>.csv` |
| Types moved toward each other, clumping | step 18 `--class-k 4 --depend-on age-year --separation s`, 100 surveys for each `s` | `results/lumpiness_types_age-year_sep<s>.csv` |
| Two bells and blurred copy by age and era, clumping | step 18 `--mixture-2d` and `--blurred-2d` with `--depend-on age-year`, 50 surveys each | `results/lumpiness_mixture2_2d_age-year.csv`, `results/lumpiness_blurred4_2d_age-year.csv` |
| Clumping on four scales for every matched kind | step 18 with `--measure-scales 4`: four, six and eight types, the smooth bell, two bells and the blurred copy, all by age and era, 50 surveys each | `results/lumpiness_*_measure4.csv` |

The separation values are 0.6, 0.7, 0.8, 0.85, 0.9, 0.925 and 0.95. At 1
the types are the fitted ones (the existing `types4_age-year` runs); the
real children's clumping score of 94 falls between about 0.9 and 0.95.

## Second round (`submit_round2.sh`)

Three analyses that reviewers asked for. Pull this commit on the cluster
first (`git pull`); the inputs are the same as the first round, plus nothing
new. Submit with `bash hpc/submit_round2.sh --account=ACCOUNT`, then
`bash hpc/merge.sh` when the queue is empty.

| Run | Script and options | Output |
|---|---|---|
| A. Choose K inside every simulated survey (100 per model): four groups as fitted, 10% closer, smooth bell, three scales, two bells, blurred copy | step 15 `--select-k` (stability rule: K = 2 up, 50 resamples each, largest K whose groups all reach Jaccard 0.75) | `results_k4/replication_calibration_<model>_age-year[_sep0.9]_selectk.csv`, with rows `stability K=<k>` and `selected K` beside the four tests |
| B. Two bells moved apart by a gap factor g = 1.1, 1.2, 1.3, 1.4, 1.5 and 2 (a smoke test put g = 1.5 above the real bunching): replication (100) and bunching on two and four scales (50 each) | step 15 `--mixture-scales --bell-gap g`; step 18 `--mixture-2d --bell-gap g [--measure-scales 4]` | `results_k4/replication_calibration_mixture4_age-year_gap<g>.csv`, `results/lumpiness_mixture2_2d_age-year_gap<g>[_measure4].csv` |
| C. The fit score under known truth: four scales, four groups and eight groups fitted to 50 surveys from each of groups, tuned groups, eight groups, one bell and two bells (pooled fits, as in Table 2; eight groups was run later in the cloud copy) | step 26 `--generator <name>` | `results_k4/fit_calibration_<name>.csv` |

About 460 array tasks in all; each finishes well inside its time limit on one
core. Copy the merged files listed by `merge.sh` back to the same folders.
