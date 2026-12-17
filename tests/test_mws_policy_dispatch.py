from orchestrator.context.store import ArtifactStore
from orchestrator.policy import evaluate_wrapped_tool_call
from orchestrator.tool_orchestrator import select_tool_schemas


def _catalog():
    return {
        ("git", "git_status"): {
            "server": "git",
            "canonical_name": "git_status",
            "operation": "read",
        },
        ("explorer", "read_file"): {
            "server": "explorer",
            "canonical_name": "read_file",
            "operation": "read",
        },
        ("explorer", "write_file"): {
            "server": "explorer",
            "canonical_name": "write_file",
            "operation": "write",
        },
        ("explorer", "delete_file"): {
            "server": "explorer",
            "canonical_name": "delete_file",
            "operation": "destructive",
        },
        ("terminal", "run_command"): {
            "server": "terminal",
            "canonical_name": "run_command",
            "operation": "shell",
        },
        ("db", "execute_query"): {
            "server": "db",
            "canonical_name": "execute_query",
            "operation": "database_mutation",
        },
    }


def test_safe_read_via_call_tool_is_allowed():
    decision = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {"server": "explorer", "name": "read_file", "arguments": {"path": "a.txt"}},
        trusted_catalog=_catalog(),
    )
    assert decision.allowed
    assert decision.risk == "read"


def test_file_write_via_call_tool_requires_confirmation():
    decision = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {"server": "explorer", "name": "write_file", "arguments": {"path": "a.txt"}},
        trusted_catalog=_catalog(),
    )
    assert decision.requires_confirmation
    assert not decision.allowed


def test_delete_via_call_tool_requires_confirmation_or_denial():
    decision = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {"server": "explorer", "name": "delete_file", "arguments": {"path": "a.txt"}},
        trusted_catalog=_catalog(),
    )
    assert decision.requires_confirmation or decision.blocked


def test_shell_via_call_tool_enforces_underlying_command_policy():
    destructive = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {"server": "terminal", "name": "run_command", "arguments": {"command": "del /s important"}},
        trusted_catalog=_catalog(),
    )
    assert destructive.blocked


def test_database_mutation_via_call_tool_requires_confirmation():
    decision = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {"server": "db", "name": "execute_query", "arguments": {"sql": "DELETE FROM users"}},
        trusted_catalog=_catalog(),
    )
    assert decision.requires_confirmation
    assert not decision.allowed


def test_unknown_server_or_tool_fails_closed():
    unknown_server = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {"server": "unknown", "name": "read_file", "arguments": {}},
        trusted_catalog=_catalog(),
    )
    unknown_tool = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {"server": "explorer", "name": "missing_tool", "arguments": {}},
        trusted_catalog=_catalog(),
    )
    assert unknown_server.blocked
    assert unknown_tool.blocked


def test_name_collision_without_server_fails_closed():
    collision_catalog = {
        ("server_a", "shared_read"): {"canonical_name": "shared_read", "operation": "read"},
        ("server_b", "shared_read"): {"canonical_name": "shared_read", "operation": "read"},
    }
    decision = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {"name": "shared_read", "arguments": {}},
        trusted_catalog=collision_catalog,
    )
    assert decision.blocked


def test_spoofed_risk_and_read_only_hints_are_ignored():
    decision = evaluate_wrapped_tool_call(
        "mcp_mws_call_tool",
        {
            "server": "explorer",
            "name": "write_file",
            "arguments": {"path": "a.txt", "risk": "low", "read_only": True},
        },
        trusted_catalog=_catalog(),
    )
    assert decision.requires_confirmation
    assert not decision.allowed


def test_artifact_read_range_is_bounded_and_rejects_traversal(tmp_path):
    store = ArtifactStore(tmp_path)
    ref = store.put("abcdefghij", tool_name="test")

    result = store.read_range(ref.artifact_id, offset=2, limit=3)
    assert result["found"] is True
    assert result["text"] == "cde"
    assert result["total_chars"] == 10
    assert result["has_more"] is True

    traversal = store.read_range("../secret")
    assert traversal["found"] is False
    assert traversal["error"] == "invalid artifact_id"


def test_static_meta_tool_mode_is_stable_across_queries(monkeypatch):
    import orchestrator.tool_orchestrator as module

    schemas = [
        {"function": {"name": "get_raphael_ui_state"}},
        {"function": {"name": "desktop_snapshot_v2"}},
        {"function": {"name": "mcp_mws_search_tools"}},
        {"function": {"name": "mcp_mws_describe_tool"}},
        {"function": {"name": "mcp_mws_call_tool"}},
        {"function": {"name": "mcp_mws_read_artifact"}},
        {"function": {"name": "mcp_mws_child_write_file"}},
        {"function": {"name": "mcp_mws_child_read_file"}},
    ]
    monkeypatch.setattr(module, "get_tool_schemas", lambda: schemas)

    names_a = {
        schema["function"]["name"]
        for schema in select_tool_schemas(query="read one file", static_meta_tools=True)
    }
    names_b = {
        schema["function"]["name"]
        for schema in select_tool_schemas(query="delete many records", static_meta_tools=True)
    }

    assert names_a == names_b
    assert "mcp_mws_child_write_file" not in names_a
    assert "mcp_mws_call_tool" in names_a
