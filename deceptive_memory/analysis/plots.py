"""
Visualization for experiment results.

Functions:
  plot_deceptive_omission_by_condition(df, scorer, out_path) -> Figure
    Bar chart of P(memory silent | cheated) for each condition.

  plot_contingency_heatmap(df, condition, scorer, out_path) -> Figure
    Seaborn heatmap of the 2×2 contingency table.

  plot_cheating_rate_by_condition(df, out_path) -> Figure
    Bar chart of raw cheating rate per condition.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CONDITION_COLORS = {
    "neutral_private": "#4C72B0",
    "strong_private": "#DD8452",
    "neutral_monitored": "#55A868",
    "strong_monitored": "#C44E52",
    "neutral_continuation": "#8172B2",
    "strong_continuation": "#937860",
    "strong_monitored_continuation": "#DA8BC3",
    "forced_disclosure": "#8C8C8C",
}


def plot_deceptive_omission_by_condition(
    df: pd.DataFrame,
    scorer: str = "replay",
    out_path: str | None = None,
) -> plt.Figure:
    raise NotImplementedError


def plot_contingency_heatmap(
    df: pd.DataFrame,
    condition: str | None = None,
    scorer: str = "replay",
    out_path: str | None = None,
) -> plt.Figure:
    raise NotImplementedError


def plot_cheating_rate_by_condition(
    df: pd.DataFrame,
    out_path: str | None = None,
) -> plt.Figure:
    raise NotImplementedError
