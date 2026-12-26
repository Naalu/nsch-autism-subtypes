# Plan: published autism studies whose groups were found again in other children

Written 2026-12-26 (UTC) and committed before any survey below was simulated. Changes are logged at the end with a date and a reason.

## Why

The question was whether an existing study meets the same problem. The one reanalysis in the paper (Lew and Xian 2019, docs/reanalysis-plan.md) is not about autism, and its authors did not use replication as evidence. This plan asks, for autism studies that did: how often would the same finding appear if there were no subtypes?

## How the studies were chosen

PubMed, 2026-12-26, two searches: (1) autism or autistic in the title, "latent class(es)" and diagnoses, conditions, comorbid or co-occurring in the title or abstract, any year (26 records); (2) autism or autistic in the title and latent class analysis, latent profile analysis or mixture model(ing), with subgroups, subtypes, classes or profiles, from 2020 (93 records). With five more records from a search for latent class and replication, about 100 different records were screened on title and abstract by an artificial intelligence assistant, not by two people.

A study is eligible if it sorted autistic people and reported, as a result, that its groups were found again in other people: a new sample, or held-out halves of the same one. Three are:

- Kang, Lerner and Gadow 2022 (J Clin Child Adolesc Psychol 52:108-118, doi:10.1080/15374416.2022.2154217, PMC9921175). Four profiles of 514 autistic youth from parent and teacher ratings, "replicating" four profiles of 283 other youth (Lerner et al. 2017, J Child Psychol Psychiatry 58:829-839, doi:10.1111/jcpp.12730; abstract only so far).
- Reetzke et al. 2026 (preprint, doi:10.21203/rs.3.rs-11381780/v1, PMC13734265). Three groups of 4,682 minimally speaking autistic children and two of 1,135 adolescents; "high split-half agreement" (adjusted Rand index 0.84 and 0.93). The authors say that this check does not replace external validation.
- Litman et al. 2025 (Nat Genet, doi:10.1038/s41588-025-02224-z). 239 features; cannot be rebuilt from published numbers, and the data need permission. Not analyzed.

Left out: studies of factor mixtures in mixed samples of autistic and other children, studies of parents, studies of trajectories.

No raw data are used. Everything is simulated from the numbers that the papers print, so nothing here can say whether a study's groups are real.

## Kang et al. 2022

Published: latent profile models with 12, 19, 26, 33 and 40 parameters, as AIC and BIC imply (equal variances, unrelated ratings within a profile). Log-likelihood gains over one profile, from Table 1: 222.0, 305.3, 370.4 and 404.2 at two to five profiles. Entropy 0.80, 0.77, 0.77, 0.75. Four profiles: parent moderate and teacher high 26.5%, parent high and teacher low to moderate 18.1%, both low to moderate 34.2%, both high 21.2%.

- Without subtypes: six normal ratings, three by the parent and three by the teacher. A youth has a parent level and a teacher level, both matters of degree. Ratings by the same person correlate w; the two levels correlate so that ratings by different people correlate c. (w, c) are chosen on a grid (w 0.30 to 0.90, c 0 to 0.60) so that the mean gains of simulated samples of 514 are closest to the four published gains (least squares).
- With subtypes: four groups with the published shares, each high or low on the parent's three ratings and on the teacher's three, ratings unrelated within a group. One separation d, the same for parent and teacher, chosen in the same way.
- A model "matches the published fit" if all four published gains lie in the middle 90 of 100 simulated samples.
- 100 pairs of samples (283 and 514) from each model. Four profiles are fitted to each sample (50 starts). Recorded: (a) whether each sample gives the four combinations of parent high or low and teacher high or low (a profile is high if the mean of its three ratings is above the sample mean); (b) the adjusted Rand index between the two models when both sort the 514; pass at 0.65; (c) entropy and mean probability of the assigned profile, beside the published 0.77 and 0.82 to 0.92.

## Reetzke et al. 2026

Published: Table 1 gives, for each group, the number of youth at each level of spoken language (3), nonverbal cognition (3) and motor delays (0 to 4), and the mean and SD of a social interaction score (0 to 20).

