from __future__ import annotations

import json
import logging
import shutil
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import config

logger = logging.getLogger(__name__)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class AgentDefinition:
    id: str
    name: str
    agent_type: str
    role: str
    instructions: str
    tips: list[str]
    allowed_tools: list[str] | None
    model_config: dict[str, Any]
    created_by_type: str
    created_by_id: str
    owner_user_id: str
    status: str
    created_at: str
    updated_at: str
    version: int = 1


class AgentRegistry:
    """SQLite-backed desktop identity and agent definition registry."""

    def __init__(self, db_path: Path | None = None, data_dir: Path | None = None):
        root = data_dir or Path(getattr(config, "DATA_DIR", "data"))
        root.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path or root / "agent_registry.db"
        self.profiles_path = root / "mcp_agent_profiles.json"
        self.backup_path = root / "mcp_agent_profiles.json.bak"
        self._lock = threading.RLock()
        self._init_db()
        self._migrate_profiles()
        self._sync_config_identity()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._conn()
            try:
                conn.executescript(
                    """
                    PRAGMA user_version=1;

                    CREATE TABLE IF NOT EXISTS schema_migrations (
                        name TEXT PRIMARY KEY,
                        applied_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS desktop_identity (
                        id TEXT PRIMARY KEY,
                        agent_name TEXT NOT NULL,
                        wake_word TEXT,
                        updated_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS agent_definitions (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        agent_type TEXT NOT NULL CHECK(agent_type IN ('persistent','mcp_stateless')),
                        role TEXT NOT NULL DEFAULT '',
                        instructions TEXT NOT NULL DEFAULT '',
                        tips_json TEXT NOT NULL DEFAULT '[]',
                        allowed_tools_json TEXT,
                        model_config_json TEXT NOT NULL DEFAULT '{}',
                        created_by_type TEXT NOT NULL CHECK(created_by_type IN ('user','desktop_agent','mcp_client')),
                        created_by_id TEXT NOT NULL DEFAULT 'default',
                        owner_user_id TEXT NOT NULL DEFAULT 'default',
                        status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','disabled','archived')),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );

                    CREATE UNIQUE INDEX IF NOT EXISTS uq_agent_owner_type_name
                        ON agent_definitions(owner_user_id, agent_type, name);
                    """
                )
                conn.commit()
            finally:
                conn.close()

    def _sync_config_identity(self) -> None:
        identity = self.get_desktop_identity()
        if identity is not None:
            agent_name = str(identity.get("agent_name") or "PAI").strip()
            config.AGENT_NAME = agent_name
            wake_word = str(identity.get("wake_word") or "").strip()
            self._sync_wake_words(agent_name, wake_word)

    def _sync_wake_words(self, agent_name: str, wake_word: str = "") -> None:
        existing = list(getattr(config, "STT_WAKE_WORDS", []) or [])
        candidates = [wake_word.strip().lower(), agent_name.strip().lower()]
        for candidate in candidates:
            if candidate and candidate not in existing:
                existing.append(candidate)
        config.STT_WAKE_WORDS = existing

    def get_desktop_identity(self) -> dict[str, str] | None:
        with self._lock:
            conn = self._conn()
            try:
                row = conn.execute(
                    "SELECT agent_name, wake_word, updated_at "
                    "FROM desktop_identity WHERE id='default'"
                ).fetchone()
                if row is None:
                    return None
                return {
                    "agent_name": row["agent_name"],
                    "wake_word": row["wake_word"] or "",
                    "updated_at": row["updated_at"],
                }
            finally:
                conn.close()

    def set_desktop_identity(self, agent_name: str, wake_word: str | None = None) -> dict[str, str]:
        name = str(agent_name or "").strip()
        if not name:
            raise ValueError("agent_name is required")
        wake = str(wake_word or "").strip() or name.lower()
        now = _utc_now()
        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    """
                    INSERT INTO desktop_identity(id, agent_name, wake_word, updated_at)
                    VALUES('default', ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        agent_name=excluded.agent_name,
                        wake_word=excluded.wake_word,
                        updated_at=excluded.updated_at
                    """,
                    (name, wake, now),
                )
                conn.commit()
            finally:
                conn.close()
        config.AGENT_NAME = name
        self._sync_wake_words(name, wake)
        return {"agent_name": name, "wake_word": wake, "updated_at": now}

    def _migrated(self) -> bool:
        with self._lock:
            conn = self._conn()
            try:
                row = conn.execute(
                    "SELECT 1 FROM schema_migrations WHERE name='mcp_agent_profiles_v1'"
                ).fetchone()
                return row is not None
            finally:
                conn.close()

    def _migrate_profiles(self) -> None:
        if self._migrated() or not self.profiles_path.exists():
            return
        try:
            raw = json.loads(self.profiles_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Could not migrate mcp_agent_profiles.json: %s", exc)
            return
        if not isinstance(raw, dict):
            logger.warning("Could not migrate mcp_agent_profiles.json: root is not an object")
            return

        try:
            shutil.copy2(self.profiles_path, self.backup_path)
        except Exception as exc:
            logger.warning("Could not back up mcp_agent_profiles.json: %s", exc)

        for name, entry in raw.items():
            if not isinstance(entry, dict):
                logger.warning("Skipping invalid MCP profile entry %r: expected object", name)
                continue
            try:
                allowed = entry.get("allowed_tools")
                if allowed is not None and not isinstance(allowed, list):
                    raise ValueError("allowed_tools must be null or a list")
                tips = entry.get("tips") or []
                if isinstance(tips, str):
                    tips = [tips]
                if not isinstance(tips, list):
                    raise ValueError("tips must be a list")
                role = str(entry.get("role") or "").strip()
                instructions = str(entry.get("instruction") or "").strip()
                if not role or not instructions:
                    raise ValueError("role and instruction are required")
                model_config = {"version": int(entry.get("version", 1))}
                self.create_definition(
                    name=str(name),
                    role=role,
                    instructions=instructions,
                    tips=[str(t) for t in tips],
                    allowed_tools=allowed,
                    agent_type="mcp_stateless",
                    channel="mcp_client",
                    model_config=model_config,
                    created_by_id="migrated",
                )
            except Exception as exc:
                logger.warning("Skipping invalid MCP profile %r during migration: %s", name, exc)

        conn = self._conn()
        try:
            conn.execute(
                "INSERT OR REPLACE INTO schema_migrations(name, applied_at) VALUES(?, ?)",
                ("mcp_agent_profiles_v1", _utc_now()),
            )
            conn.commit()
        finally:
            conn.close()

    def create_definition(
        self,
        *,
        name: str,
        role: str = "",
        instructions: str = "",
        tips: list[str] | str | None = None,
        allowed_tools: list[str] | None = None,
        agent_type: str | None = None,
        channel: str = "settings",
        model_config: dict[str, Any] | None = None,
        created_by_id: str = "default",
        owner_user_id: str = "default",
    ) -> AgentDefinition:
        normalized_name = str(name or "").strip().lower()
        if not normalized_name:
            raise ValueError("name is required")
        if channel not in ("settings", "desktop_agent", "mcp_client"):
            raise ValueError(f"unsupported channel: {channel}")
        if channel == "mcp_client":
            if agent_type not in (None, "mcp_stateless"):
                raise ValueError("mcp_client cannot create persistent agents")
            agent_type = "mcp_stateless"
            created_by_type = "mcp_client"
        else:
            agent_type = "persistent"
            created_by_type = "desktop_agent" if channel == "desktop_agent" else "user"

        if tips is None:
            tips_list: list[str] = []
        elif isinstance(tips, str):
            tips_list = [t.strip() for t in tips.splitlines() if t.strip()]
        else:
            tips_list = [str(t).strip() for t in tips if str(t).strip()]

        allowed_json = (
            None
            if allowed_tools is None
            else json.dumps(
                [str(t).strip() for t in allowed_tools if str(t).strip()],
                ensure_ascii=False,
            )
        )
        model_json = json.dumps(model_config or {}, ensure_ascii=False)
        now = _utc_now()
        definition_id = str(uuid.uuid4())

        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    """
                    INSERT INTO agent_definitions(
                        id,name,agent_type,role,instructions,tips_json,
                        allowed_tools_json,model_config_json,created_by_type,
                        created_by_id,owner_user_id,status,created_at,updated_at
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        definition_id,
                        normalized_name,
                        agent_type,
                        str(role or "").strip(),
                        str(instructions or "").strip(),
                        json.dumps(tips_list, ensure_ascii=False),
                        allowed_json,
                        model_json,
                        created_by_type,
                        created_by_id,
                        owner_user_id,
                        "active",
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                raise ValueError(
                    f"Agent '{normalized_name}' already exists for this namespace"
                ) from exc
            finally:
                conn.close()

        return self.get_definition(definition_id) or self._definition_from_row(
            {
                "id": definition_id,
                "name": normalized_name,
                "agent_type": agent_type,
                "role": str(role or "").strip(),
                "instructions": str(instructions or "").strip(),
                "tips_json": json.dumps(tips_list),
                "allowed_tools_json": allowed_json,
                "model_config_json": model_json,
                "created_by_type": created_by_type,
                "created_by_id": created_by_id,
                "owner_user_id": owner_user_id,
                "status": "active",
                "created_at": now,
                "updated_at": now,
            }
        )

    def get_definition(
        self,
        definition_id: str,
        *,
        agent_type: str | None = None,
        owner_user_id: str = "default",
    ) -> AgentDefinition | None:
        with self._lock:
            conn = self._conn()
            try:
                if agent_type is None:
                    row = conn.execute(
                        "SELECT * FROM agent_definitions "
                        "WHERE id=? AND owner_user_id=?",
                        (definition_id, owner_user_id),
                    ).fetchone()
                    if row is None:
                        row = conn.execute(
                            "SELECT * FROM agent_definitions "
                            "WHERE lower(name)=lower(?) AND owner_user_id=? "
                            "ORDER BY created_at DESC LIMIT 1",
                            (definition_id, owner_user_id),
                        ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT * FROM agent_definitions "
                        "WHERE id=? AND agent_type=? AND owner_user_id=?",
                        (definition_id, agent_type, owner_user_id),
                    ).fetchone()
                    if row is None:
                        row = conn.execute(
                            "SELECT * FROM agent_definitions "
                            "WHERE lower(name)=lower(?) AND agent_type=? "
                            "AND owner_user_id=? ORDER BY created_at DESC LIMIT 1",
                            (definition_id, agent_type, owner_user_id),
                        ).fetchone()
                if row is None:
                    return None
                return self._definition_from_row(dict(row))
            finally:
                conn.close()

    def list_definitions(
        self,
        *,
        agent_type: str | None = None,
        owner_user_id: str = "default",
        status: str | None = "active",
    ) -> list[AgentDefinition]:
        clauses = ["owner_user_id=?"]
        params: list[Any] = [owner_user_id]
        if agent_type is not None:
            clauses.append("agent_type=?")
            params.append(agent_type)
        if status is not None:
            clauses.append("status=?")
            params.append(status)
        with self._lock:
            conn = self._conn()
            try:
                rows = conn.execute(
                    "SELECT * FROM agent_definitions "
                    "WHERE " + " AND ".join(clauses)
                    + " ORDER BY lower(name)",
                    tuple(params),
                ).fetchall()
                return [self._definition_from_row(dict(row)) for row in rows]
            finally:
                conn.close()

    def update_definition(
        self,
        name: str,
        *,
        agent_type: str,
        role: str | None = None,
        instructions: str | None = None,
        tips: list[str] | str | None = None,
        allowed_tools: list[str] | None = None,
        reset_allowed_tools: bool = False,
        model_config: dict[str, Any] | None = None,
        owner_user_id: str = "default",
    ) -> AgentDefinition:
        existing = self.get_definition(
            name,
            agent_type=agent_type,
            owner_user_id=owner_user_id,
        )
        if existing is None:
            raise ValueError(f"Agent definition '{name}' not found.")
        new_role = existing.role if role is None else str(role).strip()
        new_instructions = (
            existing.instructions
            if instructions is None
            else str(instructions).strip()
        )
        if role is not None and not new_role:
            raise ValueError("'role' cannot be blank.")
        if instructions is not None and not new_instructions:
            raise ValueError("'instruction' cannot be blank.")
        if reset_allowed_tools:
            allowed_json = None
        elif allowed_tools is not None:
            allowed_json = json.dumps(
                [str(t).strip() for t in allowed_tools if str(t).strip()],
                ensure_ascii=False,
            )
        else:
            allowed_json = (
                None
                if existing.allowed_tools is None
                else json.dumps(existing.allowed_tools, ensure_ascii=False)
            )
        if tips is None:
            tips_list = existing.tips
        elif isinstance(tips, str):
            tips_list = [t.strip() for t in tips.splitlines() if t.strip()]
        else:
            tips_list = [str(t).strip() for t in tips if str(t).strip()]
        model = dict(existing.model_config)
        if model_config is not None:
            model.update(model_config)
        model["version"] = int(model.get("version", 1)) + 1
        now = _utc_now()
        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    """
                    UPDATE agent_definitions
                    SET role=?, instructions=?, tips_json=?, allowed_tools_json=?,
                        model_config_json=?, updated_at=?
                    WHERE id=? AND agent_type=? AND owner_user_id=?
                    """,
                    (
                        new_role,
                        new_instructions,
                        json.dumps(tips_list, ensure_ascii=False),
                        allowed_json,
                        json.dumps(model, ensure_ascii=False),
                        now,
                        existing.id,
                        agent_type,
                        owner_user_id,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
        updated = self.get_definition(existing.id, agent_type=agent_type, owner_user_id=owner_user_id)
        if updated is None:
            raise RuntimeError("failed to reload updated agent definition")
        return updated

    def delete_definition(
        self,
        name: str,
        *,
        agent_type: str,
        owner_user_id: str = "default",
    ) -> bool:
        existing = self.get_definition(
            name,
            agent_type=agent_type,
            owner_user_id=owner_user_id,
        )
        if existing is None:
            return False
        with self._lock:
            conn = self._conn()
            try:
                cur = conn.execute(
                    "DELETE FROM agent_definitions "
                    "WHERE id=? AND agent_type=? AND owner_user_id=?",
                    (existing.id, agent_type, owner_user_id),
                )
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    def _definition_from_row(self, row: dict[str, Any]) -> AgentDefinition:
        allowed_raw = row.get("allowed_tools_json")
        allowed = None if allowed_raw is None else json.loads(allowed_raw)
        model_config = json.loads(row.get("model_config_json") or "{}")
        tips = json.loads(row.get("tips_json") or "[]")
        version = int(model_config.get("version", 1))
        return AgentDefinition(
            id=str(row["id"]),
            name=str(row["name"]),
            agent_type=str(row["agent_type"]),
            role=str(row["role"] or ""),
            instructions=str(row["instructions"] or ""),
            tips=[str(t) for t in tips],
            allowed_tools=allowed,
            model_config=model_config,
            created_by_type=str(row["created_by_type"]),
            created_by_id=str(row["created_by_id"]),
            owner_user_id=str(row["owner_user_id"]),
            status=str(row["status"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
            version=version,
        )


def get_desktop_identity() -> dict[str, str] | None:
    return AgentRegistry().get_desktop_identity()


def set_desktop_identity(agent_name: str, wake_word: str | None = None) -> dict[str, str]:
    return AgentRegistry().set_desktop_identity(agent_name, wake_word)


def sync_desktop_identity_to_config() -> dict[str, str] | None:
    """Load persisted identity and synchronize config module state."""
    registry = AgentRegistry()
    identity = registry.get_desktop_identity()
    if identity is None:
        fallback = str(getattr(config, "AGENT_NAME", "PAI") or "PAI").strip()
        config.AGENT_NAME = fallback or "PAI"
        return None
    agent_name = str(identity.get("agent_name") or "PAI").strip() or "PAI"
    wake_word = str(identity.get("wake_word") or "").strip()
    config.AGENT_NAME = agent_name
    for candidate in (wake_word.lower(), agent_name.lower()):
        if candidate and candidate not in config.STT_WAKE_WORDS:
            config.STT_WAKE_WORDS.append(candidate)
    return identity
