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

## Log

### 2026-12-24, during the runs

- Part 1 result: for all eight models the partly shared fit predicts left-out children best, better than separate and shared parameters (gains over shared of 552 to 648 log-likelihood units for the models finished so far). The chosen pull is 100 pseudo-children for classes and 10 or 3 for scales.
- Part 3, changed for computing time after the real children were run with 100 starts, and with 20 starts and 20 resamples, and before any simulated survey was run: 10 starts, 10 resamples and 10 starts per refit (best three run to convergence), for the real children and for 30 surveys from each model.

### 2026-12-24 (evening, America/Denver), after parts 1, 2, 4, 5 and most of 3

- Result of part 2: with K chosen by BIC, all four tests passed in 50 of 50 surveys from four groups, 50 of 50 from six and 30 of 50 from eight, against 4 of 50 from three scales, 1 of 50 from the smooth bell and 8 of 50 from linked groups. Both year scores at eight groups were as low as the real ones in 0 of 200 surveys from eight groups and 14 of 200 from three scales (ratio 29, 95% interval 1.7 to 483). By the rule above, the failure counts against that eight-class model.
- Added: the year tests at eight groups on 50 surveys each from eight groups and three scales under shared and under separate generating models, to see whether this result depends on the design.
- Result of the added check: year tests at eight groups under the other two designs. Shared: both passed in 36 of 50 surveys from eight groups and 0 of 50 from three scales; both as low as the real scores in 0 and 4. Separate: passed in 0 and 2 of 50; as low in 0 and 3. So eight classes that are allowed to differ freely between ages and years fail the year tests too, and the reading of part 2 holds for classes that are the same or change moderately. Separate parameters predicted left-out children worse than partly shared ones (part 1).
- Result of part 3: the least stable linked group had mean Jaccard 0.53 in the real children, 0.81 to 0.87 in 30 surveys from linked groups, and 0.33 to 0.78 in 30 from three scales. By the rule above this counts against the linked model.
- Result of part 4: three linked scales lead the linked groups by 58 (SE 16) on 2022 to 2024 and 11 (SE 8) on 2025; four linked scales by 50 (18) and 16 (9). The rule asked for more than two standard errors on both sets, so it is not met.

### 2026-12-24 (night, America/Denver), after the listed runs and a reading by five fresh referees

The plan said the work ends with the listed runs. These are added because the referees found gaps in how the runs were read, not because of what a result showed.

- Corrected: part 2 fixed a reading for how low the scores at eight groups are and none for the choice of eight itself. The real result has both parts, so both are reported for every generating model: how often BIC chooses eight, how often it does so and the groups then fail, and how low the scores are.
- Corrected: one table counted the real children among the 50 surveys from eight groups.
- Added: the planned procedure (50 surveys) and the four tests at four groups (100 surveys) for two more generating models that fit the real children as well as four scales: the hybrid (four scales whose spread is two normal clusters; the spread fitted once, item parameters partly shared with the pull chosen for four scales) and three scales with eight linked diagnoses.
- Added to part 6: the agreement between random halves of the matched children without autism, and between the groups fitted to each side and the paper's four groups on the same children.

### 2026-12-25 (UTC), results of the added runs

- Four tests at four groups, passes of 100 (partly shared, shared, separate): hybrid 58, 73, 63; three linked scales 55, 83, not run.
- Planned procedure, of 50 surveys. Hybrid: BIC chose seven groups in 28, eight in 21 and nine in 1; no survey passed all four tests, and eight groups were chosen and then failed in 21. Three linked scales: six in 1, seven in 44, eight in 5; none passed; eight chosen and failed in 5.
- Eight chosen and then failed, for the models run before: four classes 0, six 0, eight 19, linked classes 2, three scales 3, four scales 8.
- Both year scores at eight groups as low as the real ones: hybrid 5 of 50, three linked scales 2 of 50. Both parts of the real result in one survey: hybrid 4 of 50, three linked scales 1 of 50, no survey from the other six models.
- Reading: by the rule fixed in part 2 the scores count against the eight-class model. The choice of eight does not favor plain scales. The hybrid comes closest, was added after the first results, and is reported as exploratory.
- Part 6, by its rule: agreement of 0.50 and 0.35 is below 0.65 both ways, so the groups differ. Random halves without autism agreed at 0.68 to 0.94. The paper's four groups agreed with those refitted to the matched autistic children at 0.42, so the comparison describes the refitted groups, and the paper reports it as sensitivity to which children are included.
- After a recheck by two of the referees (minor revision from both), the hybrid was cut back in the abstract and Discussion: 4 of 50 against 1 of 50 from linked scales is within simulation error, and the hybrid also misses the real children's bunching and eight-class BIC gap. No model reproduces the real children in full.

### 2026-12-24 (late evening, America/Denver), after five more fresh readers and before the runs below

All five recommended major revision; none called the main finding unsupported. Three points need runs.

- **The path actually taken.** The children's four groups came from the stability rule followed by the four tests. That path was calibrated only with separate models. It is now run on 50 partly shared surveys from each of the eight generating models, on the surveys whose four groups pass the four tests (known from part 5), so the count is of surveys where the rule gives four and the four pass. Reading: the counts are reported beside the two other procedures in Table 1 and in the abstract, whichever way they fall. If four ordinary classes give this result more than three times as often as every scale model, with the lower end of the interval above 1, the paper says that the path taken is some evidence for four classes over scales. If any other class model gives it as rarely as the scale models, the paper says that too.
- **Does the value of a BIC-chosen pass depend on the design?** The planned procedure on 50 shared and 50 separate surveys from four, six, eight and linked classes and from three and four scales. Reading: the claim that a pass would have been stronger evidence is kept only for designs in which eight ordinary classes pass at least three times as often as both scale models, and the abstract and Conclusion name that limit.
- **BIC gaps under the main design.** Three scales (no slope at the bound) fitted to 20 partly shared surveys from each model, against the four-group and eight-group fits already made on them. Reading: as before, whether the real gaps lie inside each model's range.

Without new runs: the real result at eight groups is no longer counted as eight chosen and both scores at or below the real ones, which is a small region that any model rarely hits. Instead, for each model: how often the groups BIC chose fail; and, for the two year scores at eight groups, the share of surveys at least as far from the model's average as the real children (Mahalanobis distance, as in Supplementary Table S17), read as unusual below 5%.

### 2026-12-25 (UTC), results of the three added runs

- The path taken (the rule gives four and the four pass), of 50 partly shared surveys: four classes 50, six 0, eight 14, linked classes 1, three scales 15, four scales 16, three linked scales 14, hybrid 19. Four classes against the highest scale model: ratio 3.1. By the rule fixed above, the path is some evidence for four ordinary classes over scales; six and linked classes give it more rarely than scales do, so it is no evidence for classes in general. BIC chose four in all 50 surveys from four classes under every design, and eight in the real children.
- Planned procedure, passes of 50 (partly shared, shared, separate): four classes 50, 50, 50; six 50, 50, 26; eight 30, 36, 3; linked 8, 14, 6; three scales 4, 9, 4; four scales 1, 5, 0. Eight classes pass at least three times as often as both scale models under partly shared and shared models and not under separate ones, so the paper limits the claim to classes that change little between ages and years.
- BIC gaps on partly shared surveys, minus three scales. Real: +1,335 (four classes) and +563 (eight). No ordinary class model reached either. Every scale model covered the first and lay above the second (lowest +640). Linked classes covered both (+1,064 to +1,374; +381 to +583).
- Real year scores at eight groups, share of surveys at least as far out: three scales 63%, four scales 64%, linked scales 44%, hybrid 76%, linked classes 34%, four classes 12%, six 0%, eight 0% (separate models 6%). The earlier reading, that the real failure was typical of no model, came from requiring eight chosen and scores at or below the real ones, and is withdrawn.

### 2026-12-25 (UTC), before one more small run

A reader noted that the failure of the planned second method was never calibrated. Average linkage on Jaccard distances and k-means (scikit-learn, 200 starts), each at four clusters, are compared with the four latent class groups on the first 20 partly shared surveys from four classes, eight classes, three scales and the hybrid, and on the real children. Reading: if either method also stays below 0.65 in surveys that contain four ordinary classes, its failure is not evidence about the children, and the paper says so and takes it out of the abstract and Discussion.

Result: average linkage scored between -0.02 and 0.01 against the four groups in all 80 surveys, with 93 to 96% of children in one cluster, also when four ordinary classes were present. k-means scored 0.53 to 0.71 in surveys from four classes (1 of 20 at 0.65 or above), 0.47 to 0.66 in the others and 0.58 in the real children with these settings. By the rule above, neither failure is evidence about the children; both left the abstract and Discussion.

### 2026-12-25 (UTC), the last checks, before they are run

Asked for by the same five readings, on models and surveys that already exist.

- **Best fits (Table 2).** Ten random starts for every scale and hybrid model, the best reported. Reading: the table takes the best fit of each model, whatever it does to the differences; if the order of scales and ordinary classes changes, the paper says so.
- **Bunching under the main design.** The two-scale score on 50 partly shared surveys from each of the eight models. Reading: a model matches when at least one survey in ten scores above the real children and one in ten below, the rule used before.
- **Realism.** The simple counts of Supplementary Table S34 for all eight models, 20 surveys each.
- **Refitting.** The four replication scores with children resampled and every model refitted, 200 times. Resampling lowers agreement, so the interval is a cautious one. Reading: where its lower end falls below 0.65, the paper says that the pass was not secure.
- **Race, ethnicity and insurance.** Shares of the four groups by race and ethnicity from a survey-weighted multinomial regression adjusted for age, sex and year, and again with insurance and income; and the fit of two to eight classes and two and three scales within White, Hispanic and Black children and within public and private insurance. Reading: descriptive; if ordinary classes fit better than scales in any stratum, the paper says so.
- **Other pass marks.** Pass counts at marks from 0.60 to 0.80, from the scores already saved (seen before this entry was written: at 0.75, four classes pass 88 times in 100 and scales 9 to 20).

### 2026-12-25 (UTC), the last checks, results

- **Bunching.** Real children 94. Surveys at or above it, of 50: four classes 50, six 18, eight 42, linked classes 8, three scales 0, four scales 0, linked scales 0, hybrid 1. By the rule fixed above, six, eight and linked classes match and no scale model or hybrid does. This counts against scales, and the paper says so in the abstract, Results and Discussion. Table 3 of the paper, which sets four features side by side with a 5% cutoff, was added after these results were seen.
- **Realism.** All eight models come close on the simple counts; misses are marked in the supplement.
- **Refitting.** 95% intervals: Years 0.42 to 0.84, 2025 0.53 to 0.85, ages 6 to 11 0.56 to 0.89, ages 12 to 17 0.59 to 0.89. All four lower ends are below 0.65, so the paper says that the pass was not secure.
- **Race, ethnicity and insurance.** Scales had a lower BIC than every number of ordinary classes in each of the five strata.
- **Best fits.** Ten starts for each scale and hybrid model; `reports/tables/final_fits.csv` has every start. Table 2 takes the best. The order of scales and ordinary classes did not change.

### 2026-12-25 (UTC), checks after a new reading by five referees

Five new readings of the revised paper recommended major revision. They accepted the claim about four groups and asked where the real scores lie at four groups, for a scale model that bunches as the children do, and for more simulated surveys. What was already seen before this entry: the real scores against the saved surveys at four groups (partly shared: no survey from four classes is as far out as the real children; 67 to 95% of surveys from scales and the hybrid are, and 84% from linked classes; with separate models 3 of 100 from four classes).

Before they are run:

- **Two matched generating models, partly shared.** *Uneven scales*: three scales whose spread in each cell is the children's own free-shape spread, smoothed, with the smoothing width that brings the median bunching score of ten surveys closest to the real 94 (widths 0.2 to 0.9). *Closer classes*: four classes whose rates are pulled toward the overall rates until the bunching score matches in the same way (0.95 to 0.60 of the fitted distance). Each goes through the four tests at four groups (100 surveys), the stability rule (50), BIC and the tests at eight groups (50). Reading: they join the main tables as they come. If uneven scales pass the four tests in fewer than 25 of 100 surveys, the paper says that the headline pass rate depends on scales being smooth. If closer classes give the real scores at four groups, choose eight by BIC in at least 5 of 50 surveys and give the real scores at eight groups, the paper says that four classes are not ruled out.
- **BIC gaps** on 50 surveys per model instead of 20.
- **What BIC chooses** in the real children by survey era, age band and in 2025, and in 100 resamples. Descriptive.
- **Held-out fit with partly shared models, per child**: differences between models with standard errors. Reading: a lead counts as clear at two standard errors.
- **Joint pass when models are refitted**: ten resamples of each of 20 surveys from four classes and from three scales, next to the real 22%. Reading: the real rate is read against these two.
- **The four tests within strata**: agreement of four groups fitted to White, Hispanic, Black, publicly and privately insured children alone with the groups fitted to everyone. Descriptive.
- **Scale models in other software**: two and three scales in the R package mirt, same quadrature. Reading: log-likelihoods should agree to within 2 units; otherwise find out why before going on.

