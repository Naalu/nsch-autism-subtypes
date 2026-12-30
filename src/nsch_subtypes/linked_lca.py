"""Latent class models whose items may be linked inside a class.

The ordinary latent class model treats a child's conditions as independent
once the class is known. Overlapping survey items break that even when the
classes are real, so this model lets a block of items be linked. In class k,
the answers x to the m items of the block have probability proportional to

    exp( sum_j a_kj x_j  +  sum_{i<j} b_ij x_i x_j )

The link terms b are the same in every class, so K classes of J items with an
m-item block cost K - 1 + K*J + m(m-1)/2 parameters. Items outside the block
stay independent. With b = 0 it is the ordinary model. (These are the "direct
effects" of the log-linear latent class literature.)

Fitting is EM on the distinct answer patterns. Sizes and the rates of items
outside the block have closed forms. For the block, each round takes one
safeguarded Newton step on the expected log-likelihood, which is concave, so
the log-likelihood never falls. Every start runs a short burst and the best
few run to convergence, because linked models converge slowly.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

LIMIT = 13.8  # the logit of 1 - 1e-6, the bound the ordinary model puts on its rates


@dataclass
class LinkedLCAResult:
    class_sizes: np.ndarray  # (K,)
    main: np.ndarray  # (K, J): log odds of each item; inside the block, with the other block items absent
    links: np.ndarray  # (m(m-1)/2,), in the order of np.triu_indices(m, 1)
    block: list[int]  # columns of the linked items
    responsibilities: np.ndarray = field(repr=False)  # (n, K)
    log_likelihood: float
    n_children: int
    converged: bool
    start_log_likelihoods: list[float] = field(default_factory=list, repr=False)

    @property
    def n_classes(self) -> int:
        return len(self.class_sizes)

    @property
    def labels(self) -> np.ndarray:
        return self.responsibilities.argmax(axis=1)

    @property
    def n_parameters(self) -> int:
        return self.n_classes - 1 + self.main.size + len(self.links)

    def bic(self) -> float:
        return -2.0 * self.log_likelihood + self.n_parameters * np.log(self.n_children)

    def block_table(self) -> np.ndarray:
        """(K, 2^m): the probability of each block pattern in each class; pattern c has item i when bit i of c is set."""
        return _block_probabilities(self.main[:, self.block], self.links, _design(len(self.block)))

    def condition_rates(self) -> np.ndarray:
        """(K, J): how often each condition occurs in each class."""
        rates = 1.0 / (1.0 + np.exp(-self.main))
        rates[:, self.block] = self.block_table() @ _design(len(self.block))[:, : len(self.block)]
        return rates


def _design(m: int) -> np.ndarray:
    """(2^m, m + pairs): the block items and their products, for every pattern of the block."""
    items = ((np.arange(2**m)[:, None] >> np.arange(m)) & 1).astype(float)
    i, j = np.triu_indices(m, 1)
    return np.hstack([items, items[:, i] * items[:, j]])


def _block_probabilities(main: np.ndarray, links: np.ndarray, design: np.ndarray) -> np.ndarray:
    m = main.shape[1]
    score = main @ design[:, :m].T + links @ design[:, m:].T
    score -= score.max(axis=1, keepdims=True)
    out = np.exp(score)
    return out / out.sum(axis=1, keepdims=True)


def _expected(cells: np.ndarray, probabilities: np.ndarray) -> float:
    return float((cells * np.log(np.maximum(probabilities, 1e-300))).sum())


def _newton(cells: np.ndarray, main: np.ndarray, links: np.ndarray, design: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """One Newton step with step halving for the block's terms, given expected pattern counts by class."""
    n_classes, m = main.shape
    totals = cells.sum(axis=1)
    p = _block_probabilities(main, links, design)
    means = p @ design
    gradient = cells @ design - totals[:, None] * means
    second = np.einsum("kc,ci,cj->kij", p, design, design, optimize=True) - means[:, :, None] * means[:, None, :]
    second *= totals[:, None, None]
    # Arrowhead system: the main terms of each class are tied together only through the shared links.
    ridge = 1e-6 * np.eye(m)
    solved = [np.linalg.solve(second[k, :m, :m] + ridge, np.column_stack([gradient[k, :m], second[k, :m, m:]])) for k in range(n_classes)]
    if len(links):
        left = second[:, m:, m:].sum(axis=0) + 1e-6 * np.eye(len(links))
        right = gradient[:, m:].sum(axis=0)
        for k in range(n_classes):
            left -= second[k, m:, :m] @ solved[k][:, 1:]
            right = right - second[k, m:, :m] @ solved[k][:, 0]
        step_links = np.linalg.solve(left, right)
    else:
        step_links = links
    step_main = np.array([s[:, 0] - s[:, 1:] @ step_links for s in solved])
    now, size = _expected(cells, p), 1.0
    for _ in range(12):
        new_main = np.clip(main + size * step_main, -LIMIT, LIMIT)
        new_links = np.clip(links + size * step_links, -LIMIT, LIMIT) if len(links) else links
        if _expected(cells, _block_probabilities(new_main, new_links, design)) >= now:
            return new_main, new_links
        size /= 2
    return main, links


