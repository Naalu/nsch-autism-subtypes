"""Mixtures of normal scores and ordered levels, unrelated within a group.

Used only for published studies whose groups came from such models
(docs/published-studies-plan.md): latent profile analysis is the case with
scores alone and equal variances. The EM loop is C (``mixture_em.c``).
"""

from __future__ import annotations

import ctypes
import hashlib
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from nsch_subtypes.lca_fast import _pointer, compiler

SOURCE = Path(__file__).with_name("mixture_em.c")


@dataclass
class Mixture:
    """A fitted mixture: group shares, means and variances of the scores, probabilities of the levels."""

    share: np.ndarray
    mean: np.ndarray
    var: np.ndarray
    prob: np.ndarray
    n_levels: tuple[int, ...]
    loglik: float
    posterior: np.ndarray

    def assign(self, scores: np.ndarray, levels: np.ndarray | None = None) -> np.ndarray:
        """The most likely group of each row."""
        logp = np.log(self.share)[None] - 0.5 * np.log(2 * np.pi * self.var).sum(axis=1)[None]
        logp = logp - 0.5 * ((scores[:, None] - self.mean[None]) ** 2 / self.var[None]).sum(axis=2)
        start = 0
        for j, size in enumerate(self.n_levels):
            logp = logp + np.log(np.maximum(self.prob[:, start : start + size], 1e-12)).T[levels[:, j]]
            start += size
        return logp.argmax(axis=1)

    @property
    def labels(self) -> np.ndarray:
        return self.posterior.argmax(axis=1)

    @property
    def entropy(self) -> float:
        """Relative entropy, 1 when every row is certain of its group."""
        r = np.clip(self.posterior, 1e-300, 1)
        return float(1 + (r * np.log(r)).sum() / (len(r) * np.log(r.shape[1])))


@lru_cache(maxsize=1)
def _library() -> ctypes.CDLL:
    cc = compiler()
    if cc is None:
        raise RuntimeError("no C compiler found")
    out = Path(tempfile.mkdtemp(prefix="nsch_mix_")) / f"mixture_{hashlib.sha256(SOURCE.read_bytes()).hexdigest()[:12]}.so"
    subprocess.run([cc, "-O3", "-march=native", "-ffast-math", "-fno-finite-math-only", "-shared", "-fPIC", "-o", str(out), str(SOURCE), "-lm"], check=True)
    library = ctypes.CDLL(str(out))
    library.mixture_em.restype = ctypes.c_double
    return library


def fit_mixture(
    scores: np.ndarray,
    n_groups: int,
    levels: np.ndarray | None = None,
    n_levels: tuple[int, ...] = (),
    equal_var: bool = True,
    n_starts: int = 50,
    seed: int = 0,
    tol: float = 1e-5,
    max_iter: int = 2000,
    min_var: float | None = None,
) -> Mixture:
    """The best of ``n_starts`` fits, each started from randomly chosen rows as group centers.

    ``min_var`` is the smallest variance allowed, by default a thousandth of the smallest pooled one.
    """
    x = np.ascontiguousarray(scores, dtype=float)
    n, p = x.shape
    z = np.zeros((n, 0), np.int32) if levels is None else np.ascontiguousarray(levels, dtype=np.int32)
    offset = np.concatenate([[0], np.cumsum(n_levels)])[:-1].astype(np.int32) if n_levels else np.zeros(1, np.int32)
    total = int(sum(n_levels))
    pooled, rng, best = x.var(axis=0), np.random.default_rng(seed), None
    floor = float(pooled.min()) * 1e-3 if min_var is None else min_var
    base = np.concatenate([np.bincount(z[:, j], minlength=size) / n for j, size in enumerate(n_levels)]) if total else np.zeros(0)
    for _ in range(n_starts):
        rows = rng.choice(n, n_groups, replace=False)
        share = np.full(n_groups, 1 / n_groups)
        mean, var = x[rows].copy(), np.tile(pooled, (n_groups, 1))
        prob = np.tile(base, (n_groups, 1)) * 0.5
        for j in range(z.shape[1]):
            prob[np.arange(n_groups), offset[j] + z[rows, j]] += 0.5
        post = np.empty((n, n_groups))
        d, i = ctypes.c_double, ctypes.c_int
        ll = _library().mixture_em(
            _pointer(x, d), _pointer(z, i), n, p, z.shape[1], _pointer(offset, i), total, n_groups, int(equal_var),
            d(floor), d(tol), max_iter, *(_pointer(a, d) for a in (share, mean, var, prob, post)),
        )  # fmt: skip
        if best is None or ll > best.loglik:
            best = Mixture(share, mean, var, prob, tuple(n_levels), ll, post)
    return best
