from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class FailedAttempt:
    action: str
    error: str
    reason_not_to_repeat: str = ""
    timestamp: str = ""

    def to_dict(self) -> dict:
        return {
            "action": self.action,
            "error": self.error,
            "reason_not_to_repeat": self.reason_not_to_repeat,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FailedAttempt":
        return cls(
            action=str(data.get("action", "")),
            error=str(data.get("error", "")),
            reason_not_to_repeat=str(data.get("reason_not_to_repeat", "")),
            timestamp=str(data.get("timestamp", "")),
        )


@dataclass
class ArtifactRef:
    artifact_id: str
    tool_name: str
    content_type: str
    byte_size: int
    estimated_tokens: int
    preview: str
    created_at: str = ""

    def to_dict(self) -> dict:
        return {
            "artifact_id": self.artifact_id,
            "tool_name": self.tool_name,
            "content_type": self.content_type,
            "byte_size": self.byte_size,
            "estimated_tokens": self.estimated_tokens,
            "preview": self.preview,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ArtifactRef":
        return cls(
            artifact_id=str(data.get("artifact_id", "")),
            tool_name=str(data.get("tool_name", "")),
            content_type=str(data.get("content_type", "text/plain")),
            byte_size=int(data.get("byte_size", 0)),
            estimated_tokens=int(data.get("estimated_tokens", 0)),
            preview=str(data.get("preview", "")),
            created_at=str(data.get("created_at", "")),
        )


@dataclass
class TaskCheckpoint:
    task_id: str
    original_objective: str
    constraints: list[str] = field(default_factory=list)
    completed_steps: list[str] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    decisions: list[str] = field(default_factory=list)
    failed_attempts: list[FailedAttempt] = field(default_factory=list)
    pending_actions: list[str] = field(default_factory=list)
    artifact_refs: list[ArtifactRef] = field(default_factory=list)
    checkpoint_version: int = 0
    updated_at: str = ""

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "original_objective": self.original_objective,
            "constraints": list(self.constraints),
            "completed_steps": list(self.completed_steps),
            "findings": list(self.findings),
            "decisions": list(self.decisions),
            "failed_attempts": [item.to_dict() for item in self.failed_attempts],
            "pending_actions": list(self.pending_actions),
            "artifact_refs": [item.to_dict() for item in self.artifact_refs],
            "checkpoint_version": self.checkpoint_version,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TaskCheckpoint":
        return cls(
            task_id=str(data.get("task_id", "")),
            original_objective=str(data.get("original_objective", "")),
            constraints=[str(item) for item in data.get("constraints", [])],
            completed_steps=[str(item) for item in data.get("completed_steps", [])],
            findings=[str(item) for item in data.get("findings", [])],
            decisions=[str(item) for item in data.get("decisions", [])],
            failed_attempts=[
                FailedAttempt.from_dict(item) if isinstance(item, dict) else FailedAttempt(str(item), "")
                for item in data.get("failed_attempts", [])
            ],
            pending_actions=[str(item) for item in data.get("pending_actions", [])],
            artifact_refs=[
                ArtifactRef.from_dict(item) if isinstance(item, dict) else ArtifactRef(str(item), "", "text/plain", 0, 0, "")
                for item in data.get("artifact_refs", [])
            ],
            checkpoint_version=int(data.get("checkpoint_version", 0)),
            updated_at=str(data.get("updated_at", "")),
        )

    def to_prompt_block(self) -> str:
        lines = [
            "[TaskCheckpoint]",
            f"task_id: {self.task_id}",
            f"objective: {self.original_objective}",
            f"constraints: {json.dumps(self.constraints, ensure_ascii=False)}",
            f"completed_steps: {json.dumps(self.completed_steps, ensure_ascii=False)}",
            f"findings: {json.dumps(self.findings, ensure_ascii=False)}",
            f"decisions: {json.dumps(self.decisions, ensure_ascii=False)}",
            "failed_attempts: " + json.dumps(
                [item.to_dict() for item in self.failed_attempts], ensure_ascii=False
            ),
            f"pending_actions: {json.dumps(self.pending_actions, ensure_ascii=False)}",
            "artifact_refs: " + json.dumps(
                [item.to_dict() for item in self.artifact_refs], ensure_ascii=False
            ),
            f"checkpoint_version: {self.checkpoint_version}",
        ]
        return "\n".join(lines)


@dataclass
class CanonicalContext:
    system_prompt: str
    checkpoint: TaskCheckpoint | None
    messages: list[dict] = field(default_factory=list)
    checkpoint_version: int = 0

    def static_prefix_hash(self) -> str:
        checkpoint_version = (
            self.checkpoint.checkpoint_version
            if self.checkpoint is not None
            else self.checkpoint_version
        )
        payload = json.dumps(
            {"system_prompt": self.system_prompt, "checkpoint_version": checkpoint_version},
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def append_message(self, msg: dict) -> dict:
        copied = dict(msg)
        self.messages.append(copied)
        return copied

