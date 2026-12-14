"""Tests for immediate priority endpoint failover on rate limits and MCP 2.x compatibility."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from orchestrator.endpoint_registry import Endpoint
from orchestrator.model_state_manager import ModelStateManager


def _make_chat_response(text: str):
    msg = SimpleNamespace(content=text, tool_calls=None, reasoning_content=None)
    return SimpleNamespace(
        choices=[SimpleNamespace(message=msg)],
        usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2),
    )


class TestModelStateLazyAndAvailability:
    def test_lazy_registration_on_rate_limit(self):
        mgr = ModelStateManager()
        assert mgr.is_available("ep1") is True
        assert mgr.is_rate_limited("ep1") is False

        mgr.record_rate_limit("ep1", retry_after_seconds=30)
        assert mgr.is_available("ep1") is False
        assert mgr.is_rate_limited("ep1") is True

    def test_cooldown_recovery(self):
        mgr = ModelStateManager()
        mgr.record_rate_limit("ep1", retry_after_seconds=1)
        ep = mgr._endpoints["ep1"]
        ep.rate_limit_until = 0.0  # simulate expired cooldown
        assert mgr.is_available("ep1") is True
        assert mgr.is_rate_limited("ep1") is False


class TestLLMClientRateLimitFailover:
    def test_chat_immediately_picks_next_priority_endpoint_on_429(self):
        from orchestrator.core import LLMClient

        ep1 = Endpoint(name="ep1", base_url="https://ep1.example/v1", api_key="k1", text_model="m1", priority=0)
        ep2 = Endpoint(name="ep2", base_url="https://ep2.example/v1", api_key="k2", text_model="m2", priority=1)
        ep_map = {"ep1": ep1, "ep2": ep2}

        mgr = ModelStateManager()
        calls: list[str] = []

        def fake_create(**kwargs):
            model = kwargs["model"]
            calls.append(model)
            if model == "m1":
                raise RuntimeError("Error code: 429 - Too Many Requests")
            return _make_chat_response("from ep2")

        with (
            patch("orchestrator.endpoint_registry.get", side_effect=lambda n: ep_map.get(n)),
            patch("orchestrator.endpoint_registry.all", return_value=[ep1, ep2]),
            patch("orchestrator.endpoint_registry.load", return_value=[ep1, ep2]),
            patch("orchestrator.endpoint_registry.get_text_priority", return_value=["ep1", "ep2"]),
            patch("orchestrator.endpoint_registry.get_vision_priority", return_value=["ep1", "ep2"]),
            patch("orchestrator.core.get_model_state_manager", return_value=mgr),
            patch("orchestrator.core.OpenAI") as mock_openai,
        ):
            mock_client = MagicMock()
            mock_client.chat.completions.create.side_effect = fake_create
            mock_openai.return_value = mock_client

            client = LLMClient(endpoint="ep1")
            res = client.chat([{"role": "user", "content": "hi"}], reason="test")

            assert res.content == "from ep2"
            # Should hit ep1 ONCE (no 3x retry sleep) and immediately fail over to ep2
            assert calls == ["m1", "m2"]
            assert mgr.is_rate_limited("ep1") is True
            assert client.backend == "ep2"

            # Subsequent call while ep1 is still in cooldown should route directly to ep2
            calls.clear()
            res2 = client.chat([{"role": "user", "content": "hi again"}], reason="test2")
            assert res2.content == "from ep2"
            assert calls == ["m2"]

    def test_chat_stream_immediately_switches_on_429(self):
        from orchestrator.core import LLMClient

        ep1 = Endpoint(name="ep1", base_url="https://ep1.example/v1", api_key="k1", text_model="m1", priority=0)
        ep2 = Endpoint(name="ep2", base_url="https://ep2.example/v1", api_key="k2", text_model="m2", priority=1)
        ep_map = {"ep1": ep1, "ep2": ep2}

        mgr = ModelStateManager()
        calls: list[str] = []

        def fake_stream_create(**kwargs):
            model = kwargs["model"]
            calls.append(model)
            if model == "m1":
                raise RuntimeError("429 rate limit exceeded")
            chunk = SimpleNamespace(
                choices=[SimpleNamespace(delta=SimpleNamespace(content="stream ok", tool_calls=None))]
            )
            return iter([chunk])

        with (
            patch("orchestrator.endpoint_registry.get", side_effect=lambda n: ep_map.get(n)),
            patch("orchestrator.endpoint_registry.all", return_value=[ep1, ep2]),
            patch("orchestrator.endpoint_registry.load", return_value=[ep1, ep2]),
            patch("orchestrator.endpoint_registry.get_text_priority", return_value=["ep1", "ep2"]),
            patch("orchestrator.endpoint_registry.get_vision_priority", return_value=["ep1", "ep2"]),
            patch("orchestrator.core.get_model_state_manager", return_value=mgr),
            patch("orchestrator.core.OpenAI") as mock_openai,
        ):
            mock_client = MagicMock()
            mock_client.chat.completions.create.side_effect = fake_stream_create
            mock_openai.return_value = mock_client

            client = LLMClient(endpoint="ep1")
            tokens: list[str] = []
            res = client.chat_stream([{"role": "user", "content": "hi"}], on_token=tokens.append)

            assert res.content == "stream ok"
            assert "".join(tokens) == "stream ok"
            assert calls == ["m1", "m2"]
            assert mgr.is_rate_limited("ep1") is True
