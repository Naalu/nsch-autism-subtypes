"""Checks of the shuffle test (step 64) on made-up children."""

import importlib
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
step64 = importlib.import_module("64_shuffle_test")


def test_profiles_are_differences_from_all_children():
    X = np.array([[1, 0], [1, 0], [0, 1], [0, 0]], dtype=float)
    found = step64.profile(X, np.array([0, 0, 1, 1]), k=3)
    assert np.allclose(found, [[0.5, -0.25], [-0.5, 0.25], [0, 0]])


def test_the_real_result_counts_as_a_shuffle():
    assert step64.share_at_least(0.9, np.full(19, 0.1)) == 1 / 20
    assert step64.share_at_least(0.1, np.full(19, 0.9)) == 1
    assert step64.alike(np.zeros((2, 2)), np.ones((2, 2))) == 0


def test_clear_groups_beat_both_kinds_of_shuffle():
    rng = np.random.default_rng(1)
    rates = np.full((4, 12), 0.05)
    for g in range(4):
        rates[g, 3 * g : 3 * g + 3] = 0.9
    first, new = ((rng.random((n, 12)) < rates[rng.integers(0, 4, n)]).astype(float) for n in (1500, 600))
    out = step64.shuffle_tests(first, new, seed=3, shuffles=99, refits=19, starts=5)
    assert out["agreement"] > 0.9 and out["correlation"] > 0.95
    assert out["p_labels"] <= 0.05 and out["p_data"] <= 0.05 and out["p_agreement"] <= 0.05
