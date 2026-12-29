"""The separate check in verify/ draws exactly the surveys of the paper's own code and scores groups the same way."""

import importlib
import importlib.util
import json
import sys

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import adjusted_rand_score

from nsch_subtypes.lca_fast import fit_lca_fast

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("verify_check", ROOT / "verify" / "check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
NAMES = json.loads((ROOT / "verify" / "models" / "order.txt").read_text())


@pytest.mark.parametrize("name", NAMES)
def test_both_codes_draw_the_same_children(name):
    planned, saved = importlib.import_module("40_planned_procedure"), importlib.import_module("53_saved_models")
    cells = json.loads((ROOT / "verify" / "models" / f"{name}.json").read_text())["cells"]
    _, who = check.load_children()
    ours = check.draw_survey(cells, who, 7)
    models = {c: saved.from_plain(m) for c, m in enumerate(cells)}
    for new, base in ((False, 41_000), (True, 47_000)):
        part = ((who.year == 2025) == new).to_numpy()
        theirs = planned.draw(models, planned.cells_of(who[part]), 18, base + 13 * 7)
        assert np.array_equal(ours[part], theirs)


def test_agreement_score_is_the_adjusted_rand_index():
    rng = np.random.default_rng(0)
    a, b = rng.integers(0, 4, 500), rng.integers(0, 3, 500)
    assert check.agreement(a, b) == pytest.approx(adjusted_rand_score(a, b))
    assert check.agreement(a, a) == pytest.approx(1)


def test_both_codes_find_the_same_groups():
    X, who = check.load_children()
    old = X[(who.year < 2025).to_numpy()]
    fit = check.sort_children(old, 4, np.random.default_rng(1))
    theirs = fit_lca_fast(old, 4, n_starts=10, seed=0)
    assert fit[2] == pytest.approx(theirs.log_likelihood, abs=0.01)
    assert np.allclose(np.sort(fit[0]), np.sort(theirs.class_sizes), atol=1e-3)


def test_record_gives_the_counts_of_figure_4():
    record = pd.read_csv(ROOT / "verify" / "paper_surveys.csv")
    passed = (record.set_index("model")[[f"four {t}" for t in check.TESTS]] >= check.PASS).all(axis=1).groupby("model").sum()
    assert set(record.model) == {"real", *NAMES} and not record.isna().any().any()
    assert (record.groupby("model").size().drop("real") == 100).all()
    assert (passed.three_scales, passed.smooth_linked3, passed.smooth_linked4, passed.linked_groups) == (61, 50, 51, 31)
