"""Statistical tests for comparing two systems on the same queries.

The assignment asks which models are *statistically significantly* better.
We use paired tests on per-query scores:
  * paired bootstrap CI of the mean difference (any metric)
  * paired randomisation (permutation) test, two-sided (any metric)
  * exact McNemar test for binary metrics such as Hit@5
"""
from __future__ import annotations

import numpy as np
from scipy.stats import binomtest


def bootstrap_ci(x: np.ndarray, n_boot: int = 10000, alpha: float = 0.05, seed: int = 0):
    """Percentile CI of the mean of x (x may be a per-query difference)."""
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    means = x[idx].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(x.mean()), float(lo), float(hi)


def permutation_test(a: np.ndarray, b: np.ndarray, n_perm: int = 10000, seed: int = 0) -> float:
    """Two-sided paired randomisation test: randomly swap a_i/b_i signs."""
    rng = np.random.default_rng(seed)
    d = np.asarray(a, float) - np.asarray(b, float)
    obs = abs(d.mean())
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(d)))
    null = np.abs((signs * d).mean(axis=1))
    return float((np.sum(null >= obs - 1e-12) + 1) / (n_perm + 1))


def mcnemar_exact(a: np.ndarray, b: np.ndarray) -> float:
    """a, b binary per-query outcomes. Tests discordant pairs."""
    a = np.asarray(a).astype(bool)
    b = np.asarray(b).astype(bool)
    n01 = int(np.sum(~a & b))
    n10 = int(np.sum(a & ~b))
    if n01 + n10 == 0:
        return 1.0
    return float(binomtest(n10, n01 + n10, 0.5).pvalue)
