from __future__ import annotations

import copy
from typing import Any

from orchestrator.message_sanitizer import sanitize_history
from orchestrator.prompt_caching import build_prompt_cache_plan, strip_cache_control


_OPAQUE_FIELDS = (
    "reasoning_content",
    "thinking",
    "thought_signature",
    "encrypted_content",
)


def _strip_opaque_fields(message: dict) -> dict:
    cleaned = copy.deepcopy(message)
    for field in _OPAQUE_FIELDS:
        cleaned.pop(field, None)

    content = cleaned.get("content")
    if isinstance(content, list):
        cleaned_blocks = []
        for block in content:
            if isinstance(block, dict):
                block_copy = dict(block)
                for field in _OPAQUE_FIELDS:
                    block_copy.pop(field, None)
                cleaned_blocks.append(block_copy)
            else:
                cleaned_blocks.append(copy.deepcopy(block))
        cleaned["content"] = cleaned_blocks
    return cleaned


def render_for_provider(
    messages: list[dict],
    *,
    base_url: str = "",
    model: str = "",
    provider: str = "",
) -> list[dict]:
    """Render canonical messages for one provider without mutating canonical state."""
    canonical_copy = [_strip_opaque_fields(message) for message in messages]
    prepared = strip_cache_control(canonical_copy)
    prepared = sanitize_history(prepared)
    return build_prompt_cache_plan(prepared, base_url=base_url, model=model)


def _usage_object(response: Any) -> Any:
    usage = getattr(response, "usage", None)
    if usage is not None:
        return usage
    if isinstance(response, dict):
        usage = response.get("usage")
        if usage is not None:
            return usage
    return getattr(response, "usage_metadata", None)


def _get(obj: Any, *names: str, default: int = 0) -> int:
    for name in names:
        if isinstance(obj, dict) and name in obj:
            try:
                return int(obj[name] or 0)
            except (TypeError, ValueError):
                return default
        value = getattr(obj, name, None)
        if value is not None:
            try:
                return int(value or 0)
            except (TypeError, ValueError):
                return default
    return default


def extract_usage_metrics(
    response: Any,
    *,
    provider: str = "",
    model: str = "",
) -> dict:
    """Safely extract provider usage fields into a normalized metrics mapping."""
    usage = _usage_object(response)
    if usage is None:
        return {
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_input_tokens": 0,
            "cache_write_tokens": 0,
        }

    input_tokens = _get(usage, "prompt_tokens", "input_tokens")
    output_tokens = _get(usage, "completion_tokens", "output_tokens")

    prompt_details = (
        usage.get("prompt_tokens_details")
        if isinstance(usage, dict)
        else getattr(usage, "prompt_tokens_details", None)
    )
    cached_input = _get(prompt_details, "cached_tokens") if prompt_details is not None else 0
    if not cached_input:
        cached_input = _get(
            usage,
            "cached_input_tokens",
            "cache_read_input_tokens",
            "cached_content_token_count",
        )

    cache_write = _get(
        usage,
        "cache_creation_input_tokens",
        "cache_write_tokens",
    )

    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_input_tokens": cached_input,
        "cache_write_tokens": cache_write,
    }

