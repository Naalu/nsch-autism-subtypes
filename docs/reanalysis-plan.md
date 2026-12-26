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

### 2026-12-24: details for Krishnan and Orsmond 2025, fixed before its data are opened

The paper (J Autism Dev Disord, doi:10.1007/s10803-025-07104-3) was read in full on this date. The adversity items of the 2021 and 2022 files have not been opened in this project; our own study used those two files only for diagnoses, severity and care outcomes of autistic children aged 6 to 17. He et al. 2026 is out (entries above), so this is the one paper that goes through steps 1 to 4.

What the paper did, as it reports it:

- Sample. National Survey of Children's Health 2021 and 2022 combined (104,995 families). Youth aged 12 to 17 whose parent answered yes to both autism questions (ever told, and currently has it), leaving out 5 with every adversity item blank: 1,332 youth.
- Items. Twelve yes-or-no items: the eleven adversity items (hard to cover basics on the family's income, coded yes for "somewhat often" or "very often"; parent divorced or separated; parent died; parent served time in jail; saw violence between adults at home; victim or witness of neighborhood violence; lived with someone mentally ill or suicidal; lived with someone with an alcohol or drug problem; treated unfairly because of race or ethnicity; because of sexual orientation or gender identity; because of a health condition or disability) and bullying in the past 12 months, coded yes for "1-2 times per month" or more often.
- Model. Latent class models with 2 to 10 classes in Mplus 8.11; three classes chosen as the lowest BIC. No survey weights and no covariates in the class model are mentioned, and the published AIC and BIC imply 25 and 38 parameters at two and three classes, which is what a plain class model of twelve items has. Youth with some items blank stay in.
- Published classes: Low (737; 55.3%), Bullying and Discrimination (377; 28.3%), Household Disruption and Community Violence (218; 16.4%). Published fit at three classes: AIC 12,310.8, BIC 12,508.2, entropy 0.688.
- Outcomes. Current anxiety or depression (62.8% of the sample) and fair or poor general health, each in a logistic regression on the count of adversities (0 to 12) and, separately, on class membership, adjusted for age, sex, race, family income below 200% of the poverty level, intellectual disability, ADHD and parent-rated autism severity. The paper reports 22.8% of variance explained with the count and 21.1% with the classes for mental health, 13.8% and 13.3% for physical health, and concludes that the two "predicted similar amounts of variance".
- The paper's own check on the classes: fit indices only (BIC, a likelihood ratio test, entropy). It reports no replication and no second clustering method.

Noticed before opening the data: the paper reports that 36.5% of youth were treated unfairly because of sexual orientation or gender identity, which is high beside 6.4% and 6.5% for the two neighboring items. Items are coded as the paper describes whatever this turns out to be; if our prevalences differ from the paper's, that is reported, not adjusted.

Step 1, reproduction. Same rule as above: reproduced if the sample is within 1% of 1,332 (13 youth) and each of the three class shares, by assigned class, is within 2 points of the published share. Class models with 1 to 10 classes, 20 starts, unweighted, blanks left in (a youth is scored on the items answered). Reported beside the rule and not part of it: item prevalences, the adversity count's mean (published 2.24), and AIC and BIC against the paper's Table 2. If the rule fails, the result is "not reproduced" and nothing below is run; a diagnosis would need its own dated entry.

Steps 2 to 4, only if step 1 passes:

- Both kinds of model are compared on the youth with all twelve items answered, so each sees the same children. Latent trait models with one to three scales; BIC table beside 1 to 10 classes.
- 100 surveys simulated from the three classes as fitted and 100 from the best scale model, each with as many youth as the complete-case sample. On each: the paper's check (which number of classes, 1 to 10, has the lowest BIC, and whether it is 3), split-half replication at three classes (pass mark 0.65), and on the first 50 of each the BIC gap between three classes and the best scale model.
- Class label against count: five-fold cross-validated log loss for the two published outcomes, with the count, the class label, and both, each added to the paper's covariates. The label "adds to the count" only if both together beat the count alone by more than the fold-to-fold standard error.

Wording stays as fixed above.

### 2026-12-24: Krishnan and Orsmond 2025 cannot be reproduced from the Census public files as they stand

Found from variable names and codebooks alone, before any row of adversity data was read: the Census Bureau's public topical files for 2021 and 2022 carry ten adversity items (ACE1, ACE3 to ACE11) and the bullying item, eleven in all. The item on unfair treatment because of sexual orientation or gender identity, which the paper counts as one of its twelve, is not in either file or in the 2022 public variable list. The paper cites the combined 2021-2022 dataset of the Data Resource Center for Child and Adolescent Health, which may carry it.

Under the rule set on 2026-12-24 (commit before data), a paper that cannot be reproduced from the public files is dropped. Step 1 for this paper is on hold until the twelfth item is obtained from the dataset the paper used, or the paper is dropped. An eleven-item model is not run in its place.

### 2026-12-24: Lew and Xian 2019 added, details fixed before its data are opened

Why it is added, after the results above were seen: He et al. 2026 did not reproduce and Krishnan and Orsmond 2025 is on hold for an item the public files lack, which would leave no reanalysis. Lew and Xian 2019 (Child Psychiatry Hum Dev 50:668-680, doi:10.1007/s10578-019-00871-y) uses only public items, a plain class model and the same survey. It was chosen for those reasons from a skim of three candidate papers, before any of its results were computed here. It was read in full on this date. The adversity items of the 2016 file have not been opened in this project.

What the paper did, as it reports it:

- Sample. 2016 survey, children aged 6 to 17 (35,718). The class model was fitted only to children with at least one adversity; children with none were set aside as a "class 0" (18,086). The four classes together hold 17,170 children.
- Items. Nine yes-or-no adversity items: hard to get by on the family's income (yes for "somewhat often" or "very often"), parent divorced, parent died, parent in jail, domestic violence, neighborhood violence, lived with someone mentally ill, lived with someone with a substance problem, treated unfairly because of race or ethnicity.
- Model. Latent class models with one to seven classes in the R package poLCA, unweighted; no covariates in the class model are mentioned. Four classes were chosen from "BIC, elbow plots, and theoretical hypotheses", although BIC kept falling through seven classes (133,574.9; 127,101.2; 125,806.0; 124,547.6; 124,222.7; 123,891.7; 123,582.3).
- Published classes: income hardship only (2,797; 16.3% of 17,170), divorce only (7,235; 42.1%), mental illness or substance use (4,546; 26.5%), high adversity overall (2,592; 15.1%).
- Outcomes. Ever told the child has anxiety or depression (any), and both; survey-weighted logistic regressions on class with class 0 as the reference, adjusted for the child's sex, age, race, health rating, unmet health care need and insurance, birth order, family type, income relative to poverty, household size, and the parent's nativity, employment and mental health.
- The paper's own check on the classes: the BIC table and an elbow plot. No replication, no second method.

Step 1, reproduction. Same rule: reproduced if the children in the class model are within 1% of 17,170 (172 children) and each of the four class shares, by assigned class, is within 2 points of the published share. Children with at least one adversity reported and all nine items answered (poLCA drops incomplete rows by default); class models with 1 to 7 classes, 20 starts, unweighted. Reported beside the rule and not part of it: our BIC at each number of classes against the published table. If the rule fails, the result is "not reproduced" and nothing below is run without a new dated entry.

Steps 2 to 4, only if step 1 passes:

- The paper fitted its model to children with at least one adversity without allowing for that cut. Both kinds of model are fitted the same way here, to the same children, and simulated surveys are drawn from a fitted model with all-"no" children redrawn, so every simulated survey has the same cut. This is a limit of the comparison and is stated wherever the result is.
- Latent trait models with one to three scales; BIC table beside 1 to 7 classes.
- 100 surveys from the four classes as fitted and 100 from the best scale model. On each: BIC at 1 to 7 classes (the paper's check: is BIC still falling at seven, and how the drops from three to four and four to five compare with the published ones), split-half replication at four classes (pass mark 0.65), and on the first 50 of each the BIC gap between four classes and the best scale model.
- Class label against count: five-fold cross-validated log loss for the two published outcomes among children with at least one adversity, with the count (1 to 9), the class label, and both, each added to the paper's covariates as far as the public file carries them (any that it does not are listed).

Wording stays as fixed above. The "two papers" of this plan are now this one and, if its twelfth item is obtained, Krishnan and Orsmond 2025.

### 2026-12-24: Lew and Xian 2019, first result and a correction to the sample definition

First result (step 32 as specified above): 35,718 children aged 6 to 17 and 18,086 with all nine items answered "no" both match the paper exactly. The class-model sample did not: 14,954 children with all nine answered and at least one yes, against 17,170 (12.9% under). Shares at four classes were 43.7, 21.1, 19.4 and 15.9% against 42.1, 26.5, 16.3 and 15.1%. Under the rule this is "not reproduced".

The miss is in the entry above, not in the paper: "all nine items answered" was our assumption about poLCA's default, and the paper's own counts contradict it. 35,718 less the 18,086 with no adversity leaves 17,632, and the four classes hold 17,170, so the paper kept children with some items blank and left out 462. This follows from the published numbers alone.

Correction, applied once: the class-model sample is every child aged 6 to 17 except those with all nine items answered "no" and those with all nine blank; blanks stay in the model (a child is scored on the items answered, as poLCA does when incomplete rows are kept). The rule and its tolerances are unchanged and are applied to this sample. If it fails again the result is "not reproduced" and nothing further is run. Both results are reported.

### 2026-12-24: an earlier copy of the 2021 file, for Krishnan and Orsmond's twelfth item

The item on unfair treatment because of sexual orientation or gender identity (ACE12) was in the public files until 2025 and was then removed from the questionnaires, documentation and data; an Information Collection Request of 2025-04-02 (reginfo.gov 202503-0607-004) gives Executive Order 14168 as the reason. A copy of the earlier files was posted by James Bailey on 2025-02-13 at https://osf.io/289h7/, taken from the Internet Archive and his own earlier downloads. On this date `nsch_2021e_topical.dta` (25,626,794 bytes) and `nsch_2020_topical.dta` (20,107,048 bytes) were downloaded from that page; the 2022 file has not been obtained yet.

Before the reproduction: check that ACE12 is in the earlier 2021 file with yes and no answers, and that the file otherwise agrees with the current Census file for the same year (same children, same answers on the other eleven items). The reproduction of step 1 waits for the earlier 2022 file and then runs as specified above, on the earlier files for both years. The checksums of the files used are recorded with the result.

### 2026-12-24: the earlier files, checked

- 2021 (OSF copy, sha256 1641a4fb...0fe53a): the same 50,892 children as the current Census file; 463 columns against 462, the extra one being ACE12; no child differs on the other eleven items, the autism questions or age. ACE12 for ages 6 to 17: 584 yes, 28,297 no. The 2020 copy from the same page has 510 yes and 28,838 no, the counts the Data Resource Center published for 2020, which supports the copies being the files as released.
- 2022 (OSF copy, sha256 4404a3ae...0d69f511): this is already the re-release of 2025-01-31. It has no ACE12 and differs from the current Census file only in six values of K4Q01. An earlier 2022 file is still needed; step 33 stops until one is found.
- Seen while checking 2021, before any model was fitted: among the 619 autistic youth aged 12 to 17 in that year, 6.1% have a yes on ACE12 and 40.4% on ACE11 (unfair treatment because of a health condition or disability). The paper's text gives 36.5% and 6.5% the other way round, which suggests the two labels are exchanged in the paper's text. To be confirmed with both years.

### 2026-12-24: Lew and Xian 2019, steps 2 to 4 as run (steps 34 to 36)

Choices made while carrying out the entry above, none of them after seeing a result they affect:

- Class models are fitted on the distinct answer patterns with their counts (`fit_lca_patterns`), which is the same model as before and reproduces step 32's BIC to the decimal. The scale model was extended to take blanks, scoring a child on the items answered, so both kinds of model use all 17,170 children. Unit tests cover both.
- Step 34 gives each class model 100 random starts, since the paper's table showed a better seven-class solution than 20 starts had found; with 100, our BIC matches the paper's at seven classes too (123,582.3), and is lower than the paper's at five (124,171.2 against 124,222.7).
- The scale model with the lowest BIC is the three-scale model, so it generates the "scales" surveys. Two of its slopes sit at the bound of 10.
- Simulated children have every item answered (the real sample has 2,216 children with some blank). On each survey the class models get 20 starts and the scale model the best of 3.
- "The paper's check" is its BIC table. Three numbers from it are recorded on every survey: which number of classes from 1 to 7 has the lowest BIC, the drop in BIC from three to four classes, and the drop from four to five.
- Step 36 uses the number of "yes" answers as the count (a blank counts as no), the class assigned by the four-class model, unpenalized logistic regression, and the same five folds for every model. Children are kept if the outcome and all thirteen covariates are answered (14,971 and 14,960 of 17,170). All thirteen of the paper's covariates are in the public file.

Results:

- Fit (step 34). Four classes: BIC 124,547.6. One, two and three scales: 127,321.1, 126,442.8 and 126,022.5. Four classes beat the best scale model by 1,475.
- Replication (step 35). Split-half replication of the four classes on the real children: 0.975. On 100 surveys simulated from the four classes: 0.947 to 0.997, all passing 0.65. On 100 surveys simulated from the three scales, with no classes in them: 0.524 to 0.993, 94 passing. The real value is inside both ranges: under calibration, the check did not distinguish classes from scales.
- The BIC table (step 35). BIC was lowest at seven classes for the real children, in 86 of 100 class surveys (six in the other 14) and in 99 of 100 scale surveys. It was never lowest at four, even when four classes generated the data. The drop from three to four classes, which the paper cites for choosing four, is 1,258 on the real children; 2,674 to 3,146 on class surveys; 1,219 to 1,499 on scale surveys. On that number the real children look like the scale surveys. The drop from four to five (376) is above both ranges (109 to 294; 67 to 291).
- Fit gap (step 35, 50 surveys each). Four classes minus three scales: -1,475 on the real children; -4,000 to -2,912 on class surveys; -727 to -200 on scale surveys. The real gap is outside both ranges, so the fit comparison is not decided. Four classes have the lower BIC even on surveys generated from scales, which is what the cut to children with at least one adversity would do: it makes the items compete, and a scale model cannot represent that.
- Label against count (step 36). Cross-validated log loss, any anxiety or depression: count 0.41385, class label 0.41718 (0.81% worse), both 0.41344. Both anxiety and depression: count 0.21120, label 0.21375 (1.21% worse), both 0.21138. By the rule, the label adds to the count for the first outcome (both beats count by 0.00040, standard error 0.00025) and not for the second; the count adds to the label for both.

Not run, and would need its own entry: the same comparison on all 35,256 children with every item answered or at least one answer, including those with no adversity. The results above suggest the cut shapes both the classes and the fit comparison.

### 2026-12-24: Lew and Xian 2019 on all children (added after the results above were seen)

Why: on the paper's sample, four groups had the lower BIC even on surveys generated from scales, and the cut to children with at least one adversity is the likely reason. This entry adds the same comparison without the cut, to see whether the lean toward groups goes with it. Approved by Chris Reger on this date, after he had seen the results above.

What is run, and nothing else:

- Sample: every child aged 6 to 17 except the 462 with all nine items blank (35,256: the 17,170 of the paper's class model and the 18,086 with all nine answered "no").
- Fit: class models with 1 to 8 groups (100 starts) and latent trait models with 1 to 3 scales (best of 3 starts), with BIC for each.
- Calibration: 50 surveys of 35,256 children simulated from the five-group model as fitted (the closest analogue of the paper's four groups plus its no-adversity group) and 50 from the scale model with the lowest BIC, with no cut. On each and on the real children: BIC at 1 to 8 groups (20 starts), split-half replication at five groups, and BIC of five groups minus BIC of the scale model. Judged by the rule already fixed.
- Label against count, as the paper set it up: the five-level label (no adversity, then the paper's four groups) against the count of adversities (0 to 9), for the paper's two outcomes, with the same covariates, folds and rule as step 36.

The results on the paper's own sample stay the primary ones; these are reported beside them as an analysis added after results were seen.

### 2026-12-24: result on all children

- Fit. Three scales: BIC 164,578.5. Group models: lowest at six groups (164,684.2); five groups 164,712.8. Scales beat five groups by 134 and the best group model by 106.
- Calibration (50 surveys each, 35,256 children, no cut). Five groups minus three scales: +134 on the real children; -258 to -76 on surveys from five groups (groups always win); +299 to +440 on surveys from scales (scales always win). Without the cut BIC separates the two kinds of survey completely; the real gap is between the two ranges, on the scales' side of zero, so by the rule the fit comparison is not decided.
- Replication at five groups: 0.979 on the real children; 0.930 to 0.998 on group surveys (50 of 50 pass); 0.606 to 0.986 on scale surveys (49 of 50 pass). Did not distinguish.
- Lowest BIC among 1 to 8 groups: six on the real children; five in all 50 group surveys; five in 20 and six in 30 scale surveys. On this number the real children look like the scale surveys.
- Label against count (five-level label, count 0 to 9): the label predicts 0.44% and 0.70% worse than the count; added to the count it lowers the loss for any anxiety or depression (0.00023, standard error 0.00009) and not for both (0.00013, standard error 0.00016).

The lean toward groups on the paper's sample went away without the cut, which supports the cut as its cause.


### 2026-12-24, after a cold reading of the paper by five simulated referees

No new analysis of the reanalysis data. Changes to how stored results are reported:

- Table 4 now gives the BIC gap as groups minus scales (positive favors scales), the convention of the paper's other tables. The values are unchanged.
- For all children, Table 4 reports the BIC drop from four to five groups (already in `lew2019_calibration_all.csv`) in place of the drop from three to four, since that panel is about five groups.
- The main text now says that the first reproduction attempt failed the rule, and that our BIC equals the published value at every number of groups but five.
- The wording on He et al. (2026) says only what was found: our model on the public file did not reproduce the published shares within tolerance, and the published AIC and BIC are consistent with more parameters than a class model without covariates has. It no longer says what those parameters are.
- "Before any of the papers' data were opened" was inexact, since the public files were already in use for the main analysis. The paper now says the plan was committed before any of these analyses were run.

### 2026-12-24, after a second cold reading

No new analysis of the reanalysis data. The paper now says that Lew and Xian chose four groups from a table of BIC values and an elbow plot (their BIC falls through seven groups), and gives both simulated ranges for the BIC gap on their sample, with the real gap between them, in place of calling BIC uninformative.

### 2026-12-24, third revision of the paper

- What changed: wording only for the Lew and Xian (2019) analysis. The abstract and Discussion now claim agreement with the main analysis for the replication test alone, because BIC favored groups on the published sample. No new analysis of these data was run.
- Later the same day: the supplement now says that the generating models for the published sample were fitted without conditioning on the cut to children with at least one adversity.
