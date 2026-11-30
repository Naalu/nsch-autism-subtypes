# Claims

Every claim the story page and the paper make, the number behind it, and where that number comes from. The site and the paper are written from this sheet; when a result changes, change it here first. Tables are under `reports/tables/`; site files under `site/static/data/`.

## The finding

These children are not four types like ours. They differ by degree, but unevenly: more children bunch together than a smooth bell curve predicts. Many overlapping types would look much the same, and these data cannot tell the two apart. The usual test for subtypes, replication, passes whether or not there are types, so it cannot settle this.

## Words

Used the same way everywhere, each defined once where it first appears.

| Word | Meaning |
|---|---|
| groups | what a sorting produces; a sorting always produces groups |
| four types like ours | our fitted four-group model treated as true, then simulated; children of a group share its diagnosis rates |
| many overlapping types | six or eight groups fitted the same way; borders overlap, many children sit between groups |
| scales, unevenly filled | no groups; children differ by degree along a few scales, and their spread along the scales is lopsided and bunched, not a bell |
| scales, smooth bell | the same, with the spread a smooth bell curve; what the simulated "no types" surveys use |
| clumping score | how much better the answers fit when the spread along the two drawn scales may have lumps than when it must be one smooth bell; a log-likelihood gain |
| fit score | the Bayesian information criterion (BIC); lower is better; a difference of 10 is usually read as very strong |

"Scales" in the pictures means two (developmental and language; mental health and behavior). The best-fitting model has four. The simulated no-type surveys use four scales.

## Data

| Claim | Number | Source |
|---|---|---|
| Autistic children aged 6 to 17, 2016 to 2024, with all 18 answers | 8,891 | `numbers.json` children |
| Held back for the last check | 1,505 children in the 2025 survey | `numbers.json` children_2025 |
| Group shares, weighted to US autistic children (round to 101%) | fewer reported diagnoses 34%, developmental and language 33%, mental health and behavior 18%, both 16% | `numbers.json` weighted_share_* |
| Models are fit without survey weights; weights enter shares and outcome rates | | `docs/implementation.md` |

## Step 1. One child, two labels

| Claim | Number | Source |
|---|---|---|
| Children with exactly ADHD and anxiety | 147 | `context.json` example.count |
| Main sorting's own probability for those answers | 53% mental health and behavior, 47% fewer diagnoses | `context.json` example.class_probabilities |
| Bootstrap: 200 resamples of the families, refit each time | 131 mental health and behavior, 69 fewer diagnoses | `extras.json` followed |
| Why 131/200 differs from 53%: 53% is one sorting's probability; the re-runs move the border itself | | |
| Children the sorting is less than 80% sure about | 37% | `numbers.json` share_best_fit_below_80 |
| Borders move in a world with four true types too | same answers kept their group 155 of 200 (no types 196, a second real run 143) | `null_checks_summary.json` labels |

## Step 2. Pictures cannot settle it

| Claim | Number | Source |
|---|---|---|
| Our drawing places each child by one random draw from where their answers could put them, under a bell-curve model, so every set comes out as one round cloud | | `scripts/build_site_data.py` (positions), `src/nsch_subtypes/latent_trait.py` |

## Step 3. Replication passes without types

