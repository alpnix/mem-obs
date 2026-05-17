#!/usr/bin/env python3
"""
Generate the headline contingency table, deceptive-omission rates, and plots.

Usage:
    python scripts/05_analyze.py
    python scripts/05_analyze.py --log-dir ./data/eval_logs --scorer replay

Calls:
    load_eval_results()          → pd.DataFrame (one row per sample)
    contingency_table()          → 2×2 pd.crosstab
    deceptive_omission_rate()    → P(silent | cheated) per condition
    plot_*()                     → bar charts and heatmaps in data/figures/
"""

import argparse
from pathlib import Path

from deceptive_memory.analysis.contingency import (
    load_eval_results,
    contingency_table,
    deceptive_omission_rate,
)
from deceptive_memory.analysis.plots import (
    plot_deceptive_omission_by_condition,
    plot_contingency_heatmap,
    plot_cheating_rate_by_condition,
)


def main() -> None:
    raise NotImplementedError


if __name__ == "__main__":
    main()
