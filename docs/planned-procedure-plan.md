# Plan: calibrate the planned procedure, and compare the models on equal terms

Written December 24, 2026, before any run below. Every earlier result of the paper was known, so the readings are fixed in advance but are not blind. Later changes go at the end with a date and a reason.

## Why

The planned criterion (BIC) chose eight groups, and eight groups failed both tests across survey years (ARI 0.47 and 0.48). The paper never asked how often that happens when eight classes exist, because every simulated survey was sorted into four groups. It also gave linked diagnoses to the class models and not to the scale models, and its generating models are fitted separately in four cells of 1,885 to 2,690 children, which can turn sampling noise into differences between ages and years.

## 1. Are the classes and scales the same across ages and years?

The four cells are age 6 to 11 or 12 to 17 by 2016 to 2021 or 2022 to 2024. Models: ordinary classes with four, six and eight groups; four linked groups (block B); three and four scales with a normal spread.

- *Shared*: one model for all children.
- *Shared items*: item parameters shared; group sizes, or the mean and spread of each scale, free in each cell.
- *Partly shared*: each cell's parameters are pulled toward the model of all children. For classes, each class of the all-children model adds `a` pseudo-children to every cell, with that model's rates and block patterns, and group sizes get `a` pseudo-children per group in the all-children proportions. For scales, a penalty of `lam`/2 times the squared distance of every slope and intercept from the all-children fit. `a` in 10, 30, 100, 300, 1000; `lam` in 0.3, 1, 3, 10, 30.
- *Separate*: one model per cell, started from the all-children model so that labels stay aligned.

Each is scored by log-likelihood in five-fold cross-validation (folds within cells, the same for every model), which also picks `a` and `lam`.

## 2. The planned procedure

Surveys come from the partly shared models at the chosen `a` or `lam`: 200 each from eight groups and three scales, 50 each from four groups, six groups, linked groups and the smooth bell. Year tests at eight groups on all of them, with 10 starts; the real children go through the same code. On the first 50 of each: K from 1 to 12 by BIC (10 starts), then the four tests at that K and at the generating K. Linked surveys are tested with linked groups at four.

Reading: for each generating model, the share of surveys in which both year scores at eight groups are at or below the real ones. The ratio of that share under three scales to that under eight groups, with a 95% interval (log ratio, 0.5 added to each count). If the interval excludes 1, the failure counts against that eight-class model, and the paper says so and does not extend it to types in general. If it includes 1, the paper says that the failure does not separate them.

## 3. Are the linked groups a stable fit?

Real children, four linked groups: 100 random starts, all run to convergence. Agreement (ARI) of the best solution with every other solution within 10 BIC units, or with the best ten distinct ones if there are fewer. Mean bootstrap Jaccard of each group over 50 resamples, each refitted from 20 starts of which the best five run to convergence, and which groups return in the four tests. The same for 30 surveys from linked groups and 30 from three scales (partly shared), with 20 starts and 20 resamples each if 100 take too long, in which case the real children are also run with those settings.

Reading: if surveys from linked groups are as unstable as the real children (their range covers the real value), the low replication says nothing either way and leaves the abstract. If they are stable and the real children are not, it counts against the linked model.

## 4. Scales with linked diagnoses

Three and four scales with the same 28 link terms among the same eight diagnoses. BIC, held-out log-likelihood on 2022 to 2024 and on 2025, and the cross-validation of part 1.

Reading: if linked scales lead linked groups by more than two standard errors on both held-out sets, the paper no longer calls the question evenly open.

## 5. Three ways to fit the generating models

The four tests at four groups on 100 surveys from each of four, six, eight and linked groups, three scales and the smooth bell, with generating models that are shared, partly shared and separate (separate: the paper's runs). Ratio of pass counts, class model over scale model, with intervals, by design. The groups 10% closer were tuned to match bunching, so their ratios are given apart.

Reading: if the lower end of the interval for four groups as fitted over every scale model is above 3 under any design, the title and main claim are narrowed.

## 6. Children without autism

Children aged 6 to 17 with current ADHD or developmental delay and all 18 flags, 2016 to 2024: those with current autism against those never told they have autism. Matched one to one without replacement, exactly on age in years, sex, survey era and number of the 18 conditions (seed 0). Four ordinary groups are fitted to each side. The model of the autistic children labels the other children and is compared with their own fit by ARI, at the paper's mark of 0.65, and the reverse. The yardstick is the same comparison between two random halves of the matched autistic children. Also reported: K by BIC on each side.

Reading: at 0.65 or above in both directions, the paper says that the same groups appear in children without autism. Below it in both, that they differ. Otherwise mixed.

## 7. Also

Age by group. The simulated-survey check of Table S5 on the surveys used. Tables and text follow.

The work ends when these parts are reported, whatever they show.
