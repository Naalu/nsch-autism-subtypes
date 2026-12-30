"""Step 62 draws every survey from numbers of its own."""

import importlib
import sys

import numpy as np

from nsch_subtypes.config import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "scripts"))
step62 = importlib.import_module("62_number_of_groups")


def test_every_survey_has_seeds_of_its_own():
    seeds = np.sort([step62.seed_for(c, m, r) for c, models in step62.MODELS.items() for m in models for r in range(100)])
    assert np.diff(seeds).min() >= 100_000  # one survey uses up to 64,000 numbers from its seed on
    assert seeds[-1] + 100_000 < 10**9  # below those of step 61


def test_no_condition_lacks_either_kind_of_model():
    for models in step62.MODELS.values():
        assert set(models) & set(step62.WITH) and set(models) & set(step62.WITHOUT)
