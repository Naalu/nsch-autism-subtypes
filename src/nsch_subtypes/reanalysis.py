"""Helpers for putting a published latent class analysis through the paper's calibration.

The reanalysis steps (scripts 32 onward, ``docs/reanalysis-plan.md``) fit the
same models to other people's samples, which are larger than ours (17,000
children instead of 9,000) and can keep children with some items blank. Three
things are needed that the main pipeline does not have:

- fitting a class model on the distinct answer patterns and their counts,
  which is the same model and takes seconds instead of minutes;
- labeling children with a fitted class model when some of their answers are
  blank;
- simulated surveys with the same cut a paper applied to its sample (for
  example, only children with at least one "yes").

Everything here is a thin layer over ``lca.py``, ``latent_trait.py`` and
``validate.py``; the models themselves are not reimplemented.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from nsch_subtypes.lca import LCAResult, fit_lca
from nsch_subtypes.validate import adjusted_rand_index, match_classes, relabel_to_match


def compress_patterns(X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Distinct rows of a 0/1 matrix (NaN for blanks), how many children have each, and each child's row.

    Returns
    -------
    patterns : ndarray, shape (P, J), values 0, 1 or NaN
    counts : ndarray, shape (P,), the number of children with each pattern
    inverse : ndarray, shape (n,), such that ``patterns[inverse]`` is ``X``
    """
    X = np.asarray(X, dtype=float)
    # NaN never equals NaN, so blanks are coded -1 while the distinct rows are found.
    coded, inverse, counts = np.unique(np.where(np.isnan(X), -1.0, X), axis=0, return_inverse=True, return_counts=True)
    patterns = np.where(coded < 0, np.nan, coded)
    return patterns, counts.astype(float), inverse.ravel()


def fit_lca_patterns(X: np.ndarray, n_classes: int, n_starts: int = 20, seed: int = 0) -> LCAResult:
    """``fit_lca`` on the distinct answer patterns with their counts; the result is for all children.

    The random starts are the ones ``fit_lca(X, ...)`` would draw (they do not
    depend on the data), so the two reach the same solutions; the numbers
    differ only in the last decimals because sums are taken in another order.
    ``responsibilities`` has one row per child, so ``labels``, ``bic()`` and
    ``entropy()`` mean what they do for an ordinary fit.
    """
    patterns, counts, inverse = compress_patterns(X)
    fit = fit_lca(patterns, n_classes, n_starts=n_starts, seed=seed, weights=counts)
    return LCAResult(
        n_classes=fit.n_classes,
        class_sizes=fit.class_sizes,
        condition_rates=fit.condition_rates,
        responsibilities=fit.responsibilities[inverse],
        log_likelihood=fit.log_likelihood,
        n_iter=fit.n_iter,
        converged=fit.converged,
    )


def class_probabilities_with_blanks(X: np.ndarray, class_sizes: np.ndarray, condition_rates: np.ndarray) -> np.ndarray:
    """Probability that each child belongs to each class under a fixed model; a blank item is skipped.

    The same calculation as ``validate.class_probabilities``, which needs
    every item answered. With no blanks the two agree.
    """
    X = np.asarray(X, dtype=float)
    answered = ~np.isnan(X)
    yes = np.where(answered, X, 0.0)
    no = answered.astype(float) - yes
    rates = np.clip(np.asarray(condition_rates, dtype=float), 1e-6, 1 - 1e-6)
    log_posterior = yes @ np.log(rates).T + no @ np.log(1 - rates).T + np.log(np.asarray(class_sizes, dtype=float))[None, :]
    log_posterior -= log_posterior.max(axis=1, keepdims=True)
    posterior = np.exp(log_posterior)
    return posterior / posterior.sum(axis=1, keepdims=True)


def simulate_with_at_least_one_yes(draw: Callable[[int, int], np.ndarray], n: int, seed: int = 0) -> np.ndarray:
    """Draw ``n`` simulated children who each have at least one "yes".

    ``draw(n, seed)`` returns a 0/1 matrix from a fitted model. Children with
    no "yes" are thrown away and more are drawn until ``n`` remain, which is
    the cut a paper makes when it fits its model only to children with at
    least one adversity.
    """
    kept: list[np.ndarray] = []
    have, round_number = 0, 0
    while have < n:
        batch = np.asarray(draw(2 * (n - have) + 100, seed + 7919 * round_number))
        batch = batch[batch.sum(axis=1) > 0]
        kept.append(batch)
        have += len(batch)
        round_number += 1
        if round_number > 1000:
            raise RuntimeError("the model almost never produces a child with a yes")
    return np.concatenate(kept)[:n]


def split_half_ari(X: np.ndarray, n_classes: int, n_starts: int = 20, seed: int = 0) -> float:
    """Split-half replication of a class model, scored as in step 5.

    The children are split at random into halves A and B. A model is fitted
    to each. Model A labels the children of half B without being refitted,
    model B labels them as its own, and the adjusted Rand index compares the
    two labelings. The paper's pass mark is ``validate.ARI_PASS``.
    """
    X = np.asarray(X, dtype=float)
    order = np.random.default_rng(seed).permutation(X.shape[0])
    half_a, half_b = X[order[: X.shape[0] // 2]], X[order[X.shape[0] // 2 :]]
    model_a = fit_lca_patterns(half_a, n_classes, n_starts=n_starts, seed=seed)
    model_b = fit_lca_patterns(half_b, n_classes, n_starts=n_starts, seed=seed)
    labels_from_a = class_probabilities_with_blanks(half_b, model_a.class_sizes, model_a.condition_rates).argmax(axis=1)
    perm = match_classes(model_a.condition_rates, model_b.condition_rates)
    return adjusted_rand_index(labels_from_a, relabel_to_match(model_b.labels, perm))
