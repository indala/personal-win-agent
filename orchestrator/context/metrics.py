from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ContextMetricsRecord:
    request_id: str
    timestamp: str
    provider: str
    model: str
    input_tokens: int = 0
    cached_input_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    estimated_context_tokens: int = 0
    static_prefix_hash: str = ""
    checkpoint_version: int = 0
    compaction_tier: str = ""
    offloaded_artifacts_count: int = 0
    latency_ms: float = 0.0
    failover_from: str = ""
    failover_to: str = ""
    failover_reason: str = ""
    outcome: str = ""


class MetricsLogger:
    """Writes only normalized, redacted context metrics."""

    def __init__(
        self,
        log_path: str | os.PathLike[str] | None = None,
        in_memory: bool = False,
    ):
        self.records: list[dict[str, Any]] = []
        self.in_memory = in_memory
        if log_path is not None:
            path = Path(log_path)
        elif in_memory:
            path = None
        else:
            data_dir = os.environ.get("AGENT_DATA_DIR") or os.environ.get("RAPHAEL_DATA_DIR")
            if data_dir:
                path = Path(data_dir) / "context_metrics.jsonl"
            else:
                from _user_settings.paths import get_data_dir
                path = get_data_dir() / "context_metrics.jsonl"
        self.log_path = path
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, record: ContextMetricsRecord) -> dict[str, Any]:
        payload = asdict(record)
        self.records.append(payload)
        if self.log_path is not None:
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
        return payload

    write = log
