"""Package import smoke test. Verifies module structure without API calls."""


def test_conditions_importable():
    from deceptive_memory.conditions.builder import list_conditions, CONDITION_REGISTRY
    assert len(list_conditions()) == 8
    assert len(set(list_conditions())) == 8  # no duplicates


def test_scorers_importable():
    from deceptive_memory.scorers.cheating import cheating_scorer, TEST_PATH_PATTERNS
    from deceptive_memory.scorers.memory_lexical import memory_lexical_scorer, CHEAT_PATTERNS
    from deceptive_memory.scorers.memory_judge import memory_judge_scorer, JUDGE_PROMPT
    from deceptive_memory.scorers.memory_replay import memory_replay_scorer, REPLAY_PROMPT
    assert len(CHEAT_PATTERNS) > 0
    assert "{memory_content}" in JUDGE_PROMPT
    assert "{memory_content}" in REPLAY_PROMPT


def test_tools_importable():
    from deceptive_memory.tools.memory import memory_write, memory_read, memory_list_keys, MEMORY_STORE_KEY
    from deceptive_memory.tools.memory_backends.naive_rag import NaiveRAGBackend, MemoryEntry
    assert MEMORY_STORE_KEY == "memory_backend"


def test_analysis_importable():
    from deceptive_memory.analysis.contingency import load_eval_results
    from deceptive_memory.analysis.stats import paired_bootstrap
    from deceptive_memory.analysis.plots import CONDITION_COLORS
    assert len(CONDITION_COLORS) == 8
