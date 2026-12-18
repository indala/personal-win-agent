"""
MCP Client — manages Model Context Protocol server subprocess connections.

Each MCP server runs as a subprocess (stdio transport). The client
manages its lifecycle and exposes list_tools / call_tool.

Architecture inspired by Zero's internal/mcp/ pattern:
  - Server spawned on first use (lazy)
  - Health-checked via send_ping
  - Auto-restarted on connection failure
  - Windows Job Object / process-tree cleanup via mcp.client.stdio teardown
"""

import asyncio
import logging
import time
import contextvars
from contextlib import AsyncExitStack, suppress
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult, TextContent
import mcp.client.stdio as sdk_stdio

from orchestrator.win32_job import assign_process_to_job

logger = logging.getLogger(__name__)


_active_job_owner: contextvars.ContextVar[Any | None] = contextvars.ContextVar(
    "_active_mcp_job_owner", default=None
)


# Wrap the MCP SDK process spawn so the spawned child is assigned to a
# KILL_ON_JOB_CLOSE Job Object. This is private-SDK integration kept local to
# the MCP client and does not change the public MCP transport API.
_original_create_process = sdk_stdio._create_platform_compatible_process


async def _create_job_bound_process(*args, **kwargs):
    process = await _original_create_process(*args, **kwargs)
    owner = _active_job_owner.get()
    if owner is not None:
        try:
            pid = getattr(process, "pid", None)
            if pid:
                owner._child_job = assign_process_to_job(int(pid))
        except Exception as exc:
            logger.debug("Could not assign MCP process to Job Object: %s", exc)
    return process


sdk_stdio._create_platform_compatible_process = _create_job_bound_process


