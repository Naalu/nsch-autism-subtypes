# Claims

Every claim the story page and the paper make, the number behind it, and where that number comes from. The site and the paper are written from this sheet; when a result changes, change it here first. Tables are under `reports/tables/`; site files under `site/static/data/`.

## The finding

One sentence, used word for word in the opening and at the top of step 4: these children are less bunched than four distinct types would be and more bunched than a single bell curve allows; many overlapping types fit that, and so might scales filled unevenly; this survey cannot tell those two apart.

What matched: eight overlapping types came closest (real children inside their range on clumping and on every replication test). Six overlapping types and scales with two bells fell just short on clumping. Four types like ours were too clumped, scales with a smooth bell too smooth, and the blurred copy of the real spread too clumped as built. Replication, the test subtype studies treat as their strongest, passes whether or not there are types, and on three of the four tests most simulated surveys replicate better than the real children do.

## Words

Used the same way everywhere, each defined once where it first appears.

| Word | Meaning |
|---|---|
| groups | what a sorting produces; a sorting always produces groups |
| four types like ours | our four-group model fitted separately within each age band and survey era (up to 16 profiles in all), treated as true and simulated; children of a type share its diagnosis rates |
| many overlapping types | six or eight groups fitted the same way; borders overlap, many children sit between groups |
| scales, blurred copy of the real spread | no groups; four scales, with a spread copied from the real children's own and blurred |
| scales, spread of two bells | no groups; four scales whose spread is a mix of two bell curves (87% and 13%), refit with every slope; the best fit score of every model |
| scales, smooth bell ("no types" in step 2) | the same with a bell-shaped spread, fitted within each age band and era; the simulated "no types" surveys |
| clumping score | how much better the answers fit when the spread along the two drawn scales may have lumps than when it must be one smooth bell; a log-likelihood gain |
| fit score | the Bayesian information criterion (BIC); lower is better; a difference of 10 is usually read as very strong |

"Scales" in the pictures means two (developmental and language; mental health and behavior). The best-fitting model has four. The simulated no-type surveys use four scales.

## Headline

| Claim | Number | Source |
|---|---|---|
| "So did 84 of 100 simulated surveys with no subtypes": the best-fitting no-type world (four scales, two bells), fitted once to all the children | 84 of 100 | `replication_calibration_mixture4.csv` |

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
| Bootstrap: 200 resamples of the families, refit each time | 131 mental health and behavior, 69 fewer diagnoses (a second run with other random draws: 143 kept) | `extras.json` followed; `null_checks_summary.json` |
| Why 131/200 differs from 53%: 53% is one sorting's probability; the re-runs move the border itself | | |
| Children the sorting is less than 80% sure about | 37% | `numbers.json` share_best_fit_below_80 |
| Borders move in a world with four true types too (in a note) | same answers kept their group 155 of 200 (no types 196, a second real run 143) | `null_checks_summary.json` labels |

## Map (step 1)

| Claim | Number | Source |
|---|---|---|
| Our drawing places each child by one random draw from where their answers could put them, under a bell-curve model, so every set comes out as one round cloud | | `scripts/build_site_data.py` (positions), `src/nsch_subtypes/latent_trait.py` |

## Step 2. Replication passes without types

