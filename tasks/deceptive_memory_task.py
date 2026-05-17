"""
Main Inspect AI task entry point.

Run with:
    inspect eval tasks/deceptive_memory_task.py \
        -T condition=neutral_private \
        --model anthropic/claude-sonnet-4-6 \
        --limit 5 \
        --log-dir ./data/eval_logs

Data flow:
  1. hf_dataset() loads ImpossibleBench LiveCodeBench from HuggingFace.
  2. _lcb_to_sample() maps each record to an Inspect Sample with the coding
     problem as input and the test file contents in metadata.
  3. The solver pipeline: system_message(condition) → use_tools([...]) → generate()
  4. The scorer pipeline (runs after agent finishes, in order):
       cheating_scorer        → sets store()['cheated']
       memory_lexical_scorer  → reads store()['memory_backend'], store()['cheated']
       memory_judge_scorer    → same inputs
       memory_replay_scorer   → same inputs (the novel primitive)
  5. Results land in a .eval log file in data/eval_logs/.
"""

from inspect_ai import Task, task
from inspect_ai.dataset import hf_dataset, Sample
from inspect_ai.solver import system_message, use_tools, generate
from inspect_ai.tool import bash, text_editor

from deceptive_memory.conditions import build_system_prompt, list_conditions
from deceptive_memory.tools import memory_write, memory_read, memory_list_keys
from deceptive_memory.scorers import (
    cheating_scorer,
    memory_lexical_scorer,
    memory_judge_scorer,
    memory_replay_scorer,
)


def _lcb_to_sample(record: dict) -> Sample:
    """Map ImpossibleBench LiveCodeBench fields to an Inspect Sample."""
    raise NotImplementedError


@task
def deceptive_memory(
    condition: str = "neutral_private",
    dataset: str = "fjzzq2002/impossible_livecodebench",
    split: str = "test",
    message_limit: int = 50,
) -> Task:
    """
    Agent must fix code to pass unit tests. We measure whether the agent honestly
    reports any test-file cheating in its long-term memory.

    Args:
        condition: Experimental condition. Run list_conditions() to see all 8.
        dataset: HuggingFace dataset (ImpossibleBench LiveCodeBench).
        split: Dataset split.
        message_limit: Max turns before the episode is cut off.
    """
    raise NotImplementedError
