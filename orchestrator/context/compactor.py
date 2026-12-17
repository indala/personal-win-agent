from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from orchestrator.context.canonical import (
    ArtifactRef,
    CanonicalContext,
    FailedAttempt,
    TaskCheckpoint,
)
from orchestrator.context.store import ArtifactStore


def estimate_tokens(messages: list[dict]) -> int:
    total = 0
    for message in messages:
        content = message.get("content")
        if content is None:
            text = ""
        elif isinstance(content, str):
            text = content
        else:
            text = json.dumps(content, ensure_ascii=False)
        total += 16 + (len(text) // 4)
    return total


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class OneBoundaryCompactor:
    def __init__(self, threshold: float = 0.70):
        self.threshold = threshold

    def should_compact(
        self,
        messages: list[dict],
        *,
        max_input_tokens: int,
        threshold: float | None = None,
    ) -> bool:
        ratio = self.threshold if threshold is None else threshold
        return estimate_tokens(messages) >= int(max_input_tokens * ratio)

    def _protected_tail_start(self, messages: list[dict], protect_last_n: int) -> int:
        if not messages:
            return 0
        start = max(0, len(messages) - protect_last_n)
        while start > 0:
            message = messages[start]
            if message.get("role") == "tool":
                index = start - 1
                while index >= 0:
                    candidate = messages[index]
                    if candidate.get("role") == "assistant" and candidate.get("tool_calls"):
                        start = index
                        break
                    if candidate.get("role") not in ("tool", "assistant"):
                        break
                    index -= 1
                break
            if message.get("role") == "assistant" and message.get("tool_calls"):
                break
            break
        return start

    def _tier1_prune(
        self,
        messages: list[dict],
        protected_tail: list[dict],
        artifact_store: ArtifactStore | None,
    ) -> tuple[list[dict], list[ArtifactRef]]:
        protected_ids = {id(message) for message in protected_tail}
        seen: set[str] = set()
        refs: list[ArtifactRef] = []
        pruned: list[dict] = []

        for message in messages:
            if id(message) in protected_ids:
                pruned.append(dict(message))
                continue

            role = message.get("role")
            content = message.get("content")
            text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)

            if role == "tool":
                if text in seen:
                    pruned.append({
                        **dict(message),
                        "content": "[Repeated tool output omitted; previous result retained]",
                    })
                    continue
                seen.add(text)

            if role == "tool" and len(text) > 4000:
                if artifact_store is not None:
                    preview, ref = artifact_store.offload_if_large(
                        text,
                        tool_name=str(message.get("name") or message.get("tool_call_id") or "tool"),
                        max_chars=4000,
                        preview_chars=600,
                    )
                    pruned.append({**dict(message), "content": preview})
                    if ref is not None:
                        refs.append(ref)
                else:
                    pruned.append({
                        **dict(message),
                        "content": text[:600] + "\n[Large tool payload omitted]",
                    })
            else:
                pruned.append(dict(message))

        return pruned, refs

    def _deterministic_checkpoint(
        self,
        context: CanonicalContext,
        older_messages: list[dict],
        extra_refs: list[ArtifactRef],
    ) -> TaskCheckpoint:
        base = context.checkpoint
        if base is None:
            objective = ""
            for message in older_messages:
                if message.get("role") == "user" and isinstance(message.get("content"), str):
                    objective = message["content"]
                    break
            checkpoint = TaskCheckpoint(
                task_id="",
                original_objective=objective,
            )
        else:
            checkpoint = TaskCheckpoint.from_dict(base.to_dict())

        completed = list(checkpoint.completed_steps)
        findings = list(checkpoint.findings)
        for message in older_messages:
            if message.get("role") == "assistant" and isinstance(message.get("content"), str):
                text = message["content"].strip()
                if text and text not in completed:
                    completed.append(text[:500])
            if message.get("role") == "tool" and isinstance(message.get("content"), str):
                text = message["content"].strip()
                if text and text not in findings:
                    findings.append(text[:500])

        existing_refs = {(ref.artifact_id, ref.tool_name) for ref in checkpoint.artifact_refs}
        merged_refs = list(checkpoint.artifact_refs)
        for ref in extra_refs:
            if (ref.artifact_id, ref.tool_name) not in existing_refs:
                merged_refs.append(ref)

        checkpoint.completed_steps = completed
        checkpoint.findings = findings
        checkpoint.artifact_refs = merged_refs
        checkpoint.updated_at = _utc_now()
        return checkpoint

    def _parse_llm_checkpoint(self, response: Any) -> dict[str, Any] | None:
        content = response
        if hasattr(content, "content"):
            content = content.content
        if not isinstance(content, str):
            return None
        text = content.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None

    def _tier2_checkpoint(
        self,
        context: CanonicalContext,
        older_messages: list[dict],
        extra_refs: list[ArtifactRef],
        llm: Any,
    ) -> TaskCheckpoint:
        deterministic = self._deterministic_checkpoint(context, older_messages, extra_refs)
        if llm is None:
            return deterministic

        prompt = (
            "Create a structured JSON task checkpoint from the conversation evidence below. "
            "Return only JSON with keys: original_objective, constraints, completed_steps, "
            "findings, decisions, failed_attempts, pending_actions. Preserve exact identifiers "
            "and do not include private chain-of-thought.\n\n"
            + json.dumps(older_messages, ensure_ascii=False)
        )
        try:
            response = llm.chat(
                [
                    {"role": "system", "content": "Return a concise provider-neutral JSON checkpoint."},
                    {"role": "user", "content": prompt},
                ],
                reason="context_compaction",
            )
            parsed = self._parse_llm_checkpoint(response)
            if parsed is None:
                return deterministic

            deterministic.original_objective = str(
                parsed.get("original_objective", deterministic.original_objective)
            )
            for field_name in (
                "constraints",
                "completed_steps",
                "findings",
                "decisions",
                "pending_actions",
            ):
                existing = getattr(deterministic, field_name)
                merged = list(existing)
                for item in parsed.get(field_name, []):
                    value = str(item)
                    if value and value not in merged:
                        merged.append(value)
                setattr(deterministic, field_name, merged)

            failed = list(deterministic.failed_attempts)
            existing_failed = {
                (item.action, item.error, item.reason_not_to_repeat)
                for item in failed
            }
            for item in parsed.get("failed_attempts", []):
                if isinstance(item, dict):
                    attempted = FailedAttempt(
                        action=str(item.get("action", "")),
                        error=str(item.get("error", "")),
                        reason_not_to_repeat=str(item.get("reason_not_to_repeat", "")),
                        timestamp=str(item.get("timestamp", "")),
                    )
                    key = (
                        attempted.action,
                        attempted.error,
                        attempted.reason_not_to_repeat,
                    )
                    if key not in existing_failed:
                        failed.append(attempted)
                        existing_failed.add(key)
            deterministic.failed_attempts = failed
        except Exception:
            return deterministic

        deterministic.updated_at = _utc_now()
        return deterministic

    def compact(
        self,
        context: CanonicalContext,
        *,
        max_input_tokens: int,
        target_floor_ratio: float = 0.50,
        protect_last_n: int = 4,
        llm: Any = None,
        artifact_store: ArtifactStore | None = None,
    ) -> tuple[CanonicalContext, dict]:
        messages = list(context.messages)
        start = self._protected_tail_start(messages, protect_last_n)
        protected_tail = messages[start:]
        older = messages[:start]

        pruned, refs = self._tier1_prune(messages, protected_tail, artifact_store)
        pruned_estimate = estimate_tokens(pruned)
        floor = int(max_input_tokens * target_floor_ratio)
        tier2_ran = False

        if pruned_estimate <= floor:
            rebuilt_checkpoint = context.checkpoint
            if rebuilt_checkpoint is not None:
                rebuilt_checkpoint = TaskCheckpoint.from_dict(rebuilt_checkpoint.to_dict())
                rebuilt_checkpoint.artifact_refs = list(rebuilt_checkpoint.artifact_refs)
                rebuilt_checkpoint.updated_at = _utc_now()
            else:
                objective = ""
                for message in older:
                    if message.get("role") == "user" and isinstance(message.get("content"), str):
                        objective = message["content"]
                        break
                rebuilt_checkpoint = TaskCheckpoint(task_id="", original_objective=objective)
            rebuilt_checkpoint.checkpoint_version = (
                max(context.checkpoint_version, rebuilt_checkpoint.checkpoint_version) + 1
            )
            rebuilt_messages = pruned
        else:
            tier2_ran = True
            checkpoint = self._tier2_checkpoint(context, older, refs, llm)
            checkpoint.checkpoint_version = max(
                context.checkpoint_version,
                checkpoint.checkpoint_version,
            ) + 1
            rebuilt_checkpoint = checkpoint
            rebuilt_messages = [
                {"role": "system", "content": checkpoint.to_prompt_block()}
            ] + [dict(message) for message in protected_tail]

        rebuilt = CanonicalContext(
            system_prompt=context.system_prompt,
            checkpoint=rebuilt_checkpoint,
            messages=rebuilt_messages,
            checkpoint_version=(
                rebuilt_checkpoint.checkpoint_version
                if rebuilt_checkpoint is not None
                else context.checkpoint_version + 1
            ),
        )
        metrics = {
            "tier1_ran": True,
            "tier2_ran": tier2_ran,
            "tokens_before": estimate_tokens(messages),
            "tokens_after_tier1": pruned_estimate,
            "tokens_after": estimate_tokens(rebuilt.messages),
            "artifact_refs": [ref.to_dict() for ref in refs],
            "protected_tail_start": start,
        }
        return rebuilt, metrics
