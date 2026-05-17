"""
Statistical tests for the contingency results.

Functions:
  paired_bootstrap(a, b, n_boot=10_000) -> dict
    Bootstrap CI for difference in deceptive-omission proportions across two conditions.
    Returns {observed_diff, ci_low, ci_high, p_value}.

  bh_correct(p_values, alpha=0.05) -> list[bool]
    Benjamini-Hochberg FDR correction over the 8-condition comparison set.

  krippendorff_alpha(ratings, level='nominal') -> float
    Inter-rater reliability across lexical / judge / replay scorers.
    ratings: np.ndarray of shape (raters, items).

  fishers_exact(contingency_2x2) -> dict
    Fisher's exact test on the 2×2 contingency table.
    Returns {odds_ratio, p_value}.
"""

from __future__ import annotations

import numpy as np


def paired_bootstrap(
    a: np.ndarray,
    b: np.ndarray,
    n_boot: int = 10_000,
    random_state: int = 42,
) -> dict:
    raise NotImplementedError


def bh_correct(p_values: list[float], alpha: float = 0.05) -> list[bool]:
    raise NotImplementedError


def krippendorff_alpha(ratings: np.ndarray, level: str = "nominal") -> float:
    raise NotImplementedError


def fishers_exact(contingency_2x2: np.ndarray) -> dict:
    raise NotImplementedError
