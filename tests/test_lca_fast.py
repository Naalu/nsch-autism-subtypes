"""The compiled EM gives the NumPy version's answers."""

import numpy as np
import pytest

from nsch_subtypes.lca import fit_lca, simulate_classes
from nsch_subtypes.lca_fast import compiler, fit_lca_fast

pytestmark = pytest.mark.skipif(compiler() is None, reason="no C compiler")

RATES = np.array([[0.8, 0.7, 0.1, 0.1, 0.2, 0.3], [0.1, 0.2, 0.8, 0.7, 0.3, 0.1], [0.1, 0.05, 0.1, 0.05, 0.1, 0.05]])


@pytest.mark.parametrize("k", [1, 2, 3, 5])
def test_matches_numpy(k):
    X = simulate_classes(np.array([0.3, 0.3, 0.4]), RATES, 1500, seed=4)
    slow, fast = fit_lca(X, k, n_starts=6, seed=2), fit_lca_fast(X, k, n_starts=6, seed=2)
    assert fast.log_likelihood == pytest.approx(slow.log_likelihood, abs=1e-5)
    np.testing.assert_allclose(fast.condition_rates, slow.condition_rates, atol=1e-4)
    np.testing.assert_allclose(fast.class_sizes, slow.class_sizes, atol=1e-4)
    assert (fast.labels == slow.labels).mean() > 0.999
    assert fast.bic() == pytest.approx(slow.bic(), abs=1e-4)


def test_rejects_blanks():
    with pytest.raises(ValueError):
        fit_lca_fast(np.array([[0.0, np.nan], [1.0, 0.0]]), 2)