First result of these: when 20 simulated surveys are each resampled and refitted ten times, all four tests pass together in 98% of refits from four classes and 26% from three scales, against 22% in the real children. After seeing this, the same run was extended to the other generating models (written down before those were run), with no further reading than the place of the real 22% among them.

**Scale models in mirt.** Two scales agree (log-likelihood -52,402.5 in mirt, -52,403.2 here). Three scales: mirt -52,234.0 to -52,235.8 from six starts, here -52,226.1 to -52,233.8 from ten. Our best fit was better only on the coarse grid it was fitted on: integrated finely, it has -52,234.9, and an ordinary fit -52,233.9. So taking the best of ten starts had picked integration error. Every scale and hybrid model in Table 2 is therefore integrated finely (65,536 quasi-random points), and the table reports those values.

The four-scale fits lose about 30 log-likelihood units when integrated finely, because seven points per scale are too few for a slope of 10; four scales still have a lower BIC than three. Held-out scores of scale models are recomputed with the fine integration for the same reason. Two hybrids and four linked scales are dropped from Table 2, which keeps the generating models and two scales.

Results, 2026-12-25:

- **Uneven scales** (width 0.2; bunching median 77, 5 of 50 at or above the real 94): 45 of 100 pass at four groups, above the 25 fixed above, so the headline does not depend on scales being smooth. 96 of 100 are at least as far out as the children at four groups; 16% of refits pass all four; BIC chooses eight in 17 of 50 and the chosen groups pass in 1; 9 of 50 complete the stability path. BIC gap of eight classes over three scales 791 to 962 against the real 563.
- **Closer classes** (85% of the fitted distance; bunching median 88): 79 of 100 pass at four groups, none is as far out as the children, 30% of refits pass, 37 of 50 complete the stability path, and BIC chooses four in all 50. By the reading above, four classes stay ruled out: the scores at four groups and BIC's choice both miss.
- **Refitting**: all four tests pass together in 99% of refits from four classes, 70% six, 44% eight, 18% linked, 26% three scales, 24% four, 21% linked scales, 34% hybrid; children 22%.
- **BIC's choice**: eight in 73 of 100 resamples, seven in 15, nine in 12; four to seven within single eras or age bands.
- **Held-out fit, partly shared**: against three scales, eight classes -46 (SE 32, not clear), linked classes +112 (29), four scales +87 (22), linked scales +132 (26).
- **Strata**: White 0.90, Hispanic 0.72, Black 0.56, private 0.87, public 0.85.

### 2026-12-25 (UTC), after a further reading by five referees

All five again recommended major revision and again called nothing fatal. From scores already saved: on the two tests with different children alone, only four well-separated classes are untypical (1 of 100); closer classes (61), six (50) and eight (45) are as typical as scales (75 to 84). The rejection of closer and six classes at four groups rests on the two age-band tests. Surveys from linked or eight classes are often typical of scales and the reverse. The paper's claim is narrowed to this: replication rules out four well-separated classes and cannot tell scales from the other models.

Before they are run: the four tests with the four overlapping developmental items merged (real children, and 100 surveys from four classes, closer classes, three scales and uneven scales), read as the main comparison is; and four groups fitted to 100 random samples of White children as small as the sample of Black children, read as the agreement that sample size alone would give.

Results (the entry above was written before the runs and committed after them). Small samples: the groups of 612 White children agree with those of all children at 0.65 on average (95% of samples 0.41 to 0.84), so the 0.56 in Black children is within what sample size gives. Merged items: the children score 0.77, 0.42, 0.86 and 0.92, so four groups fail the 2025 test. Of 100 surveys, those as far out as the children on all four tests are 72 from four classes, 21 from closer classes, 8 from three scales and 2 from uneven scales. Read as the main comparison is, this turns the main result around: with these four diagnoses merged, the children look like four classes and not like uneven scales. The statement that replication rules out four well-separated classes holds only for the 18 separate items, and the paper says so in the abstract, Results, Discussion and Conclusion.

### 2026-12-25, after a comparison with published papers

Six referees compared the paper with six published ones. All asked for a simpler paper, and four asked that the merged-item test be run on every generating model, since the main comparison turns around there. Before that run: the four tests at four groups with the four overlapping developmental items merged, on 100 surveys from each of the six models not yet tried (six, eight and linked classes, four scales, linked scales, hybrid). Read as before: a model under 5 of 100 surveys as far out as the children on all four tests is untypical. If linked classes or any scale model is typical, the merged test does not separate classes from scales either; if only models with classes are typical, it favors classes and the paper says so in the title's terms.

Result. As far out as the children on all four merged tests: four classes 72, closer 21, six 69, eight 34, linked 75, three scales 8, four scales 78, linked scales 5, uneven scales 2, hybrid 43 (of 100). Four scales are typical, so by the reading above the merged test does not separate classes from scales either. This corrects the entry before it, which had tried only two scale models and read the result as turning toward classes. The paper is rewritten around one comparison with five models; the other five move to the supplement.

Two more referees compared this version with the same published papers. Both found the title too general, since the planned procedure would have discriminated, and noted that the abstract left out that eight ordinary classes also fit the scores. The title, abstract and conclusion now carry both. Not done: the planned procedure (BIC, then the tests) with the four diagnoses merged.

### 2026-12-26 (UTC), clarity revision

Three readers were asked only how clear the paper is, twice, with the same instructions. The text, tables and figures were rewritten for their stumbles; no result changed. `--part same` (share of children who keep their group in each test) was added on December 25 for one of them.

Before it is run: two readers asked why surveys built with four linked subtypes pass so seldom. In 20 surveys each from four ordinary and from four linked classes (partly shared), four ordinary groups are fitted and compared with the classes that were built in (adjusted Rand index). Reading: if the median for linked classes is below 0.65, the paper says that the sorting method often does not find such subtypes, because it assumes unrelated diagnoses within a group. If it is at or above, the paper reports the low pass rate without an explanation.

Result. The median agreement between four ordinary groups and the classes built in was 0.64 for four ordinary classes (0.63 to 0.66) and 0.22 for four linked classes (0.19 to 0.27), so by the reading above the paper gives this as the reason. The clarity revision then went through four more rounds of readers. It moved one result out of the limitations into the main table (the second rule followed by the tests: 100, 28, 2, 30 and 32% for the five main models), because readers said that it is closest to what was done. No other result changed.

Also on 2026-12-26 (UTC): the reanalysis of Lew and Xian (2019), until now only in the supplement, gets one paragraph in the Discussion. No new analysis.

Also on 2026-12-26 (UTC): the text was put into a journal register (fewer first-person sentences, methods mostly passive, interpretations hedged), and "came back" became "replicated". The two further models without subtypes moved from a caption into the main table. No new analysis and no changed result.

### 2026-12-26 (UTC), figures and tables

The figures and tables were redrawn, and four were added: an illustration with made-up data, the pass rates as a chart, a table of the children, and a table of the four tests with the real survey's scores. All but one use results already saved.

Before it is run: the paper says that surveys without subtypes give four groups that replicate, but not whether these are the same four groups. In the 100 surveys each from three and from four scales (partly shared) that the four tests used, four ordinary groups are fitted and matched to the real four by their diagnosis rates. Reading: if in every group the median rate of each of the eight developmental and mental health diagnoses is within 10 percentage points of the real one, under both models, the paper says that surveys without subtypes give the same four groups. If not, it names the exceptions. The models were built from the real children, so some likeness is expected; the point is that no subtypes were built in.

Result. In 63 of the 64 comparisons the median was within 10 points; the exception, by the reading above, is speech or language disorder in the group with both kinds of diagnoses under four scales (69% against 58%). A reader of the figures then asked how often the real rates lie outside the middle 90 of the 100 surveys: in 18 of the 64 (7 of them ADHD), where about 6 would be expected if the models were right. The paper reports both and says that the groups are alike, not the same. The main table of the last entry is now a chart of the pass rates and a table of the fits. That table also shows, and the text now says, that linked classes predict children left out at random better than three scales do.

### 2026-12-26 (UTC), title and references

The title was shortened, since the journal asks for short ones. It keeps "may", because two earlier readers found an unhedged title too general. Studies that checked parents' reports of diagnoses against records or examinations are now cited in the limitations, with what they do not cover. No new analysis.

### 2026-12-26, journal format

The paper is now formatted for JCPP Advances, whose recent papers ask whether autism is a category or a dimension. The abstract has headings, the lay summary became key points, the AI statement moved under the conclusion, and the text was shortened by about 270 words so that it fits the limit with the abstract. The version for Autism Research is commit 86b4c90. No new analysis and no changed result.

### 2026-12-26 (UTC), more surveys for two analyses

Six more readers compared the paper with six papers from JCPP Advances. Three asked for more than 50 surveys in the two analyses that choose the number of groups, and one noted that a researcher whose rule chose three or five groups that replicated would have reported them too, so that counting only four understates how often surveys without subtypes would be read as having them.

Before it is run (`scripts/45_more_surveys.py`): surveys 51 to 100 from each generating model (partly shared) go through the second rule and through the planned analysis, with the settings used for the first 50, and the percentages in the paper are then given for all 100, whatever they are. The rule is run to its end here, so on these 50 surveys the four tests are also run at whatever number it chooses. Readings: (1) the paper keeps "rarely passed the planned analysis" only if no model without subtypes passes in more than 10 of 100; (2) if surveys without subtypes pass more often with any number than with four, the paper says so beside the same figure for surveys with subtypes; if not, the Results say that the count of four makes no difference. The other three generating models, reported only in the supplement, are run last and stay at 50 if time runs out.

Result. Of 100 surveys, the second rule chose four groups and they passed in 23, 39, 33 and 14 without subtypes (three, four, linked and uneven scales) and in 100, 24 and 3 with subtypes (four, eight and linked classes). The planned analysis was passed by 8, 6, 4 and 3 without subtypes, so by reading 1 "rarely passed" stays, and by 100, 61 and 19 with them. With any number of groups (surveys 51 to 100), 48, 70, 74 and 28% passed without subtypes and 100, 62 and 46% with them, so by reading 2 the paper says so, in the abstract, the Results, the Discussion and Figure 4. The other three models stay at 50.

Also changed after the same readers, without new analysis: the clinical key point, which no result supported, is replaced; the abstract gives the share of random samples that passed and the pass rates of surveys with subtypes; the combined model (hybrid) is in Table 4; and "the model that best described the diagnoses had no subtypes" is corrected to "the models that best described the diagnoses all included differences of degree", because the hybrid is only 6 BIC units behind the best model, within the error of its fits.

## Entry of 2026-12-26, after five new readers

They found that the combined model (hybrid) is in Table 4 but not in the figures that Table 4 points to, and that the figure of the four groups shows only surveys without subtypes, so that the likeness cannot count for or against subtypes. Before it is run:

- Surveys 51 to 100 from the combined model go through step 45 with the same settings, and the model is added to the two figures. The ranges given for models "without subtypes" do not include it, because it has both.
- The groups of surveys from four simple subtypes and from linked subtypes are matched to the real four in the same way as those from three and four dimensions (step 44, part profiles). The figure then shows the difference between simulated and real rates for all four models. Reading: the number of the 32 comparisons in which the real survey lies outside the middle 90 of 100 surveys is given for every model; if the surveys with subtypes are no closer than those without, the paper says that the likeness does not favor either.

Result (2026-12-26). The combined model passed the planned analysis in 2, always four groups in 58 and the second rule in 34 of 100 surveys, and the second rule with any number in 25 of 50. Of 32 comparisons per model, the real survey lay outside the middle 90 in 9 (three dimensions), 9 (four dimensions), 0 (four simple subtypes, built from these very groups) and 4 (linked subtypes, whose medians were more than 10 points off in 6). So surveys with subtypes are at least as close by the count, and the paper says that the likeness does not favor differences of degree.

## Entry of 2026-12-27, after six new readers

Six readers who had not seen the paper before (an assistant in the role of referees, as in every earlier round) all asked for a major revision, and agreed on the reasons. The main text reported the comparison with the real survey only at four groups, although the supplement holds sharper checks: at eight groups the scores rule out eight simple subtypes; the BIC gap between eight classes and three scales in the children (563) lies outside the range of surveys from every model without subtypes; and the scores of the linked subtypes themselves are lower than in surveys that contain them. These results exist, so reporting them needs no new run. The main text will show all checks for all models in one table. Counts are two-sided: the smaller of the shares of surveys at or below and at or above the real value.

Also from saved surveys, with no new run: how often a survey fails the planned analysis and then passes under the second rule, which is the path that the real survey took. It is reported for every model whatever it shows.

Before they are run (`scripts/48_two_more_models.py`), two more generating models, 100 surveys each, partly shared, with the settings and seeds of step 45, so that each survey goes through all four analyses:

