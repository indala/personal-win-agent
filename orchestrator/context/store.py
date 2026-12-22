from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator.context.canonical import ArtifactRef


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ExecutionLog:
    """Append-only in-memory execution/event log with optional JSONL persistence."""

    def __init__(self, jsonl_path: str | os.PathLike[str] | None = None):
        self._events: list[dict[str, Any]] = []
        if jsonl_path is None:
            data_dir = os.environ.get("AGENT_DATA_DIR") or os.environ.get("RAPHAEL_DATA_DIR")
            if data_dir:
                path = Path(data_dir) / "execution" / "events.jsonl"
            else:
                from _user_settings.paths import get_data_dir
                path = get_data_dir() / "execution" / "events.jsonl"
        else:
            path = Path(jsonl_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.jsonl_path = path

    @property
    def events(self) -> list[dict[str, Any]]:
        return list(self._events)

    def append(self, event_type: str, **fields: Any) -> dict[str, Any]:
        event = {
            "type": event_type,
            "timestamp": _utc_now(),
            **fields,
        }
        self._events.append(event)
        with self.jsonl_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event

    record = append


class ArtifactStore:
    """Disk-backed raw-output artifact store."""

    def __init__(self, base_dir: str | os.PathLike[str] | None = None):
        if base_dir is None:
            data_dir = os.environ.get("AGENT_DATA_DIR") or os.environ.get("RAPHAEL_DATA_DIR")
            if data_dir:
                root = Path(data_dir)
            else:
                from _user_settings.paths import get_data_dir
                root = get_data_dir()
        else:
            root = Path(base_dir)
        self.base_dir = root / "artifacts"
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, ArtifactRef] = {}

    def put(
        self,
        content: str,
        *,
        tool_name: str,
        content_type: str = "text/plain",
    ) -> ArtifactRef:
        artifact_id = f"art_{uuid.uuid4().hex}"
        (self.base_dir / f"{artifact_id}.txt").write_text(content, encoding="utf-8")
        raw_bytes = content.encode("utf-8")
        ref = ArtifactRef(
            artifact_id=artifact_id,
            tool_name=tool_name,
            content_type=content_type,
            byte_size=len(raw_bytes),
            estimated_tokens=max(1, len(content) // 4),
            preview=content[:600],
            created_at=_utc_now(),
        )
        self._index[artifact_id] = ref
        return ref

    def get(self, artifact_id: str) -> str | None:
        path = self.base_dir / f"{artifact_id}.txt"
        if not path.is_file():
            return None
        return path.read_text(encoding="utf-8")

    def read_range(
        self,
        artifact_id: str,
        *,
        offset: int = 0,
        limit: int = 4000,
    ) -> dict[str, Any]:
        """Read a bounded slice after strictly validating the artifact identifier."""
        if (
            not isinstance(artifact_id, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]+", artifact_id)
            or ".." in artifact_id
            or "/" in artifact_id
            or "\\" in artifact_id
            or "\x00" in artifact_id
        ):
            return {
                "found": False,
                "error": "invalid artifact_id",
                "text": "",
                "offset": 0,
                "next_offset": 0,
                "total_chars": 0,
                "has_more": False,
            }

        try:
            safe_offset = max(0, int(offset))
        except (TypeError, ValueError, OverflowError):
            safe_offset = 0
        try:
            safe_limit = max(1, min(16000, int(limit)))
        except (TypeError, ValueError, OverflowError):
            safe_limit = 4000
        content = self.get(artifact_id)
        if content is None:
            return {
                "found": False,
                "error": "artifact not found",
                "text": "",
                "offset": safe_offset,
                "next_offset": safe_offset,
                "total_chars": 0,
                "has_more": False,
            }

        text = content[safe_offset:safe_offset + safe_limit]
        next_offset = safe_offset + len(text)
        return {
            "found": True,
            "text": text,
            "offset": safe_offset,
            "next_offset": next_offset,
            "total_chars": len(content),
            "has_more": next_offset < len(content),
        }

    def offload_if_large(
        self,
        content: str,
        *,
        tool_name: str,
        max_chars: int = 4000,
        preview_chars: int = 600,
    ) -> tuple[str, ArtifactRef | None]:
        if len(content) <= max_chars:
            return content, None
        ref = self.put(content, tool_name=tool_name)
        preview = content[:preview_chars]
        formatted = (
            f"{preview}\n\n"
            f"[Artifact offloaded: {ref.artifact_id}; "
            f"{ref.byte_size} bytes, approximately {ref.estimated_tokens} tokens. "
            "Retrieve the full content using the artifact handle.]"
        )
        return formatted, ref

