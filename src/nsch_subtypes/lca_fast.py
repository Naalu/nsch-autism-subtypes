"""``fit_lca`` in compiled code, for simulations that need tens of thousands of fits.

The model, the random starts, the stopping rule and the returned object are
those of :func:`nsch_subtypes.lca.fit_lca`. Two things make it fast: children
with the same answers are fitted as one row with a count (the 8,891 children
have 1,347 distinct answer patterns), and the EM loop is C
(``lca_em.c``, compiled on first use with the system compiler).

Sums are taken in another order than in NumPy, so the results agree to about
nine digits and not to the last bit. The paper's main fits use ``fit_lca``;
this version is for the choice-of-K simulations added in revision, and
``tests/test_lca_fast.py`` holds the two to the same answers.
"""

from __future__ import annotations

import ctypes
import hashlib
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from nsch_subtypes.lca import MAX_ITER, LCAResult, fit_lca

SOURCE = Path(__file__).with_name("lca_em.c")
MAX_CLASSES = 64  # the size of the work array in lca_em.c


def compiler() -> str | None:
    """The system C compiler, or None."""
    return shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


@lru_cache(maxsize=1)
def _library() -> ctypes.CDLL:
    cc = compiler()
    if cc is None:
        raise RuntimeError("no C compiler found; use nsch_subtypes.lca.fit_lca")
    folder = Path(tempfile.mkdtemp(prefix="nsch_lca_"))
    out = folder / f"lca_em_{hashlib.sha256(SOURCE.read_bytes()).hexdigest()[:12]}.so"
    subprocess.run([cc, "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", str(out), str(SOURCE), "-lm"], check=True)
    library = ctypes.CDLL(str(out))
    library.lca_em.restype = ctypes.c_double
    return library


def _pointer(array: np.ndarray, kind):
    return array.ctypes.data_as(ctypes.POINTER(kind))


def fit_lca_fast(X: np.ndarray, n_classes: int, n_starts: int = 20, seed: int = 0, tol: float = 1e-6, max_iter: int = MAX_ITER) -> LCAResult:
    """The same fit as ``fit_lca(X, n_classes, ...)`` for a complete 0/1 matrix."""
    X = np.asarray(X)
    if n_classes == 1:
        return fit_lca(X, 1)
    if not 1 < n_classes <= MAX_CLASSES or not np.isin(X, [0, 1]).all():
        raise ValueError("X must be 0/1 with no blanks and n_classes between 1 and 64")
    n_items = X.shape[1]
    codes = X.astype(np.int64) @ (1 << np.arange(n_items, dtype=np.int64))
    _, first, inverse, counts = np.unique(codes, return_index=True, return_inverse=True, return_counts=True)
    patterns, weights = X[first].astype(bool), counts.astype(float)
    n_patterns = len(patterns)
    yes = np.zeros((n_patterns, n_items), dtype=np.int32)
    lengths = patterns.sum(axis=1).astype(np.int32)
    for row, answers in enumerate(patterns):
        yes[row, : lengths[row]] = np.flatnonzero(answers)

    library, rng = _library(), np.random.default_rng(seed)
    best = None
    for _ in range(n_starts):
        rates = rng.uniform(0.2, 0.8, size=(n_classes, n_items))
        sizes = np.full(n_classes, 1 / n_classes)
        probabilities = np.empty((n_patterns, n_classes))
        n_iter, converged = ctypes.c_int(), ctypes.c_int()
        log_likelihood = library.lca_em(
            n_patterns,
            n_items,
            n_classes,
            _pointer(yes, ctypes.c_int),
            _pointer(lengths, ctypes.c_int),
            _pointer(weights, ctypes.c_double),
            _pointer(sizes, ctypes.c_double),
            _pointer(rates, ctypes.c_double),
            _pointer(probabilities, ctypes.c_double),
            ctypes.c_double(tol),
            max_iter,
            ctypes.byref(n_iter),
            ctypes.byref(converged),
        )
        if best is None or log_likelihood > best[0]:
            best = (log_likelihood, sizes, rates, probabilities, n_iter.value, bool(converged.value))
    log_likelihood, sizes, rates, probabilities, n_iter, converged = best
    return LCAResult(n_classes, sizes, rates, probabilities[inverse.ravel()], float(log_likelihood), n_iter, converged)
