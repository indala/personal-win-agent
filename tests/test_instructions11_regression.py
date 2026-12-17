import threading
import time


def test_request_budget_message_uses_active_limits():
    from orchestrator.core import RequestBudget

    budget = RequestBudget(
        max_tokens=7777,
        time_budget_seconds=123.0,
        start_time=time.time() - 124.0,
    )

    message = budget.format_exceeded_message(current_tokens=8000)

    assert "7,777 tokens" in message
    assert "123s" in message
    assert "token limit" in message
    assert "time limit" in message
    assert "30s" not in message
    assert "4096" not in message


def test_reload_debouncer_coalesces_burst():
    from controller.raphael_controller import _ReloadDebouncer

    debouncer = _ReloadDebouncer(interval_seconds=10.0)
    reloads_started = sum(
        debouncer.claim(now)
        for now in (100.0, 102.0, 105.0, 109.9)
    )

    assert reloads_started == 1
    assert debouncer.claim(110.0)


def test_sapi_failure_is_not_hidden_by_another_tts_backend(monkeypatch):
    from modules import tts
    from modules.tts_registry import TTSBackend, TTSRegistry, TTSResult
    from orchestrator.runtime_state import state

    calls = []

    class FailingSAPIBackend(TTSBackend):
        @property
        def name(self):
            return "sapi5"

        def synthesize(self, text, **kwargs):
            calls.append(text)
            return TTSResult(
                success=False,
                backend="sapi5",
                error="SAPI unavailable",
            )

    monkeypatch.setattr(
        TTSRegistry,
        "_backends",
        {"sapi5": FailingSAPIBackend},
    )
    monkeypatch.setattr(tts, "_backends_loaded", True)
    monkeypatch.setattr(
        TTSRegistry,
        "discover_healthy",
        lambda: (_ for _ in ()).throw(AssertionError("TTS fallback discovery ran")),
        raising=False,
    )
    monkeypatch.setattr(state, "tts_enabled", True)
    monkeypatch.setattr(state, "audio_output_available", True)
    monkeypatch.setattr(tts, "_interrupted", threading.Event())

    assert not tts.speak("No fallback", backend="sapi5")
    assert calls == ["No fallback"]


def test_tool_inventory_reads_loaded_schema_cache_only(monkeypatch):
    import orchestrator.tools as tools
    from orchestrator.local_intents import try_match_intent

    monkeypatch.setattr(tools, "_ensure_tools_loaded", lambda: None)
    monkeypatch.setattr(
        tools,
        "_mcp_schemas",
        [
            {
                "type": "function",
                "function": {
                    "name": "mcp_mws_cached_capability",
                    "description": "Already loaded capability",
                },
            }
        ],
    )
    monkeypatch.setattr(
        tools,
        "_load_mcp_tools",
        lambda: (_ for _ in ()).throw(AssertionError("MCP discovery must not run")),
    )

    result = try_match_intent("can you list all tools you have")

    assert result is not None
    assert result[0] == "tool_inventory"
    assert "mcp_mws_cached_capability" in result[1]
    assert try_match_intent(
        "can you list all tools you have, also my name was Mohan"
    ) is None
