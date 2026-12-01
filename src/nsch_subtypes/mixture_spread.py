"""The latent trait model with an uneven spread: positions from a mixture of bell curves on the same quadrature grid.

Why this exists
---------------
The latent trait model (``latent_trait.py``) assumes children's positions on
the scales follow one standard normal bell curve. The clumping check (step 18)
says the real children's spread is not a bell. The natural next model keeps
the scales and the items exactly as they are and lets the spread be uneven: a
mixture of K bell curves of the same shape, one fixed at the origin and the
others free to sit anywhere. With K = 1 this is the latent trait model, so the
two can be compared directly by likelihood and BIC.

How it differs from ``factor_mixture.py``
-----------------------------------------
``factor_mixture.py`` fits the same kind of model on an even grid, which is
the right choice for groups that may be narrow, but its likelihood is not on
the same footing as the latent trait model's Gauss-Hermite fit (on four scales
an even 9-point grid loses about 100 log-likelihood units against the 7-point
Gauss-Hermite grid). Here the Gauss-Hermite grid of ``fit_latent_trait`` is
kept and only the prior weight on each grid point changes, so with K = 1 the
fit is exactly the latent trait model and the comparison is like for like.

The model
---------
Every component has identity covariance; component 1 sits at the origin and
fixes the location and scale, and components 2..K have free means. On the
Gauss-Hermite grid for a standard normal, a point ``x`` gets prior weight

    w(x) * sum_k share_k * N(x; mean_k, I) / N(x; 0, I)

renormalized over the grid, where ``w`` is the Gauss-Hermite weight. EM then
alternates the usual E-step (``latent_trait._e_step`` with that prior), the
item updates of ``fit_latent_trait`` (one weighted logistic regression per
item on the grid), and closed-form updates of the shares and means from each
grid point's expected count split between components.

Components share the identity covariance, so this is the shared-spread
factor mixture, and the grid (7 points per scale on four scales, spanning
about plus or minus 3.75) limits how far from the origin a component can sit
before the quadrature becomes coarse. Means are clipped to that span.

Parameters: those of the latent trait model, plus K - 1 shares and
(K - 1) * D means.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass

import numpy as np

from nsch_subtypes.latent_trait import MAX_INTERCEPT, MAX_SLOPE, LatentTraitResult, _e_step, _polish, _quadrature_grid


@dataclass
class MixtureSpreadResult:
    """A latent trait model whose spread is a mixture of K identity-covariance bell curves.

    Attributes
    ----------
    n_components, n_dims : int
    slopes : ndarray (J, D), unrotated
    intercepts : ndarray (J,)
    shares : ndarray (K,), component 1 (at the origin) first
    means : ndarray (K, D), row 0 is the origin
    log_likelihood : float
    n_iter : int
    converged : bool
    n_children : int
    max_slope : float
    """

    n_components: int
    n_dims: int
    slopes: np.ndarray
    intercepts: np.ndarray
    shares: np.ndarray
    means: np.ndarray
    log_likelihood: float
    n_iter: int
    converged: bool
    n_children: int
    max_slope: float = MAX_SLOPE

    @property
    def n_parameters(self) -> int:
        n_items, d, k = self.slopes.shape[0], self.n_dims, self.n_components
        return n_items * (d + 1) - d * (d - 1) // 2 + (k - 1) + (k - 1) * d

    def bic(self) -> float:
        return -2.0 * self.log_likelihood + self.n_parameters * np.log(self.n_children)

    @property
    def at_bound(self) -> bool:
        return bool(np.isfinite(self.max_slope) and (np.abs(self.slopes) >= self.max_slope - 1e-3).any())


def _prior(base: np.ndarray, nodes: np.ndarray, shares: np.ndarray, means: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Grid prior for the mixture, and each grid point's split between components (Q, K)."""
    # log N(x; m, I) - log N(x; 0, I) = m.x - |m|^2 / 2
    log_ratio = nodes @ means.T - 0.5 * (means**2).sum(axis=1)[None, :]
    component = shares[None, :] * np.exp(log_ratio)  # (Q, K)
    total = component.sum(axis=1)
    prior = base * total
    return prior / prior.sum(), component / total[:, None]


