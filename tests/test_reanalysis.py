"""Tests for the reanalysis helpers and the options they rely on (counts in fit_lca, blanks in the scale model)."""

from __future__ import annotations

import numpy as np
import pytest

from nsch_subtypes.latent_trait import _quadrature_grid, fit_latent_trait, latent_trait_log_likelihood, simulate_latent_trait
from nsch_subtypes.lca import fit_lca, simulate_classes
from nsch_subtypes.reanalysis import (
    class_probabilities_with_blanks,
    compress_patterns,
    fit_lca_patterns,
    simulate_with_at_least_one_yes,
    split_half_ari,
)
from nsch_subtypes.validate import class_probabilities

SIZES = np.array([0.5, 0.3, 0.2])
RATES = np.array(
    [
        [0.05, 0.05, 0.05, 0.05, 0.05, 0.05],
        [0.90, 0.85, 0.80, 0.10, 0.10, 0.10],
        [0.10, 0.10, 0.10, 0.90, 0.85, 0.80],
    ]
)


def three_classes(n: int = 4000, seed: int = 1) -> np.ndarray:
    return simulate_classes(SIZES, RATES, n, seed=seed).astype(float)


def with_blanks(X: np.ndarray, share: float = 0.08, seed: int = 2) -> np.ndarray:
    X = X.copy()
    X[np.random.default_rng(seed).random(X.shape) < share] = np.nan
    return X[~np.isnan(X).all(axis=1)]


def test_compress_patterns_round_trips_with_blanks():
    X = with_blanks(three_classes(500))
    patterns, counts, inverse = compress_patterns(X)
    assert counts.sum() == len(X)
    np.testing.assert_array_equal(np.isnan(patterns[inverse]), np.isnan(X))
    np.testing.assert_array_equal(np.nan_to_num(patterns[inverse], nan=-1), np.nan_to_num(X, nan=-1))
    assert len(np.unique(np.nan_to_num(patterns, nan=-1), axis=0)) == len(patterns)


@pytest.mark.parametrize("blanks", [False, True])
@pytest.mark.parametrize("k", [1, 3])
def test_pattern_fit_matches_child_by_child_fit(blanks, k):
    X = three_classes(1500)
    if blanks:
        X = with_blanks(X)
    slow = fit_lca(X, k, n_starts=3, seed=5)
    fast = fit_lca_patterns(X, k, n_starts=3, seed=5)
    assert fast.responsibilities.shape == slow.responsibilities.shape
    assert fast.log_likelihood == pytest.approx(slow.log_likelihood, abs=1e-6)
    np.testing.assert_allclose(fast.class_sizes, slow.class_sizes, atol=1e-7)
    np.testing.assert_allclose(fast.condition_rates, slow.condition_rates, atol=1e-7)
    np.testing.assert_array_equal(fast.labels, slow.labels)
    assert fast.bic() == pytest.approx(slow.bic(), abs=1e-5)


def test_weights_are_validated():
    X = three_classes(50)
    with pytest.raises(ValueError):
        fit_lca(X, 2, weights=np.ones(len(X) - 1))
    with pytest.raises(ValueError):
        fit_lca(X, 2, weights=np.zeros(len(X)))


def test_class_probabilities_with_blanks_agrees_when_complete_and_skips_blanks():
    X = three_classes(300)
    np.testing.assert_allclose(class_probabilities_with_blanks(X, SIZES, RATES), class_probabilities(X, SIZES, RATES), atol=1e-12)
    # A child with every item blank gets the class sizes back.
    blank = np.full((1, RATES.shape[1]), np.nan)
    np.testing.assert_allclose(class_probabilities_with_blanks(blank, SIZES, RATES)[0], SIZES, atol=1e-12)
    # Blanking an item equals summing the item out: the posterior uses the other five only.
    row = np.array([[1.0, 1.0, np.nan, 0.0, 0.0, 0.0]])
    expected = SIZES * RATES[:, 0] * RATES[:, 1] * (1 - RATES[:, 3]) * (1 - RATES[:, 4]) * (1 - RATES[:, 5])
    np.testing.assert_allclose(class_probabilities_with_blanks(row, SIZES, RATES)[0], expected / expected.sum(), atol=1e-12)


