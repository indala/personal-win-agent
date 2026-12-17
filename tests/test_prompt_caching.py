from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from orchestrator.endpoint_registry import Endpoint


def _messages():
    return [
        {"role": "system", "content": "You are Raphael."},
        {"role": "user", "content": "Task 1"},
        {"role": "assistant", "content": "Working"},
        {"role": "tool", "tool_call_id": "call-1", "content": "Tool result"},
        {"role": "user", "content": "Task 2"},
        {"role": "assistant", "content": "Working again"},
        {"role": "user", "content": "Final task"},
    ]


def _response(text="ok"):
    msg = SimpleNamespace(content=text, tool_calls=None, reasoning_content=None)
    return SimpleNamespace(
        choices=[SimpleNamespace(message=msg)],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=2, total_tokens=12),
    )


def _has_cache_control(messages):
    for message in messages:
        content = message.get("content")
        if isinstance(content, list):
            if any(isinstance(block, dict) and "cache_control" in block for block in content):
                return True
    return False


def _patch_registry(ep1, ep2):
    ep_map = {ep1.name: ep1, ep2.name: ep2}
    return (
        patch("orchestrator.endpoint_registry.get", side_effect=lambda name: ep_map.get(name)),
        patch("orchestrator.endpoint_registry.all", return_value=[ep1, ep2]),
        patch("orchestrator.endpoint_registry.load", return_value=[ep1, ep2]),
        patch("orchestrator.endpoint_registry.get_text_priority", return_value=[ep1.name, ep2.name]),
        patch("orchestrator.endpoint_registry.get_vision_priority", return_value=[ep1.name, ep2.name]),
    )


def test_anthropic_primary_openai_fallback_chat_strips_cache_control():
    from orchestrator.core import LLMClient

    ep1 = Endpoint(name="anthropic", base_url="https://api.anthropic.com/v1", api_key="k1",
                   text_model="claude-3-5-sonnet", priority=0)
    ep2 = Endpoint(name="openai", base_url="https://api.openai.com/v1", api_key="k2",
                   text_model="gpt-4o", priority=1)
    patches = _patch_registry(ep1, ep2)
    attempts = []

    def fake_create(**kwargs):
        attempts.append(kwargs)
        if kwargs["model"] == "claude-3-5-sonnet":
            raise RuntimeError("429 Too Many Requests")
        return _response("from openai")

    with (
        patches[0], patches[1], patches[2], patches[3], patches[4],
        patch("orchestrator.core.MODEL_STATE_TRACKING_ENABLED", False),
        patch("orchestrator.prompt_caching.cache_enabled", return_value=True),
        patch("orchestrator.core.OpenAI") as mock_openai,
    ):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = fake_create
        mock_openai.return_value = mock_client

        client = LLMClient(endpoint="anthropic")
        canonical = _messages()
        result = client.chat(canonical, reason="test")

    assert result.content == "from openai"
    assert _has_cache_control(attempts[0]["messages"])
    assert not _has_cache_control(attempts[1]["messages"])
    assert canonical == _messages()


def test_openai_primary_anthropic_fallback_chat_injects_cache_control():
    from orchestrator.core import LLMClient

    ep1 = Endpoint(name="openai", base_url="https://api.openai.com/v1", api_key="k1",
                   text_model="gpt-4o", priority=0)
    ep2 = Endpoint(name="anthropic", base_url="https://api.anthropic.com/v1", api_key="k2",
                   text_model="claude-3-5-sonnet", priority=1)
    patches = _patch_registry(ep1, ep2)
    attempts = []

    def fake_create(**kwargs):
        attempts.append(kwargs)
        if kwargs["model"] == "gpt-4o":
            raise RuntimeError("429 Too Many Requests")
        return _response("from anthropic")

    with (
        patches[0], patches[1], patches[2], patches[3], patches[4],
        patch("orchestrator.core.MODEL_STATE_TRACKING_ENABLED", False),
        patch("orchestrator.prompt_caching.cache_enabled", return_value=True),
        patch("orchestrator.core.OpenAI") as mock_openai,
    ):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = fake_create
        mock_openai.return_value = mock_client

        client = LLMClient(endpoint="openai")
        canonical = _messages()
        result = client.chat(canonical, reason="test")

    assert result.content == "from anthropic"
    assert not _has_cache_control(attempts[0]["messages"])
    assert _has_cache_control(attempts[1]["messages"])
    assert canonical == _messages()