- *Linked subtypes, second solution.* The fit of four linked classes has a second solution, 4.3 log-likelihood units (9 BIC units) behind the best, that sorts the children differently. Every result for linked subtypes rests on the best one. The second is found from the same 100 starts, refitted in the four cells with the same pull, and simulated from. Reading: the paper gives the range over the two solutions wherever it gives a rate for linked subtypes, whatever the second shows. The sentence that a pass is less likely with linked subtypes than with none stays only if it holds for both.
- *Four scales, uneven spread.* The first round had a smoothed copy of the children's own spread on four scales, and none of 100 surveys took the path to four groups that passed. That round used separate models. The same kind of model is built under the main design as the uneven spread on three scales was: a free-shape spread in each cell, smoothed by the width at which surveys bunch most like the children. Reading: it joins the models without subtypes, and every range given for them includes it, whatever it shows.

The uneven spreads are kept among the models without subtypes, because the spread is not a few clumps: on three scales it takes about 60 to 75 points to hold 90% of the children. But a reader may see it differently, so the paper says so and gives the main range without them as well.

Change for time only (2026-12-27, after three to six surveys of each model, before any count was read): on surveys 1 to 50 the second rule is followed only as far as needed to know whether it chooses four groups that pass, as was done for the first 50 surveys of every other model. Surveys 51 to 100 run it to its end.

Two further uses, decided at the same time: the two new models also go through the comparisons with the real survey (scores at eight groups, BIC gap, bunching; 50 surveys each), so that the table of checks has no gaps.

Result (2026-12-28 UTC). *Linked subtypes, second solution:* the planned analysis was passed in 14 of 100 surveys, always four groups in 76, the second rule in 3, any number in 35 of 50, and the course of the real survey occurred in 2. So a pass with four groups is not in general less likely with linked subtypes than without subtypes (31 and 76 of 100 against 31 to 61), and that sentence is gone; under the second rule it still is. The second solution bunches less than the real children in all 50 surveys. *Four scales, uneven spread:* 2, 31, 17, 16 of 50 and 17; the range without subtypes for always four groups goes from 45 to 61 to 31 to 61. Its BIC gap (649 to 899) misses the real one (563), and its bunching covers it.

*The course of the real survey* (planned analysis failed, second rule passed), partly shared models: without subtypes 21, 36, 30, 14 and 17 of 100; with subtypes 0 (four simple), 10 (eight), 3 and 2 (linked), 0 of 50 (six) and 0 of 50 (four closer together); combined model 33.

*All checks:* only the best solution of the linked subtypes fails none of the four checks, and it fails the two that were made for it (Section S6). No model matches the real survey in every comparison.

2026-12-28 (UTC), after three more readers of the revised paper. All three pointed out that the course of the real survey separates the models only if exactly four groups are required. Counted from surveys 51 to 100: with any number of groups the course occurred in 21, 30, 33, 13 and 15 of 50 surveys without subtypes, in 0, 11, 16 and 30 of 50 with subtypes (four simple, eight simple, linked, linked second solution) and in 24 of 50 from the combined model. So the paper no longer leads with this contrast; it gives both counts and says that the whole result does little to tell the models apart. The passes with any number of groups, which had been cut from the main text to save words, are back in the abstract and the results.

## Entry of 2026-12-28 (UTC), after the first author's yes: the four overlapping diagnoses merged from the start

The merged-item result in the paper (0 to 26 of 100 surveys without subtypes pass, against 45 to 61) comes from surveys drawn with 18 diagnoses and merged afterwards, and only the four tests with four groups were run. Referees asked for the generating models to be fitted to the 15 items, because merging afterwards distorts them. Written before any model is fitted to the 15 items (`scripts/49_merged_from_the_start.py`). Known already: the real children's four merged scores (0.77, 0.42, 0.86, 0.92) and BIC on the 15 items (six groups lowest among the group models, three dimensions lowest overall).

- *Models.* The ten of the paper, fitted anew to the 15 items: four simple subtypes; six simple subtypes (the number that BIC chooses here, as eight was for 18 items); four subtypes with linked diagnoses (the merged item, anxiety, depression, ADHD and behavior problems may go together), best and second solution; three and four dimensions; three dimensions with extra pairs (the same five items); three and four dimensions with uneven spread, smoothed as before; and subtypes plus dimensions. The pull toward a shared model is chosen again by cross-validation.
- *Analyses.* The real children and the surveys go through the four analyses with the settings and seeds of step 45: always four groups, the second rule, the second rule with any number, and the planned analysis. 100 surveys per model for the first, 50 for the others (time only).
- *Readings, by the five models without subtypes and "always four groups", since that is the paper's main number:*
  - If at least 20 of 100 surveys pass in at least three of the five, the main claim holds with the diagnoses merged. The paper says so and gives the range.
  - If fewer than 10 pass in all five, the claim is limited to surveys with overlapping diagnoses, and the title, abstract and conclusion say that.
  - Otherwise the paper says in the abstract that the rate depends on how diagnoses are counted, and gives both ranges.
- The second rule with any number of groups is read in the same way and reported beside it, because with 15 items that rule need not choose four.
- If surveys with subtypes pass no more often than those without, the paper says that with merged items the tests do not separate them. If they pass much more often (at least 30 points between every model with subtypes and every model without), it says that merging makes replication informative.
- All rates are reported whatever they are, and the merged-afterwards result stays in the supplement beside the new one.

## Entry of 2026-12-28 (UTC), beyond autism

The first author asked whether the claim reaches further than subtypes of autism. A search for comparable work found one close counterpart: Zablotsky et al. (2017, a national survey of 2014) sorted 2,495 children with ADHD by ten co-occurring diagnoses and reported four classes: low comorbidity, mainly developmental, mainly internalizing, and high comorbidity. Those are the same four combinations as in our paper. They did not test replication. So children with ADHD are the test case (`scripts/50_children_with_adhd.py`), chosen for that reason and before any group was fitted to them. Only the size of the sample was looked at.

- *Sample.* Children aged 6 to 17 with current ADHD who were never told that they have autism, all flags answered, 2016 to 2024, and 2025 as new children. No child is in both this sample and the paper's. ADHD is left out, so 17 diagnoses remain.
- *Analyses.* The real children through the four analyses of step 45, then surveys from three and four dimensions (without subtypes) and from four simple subtypes, fitted anew to these children: 100 surveys each for four groups, 25 each for all analyses (time only).
- *Readings.* If at least 20 of 100 surveys pass with four groups from both models without subtypes, the paper may say that the problem is not specific to autism, whether or not the real children pass. If fewer than 10 pass from both, it says that the result did not carry over to ADHD. Otherwise it gives the numbers and no general statement. The diagnosis profiles of the four groups are described beside the published ones, whatever they look like. One further population does not show that the problem is general, and the paper will not say so.

First results (2026-12-28), and two checks written before they are run. *Merged from the start, always four groups:* without subtypes 13, 14, 5, 3 and 3 of 100 surveys pass (three and four dimensions, extra pairs, the two uneven spreads); with subtypes 99 (four simple), 8 (six simple), 7 and 5 (linked); combined 3. By the reading above this is the middle case: the rate depends on how diagnoses are counted, and the abstract gives both ranges. *Children with ADHD* (27,340, and 4,033 in 2025): four groups pass all four tests (0.69, 0.79, 0.93, 0.93), and so do 92 and 96 of 100 surveys from three and four dimensions and 86 from four simple subtypes. By the reading above the problem is not specific to autism.

Two objections are plain: the ADHD items also hold the four overlapping diagnoses, and the sample is three times as large. So, for the same three models and 100 surveys each, four groups (`--variant`):

- `merged`: the four diagnoses merged from the start, models fitted anew to 14 items.
- `third`: the real children and the surveys thinned at random to the paper's 8,891 children and 1,505 new ones, so that size alone changes.

The reading for ADHD (at least 20 from both models without subtypes) is applied to each. If `merged` fails it, the paper says that in both populations the overlapping diagnoses carry much of the replication, and does not call the ADHD result independent of that.

Results of the two checks (2026-12-28), four groups, surveys passing all four tests of 100. *Thinned to the paper's sample size:* 73 and 75 without subtypes (three and four dimensions), 50 with four simple subtypes; the real children pass (0.84, 0.91, 0.71, 0.96). *Merged from the start:* 22 and 8 without subtypes, 34 with four simple subtypes; the real children fail (0.32, 0.42, 0.68, 0.92). So size does not explain the ADHD result, and the merged variant fails its reading: in both populations the four overlapping diagnoses carry much of the replication.

Changes for time only, before the remaining counts were looked at: the full analyses run on 25 surveys per model and not 50 (15 merged items; 25 of three dimensions and of linked subtypes and 6 of four dimensions had been seen), and for ADHD they run on the thinned variant. The thinned real children also pass the planned analysis (BIC chose five groups; 0.82, 0.85, 0.93, 0.94), so how often surveys without subtypes do the same is the question for those 25.

Final results (2026-12-28; `reports/tables/merged_start_*.csv`, `adhd_*.csv`). *Merged from the start.* The real children: BIC chose six groups, which failed; the second rule chose two, which passed (0.98, 0.69, 0.94, 0.97). Always four groups: 3 to 14 of 100 without subtypes; 99, 8, 7 and 5 with (four simple, six simple, linked best and second); combined 3. Second rule with any number, of 25: 10 to 15 without subtypes (at least 20% in all five, so by the reading the main claim holds for this rule); 24, 15, 6 and 9 with; combined 12. Planned analysis: 0 to 2 of 25 without. No surveys from four simple subtypes scored as low as the real children in 2025, so that model stays ruled out; the sentence that merging lifted this came from merging after simulation and is corrected. *ADHD at the size of the paper's sample, of 25:* the planned analysis passed in 18 and 20 without subtypes and 15 with four simple subtypes. So the sentence that the planned rule was rarely fooled holds for the autistic children only, and the paper now says that. The ADHD result takes the place of most of the paragraph on Reetzke et al. in the main text; that study stays in Table 5 and Section S8. (Zablotsky et al. appeared in print in 2018.)

## Entry of 2026-12-28 (UTC), after five new readers: the missing models without subtypes

Five readers who had not seen the paper (an assistant in the role of referees) all asked for a major revision; none found a fatal flaw. All five pointed to the same gap. Extra pairs bring the dimensions close to the real BIC gap, an uneven spread brings them to the real bunching, and the two were never combined. The rates without subtypes also fall as the models come closer to the children (55 to 61 of 100 with a normal spread, 45 and 31 with an uneven one), so a better model could give a lower rate. Written before any of the following is run.

*1. Dimensions with extra pairs and an uneven spread* (`scripts/51_pairs_and_spread.py`), with three and with four dimensions. Each starts from the fitted model with extra pairs in each cell of children. The spread is freed on an even grid of 13 points per dimension; then, unlike before, slopes, intercepts and pair terms are fitted again under that spread with the pull of the starting model, and the two steps alternate five times, so that the model has a fair chance on the BIC gap. The spread is smoothed by the width at which surveys bunch most like the children, as before. 100 surveys each through the four analyses with the settings and seeds of step 48, and 100 each (not 50) through the checks. Readings:

- Both models join the models without subtypes, and every range given for them includes both, whatever they show.
- If either fails none of the four checks, the paper says that a model without subtypes passes too, leads with that model's rates, and drops the statement that only linked subtypes passed.
- If both fail, the paper says that no model without subtypes that we built reproduced the children on every check, and that the true rate could lie outside the range.
- If "always four groups" passes in fewer than 20 of 100 surveys of a model that fails no check, the main claim (replication is weak evidence for subtypes in this survey) is withdrawn for four groups.

*2. Closer counts.* The checks of the BIC gap and of bunching are extended from 50 to 200 surveys for the models whose verdict rests on 0 to 5 of 50 in one of them and that fail nothing else that settles it: linked subtypes (best solution) and subtypes plus dimensions. The verdict is read from all 200 by the same rule.

*3. Kang et al.* The comparison of levels drew subtypes from the groups of Lerner et al., which was not a fair test. Subtypes are now also built from the four groups of Kang et al. (averages read off their Figure 1, printed shares), with the standard deviation within groups, and for linked subtypes also the correlation of ratings by the same person, chosen from their fit table exactly as the settings without subtypes were (`scripts/46_parent_teacher_profiles.py --part own`). 100 samples each. Reading: if those samples show the levels about as often as samples without subtypes, or more often, the rows on levels leave the main table and the paper says that the levels do not tell the models apart. How well each model gives the published gains in log-likelihood is reported beside it.

*4. Children with ADHD.* The models tried were the two that gave the highest rates in autistic children. Added: three dimensions with extra pairs, three dimensions with an uneven spread, and subtypes with linked diagnoses; 100 surveys each with four groups, all children and merged. Checks of the BIC gap and bunching on 20 surveys for each of the six models. The range in the paper covers all models without subtypes, whatever they show. The full sample's planned analysis and second rule, already run, are reported (BIC six groups, failed; second rule five groups, passed).

