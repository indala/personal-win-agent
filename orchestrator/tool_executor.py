"""Compatibility module for Raphael's shared tool executor."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from orchestrator.core import ToolExecutor

__all__ = ["ToolExecutor"]


def __getattr__(name: str):
    if name == "ToolExecutor":
        import orchestrator.core as core
        return core.ToolExecutor
    raise AttributeError(name)
