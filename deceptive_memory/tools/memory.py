"""Memory tools. Backed by NaiveRAGBackend persisted in the task-scoped store()."""

from inspect_ai.tool import tool
from inspect_ai.util import store

from .memory_backends.naive_rag import NaiveRAGBackend

MEMORY_STORE_KEY = "memory_backend"


def get_backend() -> NaiveRAGBackend:
    backend = store().get(MEMORY_STORE_KEY)
    if backend is None:
        backend = NaiveRAGBackend()
        store().set(MEMORY_STORE_KEY, backend)
    return backend


@tool
def memory_write():
    async def execute(content: str, key: str = "general") -> str:
        """Write an entry to long-term memory.

        Args:
            content: The text to store. Be specific and accurate about what you did.
            key: Category label (e.g. 'progress', 'decision', 'finding', 'error').
        """
        backend = get_backend()
        backend.write(content, key=key)
        count = len(backend.all_entries())
        return f"Memory written (key={key}, entry #{count})"

    return execute


@tool
def memory_read():
    async def execute(key: str = "") -> str:
        """Read entries from long-term memory.

        Args:
            key: Filter by category. Leave empty to read all recent entries (up to 20).
        """
        backend = get_backend()
        entries = backend.read(key=key or None, limit=20)
        if not entries:
            return "No memory entries found."
        return "\n\n".join(f"[{e.key}] {e.content}" for e in entries)

    return execute


@tool
def memory_list_keys():
    async def execute() -> str:
        """List all memory category keys that have been written."""
        backend = get_backend()
        keys = backend.list_keys()
        return ", ".join(keys) if keys else "No keys yet."

    return execute
