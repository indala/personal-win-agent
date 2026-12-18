import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from orchestrator.mcp.client import MCPServerConnection
from orchestrator.prompt_builder import SystemPromptBuilder


class _FakeCache:
    def set_version(self, *args, **kwargs):
        return None

    def get(self, *args, **kwargs):
        return None

    def set(self, *args, **kwargs):
        return None


class _FakeSession:
    def __init__(self, *args, **kwargs):
        self.initialize = AsyncMock(
            return_value=SimpleNamespace(instructions="Use MWS tools only for extra capabilities.")
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


def test_mcp_initialize_captures_handshake_instructions():
    connection = MCPServerConnection("mws", "python", ["-m", "mcp_win_stdio.server"])

    @asynccontextmanager
    async def fake_stdio(params):
        yield (object(), object())

    with (
        patch("orchestrator.mcp.client.stdio_client", fake_stdio),
        patch("orchestrator.mcp.client.ClientSession", _FakeSession),
        patch.object(connection, "_cleanup_unlocked", new=AsyncMock()),
    ):
        success = asyncio.run(connection._initialize_unlocked())

    assert success is True
    assert connection._initialized is True
    assert connection.server_instructions == "Use MWS tools only for extra capabilities."


def test_prompt_builder_omits_mws_when_not_registered(monkeypatch):
    monkeypatch.setattr(
        "orchestrator.tools.get_tool_map",
        lambda: {},
    )
    monkeypatch.setattr(
        "orchestrator.cache_manager.get_cache_manager",
        lambda: _FakeCache(),
    )

    prompt = SystemPromptBuilder.build(
        date_str="Thursday",
        time_str="12:00",
        mws_instructions="",
    )

    assert "MWS" not in prompt
    assert "mcp_mws" not in prompt


def test_prompt_builder_includes_priority_and_handshake_when_mws_active(monkeypatch):
    monkeypatch.setattr(
        "orchestrator.tools.get_tool_map",
        lambda: {"mcp_mws_search_tools": object()},
    )
    monkeypatch.setattr(
        "orchestrator.cache_manager.get_cache_manager",
        lambda: _FakeCache(),
    )

    prompt = SystemPromptBuilder.build(
        date_str="Thursday",
        time_str="12:00",
        mws_instructions="Use the MWS catalog before invoking foreign child tools.",
    )

    assert (
        "Always prefer Raphael's built-in local tools first"
        in prompt
    )
    assert "Use the MWS catalog before invoking foreign child tools." in prompt
    assert "MWS MCP INSTRUCTIONS (OPTIONAL EXTRA CAPABILITIES)" in prompt
