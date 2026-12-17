import concurrent.futures
import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import config


def test_agent_memory_get_context_is_local_and_zero_llm(monkeypatch):
    import memory.agent_memory as agent_memory

    memory = {
        "raphael": {
            "rules": [
                {"text": "Prefer read-only terminal commands", "active": True},
                {"text": "Keep answers concise", "active": True},
            ],
            "corrections": [
                {"text": "Do not claim tests passed unless pytest ran", "active": True},
            ],
        }
    }
    monkeypatch.setattr(agent_memory, "_load", lambda: memory)
    monkeypatch.setattr(agent_memory, "_context_cache", {})
    llm = MagicMock(return_value="LLM should not run")
    monkeypatch.setattr(agent_memory, "_call_llm", llm)

    queried = agent_memory.get_context("raphael", "terminal tests status")
    proactive = agent_memory.get_context("raphael", "")

    assert "terminal" in queried.lower() or "tests" in queried.lower()
    assert proactive
    llm.assert_not_called()


def test_get_system_prompt_times_out_without_waiting_on_hung_futures(monkeypatch):
    from orchestrator.core import RaphaelOrchestrator

    class _HungFuture:
        def result(self, timeout=None):
            raise concurrent.futures.TimeoutError()

    class _FakeExecutor:
        def __init__(self, *args, **kwargs):
            self.shutdown_args = None

        def submit(self, fn):
            return _HungFuture()

        def shutdown(self, wait=True, cancel_futures=False):
            self.shutdown_args = (wait, cancel_futures)

    fake_instance = None

    def _factory(*args, **kwargs):
        nonlocal fake_instance
        fake_instance = _FakeExecutor(*args, **kwargs)
        return fake_instance

    monkeypatch.setattr(concurrent.futures, "ThreadPoolExecutor", _factory)

    orch = object.__new__(RaphaelOrchestrator)
    started = time.monotonic()
    prompt = orch._get_system_prompt("hello")
    elapsed = time.monotonic() - started

    assert prompt["role"] == "system"
    assert elapsed < 5.0
    assert fake_instance is not None
    assert fake_instance.shutdown_args == (False, True)


def test_process_fetches_memory_once_across_tool_rounds(monkeypatch):
    from orchestrator.core import RaphaelOrchestrator
    import orchestrator.memory_agent as memory_agent
    import memory.agent_memory as agent_memory

    user_fetch = MagicMock(return_value="")
    raphael_fetch = MagicMock(return_value="")
    monkeypatch.setattr(memory_agent, "get_relevant_context", user_fetch)
    monkeypatch.setattr(agent_memory, "get_context", raphael_fetch)

    tool_response = SimpleNamespace(
        content=None,
        tool_calls=[
            SimpleNamespace(
                id="call-1",
                function=SimpleNamespace(name="read_clipboard", arguments="{}"),
            )
        ],
        reasoning_content=None,
    )
    text_response = SimpleNamespace(content="done", tool_calls=None, reasoning_content=None)

    mock_llm = MagicMock()
    mock_llm.chat.side_effect = [tool_response, text_response]

    with patch("orchestrator.core.LLMClient", return_value=mock_llm):
        orch = RaphaelOrchestrator()
    orch.llm = mock_llm

    result = orch.process_message("read my clipboard")

    assert result == "done"
    assert user_fetch.call_count == 1
    assert raphael_fetch.call_count == 1


def test_process_stream_fetches_memory_once_across_tool_rounds(monkeypatch):
    from orchestrator.core import RaphaelOrchestrator
    import orchestrator.memory_agent as memory_agent
    import memory.agent_memory as agent_memory

    user_fetch = MagicMock(return_value="")
    raphael_fetch = MagicMock(return_value="")
    monkeypatch.setattr(memory_agent, "get_relevant_context", user_fetch)
    monkeypatch.setattr(agent_memory, "get_context", raphael_fetch)

    tool_response = SimpleNamespace(
        content=None,
        tool_calls=[
            SimpleNamespace(
                id="call-1",
                function=SimpleNamespace(name="read_clipboard", arguments="{}"),
            )
        ],
        reasoning_content=None,
    )
    text_response = SimpleNamespace(content="done", tool_calls=None, reasoning_content=None)

    mock_llm = MagicMock()
    mock_llm.chat_stream.return_value = tool_response
    mock_llm.chat.return_value = text_response

    with patch("orchestrator.core.LLMClient", return_value=mock_llm):
        orch = RaphaelOrchestrator()
    orch.llm = mock_llm

    events = list(orch.process_message_events("read my clipboard"))

    assert events
    assert user_fetch.call_count == 1
    assert raphael_fetch.call_count == 1


def test_request_budget_reads_config(monkeypatch):
    from orchestrator.core import RequestBudget

    monkeypatch.setattr(config, "REQUEST_TIME_BUDGET_SECONDS", 123.0)
    monkeypatch.setattr(config, "REQUEST_MAX_TOKENS", 7777)

    budget = RequestBudget()

    assert budget.time_budget_seconds == 123.0
    assert budget.max_tokens == 7777
