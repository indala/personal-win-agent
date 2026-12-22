"""Immutable per-request memory scope with fail-closed unresolved-speaker behavior."""

from __future__ import annotations

import contextvars
from concurrent.futures import Executor, Future
import json
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import config


class ProfileResolutionRequired(RuntimeError):
    """Raised when profile-scoped memory is requested before speaker resolution."""


@dataclass(frozen=True)
class MemoryScope:
    profile_id: str | None
    outcome: str
    display_name: str = ""
    guest_session_id: str | None = None
    memory_enabled: bool = True


DEFAULT_MEMORY_SCOPE = MemoryScope("default", "known", "Default")
UNRESOLVED_MEMORY_SCOPE = MemoryScope(None, "unresolved", memory_enabled=False)
_scope_var: contextvars.ContextVar[MemoryScope | None] = contextvars.ContextVar(
    "agent_memory_scope",
    default=None,
)


def new_guest_scope() -> MemoryScope:
    guest_id = uuid.uuid4().hex
    return MemoryScope(
        profile_id=f"guest-{guest_id}",
        outcome="guest",
        display_name="Guest",
        guest_session_id=guest_id,
        memory_enabled=False,
    )


def _speaker_profiles_exist() -> bool:
    index_path = Path(config.DATA_DIR) / "speaker_profiles" / "profiles.json"
    if not index_path.exists():
        return False
    try:
        profiles = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    if not isinstance(profiles, dict):
        return True
    entries = profiles.get("profiles")
    return not isinstance(entries, list) or bool(entries)


def current_memory_scope() -> MemoryScope:
    scope = _scope_var.get()
    if scope is not None:
        return scope
    return UNRESOLVED_MEMORY_SCOPE if _speaker_profiles_exist() else DEFAULT_MEMORY_SCOPE


def require_memory_scope() -> MemoryScope:
    scope = current_memory_scope()
    if not scope.memory_enabled or not scope.profile_id:
        raise ProfileResolutionRequired(
            "Speaker profile resolution is required before accessing memory."
        )
    return scope


def resolve_profile_id(profile_id: str | None = None) -> str:
    scope = require_memory_scope()
    if profile_id is not None and profile_id != scope.profile_id:
        raise ProfileResolutionRequired(
            "The requested memory profile does not match this immutable request scope."
        )
    return scope.profile_id


@contextmanager
def use_memory_scope(scope: MemoryScope) -> Iterator[MemoryScope]:
    if scope.outcome == "unresolved" or not scope.profile_id:
        raise ProfileResolutionRequired("Cannot enter an unresolved memory scope.")
    token = _scope_var.set(scope)
    try:
        yield scope
    finally:
        _scope_var.reset(token)


def submit_with_memory_scope(
    executor: Executor,
    function,
    /,
    *args,
    **kwargs,
) -> Future:
    """Submit work with this immutable request's memory scope propagated."""
    context = contextvars.copy_context()
    return executor.submit(context.run, function, *args, **kwargs)


def run_with_memory_scope(function, /, *args, **kwargs):
    """Run a child-thread target with the caller's immutable memory scope."""
    scope = current_memory_scope()
    with use_memory_scope(scope):
        return function(*args, **kwargs)
