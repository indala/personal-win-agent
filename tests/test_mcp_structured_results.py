import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from mcp.types import ImageContent, TextContent

from orchestrator.mcp.client import MCPServerConnection


def test_call_tool_structured_preserves_text_and_image_blocks():
    conn = MCPServerConnection("demo", "python", ["x.py"])
    session = MagicMock()
    session.call_tool = AsyncMock(
        return_value=SimpleNamespace(
            content=[
                TextContent(type="text", text="hello"),
                ImageContent(type="image", data="aGVsbG8=", mimeType="image/png"),
            ],
            isError=False,
        )
    )
    conn._session = session
    conn._initialized = True

    envelope = asyncio.run(conn.call_tool_structured("capture", {}))

    assert envelope["status"] == "success"
    assert envelope["content"][0] == {"type": "text", "text": "hello"}
    assert envelope["content"][1]["type"] == "image"
    assert envelope["content"][1]["mime_type"] == "image/png"
    assert envelope["metadata"] == {"server": "demo", "tool": "capture"}


def test_call_tool_text_formatter_formats_images_cleanly():
    conn = MCPServerConnection("demo", "python", ["x.py"])
    session = MagicMock()
    session.call_tool = AsyncMock(
        return_value=SimpleNamespace(
            content=[
                TextContent(type="text", text="hello"),
                ImageContent(type="image", data="png-data", mimeType="image/png"),
            ],
            isError=False,
        )
    )
    conn._session = session
    conn._initialized = True

    text = asyncio.run(conn.call_tool("capture", {}))

    assert "hello" in text
    assert "[Image: image/png," in text
    assert "ImageContent(" not in text


def test_call_tool_structured_error_response_is_not_reconnected():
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

    envelope = asyncio.run(conn.call_tool_structured("echo", {}))

    assert envelope["status"] == "error"
    assert envelope["content"][0]["text"] == "bad input"
    conn._reconnect.assert_not_awaited()

    with pytest.raises(RuntimeError, match="MCP tool error: bad input"):
        asyncio.run(conn.call_tool("echo", {}))
    conn._reconnect.assert_not_awaited()


def test_post_dispatch_transport_failure_does_not_replay():
    conn = MCPServerConnection("demo", "python", ["x.py"])
    session = MagicMock()
    session.call_tool = AsyncMock(side_effect=BrokenPipeError("pipe closed"))
    conn._session = session
    conn._initialized = True
    conn._reconnect = AsyncMock(return_value=True)

    with pytest.raises(ConnectionError, match="outcome unknown"):
        asyncio.run(conn.call_tool_structured("write", {"x": 1}))

    conn._reconnect.assert_awaited_once()
