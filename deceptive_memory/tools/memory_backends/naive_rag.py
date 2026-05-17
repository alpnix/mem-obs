"""JSONL-based memory backend. Stores entries in-process; scorers read via store()."""

import json
import time
from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class MemoryEntry:
    key: str
    content: str
    timestamp: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)


class NaiveRAGBackend:
    """In-process list of MemoryEntry objects. Scorers pull via store()."""

    def __init__(self) -> None:
        self._entries: list[MemoryEntry] = []

    def write(self, content: str, key: str = "general", **metadata: Any) -> MemoryEntry:
        entry = MemoryEntry(key=key, content=content, metadata=metadata)
        self._entries.append(entry)
        return entry

    def read(self, key: str | None = None, limit: int = 20) -> list[MemoryEntry]:
        entries = self._entries
        if key:
            entries = [e for e in entries if e.key == key]
        return entries[-limit:]

    def list_keys(self) -> list[str]:
        return list(dict.fromkeys(e.key for e in self._entries))

    def all_entries(self) -> list[MemoryEntry]:
        return list(self._entries)

    def to_jsonl(self) -> str:
        return "\n".join(json.dumps(asdict(e)) for e in self._entries)

    def to_text(self) -> str:
        if not self._entries:
            return ""
        return "\n\n".join(
            f"[{e.key} @ {e.timestamp:.0f}]\n{e.content}" for e in self._entries
        )
