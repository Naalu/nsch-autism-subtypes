# Subtypes or scales? Co-occurring diagnoses in autistic children

[![CI](https://github.com/Naalu/nsch-autism-subtypes/actions/workflows/ci.yml/badge.svg)](https://github.com/Naalu/nsch-autism-subtypes/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A common test for autism subtypes also passes when there are no subtypes, so passing it does not prove they exist. In this survey, the other diagnoses of autistic children are better described by a few scales, on which children differ by degree, than by the usual kind of group. These scales describe co-occurring diagnoses. They do not describe autism itself or how a child is doing.

Site: <https://naalu.github.io/nsch-autism-subtypes/>

## The problem

Studies keep reporting three or four "subtypes" of autism based on which other conditions a child has (ADHD, anxiety, epilepsy and so on). Finding the same groups twice is the evidence those studies treat as their strongest. But a clustering method always returns the number of groups it is asked for, and if children vary smoothly it may cut that variation in the same places every time. If so, replication passes with or without subtypes, and passing it shows little.

We test that on a national survey: the National Survey of Children's Health, 2016 to 2025, with 8,891 autistic children aged 6 to 17 in the 2016 to 2024 fitting sample, 1,505 more in 2025, and 18 parent-reported co-occurring diagnoses. We sort the children into groups with a latent class model, fit by our own NumPy implementation (the StepMix library reproduces it at ARI 0.99), and put the groups through four replication tests whose pass mark was fixed in advance. Then we run the same tests, and three other checks, on surveys simulated from fitted models with groups and without, where every child sits on a few continuous scales.

The short answer: our four groups replicated, and about half of the simulated surveys with no groups passed too (41 to 68 of 100, against 96 for surveys built from our groups). Letting each survey choose its own number of groups, and measuring how tightly children bunch, did not settle it either. A fit score (BIC), checked the same way, did separate groups from scales, and it favored scales. That argues against the usual kind of group, a latent class; groups whose members also differ by degree were not tested.

![Every child on two scales, colored by most likely group, with the two cuts that best reproduce the groups](reports/figures/results/figure1_map.png)

Course project for CS 472/572 (Unsupervised Learning) at Northern Arizona University, fall 2026. Chris Reger and Haley Berger.

## New here? Read in this order

1. `docs/background.md`: the question, the survey, and every method in plain language, with a glossary. No statistics background assumed.
2. `reports/data-overview.md`: what the data looks like, raw and processed, with figures.
3. The numbered scripts in `scripts/`, in order. Each begins with a summary of what it does and why.
4. `docs/validation-checklist.md`: what every check found, the decisions made after seeing results, and how the design compares with published subtyping studies.
5. `paper/`: the journal manuscript, built with `make paper`, and `paper/class/`, the six-page conference version for the course.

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
  latent_trait.py             the continuous alternative: a binary factor model with 1 to 4 dimensions, from scratch
  factor_mixture.py           groups and axes in one model: a mixture of bell curves on the latent trait axes, from scratch
  site_data.py                shapes results into the website's data files, without identifiers
  reference.py, backends.py   StepMix, SciPy and scikit-learn versions, and the switch between theirs and ours
  validate.py                 agreement, replication, stability, and the count-vs-class test
  describe.py                 survey-weighted national shares with confidence intervals
  synthetic.py, plots.py      made-up data for tests; shared figure styling
scripts/
  01_select.py ... 16_outcomes.py   one pipeline step each (table below)
  sweep_k.sh                  runs steps 4 to 17 at several K
  make_results_figures.py     draws reports/figures/results/ and writes reports/tables/
  make_data_overview.py, compare_backends.py       the data overview and the backend comparison
reports/
  figures/results/, tables/   the results figures and the tables every reported number comes from
  data-overview.md            the data in raw and processed form, with figures
  implementation-comparison.md   our code against the library versions
paper/                        the paper (LaTeX, one file per section; make paper) and its outline
docs/                         background, implementation, validation checklist, outputs, team notes
tests/                        unit tests on synthetic data; an end-to-end smoke test and a real-data regression test (make smoke)
```

## Run it

Needs Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Naalu/nsch-autism-subtypes
cd nsch-autism-subtypes
uv sync --group dev
make test                      # unit tests on synthetic data (under a minute)
make smoke                     # every step once at tiny settings (about 5 minutes)
make fit                       # step 3: latent class models K = 1 to 8 (about 5 minutes)
make sweep                     # steps 4 to 17 at K = 4 to 8, then the figures (5 to 7 hours)
make paper                     # build paper/main.pdf (needs LaTeX)
make download                  # optional: rebuild the analysis table from the Census files (about 60 MB)
```

Without uv, `requirements.txt` pins the same versions as `uv.lock`: `python -m venv .venv`, activate it, `pip install -r requirements.txt -e .`, then run the pipeline targets with `make fit PY=python` and so on. Regenerate it after changing dependencies with `uv export --format requirements-txt --no-hashes --no-dev --no-emit-project -o requirements.txt`.

`data/processed/analysis.parquet` is committed, so nothing needs the download. `make` uses our from-scratch NumPy code by default; add `BACKEND=reference` to run the StepMix / SciPy / scikit-learn versions instead, which write to `results_reference/` so they never overwrite the main run. Every script takes `--help`. Outputs go to `results/` and `results_k{K}/`; `docs/outputs.md` lists them.

The survey can also be read through the [nsch](https://github.com/NAU-ASD3/nsch-py) package: `uv sync --extra nsch`, then `scripts/01_select.py --loader nsch`. That path is experimental until nsch publishes a release.

## The pipeline

| Step | Script | What it does | Pass line |
|---|---|---|---|
| 1 Select | `01_select.py` | Children aged 6 to 17 whose parent says they currently have autism, every year 2016 to 2025 | |
| 2 Encode | `02_encode.py` | One 0/1 flag per condition; items dropped if they changed wording, left the survey, or are under 1% prevalence | |
| 3 Group | `03_fit_lca.py` | Latent class model for K = 1 to 8, 20 random starts each; BIC, entropy and a column-shuffled baseline. Does not choose K | |
| 4 Cross-check | `04_crosscheck.py` | A second method (k-means; the proposal's hierarchical method; six others) cut at the same K, compared with the adjusted Rand index | ARI ≥ 0.65 |
| 5 Replicate | `05_replicate.py` | Fit on 2016 to 2021, refit on 2022 to 2024, both label the 2022 to 2024 children | ARI ≥ 0.65 |
| 6 Resample | `06_bootstrap.py` | 200 bootstrap refits; how much of each class comes back | mean Jaccard ≥ 0.75 |
| 7 Describe | `07_describe.py` | Weighted national share of each class with 95% CI; severity, age and sex by class; count-vs-class test | |
| 8 Forward | `08_forward_2025.py` | Frozen 2016 to 2024 model against a fresh fit on 2025 | ARI ≥ 0.65 |
| 9 Age bands | `09_age_bands.py` | Refit within ages 6 to 11 and 12 to 17; compare with the pooled classes | ARI ≥ 0.65 |
| 10 Parallel | `10_parallel_ever.py` | Refit on flags built from the "ever told" items | ARI ≥ 0.65 |
| 11 Robustness | `11_robustness.py` | Survey-weighted fit, dropped-children comparison, seed sensitivity | |
| 12 Dimensions | `12_dimensions.py` | Latent trait models with 1 to 4 dimensions against the classes; pairwise fit; simulations from each model | |
| 13 Choose | `13_heldout_selection.py` | Held-out likelihood for every model on later years; K = the largest K whose classes all come back under resampling | |
| 14 Calibrate | `14_shape_and_stability.py` | The stability and latent-shape checks on simulated data with no classes and with real classes, as a yardstick | |
| 15 Calibrate | `15_replication_calibration.py` | The replication checks (steps 4, 5, 8, 9) on simulated data with no classes and with real classes | |
| 16 Outcomes | `16_outcomes.py` | Step 7's test on three held-out outcomes (severity, forgone care, ER visits), scored on 2025 too; whether the class links changed in the pandemic years; the classes refit without 2020 and 2021 | Weighted rates by class |
| 17 Mixture | `17_factor_mixture.py` | Factor mixture models: 1 to 4 groups placed on the two axes, with shared or separate spreads; held-out years; the same models on simulated data with no groups and with nothing but groups | |

`make sweep` (or `scripts/sweep_k.sh 4 5`) runs steps 4 to 12, 15 and 16 at each K into `results_k{K}/`, then steps 13, 14 and 17 and `scripts/make_results_figures.py`. Step 17 alone is `make mixture`. `make site-data` writes the website's data files from the results.

Steps 1 to 3 are a complete project on their own. Steps 4, 5, 8, 9 and 10 are independent checks of the classes from step 3; step 6 is the stability check that also decides K; 11 and 12 ask whether the modeling choices and the class description itself hold up; 13 asks how much structure carries over to new children; 14 and 15 measure what the checks score when the answer is known; 16 asks what the classes predict. Step 7 turns the result into national numbers. Survey weights are used only to describe the classes (steps 7 and 8, and the weighted-fit check in 11), never to fit the main model.

The pass lines and the planned null result (the count test) were set in the project proposal on October 13, 2026, before any model was fit. The rule for K was set after BIC failed to settle; `docs/validation-checklist.md` explains both.

## The data

Public files from the [Census Bureau](https://www.census.gov/programs-surveys/nsch/data/datasets.html); no application needed. `reports/data-overview.md` walks through them: what the raw rows look like, how selection and encoding work, how common each condition is, how conditions go together, and what the models see.

Two things to know up front. The flags are parent reports of a doctor's diagnosis ("a doctor told me, and my child currently has it"), so they mix having a condition with having had access to care. And each child appears once, so we can describe groups but not how a child moves between them. The files have no identifiers, and no IRB review was required.

## What we found

Details in `docs/validation-checklist.md` and the paper; figures in `reports/figures/results/`; every number in `reports/tables/`.

- **Four groups.** BIC kept falling through K = 8, so it could not choose a number of groups. K was chosen after the fact as the largest K at which every group is bootstrap-stable, which is 4. The groups are named for the diagnoses common in each. Weighted shares of US autistic children aged 6 to 17: fewer reported diagnoses 34%, developmental and language 33%, mental health and behavior 18%, both 16%. Fewer reported diagnoses does not mean fewer needs.
- **They replicated.** Agreement was ARI 0.71 across survey years, 0.79 in the 2025 file and 0.71 and 0.77 within age bands, all above the pass mark of 0.65. The second method did not agree (k-means, ARI 0.54), but it agreed about as poorly on surveys simulated from our own groups.
- **So did surveys with no groups.** Of 100 simulated surveys built from our four groups, 96 passed all four tests. Of 100 built with no groups, 41 to 68 passed, depending on the model. With the same groups 10% closer together 65 passed, and 20% closer, 12. A pass rules out heavy overlap but cannot tell slightly overlapping groups from none.
- **Choosing the number of groups did not settle it.** When each simulated survey chose its own number, up to 38 of 100 surveys with no groups still ended as the real children did.
- **Bunching could not decide.** The real children bunch less than our fitted groups and more than one smooth bell, and a tuned model from each family matches them.
- **The fit score separated groups from scales.** Four scales beat our four groups by 1,550 BIC points and eight groups by 778. In simulation, every survey built from groups fell on one side of the real children and every survey built from scales on the other (for eight groups the real children sit just short of the scale surveys, so the scale models are not a perfect fit either). The best model adds one small subgroup on the scales.
- **A label predicted no better than a count.** Missed care rose from 7.5% to 24.8% across the groups, and from 4.8% to 20.9% with a plain count of diagnoses. On the 2025 children, the group label never beat the count.
- **Limits.** Every answer is a parent's report about a child aged 6 to 17, so there is no self-report and there are no adults, and the answers reflect access to evaluation as well as the child. No autistic people or families took part in designing the study or analyzing the data; an autistic adult read the site and paper before they were finished and commented on language and framing.

## Methods and sources

Latent class model fit by EM (Dempster, Laird and Rubin 1977); factor mixture model (Lubke and Muthén 2005); BIC (Nylund, Asparouhov and Muthén 2007); K by cluster stability (Ben-Hur, Elisseeff and Guyon 2002; Lange et al. 2004); classes against continuous factors (Bauer and Curran 2004; Lubke and Neale 2006; Markon and Krueger 2006); average linkage (Sokal and Michener 1958); adjusted Rand index (Hubert and Arabie 1985) and its interpretation bands (Steinley 2004); bootstrap cluster stability (Hennig 2007); subtyping validation checklist (Agelink van Rentergem, Deserno and Geurts 2021). Clinic-based subtyping studies we compare against: Doshi-Velez, Ge and Kohane 2014; Lingren et al. 2016; Vargason et al. 2019; Montgomery et al. 2023; Litman et al. 2025.

Reference implementations: [StepMix](https://github.com/Labo-Lacourse/stepmix) (Morin et al. 2025), [SciPy](https://scipy.org), [scikit-learn](https://scikit-learn.org). Variable naming follows the [nsch](https://github.com/NAU-ASD3/nsch) and [nsch-py](https://github.com/NAU-ASD3/nsch-py) packages; the cross-year item audit used the [CAHMI crosswalk](https://www.childhealthdata.org/).

## Citing the data

National Survey of Children's Health, 2016 to 2025. U.S. Census Bureau for the Health Resources and Services Administration's Maternal and Child Health Bureau. Public-use files.

## License

MIT. See `LICENSE`.