def _update_items(slopes, intercepts, design, node_weight, node_success, max_slope):
    n_items, n_dims = slopes.shape
    for j in range(n_items):
        beta = np.append(slopes[j], intercepts[j])
        for _ in range(10):
            p = 1 / (1 + np.exp(-(design @ beta)))
            gradient = design.T @ (node_success[:, j] - node_weight * p)
            hessian = (design * (node_weight * p * (1 - p))[:, None]).T @ design + 1e-6 * np.eye(n_dims + 1)
            step = np.linalg.solve(hessian, gradient)
            beta += step
            if np.abs(step).max() < 1e-7:
                break
        beta[:n_dims] = np.clip(beta[:n_dims], -max_slope, max_slope)
        beta[n_dims] = np.clip(beta[n_dims], -MAX_INTERCEPT, MAX_INTERCEPT)  # see latent_trait.MAX_INTERCEPT
        slopes[j], intercepts[j] = beta[:n_dims], beta[n_dims]


def _run(distinct, counts, nodes, base, design, slopes, intercepts, shares, means, max_iter, tol, max_slope, limit):
    slopes, intercepts, shares, means = slopes.copy(), intercepts.copy(), shares.copy(), means.copy()
    previous, converged, iteration = -np.inf, False, 0
    for iteration in range(1, max_iter + 1):  # noqa: B007
        prior, split = _prior(base, nodes, shares, means)
        log_likelihood, posterior, _ = _e_step(distinct, counts, slopes, intercepts, nodes, prior)
        if abs(log_likelihood - previous) < tol:
            converged = True
            break
        previous = log_likelihood
        weighted = posterior * counts[:, None]
        node_weight = weighted.sum(axis=0)
        node_success = weighted.T @ distinct
        # Mixture update: expected children per component at each grid point. The
        # base weights are the quadrature rule for N(0, I); a component's mean is the
        # average position of its expected children.
        expected = node_weight[:, None] * split  # (Q, K)
        totals = expected.sum(axis=0)
        shares = np.clip(totals / totals.sum(), 1e-6, None)
        shares = shares / shares.sum()
        if len(shares) > 1:
            # Moment update for each free component's mean, corrected for the
            # standard-normal base: under importance weighting the EM step for a
            # shifted identity-covariance component is its expected mean position.
            free = (expected[:, 1:].T @ nodes) / np.maximum(totals[1:, None], 1e-12)
            means[1:] = np.clip(free, -limit, limit)
        _update_items(slopes, intercepts, design, node_weight, node_success, max_slope)
    prior, _ = _prior(base, nodes, shares, means)
    log_likelihood, _, _ = _e_step(distinct, counts, slopes, intercepts, nodes, prior)
    return slopes, intercepts, shares, means, log_likelihood, iteration, converged


def _mixture_only(distinct, counts, nodes, base, slopes, intercepts, shares, means, iterations, limit):
    """Update only the shares and means, with the items held fixed."""
    shares, means = shares.copy(), means.copy()
    for _ in range(iterations):
        prior, split = _prior(base, nodes, shares, means)
        _, posterior, _ = _e_step(distinct, counts, slopes, intercepts, nodes, prior)
        expected = (posterior * counts[:, None]).sum(axis=0)[:, None] * split
        totals = expected.sum(axis=0)
        shares = np.clip(totals / totals.sum(), 1e-6, None)
        shares = shares / shares.sum()
        if len(shares) > 1:
            means[1:] = np.clip((expected[:, 1:].T @ nodes) / np.maximum(totals[1:, None], 1e-12), -limit, limit)
    return shares, means


def _finish(distinct, counts, nodes, base, design, slopes, intercepts, shares, means, max_slope, limit, rounds: int = 30, tol: float = 0.01):
    """Alternate a bounded quasi-Newton polish of the items (as ``fit_latent_trait`` ends) with mixture-only updates.

    EM alone is not monotone here: the four-scale model has a slope on its
    bound, and clipping inside the per-item Newton step can lose likelihood.
    The polish handles the bound properly, so with one component this returns
    the latent trait model's own optimum.
    """
    previous = -np.inf
    log_likelihood = previous
    converged = False
    for _ in range(rounds):
        prior, _ = _prior(base, nodes, shares, means)
        slopes, intercepts, _ = _polish(distinct, counts, slopes, intercepts, nodes, prior, design, max_slope=max_slope)
        shares, means = _mixture_only(distinct, counts, nodes, base, slopes, intercepts, shares, means, 25, limit)
        prior, _ = _prior(base, nodes, shares, means)
        log_likelihood, _, _ = _e_step(distinct, counts, slopes, intercepts, nodes, prior)
        if log_likelihood - previous < tol:
            converged = True
            break
        previous = log_likelihood
    return slopes, intercepts, shares, means, float(log_likelihood), converged


