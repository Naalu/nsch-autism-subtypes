# Check the main result yourself

The paper's main claim: four groups of autistic children replicate in the survey, but they would often replicate even if there were no subtypes. In the paper, four groups passed all four replication tests in 31 to 61 of every 100 simulated surveys that contained no subtypes.

There are three ways to check that, from one minute to a few hours. None needs a download beyond this repository, and none needs the models to be fitted again: the twelve fitted models are saved in `models/`.

## 1. The quick check (about a minute)

```bash
git clone https://github.com/Naalu/nsch-autism-subtypes
cd nsch-autism-subtypes
pip install numpy pandas pyarrow
python verify/check.py
```

Or open [`verify.ipynb`](verify.ipynb) in [Google Colab](https://colab.research.google.com/github/Naalu/nsch-autism-subtypes/blob/main/verify/verify.ipynb) and choose Run all; nothing has to be installed.

This sorts the real children and 5 simulated surveys from each model, and compares every score with the one in the paper. `check.py` is one file of about 250 lines. It uses none of the project's own code: the drawing of children, the sorting, the four tests and the agreement score are written again from scratch, so a mistake in the main code would show up as a difference.

**What you should see.** For every model, the same number of surveys pass here as in the paper, the typical difference is 0.000, and few or no verdicts differ. Two programs can settle on slightly different groups in a survey whose best answer is nearly a tie, so a few verdicts out of a hundred may differ. More than that, or a difference for the real children, would mean something is wrong: please open an issue.

## 2. All 100 surveys, or new ones (about 25 minutes each on two processor cores)

```bash
python verify/check.py --surveys 100               # the 1,200 surveys of the paper
python verify/check.py --surveys 100 --new-seeds   # 1,200 other surveys from the same models
python verify/check.py --surveys 20 --planned      # also the planned analysis, where BIC chooses the number of groups
```

The second command asks whether the result depends on the random numbers that we happened to use. The paper's rates should lie inside, or close to, the intervals it prints. A run that is stopped goes on where it was. More cores make it faster.

## 3. The full rerun with the project's own code (roughly 16 to 30 hours of processor time: a few hours on eight cores)

```bash
uv sync
uv run python scripts/53_saved_models.py --part rerun --results results_check --jobs 8
```

This repeats every analysis in Figure 4 on the same surveys: always four groups, the planned analysis, and the stability rule, which is the slow part because it sorts resampled children hundreds of times. Add `--surveys 5` for a shorter run or `--models three_scales` for one model. At the end it says how many scores differ from the record. With the package versions in `uv.lock` none should.

To go on to the comparisons of Figure 5 and the other analyses without fitting the models again, restore them first: `uv run python scripts/53_saved_models.py --part restore --results results_cal`. Steps 44, 45, 48 and 51 then find them there.

## What is not covered

- **The fitting of the models.** The checks start from the saved models. To fit them again from the children, run the `make` parts of steps 44, 48 and 51, and `40_planned_procedure.py --part fit`; the main README lists the steps.
- **The comparisons with the real children (Figure 5)**, the other autism studies, and the children with ADHD. Their scripts are steps 46 to 52, and their plans and results are in `docs/`.
- `check.py` was written apart from the main code, but by the same AI assistant and for the same authors. It guards against slips in the code. It does not replace a reader who asks whether the design is right.

## Files

| File | What it holds |
|---|---|
| `check.py` | The separate check |
| `verify.ipynb` | The same in a notebook, with a figure |
| `models/*.json` | The twelve fitted models: shares, rates and slopes for each of four sets of children (by age and period). Nothing about single children |
| `paper_surveys.csv` | The scores of every survey behind Figure 4 |
