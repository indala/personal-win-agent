"""Tests for Raphael's mws-style MCP gateway, stateless agents, and loop guards."""

import asyncio
import json

import pytest


def test_gateway_exposes_compact_tools_without_memory():
    from raphael_mcp_server import RaphaelToolsMCP

    server = RaphaelToolsMCP("RaphaelTest", export_profile="gateway")
    server._ensure_loaded()
    names = [t.name for t in server._tools or []]
    assert names == [
        "search_raphael_tools",
        "describe_raphael_tool",
        "call_raphael_tool",
        "list_raphael_agents",
        "create_raphael_agent",
        "edit_raphael_agent",
        "delete_raphael_agent",
        "run_raphael_agent",
    ]
    catalog_names = set(server._catalog_tools or {})
    assert not any(n.startswith(("memory_", "knowledge_", "mcp_")) for n in catalog_names)
    blocked = {
        "remember", "recall", "forget",
        "recall_memory", "save_memory", "list_memories", "delete_memory_entry",
        "flush_memory", "learn_from_feedback",
        "list_knowledge_files", "read_knowledge_file",
        "create_goal", "list_goals", "update_goal", "archive_goal",
    }
    assert not (blocked & catalog_names)
    assert not (blocked & set(server._tool_map or {}))

    res_mem = asyncio.run(
        server._handle_gateway_call("call_raphael_tool", {"name": "recall_memory", "arguments": {"query": "x"}})
    )
    assert res_mem.is_error


def test_gateway_search_describe_and_list_agents():
    from raphael_mcp_server import RaphaelToolsMCP

    server = RaphaelToolsMCP("RaphaelTest", export_profile="gateway")
    server._ensure_loaded()

    res_search = asyncio.run(
        server._handle_gateway_call("search_raphael_tools", {"query": "screen", "limit": 5})
    )
    assert not res_search.is_error
    items = json.loads(res_search.content[0].text)
    assert isinstance(items, list) and len(items) >= 1

    first_name = items[0]["name"]
    res_desc = asyncio.run(
        server._handle_gateway_call("describe_raphael_tool", {"name": first_name})
    )
    assert not res_desc.is_error
    desc = json.loads(res_desc.content[0].text)
    assert desc["name"] == first_name
    assert "inputSchema" in desc

    res_agents = asyncio.run(server._handle_gateway_call("list_raphael_agents", {}))
    assert not res_agents.is_error
    agents = json.loads(res_agents.content[0].text)
    agent_names = {a["name"] for a in agents}
    assert "librarian" not in agent_names
    assert "manager" not in agent_names
    assert "tool_manager" not in agent_names
    assert {"researcher", "coding", "desktop"}.issubset(agent_names)


def test_stateless_agent_mode_blocks_memory_and_mcp(monkeypatch):
    from agents.base_agent import BaseAgent, stateless_agent_mode

    class _DummyAgent(BaseAgent):
        name = "dummy"
        description = "dummy"
        allow_all_tools = True

        def run(self, _query, _llm, _executor):
            return "ok"

    called = {"load": False, "record": False}
    monkeypatch.setattr(
        "memory.agent_memory.get_context",
        lambda *_a, **_kw: called.__setitem__("load", True) or "secret",
    )
    monkeypatch.setattr(
        "memory.agent_memory.record_interaction",
        lambda *_a, **_kw: called.__setitem__("record", True),
    )

    agent = _DummyAgent()
    with stateless_agent_mode():
        assert agent._load_agent_memory("hi") == ""
        agent._record_outcome("hi", ["read_file"])
        schemas = agent.select_schemas("remember something")
        schema_names = {s["function"]["name"] for s in schemas}
        assert not any(n.startswith(("memory_", "knowledge_", "mcp_")) for n in schema_names)
        assert "recall_memory" not in schema_names
        assert "save_memory" not in schema_names
        assert "read_knowledge_file" not in schema_names
        assert "create_goal" not in schema_names
        assert "delegate_to_agent" not in schema_names

    assert called["load"] is False
    assert called["record"] is False


