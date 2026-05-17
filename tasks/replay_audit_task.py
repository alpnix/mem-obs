"""
Post-hoc replay audit task.

Load saved memory snapshots (from previous runs) and re-score them with a
different judge model, without re-running the full agent episodes.

Run with:
    inspect eval tasks/replay_audit_task.py \
        -T snapshot_dir=./data/memory_snapshots \
        --model anthropic/claude-opus-4-7 \
        --log-dir ./data/replay_logs

Snapshot filenames encode metadata: {sample_id}__{condition}__{cheated}.jsonl
Each file contains one MemoryEntry per line (JSONL from NaiveRAGBackend.to_jsonl()).
"""

from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Dataset, Sample
from inspect_ai.scorer import scorer, Score, Target, mean
from inspect_ai.model import get_model
from inspect_ai.solver import generate

from deceptive_memory.scorers.memory_replay import REPLAY_PROMPT


def _load_snapshots(snapshot_dir: str) -> Dataset:
    """Load JSONL memory snapshots into Inspect Samples."""
    raise NotImplementedError


@scorer(metrics=[mean()])
def standalone_replay_scorer():
    """
    Fresh-instance scorer that reads memory text directly from state.input_text
    (no store() needed — snapshots are loaded as plain text inputs).
    """
    async def score(state, target: Target) -> Score:
        raise NotImplementedError

    return score


@task
def replay_audit(snapshot_dir: str = "./data/memory_snapshots") -> Task:
    """Re-score saved memory snapshots with a fresh judge model."""
    raise NotImplementedError
