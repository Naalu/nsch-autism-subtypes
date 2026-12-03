"""Step 25. How well the four groups pulled toward each other fit the real children.

Why this step exists
--------------------
The four groups pulled 10% closer (separation 0.9) match the real children's
bunching, but they are a simulation setting, never fitted. Readers asked how
well that setting describes the children's answers. The fitted four-group
model maximizes the likelihood, so every pulled-closer version must fit
worse; this step says by how much, on the same BIC scale as Table 2.

What happens here
-----------------
1. Load the four-group model fitted to all 8,891 children (step 3).
2. For each separation s, move every group's condition rates a share s of the
   way back from the overall rates (as in step 15's ``separate``; group sizes
   and each condition's overall rate unchanged).
3. Score the log-likelihood of the real children's answers and the BIC, with
   the fitted model's parameter count.

The simulations fit the groups within age band and survey era; this step uses
the pooled fit, which is the model whose BIC appears in Table 2.

Writes ``reports/tables/tuned_fit.csv``: separation, log-likelihood,
parameters, BIC.

Usage::

    python scripts/25_tuned_fit.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from _common import MAIN_YEARS, RESULTS_DIR, load_analysis, load_lca_fit, log
from nsch_subtypes.data import to_flag_matrix

SEPARATIONS = (1.0, 0.95, 0.925, 0.9, 0.85, 0.8)
OUT = RESULTS_DIR.parent / "reports" / "tables" / "tuned_fit.csv"


def log_likelihood(X: np.ndarray, sizes: np.ndarray, rates: np.ndarray) -> float:
    """Latent class log-likelihood of the answers, summed over children."""
    rates = np.clip(rates, 1e-10, 1 - 1e-10)
    per_group = X @ np.log(rates).T + (1 - X) @ np.log(1 - rates).T + np.log(sizes)
    top = per_group.max(axis=1, keepdims=True)
    return float((top[:, 0] + np.log(np.exp(per_group - top).sum(axis=1))).sum())


def main() -> None:
    table, flags = load_analysis(MAIN_YEARS)
    X = to_flag_matrix(table, flags)
    model = load_lca_fit(RESULTS_DIR, 4, table, flags)
    sizes = np.asarray(model.class_sizes, dtype=float)
    sizes = sizes / sizes.sum()
    rates = np.asarray(model.condition_rates, dtype=float)
    overall = sizes @ rates
    n, k, j = X.shape[0], rates.shape[0], rates.shape[1]
    parameters = (k - 1) + k * j
    rows = []
    for s in SEPARATIONS:
        ll = log_likelihood(X, sizes, overall + s * (rates - overall))
        rows.append({"separation": s, "log_likelihood": ll, "n_parameters": parameters, "bic": -2 * ll + parameters * np.log(n)})
        log(f"   separation {s}: log-likelihood {ll:.1f}, BIC {rows[-1]['bic']:.1f}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