def _patterns(X: np.ndarray, block: list[int]) -> tuple:
    X = np.asarray(X)
    codes = X.astype(np.int64) @ (1 << np.arange(X.shape[1], dtype=np.int64))
    _, first, inverse, counts = np.unique(codes, return_index=True, return_inverse=True, return_counts=True)
    rows = X[first].astype(float)
    cell = (rows[:, block].astype(np.int64) @ (1 << np.arange(len(block), dtype=np.int64))).astype(np.int64)
    return rows, counts.astype(float), inverse.ravel(), cell


def _score(rows: np.ndarray, cell: np.ndarray, outside: list[int], block: list[int], sizes, main, links, design) -> np.ndarray:
    """(P, K): log of class size times the probability of the pattern in the class."""
    free = main[:, outside]
    out = np.log(np.maximum(sizes, 1e-300)) - np.logaddexp(0.0, free).sum(axis=1) + rows[:, outside] @ free.T
    return out + np.log(np.maximum(_block_probabilities(main[:, block], links, design), 1e-300))[:, cell].T


def class_scores(X: np.ndarray, fit: LinkedLCAResult) -> np.ndarray:
    """(n, K): log of class size times the probability of each child's answers in the class, under a fixed model."""
    rows, _, inverse, cell = _patterns(X, fit.block)
    outside = [j for j in range(rows.shape[1]) if j not in fit.block]
    s = _score(rows, cell, outside, fit.block, fit.class_sizes, fit.main, fit.links, _design(len(fit.block)))
    return s[inverse]


def log_likelihood(X: np.ndarray, fit: LinkedLCAResult) -> np.ndarray:
    """Each child's log-likelihood under a fitted model, for scoring children it has not seen."""
    return np.logaddexp.reduce(class_scores(X, fit), axis=1)


def fit_linked_lca(
    X: np.ndarray,
    n_classes: int,
    block: list[int],
    n_starts: int = 20,
    seed: int = 0,
    burst: int = 60,
    keep: int = 5,
    tol: float = 1e-5,
    max_iter: int = 5000,
) -> LinkedLCAResult:
    """Fit K classes to a complete 0/1 matrix with the columns in ``block`` linked by terms shared across classes.

    ``n_starts`` random starts run ``burst`` rounds each; the best ``keep`` run
    until a round gains less than ``tol``. Starts draw rates uniformly from
    (0.2, 0.8), as in ``fit_lca``, with no links.
    """
    rows, weights, inverse, cell = _patterns(X, block)
    n_items, m = rows.shape[1], len(block)
    outside = [j for j in range(n_items) if j not in block]
    design, total = _design(m), weights.sum()
    rng = np.random.default_rng(seed)

    def run(state: tuple, rounds: int) -> tuple:
        sizes, main, links = state
        previous, done = -np.inf, False
        s = _score(rows, cell, outside, block, sizes, main, links, design)
        for _ in range(rounds):
            row = np.logaddexp.reduce(s, axis=1)
            value = float(weights @ row)
            if value - previous < tol:
                done = True
                break
            previous = value
            counted = np.exp(s - row[:, None]) * weights[:, None]
            in_class = counted.sum(axis=0)
            sizes = in_class / total
            main = main.copy()
            rates = np.clip((counted.T @ rows[:, outside]) / np.maximum(in_class, 1e-300)[:, None], 1e-6, 1 - 1e-6)
            main[:, outside] = np.log(rates) - np.log1p(-rates)
            cells = np.stack([np.bincount(cell, weights=counted[:, k], minlength=2**m) for k in range(len(sizes))])
            main[:, block], links = _newton(cells, main[:, block], links, design)
            s = _score(rows, cell, outside, block, sizes, main, links, design)
        value = float(weights @ np.logaddexp.reduce(s, axis=1))
        return value, (sizes, main, links), done

    if n_classes == 1:
        n_starts, keep = 1, 1
    bursts = []
    for _ in range(n_starts):
        start = rng.uniform(0.2, 0.8, size=(n_classes, n_items))
        state = (np.full(n_classes, 1 / n_classes), np.log(start) - np.log1p(-start), np.zeros(m * (m - 1) // 2))
        bursts.append(run(state, burst)[:2])
    bursts.sort(key=lambda b: -b[0])
    finished = sorted((run(state, max_iter) for _, state in bursts[:keep]), key=lambda f: -f[0])
    value, (sizes, main, links), done = finished[0]
    s = _score(rows, cell, outside, block, sizes, main, links, design)
    probabilities = np.exp(s - np.logaddexp.reduce(s, axis=1, keepdims=True))
    return LinkedLCAResult(sizes, main, links, list(block), probabilities[inverse], value, int(total), done, [f[0] for f in finished])


def simulate_linked(fit: LinkedLCAResult, n: int, seed: int = 0) -> np.ndarray:
    """Draw ``n`` children: a class, then the linked items together and the others independently."""
    rng = np.random.default_rng(seed)
    labels = rng.choice(fit.n_classes, size=n, p=fit.class_sizes / fit.class_sizes.sum())
    X = (rng.random((n, fit.main.shape[1])) < 1.0 / (1.0 + np.exp(-fit.main[labels]))).astype(np.uint8)
    cumulative = fit.block_table().cumsum(axis=1)
    cumulative[:, -1] = 1.0
    drawn = (rng.random(n)[:, None] > cumulative[labels]).sum(axis=1)
    X[:, fit.block] = (drawn[:, None] >> np.arange(len(fit.block))) & 1
    return X
