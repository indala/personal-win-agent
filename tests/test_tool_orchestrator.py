import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from orchestrator.tool_orchestrator import ToolDomain, ToolOrchestrator, select_tool_schemas


def test_classify_audio_query():
    orch = ToolOrchestrator()
    domains = orch.classify_query("set volume to 50")
    assert ToolDomain.AUDIO in domains
    schemas = orch.get_filtered_schemas("set volume to 50")
    assert any(s["function"]["name"] == "set_system_volume" for s in schemas)
    assert len(schemas) <= 15


def test_classify_mws_query():
    orch = ToolOrchestrator()
    domains = orch.classify_query("search the web for Raphael architecture")
    assert ToolDomain.MWS in domains


def test_general_capabilities_route_through_mws_without_local_fallback(monkeypatch):
    import orchestrator.tool_orchestrator as tool_orchestrator

    schemas = [
        {"function": {"name": "get_raphael_ui_state"}},
        {"function": {"name": "read_file"}},
        {"function": {"name": "web_search"}},
        {"function": {"name": "mcp_mws_search_tools"}},
        {"function": {"name": "mcp_mws_call_tool"}},
        {"function": {"name": "mcp_filesystem_read_file"}},
    ]
    monkeypatch.setattr(tool_orchestrator, "get_tool_schemas", lambda: schemas)

    orch = ToolOrchestrator()
    names = {s["function"]["name"] for s in orch.get_filtered_schemas("read file main.py")}

    assert names == {"get_raphael_ui_state", "mcp_mws_search_tools", "mcp_mws_call_tool"}


def test_unclassified_requests_get_mws_gateway_but_not_other_mcp(monkeypatch):
    import orchestrator.tool_orchestrator as tool_orchestrator

    schemas = [
        {"function": {"name": name}}
        for name in (
            "get_raphael_ui_state",
            "mcp_mws_search_tools",
            "mcp_mws_list_servers",
            "mcp_mws_describe_tool",
            "mcp_mws_call_tool",
            "mcp_filesystem_read_file",
        )
    ]
    monkeypatch.setattr(tool_orchestrator, "get_tool_schemas", lambda: schemas)

    names = {
        schema["function"]["name"]
        for schema in ToolOrchestrator().get_filtered_schemas("summarize this PDF")
    }

    assert names == {
        "get_raphael_ui_state",
        "mcp_mws_search_tools",
        "mcp_mws_list_servers",
        "mcp_mws_describe_tool",
        "mcp_mws_call_tool",
    }


def test_explicit_mcp_exclusion_removes_mws(monkeypatch):
    import orchestrator.tool_orchestrator as tool_orchestrator

    schemas = [
        {"function": {"name": "desktop_snapshot_v2"}},
        {"function": {"name": "mcp_mws_search_tools"}},
    ]
    monkeypatch.setattr(tool_orchestrator, "get_tool_schemas", lambda: schemas)

    selected = select_tool_schemas(query="read file main.py", include_mcp=False)
    assert {s["function"]["name"] for s in selected} == set()
