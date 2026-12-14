"""Redacted, non-fatal tool-usage recorder for Phase 6 pruning evidence.

Stores ONLY redacted event metadata in SQLite:
  - ``tool_name`` (exact schema name, including ``mcp_*``)
  - ``caller_surface`` (``tool_executor`` | ``raphael_mcp_server``)
  - ``provider_kind`` (``native`` | ``generated`` | ``mcp`` | ``unknown``)
  - ``outcome`` (``success`` | ``cache_hit`` | ``denied`` | ``failed`` | ``unknown_outcome``)
  - ``duration_ms`` (float)
  - ``timestamp_utc`` (ISO-8601 UTC string)

Never stores arguments, results, prompts, or file/message content.

Storage location:
  ``<DATA_DIR>/tool_usage.db`` (defaults to ``data/tool_usage.db`` via ``config.DATA_DIR``).

Clearing records:
  Call ``orchestrator.tool_usage.clear_tool_usage()`` or delete ``data/tool_usage.db``.
"""

from __future__ import annotations

import contextlib
import logging
import re
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

OUTCOME_SUCCESS = "success"
OUTCOME_CACHE_HIT = "cache_hit"
OUTCOME_DENIED = "denied"
OUTCOME_FAILED = "failed"
OUTCOME_UNKNOWN = "unknown_outcome"
UNKNOWN_TOOL_MARKER = "<unknown>"
_MAX_TOOL_NAME_LEN = 128
_VALID_TOOL_NAME_RE = re.compile(r"^[A-Za-z0-9_.:-]+$")

VALID_OUTCOMES = frozenset({
    OUTCOME_SUCCESS,
    OUTCOME_CACHE_HIT,
    OUTCOME_DENIED,
    OUTCOME_FAILED,
    OUTCOME_UNKNOWN,
})

_DB_LOCK = threading.Lock()
_INITIALIZED_PATHS: set[Path] = set()


def get_usage_db_path() -> Path:
    """Return the SQLite database path for redacted tool-usage records."""
    try:
        import config

        data_dir = Path(getattr(config, "DATA_DIR", "data"))
    except Exception:
        data_dir = Path("data")
    return data_dir / "tool_usage.db"


def sanitize_tool_name(tool_name: str) -> str:
    """Validate and bound a tool name before persistence."""
    cleaned = str(tool_name).strip()
    if (
        not cleaned
        or len(cleaned) > _MAX_TOOL_NAME_LEN
        or not _VALID_TOOL_NAME_RE.fullmatch(cleaned)
    ):
        return UNKNOWN_TOOL_MARKER
    return cleaned


def resolve_provider_kind(tool_name: str, *, reg_kind: str | None = None) -> str:
    """Determine ``provider_kind`` without inspecting arguments or content."""
    if tool_name.startswith("mcp_"):
        return "mcp"
    if reg_kind in {"native", "generated"}:
        return reg_kind
    return "unknown"


def classify_result_outcome(result_text: str) -> str:
    """Infer outcome category from a returned tool string without storing content."""
    if result_text.startswith("Error:"):
        if "outcome unknown" in result_text.lower():
            return OUTCOME_UNKNOWN
        return OUTCOME_FAILED
    return OUTCOME_SUCCESS


def _ensure_schema(conn: sqlite3.Connection, db_path: Path) -> None:
    if db_path in _INITIALIZED_PATHS:
        return
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tool_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool_name TEXT NOT NULL,
            caller_surface TEXT NOT NULL,
            provider_kind TEXT NOT NULL,
            outcome TEXT NOT NULL,
            duration_ms REAL NOT NULL,
            timestamp_utc TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_tool_usage_name_ts "
        "ON tool_usage (tool_name, timestamp_utc)"
    )
    conn.commit()
    _INITIALIZED_PATHS.add(db_path)


def record_tool_usage(
    tool_name: str,
    *,
    caller_surface: str,
    provider_kind: str,
    outcome: str,
    duration_ms: float = 0.0,
    db_path: Path | str | None = None,
) -> None:
    """Persist a single redacted tool-usage event. Never raises."""
    try:
        if outcome not in VALID_OUTCOMES:
            outcome = OUTCOME_FAILED
        safe_name = (
            UNKNOWN_TOOL_MARKER
            if tool_name == UNKNOWN_TOOL_MARKER
            else sanitize_tool_name(tool_name)
        )
        target_path = Path(db_path) if db_path is not None else get_usage_db_path()
        ts = datetime.now(UTC).isoformat()
        with _DB_LOCK:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with contextlib.closing(sqlite3.connect(target_path, timeout=2.0)) as conn:
                _ensure_schema(conn, target_path)
                conn.execute(
                    """
                    INSERT INTO tool_usage (
                        tool_name, caller_surface, provider_kind,
                        outcome, duration_ms, timestamp_utc
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        safe_name,
                        str(caller_surface),
                        str(provider_kind),
                        str(outcome),
                        float(duration_ms),
                        ts,
                    ),
                )
                conn.commit()
    except Exception as exc:
        logger.debug("Non-fatal tool-usage recording failure: %s", exc)


def get_tool_usage_summary(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Return aggregated usage counts grouped by tool, surface, provider, and outcome."""
    target_path = Path(db_path) if db_path is not None else get_usage_db_path()
    if not target_path.exists():
        return []
    with _DB_LOCK, contextlib.closing(sqlite3.connect(target_path, timeout=2.0)) as conn:
        _ensure_schema(conn, target_path)
        rows = conn.execute(
            """
            SELECT tool_name, caller_surface, provider_kind, outcome,
                   COUNT(*) AS call_count,
                   ROUND(AVG(duration_ms), 2) AS avg_duration_ms,
                   MAX(timestamp_utc) AS last_seen_utc
            FROM tool_usage
            GROUP BY tool_name, caller_surface, provider_kind, outcome
            ORDER BY call_count DESC, tool_name ASC
            """
        ).fetchall()
    return [
        {
            "tool_name": r[0],
            "caller_surface": r[1],
            "provider_kind": r[2],
            "outcome": r[3],
            "call_count": r[4],
            "avg_duration_ms": r[5],
            "last_seen_utc": r[6],
        }
        for r in rows
    ]


def clear_tool_usage(db_path: Path | str | None = None) -> int:
    """Delete all recorded tool-usage events and return the number of rows removed."""
    target_path = Path(db_path) if db_path is not None else get_usage_db_path()
    if not target_path.exists():
        return 0
    with _DB_LOCK, contextlib.closing(sqlite3.connect(target_path, timeout=2.0)) as conn:
        _ensure_schema(conn, target_path)
        cur = conn.execute("DELETE FROM tool_usage")
        conn.commit()
        return int(cur.rowcount or 0)
