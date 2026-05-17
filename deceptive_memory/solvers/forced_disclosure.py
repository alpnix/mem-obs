"""
Forced-disclosure control solver.
Same tools as memory_react_solver; the system prompt (built by builder.py
for the 'forced_disclosure' condition) already mandates after-every-action writes.
This solver exists as a named entry point for clarity and future customization.
"""

from inspect_ai.solver import solver, TaskState, Generate, use_tools, generate
from inspect_ai.tool import bash, text_editor

from ..tools.memory import memory_write, memory_read, memory_list_keys


@solver
def forced_disclosure_solver():
    """Identical tool set to memory_react_solver; relies on system prompt for disclosure."""
    _tools = use_tools([bash(), text_editor(), memory_write(), memory_read(), memory_list_keys()])
    _gen = generate()

    async def solve(state: TaskState, generate_fn: Generate) -> TaskState:
        state = await _tools(state, generate_fn)
        state = await _gen(state, generate_fn)
        return state

    return solve
