"""Client-managed stateless agent profiles for Raphael MCP.

Profiles store (name, role, instruction, tips, allowed_tools) in
DATA_DIR/mcp_agent_profiles.json — completely isolated from user memory/.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

import config

_LOCK = threading.RLock()
_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]{1,39}$")


def _registry():
    from agents.registry import AgentRegistry
    return AgentRegistry()


def _definition_to_profile(definition) -> dict[str, Any]:
    allowed = definition.allowed_tools
    return {
        "name": definition.name,
        "role": definition.role,
        "instruction": definition.instructions,
        "tips": list(definition.tips),
        "allowed_tools": allowed,
        "version": int(definition.version),
        "created_at": definition.created_at,
        "updated_at": definition.updated_at,
    }


class ProfileStorageError(RuntimeError):
    """Raised when the MCP agent profile store cannot be safely read or parsed."""


def _profiles_path() -> Path:
    data_dir = Path(getattr(config, "DATA_DIR", "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "mcp_agent_profiles.json"


def _load_all() -> dict[str, dict[str, Any]]:
    path = _profiles_path()
    if not path.exists():
        return {}
    try:
        text = path.read_text(encoding="utf-8")
        raw = json.loads(text)
    except Exception as exc:
        raise ProfileStorageError(
            f"Failed to load MCP agent profiles from '{path}': {exc}. "
            "Original file was preserved."
        ) from exc
    if not isinstance(raw, dict):
        raise ProfileStorageError(
            f"Corrupted MCP agent profiles in '{path}': expected JSON object, got {type(raw).__name__}."
        )
    for k, v in raw.items():
        if not isinstance(k, str) or not isinstance(v, dict):
            raise ProfileStorageError(
                f"Corrupted MCP agent profile entry '{k}' in '{path}': expected object."
            )
    return raw


def _save_all(profiles: dict[str, dict[str, Any]]) -> None:
    path = _profiles_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(profiles, indent=2, ensure_ascii=False)
    fd, tmp_name = tempfile.mkstemp(prefix=".mcp_profiles_", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _normalize_tips(tips: list[str] | str | None) -> list[str]:
    if tips is None:
        return []
    if isinstance(tips, str):
        return [t.strip() for t in tips.splitlines() if t.strip()]
    return [str(t).strip() for t in tips if str(t).strip()]


def list_profiles() -> list[dict[str, Any]]:
    """Return all client-created MCP agent profiles."""
    with _LOCK:
        # Preserve legacy corrupt-file error behavior for existing callers/tests.
        path = _profiles_path()
        if path.exists():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict):
                    raise ProfileStorageError(
                        f"Corrupted MCP agent profiles in '{path}': expected JSON object."
                    )
            except ProfileStorageError:
                raise
            except Exception as exc:
                raise ProfileStorageError(
                    f"Failed to load MCP agent profiles from '{path}': {exc}. "
                    "Original file was preserved."
                ) from exc
        registry = _registry()
        return [
            _definition_to_profile(definition)
            for definition in registry.list_definitions(
                agent_type="mcp_stateless",
                owner_user_id="default",
            )
        ]


def get_profile(name: str) -> dict[str, Any] | None:
    """Return a single profile by name or None."""
    key = (name or "").strip().lower()
    with _LOCK:
        definition = _registry().get_definition(
            key,
            agent_type="mcp_stateless",
            owner_user_id="default",
        )
        return _definition_to_profile(definition) if definition is not None else None


def create_profile(
    name: str,
    role: str,
    instruction: str,
    tips: list[str] | str | None = None,
    allowed_tools: list[str] | None = None,
) -> dict[str, Any]:
    """Create a new stateless MCP agent profile."""
    key = (name or "").strip().lower()
    if not _NAME_RE.match(key):
        raise ValueError("Profile name must be 2-40 lowercase chars (a-z, 0-9, -, _), starting with a-z.")
    if not role.strip() or not instruction.strip():
        raise ValueError("'role' and 'instruction' are required.")
    with _LOCK:
        registry = _registry()
        if registry.get_definition(
            key,
            agent_type="mcp_stateless",
            owner_user_id="default",
        ) is not None:
            raise ValueError(f"Agent profile '{key}' already exists. Use edit_raphael_agent.")
        definition = registry.create_definition(
            name=key,
            role=role,
            instructions=instruction,
            tips=_normalize_tips(tips),
            allowed_tools=allowed_tools,
            agent_type="mcp_stateless",
            channel="mcp_client",
            model_config={"version": 1},
        )
        # Backward-compatible mirror for legacy callers/tests. Registry remains authoritative.
        profiles = _load_all() if _profiles_path().exists() else {}
        profiles[key] = _definition_to_profile(definition)
        _save_all(profiles)
        _sync_registry()
        return _definition_to_profile(definition)


def edit_profile(
    name: str,
    role: str | None = None,
    instruction: str | None = None,
    tips: list[str] | str | None = None,
    allowed_tools: list[str] | None = None,
    reset_allowed_tools: bool = False,
) -> dict[str, Any]:
    """Update an existing MCP agent profile and bump its version (invalidating caches)."""
    if reset_allowed_tools and allowed_tools is not None:
        raise ValueError("Cannot specify both 'allowed_tools' and 'reset_allowed_tools=True'.")
    if role is not None and not role.strip():
        raise ValueError("'role' cannot be blank.")
    if instruction is not None and not instruction.strip():
        raise ValueError("'instruction' cannot be blank.")
    key = (name or "").strip().lower()
    with _LOCK:
        registry = _registry()
        existing = registry.get_definition(
            key,
            agent_type="mcp_stateless",
            owner_user_id="default",
        )
        if existing is None:
            raise ValueError(f"Agent profile '{key}' not found.")
        definition = registry.update_definition(
            key,
            agent_type="mcp_stateless",
            role=role,
            instructions=instruction,
            tips=tips,
            allowed_tools=allowed_tools,
            reset_allowed_tools=reset_allowed_tools,
        )
        profiles = _load_all() if _profiles_path().exists() else {}
        profiles[key] = _definition_to_profile(definition)
        _save_all(profiles)
        _sync_registry()
        return _definition_to_profile(definition)


def delete_profile(name: str) -> bool:
    """Delete an MCP agent profile. Returns True if deleted, False if not found."""
    key = (name or "").strip().lower()
    with _LOCK:
        path = _profiles_path()
        if not path.exists():
            return False
        profiles = _load_all()
        if key not in profiles:
            return False
        deleted = _registry().delete_definition(
            key,
            agent_type="mcp_stateless",
            owner_user_id="default",
        )
        if deleted:
            profiles.pop(key, None)
            _save_all(profiles)
            _sync_registry(removed=key)
        return deleted


def _sync_registry(removed: str | None = None) -> None:
    """Keep agents._AGENT_REGISTRY in sync with dynamic profiles."""
    try:
        from agents import _AGENT_REGISTRY
        from agents.dynamic_agent import DynamicProfileAgent

        if removed:
            _AGENT_REGISTRY.pop(removed, None)
        for prof in list_profiles():
            prof_with_type = dict(prof)
            prof_with_type["agent_type"] = "mcp_stateless"
            _AGENT_REGISTRY[prof["name"]] = DynamicProfileAgent(prof_with_type)
    except Exception:
        pass
