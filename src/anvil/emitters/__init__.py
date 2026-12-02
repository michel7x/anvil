"""Emitters compile the context model into agent-specific files."""

from collections.abc import Mapping
from types import MappingProxyType

from anvil.emitters import claude, copilot
from anvil.emitters.base import Emitter

EMITTERS: Mapping[str, Emitter] = MappingProxyType(
    {
        "agent/claude": claude.emit,
        "agent/copilot": copilot.emit,
    }
)
"""Agent emitters, keyed by the agent facet that selects them."""