def test_claude_model_on_incompatible_endpoints_does_not_inject_cache():
    from orchestrator.prompt_caching import build_prompt_cache_plan, is_anthropic_backend

    canonical = _messages()
    assert not is_anthropic_backend("https://api.openai.com/v1", "claude-3-5-sonnet")
    assert not is_anthropic_backend("http://localhost:11434/v1", "claude-3-5-sonnet")

    with patch("orchestrator.prompt_caching.cache_enabled", return_value=True):
        openai = build_prompt_cache_plan(
            canonical, base_url="https://api.openai.com/v1", model="claude-3-5-sonnet"
        )
        local = build_prompt_cache_plan(
            canonical, base_url="http://127.0.0.1:11434/v1", model="claude-3-5-sonnet"
        )

    assert not _has_cache_control(openai)
    assert not _has_cache_control(local)


def test_streaming_rate_limit_failover_strips_cache_control():
    from orchestrator.core import LLMClient

    ep1 = Endpoint(name="anthropic", base_url="https://api.anthropic.com/v1", api_key="k1",
                   text_model="claude-3-5-sonnet", priority=0)
    ep2 = Endpoint(name="openai", base_url="https://api.openai.com/v1", api_key="k2",
                   text_model="gpt-4o", priority=1)
    patches = _patch_registry(ep1, ep2)
    attempts = []

    def fake_create(**kwargs):
        attempts.append(kwargs)
        if kwargs["model"] == "claude-3-5-sonnet":
            raise RuntimeError("429 Too Many Requests")
        chunk = SimpleNamespace(
            choices=[SimpleNamespace(delta=SimpleNamespace(content="stream ok", tool_calls=None))]
        )
        return iter([chunk])

    with (
        patches[0], patches[1], patches[2], patches[3], patches[4],
        patch("orchestrator.core.MODEL_STATE_TRACKING_ENABLED", False),
        patch("orchestrator.prompt_caching.cache_enabled", return_value=True),
        patch("orchestrator.core.OpenAI") as mock_openai,
    ):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = fake_create
        mock_openai.return_value = mock_client

        client = LLMClient(endpoint="anthropic")
        canonical = _messages()
        tokens = []
        result = client.chat_stream(canonical, on_token=tokens.append)

    assert result.content == "stream ok"
    assert "".join(tokens) == "stream ok"
    assert _has_cache_control(attempts[0]["messages"])
    assert not _has_cache_control(attempts[1]["messages"])
    assert canonical == _messages()


def test_repeated_preparation_never_mutates_or_accumulates_breakpoints():
    from orchestrator.core import LLMClient

    ep = Endpoint(name="anthropic", base_url="https://api.anthropic.com/v1", api_key="k",
                  text_model="claude-3-5-sonnet", priority=0)

    with (
        patch("orchestrator.endpoint_registry.get", return_value=ep),
        patch("orchestrator.endpoint_registry.all", return_value=[ep]),
        patch("orchestrator.endpoint_registry.load", return_value=[ep]),
        patch("orchestrator.endpoint_registry.get_text_priority", return_value=["anthropic"]),
        patch("orchestrator.endpoint_registry.get_vision_priority", return_value=["anthropic"]),
        patch("orchestrator.prompt_caching.cache_enabled", return_value=True),
        patch("orchestrator.core.OpenAI"),
    ):
        client = LLMClient(endpoint="anthropic")
        canonical = _messages()
        prepared1 = client._prepare_messages_for_endpoint(
            canonical, base_url="https://api.anthropic.com/v1", model="claude-3-5-sonnet"
        )
        prepared2 = client._prepare_messages_for_endpoint(
            prepared1, base_url="https://api.anthropic.com/v1", model="claude-3-5-sonnet"
        )

    assert canonical == _messages()
    assert _has_cache_control(prepared1)
    assert _has_cache_control(prepared2)
    assert sum(
        "cache_control" in block
        for message in prepared2
        if isinstance(message.get("content"), list)
        for block in message["content"]
        if isinstance(block, dict)
    ) <= 2


def test_strip_cache_control_edge_cases():
    from orchestrator.prompt_caching import strip_cache_control

    messages = [
        {"role": "system", "content": [
            {"type": "text", "text": "System", "cache_control": {"type": "ephemeral"}}
        ]},
        {"role": "user", "content": [
            {"type": "text", "text": "Hello", "cache_control": {"type": "ephemeral"}},
            {"type": "image", "source": {"type": "base64", "data": "abc"}},
        ]},
        {"role": "assistant", "content": "Plain text"},
    ]

    stripped = strip_cache_control(messages)

    assert stripped[0]["content"] == "System"
    assert stripped[1]["content"] == [
        {"type": "text", "text": "Hello"},
        {"type": "image", "source": {"type": "base64", "data": "abc"}},
    ]
    assert stripped[2]["content"] == "Plain text"