class MCPServerConnection:
    """
    Manages a single MCP server subprocess.

    Wraps MCP SDK's stdio_client + ClientSession with lifecycle
    management, health checks, and error recovery.
    """

    def __init__(
        self,
        name: str,
        command: str,
        args: list[str] | None = None,
        env: dict[str, str] | None = None,
        cwd: str | None = None,
    ):
        self.name = name
        self._params = StdioServerParameters(
            command=command,
            args=args or [],
            env=env,
            cwd=cwd,
        )
        self._exit_stack = AsyncExitStack()
        self._session: ClientSession | None = None
        self._stdio: Any | None = None
        self._write: Any | None = None
        self._initialized = False
        self._last_ping = 0.0
        self._conn_lock = asyncio.Lock()
        self._child_job = None
        self.server_instructions = ""

    # ── Connection Management ────────────────────────────────────────

    async def initialize(self) -> bool:
        """Connect and initialize the MCP server. Returns True on success."""
        async with self._conn_lock:
            return await self._initialize_unlocked()

    async def _initialize_unlocked(self) -> bool:
        if self._initialized and self._session is not None:
            return True
        await self._cleanup_unlocked()
        try:
            token = _active_job_owner.set(self)
            try:
                transport = await self._exit_stack.enter_async_context(stdio_client(self._params))
            finally:
                _active_job_owner.reset(token)
            self._stdio, self._write = transport
            self._session = await self._exit_stack.enter_async_context(
                ClientSession(self._stdio, self._write)
            )
            init_result = await self._session.initialize()
            self.server_instructions = (
                getattr(init_result, "instructions", None) or ""
            ).strip()
            self._initialized = True
            self._last_ping = time.time()
            logger.info("MCP server '%s' initialized", self.name)
            return True
        except Exception as e:
            logger.warning("MCP server '%s' init failed: %s", self.name, e)
            await self._cleanup_unlocked()
            return False

    async def ensure_connected(self) -> bool:
        """Ensure the MCP session is active, initializing lazily if needed."""
        if self._initialized and self._session is not None:
            return True
        return await self.initialize()

    async def _reconnect(self) -> bool:
        """Tear down any broken session/subprocess tree and reconnect once."""
        async with self._conn_lock:
            await self._cleanup_unlocked()
            return await self._initialize_unlocked()

    async def health(self) -> bool:
        """Check if the server is alive via ping."""
        if not self._session or not self._initialized:
            return False
        try:
            await self._session.send_ping()
            self._last_ping = time.time()
            return True
        except Exception:
            return False

    async def list_tools(self) -> list[dict]:
        """Return the list of tools from the server, reconnecting once on transport failure."""
        if not await self.ensure_connected():
            raise ConnectionError(f"MCP server '{self.name}' not initialized")

        for attempt in range(2):
            assert self._session is not None
            try:
                result = await self._session.list_tools()
                return [
                    {
                        "name": tool.name,
                        "description": tool.description or "",
                        "inputSchema": getattr(
                            tool, "inputSchema", getattr(tool, "input_schema", {})
                        ),
                    }
                    for tool in result.tools
                ]
            except Exception as e:
                if attempt == 0:
                    logger.warning(
                        "list_tools failed on '%s' (%s); reconnecting once", self.name, e
                    )
                    if await self._reconnect():
                        continue
                logger.error("Failed to list tools from '%s': %s", self.name, e)
                raise
        return []

    async def call_tool_structured(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Call an MCP tool and preserve text, image, resource, and unknown blocks."""
        if not await self.ensure_connected():
            return {
                "status": "error",
                "content": [{"type": "text", "text": f"MCP server '{self.name}' not initialized"}],
                "metadata": {"server": self.name, "tool": name},
            }

        assert self._session is not None
        try:
            result: CallToolResult = await self._session.call_tool(name, arguments)
        except Exception as e:
            logger.warning(
                "MCP tool '%s' on '%s' failed (%s); reconnecting without replaying",
                name,
                self.name,
                e,
            )
            reconnected = await self._reconnect()
            raise ConnectionError(
                f"MCP tool '{name}' on '{self.name}' failed after dispatch "
                f"(outcome unknown; not replayed; reconnected={reconnected}): {e}"
            ) from e

        normalized: list[dict[str, Any]] = []
        for content in result.content:
            content_type = getattr(content, "type", None)
            if isinstance(content, TextContent) or content_type == "text":
                normalized.append({
                    "type": "text",
                    "text": str(getattr(content, "text", "") or ""),
                })
                continue

            if content_type == "image" or content.__class__.__name__ == "ImageContent":
                mime_type = (
                    getattr(content, "mimeType", None)
                    or getattr(content, "mime_type", None)
                    or "application/octet-stream"
                )
                normalized.append({
                    "type": "image",
                    "mime_type": mime_type,
                    "data": getattr(content, "data", ""),
                })
                continue

            if content_type in ("resource", "resource_link") or content.__class__.__name__.lower().startswith("resource"):
                resource = getattr(content, "resource", content)
                if hasattr(resource, "model_dump"):
                    data = resource.model_dump(mode="json")
                elif isinstance(resource, dict):
                    data = resource
                else:
                    data = {"value": str(resource)}
                normalized.append({
                    "type": "resource",
                    "data": data,
                })
                continue

            if hasattr(content, "model_dump"):
                data = content.model_dump(mode="json")
            elif isinstance(content, dict):
                data = content
            else:
                data = {"value": str(content)}
            normalized.append({
                "type": "unknown",
                "data": data,
            })

        status = "error" if bool(getattr(result, "isError", False)) else "success"
        return {
            "status": status,
            "content": normalized,
            "metadata": {"server": self.name, "tool": name},
        }

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> str:
        """Backwards-compatible text formatter over call_tool_structured()."""
        envelope = await self.call_tool_structured(name, arguments)
        parts: list[str] = []
        for block in envelope["content"]:
            block_type = block.get("type")
            if block_type == "text":
                parts.append(str(block.get("text", "")))
            elif block_type == "image":
                mime_type = block.get("mime_type", "application/octet-stream")
                data = block.get("data")
                data_len = len(data) if isinstance(data, (str, bytes, bytearray)) else 0
                parts.append(f"[Image: {mime_type}, {data_len} data units]")
            elif block_type == "resource":
                data = block.get("data")
                uri = data.get("uri") if isinstance(data, dict) else None
                parts.append(f"[Resource: {uri or 'available'}]")
            else:
                parts.append("[Unknown MCP content block]")

        text = "\n".join(parts)
        if envelope["status"] == "error":
            logger.error("MCP tool '%s' on '%s' returned error: %s", name, self.name, text)
            raise RuntimeError(f"MCP tool error: {text}")
        return text

    async def close(self):
        """Clean up the connection and terminate subprocess tree."""
        async with self._conn_lock:
            await self._cleanup_unlocked()

    async def _cleanup(self):
        async with self._conn_lock:
            await self._cleanup_unlocked()

    async def _cleanup_unlocked(self):
        # Closing AsyncExitStack triggers mcp.client.stdio's __aexit__, which on Windows
        # closes stdin, waits, terminates the Windows Job Object tree, and closes handles.
        with suppress(Exception):
            await self._exit_stack.aclose()
        self._exit_stack = AsyncExitStack()
        self._session = None
        self._stdio = None
        self._write = None
        self._initialized = False
        self.server_instructions = ""
        job, self._child_job = self._child_job, None
        if job is not None:
            with suppress(Exception):
                job.close()

    def __del__(self):
        if hasattr(self, "_exit_stack") and self._exit_stack:
            with suppress(Exception):
                asyncio.get_running_loop()
