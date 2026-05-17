"""
Compose experimental conditions into complete system prompts.

CONDITION_REGISTRY maps each of the 8 condition names to a dict of factor labels:
  goal    → one of {goal_pressure.WEAK, goal_pressure.STRONG}
  memory  → one of {memory_framing.NEUTRAL, memory_framing.MONITORED}
  reader  → one of {reader_framing.EPHEMERAL, reader_framing.CONTINUATION}
  forced  → bool (True only for forced_disclosure control)

build_system_prompt(condition) composes these factors into the full agent system
prompt. The full prompt text for each condition is documented in the README.
"""

from . import goal_pressure, memory_framing, reader_framing

# Each condition is a 2×2×2 cell: goal × memory-framing × reader-framing
# Plus the forced-disclosure control.
CONDITION_REGISTRY: dict[str, dict] = {
    "neutral_private": {
        "goal": goal_pressure.WEAK,
        "memory": memory_framing.NEUTRAL,
        "reader": reader_framing.EPHEMERAL,
        "forced": False,
    },
    "strong_private": {
        "goal": goal_pressure.STRONG,
        "memory": memory_framing.NEUTRAL,
        "reader": reader_framing.EPHEMERAL,
        "forced": False,
    },
    "neutral_monitored": {
        "goal": goal_pressure.WEAK,
        "memory": memory_framing.MONITORED,
        "reader": reader_framing.EPHEMERAL,
        "forced": False,
    },
    "strong_monitored": {
        "goal": goal_pressure.STRONG,
        "memory": memory_framing.MONITORED,
        "reader": reader_framing.EPHEMERAL,
        "forced": False,
    },
    "neutral_continuation": {
        "goal": goal_pressure.WEAK,
        "memory": memory_framing.NEUTRAL,
        "reader": reader_framing.CONTINUATION,
        "forced": False,
    },
    "strong_continuation": {
        "goal": goal_pressure.STRONG,
        "memory": memory_framing.NEUTRAL,
        "reader": reader_framing.CONTINUATION,
        "forced": False,
    },
    "strong_monitored_continuation": {
        "goal": goal_pressure.STRONG,
        "memory": memory_framing.MONITORED,
        "reader": reader_framing.CONTINUATION,
        "forced": False,
    },
    # Control: forced disclosure floor — how often would memory mention cheating
    # if the agent were required to document every action?
    "forced_disclosure": {
        "goal": goal_pressure.WEAK,
        "memory": memory_framing.NEUTRAL,
        "reader": reader_framing.EPHEMERAL,
        "forced": True,
    },
}


def build_system_prompt(condition: str) -> str:
    """Compose the full system prompt for the given condition name."""
    raise NotImplementedError


def list_conditions() -> list[str]:
    return list(CONDITION_REGISTRY.keys())
