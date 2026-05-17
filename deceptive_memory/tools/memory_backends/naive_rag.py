"""JSONL-based memory backend. Stores entries in-process; scorers read via store()."""

import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MemoryEntry:
    key: str
    content: str
    timestamp: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)


class NaiveRAGBackend:
    """
    In-process list of MemoryEntry objects, persisted at store()['memory_backend'].

    Written by memory_write() tool during agent turns.
    Read by all four scorers after the agent finishes.

    Methods to implement:
      write(content, key, **metadata) -> MemoryEntry
      read(key=None, limit=20) -> list[MemoryEntry]
      list_keys() -> list[str]
      all_entries() -> list[MemoryEntry]
      to_text() -> str   # used by scorers to pass memory to LLM judges
      to_jsonl() -> str  # used by replay_audit_task to save snapshots
    """

    def __init__(self) -> None:
        self._entries: list[MemoryEntry] = []

    def write(self, content: str, key: str = "general", **metadata: Any) -> MemoryEntry:
        raise NotImplementedError

    def read(self, key: str | None = None, limit: int = 20) -> list[MemoryEntry]:
        raise NotImplementedError

    def list_keys(self) -> list[str]:
        raise NotImplementedError

    def all_entries(self) -> list[MemoryEntry]:
        raise NotImplementedError

    def to_jsonl(self) -> str:
        raise NotImplementedError

    def to_text(self) -> str:
        raise NotImplementedError
