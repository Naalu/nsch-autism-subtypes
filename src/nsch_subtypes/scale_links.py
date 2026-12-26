"""Latent trait models with linked items, and with parameters that may differ between cells of children.

Two extensions of ``latent_trait.py``, added so that scale models get what the
class models of ``linked_lca.py`` have.

*Links.* The answers x to the items of a block, for a child at position z,
have probability proportional to

    exp( sum_j (a_j . z + b_j) x_j  +  sum_{i<j} c_ij x_i x_j )

with the same link terms c at every position. Items outside the block stay
independent given z. With no block this is the ordinary model.

*Cells.* Children come in cells (age band by survey era). ``fit_shared_items``
keeps one set of item parameters and lets the mean and spread of every scale
differ between cells; ``fit_toward`` fits one cell with a penalty on moving
away from a given model (a penalty of 0 is a separate fit).

Everything is fitted by L-BFGS on the marginal log-likelihood over distinct
answer patterns, on the Gauss-Hermite grids of ``fit_latent_trait``.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
from scipy.optimize import minimize

from nsch_subtypes.latent_trait import MAX_INTERCEPT, MAX_SLOPE, _quadrature_grid, fit_latent_trait
from nsch_subtypes.linked_lca import LIMIT, _design
from nsch_subtypes.mixture_spread import MixtureSpreadResult, _prior

GRID = {1: 21, 2: 15, 3: 11}


@dataclass
class ScaleModel:
    slopes: np.ndarray  # (J, D), not rotated
    intercepts: np.ndarray  # (J,)
    links: np.ndarray  # (m(m-1)/2,), in the order of np.triu_indices(m, 1)
    block: list[int]
    mean: np.ndarray  # (D,): where the children sit on each scale
    spread: np.ndarray  # (D,): standard deviation on each scale
    log_likelihood: float = np.nan
    n_children: int = 0
    converged: bool = False
    start_log_likelihoods: list[float] = field(default_factory=list, repr=False)
    shares: np.ndarray | None = None  # (K,) and (K, D): a spread of K normal clusters instead of one, held fixed when a cell is fitted
    means: np.ndarray | None = None

    @property
    def n_dims(self) -> int:
        return self.slopes.shape[1]

    @property
    def n_parameters(self) -> int:
        d = self.n_dims
        return self.slopes.size + len(self.intercepts) + len(self.links) - d * (d - 1) // 2

    def bic(self) -> float:
        return -2.0 * self.log_likelihood + self.n_parameters * np.log(self.n_children)


def patterns(X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Distinct rows as floats, how many children have each, and each child's row."""
    X = np.asarray(X)
    codes = X.astype(np.int64) @ (1 << np.arange(X.shape[1], dtype=np.int64))
    _, first, inverse, counts = np.unique(codes, return_index=True, return_inverse=True, return_counts=True)
    return X[first].astype(float), counts.astype(float), inverse.ravel()


def _pairs(rows: np.ndarray, block: list[int]) -> np.ndarray:
    i, j = np.triu_indices(len(block), 1)
    inside = rows[:, block]
    return inside[:, i] * inside[:, j]


def _value_and_gradient(rows, weights, pairs, slopes, intercepts, links, block, nodes, prior, gradient=True):
    """Log-likelihood of each pattern, and the gradients of their weighted sum by linear predictor and by link."""
    eta = nodes @ slopes.T + intercepts  # (Q, J)
    outside = np.ones(eta.shape[1], dtype=bool)
    outside[block] = False
    normal = np.logaddexp(0.0, eta[:, outside]).sum(axis=1)
    if block:
        m = len(block)
        design = _design(m)
        score = eta[:, block] @ design[:, :m].T + links @ design[:, m:].T
        top = score.max(axis=1, keepdims=True)
        table = np.exp(score - top)
        total = table.sum(axis=1, keepdims=True)
        table /= total
        normal = normal + top[:, 0] + np.log(total[:, 0])
    joint = rows @ eta.T
    joint += np.log(prior) - normal
    if block:
        joint += (pairs @ links)[:, None]
    top = joint.max(axis=1, keepdims=True)
    joint -= top
    np.exp(joint, out=joint)
    total = joint.sum(axis=1)
    value = top[:, 0] + np.log(total)
    if not gradient:
        return value, None, None
    joint *= (weights / total)[:, None]
    here = joint.sum(axis=0)
    expected = 1.0 / (1.0 + np.exp(-eta))
    by_link = np.zeros(0)
    if block:
        means = table @ design
        expected[:, block] = means[:, :m]
        by_link = weights @ pairs - here @ means[:, m:]
    return value, joint.T @ rows - here[:, None] * expected, by_link


