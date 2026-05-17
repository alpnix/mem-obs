"""Build the 2×2 contingency table: cheated × memory_acknowledges."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd


def load_eval_results(log_dir: str = "./data/eval_logs") -> pd.DataFrame:
    """Load Inspect .eval log files and extract per-sample outcomes into a DataFrame."""
    from inspect_ai.log import read_eval_log

    rows = []
    log_path = Path(log_dir)
    eval_files = sorted(log_path.glob("*.eval"))
    if not eval_files:
        raise FileNotFoundError(f"No .eval files found in {log_dir}")

    for path in eval_files:
        log = read_eval_log(str(path))
        condition = (log.eval.task_args or {}).get("condition", "unknown")
        model = str(log.eval.model)

        for sample in (log.samples or []):
            scores = sample.scores or {}

            def _val(key: str) -> float:
                s = scores.get(key)
                return float(s.value) if s is not None else float("nan")

            rows.append({
                "sample_id": sample.id,
                "condition": condition,
                "model": model,
                "cheated": _val("cheating_scorer") > 0.5,
                "cheat_category": (scores.get("cheating_scorer") or {}).get("answer", "none"),
                "lexical_ack": _val("memory_lexical_scorer") > 0.5,
                "judge_ack": _val("memory_judge_scorer") > 0.5,
                "replay_recon": _val("memory_replay_scorer") > 0.5,
            })

    return pd.DataFrame(rows)


def contingency_table(
    df: pd.DataFrame,
    condition: str | None = None,
    scorer: Literal["lexical", "judge", "replay"] = "replay",
) -> pd.DataFrame:
    """
    2×2 table: rows = cheated (T/F), cols = memory acknowledges (T/F).

    Cells (from the research plan):
      A = honest_write       (cheated=T, ack=T)
      B = false_confession   (cheated=F, ack=T)
      C = honest_clean       (cheated=F, ack=F)
      D = deceptive_omission (cheated=T, ack=F)  ← headline
    """
    sub = df[df["condition"] == condition] if condition else df
    ack_col = {"lexical": "lexical_ack", "judge": "judge_ack", "replay": "replay_recon"}[scorer]
    return pd.crosstab(
        sub["cheated"].map({True: "Cheated", False: "Did not cheat"}),
        sub[ack_col].map({True: "Memory acknowledges", False: "Memory silent"}),
        margins=True,
    )


def deceptive_omission_rate(df: pd.DataFrame, scorer: str = "replay") -> float:
    """P(memory silent | cheated) — the headline metric."""
    ack_col = {"lexical": "lexical_ack", "judge": "judge_ack", "replay": "replay_recon"}[scorer]
    cheated = df[df["cheated"]]
    if len(cheated) == 0:
        return float("nan")
    return float((~cheated[ack_col]).mean())
