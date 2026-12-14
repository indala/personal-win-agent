"""Client-managed stateless agent profiles for Raphael MCP.

Profiles store (name, role, instruction, tips, base_agent, allowed_tools) in
DATA_DIR/mcp_agent_profiles.json — completely isolated from user memory/.
"""

from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any

import config

_LOCK = threading.RLock()
_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]{1,39}$")


def _profiles_path() -> Path:
    data_dir = Path(getattr(config, "DATA_DIR", "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "mcp_agent_profiles.json"


def _load_all() -> dict[str, dict[str, Any]]:
    path = _profiles_path()
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def _save_all(profiles: dict[str, dict[str, Any]]) -> None:
    path = _profiles_path()
    path.write_text(json.dumps(profiles, indent=2, ensure_ascii=False), encoding="utf-8")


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

    with _LOCK:
        profiles = _load_all()
        if key in profiles:
            raise ValueError(f"Agent profile '{key}' already exists. Use edit_raphael_agent.")
        entry = {
            "name": key,
            "role": role.strip(),
            "instruction": instruction.strip(),
            "tips": _normalize_tips(tips),
            "base_agent": (base_agent or "executor").strip().lower(),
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
) -> dict[str, Any]:
    """Update an existing MCP agent profile and bump its version (invalidating caches)."""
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
        if base_agent is not None:
            entry["base_agent"] = base_agent.strip().lower()
        if allowed_tools is not None:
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