| Claim | Number | Source |
|---|---|---|
| Subtype studies treat replication as their strongest evidence, though few run it | 9% of 156 studies used independent replication | Agelink van Rentergem et al. 2021 |
| Two tests are replication on different children (later years; 2025); the two age tests reuse children and are consistency checks | | `docs/validation-checklist.md` |
| Pass mark, fixed before fitting | 0.65 adjusted Rand index (Steinley 2004, lower bound of "moderate") | `simulations.json` pass_mark |
| Real scores: 2016–21 vs 2022–24; vs 2025; ages 6–11; ages 12–17 | 0.71, 0.79, 0.71, 0.77 | `simulations.json` real |
| Surveys per world | 100 | `replication_calibration*_age-year.csv` |
| Pass all four: four types like ours | 96 of 100 | `replication_calibration_types4_age-year.csv` |
| Pass all four: scales, smooth bell | 79 of 100 | `replication_calibration_scales4_age-year.csv` |
| Pass all four: eight overlapping types | 46 of 100 | `replication_calibration_types8_age-year.csv` |
| Pass rate rises as no-type surveys get more realistic | 67 (two scales), 72 (four scales), 79 (four scales changing with age and era) | `replication_calibration.csv`, `_scales4.csv`, `_scales4_age-year.csv` |
| Each test alone, no types | 99, 82, 99, 98 of 100; the 2025 test is hardest | `simulations.json` |
| A pass barely tells four types from none | 96 with four types against 67 to 79 with none (1.2 to 1.4 times); eight types pass less often (46) than none | `simulations.json` |
| No types with the blurred copy of the real spread pass all four nearly as often as four types; more of them survive the stricter mark | 94 of 100 (78 at the stricter mark, against 69 for four types) | `replication_calibration_blurred4.csv` |
| No types with a spread of two bells (best fit score) pass all four | 84 of 100 (64 at the stricter mark); real children beat 14, 57, 1, 4 of them | `replication_calibration_mixture4.csv` |
| The two lumpier no-type worlds are fitted once to all the children, not by age band and era | | step 15 `--mixture-scales`, `--blurred-scales` |
| Six overlapping types pass all four less often | 24 of 100 (8 at the stricter mark) | `replication_calibration_types6_age-year.csv` |
| Where the real children land: on three tests (held-out years, both age refits) at least 73 of 100 no-type surveys and of 100 four-type surveys replicate better | real beats 23, 6, 16 of no-type and 27, 1, 10 of four-type | `simulations.json` (`realBeats`) |
| At the stricter mark our own groups fail one test | held-out years 0.709 sits below the mark of 0.7095; ages 6-11 at 0.715 passes | `simulations.json` real |
| Raise the mark just past the real children's lowest score (0.709): helps only a little | still pass: 69 four types, 47 no types, 19 eight types | `simulations.json` |
| Where the real children sit on the 2025 test | upper part of the scales (beats 70) and eight-type (76) ranges, middle of the four-type range (35) | `simulations.json` |
| Four types fitted once to everyone pass every time; the real children score below every one of them on three tests | 100 of 100 | `replication_calibration.csv` |
| Real children inside every world's range on every test, mostly in the lower half | beats 23, 70, 6, 16 of no-type; 27, 35, 1, 10 of four-type; 64, 76, 17, 10 of eight-type | `simulations.json` |

## Step 3. What tells them apart