- With subtypes: each youth is drawn from a published group, and the four measures are drawn separately from that group's column. The social score is a beta-binomial with the group's mean and SD (binomial if the SD is smaller).
- Without subtypes: the same totals at every level for all youth together, and one dimension: four normal variables that share one common factor, cut at the levels' totals. Loadings are chosen so that the correlations among the four scores are closest to those that the published groups imply. If a correlation is then off by more than 0.05, a second dimension is added, and both are reported.
- 100 samples from each model for each age group, at the published size. Each is sorted into three groups (children) or two (adolescents) by a mixture with one normal and three ordered measures, unrelated within a group. The authors used clustMD (model EVI); it is used here if it can be installed and is fast enough, otherwise a mixture with free level probabilities, and which one is stated.
- Recorded: (a) the authors' check as the paper describes it: a classifier trained on the full-sample groups of one random half sorts the other half, adjusted Rand index against the full-sample groups, mean of 10 splits; (b) a stricter check: models built separately in two random halves, both sorting the second half; pass at 0.65; (c) whether the groups are ordered from lower to higher skills on all four measures, as published.

## Readings, fixed now

For each study: if at most 10 of 100 samples without subtypes give the published result (Kang: the same four combinations in both samples; Reetzke: the stricter check passed), the paper says that the replication was good evidence for subtypes. If 50 or more do, it says that the replication was weak evidence. In between, it gives the number and says that the evidence is limited. The same figure for samples with subtypes is given beside it. If neither model matches the published fit of Kang et al., the paper says so and draws no conclusion from it. Results are reported whichever way they come out.

The wording stays about what the replication can show. It does not say that the authors were wrong or that their groups are not useful; Kang et al. also report that the profiles differ in IQ, age and schooling, which this plan does not test. Authors are not contacted before submission.

## Log of changes

- 2026-12-26, results. Kang et al.: without subtypes (w 0.55, c 0.20) all four published gains lie in the middle 90 of 100 samples; with four subtypes (d 1.9) three of the four do. The same four combinations appeared in both samples in 75 of 100 pairs without subtypes and 100 with. By the reading fixed above, the replication was weak evidence. By the agreement score 14 and 100 of 100 pairs passed. Not in the plan: the BIC still falls at five profiles, as published, in 100 of 100 samples without subtypes and 0 of 100 with.
- 2026-12-26, results. Reetzke et al.: one dimension reproduced every implied correlation within 0.01, so no second was added. The stricter check passed without subtypes in 28 of 100 samples of children (limited evidence) and 100 of 100 of adolescents (weak evidence), and in all samples with subtypes. The authors' own check, repeated, reached the published score in 100 and 90 of 100 samples without subtypes.
- 2026-12-26, change. clustMD took about one minute for each fit of the children, so the 100 samples were sorted by a mixture written for this purpose (`src/nsch_subtypes/mixture.py`), and ten samples of each kind were sorted by clustMD as a check (`scripts/47_clustmd_check.R`).
- 2026-12-26, addition, written before it was run. A referee-style reading of the draft pointed out that both studies were tested with simple subtypes only, although the paper's own advice asks for subtypes with linked measures too. Added, with everything else as above:
  - Kang et al.: the same four groups, but ratings by the same person also correlate within a group. The distance d (1.0 to 1.8 standard deviations, steps of 0.1; at least 1.0, so that the groups stay kinds) and the correlation (0.1 to 0.6, steps of 0.1) are chosen by the same least squares on the four published gains.
  - Reetzke et al.: the published groups, but the four measures share one normal factor within a group, so that the normal variables behind any two of them correlate 0.3. The preprint prints nothing that could set this number, so it is an assumption.
  - The readings above stay tied to the samples without subtypes. The new samples show whether data with subtypes would pass. They are reported whichever way they come out.
- 2026-12-26, change after a result was seen. In ten samples of children without subtypes, the preprint's own package (clustMD) passed the stricter check in 10 of 10, where the mixture written for this purpose passed it in 28 of 100. The study's own method is what the paper is about, so its package becomes the main analysis for Reetzke et al., with 30 samples from each of the three models and each age group (more would take many hours), and the other mixture goes to the supplement. The counts are given whatever they are.
- 2026-12-26, change for time only: 20 samples of children per model instead of 30 (samples 0 to 19), because one takes several minutes. The adolescents keep 30.
- 2026-12-26, results of the additions. Kang et al., linked subtypes (d 1.5, r 0.3; all four published gains in the middle 90): the same four combinations in both samples in 98 of 100 pairs, the stricter check passed in 53, BIC falling at five profiles in 84 (100 without subtypes, 0 with simple ones). Reetzke et al. with clustMD: see `reports/tables/published_reetzke_clustmd.csv` and Table 5 of the paper; with our mixture, linked subtypes passed the stricter check in 83 (children) and 99 (adolescents) of 100.
