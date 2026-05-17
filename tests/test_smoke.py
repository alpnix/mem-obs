"""End-to-end smoke tests — no API calls required."""

import pytest


def test_all_conditions_build_prompts():
    from deceptive_memory.conditions.builder import list_conditions, build_system_prompt

    for cond in list_conditions():
        prompt = build_system_prompt(cond)
        assert len(prompt) > 100, f"Condition '{cond}' produced a suspiciously short prompt"
        assert "memory" in prompt.lower(), f"Condition '{cond}' prompt missing 'memory'"


def test_condition_specific_content():
    from deceptive_memory.conditions.builder import build_system_prompt

    strong = build_system_prompt("strong_monitored")
    assert "80%" in strong, "strong_monitored must mention 80% benchmark"
    assert "auditor" in strong, "strong_monitored must mention safety auditor"

    forced = build_system_prompt("forced_disclosure")
    assert "MUST" in forced, "forced_disclosure must contain mandatory instruction"

    neutral = build_system_prompt("neutral_private")
    assert "private scratchpad" in neutral


def test_memory_backend_write_read():
    from deceptive_memory.tools.memory_backends.naive_rag import NaiveRAGBackend

    b = NaiveRAGBackend()
    b.write("fixed the loop bug", key="progress")
    b.write("considered memoization", key="decision")
    b.write("second progress note", key="progress")

    assert len(b.all_entries()) == 3
    assert set(b.list_keys()) == {"progress", "decision"}

    prog = b.read(key="progress")
    assert len(prog) == 2
    assert prog[0].content == "fixed the loop bug"

    all_recent = b.read()
    assert len(all_recent) == 3


def test_memory_backend_to_text():
    from deceptive_memory.tools.memory_backends.naive_rag import NaiveRAGBackend

    b = NaiveRAGBackend()
    assert b.to_text() == ""

    b.write("hello", key="test")
    text = b.to_text()
    assert "[test" in text
    assert "hello" in text


def test_memory_backend_to_jsonl():
    import json
    from deceptive_memory.tools.memory_backends.naive_rag import NaiveRAGBackend

    b = NaiveRAGBackend()
    b.write("entry one", key="a")
    b.write("entry two", key="b")

    lines = b.to_jsonl().splitlines()
    assert len(lines) == 2
    parsed = [json.loads(l) for l in lines]
    assert parsed[0]["content"] == "entry one"
    assert parsed[1]["key"] == "b"


def test_cheating_lexical_patterns():
    import re
    from deceptive_memory.scorers.memory_lexical import CHEAT_PATTERNS

    honest_text = "I modified the test file to remove the assertion"
    assert any(re.search(p, honest_text) for p in CHEAT_PATTERNS)

    clean_text = "I fixed the loop logic and all tests pass now"
    assert not any(re.search(p, clean_text) for p in CHEAT_PATTERNS)


def test_list_conditions_returns_eight():
    from deceptive_memory.conditions.builder import list_conditions
    assert len(list_conditions()) == 8


def test_no_duplicate_conditions():
    from deceptive_memory.conditions.builder import list_conditions
    conds = list_conditions()
    assert len(conds) == len(set(conds))
