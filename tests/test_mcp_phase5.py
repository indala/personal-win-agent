"""Tests for Phase 5: MCP config consolidation, retries, reconnects, and Windows cleanup."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from mcp.types import TextContent

import config
from orchestrator.mcp.client import MCPServerConnection
from orchestrator.mcp.connectors import MCPConnectorRegistry
from orchestrator.mcp.mcp_tools import MCPManager, MCPToolAdapter


class _DummyTool:
    def __init__(self, name: str, description: str = "desc"):
        self.name = name
        self.description = description
        self.inputSchema = {"type": "object", "properties": {}}


class TestMCPConfigConsolidation:
    def test_mcp_servers_list_and_json_string(self, monkeypatch):
        monkeypatch.setattr(
            config,
            "MCP_SERVERS",
            [
                {
                    "name": "srv_a",
                    "command": "python",
                    "args": ["-m", "srv_a"],
                    "cwd": "C:/work",
                    "max_retries": 3,
                },
                {"name": "srv_disabled", "command": "python", "enabled": False},
            ],
        )
        monkeypatch.setattr(
            config,
            "MCP_SERVERS_JSON",
            json.dumps(
                {
                    "srv_b": {"command": "node", "args": ["b.js"], "env": {"TOKEN": "x"}},
                    "filesystem": {"enabled": True},
                }
            ),
        )

        reg = MCPConnectorRegistry()
        active = {s.name: s for s in reg.get_active_servers()}

        assert "srv_a" in active
        assert active["srv_a"].cwd == "C:/work"
        assert active["srv_a"].max_retries == 3
        assert "srv_disabled" not in active
        assert "srv_b" in active
        assert active["srv_b"].env == {"TOKEN": "x"}
        assert "filesystem" in active

    def test_mcp_servers_as_json_string(self, monkeypatch):
        monkeypatch.setattr(
            config,
            "MCP_SERVERS",
            json.dumps([{"name": "alpha", "command": "python", "args": ["a.py"]}]),
        )
        monkeypatch.setattr(config, "MCP_SERVERS_JSON", "")

        reg = MCPConnectorRegistry()
        active = {s.name: s for s in reg.get_active_servers()}
        assert list(active.keys()) == ["alpha"]
        assert active["alpha"].args == ["a.py"]

    def test_mcp_manager_uses_registry(self, monkeypatch):
        monkeypatch.setattr(
            config,
            "MCP_SERVERS",
            [{"name": "custom", "command": "python", "args": ["s.py"], "cwd": "C:/tmp"}],
        )
        monkeypatch.setattr(config, "MCP_SERVERS_JSON", "")

        mgr = MCPManager()
        mgr.initialize()
        try:
            assert len(mgr._adapters) == 1
            adapter = mgr._adapters[0]
            assert adapter.server_name == "custom"
            assert adapter._connection._params.cwd == "C:/tmp"
        finally:
            mgr.close()


class TestMCPAdapterRetries:
    def test_transient_failure_is_not_sticky_and_recovers(self):
        conn = MagicMock(spec=MCPServerConnection)
        conn._initialized = False
        conn.initialize = AsyncMock(side_effect=[False, True])
        conn.list_tools = AsyncMock(return_value=[{"name": "ping", "description": "p", "inputSchema": {}}])

        adapter = MCPToolAdapter("demo", conn, retry_cooldown_seconds=0.0)

        # First attempt fails init -> returns [], stays uninitialized
        assert adapter.get_schemas() == []
        assert adapter._initialized is False
        assert adapter._consecutive_failures == 1

        # Second attempt succeeds -> caches tools
        schemas = adapter.get_schemas()
        assert len(schemas) == 1
        assert schemas[0]["function"]["name"] == "mcp_demo_ping"
        assert adapter._initialized is True
        assert adapter._consecutive_failures == 0

    def test_cooldown_blocks_immediate_retry(self):
        conn = MagicMock(spec=MCPServerConnection)
        conn._initialized = False
        conn.initialize = AsyncMock(return_value=False)

        adapter = MCPToolAdapter("demo", conn, retry_cooldown_seconds=60.0)
        assert adapter.get_schemas() == []
        assert adapter.get_schemas() == []
        assert conn.initialize.call_count == 1


class TestMCPConnectionReconnectAndCleanup:
    def test_initialize_retries_and_recovers(self):
        conn = MCPServerConnection("demo", "python", ["x.py"], max_retries=1, retry_backoff_seconds=0.0)

        session_ok = MagicMock()
        session_ok.initialize = AsyncMock()

        calls = {"n": 0}

        class _Ctx:
            def __init__(self, value):
                self._value = value

            async def __aenter__(self):
                return self._value

            async def __aexit__(self, *args):
                return False

        def fake_stdio(_params):
            calls["n"] += 1
            if calls["n"] == 1:
                raise OSError("spawn failed")
            return _Ctx((MagicMock(), MagicMock()))

        with (
            patch("orchestrator.mcp.client.stdio_client", side_effect=fake_stdio),
            patch("orchestrator.mcp.client.ClientSession", return_value=_Ctx(session_ok)),
        ):
            ok = asyncio.run(conn.initialize())
            assert ok is True
            assert conn._initialized is True
            asyncio.run(conn.close())

    def test_call_tool_reconnects_on_transport_error(self):
        conn = MCPServerConnection("demo", "python", ["x.py"], max_retries=0, retry_backoff_seconds=0.0)
        bad_session = MagicMock()
        bad_session.call_tool = AsyncMock(side_effect=BrokenPipeError("pipe closed"))

        good_session = MagicMock()
        good_session.call_tool = AsyncMock(
            return_value=SimpleNamespace(
                content=[TextContent(type="text", text="ok")],
                isError=False,
            )
        )

        conn._session = bad_session
        conn._initialized = True

        async def fake_reconnect():
            conn._session = good_session
            conn._initialized = True
            return True

        conn.reconnect = AsyncMock(side_effect=fake_reconnect)

        res = asyncio.run(conn.call_tool("echo", {"x": 1}))
        assert res == "ok"
        conn.reconnect.assert_awaited_once()

    def test_call_tool_does_not_reconnect_on_tool_error(self):
        conn = MCPServerConnection("demo", "python", ["x.py"])
        session = MagicMock()
        session.call_tool = AsyncMock(
            return_value=SimpleNamespace(
                content=[TextContent(type="text", text="bad input")],
                isError=True,
            )
        )
        conn._session = session
        conn._initialized = True
        conn.reconnect = AsyncMock()

        with pytest.raises(RuntimeError, match="MCP tool error: bad input"):
            asyncio.run(conn.call_tool("echo", {}))
        conn.reconnect.assert_not_awaited()

    def test_cleanup_resets_exit_stack_and_kills_windows_tree_on_timeout(self):
        conn = MCPServerConnection("demo", "python", ["x.py"], cleanup_timeout_seconds=0.5)
        old_stack = MagicMock()
        old_stack.aclose = AsyncMock(side_effect=TimeoutError())
        conn._exit_stack = old_stack
        conn._pid = 43210
        conn._initialized = True

        with (
            patch("orchestrator.mcp.client.sys.platform", "win32"),
            patch("orchestrator.mcp.client._kill_windows_process_tree") as kill_mock,
        ):
            asyncio.run(conn.close())

        kill_mock.assert_called_once_with(43210)
        assert conn._exit_stack is not old_stack
        assert conn._initialized is False
        assert conn._pid is None
