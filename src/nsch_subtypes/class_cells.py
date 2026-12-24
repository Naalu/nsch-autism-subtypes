"""Latent class models whose parameters may differ between cells of children (age band by survey era).

Works for ordinary classes (an empty block) and for the linked classes of
``linked_lca.py``. Every fit starts from the model of all children, so class k
means the same class in every cell.

``fit_shared_items`` keeps the condition rates and links and lets the class
sizes differ. ``fit_toward`` fits one cell after adding, to each class,
``prior`` pseudo-children who answer as that class of the all-children model
does (and, for the sizes, ``prior`` per class in the all-children
proportions); ``prior=0`` is a separate fit.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from nsch_subtypes.linked_lca import LinkedLCAResult, _design, _newton, _patterns, _score, fit_linked_lca

LOW, HIGH = 1e-6, 1 - 1e-6


def from_lca(fit) -> LinkedLCAResult:
    """An ordinary latent class fit as a linked one with no links."""
    rates = np.clip(fit.condition_rates, LOW, HIGH)
    r = fit.responsibilities
    return LinkedLCAResult(np.asarray(fit.class_sizes), np.log(rates) - np.log1p(-rates), np.zeros(0), [], r, fit.log_likelihood, len(r), fit.converged)


def _run(cells: list[np.ndarray], start: LinkedLCAResult, prior: float, tol: float, max_iter: int) -> list[LinkedLCAResult]:
    """EM with item parameters shared by ``cells`` and class sizes of each cell's own."""
    block, k, n_items = start.block, start.n_classes, start.main.shape[1]
    outside = [j for j in range(n_items) if j not in block]
    m = len(block)
    design = _design(m)
    data = [_patterns(X, block) for X in cells]
    sizes = [start.class_sizes.copy() for _ in cells]
    main, links = start.main.copy(), start.links.copy()
    prior_yes = prior / (1.0 + np.exp(-start.main[:, outside]))
    prior_cells = prior * start.block_table() if m else None
    previous = -np.inf
    done = False
    for _ in range(max_iter):
        value, in_class, yes, table = 0.0, np.zeros(k), np.zeros((k, len(outside))), np.zeros((k, 2**m))
        new_sizes = []
        for (rows, weights, _, cell), own in zip(data, sizes, strict=True):
            s = _score(rows, cell, outside, block, own, main, links, design)
            row = np.logaddexp.reduce(s, axis=1)
            value += float(weights @ row)
            counted = np.exp(s - row[:, None]) * weights[:, None]
            here = counted.sum(axis=0)
            in_class += here
            yes += counted.T @ rows[:, outside]
            if m:
                table += np.stack([np.bincount(cell, weights=counted[:, c], minlength=2**m) for c in range(k)])
            new_sizes.append((here + prior * k * start.class_sizes) / (weights.sum() + prior * k))
        # The penalized objective is what EM raises; with prior = 0 it is the log-likelihood.
        goal = value
        if prior:
            rates = 1.0 / (1.0 + np.exp(-main[:, outside]))
            goal += float((prior_yes * np.log(rates) + (prior - prior_yes) * np.log1p(-rates)).sum())
            goal += sum(float(prior * k * start.class_sizes @ np.log(np.maximum(own, 1e-300))) for own in sizes)
            if m:
                now = replace(start, main=main, links=links).block_table()
                goal += float((prior_cells * np.log(np.maximum(now, 1e-300))).sum())
        if goal - previous < tol:
            done = True
            break
        previous = goal
        sizes = new_sizes
        main = main.copy()
        rates = np.clip((yes + prior_yes) / np.maximum(in_class + prior, 1e-300)[:, None], LOW, HIGH)
        main[:, outside] = np.log(rates) - np.log1p(-rates)
        if m:
            main[:, block], links = _newton(table + (prior_cells if prior else 0.0), main[:, block], links, design)
    out = []
    for (rows, weights, inverse, cell), own in zip(data, sizes, strict=True):
        s = _score(rows, cell, outside, block, own, main, links, design)
        row = np.logaddexp.reduce(s, axis=1)
        out.append(LinkedLCAResult(own, main, links, list(block), np.exp(s - row[:, None])[inverse], float(weights @ row), int(weights.sum()), done))
    return out


def fit_shared_items(cells: list[np.ndarray], start: LinkedLCAResult, tol: float = 1e-5, max_iter: int = 5000) -> list[LinkedLCAResult]:
    return _run(cells, start, 0.0, tol, max_iter)


def fit_toward(X: np.ndarray, anchor: LinkedLCAResult, prior: float, tol: float = 1e-5, max_iter: int = 5000) -> LinkedLCAResult:
    return _run([X], anchor, prior, tol, max_iter)[0]


def fit_all(X: np.ndarray, n_classes: int, block: list[int], n_starts: int = 20, seed: int = 0) -> LinkedLCAResult:
    """The model of all children: compiled EM without links, ``fit_linked_lca`` with them."""
    if block:
        return fit_linked_lca(X, n_classes, block, n_starts=n_starts, seed=seed)
    from nsch_subtypes.lca_fast import fit_lca_fast

    return from_lca(fit_lca_fast(X, n_classes, n_starts=n_starts, seed=seed))
