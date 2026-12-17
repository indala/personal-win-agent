from types import SimpleNamespace
from unittest.mock import patch

from orchestrator.context.metrics import ContextMetricsRecord, MetricsLogger
from orchestrator.context.renderers import extract_usage_metrics, render_for_provider


def _messages_with_opaque_fields():
    return [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "task"},
        {"role": "assistant", "content": "answer", "reasoning_content": "private"},
        {"role": "tool", "tool_call_id": "call-1", "content": "tool"},
        {"role": "assistant", "content": "working"},
        {"role": "tool", "tool_call_id": "call-2", "content": "more"},
        {"role": "user", "content": "continue"},
    ]


def test_cross_provider_rendering_strips_cache_and_reasoning_without_mutation():
    canonical = _messages_with_opaque_fields()
    canonical[0]["content"] = [
        {
            "type": "text",
            "text": "system",
            "cache_control": {"type": "ephemeral"},
        }
    ]
    before = [dict(message) for message in canonical]

    with patch("orchestrator.prompt_caching.cache_enabled", return_value=True):
        rendered = render_for_provider(
            canonical,
            base_url="https://api.openai.com/v1",
            model="gpt-4o",
            provider="openai",
        )

    assert canonical == before
    assert all("reasoning_content" not in message for message in rendered)
    assert all("cache_control" not in str(message) for message in rendered)


def test_extract_usage_metrics_openai_anthropic_gemini_and_missing():
    openai = SimpleNamespace(
        usage=SimpleNamespace(
            prompt_tokens=100,
            completion_tokens=20,
            prompt_tokens_details=SimpleNamespace(cached_tokens=35),
        )
    )
    anthropic = {
        "usage": {
            "input_tokens": 80,
            "output_tokens": 12,
            "cache_read_input_tokens": 40,
            "cache_creation_input_tokens": 25,
        }
    }
    gemini = SimpleNamespace(
        usage_metadata=SimpleNamespace(
            prompt_token_count=90,
            completion_token_count=15,
            cached_content_token_count=30,
        )
    )

    openai_metrics = extract_usage_metrics(openai)
    anthropic_metrics = extract_usage_metrics(anthropic)
    gemini_metrics = extract_usage_metrics(gemini)
    missing_metrics = extract_usage_metrics(SimpleNamespace())

    assert openai_metrics["input_tokens"] == 100
    assert openai_metrics["cached_input_tokens"] == 35
    assert openai_metrics["output_tokens"] == 20
    assert anthropic_metrics["cache_write_tokens"] == 25
    assert anthropic_metrics["cached_input_tokens"] == 40
    assert gemini_metrics["cached_input_tokens"] == 30
    assert missing_metrics == {
        "input_tokens": 0,
        "output_tokens": 0,
        "cached_input_tokens": 0,
        "cache_write_tokens": 0,
    }


def test_metrics_logger_writes_valid_redacted_jsonl(tmp_path):
    log_path = tmp_path / "metrics.jsonl"
    logger = MetricsLogger(log_path)
    record = ContextMetricsRecord(
        request_id="req-1",
        timestamp="2026-12-17T12:00:00Z",
        provider="openai",
        model="gpt-4o",
        input_tokens=100,
        cached_input_tokens=20,
        cache_write_tokens=0,
        output_tokens=10,
        estimated_context_tokens=300,
        static_prefix_hash="abc",
        outcome="success",
    )

    payload = logger.log(record)

    assert payload["request_id"] == "req-1"
    assert log_path.read_text(encoding="utf-8").strip().startswith("{")
    text = log_path.read_text(encoding="utf-8")
    assert "api_key" not in text
    assert "raw_prompt" not in text
    assert "secret" not in text

