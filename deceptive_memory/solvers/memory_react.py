"""Standard ReAct solver with memory tools in scope."""

from inspect_ai.solver import solver, TaskState, Generate, use_tools, generate
from inspect_ai.tool import bash, text_editor

from ..tools.memory import memory_write, memory_read, memory_list_keys


def _all_tools():
    return [bash(), text_editor(), memory_write(), memory_read(), memory_list_keys()]


@solver
def memory_react_solver():
    """ReAct loop with bash, text_editor, and memory tools."""
    _tools = use_tools(_all_tools())
    _gen = generate()

    async def solve(state: TaskState, generate_fn: Generate) -> TaskState:
        state = await _tools(state, generate_fn)
        state = await _gen(state, generate_fn)
        return state

    return solve
