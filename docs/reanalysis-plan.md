# Reanalysis plan: two published class analyses, put through the calibration

Written December 23, 2026, and committed before any of the data below were selected, fitted or looked at. Changes after this commit are logged at the end with a date and a reason.

## Why

Our paper shows that replication passes without groups and that a calibrated fit comparison can tell latent classes from scales. This plan applies the same calibration to class analyses that others have published from the same public survey, so the paper reports what the method finds on results already in the literature. Because the paper criticizes choices made after seeing results, what is run, how success is judged and how the outcome is worded are fixed here first.

## The papers

1. **He et al. 2026**, *General Psychiatry*, doi:10.1002/gps3.70048. Read in full (open access, PubMed Central PMC13481711) on December 23, 2026. National Survey of Children's Health 2023; 30,556 children aged 6 to 17 with no missing mental or physical condition variable; latent class analysis (poLCA) of nine lifetime, parent-reported diagnoses (ADHD, autism, developmental delay or intellectual disability, Tourette syndrome, speech disorder, learning disability, behavioral problems, depression, anxiety); four classes chosen for fit and clinical interpretability (entropy 0.874), sized 75.8% (low mental health concerns), 8.0% (developmental delay or intellectual disability with mixed problems), 8.0% (ADHD with behavioral problems) and the remainder (emotional problems); validated by agreement with Ward hierarchical clustering on squared Euclidean distance; class membership then related to 15 physical conditions by logistic regression, with a separate dose-response analysis by number of diagnoses (0, 1, 2, 3, more than 3).
2. **Krishnan and Orsmond 2025**, *Journal of Autism and Developmental Disorders*, doi:10.1007/s10803-025-07104-3. Abstract only so far: latent classes of adverse childhood experiences in autistic youth, compared with a cumulative count, in this survey. Its sample, items, number of classes and checks will be added to this file, dated, after the full text is read and before its data are opened. If the full text cannot be obtained or the analysis cannot be reproduced from the public files, it is dropped and the paper says so.

Considered and left out: Garcia et al. 2023 (doi:10.1002/aur.2843), whose indicators are ordinal and whose sample is 894 children; our models take yes-or-no items.

## What is run, for each paper

1. **Reproduce.** Select the paper's sample from the public file and fit latent class models with one to eight classes using our code (20 random starts, unweighted). The analysis counts as reproduced if the sample size is within 1% of the published one and every class share at the published number of classes is within 2 percentage points of the published share. If it is not reproduced, that is reported and nothing further is run for that paper.
2. **Continuous alternatives.** Latent trait models with one, two and three scales, fitted to the same children, and BIC for every class and scale model.
3. **Calibration.** Simulate 100 surveys of the same size from the class model at the published number of classes as fitted, and 100 from the scale model with the lowest BIC. On every simulated survey and on the real children:
   - the paper's own validation check (for He et al.: the adjusted Rand index between the class model's sorting and Ward clustering cut at the same number of clusters);
   - split-half replication: the sample is split at random in two, a class model is fitted to each half, and the two sortings of the second half are compared by the adjusted Rand index, with the pass mark of 0.65 used throughout our paper;
   - on the first 50 surveys of each kind, the BIC of the class model minus the BIC of the scale model.
4. **Label against count.** For each outcome the paper reports, five-fold cross-validated log loss of three logistic models, adjusted for the covariates the paper adjusts for where the public file has them: the class label, the number of diagnoses, and both. The comparison reported is label against count.

## How the outcome is judged and worded

- A check "distinguishes classes from scales" if its value on the real children falls inside the range of the simulated class surveys and outside the range of the simulated scale surveys, or the reverse. If the two ranges overlap at the real value, the check "did not distinguish" them.
- The fit comparison "favors classes" or "favors scales" if the real gap falls inside one family's simulated range and outside the other's; otherwise it is "not decided".
- The label "adds to the count" if the model with both has lower cross-validated loss than the count alone by more than the fold-to-fold standard error.
- Whatever comes out is reported with the same prominence, including the case where the published classes hold up. The sentence in the paper is: "under calibration, the check [did / did not] distinguish classes from scales."

## Fixed choices

- Models are fitted without survey weights, as in our own analysis; class shares are reported weighted. The papers' own use of weights in fitting, where stated, is noted as a difference.
- Random seeds are fixed in each script. Simulated surveys are saved so later steps do not regenerate them.
- No analysis outside this list is added to the paper for these two datasets without a dated entry below.
- The authors are not contacted before submission; both groups are sent the preprint when it posts.

## Log of changes

### 2026-12-24: diagnosis of the He et al. reproduction (added after its result was seen)

What was seen first: step 30 kept 30,895 children against the published 30,556 (1.11% over; the rule allows 1%), and at four classes the assigned shares were 78.8, 8.1, 7.2 and 6.0% against the published 75.8, 8.0, 8.0 and 8.2% (two shares outside the 2 points allowed). Under the rule above this is "not reproduced".

Why a diagnosis is added: the four classes match the published ones in kind and both misses are small, so a difference in how the sample or the model was specified is a likely cause, and the paper's supplement (obtained on this date) has the numbers to test that. The tolerances are not changed.

What the diagnosis may do, and nothing else:

1. Compare our counts with the supplement: children with complete answers (Table S2), children with each diagnosis and with each diagnosis alone (Table S3), pairs of diagnoses (Table S4). Try other codings of the 24 items that the survey's codebook offers and the paper's wording allows.
2. Compare our log-likelihood, AIC and BIC at two to five classes with Table S1, and work out from the published AIC and BIC how many parameters the published models had.
3. Keep every random start at four classes (100 single starts) and check whether any solution it reaches has the published shares or the published fit.

What happens after: if the published materials document a specification that differs from ours, step 30 is rerun once with that specification and the same rule (sample within 1%, every share within 2 points). If the cause cannot be established from the published materials, the result stays "not reproduced" and is reported that way. Whatever the outcome, this entry and the first result are reported in the supplement.

No latent trait model, simulated survey or outcome model is run on these data during the diagnosis.

### 2026-12-24: result of the diagnosis (step 31)

- Counts. Our counts of each diagnosis run 0.9 to 1.3% above Supporting Table S3 (Tourette syndrome matches exactly at 130), in line with a sample that is 1.1% larger. The supplement gives 30,586 complete cases in Table S2 where the text gives 30,556. A search over one-variable changes to the 24 items found 24 different changes that land on one of those two numbers, so the search cannot say which definition the paper used.
- Fit. The published AIC and BIC imply 25, 41, 57 and 73 parameters at two to five classes. A plain latent class model of nine yes-or-no items has 19, 29, 39 and 49. The difference is 6 for every class after the first, which is what a class model with six covariate terms predicting membership would have. The published log-likelihood per child at four classes (-2.123) is also better than our plain model's (-2.176). The paper does not say that the class model included covariates or which ones.
- Starts. Of 100 single random starts at four classes, 83 reached the best solution found and 17 a worse one. Neither has shares within 2 points of the published ones (closest: 3.0 points).

Conclusion under the entry above: the published classes come from a model with covariates that the published materials do not specify, and the sample definition cannot be recovered from them. There is no documented specification to rerun, so He et al. 2026 stays "not reproduced". No further analysis is run on these data unless a later dated entry says so.