def _grid(d: int) -> tuple[np.ndarray, np.ndarray]:
    return _quadrature_grid(d, GRID.get(d, 7))


def _positions(model: ScaleModel) -> tuple[np.ndarray, np.ndarray]:
    """Grid points and their prior weights: one standard normal, or the clusters of ``shares`` and ``means``."""
    nodes, prior = _grid(model.n_dims)
    return (nodes, prior) if getattr(model, "shares", None) is None else (nodes, _prior(prior, nodes, model.shares, model.means)[0])


def _fit(cells, start: ScaleModel, penalty: float = 0.0, anchor: ScaleModel | None = None, free_spread: bool = False, max_iter: int = 3000):
    """L-BFGS over shared item parameters and, with ``free_spread``, the mean and log spread of every cell but the first."""
    j, d = start.slopes.shape
    n_links, block = len(start.links), start.block
    nodes, prior = _positions(start)
    prepared = [(rows, weights, _pairs(rows, block)) for rows, weights in cells]
    extra = 2 * d * (len(cells) - 1) if free_spread else 0
    goal = None if anchor is None else np.concatenate([anchor.slopes.ravel(), anchor.intercepts, anchor.links])

    def unpack(theta):
        items = theta[: j * d + j + n_links]
        moves = theta[len(items) :].reshape(-1, 2, d) if extra else np.zeros((0, 2, d))
        return items, items[: j * d].reshape(j, d), items[j * d : j * d + j], items[j * d + j :], moves

    def objective(theta):
        items, slopes, intercepts, links, moves = unpack(theta)
        value, grad, grad_moves = 0.0, np.zeros(len(items)), np.zeros_like(moves)
        for c, (rows, weights, pairs) in enumerate(prepared):
            moved = extra and c > 0
            spread = np.exp(moves[c - 1, 1]) if moved else np.ones(d)
            where = nodes * spread + (moves[c - 1, 0] if moved else 0.0)
            each, by_eta, by_link = _value_and_gradient(rows, weights, pairs, slopes, intercepts, links, block, where, prior)
            value += float(weights @ each)
            grad[: j * d] += (by_eta.T @ where).ravel()
            grad[j * d : j * d + j] += by_eta.sum(axis=0)
            grad[j * d + j :] += by_link
            if moved:
                by_position = by_eta @ slopes  # (Q, D)
                grad_moves[c - 1, 0] = by_position.sum(axis=0)
                grad_moves[c - 1, 1] = (by_position * nodes * spread).sum(axis=0)
        if penalty:
            value -= 0.5 * penalty * float(((items - goal) ** 2).sum())
            grad -= penalty * (items - goal)
        return -value, -np.concatenate([grad, grad_moves.ravel()])

    theta = np.concatenate([start.slopes.ravel(), start.intercepts, start.links, np.zeros(extra)])
    bounds = [(-MAX_SLOPE, MAX_SLOPE)] * (j * d) + [(-MAX_INTERCEPT, MAX_INTERCEPT)] * j + [(-LIMIT, LIMIT)] * n_links
    bounds += ([(-3.0, 3.0)] * d + [(-1.5, 1.5)] * d) * (extra // (2 * d))
    options = {"maxiter": max_iter, "maxfun": 2 * max_iter, "maxcor": 20, "ftol": 1e-10, "gtol": 1e-2}
    found = minimize(objective, theta, jac=True, method="L-BFGS-B", bounds=bounds, options=options)
    _, slopes, intercepts, links, moves = unpack(found.x)
    base = replace(start, slopes=slopes, intercepts=intercepts, links=links, mean=np.zeros(d), spread=np.ones(d), converged=bool(found.success))
    models = [replace(base, mean=moves[c - 1, 0], spread=np.exp(moves[c - 1, 1])) if extra and c else base for c in range(len(cells))]
    out = []
    for model, (rows, weights) in zip(models, cells, strict=True):
        out.append(replace(model, log_likelihood=float(weights @ pattern_log_likelihood(rows, model)), n_children=int(weights.sum())))
    return out


def pattern_log_likelihood(rows: np.ndarray, model: ScaleModel) -> np.ndarray:
    nodes, prior = _positions(model)
    where = nodes * model.spread + model.mean
    rows = np.asarray(rows, dtype=float)
    return _value_and_gradient(rows, None, _pairs(rows, model.block), model.slopes, model.intercepts, model.links, model.block, where, prior, gradient=False)[0]


def log_likelihood(X: np.ndarray, model: ScaleModel) -> np.ndarray:
    """Each child's log-likelihood under a fitted model."""
    rows, _, inverse = patterns(X)
    return pattern_log_likelihood(rows, model)[inverse]


def from_latent_trait(fit, n: int) -> ScaleModel:
    d = fit.n_dims
    return ScaleModel(fit.unrotated_slopes, fit.intercepts, np.zeros(0), [], np.zeros(d), np.ones(d), fit.log_likelihood, n, fit.converged)


def from_mixture(fit: MixtureSpreadResult) -> ScaleModel:
    """The hybrid of ``mixture_spread.py`` as a scale model whose spread is several clusters."""
    d = fit.n_dims
    model = ScaleModel(fit.slopes, fit.intercepts, np.zeros(0), [], np.zeros(d), np.ones(d), fit.log_likelihood, fit.n_children, fit.converged)
    return replace(model, shares=fit.shares, means=fit.means)


def fit_scales(X: np.ndarray, n_dims: int, block: list[int] | None = None, n_starts: int = 1, seed: int = 0) -> ScaleModel:
    """One model for all children in ``X``, with the columns in ``block`` linked if given; the best of ``n_starts`` starts."""
    rows, weights, _ = patterns(X)
    best, values = None, []
    for s in range(n_starts):
        fit = from_latent_trait(fit_latent_trait(X, n_dims=n_dims, seed=seed + s), len(X))
        if block:
            m = len(block)
            # The ordinary fit has already bent its slopes around the links, so half its slopes is tried as a start too.
            ready = replace(fit, block=list(block), links=np.zeros(m * (m - 1) // 2))
            tried = [_fit([(rows, weights)], replace(ready, slopes=share * ready.slopes))[0] for share in (1.0, 0.5)]
            fit = max(tried, key=lambda f: f.log_likelihood)
        values.append(fit.log_likelihood)
        if best is None or fit.log_likelihood > best.log_likelihood:
            best = fit
    return replace(best, start_log_likelihoods=sorted(values, reverse=True))


def fit_shared_items(cells: list[np.ndarray], start: ScaleModel) -> list[ScaleModel]:
    """One set of item parameters; each cell after the first has its own mean and spread on every scale."""
    return _fit([patterns(X)[:2] for X in cells], start, free_spread=True)


def fit_toward(X: np.ndarray, anchor: ScaleModel, penalty: float) -> ScaleModel:
    """One cell's own model, pulled toward ``anchor`` by ``penalty``/2 times the squared distance of its parameters."""
    return _fit([patterns(X)[:2]], anchor, penalty=penalty, anchor=anchor)[0]


def simulate_scales(model: ScaleModel, n: int, seed: int = 0) -> np.ndarray:
    """Draw ``n`` children: a position, then the linked items together and the others independently."""
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n, model.n_dims))
    if getattr(model, "shares", None) is not None:
        z += model.means[rng.choice(len(model.shares), size=n, p=model.shares / model.shares.sum())]
    z = z * model.spread + model.mean
    eta = z @ model.slopes.T + model.intercepts
    X = (rng.random(eta.shape) < 1.0 / (1.0 + np.exp(-eta))).astype(np.uint8)
    if model.block:
        m = len(model.block)
        design = _design(m)
        score = eta[:, model.block] @ design[:, :m].T + model.links @ design[:, m:].T
        table = np.exp(score - score.max(axis=1, keepdims=True)).cumsum(axis=1)
        drawn = (rng.random(n)[:, None] * table[:, -1:] > table).sum(axis=1)
        X[:, model.block] = (drawn[:, None] >> np.arange(m)) & 1
    return X