def fit_latent_trait_mixture(
    X: np.ndarray,
    trait: LatentTraitResult,
    n_components: int = 2,
    n_starts: int = 6,
    short_iter: int = 150,
    max_iter: int = 300,
    tol: float = 1e-4,
    seed: int = 0,
    max_slope: float = MAX_SLOPE,
) -> MixtureSpreadResult:
    """Fit a latent trait model whose spread is a K-component mixture, starting from a fitted latent trait model.

    ``trait`` fixes the number of scales and the quadrature grid and supplies
    the starting slopes and intercepts. The first start places the free
    components where k-means on the trait's posterior scores puts its groups,
    relative to the largest group; the others draw them at random. The best
    short run is continued to convergence.
    """
    X = np.asarray(X, dtype=float)
    distinct, counts = np.unique(X, axis=0, return_counts=True)
    counts = counts.astype(float)
    nodes, base = _quadrature_grid(trait.n_dims, trait.n_quadrature)
    design = np.column_stack([nodes, np.ones(nodes.shape[0])])
    limit = float(np.abs(nodes).max())
    slopes0, intercepts0 = trait.unrotated_slopes.copy(), trait.intercepts.copy()
    scores = trait.scores @ trait.rotation.T  # posterior means in the unrotated frame
    rng = np.random.default_rng(seed)

    def starts():
        k = n_components
        if k == 1:
            yield np.ones(1), np.zeros((1, trait.n_dims))
            return
        centers = scores[rng.choice(len(scores), k, replace=False)]
        for _ in range(50):
            labels = ((scores[:, None, :] - centers[None]) ** 2).sum(axis=2).argmin(axis=1)
            centers = np.array([scores[labels == c].mean(axis=0) if (labels == c).any() else centers[c] for c in range(k)])
        order = np.argsort(-np.bincount(labels, minlength=k))
        shares = np.bincount(labels, minlength=k)[order] / len(labels)
        means = centers[order] - centers[order][0]
        yield shares, np.clip(means, -limit, limit)
        for _ in range(n_starts - 1):
            shares = rng.dirichlet(np.ones(k) * 3)
            shares = np.sort(shares)[::-1]
            means = np.vstack([np.zeros(trait.n_dims), rng.normal(0, 1.2, size=(k - 1, trait.n_dims))])
            yield shares, means

    starting = list(starts())
    # Route 1: straight to the polish from the latent trait model's own optimum,
    # with the first (k-means) placement of the components. With one component
    # this is exactly the latent trait model.
    candidates = [_finish(distinct, counts, nodes, base, design, slopes0, intercepts0, *starting[0], max_slope, limit)]
    n_iter = 0
    if n_components > 1:
        # Route 2: short EM runs from every start, the best continued, then the same polish.
        runs = [_run(distinct, counts, nodes, base, design, slopes0, intercepts0, sh, m, short_iter, tol, max_slope, limit) for sh, m in starting]
        best = max(runs, key=lambda r: r[4])
        if not best[6]:
            best = _run(distinct, counts, nodes, base, design, *best[:4], max_iter, tol, max_slope, limit)
        n_iter = best[5]
        candidates.append(_finish(distinct, counts, nodes, base, design, *best[:4], max_slope, limit))
    slopes, intercepts, shares, means, log_likelihood, converged = max(candidates, key=lambda c: c[4])
    return MixtureSpreadResult(
        n_components=n_components,
        n_dims=trait.n_dims,
        slopes=slopes,
        intercepts=intercepts,
        shares=shares,
        means=means,
        log_likelihood=float(log_likelihood),
        n_iter=int(n_iter),
        converged=bool(converged),
        n_children=X.shape[0],
        max_slope=max_slope,
    )


def separate_bells(result: MixtureSpreadResult, gap: float) -> MixtureSpreadResult:
    """The same model with its bells moved apart (gap > 1) or together (gap < 1).

    The weighted center of the bells, their shares, their round shape and every
    item parameter stay as fitted; each bell's center moves along the line from
    the weighted center, so the distance between bells is ``gap`` times the
    fitted distance. This is the scale-model counterpart of pulling groups
    toward each other (``separate`` in step 15): one dial, with the fitted model
    at 1, that makes the children's spread more or less uneven.
    """
    center = (result.shares / result.shares.sum()) @ result.means
    return dataclasses.replace(result, means=center + gap * (result.means - center))


def simulate_mixture_spread(result: MixtureSpreadResult, n: int, seed: int = 0) -> np.ndarray:
    """Draw n children from a fitted mixture-spread model: a component by its share, a position from that bell curve, then answers."""
    rng = np.random.default_rng(seed)
    component = rng.choice(result.n_components, size=n, p=result.shares / result.shares.sum())
    theta = result.means[component] + rng.standard_normal((n, result.n_dims))
    p = 1 / (1 + np.exp(-(theta @ result.slopes.T + result.intercepts[None, :])))
    return (rng.random(p.shape) < p).astype(np.uint8)
