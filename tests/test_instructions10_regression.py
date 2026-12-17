import asyncio


def test_orchestrator_core_backward_compatible_exports():
    from orchestrator.core import (
        LLMClient,
        RequestBudget,
        RaphaelOrchestrator,
        ToolExecutor,
        _is_llm_error,
        _parse_tool_args,
    )
    from orchestrator.llm_client import (
        LLMClient as ModuleLLMClient,
        RequestBudget as ModuleRequestBudget,
        _is_llm_error as module_is_llm_error,
        _parse_tool_args as module_parse_tool_args,
    )
    from orchestrator.tool_executor import ToolExecutor as ModuleToolExecutor

    assert ModuleLLMClient is LLMClient
    assert ModuleRequestBudget is RequestBudget
    assert module_is_llm_error is _is_llm_error
    assert module_parse_tool_args is _parse_tool_args
    assert ModuleToolExecutor is ToolExecutor
    assert _parse_tool_args("not-json") == {}
    assert RaphaelOrchestrator is not None


def test_mcp_read_only_denies_mutating_tool_before_shared_executor(monkeypatch):
    from raphael_mcp_server import RaphaelToolsMCP

    server = RaphaelToolsMCP(
        "RaphaelRO",
        export_profile="all",
        permission_mode="read_only",
    )
    server._ensure_loaded()

    def should_not_run(**kwargs):
        raise AssertionError("mutating function should not execute")

    assert server._tool_map is not None
    server._tool_map["power_shutdown"] = should_not_run

    result = asyncio.run(
        server._execute_registered_tool("power_shutdown", {"confirm": True})
    )

    assert result.is_error
    assert "read-only mode" in result.content[0].text


def test_mcp_confirmation_provider_is_enforced_through_shared_executor(monkeypatch):
    from raphael_mcp_server import RaphaelToolsMCP

    calls = []
    server = RaphaelToolsMCP(
        "RaphaelConfirm",
        export_profile="all",
        permission_mode="read_write",
        confirmation_provider=lambda request: calls.append(request.tool_name) or False,
    )
    server._ensure_loaded()
    assert server._tool_map is not None
    server._tool_map["power_shutdown"] = lambda confirm=False: "SHUTDOWN"

    result = asyncio.run(
        server._execute_registered_tool("power_shutdown", {"confirm": True})
    )

    assert result.is_error
    assert "Needs your confirmation" in result.content[0].text
    assert calls == ["power_shutdown"]