| Claim | Number | Source |
|---|---|---|
| Clumping score, real children | 94 | `extras.json` lumpiness.real |
| Surveys per world for clumping (each takes longer to score) | 50 | `lumpiness_*_age-year.csv` |
| Four types like ours | 138 to 206: ruled out | `lumpiness_types_age-year.csv` |
| Six and eight overlapping types | 64 to 123 and 69 to 117: consistent | `lumpiness_types_age-year.csv` |
| Scales, smooth bell | 27 to 71; none of 50 reaches 94: ruled out | `lumpiness_scales_age-year.csv` |
| The bell range depends on how the surveys are built | 11–27 (two scales), 45–88 (four scales), 27–71 (four, by age and era) | `smooth_nulls.csv`, `extras.json`, `lumpiness_scales_age-year.csv` |
| Scales with a spread copied (blurred) from the real children's four-scale spread, scored on two scales | 128 to 198; all 50 above 94: too clumped as built | `lumpiness_blurred4_2d.csv` |
| Scales with a spread of two bells, scored on two scales | 46 to 92 (median 62); none of 50 reaches 94: less clumped than the real children | `lumpiness_mixture2_2d.csv` |
| Spread maps (Evidence only): one typical survey per matched kind (closest to its kind's median) | smooth bell 47, four types 163, two bells 62 | `spread_matched.json` |
| One rule for every clumping row: surveys at or above the real 94 | four types 50 of 50, blurred copy 50, eight types 14, six types 3, two bells 0, smooth bell 0 | `simulations.json` |
| Verdict labels | four types "Too clumped"; blurred "Too clumped as built"; eight "Around the real children on both checks"; six "Mostly just below"; two bells "Just below"; smooth bell "Too smooth" | site |
| Measured on four scales directly: bell-shaped surveys never reach the real value; surveys from a blurred copy of the real children's own lopsided spread sometimes do | real 228.6; bell 79.8–154.9 (0 of 100); blurred 145.7–281.6 (5 of 100) | `lumpiness_direct_scales4.csv` |
| Adding one group on top of the two drawn scales improves the fit score by 7; more groups do not | 105,290 → 105,283 | `factor_mixture.csv` |
| Four scales with a spread of two bells fit best of all; three bells do not help | 104,857 (two bells) vs 104,877 (one) and 104,900 (three) | `mixture_spread.csv` |
| The smaller bell holds about one child in eight: almost none with ADHD, developmental delay, learning disability, speech disorder or intellectual disability; 45% with anxiety | 1,079 of 8,891 (12%); those five rates at most 0.1% | `mixture_bunch.json` |
| Four scales (one bell) fit better than every number of groups from 1 to 12 | 104,877 vs 105,655 (eight groups, the best; gap 778) and 106,427 (our four; gap 1,550) | `extras.json` scales_bic, `model_comparison.csv`; 9–12 groups from `03_fit_lca.py --k-min 9 --k-max 12` |
| Many groups can imitate scales, so fit cannot rule out many overlapping types | | Lubke and Neale 2006 |

Fit favors scales, but it only ranks the models it is given, and many groups can imitate scales; so fit confirms four types like ours are a poor description and cannot choose among the rest. The clumping comparison is sensitive to how it is measured: the blurred-spread world sits above the real children on two scales and mostly below them on four. Four types like ours are too clumped and a smooth bell too smooth on every version we ran.

## Step 4. What it means

| Claim | Number | Source |
|---|---|---|
| Prediction on 2025, scored by log loss against a model that knows only how many diagnoses a child has | group label: severity +0.9%, missed care −1.7%, emergency visits −2.6% | `outcome_heldout_2025.csv` |
| The two scale positions beat the group label on all three | +4.4%, +0.8%, −1.0% | `outcome_heldout_2025.csv` |
| Went without needed care in the past year, weighted, 95% intervals | both 24.8% (20.9–28.7), about one in four; fewer diagnoses 7.5% (5.7–9.3), about one in thirteen | `extras.json` outcomes.forgone_care |
| The same rise by count of diagnoses | 4.8% (0–1), 9.3% (2–3), 11.3% (4–5), 20.9% (6+) | `extras.json` outcomes.forgone_care.by_count |
| Litman and colleagues (2025, Nature Genetics): four classes from 239 features of 5,392 SPARK children; checked by refits on halves and replication in SSC; compared with shuffled data, not with scales; genetic differences between classes | | Litman et al. 2025 |
| Their four look like ours, and ours sit at the four corners of the two scales, where a sorting of children on two scales would put four groups | | `model.json` |

## What we do not claim

- That autism has no subtypes. Yes-or-no diagnoses reported by parents may be unable to show subtypes that exist.
- Which of "many overlapping types" and "scales with an uneven spread" is right, or how uneven the spread would be.
- What the two-bell model's smaller bell is. It may be children, or how diagnoses are given.
- That the Litman subtypes are wrong. We did not reanalyze their data.
- That the bunching comes from the children. Who is evaluated, by whom, and how many diagnoses a visit produces depend on access and money.
