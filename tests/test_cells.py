"""The scale models with links and the fits by cell, on simulated children only."""

import numpy as np
import pytest

from nsch_subtypes import class_cells, scale_links
from nsch_subtypes.latent_trait import fit_latent_trait
from nsch_subtypes.linked_lca import LinkedLCAResult, fit_linked_lca, log_likelihood, simulate_linked


def scale_model(links=True):
    rng = np.random.default_rng(3)
    block = [0, 1, 2] if links else []
    terms = np.array([1.2, 0.0, -0.8]) if links else np.zeros(0)
    return scale_links.ScaleModel(rng.uniform(0.4, 1.6, (7, 2)), rng.uniform(-1.5, 0.3, 7), terms, block, np.zeros(2), np.ones(2))


def class_model(block):
    rng = np.random.default_rng(5)
    m = len(block)
    return LinkedLCAResult(np.array([0.5, 0.3, 0.2]), rng.uniform(-2.5, 1.5, (3, 7)), np.full(m * (m - 1) // 2, 0.8), block, np.zeros((0, 3)), 0.0, 0, True)


def test_probabilities_over_all_patterns_sum_to_one():
    everyone = (np.arange(2**7)[:, None] >> np.arange(7)) & 1
    model = scale_model()
    model.mean, model.spread = np.array([0.4, -0.2]), np.array([1.3, 0.8])
    assert np.exp(scale_links.log_likelihood(everyone, model)).sum() == pytest.approx(1.0)


def test_gradient_matches_finite_differences():
    model = scale_model()
    rows, weights, _ = scale_links.patterns(scale_links.simulate_scales(model, 400, seed=1))
    nodes, prior = scale_links._grid(2)
    pairs = scale_links._pairs(rows, model.block)

    def value(slopes, intercepts, links):
        return weights @ scale_links._value_and_gradient(rows, weights, pairs, slopes, intercepts, links, model.block, nodes, prior, gradient=False)[0]

    _, by_eta, by_link = scale_links._value_and_gradient(rows, weights, pairs, model.slopes, model.intercepts, model.links, model.block, nodes, prior)
    step = 1e-5

    def slope(which, index):
        """The central difference of the log-likelihood in one parameter."""
        ends = []
        for move in (step, -step):
            parameters = {"slopes": model.slopes.copy(), "intercepts": model.intercepts.copy(), "links": model.links.copy()}
            parameters[which][index] += move
            ends.append(value(**parameters))
        return (ends[0] - ends[1]) / (2 * step)

    for j in (0, 5):
        assert by_eta[:, j].sum() == pytest.approx(slope("intercepts", j), abs=1e-3)
        assert by_eta[:, j] @ nodes[:, 1] == pytest.approx(slope("slopes", (j, 1)), abs=1e-3)
    assert by_link[2] == pytest.approx(slope("links", 2), abs=1e-3)


def test_no_links_agrees_with_the_ordinary_model_and_links_are_recovered():
    model = scale_model()
    model.links = np.array([3.0, 0.5, -2.0])
    X = scale_links.simulate_scales(model, 6000, seed=2)
    plain = scale_links.fit_scales(X, 2)
    old = fit_latent_trait(X, n_dims=2, seed=0)
    assert scale_links.log_likelihood(X, plain).sum() == pytest.approx(old.log_likelihood, abs=1e-3)
    linked = scale_links.fit_scales(X, 2, block=model.block)
    assert linked.log_likelihood > plain.log_likelihood + 20
    assert linked.log_likelihood >= scale_links.log_likelihood(X, model).sum()


def test_scales_by_cell():
    model = scale_model(links=False)
    moved = scale_links.ScaleModel(model.slopes, model.intercepts, model.links, [], np.array([0.8, -0.6]), np.array([1.0, 1.0]))
    cells = [scale_links.simulate_scales(model, 4000, seed=1), scale_links.simulate_scales(moved, 4000, seed=2)]
    anchor = scale_links.fit_scales(np.vstack(cells), 2)
    shared = scale_links.fit_shared_items(cells, anchor)
    assert sum(f.log_likelihood for f in shared) > anchor.log_likelihood + 100
    near, far = (scale_links.fit_toward(cells[1], anchor, p) for p in (1e6, 0.0))
    assert np.abs(near.slopes - anchor.slopes).max() < 0.01
    assert far.log_likelihood > near.log_likelihood


@pytest.mark.parametrize("block", [[], [0, 1, 2]])
def test_classes_by_cell(block):
    truth = class_model(block)
    other = LinkedLCAResult(np.array([0.2, 0.3, 0.5]), truth.main, truth.links, block, np.zeros((0, 3)), 0.0, 0, True)
    cells = [simulate_linked(truth, 4000, seed=1), simulate_linked(other, 4000, seed=2)]
    everyone = np.vstack(cells)
    anchor = class_cells.fit_all(everyone, 3, block)
    if block:
        assert anchor.log_likelihood == pytest.approx(fit_linked_lca(everyone, 3, block).log_likelihood)
    assert log_likelihood(everyone, anchor).sum() == pytest.approx(anchor.log_likelihood, abs=0.05)
    shared = class_cells.fit_shared_items(cells, anchor)
    assert sum(f.log_likelihood for f in shared) > anchor.log_likelihood + 100
    near, middle, far = (class_cells.fit_toward(cells[1], anchor, p) for p in (1e8, 100, 0.0))
    assert np.abs(near.condition_rates() - anchor.condition_rates()).max() < 0.01
    assert near.log_likelihood < middle.log_likelihood < far.log_likelihood


def test_a_spread_of_two_clusters():
    from dataclasses import replace

    model = replace(scale_model(links=False), shares=np.array([0.8, 0.2]), means=np.array([[0.0, 0.0], [2.0, -1.0]]))
    everyone = (np.arange(2**7)[:, None] >> np.arange(7)) & 1
    probability = np.exp(scale_links.log_likelihood(everyone, model))
    assert probability.sum() == pytest.approx(1.0)
    X = scale_links.simulate_scales(model, 200_000, seed=4)
    assert np.abs(X.mean(axis=0) - probability @ everyone).max() < 0.01
    cell = scale_links.fit_toward(X[:3000], model, 1.0)
    assert cell.log_likelihood >= scale_links.log_likelihood(X[:3000], model).sum() - 1e-6
    assert np.array_equal(cell.shares, model.shares)