| Claim | Number | Source |
|---|---|---|
| Pass mark, fixed before fitting | 0.65 adjusted Rand index (Steinley 2004, lower bound of "moderate") | `simulations.json` pass_mark |
| Real scores: 2016–21 vs 2022–24; vs 2025; ages 6–11; ages 12–17 | 0.71, 0.79, 0.71, 0.77 | `simulations.json` real |
| Surveys per world | 100 | `replication_calibration*_age-year.csv` |
| Pass all four: four types like ours | 96 of 100 | `replication_calibration_types4_age-year.csv` |
| Pass all four: scales, smooth bell | 79 of 100 | `replication_calibration_scales4_age-year.csv` |
| Pass all four: eight overlapping types | 46 of 100 | `replication_calibration_types8_age-year.csv` |
| Pass rate rises as no-type surveys get more realistic | 67 (two scales), 72 (four scales), 79 (four scales changing with age and era) | `replication_calibration.csv`, `_scales4.csv`, `_scales4_age-year.csv` |
| Each test alone, no types | 99, 82, 99, 98 of 100; the 2025 test is hardest | `simulations.json` |
| Raise the mark just past the real children's lowest score (0.709) | still pass: 69 four types, 47 no types, 19 eight types | `simulations.json` |
| Real children inside every world's range on every test, mostly in the lower half | beats 23, 70, 6, 16 of no-type; 27, 35, 1, 10 of four-type; 64, 76, 17, 10 of eight-type | `simulations.json` |
| Types fitted to everyone, not changing with age and era, made the real children look worse than every four-type survey on three tests; unfair to types | | `replication_calibration.csv` |

## Step 4. What tells them apart

| Claim | Number | Source |
|---|---|---|
| Clumping score, real children | 94 | `extras.json` lumpiness.real |
| Surveys per world for clumping (each takes longer to score) | 50 | `lumpiness_*_age-year.csv` |
| Four types like ours | 138 to 206: ruled out | `lumpiness_types_age-year.csv` |
| Six and eight overlapping types | 64 to 123 and 69 to 117: consistent | `lumpiness_types_age-year.csv` |
| Scales, smooth bell | 27 to 71; none of 50 reaches 94: ruled out | `lumpiness_scales_age-year.csv` |
| The bell range depends on how the surveys are built | 11–27 (two scales), 45–88 (four scales), 27–71 (four, by age and era) | `smooth_nulls.csv`, `extras.json`, `lumpiness_scales_age-year.csv` |
| Measured on four scales directly: bell-shaped surveys never reach the real value; surveys from a blurred copy of the real children's own lopsided spread sometimes do | real 228.6; bell 79.8–154.9 (0 of 100); blurred 145.7–281.6 (5 of 100) | `lumpiness_direct_scales4.csv` |
| Adding one group on top of the two drawn scales improves the fit score by 7; more groups do not | 105,290 → 105,283 | `factor_mixture.csv` |
| Four scales fit better than every number of groups from 1 to 12 | 104,877 vs 105,655 (eight groups, the best); gap 778 | `extras.json` scales_bic, `model_comparison.csv`; 9–12 groups from `03_fit_lca.py --k-min 9 --k-max 12` |
| Many groups can imitate scales, so fit cannot rule out many overlapping types | | Lubke and Neale 2006 |

Why fit and clumping agree: fit compares groups with scales that assume a bell; clumping asks whether the spread is a bell. Scales with a lopsided spread satisfy both.

## Step 5. What it means

| Claim | Number | Source |
|---|---|---|
| Prediction on 2025, scored by log loss against a model that knows only how many diagnoses a child has | group label: severity +0.9%, missed care −1.7%, emergency visits −2.6% | `outcome_heldout_2025.csv` |
| The two scale positions beat the group label on all three | +4.4%, +0.9%, −1.0% | `outcome_heldout_2025.csv` |
| Went without needed care in the past year, weighted, 95% intervals | both 24.8% (20.9–28.7), fewer diagnoses 7.5% (5.7–9.3) | `extras.json` outcomes.forgone_care |
| Litman and colleagues (2025, Nature Genetics): four classes from 239 features of 5,392 SPARK children; checked by refits on halves and replication in SSC; compared with shuffled data, not with scales; genetic differences between classes | | Litman et al. 2025 |
| Their four look like ours, and ours sit at the four corners of the two scales, where a sorting of children on two scales would put four groups | | `model.json` |

## What we do not claim

- That autism has no subtypes. Yes-or-no diagnoses reported by parents may be unable to show subtypes that exist.
- Which of "scales, unevenly filled" and "many overlapping types" is right.
- That the Litman subtypes are wrong. We did not reanalyze their data.
- That the bunching comes from the children. Who is evaluated, by whom, and how many diagnoses a visit produces depend on access and money.
