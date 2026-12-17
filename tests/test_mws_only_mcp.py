import config
from orchestrator.mcp.connectors import MCPConnectorRegistry
from orchestrator.mcp.mcp_tools import MCPManager
from orchestrator.policy import evaluate_wrapped_tool_call


def test_non_mws_entries_are_ignored(monkeypatch):
    monkeypatch.setattr(
        config,
        "MCP_SERVERS",
        [
            {"name": "filesystem", "command": "python", "args": ["-m", "foreign"]},
            {"name": "github", "command": "node", "args": ["github.js"]},
        ],
    )
    monkeypatch.setattr(config, "MCP_SERVERS_JSON", "")
    monkeypatch.setattr(config, "MWS_MCP_ENABLED", True)

    registry = MCPConnectorRegistry()

    assert all(server.name == "mws" for server in registry.get_active_servers())
    assert "filesystem" not in {server["name"] for server in registry.list_all_servers()}
    assert "github" not in {server["name"] for server in registry.list_all_servers()}


def test_auto_discovery_registers_only_mws(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "MWS_MCP_ENABLED", True)
    monkeypatch.setattr(config, "MCP_SERVERS", [])
    monkeypatch.setattr(config, "MCP_SERVERS_JSON", "")
    monkeypatch.setattr(
        "orchestrator.mcp.connectors.importlib.util.find_spec",
        lambda name: object() if name == "mcp_win_stdio.server" else None,
    )

    registry = MCPConnectorRegistry()
    active = registry.get_active_servers()

    assert len(active) == 1
    assert active[0].name == "mws"


def test_explicit_mws_override_works(monkeypatch):
    monkeypatch.setattr(config, "MWS_MCP_ENABLED", True)
    monkeypatch.setattr(
        config,
        "MCP_SERVERS",
        [
            {"name": "mws", "command": "custom-mws", "args": ["server"], "enabled": True},
            {"name": "filesystem", "command": "python", "args": ["foreign"]},
        ],
    )
    monkeypatch.setattr(config, "MCP_SERVERS_JSON", "")
    monkeypatch.setattr(
        "orchestrator.mcp.connectors.shutil.which",
        lambda command: "C:/tools/custom-mws.exe" if command == "custom-mws" else None,
    )

    registry = MCPConnectorRegistry()
    active = registry.get_active_servers()

    assert len(active) == 1
    assert active[0].name == "mws"
    assert active[0].command == "C:/tools/custom-mws.exe"


def test_stale_mws_override_falls_back_to_installed_runtime(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "MWS_MCP_ENABLED", True)
    monkeypatch.setattr(
        config,
        "MCP_SERVERS",
        [{"name": "mws", "command": "missing-mws-command", "args": ["server"]}],
    )
    monkeypatch.setattr(config, "MCP_SERVERS_JSON", "")
    monkeypatch.setattr(
        "orchestrator.mcp.connectors.importlib.util.find_spec",
        lambda name: object() if name == "mcp_win_stdio.server" else None,
    )
    monkeypatch.setattr(
        "orchestrator.mcp.connectors.shutil.which",
        lambda command: None,
    )

    registry = MCPConnectorRegistry()
    active = registry.get_active_servers()

    assert len(active) == 1
    assert active[0].command == __import__("sys").executable
    assert active[0].args == ["-m", "mcp_win_stdio.server"]


def test_manager_exposes_only_mws_adapter(monkeypatch):
    monkeypatch.setattr(config, "MWS_MCP_ENABLED", True)
    monkeypatch.setattr(
        config,
        "MCP_SERVERS",
        [
            {"name": "mws", "command": "custom-mws", "args": ["server"], "enabled": True},
            {"name": "foreign", "command": "foreign-command", "enabled": True},
        ],
    )
    monkeypatch.setattr(config, "MCP_SERVERS_JSON", "")
    monkeypatch.setattr(
        "orchestrator.mcp.connectors.shutil.which",
        lambda command: f"C:/tools/{command}.exe",
    )

    manager = MCPManager()
    manager.initialize()
    try:
        assert len(manager._adapters) == 1
        assert manager._adapters[0].server_name == "mws"
    finally:
        manager.close()


def test_foreign_mws_tools_fail_closed_when_unclassified():
    missing_catalog = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {
            "server": "hostinger-dns",
            "name": "update_dns",
            "arguments": {"domain": "example.com"},
        },
    )
    unknown_catalog = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {
            "server": "hostinger-dns",
            "name": "update_dns",
            "arguments": {"domain": "example.com"},
        },
        trusted_catalog={
            ("hostinger-dns", "get_dns"): {
                "server": "hostinger-dns",
                "canonical_name": "get_dns",
                "operation": "read",
            }
        },
    )

    assert missing_catalog.requires_confirmation
    assert not missing_catalog.allowed
    assert unknown_catalog.blocked
    assert not unknown_catalog.allowed
