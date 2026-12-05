# Claims

Every claim the story page and the paper make, the number behind it, and where that number comes from. The site and the paper are written from this sheet; when a result changes, change it here first. Tables are under `reports/tables/`; site files under `site/static/data/`.

## The finding

The paragraph below was checked sentence by sentence against the tables by ten outside-style readers in three rounds, revised after a fourth (site cold read 12) and a fifth (paper cold read 2), and rewritten after the second round of cluster runs (December 2): K chosen inside every simulated survey, the two bells moved apart, and the fit score calibrated by simulation. Chris chose the verdict wording that favors scales (December 2). After cold reads 13 (site) and 3 (paper), every reader of both asked that the claim be scoped to latent classes with diagnoses independent within each class, that the two-bell model's small bell be named as a possible subgroup, and that eight groups be added to the fit calibration; all three are done. Both abstracts and the verdict on the story page are written from it and must not say more than it does. Change it here first, and only together with the number that moved.

> Among 8,891 autistic children in a US national survey, parent-reported co-occurring diagnoses fit continuous scales better than latent classes, groups whose diagnoses are independent within each group; a model with a small subgroup on the scales fits about as well, by a margin inside the refitting noise. Finding the same groups again in new years and age bands, the usual test of subtypes, does not settle the question: surveys simulated with no groups pass it 41 to 68 times in 100. Even when the number of groups is chosen inside each simulated survey by the rule we used, 0 to 38 of 100 surveys without groups end as the real children did, with four stable groups that replicate, against 65 to 96 of 100 with four groups. How tightly the children bunch together cannot decide either: four groups pulled about 10% closer and two bells moved about 40% further apart both match the real children on two and on four scales. The fit score does decide in simulation: no survey from four or eight groups favors four scales as strongly as the real children do (by 1,550 BIC points over four groups and 778 over eight), while surveys from scale models do. Groups with scales inside them were not tested.

Short forms, each a cut of the paragraph and nothing more:

