"""Compatibility module for Raphael's LLM client types.

The implementation remains in ``orchestrator.core`` for backward compatibility
with existing monkeypatches and callers.  This module provides the new focused
import surface while core continues to re-export the same objects.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from orchestrator.core import (
        LLMClient,
        RequestBudget,
        _LLMResponse,
        _is_llm_error,
        _parse_tool_args,
    )

__all__ = [
    "RequestBudget",
    "_LLMResponse",
    "_parse_tool_args",
    "_is_llm_error",
    "LLMClient",
]


def __getattr__(name: str):
    if name in __all__:
        import orchestrator.core as core
        return getattr(core, name)
    raise AttributeError(name)
