# Subtypes or scales? Co-occurring diagnoses in autistic children

[![CI](https://github.com/Naalu/nsch-autism-subtypes/actions/workflows/ci.yml/badge.svg)](https://github.com/Naalu/nsch-autism-subtypes/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Start with the site: <https://naalu.github.io/nsch-autism-subtypes/>.** It explains the question, walks through the evidence with interactive figures, and holds every result. This README covers what the project asks and how to run the code.

## The problem

Studies keep reporting three or four "subtypes" of autism based on which other conditions a child has (ADHD, anxiety, epilepsy and so on). Finding the same groups twice is the evidence those studies treat as their strongest. But a clustering method always returns the number of groups it is asked for, and if children vary smoothly it may cut that variation in the same places every time. If so, replication passes with or without subtypes, and passing it shows little.

We test that on a national survey: the National Survey of Children's Health, 2016 to 2025, with 8,891 autistic children aged 6 to 17 in the 2016 to 2024 fitting sample, 1,505 more in 2025, and 18 parent-reported co-occurring diagnoses. We sort the children into groups with a latent class model, fit by our own NumPy implementation and checked against the StepMix library, and put the groups through four replication tests whose pass mark was fixed in advance. Then we run the same tests, and three other checks, on surveys simulated from fitted models with groups and without, where every child sits on a few continuous scales.

What we found is on the [site](https://naalu.github.io/nsch-autism-subtypes/) and in the course paper (`paper/class/main.pdf`; rebuild it with `make class-paper`).

Course project for CS 472/572 (Unsupervised Learning) at Northern Arizona University, fall 2026. Chris Reger and Haley Berger.

## New here? Read in this order

1. `docs/background.md`: the question, the survey, and every method in plain language, with a glossary. No statistics background assumed.
2. `reports/data-overview.md`: what the data looks like, raw and processed, with figures.
3. The numbered scripts in `scripts/`, in order. Each begins with a summary of what it does and why.
4. `docs/validation-checklist.md`: each check, the decisions made after seeing results, and how the design compares with published subtyping studies.
5. `paper/class/main.pdf`: the conference-style paper for the course (source beside it; `make class-paper` rebuilds it). `paper/` holds a longer journal manuscript in progress (`make paper`).

For working on the code: `docs/implementation.md` (how our implementations work and are tested), `docs/outputs.md` (every file the pipeline writes, and how to add a condition or a check) and `reports/implementation-comparison.md` (our code against StepMix, SciPy and scikit-learn).

## What's here

```
config/conditions.yaml        the 18 conditions, the survey items behind each, and every item left out, with reasons
data/processed/               the analysis table (committed), codebook, selection counts
src/nsch_subtypes/            the package
  data.py, config.py          download, select children, build the 0/1 flags (steps 1 and 2)
  lca.py                      latent class model fit by EM, from scratch
  hierarchical.py             Jaccard distance and average linkage, from scratch
  partition.py                k-means, from scratch
  latent_trait.py             the continuous alternative: a latent trait model with 1 to 4 scales, from scratch
  factor_mixture.py           groups and scales in one model: a mixture of bell curves on the scales, from scratch
  site_data.py                shapes results into the website's data files, without identifiers
  reference.py, backends.py   StepMix, SciPy and scikit-learn versions, and the switch between theirs and ours
  validate.py                 agreement, replication, stability, and the test of group label against count
  describe.py                 survey-weighted national shares with confidence intervals
  synthetic.py, plots.py      made-up data for tests; shared figure styling
scripts/
  01_select.py ... 29_dropped_children.py   one pipeline step each (tables below)
  sweep_k.sh                  runs steps 4 to 17 at several K
  make_results_figures.py     draws reports/figures/results/ and writes reports/tables/
  make_paper_figures.py, make_paper_tables.py      the papers' figures, tables and numbers (paper/generated/)
  make_class_figures.py       two figures redrawn at single-column size for the course paper
  make_data_overview.py       the data overview
  compare_backends.py, compare_clustering.py       our code against the libraries
  build_site_*.py             the website's data files
  merge_shards.py             joins simulation pieces run on a cluster
hpc/                          SLURM scripts for the long simulations (steps 15, 18 and 26)
site/                         the website (SvelteKit); see site/README.md
reports/
  figures/results/, tables/   the results figures and the tables every reported number comes from
  data-overview.md            the data in raw and processed form, with figures
  implementation-comparison.md   our code against the library versions
paper/                        the journal manuscript (LaTeX, one file per section; make paper)
paper/class/                  the course paper (one file; make class-paper)
docs/                         background, implementation, validation checklist, outputs, team notes
tests/                        unit tests on synthetic data; an end-to-end smoke test and a real-data regression test (make smoke)
```

## Run it

Needs Python 3.11 or later and [uv](https://docs.astral.sh/uv/). Nothing has to be downloaded or rerun to check the work: the analysis table (`data/processed/analysis.parquet`), every table of results (`reports/tables/`) and every figure (`reports/figures/`) are committed.

### Check the paper's main result in about a minute

```bash
pip install numpy pandas pyarrow
python verify/check.py         # or: make verify
```

This draws simulated surveys from the saved models, sorts them with code that shares nothing with the rest of this repository, and compares every score with the paper's. It also runs [in the browser](https://colab.research.google.com/github/Naalu/nsch-autism-subtypes/blob/main/verify/verify.ipynb) with nothing to install. [`verify/README.md`](verify/README.md) has the longer versions: all 1,400 surveys, new random surveys, and a full rerun that starts from the saved models.

### Check the rest in about fifteen minutes

```bash
git clone https://github.com/Naalu/nsch-autism-subtypes
cd nsch-autism-subtypes
uv sync --group dev
make test                      # unit tests of our implementations on synthetic data (under a minute)
make fit                       # step 3 on the real children with our code: latent class models K = 1 to 8 (about 5 minutes; the papers' K = 9 to 12 need `uv run python scripts/03_fit_lca.py --k-min 9 --k-max 12`)
make fit BACKEND=reference     # the same models with StepMix
make compare                   # our fits against StepMix's, and our k-means and hierarchical code against scikit-learn and SciPy (about 5 minutes)
```

The two fits go to `results/` and `results_reference/`, and `make compare` writes its tables to `reports/tables/` (`backend_comparison.csv`, `backend_clustering.csv`). `reports/implementation-comparison.md` is the written version of that comparison.

### Run more

```bash
make smoke                     # steps 1 to 17 once each at tiny settings (about 5 minutes)
make sweep                     # steps 4 to 17 at K = 4 to 8, then the figures (5 to 7 hours)
make class-paper               # build paper/class/main.pdf (needs LaTeX)
make paper                     # build paper/main.pdf and paper/supplement.pdf (needs LaTeX)
make download                  # optional: rebuild the analysis table from the Census files (about 60 MB)
```

`make help` lists every target. The long simulations (steps 15, 18 and 26 at full size) were run in pieces on a SLURM cluster with the scripts in `hpc/`; their tables are committed, so nothing needs a cluster.

Without uv, `requirements.txt` pins the same versions as `uv.lock`, with pytest and ruff: `python -m venv .venv`, activate it, `pip install -r requirements.txt -e .`, then add `PY=python` to any target (`make test PY=python`, `make fit PY=python`). Regenerate the file after changing dependencies with `uv export --frozen --format requirements-txt --no-hashes --no-emit-project -o requirements.txt`.

`make` uses our from-scratch NumPy code by default; add `BACKEND=reference` to run the StepMix / SciPy / scikit-learn versions instead, which write to `results_reference/` so they never overwrite the main run. Every script takes `--help`. A run writes to `results/` and `results_k{K}/`, which are not in git; `docs/outputs.md` lists those files, and the committed copies of the numbers are in `reports/tables/`.

The survey can also be read through the [nsch](https://github.com/NAU-ASD3/nsch-py) package: `uv sync --extra nsch`, then `scripts/01_select.py --loader nsch`. That path is experimental until nsch publishes a release.

## The pipeline

| Step | Script | What it does | Pass line |
|---|---|---|---|
| 1 Select | `01_select.py` | Children aged 6 to 17 whose parent says they currently have autism, every year 2016 to 2025 | |
| 2 Encode | `02_encode.py` | One 0/1 flag per condition; items dropped if they changed wording, left the survey, or are under 1% prevalence | |
| 3 Group | `03_fit_lca.py` | Latent class model for K = 1 to 8, 20 random starts each; BIC, entropy and a column-shuffled baseline. Does not choose K | |
| 4 Cross-check | `04_crosscheck.py` | A second method (k-means, hierarchical clustering with average linkage, and six others) cut at the same K, compared with the adjusted Rand index | ARI ≥ 0.65 |
| 5 Replicate | `05_replicate.py` | Fit on 2016 to 2021, refit on 2022 to 2024, both label the 2022 to 2024 children | ARI ≥ 0.65 |
| 6 Resample | `06_bootstrap.py` | 200 bootstrap refits; how much of each group comes back | mean Jaccard ≥ 0.75 |
| 7 Describe | `07_describe.py` | Weighted national share of each group with 95% CI; severity, age and sex by group; the test of group label against count | |
| 8 Forward | `08_forward_2025.py` | Frozen 2016 to 2024 model against a fresh fit on 2025 | ARI ≥ 0.65 |
| 9 Age bands | `09_age_bands.py` | Refit within ages 6 to 11 and 12 to 17; compare with the pooled groups | ARI ≥ 0.65 |
| 10 Parallel | `10_parallel_ever.py` | Refit on flags built from the "ever told" items | ARI ≥ 0.65 |
| 11 Robustness | `11_robustness.py` | Survey-weighted fit, dropped-children comparison, seed sensitivity | |
| 12 Scales | `12_dimensions.py` | Latent trait models with 1 to 4 scales against the groups; pairwise fit; simulations from each model | |
| 13 Choose | `13_heldout_selection.py` | Held-out likelihood for every model on later years; K = the largest K whose groups all come back under resampling | |
| 14 Calibrate | `14_shape_and_stability.py` | The stability and bunching checks on simulated data with no groups and with groups built in, as a yardstick | |
| 15 Calibrate | `15_replication_calibration.py` | The replication checks (steps 4, 5, 8, 9) on simulated data with no groups and with groups built in | |
| 16 Outcomes | `16_outcomes.py` | Step 7's test on three held-out outcomes (severity, missed care, emergency visits), scored on 2025 too; whether the links with group changed in the pandemic years; the groups refit without 2020 and 2021 | |
| 17 Mixture | `17_factor_mixture.py` | Factor mixture models: 1 to 4 groups placed on the two scales, with shared or separate spreads; held-out years; the same models on simulated data with no groups and with nothing but groups | |

Steps 18 to 29 were added after the first full run. Each is run directly (`uv run python scripts/21_mixture_spread.py --help` shows the options) and writes to `results/` or `results_k4/`.

| Step | Script | What it does |
|---|---|---|
| 18 | `18_smooth_nulls.py` | The bunching score on simulated surveys with no groups whose spread is not bell-shaped, and on surveys with groups |
| 19 | `19_null_checks.py` | Whether a simulated survey with no groups reproduces countable features of the real answers (diagnoses per child, pairs, distinct patterns) |
| 20 | `20_check_diagnostics.py` | How well each check tells the kinds of simulated survey apart, and which pairs of diagnoses each fitted model misses |
| 21 | `21_mixture_spread.py` | Four scales with a spread made of one, two or three bell curves, compared by BIC with the group models |
| 22 | `22_spread_maps.py` | Maps of one typical simulated survey of each kind, for the site |
| 23 | `23_prediction_intervals.py` | Bootstrap intervals for the 2025 prediction comparison of step 16 |
| 24 | `24_describe_sample.py` | Who the children are, by group, and missed care by number of diagnoses within each group |
| 25 | `25_tuned_fit.py` | The fit of the four groups after pulling them toward each other |
| 26 | `26_fit_calibration.py` | The BIC comparison rerun on simulated surveys with groups and without, to see what it prefers when the answer is known |
| 27 | `27_four_scale_refits.py` | The four-scale model refit from other starts, on a finer grid and with a looser slope limit, to see how far its BIC moves |
| 28 | `28_cell_fit_gaps.py` | Four and eight groups against three and four scales, fitted within each age band and survey era, to see whether pooling ages drives the fit comparison |
| 29 | `29_dropped_children.py` | The children dropped for a blank answer against those kept, on age, sex, era, severity rating and the answers they did give |

### Published class analyses under the same calibration (steps 30 to 36)

These steps put latent class analyses that others have published from this survey through the paper's calibration. What is run, the tolerances for reproducing a paper and the wording of the outcome were fixed in [`docs/reanalysis-plan.md`](docs/reanalysis-plan.md) before any of the papers' data were opened; every later change is logged there with its date. Each step is run directly and needs the survey file for its year (`uv run python scripts/01_select.py --years 2016 --download`).

| Step | Script | What it does |
|---|---|---|
| 30 | `30_reproduce_he2026.py` | Reproduction test for He et al. 2026 (2023 file, nine diagnoses, four classes) |
| 31 | `31_diagnose_he2026.py` | Three logged checks on why step 30 missed: counts, fit statistics, random starts |
| 32 | `32_reproduce_lew2019.py` | Reproduction test for Lew and Xian 2019 (2016 file, nine adversity items, four classes) |
| 33 | `33_reproduce_krishnan2025.py` | Reproduction test for Krishnan and Orsmond 2025; needs 2021 and 2022 files copied before one item was removed from the public files |
| 34 | `34_lew2019_scales.py` | Class and scale models on Lew and Xian's children, with every model's BIC |
| 35 | `35_lew2019_calibration.py` | 100 simulated surveys from the classes and 100 from scales: the paper's BIC table, split-half replication and the fit gap on each |
| 36 | `36_lew2019_label_vs_count.py` | Class label against a count of adversities, by cross-validated log loss |

`scripts/make_reanalysis_tables.py` turns their tables into the paper's numbers and tables.

`make sweep` (or `scripts/sweep_k.sh 4 5`) runs steps 4 to 12, 15 and 16 at each K into `results_k{K}/`, then steps 13, 14 and 17 and `scripts/make_results_figures.py`. Step 17 alone is `make mixture`. `make site-data` writes the website's data files from the results.

Steps 1 to 3 are a complete project on their own. Steps 4, 5, 8, 9 and 10 are independent checks of the groups from step 3; step 6 measures stability under resampling, which step 13 uses to choose K; 11 and 12 ask whether the modeling choices and the description by groups hold up; 13 asks how much structure carries over to new children; 14 and 15 measure what the checks score when the answer is known; 16 asks what the groups predict; 18 to 29 extend the simulated comparisons of 14, 15 and 17 and add intervals and descriptions. Step 7 turns the result into national numbers. Survey weights are used only to describe the groups (steps 7, 8, 16 and 24, and the weighted-fit check in 11), never to fit the main model.

The pass lines and the count test were set in the project proposal on October 13, 2026, before any model was fit. The rule for choosing K was set later; `docs/validation-checklist.md` records that and every other decision made after seeing results.

## The data

Public files from the [Census Bureau](https://www.census.gov/programs-surveys/nsch/data/datasets.html); no application needed. `reports/data-overview.md` walks through them: what the raw rows look like, how selection and encoding work, how common each condition is, how conditions go together, and what the models see.

Two things to know up front. The flags are parent reports of a doctor's diagnosis ("a doctor told me, and my child currently has it"), so they mix having a condition with having had access to care. And each child appears once, so we can describe groups but not how a child moves between them. The files have no identifiers, and no IRB review was required.

## Where the results are

Results are kept out of this README so they live in one place. The [site](https://naalu.github.io/nsch-autism-subtypes/) tells the story and its [Evidence page](https://naalu.github.io/nsch-autism-subtypes/evidence/) gives every check with its numbers; `docs/claims.md` lists each claim beside the file it comes from; `docs/validation-checklist.md` records the decisions made after seeing results; figures are in `reports/figures/results/` and every number is in `reports/tables/`.

## Methods and sources

Latent class model fit by EM (Dempster, Laird and Rubin 1977); factor mixture model (Lubke and Muthén 2005); BIC (Nylund, Asparouhov and Muthén 2007); K by cluster stability (Ben-Hur, Elisseeff and Guyon 2002; Lange et al. 2004); groups against continuous scales (Bauer and Curran 2004; Lubke and Neale 2006; Markon and Krueger 2006); average linkage (Sokal and Michener 1958); adjusted Rand index (Hubert and Arabie 1985) and its interpretation bands (Steinley 2004); bootstrap cluster stability (Hennig 2007); subtyping validation checklist (Agelink van Rentergem, Deserno and Geurts 2021). Subtyping studies we compare against: Doshi-Velez, Ge and Kohane 2014; Lingren et al. 2016; Vargason et al. 2019; Montgomery et al. 2023; Litman et al. 2025.

Reference implementations: [StepMix](https://github.com/Labo-Lacourse/stepmix) (Morin et al. 2025), [SciPy](https://scipy.org), [scikit-learn](https://scikit-learn.org). Variable naming follows the [nsch](https://github.com/NAU-ASD3/nsch) and [nsch-py](https://github.com/NAU-ASD3/nsch-py) packages; the cross-year item audit used the [CAHMI crosswalk](https://www.childhealthdata.org/).

## Citing the data

National Survey of Children's Health, 2016 to 2025. U.S. Census Bureau for the Health Resources and Services Administration's Maternal and Child Health Bureau. Public-use files.

## License

MIT. See `LICENSE`.
