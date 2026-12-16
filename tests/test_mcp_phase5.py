"""Tests for Phase 5: MCP config consolidation, retries, reconnects, and Windows cleanup."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from mcp.types import TextContent, Tool as MCPTool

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
                },
                {"name": "srv_disabled", "command": "python", "enabled": False},
            ],
        )
        monkeypatch.setattr(config, "MWS_MCP_ENABLED", False)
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
        monkeypatch.setattr(config, "MWS_MCP_ENABLED", False)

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
        monkeypatch.setattr(config, "MWS_MCP_ENABLED", False)

        mgr = MCPManager()
        mgr.initialize()
        try:
            assert len(mgr._adapters) == 1
            adapter = mgr._adapters[0]
            assert adapter.server_name == "custom"
            assert adapter._connection._params.cwd == "C:/tmp"
        finally:
            mgr.close()

    def test_installed_mws_is_registered_by_default(self, monkeypatch, tmp_path):
        monkeypatch.setattr(config, "DATA_DIR", tmp_path)
        monkeypatch.setattr(config, "MWS_MCP_ENABLED", True)
        monkeypatch.setattr(
            "orchestrator.mcp.connectors.importlib.util.find_spec",
            lambda name: object() if name == "mcp_win_stdio.server" else None,
        )

        reg = MCPConnectorRegistry()
        active = {server.name: server for server in reg.get_active_servers()}

        assert active["mws"].command
        assert active["mws"].args == ["-m", "mcp_win_stdio.server"]

    def test_disabled_mws_setting_overrides_saved_entry(self, monkeypatch):
        monkeypatch.setattr(config, "MWS_MCP_ENABLED", False)
        monkeypatch.setattr(
            config,
            "MCP_SERVERS",
            [{"name": "mws", "command": "python", "args": ["-m", "mcp_win_stdio.server"]}],
        )
        monkeypatch.setattr(config, "MCP_SERVERS_JSON", "")

        reg = MCPConnectorRegistry()

        assert all(server.name != "mws" for server in reg.get_active_servers())


class TestMCPAdapterRetries:
    def test_transient_failure_is_not_sticky_and_recovers(self):
        conn = MagicMock(spec=MCPServerConnection)
        conn._initialized = False
        conn.initialize = AsyncMock(side_effect=[False, True])
        conn.list_tools = AsyncMock(
            return_value=[{"name": "ping", "description": "p", "inputSchema": {}}]
        )

        adapter = MCPToolAdapter("demo", conn, retry_cooldown_s=0.0)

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

        adapter = MCPToolAdapter("demo", conn, retry_cooldown_s=60.0)
        assert adapter.get_schemas() == []
        assert adapter.get_schemas() == []
        assert conn.initialize.call_count == 1


class TestMCPConnectionReconnectAndCleanup:
    def test_list_tools_supports_snake_case_sdk_schema_field(self):
        conn = MCPServerConnection("demo", "python", ["x.py"])
        session = MagicMock()
        session.list_tools = AsyncMock(
            return_value=SimpleNamespace(
                tools=[MCPTool(name="ping", description="p", inputSchema={"type": "object"})]
            )
        )
        conn._session = session
        conn._initialized = True

        tools = asyncio.run(conn.list_tools())

        assert tools == [{"name": "ping", "description": "p", "inputSchema": {"type": "object"}}]

    def test_list_tools_reconnects_once_and_recovers(self):
        conn = MCPServerConnection("demo", "python", ["x.py"])

        bad_session = MagicMock()
        bad_session.list_tools = AsyncMock(side_effect=BrokenPipeError("pipe closed"))
        good_session = MagicMock()
        good_session.list_tools = AsyncMock(return_value=SimpleNamespace(tools=[]))

        conn._session = bad_session
        conn._initialized = True

        async def fake_reconnect():
            conn._session = good_session
            conn._initialized = True
            return True

        conn._reconnect = AsyncMock(side_effect=fake_reconnect)

        tools = asyncio.run(conn.list_tools())
        assert tools == []
        conn._reconnect.assert_awaited_once()

    def test_call_tool_does_not_replay_on_transport_error(self):
        conn = MCPServerConnection("demo", "python", ["x.py"])
        bad_session = MagicMock()
        bad_session.call_tool = AsyncMock(side_effect=BrokenPipeError("pipe closed"))

        conn._session = bad_session
        conn._initialized = True
        conn._reconnect = AsyncMock(return_value=True)

        with pytest.raises(ConnectionError, match="outcome unknown"):
            asyncio.run(conn.call_tool("echo", {"x": 1}))
        conn._reconnect.assert_awaited_once()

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
        conn._reconnect = AsyncMock()

        with pytest.raises(RuntimeError, match="MCP tool error: bad input"):
            asyncio.run(conn.call_tool("echo", {}))
        conn._reconnect.assert_not_awaited()

    def test_cleanup_resets_exit_stack_and_state(self):
        conn = MCPServerConnection("demo", "python", ["x.py"])
        old_stack = MagicMock()
        old_stack.aclose = AsyncMock(side_effect=TimeoutError())
        conn._exit_stack = old_stack
        conn._session = MagicMock()
        conn._initialized = True

        asyncio.run(conn.close())

        assert conn._exit_stack is not old_stack
        assert conn._session is None
        assert conn._initialized is False
