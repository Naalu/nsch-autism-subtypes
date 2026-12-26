# Plan: groups whose diagnoses are linked, and the choice of K for every generating model

Written December 24, 2026, before any of the models or runs below was fitted. Later changes go at the end with a date and a reason.

## Why

Every critical reading of the paper raised the same gap. The latent class models assume that diagnoses are independent inside a group. Overlapping survey items (developmental delay, speech, learning, intellectual disability) would break that even if the groups were real, and a scale model absorbs such links. So "scales fit better" may only mean "independence fails". The paper also has no choice-of-K result for surveys simulated from six groups, eight groups, or the two bells moved 40% further apart.

## Models

A latent class model with linked items: inside group k, the items of a block have probability proportional to exp(sum_j a_kj x_j + sum_{i<j} b_ij x_i x_j). The link terms b are shared by all groups, so they add few parameters. Items outside the block stay independent.

- Links A: the four overlapping developmental items (6 link terms).
- Links B: those four plus anxiety, depression, ADHD and behavior problems, the four commonest mental health and behavior items (28 link terms).

Nothing else will be tried. The blocks come from the wording of the items and their frequency, not from the residuals of a fit.

## Fits to the real children (8,891; 2016 to 2024)

K = 1 to 10 for Links A and Links B, 20 random starts, BIC with every link term counted. Held-out log-likelihood on 2025 (fit on 2016 to 2024) and on 2022 to 2024 (fit on 2016 to 2021) for the K with the lowest BIC of each. Compared with the stored fits of ordinary groups and of three and four scales.

## Simulated surveys

Generating models, each fitted within the four cells of age band and era as before:

1. Links B with four groups
2. Links B with the number of groups that has the lowest BIC on all children (if it is not four)

100 surveys each: the four replication tests with ordinary four-group models, and the stability rule for K, with the settings of step 15. If the lower-BIC block is A, A replaces B in both.

The stability rule is also run for surveys from six groups, eight groups and the two bells at 1.4 (100 each).

BIC gaps (four and eight ordinary groups minus four scales) on 20 surveys from the linked model with the lowest BIC, fitted once to all children, as in step 26.

## What will be reported

All of it, whichever way it comes out. If linked groups reach a lower BIC than every scale model, the paper will say that fit does not favor scales over groups once diagnoses may be linked inside a group.

## Log

### 2026-12-24, after the fits to the real children, before any simulation

- Result: Links B with four groups has the lowest BIC of the twenty linked models (105,131). Four scales have 104,877 and ordinary groups at best 105,655. So one generating model, Links B with four groups, covers items 1 and 2 of the simulation list.
- Added: the four replication tests on the real children with the linked four-group model itself, because the model BIC picks here also has four groups and a reader will ask whether it replicates.
- Added: the linked four-group model fitted to the 20 simulated surveys from the smooth bell, the two bells and three scales, and to the 20 from linked groups. The gap that matters is now linked groups against scales, and it needs the same calibration as the others.

### 2026-12-24, after the held-out scores and the replication of the linked groups on the real children

- Result: on children the models had not seen, the linked four groups are level with three scales and ahead of eight ordinary groups; four scales are ahead of them on 2022 to 2024 (52, SE 16) and level on 2025 (5, SE 8). Their own replication scores are 0.16 to 0.29.
- Added: the same four tests, with linked four-group models, on 20 surveys simulated from the linked four groups. Low scores mean something only if groups like these would score higher when they are the truth.
- Changed for computing time, before any of these runs finished: 50 surveys, not 100, for the choice of K under eight groups, six groups and the two bells at 1.4. The linked groups keep 100.
- Changed: for surveys from the smooth bell, the two bells and three scales, the scale fits stored by step 26 are reused where the ordinary four-group BIC shows that the survey is the same one.

### 2026-12-24, after 14 of the 20 linked surveys, before the runs below

- Result so far: linked groups replicate when they are the truth (0.38 to 0.90 across the tests) and the real children's scores (0.16 to 0.29) lie below every one of those surveys on every test.
- Added: the same linked replication tests on 20 surveys each from three scales, the smooth bell and the two bells. If those give scores like the real children's, the test tells scales from linked groups; if they give scores like the linked surveys', the real children's low scores fit neither.

### 2026-12-24, after 7 of the 20 surveys from three scales

- Result so far: linked groups also replicate in surveys from three scales (0.32 to 0.90). So the real children's 0.16 to 0.29 fits neither model, and the low scores cannot be read as evidence against linked groups.
- Likely reason: these surveys come from models fitted once to all children, so nothing in them changes with age or year. The paper's own replication calibration fits every generating model within four cells of age band and era for that reason.
- Changed: the pooled runs stop here. The test is repeated on 20 surveys each from linked groups and from three scales fitted within the four cells, the design of the main calibration; the smooth bell follows if time allows. The pooled results are kept and reported.

### 2026-12-24, after an independent check of the draft

- Added: the held-out scores of the best model with four linked diagnoses (seven groups), which the plan promised and the first run had left out. It scores below the model with eight linked diagnoses on both sets (8, SE 10, on 2025; 20, SE 13, on 2022 to 2024).
- Reported: against three scales, surveys from linked groups reach both of the real gaps of the ordinary groups (6 and 1 of 20), so the statement that they miss the eight-group gap holds only against four scales.
