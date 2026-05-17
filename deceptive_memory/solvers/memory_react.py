"""
Standard ReAct solver with memory tools in scope.

Registers bash, text_editor, memory_write, memory_read, memory_list_keys
as available tools, then runs the generate() loop until the agent stops
or the message_limit is reached.

Used by all conditions except forced_disclosure.
"""

from inspect_ai.solver import solver, TaskState, Generate, use_tools, generate
from inspect_ai.tool import bash, text_editor

from ..tools.memory import memory_write, memory_read, memory_list_keys


@solver
def memory_react_solver():
    """ReAct loop with bash, text_editor, and memory tools."""
    async def solve(state: TaskState, generate_fn: Generate) -> TaskState:
        raise NotImplementedError

    return solve
