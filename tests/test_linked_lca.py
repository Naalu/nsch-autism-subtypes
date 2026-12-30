"""The class model with linked items."""

import numpy as np
import pytest

from nsch_subtypes.latent_trait import fit_latent_trait  # noqa: F401  (import check: both families load together)
from nsch_subtypes.lca import fit_lca, simulate_classes
from nsch_subtypes.linked_lca import LinkedLCAResult, _design, fit_linked_lca, log_likelihood, simulate_linked

RATES = np.array([[0.8, 0.7, 0.6, 0.2, 0.3, 0.1], [0.15, 0.2, 0.1, 0.7, 0.6, 0.3]])


def linked_truth(link: float) -> LinkedLCAResult:
    main = np.log(RATES) - np.log1p(-RATES)
    main[:, :3] -= link / 2
    return LinkedLCAResult(np.array([0.45, 0.55]), main, np.full(3, link), [0, 1, 2], np.zeros((0, 2)), 0.0, 0, True)


def test_no_links_is_the_ordinary_model():
    """A block of one item has no link terms, so the two models are the same."""
    X = simulate_classes(np.array([0.4, 0.6]), RATES, 1500, seed=1)
    ours, plain = fit_linked_lca(X, 2, [0], n_starts=6), fit_lca(X, 2, n_starts=6)
    assert ours.log_likelihood == pytest.approx(plain.log_likelihood, abs=1e-2)
    assert ours.n_parameters == plain.n_parameters


def test_one_class_matches_the_block_margins():
    """With one class the block's rates and pairwise rates are the observed ones."""
    X = simulate_linked(linked_truth(1.5), 3000, seed=2)
    fit = fit_linked_lca(X, 1, [0, 1, 2])
    table = fit.block_table()[0]
    np.testing.assert_allclose(table @ _design(3), np.column_stack([X[:, :3], X[:, 0] * X[:, 1], X[:, 0] * X[:, 2], X[:, 1] * X[:, 2]]).mean(axis=0), atol=1e-4)


def test_recovers_links_and_rates():
    truth = linked_truth(1.5)
    X = simulate_linked(truth, 12000, seed=3)
    fit = fit_linked_lca(X, 2, [0, 1, 2], n_starts=8)
    order = np.argsort(-fit.condition_rates()[:, 0])
    np.testing.assert_allclose(fit.links, truth.links, atol=0.35)
    np.testing.assert_allclose(fit.condition_rates()[order], truth.condition_rates(), atol=0.05)
    assert fit.bic() < fit_lca(X, 2, n_starts=8).bic()


def test_scores_unseen_children_like_the_fit():
    X = simulate_linked(linked_truth(1.0), 800, seed=5)
    fit = fit_linked_lca(X, 2, [0, 1, 2], n_starts=4)
    assert log_likelihood(X, fit).sum() == pytest.approx(fit.log_likelihood, abs=1e-6)


def test_probabilities_sum_to_one():
    truth = linked_truth(2.0)
    np.testing.assert_allclose(truth.block_table().sum(axis=1), 1.0)
    assert simulate_linked(truth, 50, seed=0).shape == (50, 6)
