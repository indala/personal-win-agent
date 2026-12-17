import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from mcp.types import TextContent

from orchestrator.context.canonical import CanonicalContext
from orchestrator.context.compactor import OneBoundaryCompactor
from orchestrator.context.store import ArtifactStore, ExecutionLog
from orchestrator.core import LLMClient, ToolExecutor
from orchestrator.mcp.client import MCPServerConnection
from orchestrator.tool_orchestrator import select_tool_schemas


def test_append_only_investigation_deduplicates_then_stays_tier1(tmp_path):
    large = "repeat-" * 700
    messages = [
        {"role": "user", "content": "investigate"},
        {"role": "tool", "tool_call_id": "call-1", "content": large},
        {"role": "tool", "tool_call_id": "call-2", "content": large},
        {"role": "assistant", "content": "working"},
        {"role": "user", "content": "continue"},
        {"role": "assistant", "content": "tail"},
    ]
    context = CanonicalContext(system_prompt="system", checkpoint=None, messages=messages)
    original = [dict(message) for message in messages]

    rebuilt, metrics = OneBoundaryCompactor(threshold=0.70).compact(
        context,
        max_input_tokens=1000,
        target_floor_ratio=0.50,
        protect_last_n=2,
        llm=object(),
        artifact_store=ArtifactStore(tmp_path),
    )

    assert context.messages == original
    assert metrics["tier1_ran"] is True
    assert metrics["tier2_ran"] is False


def test_large_output_eager_offload_and_bounded_retrieval(tmp_path):
    store = ArtifactStore(tmp_path)
    log = ExecutionLog(tmp_path / "events.jsonl")
    original = "0123456789" * 600

    preview, ref = store.offload_if_large(original, tool_name="search")
    canonical = CanonicalContext(
        system_prompt="system",
        checkpoint=None,
        messages=[{"role": "tool", "tool_call_id": "call-1", "content": preview}],
    )
    log.append("artifact_offload", artifact_id=ref.artifact_id, full_payload_preserved=True)
    log.append("tool_result", tool_call_id="call-1", content=preview)

    first = store.read_range(ref.artifact_id, offset=0, limit=32)
    second = store.read_range(ref.artifact_id, offset=32, limit=32)

    assert ref is not None
    assert len(preview) < len(original)
    assert store.get(ref.artifact_id) == original
    assert first["text"] == original[:32]
    assert second["text"] == original[32:64]
    assert log.events[0]["type"] == "artifact_offload"


def test_wrapped_mws_read_and_write_through_tool_executor():
    catalog = {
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
    }
    confirmations = []
    executor = ToolExecutor(
        confirmation_provider=lambda request: confirmations.append(request) or False,
        trusted_catalog=catalog,
    )
    executor.tool_map["mcp_mws_call_tool"] = lambda **kwargs: "ok"

    read_result = executor.execute(
        "mcp_mws_call_tool",
        {"server": "explorer", "name": "read_file", "arguments": {"path": "a.txt"}},
    )
    write_result = executor.execute(
        "mcp_mws_call_tool",
        {
            "server": "explorer",
            "name": "write_file",
            "arguments": {"path": "a.txt", "content": "x"},
        },
    )

    assert read_result == "ok"
    assert "confirmation" in write_result.lower()
    assert len(confirmations) == 1


def test_mid_task_failover_provider_render_and_mcp_dispatch_safety():
    canonical = [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "investigate"},
        {"role": "assistant", "content": "working", "reasoning_content": "opaque"},
        {"role": "tool", "tool_call_id": "call-1", "content": "result"},
        {"role": "assistant", "content": "continue"},
        {"role": "user", "content": "finish"},
        {"role": "assistant", "content": "still working"},
        {"role": "user", "content": "provide final answer"},
    ]

    ep = SimpleNamespace(base_url="https://api.openai.com/v1", name="openai")
    with patch("orchestrator.prompt_caching.cache_enabled", return_value=True):
        client = object.__new__(LLMClient)
        client.backend = "openai"
        rendered_chat = client._prepare_messages_for_endpoint(
            canonical,
            base_url=ep.base_url,
            model="gpt-4o",
        )
        client.backend = "anthropic"
        rendered_stream = client._prepare_messages_for_endpoint(
            canonical,
            base_url="https://api.anthropic.com/v1",
            model="claude-3-5-sonnet",
        )

    assert canonical[2]["reasoning_content"] == "opaque"
    assert all("reasoning_content" not in message for message in rendered_chat)
    assert all("cache_control" not in str(message) for message in rendered_chat)
    assert any("cache_control" in str(message) for message in rendered_stream)

    conn = MCPServerConnection("demo", "python", ["x.py"])
    conn._session = MagicMock()
    conn._session.call_tool = AsyncMock(side_effect=BrokenPipeError("pipe closed"))
    conn._initialized = True
    conn._reconnect = AsyncMock(return_value=True)

    try:
        asyncio.run(conn.call_tool_structured("write", {"x": 1}))
    except ConnectionError as exc:
        assert "outcome unknown" in str(exc)
    else:
        raise AssertionError("transport failure should raise without replay")
    conn._reconnect.assert_awaited_once()


def test_static_meta_tools_token_prefix_is_stable_and_small(monkeypatch):
    import orchestrator.tool_orchestrator as module

    schemas = [
        {"function": {"name": "get_raphael_ui_state", "parameters": {"type": "object"}}},
        {"function": {"name": "desktop_snapshot_v2", "parameters": {"type": "object"}}},
        {"function": {"name": "mcp_mws_search_tools", "parameters": {"type": "object"}}},
        {"function": {"name": "mcp_mws_describe_tool", "parameters": {"type": "object"}}},
        {"function": {"name": "mcp_mws_call_tool", "parameters": {"type": "object"}}},
        {"function": {"name": "mcp_mws_read_artifact", "parameters": {"type": "object"}}},
    ]
    schemas.extend(
        {
            "function": {
                "name": f"mcp_mws_child_tool_{index}",
                "parameters": {"type": "object"},
            }
        }
        for index in range(20)
    )
    monkeypatch.setattr(module, "get_tool_schemas", lambda: schemas)

    static = select_tool_schemas(query="read file", static_meta_tools=True)
    query_specific = select_tool_schemas(query="database query", include_mcp=True)

    static_tokens = sum(max(1, len(str(schema)) // 4) for schema in static)
    dynamic_tokens = sum(max(1, len(str(schema)) // 4) for schema in query_specific)

    assert {schema["function"]["name"] for schema in static} == {
        "get_raphael_ui_state",
        "desktop_snapshot_v2",
        "mcp_mws_search_tools",
        "mcp_mws_describe_tool",
        "mcp_mws_call_tool",
        "mcp_mws_read_artifact",
    }
    assert static_tokens < dynamic_tokens