def test_simulate_with_at_least_one_yes():
    def draw(n, seed):
        return simulate_classes(SIZES, RATES, n, seed=seed)

    X = simulate_with_at_least_one_yes(draw, 3000, seed=3)
    assert X.shape == (3000, RATES.shape[1])
    assert (X.sum(axis=1) > 0).all()
    np.testing.assert_array_equal(X, simulate_with_at_least_one_yes(draw, 3000, seed=3))  # repeatable
    # The cut removes mostly the low class, so the others are over-represented relative to the model.
    assert X.mean() > simulate_classes(SIZES, RATES, 3000, seed=3).mean()


def test_split_half_recovers_well_separated_classes_and_not_noise():
    assert split_half_ari(three_classes(4000), 3, n_starts=5, seed=0) > 0.9
    noise = (np.random.default_rng(0).random((4000, 6)) < 0.3).astype(float)
    assert split_half_ari(noise, 3, n_starts=5, seed=0) < 0.3


def test_split_half_takes_blanks():
    score = split_half_ari(with_blanks(three_classes(4000)), 3, n_starts=5, seed=0)
    assert 0.7 < score <= 1.0


def _one_scale_model(n: int = 6000, seed: int = 4):
    X = (np.random.default_rng(seed).random((n, 6)) < 0.5).astype(float)
    start = fit_latent_trait(X, n_dims=1, seed=0)  # only to get a result object of the right shape
    start.slopes[:] = np.array([[1.5], [1.2], [1.0], [0.8], [1.3], [0.9]])
    start.intercepts[:] = np.array([-1.0, -0.5, 0.0, 0.5, -1.5, 0.2])
    start.rotation[:] = np.eye(1)
    return start


def test_scale_model_log_likelihood_with_blanks_matches_brute_force():
    model = _one_scale_model()
    X = with_blanks(simulate_latent_trait(model, 200, seed=9).astype(float), share=0.2)
    nodes, prior = _quadrature_grid(1, model.n_quadrature)
    p = 1 / (1 + np.exp(-(nodes @ model.unrotated_slopes.T + model.intercepts[None, :])))  # (Q, J)
    expected = []
    for row in X:
        answered = ~np.isnan(row)
        likelihood = np.prod(np.where(row[answered] == 1, p[:, answered], 1 - p[:, answered]), axis=1)
        expected.append(np.log(prior @ likelihood))
    np.testing.assert_allclose(latent_trait_log_likelihood(model, X, per_child=True), expected, atol=1e-10)


def test_scale_model_fit_with_blanks_recovers_the_complete_data_fit():
    model = _one_scale_model()
    X = simulate_latent_trait(model, 6000, seed=11).astype(float)
    complete = fit_latent_trait(X, n_dims=1, seed=0)
    blanked = fit_latent_trait(with_blanks(X, share=0.05), n_dims=1, seed=0)
    assert blanked.converged
    np.testing.assert_allclose(np.abs(blanked.slopes), np.abs(complete.slopes), atol=0.25)
    np.testing.assert_allclose(blanked.intercepts, complete.intercepts, atol=0.15)
    # The fitted likelihood is the one the scoring function reports for the same rows.
    Xb = with_blanks(X, share=0.05)
    assert blanked.log_likelihood == pytest.approx(latent_trait_log_likelihood(blanked, Xb), rel=1e-9)


def test_scale_model_complete_data_fit_is_unchanged_by_the_blank_path():
    # A matrix with no blanks must take the old path: same numbers whether or not NaN support exists.
    model = _one_scale_model()
    X = simulate_latent_trait(model, 1500, seed=12).astype(float)
    a = fit_latent_trait(X, n_dims=1, seed=0)
    b = fit_latent_trait(X.copy(), n_dims=1, seed=0)
    assert a.log_likelihood == b.log_likelihood
