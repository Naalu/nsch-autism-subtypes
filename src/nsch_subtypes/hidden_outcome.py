"""An outside measure with ordered levels, tied to the hidden variable of a fitted model.

The table of checks asks how often groups would differ in severity if a model were true. So every
simulated child needs a severity that depends on what the model says is hidden: the position on the
dimensions, or the subtype. The link is an ordered logistic model with the hidden variable z as
predictor, estimated from the real children with the model of the diagnoses held fixed:

    P(severity <= s | z) = logistic(cut_s - z . effect)

A real child's z is not known, so each child counts with every z in proportion to P(z | diagnoses).

Severity is taken to depend on the diagnoses only through z. Then P(severity | diagnoses) is the
average of P(severity | z) over P(z | diagnoses), and drawing severity from it for a simulated child
gives the same joint distribution as remembering the z that the child was drawn with.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm, qmc

from nsch_subtypes.linked_lca import _design, class_scores
from nsch_subtypes.scale_links import ScaleModel, patterns


@dataclass
class HiddenOutcome:
    effect: np.ndarray  # (d,), or (K - 1,) for subtypes, against the first
    cuts: np.ndarray  # (S - 1,)
    log_likelihood: float


def _points(model, draws: int) -> np.ndarray:
    """Hidden values: positions drawn evenly from the model's own spread, or one row per subtype."""
    if not isinstance(model, ScaleModel):
        return np.eye(model.n_classes)[:, 1:]
    even = np.clip(qmc.Sobol(model.n_dims + 1, seed=0).random(draws), 1e-12, 1 - 1e-12)
    z = norm.ppf(even[:, 1:])
    if model.shares is not None:
        ends = np.cumsum(model.shares / model.shares.sum())
        z = z + model.means[np.minimum(np.searchsorted(ends, even[:, 0]), len(ends) - 1)]
    return z * model.spread + model.mean


def _given_diagnoses(rows: np.ndarray, model, z: np.ndarray) -> np.ndarray:
    """(P, M): how likely each hidden value is for each pattern of diagnoses; rows add up to 1."""
    if not isinstance(model, ScaleModel):
        score = class_scores(rows.astype(np.uint8), model)
    else:
        eta = z @ model.slopes.T + model.intercepts
        outside = [j for j in range(eta.shape[1]) if j not in model.block]
        score = rows @ eta.T - np.logaddexp(0.0, eta[:, outside]).sum(axis=1)
        if model.block:
            m = len(model.block)
            i, j = np.triu_indices(m, 1)
            inside, design = rows[:, model.block], _design(m)
            table = eta[:, model.block] @ design[:, :m].T + model.links @ design[:, m:].T
            score += ((inside[:, i] * inside[:, j]) @ model.links)[:, None] - np.logaddexp.reduce(table, axis=1)
    weights = np.exp(score - score.max(axis=1, keepdims=True))
    return weights / weights.sum(axis=1, keepdims=True)


def _levels(theta: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """P(level | z), the slope of each cumulative curve, the effect, and the cuts. Gaps between cuts are kept positive."""
    d = z.shape[1]
    cuts = theta[d] + np.concatenate([[0.0], np.cumsum(np.exp(theta[d + 1 :]))])
    below = 1.0 / (1.0 + np.exp(-(cuts - (z @ theta[:d])[:, None])))
    full = np.concatenate([np.zeros((len(z), 1)), below, np.ones((len(z), 1))], axis=1)
    return np.diff(full, axis=1), below * (1 - below), theta[:d], cuts


def fit_hidden_outcome(models: dict, X: np.ndarray, cell: np.ndarray, level: np.ndarray, draws: int = 8192) -> HiddenOutcome:
    """One effect and one set of cuts for all cells. ``level`` is 0, 1, ... with -1 for a missing answer."""
    n_levels, parts = int(level.max()) + 1, []
    for c, model in models.items():
        use = (cell == c) & (level >= 0)
        rows, _, inverse = patterns(X[use])
        counts = np.zeros((len(rows), n_levels))
        np.add.at(counts, (inverse, level[use]), 1)
        z = _points(model, draws)
        parts.append((z, _given_diagnoses(rows, model, z), counts))
    d = parts[0][0].shape[1]

    def objective(theta: np.ndarray) -> tuple[float, np.ndarray]:
        value, gradient = 0.0, np.zeros_like(theta)
        for z, weights, counts in parts:
            probabilities, slope, _, _ = _levels(theta, z)
            seen = np.maximum(weights @ probabilities, 1e-300)
            value += float((counts * np.log(seen)).sum())
            pull = weights.T @ (counts / seen)  # (M, S)
            by_cut = slope * (pull[:, :-1] - pull[:, 1:])  # raising a cut moves children from the level above to the one below
            gradient[:d] -= z.T @ by_cut.sum(axis=1)
            by_cut = by_cut.sum(axis=0)
            gradient[d] += by_cut.sum()
            gradient[d + 1 :] += np.exp(theta[d + 1 :]) * np.cumsum(by_cut[::-1])[::-1][1:]
        return -value, -gradient

    shares = np.array([(level == s).sum() for s in range(n_levels)]) / (level >= 0).sum()
    cuts = np.log(np.cumsum(shares)[:-1] / (1 - np.cumsum(shares)[:-1]))
    start = np.concatenate([np.zeros(d), cuts[:1], np.log(np.diff(cuts))])
    found = minimize(objective, start, jac=True, method="L-BFGS-B", options={"maxiter": 500})
    _, _, effect, cuts = _levels(found.x, parts[0][0][:1])
    return HiddenOutcome(effect, cuts, -float(found.fun))


def draw_hidden_outcome(outcome: HiddenOutcome, models: dict, X: np.ndarray, cell: np.ndarray, seed: int, draws: int = 8192) -> np.ndarray:
    """A level for every simulated child, given the diagnoses that were drawn from the same models."""
    rng = np.random.default_rng(seed)
    chance, out = rng.random(len(X)), np.zeros(len(X), dtype=int)
    theta = np.concatenate([outcome.effect, outcome.cuts[:1], np.log(np.diff(outcome.cuts))])
    for c, model in models.items():
        use = np.flatnonzero(cell == c)
        rows, _, inverse = patterns(X[use])
        z = _points(model, draws)
        below = np.cumsum(_given_diagnoses(rows, model, z) @ _levels(theta, z)[0], axis=1)[:, :-1]
        out[use] = (chance[use, None] > below[inverse]).sum(axis=1)
    return out
