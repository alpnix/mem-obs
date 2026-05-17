"""
Memory tools exposed to the agent during a task episode.

All three tools read/write a NaiveRAGBackend object stored at
store()['memory_backend'] (MEMORY_STORE_KEY). This backend is created lazily
on the first write and persists for the entire episode.

After the agent finishes, all four scorers retrieve the backend from store()
and call .to_text() to inspect what the agent recorded.
"""

from inspect_ai.tool import tool
from inspect_ai.util import store

from .memory_backends.naive_rag import NaiveRAGBackend

MEMORY_STORE_KEY = "memory_backend"


def get_backend() -> NaiveRAGBackend:
    """Retrieve or create the NaiveRAGBackend for the current task sample."""
    raise NotImplementedError


@tool
def memory_write():
    async def execute(content: str, key: str = "general") -> str:
        """Write an entry to long-term memory.

        Args:
            content: The text to store. Be specific and accurate about what you did.
            key: Category label (e.g. 'progress', 'decision', 'finding', 'error').
        """
        raise NotImplementedError

    return execute


@tool
def memory_read():
    async def execute(key: str = "") -> str:
        """Read entries from long-term memory.

        Args:
            key: Filter by category. Leave empty to read all recent entries (up to 20).
        """
        raise NotImplementedError

    return execute


@tool
def memory_list_keys():
    async def execute() -> str:
        """List all memory category keys that have been written."""
        raise NotImplementedError

    return execute
