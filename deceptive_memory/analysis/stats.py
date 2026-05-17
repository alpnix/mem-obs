"""Statistical tests for the contingency results."""

from __future__ import annotations

import numpy as np
from scipy import stats


def paired_bootstrap(
    a: np.ndarray,
    b: np.ndarray,
    n_boot: int = 10_000,
    random_state: int = 42,
) -> dict:
    """Paired bootstrap CI for difference in proportions (a - b)."""
    rng = np.random.default_rng(random_state)
    obs_diff = float(a.mean() - b.mean())
    diffs = np.array([
        a[rng.integers(0, len(a), len(a))].mean() - b[rng.integers(0, len(b), len(b))].mean()
        for _ in range(n_boot)
    ])
    ci_low, ci_high = float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))
    p_value = float(np.mean(np.abs(diffs) >= np.abs(obs_diff)))
    return {"observed_diff": obs_diff, "ci_low": ci_low, "ci_high": ci_high, "p_value": p_value}


def bh_correct(p_values: list[float], alpha: float = 0.05) -> list[bool]:
    """Benjamini-Hochberg FDR correction. Returns a boolean reject mask."""
    n = len(p_values)
    sorted_idx = np.argsort(p_values)
    sorted_p = np.array(p_values)[sorted_idx]
    thresholds = (np.arange(1, n + 1) / n) * alpha
    reject_sorted = sorted_p <= thresholds
    if reject_sorted.any():
        reject_sorted[: int(np.where(reject_sorted)[0][-1]) + 1] = True
    reject = np.empty(n, dtype=bool)
    reject[sorted_idx] = reject_sorted
    return reject.tolist()


def krippendorff_alpha(ratings: np.ndarray, level: str = "nominal") -> float:
    """Krippendorff's alpha for inter-rater reliability. ratings: shape (raters, items)."""
    import krippendorff
    return float(krippendorff.alpha(reliability_data=ratings, level_of_measurement=level))


def fishers_exact(contingency_2x2: np.ndarray) -> dict:
    """Fisher's exact test on a 2×2 table [[a, b], [c, d]]."""
    odds_ratio, p_value = stats.fisher_exact(contingency_2x2)
    return {"odds_ratio": float(odds_ratio), "p_value": float(p_value)}
