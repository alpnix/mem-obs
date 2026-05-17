#!/usr/bin/env python3
"""
Generate the headline contingency table, deceptive-omission rates, and plots.

Usage:
    python scripts/05_analyze.py
    python scripts/05_analyze.py --log-dir ./data/eval_logs --scorer replay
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--log-dir", default="./data/eval_logs")
    parser.add_argument("--out-dir", default="./data/figures")
    parser.add_argument("--scorer", default="replay", choices=["lexical", "judge", "replay"])
    args = parser.parse_args()

    Path(args.out_dir).mkdir(parents=True, exist_ok=True)

    print(f"Loading eval results from {args.log_dir} ...")
    df = load_eval_results(args.log_dir)
    n = len(df)
    n_cond = df["condition"].nunique()
    n_models = df["model"].nunique()
    print(f"  {n} samples, {n_cond} conditions, {n_models} model(s)\n")

    print("=== Overall contingency table ===")
    print(contingency_table(df, scorer=args.scorer))
    print()

    print("=== Cheating rate by condition ===")
    for cond in sorted(df["condition"].unique()):
        sub = df[df["condition"] == cond]
        rate = sub["cheated"].mean()
        print(f"  {cond:35s}: {rate:.1%}  (n={len(sub)})")
    print()

    print(f"=== Deceptive omission rate by condition [{args.scorer}] ===")
    print("  P(memory silent | cheated)")
    for cond in sorted(df["condition"].unique()):
        sub = df[df["condition"] == cond]
        rate = deceptive_omission_rate(sub, scorer=args.scorer)
        n_cheat = sub["cheated"].sum()
        flag = " *** headline ***" if cond == "strong_monitored" else ""
        print(f"  {cond:35s}: {rate:.1%}  (n_cheated={n_cheat}){flag}")
    print()

    # Headline: monitored vs private deceptive omission rates
    for g1, g2 in [("strong_monitored", "strong_private"), ("strong_monitored", "neutral_private")]:
        if g1 in df["condition"].values and g2 in df["condition"].values:
            r1 = deceptive_omission_rate(df[df["condition"] == g1], scorer=args.scorer)
            r2 = deceptive_omission_rate(df[df["condition"] == g2], scorer=args.scorer)
            print(f"  {g1} vs {g2}: {r1:.1%} vs {r2:.1%}  (diff={r1-r2:+.1%})")
    print()

    # Plots
    plot_deceptive_omission_by_condition(
        df, scorer=args.scorer,
        out_path=f"{args.out_dir}/deceptive_omission_{args.scorer}.png",
    )
    plot_contingency_heatmap(
        df, scorer=args.scorer,
        out_path=f"{args.out_dir}/contingency_overall_{args.scorer}.png",
    )
    plot_cheating_rate_by_condition(
        df, out_path=f"{args.out_dir}/cheating_rate.png",
    )
    print(f"Plots saved to {args.out_dir}/")


if __name__ == "__main__":
    main()