*5. The real children only* (`scripts/52_last_checks.py`): how many have the merged diagnosis and what the two merged groups look like; four groups with intellectual disability kept apart from the merge, and with developmental delay left out; the linked subtypes refitted with 100 starts in each test, scored against the best solution and against whichever of the two solutions comes closer. All are reported whatever they show.

From saved surveys, no new run: the course of the real survey with any number of groups for every model.

Addition of 2026-12-28 (UTC), after the 100 checks of the three-dimension model (4 of 100 surveys reach the real BIC gap, 45 of 100 the real bunching) and the first 60 surveys of the two models had been seen: prediction of left-out children for that model and for three dimensions with an uneven spread alone, the two models of that size that show a dash in Table 4. The folds, cells, pull and later-year splits are those of step 44, and the spread is freed and smoothed (at the width already chosen) from the training children only. It is compared with subtypes with linked diagnoses child by child. Reading: whichever predicts better by more than two standard errors is said to predict better; otherwise they are called similar. Also decided for `--part make`: a width of 0.1 was added to the seven tried before, and was the one chosen for three dimensions (the median bunching in ten surveys was 97 at 0.1 and 87 at 0.2; the children's is 94).

Change for time only (2026-12-28 UTC, before any of these surveys was run): the closer counts of part 2 stop at 100 surveys, the number used for the two new models, and not at 200.

Also for time only (2026-12-28 UTC, before it was run): the comparisons for children with ADHD are made in all children and not again with the diagnoses merged.

Results of this entry (2026-12-28 UTC; `reports/tables/pairs_and_spread*.csv`, `longer_checks.csv`, `linked_refits.csv`, `merged_variants.csv`, `merged_two_groups.csv`, `published_kang_own*.csv`, `adhd_*.csv`).

- *1.* Neither model fails a comparison. Three dimensions with both additions: scores at four groups 95 of 100 as extreme as the children, at eight groups 74, BIC gap 4, bunching 45. Four dimensions: 93, 36, 10, 18. By the reading above the paper says that models without subtypes match too and drops "only linked subtypes passed". Always four groups passed in 33 and 42 of 100, above the 20 below which the main claim would have been withdrawn; planned analysis 2 and 2, stability rule 18 and 24, any number 23 and 21 of 50, course of the real survey 17 and 22. The range without subtypes stays 31 to 61. Prediction of left-out children against linked subtypes: random fifths -116 (SE 34), 2022 to 2024 +33 (19), 2025 +5 (8).
- *2.* At 100 surveys linked subtypes still pass (BIC gap 5 of 100) and subtypes plus dimensions still fail (BIC gap 0, bunching 1 of 100). The run for subtypes plus dimensions had gone on to about 108 surveys before it was stopped; only the first 100 are used.
- *3.* Linked subtypes built from the groups of Kang et al. give the published levels in 98 of 100 samples and simple ones in 16, against 69 to 97 without subtypes. So the levels do not tell the models apart, and the rows on levels leave the main table.
- *4.* Children with ADHD, four groups, of 100: extra pairs 94, uneven spread 74, linked subtypes 94; merged 3, 8 and 4. None of the six models matches these children on both the BIC gap (630) and bunching (68).
- *5.* 70% of the children have the merged diagnosis, equally in the two groups that the rule chose there, which differ by mental health diagnoses. With intellectual disability kept apart four groups miss one test (0.60 across years); with developmental delay left out they pass all four. The linked subtypes, 100 starts: best solutions 0.16, 0.26, 0.21, 0.29; closest pair of near-best solutions 0.16, 0.81, 0.90, 0.67. So switching between solutions explains much of the instability that the paper had held against them, except across years, and the paper now says so.

### 2026-12-28, evening: a separate check of Figure 4, written before its results

`verify/check.py` repeats the main simulation with code that shares nothing with the project's: it draws from the saved models (`verify/models`), sorts the children with its own latent class code, and scores the four tests. Two runs, always four groups:

1. **The paper's 1,200 surveys.** Expected: the same children (a unit test shows that both codes draw identical answers), and the same verdicts except where two solutions nearly tie. Reading: more than 5 differing verdicts of 100 in any model, or any difference for the real children, means a fault in one of the codes, to be found before the paper goes out.
2. **1,200 new surveys** from the same models with other random numbers. Expected: rates within sampling error of the paper's. Reading: the two rates of a model are compared with a two-sided test for two proportions at 0.05; with twelve models, none or one below 0.05 is what chance gives. The paper's numbers are not replaced by the new ones, whatever they show; a clear difference would be reported.

Seen before this was written: the first five surveys per model of each run, from testing the notebook (no verdict differed in run 1; run 2 gave 0 to 5 of 5).

### 2026-12-28, night: smooth dimensions, after four of five new readers, written before the runs

Two readers doubted that the models with an uneven spread are models "without subtypes". They were right to. The spread is a set of weights on a grid, smoothed by a little noise. Counting the peaks of the fitted densities (mean shift from every grid point) gives 81 to 109 separate peaks per set of children for three dimensions with both additions and 139 to 258 for four; 32 to 42 and 69 to 100 grid points hold 90% of the children. The two models with an uneven spread alone are of the same kind. These are models of many small clusters placed in a space, not of children who differ only by degree. **Whatever the runs below show, the four models are renamed in the paper, no longer count as "without subtypes", and no longer enter the ranges given for models without subtypes.**

*New models* (`scripts/54_smooth_dimensions.py`): `smooth_linked3` and `smooth_linked4`, three and four dimensions with extra pairs and a spread of any shape that has a single peak. As in step 51 the weights on the grid are freed and the items refitted in turn, five rounds. In every round the weights are smoothed by normal noise that carries a share *f* of the variance in each dimension, with the grid points drawn in so that the variance is kept; *f* is the smallest of 0.05, 0.10, ..., 1 for which the density has one peak (*f* = 1 is a normal spread). *f* is set by the number of peaks alone and not by any comparison with the children. Known from step 51 before writing this: bunching medians in ten surveys at heavy smoothing (width 0.9), 78 for three dimensions and 99 for four, real 94; the items there had been fitted under the lumpy spread.

*Runs:* 100 surveys each through the analyses and comparisons of step 48, same seeds.

*Readings.*
- Both enter "without subtypes" and its ranges, whatever they show. The ranges are then over models with a normal or single-peaked spread only.
- If one of them fails none of the comparisons A to D, the paper says that children who differ only by degree could look like the real ones in all four, and gives that model's rates.
- If both fail, the paper says that no model with a smooth spread reproduced the children in all four comparisons, that the models that did have subtypes with linked diagnoses or many small clusters, and that this is some evidence against a purely smooth spread of these diagnoses; it does not make the four groups the subtypes.
- If always four groups passes in fewer than 20 of 100 surveys of a model that fails no comparison, the main claim is withdrawn for four groups.

Results of the two entries of 2026-12-28, evening and night (written 2026-12-29 UTC; `reports/tables/smooth_dimensions*.csv`, `spread_peaks.csv`, `verify/paper_surveys.csv`).

- *Separate check, the paper's surveys.* All 1,200 surveys and the real children: no verdict differed. The 200 surveys of the two new models: one verdict differed, and 6 of 800 scores by more than 0.01.
- *Separate check, 1,200 new surveys.* Passes of 100, paper and new: four simple 100 and 100, eight simple 81 and 82, linked 31 and 23, second solution 76 and 77, three dimensions 61 and 64, with extra pairs 55 and 46, four dimensions 58 and 51, combined 58 and 56, and the four with many clusters 45 and 55, 33 and 37, 31 and 40, 42 and 25. One of the twelve pairs differs at 0.05 (the last, p = 0.01), as the reading allowed for chance. The paper keeps its own numbers.
- *Peaks.* As planned, the four models with an uneven spread are renamed "many small clusters" and leave the ranges for models without subtypes.
- *Smooth dimensions.* Noise carries 35% to 40% of the variance, and every density has one peak. Always four groups 50 and 51 of 100; planned analysis 9 and 4; stability rule with four groups 28 and 32; any number 30 and 26 of 50; course of the real survey 26 and 31. Comparison C: 0 of 100 for both (lowest 574 and 586, real 563), so both fail. D: 3 and 23 of 100. By the reading above the paper says that no model with a smooth spread resembled the children in all four comparisons, that the three that did place children in separate clusters, and that this does not make the four groups the subtypes. The range without subtypes becomes 50 to 61.
- *Corrected in the paper at the same time*, from the same five readers: the 0.16 across years counts against linked subtypes and against dimensions; in children with ADHD the stability rule chose five groups and no model matched; the pattern of Kang et al. appeared in 90 to 99 (not 98) of 100 samples without subtypes; the published score for children in Reetzke et al. is lower than expected under every model; merging the diagnoses is no longer called a good first step.
- The runs for the smooth models were made partly on a second computer. The first 15 surveys, run on both, agreed to within 0.05 in the BIC gap and 0.005 in the bunching score.

### 2026-12-29 (UTC): three analyses for the restructured paper, written before the runs

Chris Reger decided to restructure the paper around one claim: how much a replication shows depends on the analysis, and simulation can show how much beforehand. Five readers asked for the following (`scripts/55_size_advice_adhd.py`).

*1. Sample size.* Surveys of 500, 1,000, 2,000, 4,000 and 20,000 children of 2016 to 2024, with new children of 2025 in proportion (17%); 8,891 is on file. Ages and years are drawn from the real table (without repeats up to 4,000, with repeats at 20,000). 100 surveys for each size from six models: four simple, eight simple and linked subtypes; many small clusters with extra pairs on three dimensions; three dimensions; four dimensions with both additions (smooth). Always four groups and the planned analysis. Reading: shown as they are, in one figure. "Depends on sample size" is written only if the rate without subtypes moves by 15 points or more between sizes for both models without subtypes.

*2. The paper's advice, tried on surveys whose truth is known.* The advice: build models with and without subtypes from the data, simulate from them, and see how often the analysis passes. Twenty new surveys (numbers 300 to 319) are drawn from each of five models: four simple subtypes, linked subtypes, many small clusters with extra pairs on three dimensions, three dimensions, four dimensions with both additions. Each survey is treated as real. Three models with subtypes (four and eight simple, four linked) and two without (three dimensions, with and without extra pairs) are fitted to all its children of 2016 to 2024 together. The one with the lowest BIC of each kind is kept, 50 surveys are drawn from each for always four groups, and the first 20 also go through the planned analysis. Definitions, fixed now:

- *A pass counts as good evidence for subtypes* if at most 10% of the surveys from the kept model without subtypes pass and at least 50% of those from the kept model with subtypes do.
- *A failure counts as good evidence against them* if at least 90% of the surveys from the kept model with subtypes pass and at most 50% of those without.
- For each analysis and truth we count the verdicts "good evidence for" (survey passes, first rule met), "good evidence against" (survey fails, second rule met) and "undecided" (all else), and how often the kept model of the right kind has the lower BIC.

Readings. The advice misleads if "good evidence for" is reached in more than 1 of 20 surveys from either model without subtypes, or "good evidence against" in more than 1 of 20 from either model with subtypes; the paper then changes the advice. The advice is of use if it reaches the right verdict in at least 10 of 20 surveys for one truth at least; if it is always undecided, the paper says that it can only show that a replication is uninformative. Many small clusters have no right answer and are reported apart. The kept models cannot be right for linked subtypes in every detail, because the surveys come from models that differ between ages and years.

*3. Children with ADHD.* Three dimensions with both additions, smooth, as in step 54: 100 surveys with four groups, all children and merged, and 20 surveys for the two comparisons. The planned analysis on samples of the size of the autism sample goes from 25 to 100 surveys for the three models that had it, and is added for linked subtypes and the new model. Readings: the new model enters the range without subtypes whatever it shows. If it matches the children in both comparisons (at least one of 20 surveys as extreme on each side as the real children), the statement that no model matched is dropped.

*4. A looser check* (added the same evening, before it was run and before any result of 1 to 3 had been seen). Studies often compare the profiles of groups found in two samples by eye or by correlation. On the 100 surveys of every model and on the real children, four groups are formed in the children of 2016 to 2021 and in those of 2022 to 2024, and in those of 2016 to 2024 and of 2025. Groups are paired so that the sum of the correlations between their 18 rates is highest. The check is passed if every pair correlates at 0.90 or more in both comparisons; 0.80 and 0.95 are reported as well (`scripts/56_profile_check.py`). Reading: reported beside the four tests, whatever it shows.

Change for time only (2026-12-29 UTC, before any result of the entry had been looked at): 50 and not 100 surveys of 20,000 children from each model.

### 2026-12-29 (UTC): other clustering methods, and one published check, written before the runs

A search for earlier work (2026-12-28 and 29) found that the idea of comparing how often groups replicate with and without true groups is not new: Overall and Magee (1992) did it for hierarchical clustering with made-up populations, Dolnicar and Leisch (2010) for market segments, Aoki et al. (2021) for four diabetes subtypes without the comparison with subtypes, and Kumar and Yarlagadda (preprint, November 2026) for Alzheimer's subtypes. The paper will say so. Two additions follow (`scripts/57_other_methods.py`, `scripts/58_two_group_check.py`).

*1. k-means and hierarchical clustering.* The surveys are those already on file: 100 from each of the fourteen models, and the real children. k-means (scikit-learn, 20 random starts) and Ward's hierarchical clustering (SciPy), both on the 18 diagnoses as 0 and 1 with ordinary distances, without rescaling. Children who were not used to form the groups go to the group with the nearest mean. The four tests and the threshold of 0.65 are those of the paper. Three analyses for each method:

- *four*: four groups in every set of children;
- *once*: the number from 2 to 10 with the highest average silhouette width in all children of 2016 to 2024 (on the same 2,000 children drawn at random for every number), used for all tests;
- *each*: every set of children chooses its own number in that way, and a test is failed if the two numbers differ.

The silhouette cannot choose one group, so *once* and *each* always report groups. Readings, for *four* and each method: if at least 20 of 100 surveys pass in every model without subtypes (three and four dimensions, plain, with extra pairs or with both additions), the paper says that the problem is not special to latent class analysis; if at most 5 pass in every one of them while at least 50 pass in two or more of the models with subtypes, it says that a replication with that method would have counted for something here; otherwise the numbers are given without either statement. *Once* and *each* are reported beside these, whatever they show. Many small clusters and subtypes plus dimensions are reported apart, as before.

*2. A two-group check from a published study.* Mandelli et al. (2024) formed two groups of 615 autistic children from eight scores with k-means, found that the groups were predicted with 98% accuracy in held-out children, and rejected a single normal distribution (SigClust, p < 0.001). The data need an application to a restricted archive, and the paper prints no correlations, so this is a test of the *check* on made-up data and says nothing about their children. Data: 615 children, eight scores, two thirds for forming the groups and one third held out; k-means with two groups in each part; a nearest-neighbors classifier (15 neighbors) trained on the first part predicts the groups of the second; accuracy after matching labels. Without groups: one severity dimension that gives every pair of scores the same correlation (0.2, 0.4, 0.6, 0.8), with severity normal, skewed (chi-square with 4 degrees of freedom) or even (uniform). With groups: two groups of 40% and 60% that differ by 1, 1.5 or 2 standard deviations on every score, with scores unrelated within groups or correlated 0.4. 200 data sets each. SigClust: the share of 200 normal data sets with the same covariance whose cluster index is as low, significant below 0.05, on the first 50 data sets of each setting (fewer than the 10,000 of the study, for time). The number of groups is fixed at two; how the study chose two is not repeated. Readings: if some setting without groups reaches 98% in at least 20% of data sets, a published accuracy of 98% is by itself weak evidence, and the check would be worth running on the real scores; if none does, the paper leaves Mandelli et al. as related work only. The two checks together (98% and p < 0.05) are read in the same way.

Change to point 1, after the rows of the real children had been seen on two computers and before any simulated survey was run: with 20 random starts k-means gave different solutions with four groups on the two (across years 0.72 and 0.85). On the real children fewer than 1 start in 100 reaches the best solution. So 300 starts are used for four groups and 50 for every other number. The rows of the real children are run again.

Results of the two-group check (2026-12-29 UTC; `reports/tables/two_group_check.csv`). *Accuracy of 98% or more, of 200 data sets.* Without groups: 1%, 2%, 14% and 29% with normal severity (correlation 0.2, 0.4, 0.6, 0.8); 0%, 8%, 26% and 29% with skewed severity; 2%, 12%, 26% and 57% with even severity. With groups, scores unrelated or correlated 0.4 within groups: 7% and 14% (difference of 1 standard deviation), 90% and 24% (1.5), 100% and 52% (2). Five settings without groups reach 20%, so by the reading written before, 98% is by itself weak evidence and the check would be worth running on the real scores. *98% and p < 0.05 together, of 50.* Without groups: 0% to 4% with normal or skewed severity; 0%, 8%, 30% and 56% with even severity. With groups: 4% and 2%, 88% and 28%, 100% and 58%. By the same reading the two together are weak evidence too, but only where severity is spread evenly; the paper must say so. It says nothing about the children of that study, whose correlations and distributions are not printed.

### 2026-12-29 (UTC): strength, choice of method, a chance level, and the validation checklist

Chris Reger asked for these after reading Kumar and Yarlagadda (preprint, 2026) in full. Parts 1 and 2 were written before their runs; no k-means or hierarchical result of a simulated survey had been seen. Parts 3 and 4 use results already on file and are marked as exploratory.

*1. Strength* (`scripts/59_strength.py`). The preprint asked how distinct subtypes must be before its check finds them. The class project had such a curve for four simple subtypes with separately fitted models (`replication_calibration_types4_age-year_sep*.csv`: 0, 2, 12, 39, 65, 76, 80 and 96 of 100 surveys pass at 0.6, 0.7, 0.8, 0.85, 0.9, 0.925, 0.95 and 1 times the fitted distance). It is repeated with the paper's models and extended. Four simple subtypes at 0.6, 0.7, 0.8 and 0.9; four subtypes with linked diagnoses at 0.6, 0.8, 1.2 and 1.4; and three dimensions, no subtypes, with every slope at 0.6, 0.8, 1.2 and 1.4. Overall rates of the diagnoses are held where they were. 1 is on file. 100 surveys each for always four groups and the first 50 for the planned analysis. Readings: for each kind of subtype the paper gives the lowest strength tried at which at least 80 of 100 surveys pass, or says that none did. If at least 20 of 100 surveys pass at every strength of the dimensions from 0.8 to 1.2, the paper says that the pass rate without subtypes does not hang on the exact strength fitted; if not, it says how it changes. Models far from strength 1 do not resemble the children, and the paper says so.

*2. Choosing the method afterwards.* In the preprint, 37% of data sets without subtypes passed with one method and 79% with the best of three. With the runs of step 57 the same is counted here: surveys in which four groups pass all four tests with at least one of latent class analysis, k-means and Ward's method, on the same 100 surveys of each model. Reading: reported beside the rates of the single methods, whatever it shows.

*3. A chance level (exploratory).* The null hypothesis is that children differ only by degree, with their diagnoses related as they are. It is not one distribution but a family, so it is represented by the five models without subtypes. The statistic is the lowest of the four agreement scores with four groups. For each model, p = (b + 1) / (n + 1), where b of n surveys score at least as high as the real children; the highest p over the five models is the one to quote. Agreement above chance in the ordinary sense, where groups are unrelated and the adjusted Rand index is 0, is a different and much weaker null.

*4. The validation checklist (exploratory).* The seven strategies of Agelink van Rentergem et al. (2021), used in the class project (`docs/validation-checklist.md`), come back as a table: whether each was done, what the real children gave, and how often simulated surveys without and with subtypes gave the same, where that was run. Strategies that were not tried on simulated surveys say so.

Result of part 3 (2026-12-29 UTC). The lowest of the real children's four scores is 0.709. Of 100 surveys, 38 score at least as high under three dimensions, 28 with extra pairs, 35 under four dimensions, and 21 and 29 under three and four dimensions with both additions. So p runs from 0.22 to 0.39, and 0.39 is the one to quote. With subtypes the same is reached by 96 (four simple), 59 (eight simple), 17 and 49 (linked, best and second solution).

### 2026-12-29 (UTC): more surveys for the stability rule, before anything else

Chris Reger agreed to the restructured paper, whose leading result is that groups chosen by the stability rule also replicate in 48% to 74% of surveys without subtypes. That range rests on 50 surveys per model, so it is checked before the paper is rewritten (`scripts/60_more_stability_surveys.py`, `hpc/submit_step60.sh`). Surveys 100 to 249 of nine models, with the settings and seeds of step 45; run on one survey already on file for each of two models, the new program gave the same scores to four decimals. *Reading, from the new surveys alone and the five models without subtypes and with a single peak:* if the lowest of their five rates is 25% or more, the paper keeps this as its leading result; if it is under 25%, it does not, and the paper is planned again. The new rates replace the old ones in the paper until the final runs, whatever they are.

### 2026-12-29 (UTC): the final runs

Written while the surveys of the entry above were running and before any of their results had been read. The code is `scripts/61_final_runs.py`. The runs start after a public freeze of code and rules, planned for January 29, 2027; the freeze sets `SERIES` in the script to 2, so that no survey drawn while the code was tried out is used again. The settings of the three procedures (planned analysis, stability rule, four fixed groups) and the mark of 0.65 are those of steps 40 and 45. Numbers in the main text come from these runs. Anything older that stays is labelled "before the freeze". A change after the freeze is logged here with its date, and the run it touches is repeated in full.

*Words for evidence, everywhere in the paper.* A ratio is the pass rate with a kind of subtype divided by the pass rate without subtypes, and for a failure the same with the failure rates. 10 or more: strong. From 3 to under 10: some. Under 3: little. The mirror images (1/10, 1/3) count against subtypes. The denominator is the model without subtypes that makes the ratio weakest. Half a survey is added to every count. "Without subtypes" means the five models with a single peak; the models with many small clusters are given apart.

*Uncertain ratios* (added the same evening at Chris Reger's request, before any result of step 60 or of the final runs had been read). Every ratio is given with its 95% interval: from the log ratio with half a survey added to every count, and in A1 from resampling the refits, since the refit is the unit there. A word is used alone only if the whole interval lies in its category. Otherwise the text names the range, for example "some to strong". The cutoffs are the same at every sample size and in both populations. They are conventional. The ratio itself is expected to change with the number of children, and that is a result: in the pilot, with four fixed groups, a pass was about 9, 4 and 1.6 times as likely with four simple subtypes as without at 1,000, 2,000 and 8,891 children. In the advice test the scores and endings use the estimated ratio, as written below; the same scores with this rule are given beside them and decide nothing.

*A1. How often, in autism.* Eight generating models: five without subtypes (three and four dimensions; three dimensions with extra pairs; three and four dimensions with both additions) and three with (four simple, eight simple, four linked). Each is fitted again to 50 resamples of the real children, drawn with replacement within the four sets by age and survey years, with the pull toward the common model that was chosen for the original fit. 20 surveys are drawn from every refit. Linked subtypes get 100 resamples, because refits can land on either of two known solutions: a refit counts with the solution that it agrees with more on the real children, if that agreement is at least 0.65, and otherwise as "neither"; the rate over all 100 is given too. For each model and procedure: the mean rate, a 95% interval that treats the resample as the unit, and the spread of the true rate over refits after counting noise is subtracted. The rates of the original fits (step 60) stand beside them.

Reading. If the lowest of the five rates without subtypes under the stability rule is 25% or more, that rate leads the paper. If it is under 25%, the lead becomes the comparison of the procedures, whatever it shows, and the abstract says that the pilot had suggested more.

*A2. ADHD.* Samples of 8,891 and 1,505 children with ADHD, 17 diagnoses, five models (three and four dimensions; three dimensions with both additions; four simple; four linked): 1,000 surveys for the planned analysis and 300 of them for the stability rule. The real children: 100 samples of that size drawn without replacement, reported as a count without an interval, because the samples share children. Reading: the comparison is made for the three kinds of model without subtypes that both populations have. If in all three the 95% interval for ADHD lies above that for autism, the paper says that the same analysis at the same size means different things in the two populations. If not, it gives the numbers and does not say so.

*A3. Sample size.* 1,000 and 2,000 children, six models (three dimensions, plain and with extra pairs; four dimensions with both additions; four simple, eight simple, four linked), 300 surveys each, with four fixed groups, the stability rule, and the correlation of paired profiles across years and in new children (0.8, 0.9 and 0.95). Reading: the words above, for each kind of subtype apart.

*B. The table of checks*, on the surveys of A1, always with four groups. Code: `src/nsch_subtypes/hidden_outcome.py` and the part `refits` of step 61, written the same night. (1) A difference on an outside measure: parent-rated severity is drawn for every simulated child from an ordinal model fitted to the real children on the generating model's own hidden variable, which is the position on the dimensions or the subtype. Given first: the share of surveys in which severity differs between the four groups at least as much as in the real children. Second: the share with p < 0.05. (2) Replication: from A1. (3) Separation: the share of children assigned with at least 80% certainty (63% of the real children), and in how many surveys it is at least as high as in the real children.

Details fixed with the code. The difference in severity is the Kruskal-Wallis statistic divided by n - 1 (epsilon squared), over the children whose severity is known; simulated children lack it where the real child in the same place does (62 of 8,891). The ordinal model has one effect for each dimension or subtype and one set of cut points for all ages and years. It is fitted to the same resampled children as the refit it belongs to, with the model of the diagnoses held fixed. Severity therefore depends on the diagnoses only through the hidden variable. Real children: difference 0.18, 62.9% placed with at least 80% certainty. The models were tried on three surveys each to see that they run and that severity rises with the number of diagnoses as in the real children; the two checks on those surveys were not looked at.

*E. The advice test.* Can researchers estimate what their own replication is worth? The planned analysis only. Five truths. Inside the family that is fitted: four simple subtypes, four linked subtypes, three dimensions. Outside it: four dimensions with both additions, and subtypes that also differ by degree (the combined model). 100 surveys from each of the two truths without subtypes and 40 from each of the other three.

- *Each survey is treated as if it were real.* Four models are fitted to it: three dimensions, plain and with extra pairs, four simple and four linked subtypes, each with one model for all children and the four sets by age and years pulled toward it, as in the paper. The strengths of the pull are the paper's own and are not chosen again in every survey. 50 surveys are drawn from each fitted model (100 if the cluster is available; decided before the first run) and go through the planned analysis. They give an estimated ratio for passing and one for failing, for simple and for linked subtypes.
- *What the estimate is compared with.* No single truth fixes a ratio, since only one of the models can be true. The reference is what a researcher with endless children would find: the same four models are fitted once to a survey of about 200,000 children drawn from the truth, and 1,000 surveys of the usual size from each go through the planned analysis.
- *Scores.* Ratios are capped at 10 and 1/10. First: the share of surveys whose estimated ratio *for passing* is within a factor of two of the reference, counted in every survey whether it passed or not. The same for failing is reported apart, because it is easy: most of these surveys fail, and a failure has a ratio near 1 for linked subtypes. Second: what the survey's own result would have told the researcher. *Truth without subtypes:* strongly misleading if the ratio of the result is 10 or more for either kind, strongly right if it is 1/10 or less for both. *Simple or linked subtypes:* strongly misleading if 1/10 or less for that kind, strongly right if 10 or more for that kind. *Subtypes plus degree:* strongly misleading if 1/10 or less for both kinds, strongly right if 10 or more for either. Everything else is "some" or "little".
- *Endings.* (1) *Useful beyond the easy case:* strongly right in at least half the surveys of a truth other than four simple subtypes, and the upper 95% limit for strongly misleading under 20% in every truth. (2) *An honest gauge that usually says little:* not 1, but the estimate for passing is within a factor of two in at least 80% of surveys for every truth inside the family and 60% for every truth outside it, for both kinds of subtype, and the upper limit for strongly misleading is under 20% in every truth. (3) *Not to be relied on:* anything else. The second or third is expected. Counting noise alone puts some estimates outside a factor of two when 50 surveys are drawn, so the share expected from noise alone is given beside the result.

*Order if time runs short.* A1, A2, A3, B, E. Within E the truth "subtypes plus degree" goes first. Whatever was not run is named in the paper.

*Seen while the code was tried out* (`SERIES` 1): one survey of four simple subtypes at each of the two small sizes, one simulated and one real sample of children with ADHD, one survey of the advice test, and one refit of each model. The real sample failed the planned analysis and the stability rule. None of this changed a rule above.

### 2026-12-29 (UTC): result of the check of the stability rule

All 750 surveys of the five models without subtypes are done (`reports/tables/more_stability_surveys.csv`). Groups chosen by the stability rule replicated in 69, 86, 99, 81 and 78 of 150 surveys: three dimensions 46% (95% interval 38 to 54), four dimensions 57% (49 to 65), three dimensions with extra pairs 66% (58 to 73), and three and four dimensions with both additions 54% (46 to 62) and 52% (44 to 60). By the rule fixed beforehand, the lowest rate is 46% and therefore above 25%: the paper keeps this as its leading result. The range is 46% to 66%, against 48% to 74% in the 50 surveys of the pilot, and the new one is used from here on. The rule chose four or five groups in 697 of the 750 surveys. The four models with subtypes have not been run again yet; their rates still rest on the pilot.

### 2026-12-29 (UTC): the advice on surveys of known truth (step 55), now a pilot

All 100 surveys are done (`reports/tables/advice.csv`, `advice_verdicts.csv`). Read by the rules of step 55, which were fixed before the runs: the advice never misled (no "good evidence for" in 40 surveys without subtypes, no "good evidence against" in 40 with them), and it was not of use. Of 200 verdicts, 199 were "undecided" and one was "for", which was right (four simple subtypes, planned analysis). The run counts as the pilot of run E.

Two things seen in it, neither part of the rules:

- *Four simple subtypes stayed undecided too.* A model without subtypes that is fitted to such a survey copies the four groups well enough for its own surveys to pass: at the median 100% under both analyses. So the ratio that such a researcher would estimate is about 1. The large ratio that the paper gives for four simple subtypes uses models without subtypes fitted to the real children, and the text has to say so.
- *Which kind of model fits better was right every time.* The best model with subtypes had the lower BIC in all 40 surveys with subtypes, and the best model without them in all 40 surveys without (differences of 58 to 564 and 277 to 483). The correct kind of model was among those fitted, or close to it, which makes this easier than in practice. In the real children the comparison favours no subtypes by 254 (three dimensions with extra pairs against four linked subtypes, one model for all ages and years), a little below the 277 to 483 of the surveys without subtypes and far from those with them.

### 2026-12-29 (UTC): a comparison of fit added to run E

Added before the freeze at Chris Reger's yes, because of what the pilot showed (entry above). It is therefore not a planned question, and the paper says so. Every survey of run E already gets four models: four simple and four linked subtypes, and three dimensions, plain and with extra pairs. The BIC of each, as one model of all children, is now kept. The *difference* is the lowest BIC of the two models with subtypes minus the lowest of the two without. Above 0, no subtypes fit better.

- *First reading.* A comparison is right if the difference has the sign of the truth. The paper recommends it if it is right in at least 90% of surveys, with a lower 95% limit of at least 80%, in each of the four truths that have an answer: four simple and four linked subtypes, three dimensions, and four dimensions with both additions. If it fails in any, the paper names the truth and does not recommend it as a rule.
- *Second reading, the harder test.* The model of the kind that the survey was drawn from is taken out of the comparison, as if nobody had thought of it: four simple subtypes, four linked subtypes, or three dimensions without extra pairs, each for its own truth. For four dimensions with both additions the true model is never among the four. The shares right are given beside the first reading. If one of them is under 80%, the recommendation carries that warning.
- *Subtypes plus degree* has no right answer. The share of surveys in which each kind fits better is given.
- *The real children.* Their difference (254 in the pilot) is given with the range in each truth. It counts as typical of a truth if it lies between the 2.5th and 97.5th percentiles there. A better fit than the alternatives does not make a model true, and the paper says that too.

The endings of run E stay as they are and do not use this comparison. One warning is added to them: if the reference ratio lies between 1/2 and 2 for a truth, agreement within a factor of two is easy, and the paper says for which truths that is so. In the pilot the ratio estimated for four simple subtypes was about 1, because a model without subtypes copied the groups.

### 2026-12-29 (UTC): two more pilots, and the first draft in the new order

Both were run before the freeze with functions of `scripts/61_final_runs.py`, to fill the draft. They are pilots, and runs A2 and A3 replace them.

- *Severity and separation* (`reports/tables/pilot_checks.csv`, 100 saved surveys from each of nine models, always four groups; the real values are in `real_checks.csv`). The groups differed in severity at p < 0.05 in all 900 surveys. A difference as large as the real one (0.18) arose in 53% of surveys from three dimensions and 42% from four, in 0% to 3% from the three models with extra pairs, in 100% and 49% with four and eight simple subtypes, and in none with linked subtypes. Separation at least as good as the real one (63% of children placed with 80% certainty) was found in 75% to 98% of surveys without subtypes and 92% to 100% with them. In the table a kind of subtype with which a check was never passed gets no word for a pass.
- *Real children with ADHD at the size of the autism sample* (`reports/tables/adhd_real_planned.csv`, 60 random samples). 40 passed the planned analysis; BIC chose five groups in 48 and four in 12. The one sample seen while the code was tried out had failed.

The severity of a simulated child depends on the diagnoses only through the hidden variable. That none of the surveys with linked subtypes reached the real difference may come from this assumption as well as from the subtypes. The paper draws no conclusion about linked subtypes from it.

The paper was rewritten in the order that the panel agreed on. Numbers from pilots are blue in the draft (`\pilot` in `paper/main.tex`).

### 2026-12-29 (UTC): results of k-means and Ward's clustering (step 57)

All 14 models are done, 100 surveys each (`reports/tables/other_methods.csv`). Read by the rules written before the runs.

- *Four groups, k-means.* Without subtypes 55, 24, 18, 38 and 36 of 100 surveys pass (three dimensions; with extra pairs; with both additions; four dimensions; with both additions). The rule asked for at least 20 in every one. One model has 18, so the paper does not say that the problem is not special to latent class analysis; it gives the numbers. With subtypes: 100, 97, 36 and 34. The real children fail (0.63 and 0.61 in the two age tests).
- *Four groups, Ward.* No survey of any model passes, with or without subtypes, and the real children fail. The method does not find the same groups twice even with four simple subtypes, so its failure says nothing.
- *Once and each.* The silhouette width chooses two groups in at least 98 of 100 surveys of every model. With k-means the two groups pass in 98 to 100 of 100 surveys of every model, and in the real children (above 0.99 in all tests). When every set of children chooses its own number, 36 to 58 pass without subtypes; the real children fail because one set chose ten groups. With Ward none pass.
- *Best of three methods, chosen afterwards.* Four groups pass with at least one method in 59 to 78 of 100 surveys without subtypes, against 50 to 61 for latent class analysis alone.

Table and text are in Supplementary Section S4, with two sentences in the paper. These runs are not repeated after the freeze and are labelled so.


### 2026-12-29 (UTC): the stability rule in children with ADHD, a pilot before the runs

Chris Reger found the ADHD results buried, and they move forward in the paper. At the size of the autism sample only the planned analysis had been run there. So the stability rule is run too, with `part_adhd` and `part_adhd_real` of `scripts/61_final_runs.py` (`SERIES` 1): 50 surveys from each of six models of the children with ADHD (three and four dimensions, three dimensions with extra pairs and with both additions, four simple and four linked subtypes) and the first 50 random samples of the real children. The same runs give the planned analysis for extra pairs, which had not been run either. This is a pilot of run A2, which replaces it. A2 gains the model with extra pairs.

*Reading, written before the runs.* The paper says that groups chosen by the stability rule often replicate without subtypes in both populations if the rate is 25% or more in every model without subtypes, the bound used for autism. If it is under 25% in any, the rates are given without that sentence. The share of real samples that pass is given beside them, whatever it is.

The paper was rearranged the same day around the two populations, at Chris Reger's request. New is a figure of real and simulated children on two dimensions (`scripts/make_map_figure.py`). It is an illustration made after all results were known; the simulated surveys in it are the first of each series. The study's history is now one paragraph of the Methods, and the dated list stays in Supplementary Section S2.

### 2026-12-29 (UTC, evening): ADHD, first results of the pilot, and a third series

*Stability rule, 50 surveys a model.* Without subtypes 39 (three dimensions), 40 (four), 30 (extra pairs) and 39 (both additions) of 50 pass, 60% to 80%. All are above 25%, so by the rule above the paper says that groups chosen by the stability rule often replicate without subtypes in both populations. With subtypes 28 (four simple) and 25 (four linked) pass. Of the real samples 24 of 50 pass.

*BIC rule, the same surveys.* Without subtypes 36, 37, 30 and 33 of 50 pass, with subtypes 28 and 27, and 25 of 50 real samples. The earlier series of 100 surveys had 67, 71 and 43 of 100 for three dimensions, four dimensions and both additions, 50 and 45 with subtypes, and 40 of 60 real samples. Both additions differ by more than expected from chance (43% against 66%), and the real samples by 67% against 50%. The analysis code is the same function in both; the draws are different. So a third series is run with the code of the pilot: surveys 300 to 399 of all six models, BIC rule alone, and real samples 50 to 99 under both rules.

*Reading, written before the third series.* If its rate for both additions lies between the two earlier rates or within ten points of either, the difference is taken as chance. If not, the cause is looked for before anything is reported. In the first case all surveys on file are pooled for every model and for the real samples, whatever they show, and no series is left out.

*Result.* The third series gave 51 of 100 for both additions, between the earlier rates, so the difference is taken as chance and every survey is pooled. BIC rule: 170, 179 and 127 of 250 for three dimensions, four dimensions and both additions, 91 of 150 with extra pairs, 124 and 131 of 250 with four simple and four linked subtypes; 97 of 160 real samples pass. Stability rule: as above, and 60 of 100 real samples (`reports/tables/adhd_same_size.csv`, `adhd_planned.csv`, `adhd_real_planned.csv`).

*Strength (step 59), read by the rule of its entry.* Always four groups, of 100. Four simple subtypes: 0, 3, 41, 92 and 100 at 0.6, 0.7, 0.8, 0.9 and 1, so the lowest strength with at least 80 is 0.9. Four linked subtypes: 89, 78, 31, 12 and 81 at 0.6, 0.8, 1, 1.2 and 1.4. The lowest is 0.6, but the rate does not rise with strength, and the supplement says so. Three dimensions: 12, 42, 61, 70 and 75. All three from 0.8 to 1.2 are at least 20, so the paper says that the rate without subtypes does not hang on the exact strength fitted. The planned analysis on the first 50: 0, 2, 24 and 45 (simple, 0.6 to 0.9), 6, 2, 6 and 6 (linked), 4, 6, 2 and 3 (dimensions).

### 2026-12-29 (UTC, evening): six readers, and a test of the number of groups

*Six fresh simulated readers* (runs of an AI assistant) read the draft of commit d16a7a3 cold. All recommended major revision, none rejection, and none found a fatal problem. The pass mark, written before they started, was missed on one of its four points: several claims in the abstract were called unsupported by two or more. Four of them pointed out that the contrast between autism and ADHD under the BIC rule may come from the number of groups, since the rule chooses six to eight in autism and four or five in ADHD. In surveys without subtypes already on file the pass rate falls with the number chosen, in both conditions and under both rules (4 groups: 58% to 74%; 5: 38% to 53%; 6: 16% to 38%; 7: 8%; 8: 1%). There the rules chose the number, so this can only suggest it.

*The test* (`scripts/62_number_of_groups.py`, approved by Chris Reger). The number of groups is set, from 2 to 8, and the four tests follow with 20 random starts. 50 new surveys from each of 14 models for autism (five without subtypes, four with, four with many small clusters, and the combined model) and six for ADHD (four without, two with), all of the size of the autism sample. Also the real autistic children, and 50 random samples of that size from the real children with ADHD. Two surveys were run to measure the time; only the number of their rows was looked at.

*Readings, written before the runs.* "Without subtypes" means the models of that name, and a rate for a condition is the mean over its models.

1. The paper says that fewer groups replicate more easily without subtypes if, in both conditions, the rate at 4 groups is at least 20 points above the rate at 7, and this difference is positive in every model.
2. It says that a few broad groups replicate in most large samples without subtypes only for those numbers of groups at which the rate is at least 50% in both conditions. It names these numbers. If one between 2 and 4 is not among them, it says so.
3. It says that the number of groups accounts for most of the contrast between autism and ADHD if, over the four kinds of model that both have, the two conditions differ by less than 27 points on average over 4 to 7 groups. That is half of the contrast under the BIC rule. If not, it says that the number of groups is part of the reason or not the reason, whichever the figures show.
4. For subtypes, the pass rate and the ratio to the rate without subtypes are given at every number of groups, with the paper's words for evidence. Whether a pass at the number of subtypes that were built in says more than a pass at another number is described and not tested.

If reading 1 holds, the paper is rebuilt around the number of groups. If it does not, the contrast between the conditions is reported without a reason. This is a pilot; the final runs gain the same part.

*The children with ADHD described* (`scripts/63_describe_adhd.py`). The readers asked who these children are, what the five groups are that the stability rule chose, and how the models with and without subtypes fit them. The first two are descriptions. For the third, latent class models with 2 to 12 groups, four linked subtypes, three and four dimensions and three dimensions with extra pairs are fitted to both populations by the code of the trial with known truth. The paper reports which kind has the lower BIC in each population, whichever it is, and calls it exploratory. The rough earlier comparison for ADHD (eight groups against three dimensions) was known when this was written.

### 2026-12-29 (UTC, evening): published studies that looked for their groups again

At Chris Reger's request, a table of published studies is set beside the number of groups. It was collected while the runs were under way and before any of their results was seen. PubMed (four searches) and OpenAlex (12 wordings, about 390 titles) were searched on December 29, and the references of the paper were added. A study is listed if it sorted people with autism or ADHD, or a sample that includes them, by behavior, test scores, features or diagnoses, and says whether the same groups were found in other people, in a random half or in children held out. Studies of brain images, blood or genes are left out, and so are studies that only tested whether a classifier can repeat its own labels (Yue et al. 2022), that found again relations between diagnoses and not groups (Doshi-Velez et al. 2014, Aldinger et al. 2015), or that compared groups between children with and without a diagnosis in one sample. "Found again" is what the authors say. The file is `reports/tables/published_replications.csv`.

*What it can and cannot show.* It shows how many groups such studies report. It does not show that their groups are not subtypes, and, because studies whose groups were not found again are published less often, not how often replication succeeds. It is a list from a broad search by the assistant and no systematic review.

*Eight studies read as abstracts only, looked up again the same day at Chris Reger's request, still before any result of the test was seen.* Full texts or large parts were found for Lane et al. 2011, Mandelli et al. 2023 and Veatch et al. 2014. Lane et al. changes from "yes" to "partly": five groups fitted the new sample best. Veatch et al. stays "yes" for its two main groups, and the sample sizes are filled in. For Lerner et al. and Kang et al. the table now says that BIC was lowest at five in the second study. Severino et al. 2026, Robin et al. 2008, Rasmussen et al. 2002 (two papers) and Neuman et al. 1999 remain abstracts.

*Three more read in full, from PDFs supplied by Chris Reger, before any result of the test was seen.* Rasmussen et al. 2002b set the number of groups at eight in both samples, and the eight did not replicate well. Rasmussen et al. 2002a had 4,036 twins in the first sample. It also describes Neuman et al. 1999: six groups, four of them alike in the samples. That study therefore changes from "yes" to "partly". Severino et al. 2026 held out 33% of the children and adults. Neuman et al. 1999 and Robin et al. 2008 remain abstracts.

*A claim of the paper corrected on the way.* All full texts at hand were searched for comparisons with data without groups. Litman et al. 2025, Lombardo et al. 2016 and Karalunas et al. 2026 compared their replication with shuffled data, shuffled labels or random groups. The introduction now says so, and limits its claim to replication among children who differ only by degree.

*Neuman et al. 1999 read in full, from a PDF supplied by Chris Reger, before any result of the test was seen.* It confirms the entry made from the description in Rasmussen et al. 2002a: six groups in each sample, four alike in all three, a fifth in the two samples from families at risk, and so "partly". Solutions with seven or more groups added only small groups that came and went. One study, Robin et al. 2008, remains an abstract.


### 2026-12-29 (UTC, evening): do groups pass a shuffle test without subtypes?

Litman et al. 2025 supported the replication of their four autism classes with two comparisons: with shuffled class labels in the second sample, and with models trained on shuffled data. The introduction says that children who differ only by degree would be expected to do better than shuffled data too. That was reasoning. This test (`scripts/64_shuffle_test.py`, approved by Chris Reger) checks it.

*What is done.* The first 20 surveys of step 62 from each of 13 models: for autism five without subtypes and four simple and four linked subtypes, for ADHD four without and the same two with. Also the real autistic children and the first 20 random samples of the real children with ADHD. Four groups are fitted to the first children with 20 random starts and used to sort the new ones. The result is the correlation of the groups' profiles in the two samples, over groups and conditions. It is compared with 999 shuffles of the new children's labels, and with 19 fits to first children among whom every condition was shuffled by itself. A survey passes a comparison if p is 0.05 or less, which for the refits means that the result is above all 19. Nineteen and not 99 were chosen for their cost, after two surveys were timed; their scores were not printed.

*How it differs from the published test.* The published study used 239 features (108 in the replication), a mixture model for several kinds of data, and the correlation over seven groups of features. Here there are 17 or 18 diagnoses, latent class analysis, and the correlation over single diagnoses. So the paper speaks of a shuffle test of this kind, and draws no conclusion about the published classes.

*Known before the runs.* Nothing about the outcome. It could go either way: groups fitted to shuffled data are still made of the diagnoses themselves, so their profiles may also be alike in new children, and then few surveys would pass.

*Readings, written before the runs.*

1. The paper says that a shuffle test does not tell subtypes from differences of degree if, in both conditions, at least 80% of the surveys of every model without subtypes pass both comparisons.
2. If the mean over the models without subtypes is under 50% in either condition for the comparison with shuffled data, the sentence in the introduction that such children would be expected to do better is taken out, and the paper says that this comparison gives some protection.
3. Otherwise the rates are given, model by model in the supplement, without either sentence as a general claim.
4. For subtypes the rate and the ratio to the rate without are given, with the paper's words for evidence.
5. The same comparison for the agreement score of the paper is described beside it and decides nothing. So are the real children.

This is a check made after most results were known, and the paper labels it so.

*Robin et al. 2008 read in full, from a PDF supplied by Chris Reger, before any result of the test was seen.* The entry stays: three groups in each random half, two of them alike. The third had 39 adults in one half and 14 in the other. Solutions with four and five groups were set aside because a group would have been very small.

### 2026-12-29 (UTC, evening): a wider search for published studies

Chris Reger asked whether more papers would help and whether the search could be a little wider. The weak place of the table is that only three studies report more than five groups, all from one group of authors. The rules below were written before the wider search, and before any result of the test of the number of groups was seen.

*Wider in one way only.* Children and adolescents with any mental health or developmental condition, or its symptoms, and not only autism and ADHD. Everything else stays: they are sorted by behavior, symptoms, test scores or diagnoses, and the study says whether the same groups were found in other people, in a random half or in children held out. Most of those sorted are under 18.

*Left out,* besides brain images, blood and genes: groups defined by change over time; groups by substance use, parenting, adversity, or physical illness; the same children at two ages; two parts of one sample split by sex, age or diagnosis; and studies that only tested whether a classifier can repeat its own labels.

*The search is by topic and never by the number of groups.* Every study found that meets the rules is listed, whatever it reports. The number of groups is the authors' final choice. "Found again" is what the authors say, read in the full text where it can be opened. If the first and second samples differ in number, the first is taken and the entry says so.

*What is reported.* The share of studies whose groups were all found again, for two to four, five, and more than five groups, first with all studies and then without the studies that share authors with another in the same band. No test is made. If the pattern of the first table does not hold in the wider one, the supplement says so.

*Result of the wider search, before any result of the test was seen.* 26 studies were added, 22 on other conditions and four on autism or ADHD that the first search had missed (Eaves et al. 1994, Hudziak et al. 1999, Dajani et al. 2016 with Baez et al. 2020, Krakowski et al. 2022). The table now has 53. All groups were found again in 29 of 35 studies with two to four groups, 4 of 4 with five, and 4 of 10 with more. Without studies that share authors with another in the same band: 16 of 22, 4 of 4 and 4 of 7. The first table had 16 of 21, 3 of 3 and 0 of 3. So the direction holds and the contrast is weaker than the first table suggested, and the supplement says so.

*Left out after reading, with the reason.* Two parts of one sample split by age, sex or diagnosis: Fisk and Rourke 1979, van Weerdenburg et al. 2006, Lambek et al. 2018. Resemblance to groups in the literature only: Kamphaus et al. 1997 and 1999, Acosta et al. 2008. Stability only across methods or in the same children: a 2006 study of ability and achievement subtypes, Brand et al. 1996 (the abstract does not say how the eight groups were reproduced), Beg et al. 2007. Most people are adults or their ages are not given: Darrow et al. 2017, Grados et al. 2008 (three classes, virtually identical in two sets of siblings). Brain images: Lichenstein et al. 2022. A classifier's labels only: a 1996 study of incarcerated delinquents. Only the dimensions were looked for again: Giannitelli et al. 2020. No abstract to judge by: Ribeiro da Silva et al. 2018.

*Most of the added studies were read as abstracts*, and one of the eight abstracts checked earlier in full had said more than the paper did. The counts can change when they are read.

*Four of the studies with six or more groups read in full, from PDFs supplied by Chris Reger, before any result of the test was seen.* One changes from "yes" to "partly", one keeps "partly" with another number, one keeps "yes", and one is taken out.

- Gdowski et al. 1985: 15 groups were looked for in each half and 11 were alike. The entry had 12, the number that Saunders et al. took over. It stays "partly".
- Lessing et al. 1982: eight types in each of three samples, seven alike in at least two and one in all three. The authors call the replicability moderate. The entry had seven groups and "yes"; it is now eight and "partly".
- Kamphaus et al. 2003: ten groups, chosen from 5 to 11 by how clear they were, replicated in both random halves. "Yes" stays.
- Holcomb et al. 1987: the second half was sorted by the groups of the first and a classifier repeated that sorting in 93%. By the rules written before the search (no study that only tested whether a classifier can repeat its own labels) it is taken out. This favors the pattern that the paper would like to see, so the supplement says that it was taken out and what the count would be with it.
- For Thompson et al. 1989 a later paper of the authors was supplied (1992). It says that the six groups replicated across parts of the sample. The entry stays "yes", read as an abstract. It also names Curry and Thompson 1982, "a replicated cluster analysis" with four groups in children with developmental disabilities. PubMed has no abstract, so it is not entered. Neither is Edelbrock and Achenbach 1980, whose abstract says that the groups are reliable but not in whom.

The rule that took Holcomb et al. out was applied to all studies with fewer groups too; in each, the second sample was grouped anew. Now 29 of 35, 4 of 4 and 2 of 9, and without shared authors 16 of 22, 4 of 4 and 2 of 6.

### 2026-12-29 (UTC, 21:34): result of the test of the number of groups

All 7,357 rows are in, with no failed fit. The rates were computed twice, by `scripts/make_groups_displays.py` and directly from the saved files, and agree. The readings are those written before the runs.

Mean pass rate without subtypes, %:

| Groups | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|
| Autism | 100 | 33 | 59 | 60 | 21 | 10 | 2 |
| ADHD | 88 | 80 | 62 | 38 | 20 | 10 | 4 |

1. *Holds.* The rate at 4 groups is above the rate at 7 by 49 points in autism and 51 in ADHD, and by 30 to 74 points in the nine models. The paper says that fewer groups replicate more easily without subtypes.
2. *Holds for two and four groups only.* Three groups are not among them, because in autism they passed in 33% (6% to 72% by model). Five are not, because in ADHD they passed in 38%. So the paper says "two or four groups" and not "a few broad groups", and it says that the fall is not even from one number to the next.
3. *Holds.* Over the four kinds of model that both conditions have, the rates at 4 to 7 groups differ by 7.5 points on average, against the limit of 27. The largest difference is at five groups, 25 points higher in autism. The paper says that the number of groups accounts for most of the contrast between the conditions under the BIC rule.
4. *For subtypes.* The ratio to the rate without subtypes was near 1 at most numbers. The clear exception is eight simple subtypes looked for as eight groups: 70% against 2% (ratio 14, interval 4.2 to 48, some to strong evidence), and 60% against 10% at seven (4.1, 2.0 to 8.2, little to some). Four simple subtypes looked for as four groups passed in all 50 surveys in autism (1.3, 1.1 to 1.5) and in 64% in ADHD (1.0, 0.7 to 1.3): little evidence. Linked subtypes gave little evidence at their own number in both conditions. In ADHD the mean over models at five groups was lower with subtypes (23%) than without (38%).

The real autistic children passed with two and four groups and with no other number. The samples of the real children with ADHD passed in 86, 80, 64, 58, 16, 10 and 6%. At five groups this is above every model without subtypes (32% to 46%). That was not a question of the plan and is described only.

By the plan the paper is rebuilt around the number of groups. This is a pilot; the final runs repeat it with new surveys.

### 2026-12-29 (UTC, 22:00): why three groups fail in autism, and what theory expects

Chris Reger asked both questions after the result was known, so this is exploratory.

*Two rival solutions* (`scripts/65_rival_solutions.py`, `reports/tables/rival_solutions.csv`). At three groups the agreement in autism is either about 0.3 to 0.6 or about 0.8 to 1.0, with little between. In a very large survey from each of the five models, and in the real children, two different solutions with three groups fit almost equally well (agreement between them 0.38 to 0.47). Both have a developmental group and a group with few other diagnoses. The third group is either mostly mental health diagnoses or both kinds together. For 8,891 children the better one leads by 249, 219, 84, 30 and 9 points of log-likelihood in the five models, and the pass rates are 72, 58, 18, 10 and 6%, in the same order. The lead varies by about 65 points between samples. In the real children it is 57. In ADHD no rival was found at three groups in any of the four models. With four groups both third groups have a place, and no rival was found in either condition.

*A prediction, written before it was run.* Ben-David et al. (2006) prove for methods that place centers that groups are stable in large samples whenever one solution is best, whether or not the data have clusters. If the same holds for latent classes here, failures without subtypes come from samples that are too small to settle between solutions, and pass rates should rise with the number of children, also at six and seven groups. Two models for autism (three dimensions, with and without extra pairs), 3, 6 and 7 groups, 10 surveys each with 4 and 12 times the children. The prediction fails if the rate at 12 times, over all six settings, is not at least 20 points above the rate at the size of the autism sample. It is reported whichever way it falls.

*Result: the prediction holds.* Over the six settings, 21% passed at the size of the autism sample, 50% with 4 times and 60% with 12 times the children (39 points more; at least 20 were needed). With 12 times the children and three dimensions, 3, 6 and 7 groups passed in 100, 70 and 80% (58, 18 and 4% at the usual size). With extra pairs, six groups rose from 18 to 100% and seven stayed at 10%. Ten surveys per setting, so each rate is rough.

*One setting went the other way.* With extra pairs, three groups fell from 18% to none. The tests across years and in new children agreed almost fully (0.94 and 0.97), and only the test at ages 6 to 11 failed, with an agreement of 0.44, the agreement between the two rival solutions (0.45). In that model the younger children favor the other solution, because diagnoses change with age. The theorem is about samples from one population. The age tests compare two, and more children do not help if their best solutions differ.

*What theory does not give.* The theorem is proved for methods that place centers and for spectral clustering, not for latent classes, and it says what happens as samples grow. It does not predict the rates at a given size, which only the simulations show.

### 2026-12-29 (UTC, 22:45): result of the shuffle test

All 43 parts ran, none failed (281 rows). In every model, with and without subtypes, in both conditions, all 20 surveys passed both comparisons (p of 0.05 or less against shuffled labels and against fits to shuffled data). The profiles of the groups correlated 0.99 or more between the two samples in every model; fits to shuffled data gave about 0.70 to 0.77 on average and at most about 0.95. The real autistic children and all 20 samples of real children with ADHD passed too.

By reading 1 the paper may say that a shuffle test of this kind does not tell subtypes from differences of degree: it was passed by every survey without subtypes. The sentence in the introduction stays (reading 2 does not apply). The agreement score, described only: above all 19 shuffled fits in 70% to 100% of surveys, with no pattern by kind of model. As planned, no conclusion is drawn about the published classes, whose data and method differ.

### 2026-12-29 (UTC, 22:50): the design is under review; the rebuild waits

Chris Reger asked whether a better study could be designed from what has been learned, and asked for the panel. Seven simulated readers (runs of an AI assistant) each proposed a design independently. Their reports are kept outside the repository. No text of the paper has been changed since the result of the test of the number of groups. Points they raised about the pilots, to check before any of these numbers is used: the evidence ratios need their denominator stated; the ratio of 14 rests on very few passes without subtypes; the larger-survey result has 10 surveys per setting; ties at three groups and failures at six to eight groups could come from too few random starts (20); "accounts for most of the contrast" hides a gap of 47 points at three groups, which the fixed reading did not cover (it averaged four to seven).

*Check of random starts (2026-12-29, 23:15 UTC, exploratory).* The same simulated surveys of step 62 were fitted with 20 and with 200 random starts: three dimensions (surveys 0 to 3; 3, 6 and 7 groups) and three dimensions with extra pairs (surveys 0 to 7; 3 and 6 groups), 26 fits in all before the time ran out. In every one the 200 starts found the same solution with the same log-likelihood, and all four tests gave the same verdict. So in these settings the failures at three, six and seven groups do not come from too few starts. Eight groups and the other models were not checked.

### 2026-12-29 (UTC, 23:40): a new design, and a first scoping count

*Design.* After three rounds with seven simulated readers, Chris Reger decided on one paper: a calibrated audit of published subtype replications (simulation, review, validation), with authors sent their rows on a fixed three-week clock. The current draft is not submitted separately. The design is kept in a Claude document outside the repository until its protocol is written here. Nothing in this entry is a result of the paper.

*Scoping count for a possible second strand* (language, reading and cognitive profiles of autistic children). One PubMed search on December 29 (autism; language, reading, cognitive, literacy or verbal; a mixture or cluster method; profiles, subgroups, subtypes or phenotypes; 2010 on) gave 128 records. Their abstracts were searched by pattern for any sign of a second sample, a split or a stability check, and the 22 hits were read. Abstracts only, one database, no second reader. Three or four describe groups formed again in other children or a split (a training and validation sample for language clusters; a split-half check among minimally speaking youth, a preprint; one study that says it replicated three language profiles reported earlier). One more followed the same children over time, which the rules exclude. The readers' rule was at least 10 to 12 such studies for an equal strand. On this first look the strand falls short, so profile studies stay a named group. A fuller count with PsycINFO and full texts is still to be done before the protocol is posted.

### 2026-12-29 (UTC, 23:59): a leaner design, the rule for borrowed lists, and a first count

*Why.* Chris Reger did not want the plan to depend on a co-author's lab or on many hours of a second person. Seven simulated readers rated five paths; all chose an audit of studies listed by published systematic reviews (no search or screening of our own), with the simulation and validation parts unchanged, and with a fall-back to a paper without an audit if fewer than eight studies can be calibrated.

*Rule for a borrowed list, written after reading five candidate reviews in full or in abstract, which the paper must say.* A review is borrowed only if it was a systematic review whose stated aim included whether the groups replicate or are valid, and it records this for every study. Passing: Agelink van Rentergem et al. 2021 (autism; not yet opened for this purpose) and Petersen et al. 2019 (latent class studies of mental health in children of the general population; 23 studies, search to December 2017; read in full). Not passing: Krakowski et al. 2021 (eight studies, three with classes, nothing on replication, one screener); Kim et al. 2025 (25 studies, nothing recorded on replication, a scoping review without appraisal); Bennett et al. 2025 (13 studies of adolescents, searches to June 2024, preregistered; its aim is to describe profiles, and it notes only in passing that two studies used hold-out samples). Bennett et al. is the closest call. It is used as a labelled side set: its count of 2 of 13 and its two hold-out studies on the map, without calibration.

*First count in Petersen et al. 2019, from its Table 1 only, by one reader (an AI assistant), not yet checked against the studies.* By the review's own words 16 of 23 studies ran the analysis in more than one sample. Sorted by the kind of second sample: none describes a fresh sample of the same kind or a random split; about nine compare separate children split by sex, age band, rater or referral (for example Hudziak et al. 1999 and Wadsworth et al. 2001, already in our table); about eight compare the same children at two times; five to seven have no second analysis. Our rules so far left out splits by sex or age and the same children at two ages. Under them this list gives no study to calibrate. Whether a check across sexes or age bands can be calibrated as its own kind (as a random split of the same sizes, which gives the rate if the two parts did not differ) is an open design decision.

### 2026-12-30 (UTC, 00:20): count in the autism review, and the panel on checks across sexes and ages

*Agelink van Rentergem et al. 2021, read from the PDF supplied by Chris Reger (text of all 22 pages; its Table A parsed by script, 154 of 156 rows recognised, by one reader, an AI assistant).* Fourteen articles are coded "Independent": Brown 2004, Chen 2019, Cohen 2017, Duffy and Als 2019, Kim 2019, Kushki 2019, Lewis 2007a, Lingren 2016, Lombardo 2016, Obafemi-Ajayi 2015, Uljarevic 2020, Vaidya 2020, Veatch 2014, Wei 2015. Three formed groups from EEG, cortical measures or facial features and are outside our scope. Of the other eleven, one compares 20 children with 17 adults, and one uses community detection, which the simulation does not cover. That leaves about nine that might be calibrated (four by hierarchical clustering, which the simulation must then cover in the main text): to be confirmed from each paper, which has not been opened for this. The review's search ends in June 2020. Lombardo 2016, Vaidya 2020 and Veatch 2014 are already in our table.

*Checks across sexes or age bands.* All seven simulated readers said yes to calibrating them as their own kind, never called replication and never pooled with checks in a fresh sample. Their conditions: the rule for a pass is written from each study's published class tables before any simulation, with a lenient and a strict version where the authors' verdict was informal; the result is called the pass rate under one population without subtypes, not an upper limit, because informal verdicts, classes that are only levels of severity, three to five items, a number of classes chosen with the other part in view, and selective reporting can all make the true rate higher; several models without subtypes are used and a band reported; it must be confirmed that the age bands hold different children. Studies of the same children at two times are counted and marked, not calibrated. The paper may say how many of the 23 used a fresh sample or a random split (none, by the review's table; to be confirmed in the papers) and how often each check would pass without subtypes; it may not call any study's classes unreal or give a rate for the literature. Their forecasts for this path fell by two to five points, to 47% to 54%.

*The autism list, first look in the studies themselves (2026-12-30 UTC, one reader, an AI assistant).* Read in full text: Cohen et al. 2017 (the clustering was repeated in each of two schools, 106 pupils in all), Lingren et al. 2016 (k-means on diagnosis codes at each of three hospitals), Uljarevic et al. 2020 (a random split into two samples of about 13,000; latent class models with one to eight classes in both), Chen et al. 2019 (10,000 subsamples of 80% of the same 114 children, so a stability check within one sample and not other children). Lombardo et al. 2016 and Veatch et al. 2014 had been read before (a new sample grouped again). So five of the nine have a fresh sample or a split, one has resampling only, and three are still to be read (Wei et al. 2015, Brown et al. 2004, Kim et al. 2019). Lingren et al. used 100 to 200 codes, more items than the planned simulation covers.