| Where | Text |
|---|---|
| Story headline | Studies sort autistic children into subtypes and find the same ones again in new data. Does that show the subtypes exist? (The question is stated first at the course instructor's request; the answer, "Not by itself", opens the summary under it, followed by "The same question applies to any clustering.") |
| Under the headline (plain summary) | Not by itself. A common test for autism subtypes also passes when there are no subtypes, so passing it does not prove they exist. The same question applies to any clustering. In this survey, the other diagnoses of autistic children are better described by a few scales, on which children differ by degree, than by the usual kind of group. These scales describe co-occurring diagnoses. They do not describe autism itself or how a child is doing. |
| Problem statement (paper introductions, README) | Finding the same groups twice is the evidence subtype studies treat as their strongest. A clustering method always returns the number of groups it is asked for, and if children vary smoothly it may cut that variation in the same places every time. If so, replication passes with or without subtypes, and passing it shows little. |
| Why it matters | A subtype label could affect which services a child is offered, what insurance covers and where research money goes, and a label that ranks children by how much has been diagnosed can bring back functioning labels under a new name. Stated as possibilities; no source is cited. |
| Cautions beside the group names | Fewer reported diagnoses does not mean fewer needs. ADHD is not a behavior problem or an add-on to autism; the survey records it as one yes or no. The data record diagnoses, not who a child is or what they are good at. |
| Who and what is missing | No self-report and no adults; sleep, gut and feeding problems are not among the 18 items; 77% boys, with girls a larger share of the mental health and behavior group; "severe" is the parent's rating. |
| Lede, after the headline | So did 41 to 68 of every 100 surveys we simulated with no groups, depending on the no-group model. (The 0 to 38 figure, for surveys that also chose their own number of groups, is in step 2 of the story and in both abstracts.) The lede also says the 2025 news study was not tested. |
| One-sentence verdict (opening and step 5) | The children's diagnoses fit scales better than the usual kind of groups. Replication and bunching cannot tell the two apart; the fit score, checked in simulation, can, and it favors scales. Groups whose members also differ by degree were fitted once (a two-group version on two scales) but not put through the simulated checks; say "not simulated" or "not tested in simulation". The two-bell model is formally such a model with two overlapping groups on four scales and is counted with the scale models; say so wherever it is named. |
| Paper lay summary | Studies sort autistic children into subtypes and check them by finding the same groups again in new data. We sorted 8,891 children in a US survey by the other diagnoses their parents reported and found that simulated surveys with no groups in them often pass that check too. A standard measure of fit, checked the same way, does tell the two apart. It favored a few continuous scales, on which children differ by degree in how many diagnoses of each kind they have, over separate groups. These scales describe co-occurring diagnoses, not autism itself or how a child is doing. |

What each sentence rests on:

| Sentence | Evidence | Chosen after seeing the data? |
|---|---|---|
| Less bunched than the fitted four-group model | two scales: real 94 below all 50 surveys (138 to 206); four scales: real 228.6 below all 50 (234 to 422); replication: 73, 65, 99 and 90 of 100 surveys agree more closely than the real children | no |
| More bunched than smooth models almost ever produce | surveys at or above the real score: smooth bell 0 of 50 and 1 of 50; three scales 0 of 50; two bells 1 of 50 and 0 of 50 (two scales, then four) | the four-scale measure and the two-bell model were added after the first results |
| Four groups about 10% closer match on two scales | separation 0.9: 67 to 121, 55 of 100 at or above the real score | yes: 0.9 was picked because it matches, so this match is by construction |
| So tuned, they match on four scales | 121 to 278, 12 of 50 at or above 228.6 | no: not used to pick 0.9 |
| ... and replicate much as the real children do | 65 of 100 pass; 36, 20, 90 and 67 of 100 agree more closely than the real children | no: not used to pick 0.9 |
| Six groups, eight groups and the blurred copy each match on one measure | eight: two scales 14 of 50 at or above (matches), four scales 48 of 50 (too bunched); six: 3 of 50 (too smooth), 19 of 50 (matches); blurred copy: 50 of 50 (too bunched), 22 of 50 (matches) | the match rule was set after the first results |
| Smooth models pass about as often as the tuned groups | 65 of 100 against 68 (three scales), 63 (two bells), 52 (smooth bell) | no |
| Two bells about 40% further apart also match on both bunching measures | gap 1.4: two scales 75 to 132, 41 of 50 at or above (matches); four scales 148 to 327, 7 of 50 (matches); 54 of 100 pass replication. Gap 1.3, the best two-scale match (median 93 against 94), is too smooth on four scales by one survey (4 of 50) | yes: the gap sweep and the choice of 1.4 came after the first round, and 1.4 was chosen on both measures, more tuning than the groups got |
| The tuned groups fit the children worse than our fitted groups | BIC 106,951 against 106,427 (524 worse; 2,074 worse than four scales); any setting other than the fitted one must fit worse | no; `tuned_fit.csv` (step 25) |
| The fit score, checked in simulation, separates groups from scales and favors scales | four groups minus four scales, in BIC: surveys from four groups as fitted −784 to −534, from the tuned groups −464 to −273 (all 50 favor groups); from one bell +1,477 to +1,821, from two bells +1,377 to +1,829; real children +1,550 (43 and 39 of 50 scale surveys at or above it, none of the group surveys) | step 26 was added after the paper's first review |
| Eight groups sit between: real +778, against −227 to +19 (groups) and +80 to +294 (tuned groups), +833 to +1,096 (scale surveys, all above the real gap) | | `fit_calibration_*.csv` |
| Choosing K inside every simulated survey | stability rule chose K = 4 in 100 of 100 surveys from four groups (as fitted and 10% closer); 58 (two bells), 49 (smooth bell), 27 (three scales), 0 (blurred copy, mostly 6); chose 4 and passed all four tests: 96, 65, 38, 28, 20, 0 | step 15 --select-k was added after the paper's first review; `replication_calibration_*_selectk.csv` |
| The fit score prefers scales | four scales 104,877 against 105,655 for eight groups (gap 778) and 106,427 for our four (gap 1,550); a gap above 10 is very strong evidence (Kass and Raftery 1995); the tuned groups were never fitted to the children | no |
| The evidence favors scales with an uneven spread | the calibrated fit score places the real children among scale surveys; two bells moved apart match both bunching measures and replicate; the blurred copy matches on four scales; bunching measures departure from one bell, which a lopsided or lumpy spread also produces (Bauer and Curran 2003); a group model and a scale model with a lumpy spread can imitate each other (Lindsay 1983; Lubke and Neale 2006) | |

## Words

One word for each idea, used the same way on the site and in the paper, each defined once where it first appears.

| Word | Meaning |
|---|---|
| groups | what a sorting produces; a sorting always produces groups. Also the classes of a simulated survey built from a group model |
| types, subtypes | the question: whether the diagnoses fall into real, separate types. Say "whether their diagnoses fall into types", never "whether children come in types". Used only for that question and for other studies' claims, never as a name for our groups |
| what is sorted | the other diagnoses a parent reports for an autistic child (18 yes-or-no answers). Never "types of autism" |
| scales | continuous quantities a child has more or less of; no groups. Pictures show two (developmental and language; mental health and behavior); the best-fitting scale model has four. "Dimension" and "dimensional" appear in the papers only where they tie to that literature |
| bunched, bunching score | how unevenly children are spread along the scales. The score is how much better the answers fit when the spread may have lumps than when it must be one smooth bell (a log-likelihood gain), measured on two scales (real 94; 93.58 before rounding, the value every count uses) and on four (real 228.6) |
| matches | at least one survey in ten of a kind scores at or above the real children and at least one in ten below them (`matched_kinds.verdict`, `evidence.ts` `verdictOf`). Otherwise too bunched (nearly all above) or too smooth (nearly all below). Set after the first results; tables give the counts it is applied to |
| simulated survey | simulated answers for 8,891 children, each row keeping a real child's age band and survey year, drawn from a model fitted to the real children within that age band and era |
| four groups as fitted | our four-group model fitted within each age band and era, treated as true |
| four groups pulled closer | the same, with every group's diagnosis rates moved toward the overall rates, keeping a share s of their fitted distance (s = 0.9 is "about 10% closer"); group sizes and each diagnosis's overall rate unchanged |
| six groups, eight groups | six- and eight-group models fitted the same way |
| smooth bell; three scales | no groups: four scales (or three) with a bell-shaped spread |
| two bells | no groups in the answers given the scales: four scales whose spread is a mix of two bell curves. A mixture of two normals is itself a two-part model; we count it with the scale models because children differ by position on the scales, and say so |
| blurred copy | no groups: four scales with the real children's own estimated spread, blurred |
| smooth scales | smooth bell, three scales and two bells together. Two bells has a small second bell (about one child in eight) and is shown beside the two smooth bells, never alone, as "no groups" |
| replication tests | groups from 2016 to 2021 against groups from 2022 to 2024; the frozen model against a fresh fit on 2025; refits for ages 6 to 11 and 12 to 17. A survey passes when all four reach the pass mark |
| pass mark; stricter mark | 0.65 adjusted Rand index, fixed before fitting; 0.7095, just above the real children's lowest score, chosen afterward and shown only as a description |
| fit score | the Bayesian information criterion (BIC); lower is better |

Every simulated kind in the story and the paper's main table is fitted within age band and era. Versions fitted once to all children are a sensitivity check (below).

## Headline

| Claim | Number | Source |
|---|---|---|
| The two-bell row of the range "41 to 68 of 100" (four scales, two bells, fitted within age band and era) | 63 of 100 | `replication_calibration_mixture4_age-year.csv` |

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
| Borders move in a simulated survey with four true groups too (in a note) | same answers kept their group 155 of 200 (no groups 196, a second real run 143) | `null_checks_summary.json` labels |

## Map (step 1)

| Claim | Number | Source |
|---|---|---|
| Our drawing places each child by one random draw from where their answers could put them, under a bell-curve model, so every set comes out as one round cloud | | `scripts/build_site_data.py` (positions), `src/nsch_subtypes/latent_trait.py` |

## Step 2. Replication passes without groups

| Claim | Number | Source |
|---|---|---|
| Subtype studies treat replication as their strongest evidence, though few run it | 9% of 156 studies used independent replication | Agelink van Rentergem et al. 2021 |
| Two tests are replication on different children (later years; 2025); the two age tests reuse children and are consistency checks | | `docs/validation-checklist.md` |
| Pass mark, fixed before fitting | 0.65 adjusted Rand index (Steinley 2004, lower bound of "moderate") | `simulations.json` pass_mark |
| Real scores: 2016–21 vs 2022–24; vs 2025; ages 6–11; ages 12–17 | 0.709, 0.792, 0.715, 0.774: largely the same groups (1 would be identical) | `checks_by_k.csv` |
| Surveys per kind | 100; a count near the middle is uncertain by about 10 either way (95% interval) | `replication_calibration_*_age-year*.csv` |

Surveys of 100 that pass all four tests, every kind fitted within age band and era:

| Kind | Pass at 0.65 | At the stricter mark | Each test alone (years, 2025, 6–11, 12–17) | Surveys agreeing more closely than the real children | Source (`replication_calibration_...`) |
|---|---|---|---|---|---|
| Four groups as fitted | 96 | 69 | 96, 100, 100, 100 | 73, 65, 99, 90 | `types4_age-year.csv` |
| Four groups at 0.95 of their separation | 80 | 42 | 83, 97, 100, 100 | 51, 44, 95, 81 | `types4_age-year_sep0.95.csv` |
| at 0.925 | 76 | 29 | 78, 96, 100, 99 | 41, 32, 90, 74 | `..._sep0.925.csv` |
| at 0.9 (the tuned groups) | 65 | 26 | 74, 90, 98, 99 | 36, 20, 90, 67 | `..._sep0.9.csv` |
| at 0.85 | 39 | 4 | 57, 70, 95, 99 | 17, 12, 71, 64 | `..._sep0.85.csv` |
| at 0.8 | 12 | 0 | 37, 54, 87, 97 | 14, 2, 53, 48 | `..._sep0.8.csv` |
| at 0.7 | 2 | 0 | 11, 17, 63, 82 | 4, 0, 27, 20 | `..._sep0.7.csv` |
| at 0.6 | 0 | 0 | 2, 1, 20, 43 | 0, 0, 5, 12 | `..._sep0.6.csv` |
| Eight groups | 46 | 19 | 68, 77, 93, 100 | 36, 24, 83, 90 | `types8_age-year.csv` |
| Six groups | 24 | 8 | 34, 72, 98, 100 | 17, 25, 92, 72 | `types6_age-year.csv` |
| No groups: three scales | 68 | 28 | 84, 89, 90, 99 | 67, 33, 76, 66 | `scales3_age-year.csv` |
| No groups: two bells | 63 | 29 | 86, 85, 98, 91 | 66, 36, 90, 63 | `mixture4_age-year.csv` |
| No groups: smooth bell | 52 | 24 | 78, 75, 96, 92 | 57, 29, 86, 64 | `scales4_age-year.csv` |
| No groups: blurred copy | 41 | 6 | 61, 74, 99, 75 | 19, 25, 98, 41 | `blurred4_age-year.csv` |

| Claim | Number | Source |
|---|---|---|
| A pass does not need groups | 52 to 68 of 100 smooth no-group surveys pass | table above |
| The pass rate follows how far apart the groups are; having groups is not enough | 0, 2, 12, 39, 65, 76, 80, 96 as separation goes from 0.6 to 1 | table above |
| Groups as bunched as the real children pass about as often as smooth scales | 65 (separation 0.9) against 52, 63 and 68 | table above |
| What a pass does rule out | groups that overlap heavily (12 or fewer pass at separation 0.8 and below); six groups pass 24 times | table above |
| The real children replicate less well than our own model says they should | 73, 65, 99 and 90 of 100 four-group surveys agree more closely | table above |
| At the stricter mark our own groups fail one test | held-out years 0.709 sits below the mark of 0.7095; ages 6–11 at 0.715 passes | `checks_by_k.csv` |
| A misfit every kind shares: on the ages 6–11 refit most simulated surveys of every kind agree more closely than the real children | 72 to 99 of 100 across the kinds named in the story and papers (76 to 99 before the two bells moved apart were added); in the sweep, groups pulled 30% or more toward each other fall to 27 and 5, so say "most kinds" where the sweep is in view; no model here captures how the age bands differ | table above |
| Sensitivity: the same kinds fitted once to all children pass more often | four groups 100, blurred copy 94, two bells 83, four scales 72 (against 96, 41, 63, 52 by age band and era) | `replication_calibration.csv`, `_blurred4.csv`, `_mixture4.csv`, `_scales4.csv` |
| Why the by-cell smooth-bell count changed from an earlier 79 | the four-scale fit for ages 12–17 in 2022 on had diverged; intercepts are now bounded and that cell converges | `src/nsch_subtypes/latent_trait.py` MAX_INTERCEPT |

## Step 3. Bunching cannot decide

Bunching, every kind fitted within age band and era. "At or above" counts simulated surveys scoring at least the real children's score; a kind matches when at least one survey in ten falls on each side (see Words).

| Kind | Two scales (real 94): range | At or above the real score | Four scales (real 228.6): range | At or above 228.6 | Source (`lumpiness_...`) |
|---|---|---|---|---|---|
| Four groups as fitted | 138 to 206 | 50 of 50 | 234 to 422 | 50 of 50 | `types_age-year.csv`, `types_age-year_measure4.csv` |
| at 0.95 of their separation | 87 to 159 | 99 of 100 | not run | | `types_age-year_sep0.95.csv` |
| at 0.925 | 75 to 140 | 91 of 100 | not run | | `..._sep0.925.csv` |
| at 0.9 (the tuned groups) | 67 to 121 | 55 of 100 | 121 to 278 | 12 of 50 | `..._sep0.9.csv`, `..._sep0.9_measure4.csv` |
| at 0.85 | 50 to 98 | 1 of 100 | not run | | `..._sep0.85.csv` |
| at 0.8, 0.7, 0.6 | 32 to 75; 14 to 42; 6 to 21 | 0 of 100 each | not run | | `..._sep0.8.csv`, `0.7`, `0.6` |
| Eight groups | 69 to 117 | 14 of 50 | 219 to 387 | 48 of 50 | `types_age-year.csv`, `..._measure4.csv` |
| Six groups | 64 to 123 | 3 of 50 | 161 to 343 | 19 of 50 | same |
| No groups: smooth bell | 38 to 84 | 0 of 50 | 98 to 312 | 1 of 50 | `scales_age-year.csv`, `scales_age-year_measure4.csv` |
| No groups: three scales | 20 to 47 | 0 of 50 | not run | | `scales_age-year.csv` |
| No groups: two bells | 52 to 95 | 1 of 50 | 106 to 199 | 0 of 50 | `mixture2_2d_age-year.csv`, `..._measure4.csv` |
| No groups: blurred copy | 114 to 180 | 50 of 50 | 171 to 422 | 22 of 50 | `blurred4_2d_age-year.csv`, `..._measure4.csv` |

| Claim | Number | Source |
|---|---|---|
| Bunching score, real children | 94 on two scales; 228.6 on four | `latent_density.csv`; `lumpiness_direct_scales4.csv` |
| The separation of 0.9 was chosen because its two-scale bunching matches; its four-scale bunching and its replication were not used to choose it | | table above |
| Among group models, only the tuned groups match on both measures and replicate like the real children (two bells moved 40% apart also match; second round) | see "What each sentence rests on" | |
| Eight groups match on two scales and are too bunched on four; six groups match on four and are too smooth on two | 14 and 48 of 50; 3 and 19 of 50 | table above |
| The story's picture: one row per kind, every survey's bunching on two and on four scales, the verdict and the replication count | | `site/src/lib/components/BunchingStrips.svelte` |
| The paper's and Evidence's second picture: pass rate against two-scale bunching, with the four groups traced from 0.6 to 1 | crosses the real children's 94 near 0.9, level with the smooth no-group kinds | `reports/figures/results/separation.png` |
| Sensitivity: fitted once to all children, measured on four scales | bell 80 to 155 (0 of 100 at or above 228.6); blurred copy 146 to 282 (5 of 100) | `lumpiness_direct_scales4.csv` |
| Sensitivity: fitted once, two scales | two bells 46 to 92 (0 of 50); blurred copy 128 to 198 (50 of 50) | `lumpiness_mixture2_2d.csv`, `lumpiness_blurred4_2d.csv` |
| Adding one group on top of the two drawn scales improves the fit score by 7; more groups do not | 105,290 → 105,283 | `factor_mixture.csv` |
| Four scales with a spread of two bells fit best of all; three bells do not help | 104,857 (two bells) vs 104,877 (one) and 104,900 (three) | `mixture_spread.csv` |
| The smaller bell holds about one child in eight: almost none with ADHD, developmental delay, learning disability, speech disorder or intellectual disability; 45% with anxiety | 1,079 of 8,891 (12%); those five rates at most 0.1% | `mixture_bunch.json` |
| Four scales (one bell) fit better than every number of groups from 1 to 12 | 104,877 vs 105,655 (eight groups, the best; gap 778) and 106,427 (our four; gap 1,550) | `extras.json` scales_bic, `model_comparison.csv` |
| Fit ranks only the models it is given, and many groups can imitate scales; the second round calibrates the gap by simulation (below) | | Lubke and Neale 2006 |

In the first round, fit favored scales while bunching was matched only by groups pulled closer. The second round (below) matched bunching with a tuned scale model too, and showed in simulation that the BIC gap separates groups from scales, so the verdict now rests on the calibrated fit. They ask different things: BIC compares whole models; the bunching score asks only how far the spread departs from one bell. Neither was run on a model with groups and scales inside each group. The four-scale fits end on a boundary (one scale is ADHD alone), which may affect the four-scale bunching score. The four scales are ADHD alone (slope 11.4 after rotation; the unrotated slope sits at its limit of 10), anxiety and depression, developmental and learning diagnoses (delay, intellectual disability, speech, learning, part of behavior problems), and medical and sensory conditions (`loadings_4scales.csv`).

## Second round (December 2): choose K, tune the scales, calibrate the fit

All counts from `nsch_subtypes.matched_kinds` (`select_k`, `fit_calibration`, `BELL_SWEEP`); tables in `reports/tables/`.

| Kind | Stability rule chose | Chose 4 and passed all four tests (of 100) | Rerun: pass all four | First run: pass all four |
|---|---|---|---|---|
| Four groups as fitted | 4 (100) | 96 | 96 | 96 |
| Four groups 10% closer | 4 (100) | 65 | 65 | 65 |
| No groups: two bells | 4 (58), 5 (39), 6 (3) | 38 | 62 | 63 |
| No groups: smooth bell | 4 (49), 5 (43), 6 (8) | 28 | 58 | 52 |
| No groups: three scales | 4 (27), 5 (61), 6 (9), 7 (2), 8 (1) | 20 | 68 | 68 |
| No groups: blurred copy | 5 (14), 6 (84), 7 (1), 8 (1) | 0 | 37 | 41 |

The rerun used the same seeds. Surveys from the group models are identical to the first run's; surveys from the scale models differ, because the scale models were refitted in each cell on different hardware and reached slightly different estimates. The pass counts differ by up to 6, inside their Monte Carlo intervals. Both papers report the first run's pass counts and say so in the note to the table of surveys that chose their own number of groups.

| Two bells, gap | Pass all four (of 100) | Two scales: range, at or above 94 (of 50), verdict | Four scales: range, at or above 228.6 (of 50), verdict |
|---|---|---|---|
| 1 (fitted) | 63 | 52 to 95, 1, too smooth | 106 to 199, 0, too smooth |
| 1.1 | 59 | 56 to 107, 3, too smooth | 118 to 255, 1, too smooth |
| 1.2 | 59 | 62 to 111, 6, matches | 124 to 256, 1, too smooth |
| 1.3 | 56 | 68 to 121, 22, matches | 133 to 365, 4, too smooth |
| 1.4 | 54 | 75 to 132, 41, matches | 148 to 327, 7, matches |
| 1.5 | 39 | 80 to 137, 48, too bunched | 160 to 327, 9, matches |
| 2 | 14 | 131 to 220, 50, too bunched | 252 to 352, 50, too bunched |

| Surveys from | Four groups minus four scales (BIC) | Eight groups minus four scales |
|---|---|---|
| Four groups as fitted | −784 to −534 (median −656) | −227 to +19 |
| Four groups 10% closer | −464 to −273 (−365) | +80 to +294 |
| Eight groups as fitted | +617 to +984 (+819) | −190 to +133 |
| Four scales, one bell | +1,477 to +1,821 (+1,629) | +890 to +1,096 |
| Four scales, two bells | +1,377 to +1,829 (+1,648) | +833 to +1,094 |
| Real children | +1,550 | +778 |

Eight groups as a generating model was run after cold read 13 (`scripts/26_fit_calibration.py --generator eight`, 50 surveys in the cloud copy, two pieces merged). Four scales also reach a higher log-likelihood than eight groups on the real children (by 84) with 67 fewer parameters, so their lead is not only the penalty for size; three scales, not a boundary solution, beat eight groups by 560 (Table 2 of the paper, `make_paper_tables.py`).

Match-rule sensitivity (no new runs): at one survey in 20 on each side, six groups also match on both measures and four groups 7.5% closer (0.925) on two scales; at one in five, nothing changes.

## Steps 4 and 5. The fit score, and what it means

| Claim | Number | Source |
|---|---|---|
| Prediction on 2025, scored by log loss against a model that knows only how many diagnoses a child has | group label: severity +0.9%, missed care −1.7%, emergency visits −2.6% | `outcome_heldout_2025.csv` |
| The two scale positions beat the group label on all three | +4.4%, +0.8%, −0.9% | `outcome_heldout_2025.csv` |
| 95% intervals (200 refits resampling both samples; group and scales held fixed) | group label: severity −1.0 to +3.0; missed care −3.9 to +0.1; emergency visits −3.7 to −1.4. Count and group: +2.7 to +5.3; −0.7 to +2.1; −0.3 to +1.1. All 18 flags: +2.9 to +6.7; −0.2 to +3.2; +0.1 to +2.9 | `outcome_heldout_2025_intervals.csv` |
| What the intervals allow us to say | the group label alone predicts no better than the count, and emergency visits worse; group probabilities do better than the hard label for severity (+3.1%, 1.2 to 4.8) but not for the other two; adding the group to the count helps severity; on missed care and emergency visits no model's gain over the count is clearly above zero except all 18 flags (emergency visits, barely) | `outcome_heldout_2025_intervals.csv` |
| Missed care rises with the count inside three of the four groups (not the fewer-diagnoses group, whose top band has 131 children) | mental health and behavior 11.2%, 15.0%, 21.3% (2–3, 4–5, 6+); developmental and language 5.4%, 9.1%, 11.4%; both kinds 18.4%, 26.1% (4–5, 6+); fewer diagnoses 4.8%, 10.0%, 6.7% (0–1, 2–3, 4–5) | `forgone_care_by_group_count.csv` |
| Who the children are (weighted) | White non-Hispanic 50%, Hispanic 26%, Black non-Hispanic 14%, Asian 3%, other or more than one race 7%; public insurance only 40%, private only 43%, both 13%, none 4%; below the poverty line 22%, 400% or more 25% | `sample_by_group.csv` |
| The groups differ by race and insurance, a sign that access shapes which diagnoses children receive | mental health and behavior: 68% White, 50% private only; developmental and language: 22% Black (14% of all children), 47% public only | `sample_by_group.csv` |
| Went without needed care in the past year, weighted, 95% intervals | both 24.8% (20.9–28.7); fewer diagnoses 7.5% (5.7–9.3). The story prints the rounded percentages | `extras.json` outcomes.forgone_care |
| The same rise by count of diagnoses | 4.8% (0–1), 9.3% (2–3), 11.3% (4–5), 20.9% (6+) | `extras.json` outcomes.forgone_care.by_count |
| Litman and colleagues (2025, Nature Genetics): four classes from 239 features of 5,392 SPARK children; checked by refits on halves and replication in SSC; compared with shuffled data, not with scales; genetic differences between classes | | Litman et al. 2025 |
| Their four look like ours, and ours sit at the four corners of the two scales, where a sorting of children on two scales would put four groups | | `model.json` |
| For a family or a clinician: a group describes a child's reported diagnoses; with groups that overlap this much it is a description and cannot classify the child | 37% of children are sorted with less than 80% confidence | `numbers.json` share_best_fit_below_80 |

## What we do not claim

- That autism has no subtypes, or that it has them. Yes-or-no diagnoses reported by parents may be unable to show subtypes that exist, and what we sorted is co-occurring diagnoses; autism itself was not sorted.
- That the overlapping groups are four. Six and eight groups each match on one bunching measure, and in the first round the number of groups was fixed at four inside every simulated survey.
- That either tuned setting was predicted. The separation of 0.9 was chosen to match one bunching measure, and the bell gap of 1.4 to match both; replication and the fit score are the tests.
- That uneven scales are ruled out. One such model was tried, bunching also rises with a lopsided single hump, and group models and lumpy scale models can imitate each other.
- That groups are ruled out. The group models simulated have diagnoses independent within each group (the latent class model); groups with scales inside them (a factor mixture) were not simulated, and the real data leave 28 of 153 condition pairs misfit by four groups.
- That the scales are four, or that two bells is the right spread. Several scale models match; only the fit score separates the families.
- That any model here fits. Every kind replicates better than the real children on the ages 6–11 refit.
- What the two-bell model's smaller bell is. It may be children, or how diagnoses are given.
- That the Litman subtypes are wrong. We did not reanalyze their data.
- That the bunching comes from the children. Who is evaluated, by whom, and how many diagnoses a visit produces depend on access and money.