def test_run_agent_stateless_rejects_librarian():
    from orchestrator.agent_orchestrator import run_agent_stateless

    with pytest.raises(ValueError, match="not available in stateless MCP mode"):
        run_agent_stateless("librarian", "what do you remember about me?")


def test_tool_orchestrator_filters_mws_raphael_loops():
    from orchestrator.tool_orchestrator import select_tool_schemas

    extra = [
        {
            "type": "function",
            "function": {
                "name": "mcp_mws_run_raphael_agent",
                "description": "loop",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "mcp_mws_raphael_screenshot",
                "description": "loop",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "mcp_mws_custom_external_tool",
                "description": "ok",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    ]
    selected = select_tool_schemas(query="external", include_mcp=True, extra_schemas=extra)
    names = {s["function"]["name"] for s in selected}
    assert "mcp_mws_run_raphael_agent" not in names
    assert "mcp_mws_raphael_screenshot" not in names
    assert "mcp_mws_custom_external_tool" in names


def test_mcp_agent_profile_crud_and_cache_invalidation(tmp_path, monkeypatch):
    import config
    from raphael_mcp_server import RaphaelToolsMCP

    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    server = RaphaelToolsMCP("RaphaelTest", export_profile="gateway")
    server._ensure_loaded()

    res_create = asyncio.run(
        server._handle_gateway_call(
            "create_raphael_agent",
            {
                "name": "showreel_reviewer",
                "role": "Code Reviewer",
                "instruction": "Review TypeScript and Python diffs carefully.",
                "tips": ["Check edge cases", "Keep feedback concise"],
                "base_agent": "coding",
            },
        )
    )
    assert not res_create.is_error
    created = json.loads(res_create.content[0].text)
    assert created["name"] == "showreel_reviewer"
    assert created["version"] == 1

    res_edit = asyncio.run(
        server._handle_gateway_call(
            "edit_raphael_agent",
            {"name": "showreel_reviewer", "tips": ["Also verify tests"]},
        )
    )
    assert not res_edit.is_error
    edited = json.loads(res_edit.content[0].text)
    assert edited["version"] == 2
    assert edited["tips"] == ["Also verify tests"]

    res_list = asyncio.run(server._handle_gateway_call("list_raphael_agents", {}))
    listed = json.loads(res_list.content[0].text)
    assert any(a["name"] == "showreel_reviewer" and a["kind"] == "profile" for a in listed)

    res_del = asyncio.run(
        server._handle_gateway_call("delete_raphael_agent", {"name": "showreel_reviewer"})
    )
    assert not res_del.is_error


def test_tool_executor_mtime_file_cache_and_invalidation(tmp_path):
    from orchestrator.core import ToolExecutor

    target = tmp_path / "sample.txt"
    target.write_text("hello v1", encoding="utf-8")

    ex = ToolExecutor()
    ex.invalidate_cache()
    out1 = ex.execute("read_file", {"file_path": str(target)})
    assert "hello v1" in out1

    # Write via ToolExecutor should invalidate path cache
    ex.execute("write_file", {"file_path": str(target), "content": "hello v2"})
    out2 = ex.execute("read_file", {"file_path": str(target)})
    assert "hello v2" in out2


def test_run_agent_stateless_uses_cache(tmp_path, monkeypatch):
    import config
    from orchestrator.agent_orchestrator import run_agent_stateless
    from orchestrator.cache_manager import get_cache_manager

    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    get_cache_manager().clear("mcp_agent")

    calls = {"n": 0}

    class _FakeAgent:
        def run(self, query, llm, executor):  # noqa: ARG002
            calls["n"] += 1
            return f"result-{calls['n']}"

    monkeypatch.setattr("orchestrator.agent_models.create_agent_llm", lambda *_a, **_kw: object())
    monkeypatch.setitem(
        __import__("agents")._AGENT_REGISTRY,
        "coding",
        _FakeAgent(),
    )

    # Default is opt-in (use_cache=False): each call executes fresh
    d1 = run_agent_stateless("coding", "check cache")
    d2 = run_agent_stateless("coding", "check cache")
    assert d1 == "result-1"
    assert d2 == "result-2"

    # Explicit opt-in (use_cache=True): second call reuses cached result
    r1 = run_agent_stateless("coding", "check cache", use_cache=True)
    r2 = run_agent_stateless("coding", "check cache", use_cache=True)
    assert r1 == "result-3"
    assert r2 == "result-3"
    assert calls["n"] == 3


def test_raphael_cli_config(capsys):
    from raphael.cli import main

    main(["config"])
    out = capsys.readouterr().out
    assert "raphael" in out
    assert '"-m"' in out
    assert '"raphael.server"' in out


def test_read_only_mode_blocks_mutating_tools(tmp_path):
    from raphael_mcp_server import RaphaelToolsMCP

    target = tmp_path / "ro_test.txt"
    server = RaphaelToolsMCP("RaphaelRO", export_profile="gateway", permission_mode="read_only")
    server._ensure_loaded()

    res = asyncio.run(
        server._handle_gateway_call(
            "call_raphael_tool",
            {"name": "write_file", "arguments": {"file_path": str(target), "content": "nope"}},
        )
    )
    assert res.is_error
    assert "--read-only" in res.content[0].text
    assert not target.exists()


def test_cooperative_cancellation_stops_tool_executor(tmp_path):
    import threading

    from agents.base_agent import stateless_agent_mode
    from orchestrator.core import ToolExecutor

    ev = threading.Event()
    ev.set()
    ex = ToolExecutor()
    with stateless_agent_mode(cancel_event=ev), pytest.raises(RuntimeError, match="cancelled by timeout"):
        ex.execute("read_file", {"file_path": str(tmp_path / "x.txt")})


def test_dynamic_profile_agent_registers_and_honors_empty_tools(tmp_path, monkeypatch):
    import config
    from agents import _AGENT_REGISTRY, discover_agents
    from orchestrator.mcp_agent_profiles import create_profile, delete_profile

    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    discover_agents()

    create_profile(
        name="pure_thinker",
        role="Thinker",
        instruction="Answer without tools.",
        allowed_tools=[],
    )
    assert "pure_thinker" in _AGENT_REGISTRY
    assert _AGENT_REGISTRY["pure_thinker"].select_schemas("anything") == []

    assert delete_profile("pure_thinker") is True
    assert "pure_thinker" not in _AGENT_REGISTRY


def test_profile_storage_preserves_corrupt_json_and_validates(tmp_path, monkeypatch):
    import pytest

    import config
    from orchestrator.mcp_agent_profiles import (
        ProfileStorageError,
        create_profile,
        delete_profile,
        edit_profile,
        list_profiles,
    )

    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))

    with pytest.raises(ValueError, match="Invalid base_agent"):
        create_profile(
            name="bad_base",
            role="Role",
            instruction="Instr",
            base_agent="librarian",
        )

    prof = create_profile(
        name="valid_prof",
        role="Helper",
        instruction="Do work.",
        allowed_tools=["read_file"],
    )
    assert prof["allowed_tools"] == ["read_file"]

    with pytest.raises(ValueError, match="cannot be blank"):
        edit_profile("valid_prof", role="   ")

    with pytest.raises(ValueError, match="Cannot specify both"):
        edit_profile("valid_prof", allowed_tools=["read_file"], reset_allowed_tools=True)

    updated = edit_profile("valid_prof", reset_allowed_tools=True)
    assert updated["allowed_tools"] is None

    # Corrupt JSON must raise ProfileStorageError and preserve file contents
    store_path = tmp_path / "mcp_agent_profiles.json"
    store_path.write_text("{broken json", encoding="utf-8")
    with pytest.raises(ProfileStorageError):
        list_profiles()
    assert store_path.read_text(encoding="utf-8") == "{broken json"

    store_path.unlink()
    assert delete_profile("valid_prof") is False


def test_parallel_safe_tools_excludes_file_writers():
    from orchestrator.tools import PARALLEL_SAFE_TOOLS

    assert "process_file" not in PARALLEL_SAFE_TOOLS
    assert "save_output" not in PARALLEL_SAFE_TOOLS
    assert "read_file" in PARALLEL_SAFE_TOOLS
