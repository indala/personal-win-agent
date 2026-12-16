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
from contextlib import AsyncExitStack, suppress
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult, TextContent

logger = logging.getLogger(__name__)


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
            transport = await self._exit_stack.enter_async_context(stdio_client(self._params))
            self._stdio, self._write = transport
            self._session = await self._exit_stack.enter_async_context(
                ClientSession(self._stdio, self._write)
            )
            await self._session.initialize()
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

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> str:
        """Call a tool on the server.

        On transport failure after dispatch, reconnects the client for future
        calls but does NOT replay the tool call (outcome unknown).
        """
        if not await self.ensure_connected():
            raise ConnectionError(f"MCP server '{self.name}' not initialized")

        assert self._session is not None
        try:
            result: CallToolResult = await self._session.call_tool(name, arguments)
            parts = [
                content.text if isinstance(content, TextContent) else str(content)
                for content in result.content
            ]
            text = "\n".join(parts)
            if result.isError:
                logger.error("MCP tool '%s' on '%s' returned error: %s", name, self.name, text)
                raise RuntimeError(f"MCP tool error: {text}")
            return text
        except RuntimeError:
            raise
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

    def __del__(self):
        if hasattr(self, "_exit_stack") and self._exit_stack:
            with suppress(Exception):
                asyncio.get_running_loop()
