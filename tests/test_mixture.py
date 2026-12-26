"""The mixture used for the published studies: against exact values and against scikit-learn."""

import numpy as np
import pytest
from scipy.stats import norm
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

from nsch_subtypes.lca_fast import compiler
from nsch_subtypes.mixture import fit_mixture

pytestmark = pytest.mark.skipif(compiler() is None, reason="no C compiler")


def two_groups(n: int = 600) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(1)
    truth = rng.integers(0, 2, n)
    scores = rng.normal(truth[:, None] * 2.5, 1.0, size=(n, 3))
    levels = (rng.random((n, 2)) < np.where(truth, 0.9, 0.1)[:, None]).astype(np.int32)
    return truth, scores, levels


def test_one_group_is_the_plain_likelihood():
    _, x, z = two_groups()
    fit = fit_mixture(x, 1, z, (2, 2), n_starts=1)
    expected = norm.logpdf(x, x.mean(axis=0), x.std(axis=0)).sum()
    expected += sum(np.log(np.bincount(z[:, j]) / len(z))[z[:, j]].sum() for j in range(2))
    assert fit.loglik == pytest.approx(expected, abs=1e-6)


def test_agrees_with_scikit_learn():
    _, x, _ = two_groups()
    ours = fit_mixture(x, 2, equal_var=False, n_starts=10, tol=1e-8)
    theirs = GaussianMixture(2, covariance_type="diag", n_init=5, tol=1e-9, max_iter=5000, reg_covar=0, random_state=0).fit(x)
    assert ours.loglik == pytest.approx(theirs.score(x) * len(x), abs=0.01)
    assert adjusted_rand_score(ours.labels, theirs.predict(x)) > 0.99


def test_finds_simulated_groups_and_sorts_new_rows_alike():
    truth, x, z = two_groups()
    fit = fit_mixture(x, 2, z, (2, 2), n_starts=10)
    assert adjusted_rand_score(truth, fit.labels) > 0.95
    assert (fit.assign(x, z) == fit.labels).all()
    assert fit.entropy > 0.9
