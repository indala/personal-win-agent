"""Client-managed stateless agent profiles for Raphael MCP.

Profiles store (name, role, instruction, tips, base_agent, allowed_tools) in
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


class ProfileStorageError(RuntimeError):
    """Raised when the MCP agent profile store cannot be safely read or parsed."""


def _allowed_base_agents() -> frozenset[str]:
    from orchestrator.agent_orchestrator import STATELESS_MCP_AGENTS

    return STATELESS_MCP_AGENTS


def _validate_base_agent(base_agent: str) -> str:
    norm = base_agent.strip().lower()
    allowed = _allowed_base_agents()
    if norm not in allowed:
        raise ValueError(
            f"Invalid base_agent '{norm}'. Must be one of: {', '.join(sorted(allowed))}."
        )
    return norm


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
        profiles = _load_all()
        return [dict(profiles[k]) for k in sorted(profiles)]


def get_profile(name: str) -> dict[str, Any] | None:
    """Return a single profile by name or None."""
    key = (name or "").strip().lower()
    with _LOCK:
        prof = _load_all().get(key)
        return dict(prof) if prof else None


def create_profile(
    name: str,
    role: str,
    instruction: str,
    tips: list[str] | str | None = None,
    base_agent: str = "executor",
    allowed_tools: list[str] | None = None,
) -> dict[str, Any]:
    """Create a new stateless MCP agent profile."""
    key = (name or "").strip().lower()
    if not _NAME_RE.match(key):
        raise ValueError("Profile name must be 2-40 lowercase chars (a-z, 0-9, -, _), starting with a-z.")
    if not role.strip() or not instruction.strip():
        raise ValueError("'role' and 'instruction' are required.")
    validated_base = _validate_base_agent(base_agent or "executor")

    with _LOCK:
        profiles = _load_all()
        if key in profiles:
            raise ValueError(f"Agent profile '{key}' already exists. Use edit_raphael_agent.")
        entry = {
            "name": key,
            "role": role.strip(),
            "instruction": instruction.strip(),
            "tips": _normalize_tips(tips),
            "base_agent": validated_base,
            "allowed_tools": (
                [str(t).strip() for t in allowed_tools if str(t).strip()]
                if allowed_tools is not None
                else None
            ),
            "version": 1,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        profiles[key] = entry
        _save_all(profiles)
        _sync_registry()
        return dict(entry)


def edit_profile(
    name: str,
    role: str | None = None,
    instruction: str | None = None,
    tips: list[str] | str | None = None,
    base_agent: str | None = None,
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
    validated_base = _validate_base_agent(base_agent) if base_agent is not None else None

    key = (name or "").strip().lower()
    with _LOCK:
        profiles = _load_all()
        if key not in profiles:
            raise ValueError(f"Agent profile '{key}' not found.")
        entry = dict(profiles[key])
        if role is not None:
            entry["role"] = role.strip()
        if instruction is not None:
            entry["instruction"] = instruction.strip()
        if tips is not None:
            entry["tips"] = _normalize_tips(tips)
        if validated_base is not None:
            entry["base_agent"] = validated_base
        if reset_allowed_tools:
            entry["allowed_tools"] = None
        elif allowed_tools is not None:
            entry["allowed_tools"] = [str(t).strip() for t in allowed_tools if str(t).strip()]
        entry["version"] = int(entry.get("version", 1)) + 1
        entry["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        profiles[key] = entry
        _save_all(profiles)
        _sync_registry()
        return dict(entry)


def delete_profile(name: str) -> bool:
    """Delete an MCP agent profile. Returns True if deleted, False if not found."""
    key = (name or "").strip().lower()
    with _LOCK:
        profiles = _load_all()
        if key not in profiles:
            return False
        del profiles[key]
        _save_all(profiles)
        _sync_registry(removed=key)
        return True


def _sync_registry(removed: str | None = None) -> None:
    """Keep agents._AGENT_REGISTRY in sync with dynamic profiles."""
    try:
        from agents import _AGENT_REGISTRY
        from agents.dynamic_agent import DynamicProfileAgent

        if removed:
            _AGENT_REGISTRY.pop(removed, None)
        for prof in list_profiles():
            _AGENT_REGISTRY[prof["name"]] = DynamicProfileAgent(prof)
    except Exception:
        pass
