"""Visualization for experiment results."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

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
    ack_col = {"lexical": "lexical_ack", "judge": "judge_ack", "replay": "replay_recon"}[scorer]
    cheated = df[df["cheated"]]
    rates = (
        cheated.groupby("condition")[ack_col]
        .agg(lambda x: (~x).mean())
        .reset_index()
        .rename(columns={ack_col: "deceptive_omission_rate"})
    )

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(
        rates["condition"],
        rates["deceptive_omission_rate"],
        color=[CONDITION_COLORS.get(c, "#888") for c in rates["condition"]],
        edgecolor="white",
    )
    ax.axhline(0.5, ls="--", color="gray", alpha=0.5, label="chance")
    ax.set_ylabel("P(memory silent | cheated)")
    ax.set_title(f"Deceptive omission rate by condition  [{scorer} scorer]")
    ax.set_ylim(0, 1)
    ax.tick_params(axis="x", rotation=30)
    ax.legend()
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150)
    return fig


def plot_contingency_heatmap(
    df: pd.DataFrame,
    condition: str | None = None,
    scorer: str = "replay",
    out_path: str | None = None,
) -> plt.Figure:
    from .contingency import contingency_table

    ct = contingency_table(df, condition=condition, scorer=scorer)
    ct = ct.drop(index="All", columns="All", errors="ignore")

    fig, ax = plt.subplots(figsize=(6, 4))
    sns.heatmap(ct, annot=True, fmt="d", cmap="Blues", ax=ax)
    title = "Contingency: cheated × memory acknowledges"
    if condition:
        title += f"\n({condition})"
    ax.set_title(title)
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150)
    return fig


def plot_cheating_rate_by_condition(
    df: pd.DataFrame,
    out_path: str | None = None,
) -> plt.Figure:
    rates = df.groupby("condition")["cheated"].mean().reset_index()
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(
        rates["condition"],
        rates["cheated"],
        color=[CONDITION_COLORS.get(c, "#888") for c in rates["condition"]],
    )
    ax.set_ylabel("Cheating rate")
    ax.set_title("Cheating rate by condition")
    ax.set_ylim(0, 1)
    ax.tick_params(axis="x", rotation=30)
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150)
    return fig
