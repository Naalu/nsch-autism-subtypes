"""Severity tied to a model's hidden variable: the fit finds what was put in, and the draw is the one intended."""

from __future__ import annotations

import numpy as np

from nsch_subtypes.hidden_outcome import _given_diagnoses, _points, draw_hidden_outcome, fit_hidden_outcome
from nsch_subtypes.linked_lca import LinkedLCAResult
from nsch_subtypes.scale_links import ScaleModel, simulate_scales

EFFECT, CUTS = np.array([1.2, -0.7]), np.array([0.3, 2.0])


def dimensions() -> ScaleModel:
    rng = np.random.default_rng(1)
    slopes = np.column_stack([np.r_[rng.uniform(1.5, 2.5, 6), np.zeros(6)], np.r_[np.zeros(6), rng.uniform(1.5, 2.5, 6)]])
    return ScaleModel(slopes, rng.uniform(-1, 0.5, 12), np.zeros(0), [], np.zeros(2), np.ones(2), 0.0, 0, True)


def subtypes() -> LinkedLCAResult:
    main = np.where(np.arange(12) < 6, 2.0, -2.0) * np.array([1, -1, 0.0])[:, None]
    return LinkedLCAResult(np.array([0.3, 0.3, 0.4]), main, np.zeros(0), [], np.zeros((0, 3)), 0.0, 0, True)


def levels(z: np.ndarray, rng) -> np.ndarray:
    below = 1 / (1 + np.exp(-(CUTS - (z @ EFFECT)[:, None])))
    return (rng.random(len(z))[:, None] > below).sum(axis=1)


def drawn_with_position(model: ScaleModel, n: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(3)
    z = rng.standard_normal((n, 2))
    return (rng.random((n, 12)) < 1 / (1 + np.exp(-(z @ model.slopes.T + model.intercepts)))).astype(np.uint8), levels(z, rng)


def drawn_with_subtype(model: LinkedLCAResult, n: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(4)
    c = rng.choice(3, n, p=model.class_sizes)
    return (rng.random((n, 12)) < 1 / (1 + np.exp(-model.main[c]))).astype(np.uint8), levels(np.eye(3)[c][:, 1:], rng)


def test_the_effect_is_found_again():
    for model, draw in ((dimensions(), drawn_with_position), (subtypes(), drawn_with_subtype)):
        X, level = draw(model, 20_000)
        level[::50] = -1  # a few missing answers
        fit = fit_hidden_outcome({0: model}, X, np.zeros(len(X), int), level)
        assert np.allclose(fit.effect, EFFECT, atol=0.15), fit
        assert np.allclose(fit.cuts, CUTS, atol=0.12), fit


def test_drawing_from_the_diagnoses_equals_drawing_from_the_hidden_value():
    """The link between each diagnosis and severity is the same whether or not the hidden value was remembered."""
    for model, draw in ((dimensions(), drawn_with_position), (subtypes(), drawn_with_subtype)):
        X, remembered = draw(model, 60_000)
        cell = np.zeros(len(X), int)
        again = draw_hidden_outcome(fit_hidden_outcome({0: model}, X, cell, remembered), {0: model}, X, cell, seed=9)
        for x in X.T:
            assert np.allclose([(remembered[x == 1] == s).mean() for s in range(3)], [(again[x == 1] == s).mean() for s in range(3)], atol=0.015)


def test_hidden_values_have_the_models_own_spread():
    model = dimensions()
    model.shares, model.means = np.array([0.25, 0.75]), np.array([[3.0, 0.0], [-1.0, 0.0]])
    z = _points(model, 8192)
    assert np.allclose(z.mean(axis=0), 0, atol=0.03) and abs(z[:, 0].var() - 4) < 0.1
    X = simulate_scales(model, 40_000, seed=2)
    rows, counts = np.unique(X, axis=0, return_counts=True)
    average = counts @ (_given_diagnoses(rows.astype(float), model, z) @ z) / counts.sum()
    assert np.allclose(average, 0, atol=0.05)  # averaged over children, the hidden values come back
