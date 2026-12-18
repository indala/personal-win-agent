"""
MCP Tool Bridge — adapts MCP server tools to Raphael's tool format.

Each MCP server exposes tools via JSON-RPC. This bridge converts them
to Raphael's OpenAI function-calling schema format, with ``mcp_<server>_``
prefixes to avoid naming conflicts.

Tool function naming convention::

    mcp_<server_name>_<tool_name>

This makes them indistinguishable from native tools at the registry level.
"""

from __future__ import annotations

import asyncio
import atexit
import contextlib
import json
import logging
import os
import threading
import time
import weakref
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .client import MCPServerConnection
from .connectors import MCPConnectorRegistry

_bg_loop: asyncio.AbstractEventLoop | None = None
_bg_thread: threading.Thread | None = None
_bg_lock = threading.Lock()


def _get_background_loop() -> asyncio.AbstractEventLoop:
    global _bg_loop, _bg_thread
    with _bg_lock:
        if _bg_loop is None:
            _bg_loop = asyncio.new_event_loop()

            def run_loop(loop):
                asyncio.set_event_loop(loop)
                loop.run_forever()

            _bg_thread = threading.Thread(target=run_loop, args=(_bg_loop,), daemon=True)
            _bg_thread.start()
        return _bg_loop


def run_async(coro) -> Any:
    """Run a coroutine synchronously on the persistent background event loop."""
    loop = _get_background_loop()
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result()


logger = logging.getLogger(__name__)


_MWS_SCHEMA_CACHE_MEMORY: list[dict] | None = None
_MWS_SCHEMA_CACHE_MEMORY_PATH: Path | None = None


def _mws_schema_cache_path() -> Path:
    try:
        import config
        return Path(config.DATA_DIR) / "cache" / "mws_tool_schemas.json"
    except Exception:
        return Path.cwd() / "data" / "cache" / "mws_tool_schemas.json"


def save_mws_tool_schema_cache(schemas: list[dict], path: Path | None = None) -> Path:
    global _MWS_SCHEMA_CACHE_MEMORY, _MWS_SCHEMA_CACHE_MEMORY_PATH
    cache_path = Path(path) if path is not None else _mws_schema_cache_path()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"saved_at": time.time(), "schemas": schemas}
    tmp_path = cache_path.with_suffix(cache_path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, cache_path)
    _MWS_SCHEMA_CACHE_MEMORY = list(schemas)
    _MWS_SCHEMA_CACHE_MEMORY_PATH = cache_path.resolve()
    return cache_path


def load_mws_tool_schema_cache(
    path: Path | None = None,
    max_age_seconds: float = 24 * 60 * 60,
) -> list[dict]:
    global _MWS_SCHEMA_CACHE_MEMORY, _MWS_SCHEMA_CACHE_MEMORY_PATH
    cache_path = Path(path) if path is not None else _mws_schema_cache_path()
    if (
        _MWS_SCHEMA_CACHE_MEMORY is not None
        and _MWS_SCHEMA_CACHE_MEMORY_PATH == cache_path.resolve()
    ):
        return list(_MWS_SCHEMA_CACHE_MEMORY)
    try:
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
        saved_at = float(payload.get("saved_at", 0))
        schemas = payload.get("schemas")
        if not isinstance(schemas, list) or time.time() - saved_at > max_age_seconds:
            return []
        _MWS_SCHEMA_CACHE_MEMORY = list(schemas)
        _MWS_SCHEMA_CACHE_MEMORY_PATH = cache_path.resolve()
        return list(schemas)
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return []


def invalidate_mws_tool_schema_cache(path: Path | None = None) -> None:
    global _MWS_SCHEMA_CACHE_MEMORY, _MWS_SCHEMA_CACHE_MEMORY_PATH
    _MWS_SCHEMA_CACHE_MEMORY = None
    _MWS_SCHEMA_CACHE_MEMORY_PATH = None
    cache_path = Path(path) if path is not None else _mws_schema_cache_path()
    try:
        cache_path.unlink()
    except FileNotFoundError:
        pass


# ── Schema prefix ──────────────────────────────────────────────────────
PREFIX_SEPARATOR = "_"


def _prefix(server_name: str, tool_name: str) -> str:
    """Build the prefixed tool name, e.g. ``mcp_filesystem_read_file``."""
    return f"mcp_{server_name}{PREFIX_SEPARATOR}{tool_name}"


class MCPToolAdapter:
    """
    Adapts a single MCP server's tools for Raphael's tool registry.

    An adapter instance represents one MCP server. It provides:

    - ``get_schemas()`` — OpenAI JSON schema for each tool
    - ``execute(prefixed_name, args)`` — dispatches to the right tool
    """

    def __init__(
        self,
        server_name: str,
        connection: MCPServerConnection,
        *,
        retry_cooldown_s: float = 5.0,
    ):
        self.server_name = server_name
        self._connection = connection
        self._tools: list[dict] = []
        self._initialized = False
        self._lock = threading.Lock()
        self._retry_cooldown_s = retry_cooldown_s
        self._consecutive_failures = 0
        self._last_failure_ts = 0.0

    @property
    def name(self) -> str:
        return self.server_name

    # ── Schema Building ──────────────────────────────────────────────

    def get_schemas(self) -> list[dict]:
        """
        Return OpenAI function-calling schemas for all tools from this server.

        Called from the tool registry layer. Results are cached after first
        successful list_tools() call.
        """
        if not self._initialized:
            self._refresh_tools()
        if not self._tools:
            return []

        schemas = []
        for tool in self._tools:
            prefixed_name = _prefix(self.server_name, tool["name"])
            schemas.append({
                "type": "function",
                "function": {
                    "name": prefixed_name,
                    "description": tool.get("description", ""),
                    "parameters": self._adapt_schema(
                        tool.get("inputSchema", {"type": "object", "properties": {}})
                    ),
                },
            })
        return schemas

    def get_tool_map(self) -> dict[str, Callable]:
        """Return ``{prefixed_name: callable}`` for each tool."""
        if not self._initialized:
            self._refresh_tools()

        tool_map = {}
        for tool in self._tools:
            prefixed_name = _prefix(self.server_name, tool["name"])
            target_name = tool["name"]
            tool_map[prefixed_name] = self._make_executor(target_name)
        return tool_map

    def get_structured_tool_map(self) -> dict[str, Callable]:
        """Return optional structured executors while get_tool_map stays string-based."""
        if not self._initialized:
            self._refresh_tools()

        tool_map = {}
        for tool in self._tools:
            prefixed_name = _prefix(self.server_name, tool["name"])
            target_name = tool["name"]
            tool_map[prefixed_name] = self._make_structured_executor(target_name)
        return tool_map

    def health(self) -> bool:
        """Check if the underlying server connection is healthy."""
        try:
            return run_async(self._connection.health())  # type: ignore[no-any-return]
        except Exception:
            return False

    # ── Internal ─────────────────────────────────────────────────────

    def _refresh_tools(self):
        """Fetch tool list from the MCP server, allowing retry after cooldown on failure."""
        with self._lock:
            if self._initialized:
                return
            if self._consecutive_failures > 0 and self._retry_cooldown_s > 0:
                backoff = min(
                    30.0,
                    self._retry_cooldown_s * (2 ** min(self._consecutive_failures - 1, 3)),
                )
                if (time.monotonic() - self._last_failure_ts) < backoff:
                    return
            try:
                if not getattr(self._connection, "_initialized", True):
                    ok = run_async(self._connection.initialize())
                    if not ok:
                        logger.warning(
                            "MCP server '%s' not available; will retry", self.server_name
                        )
                        self._tools = []
                        self._consecutive_failures += 1
                        self._last_failure_ts = time.monotonic()
                        return

                tools_raw = run_async(self._connection.list_tools())
                self._tools = tools_raw
                self._initialized = True
                self._consecutive_failures = 0
                self._last_failure_ts = 0.0
                if self.server_name == "mws":
                    save_mws_tool_schema_cache(self.get_schemas())
                logger.info(
                    "MCP server '%s': %d tools loaded", self.server_name, len(self._tools)
                )
            except Exception as e:
                logger.warning(
                    "Failed to load tools from '%s' (will retry): %s", self.server_name, e
                )
                self._tools = []
                self._consecutive_failures += 1
                self._last_failure_ts = time.monotonic()

    def refresh_tools(self) -> list[dict]:
        """Invalidate cached tools and re-discover tools from the MCP server."""
        with self._lock:
            self._initialized = False
            self._tools = []
        return self.get_schemas()

    def _make_executor(self, tool_name: str) -> Callable:
        """Create a sync callable that invokes the MCP tool via asyncio."""

        def execute(**kwargs) -> str:
            try:
                return run_async(self._connection.call_tool(tool_name, kwargs))  # type: ignore[no-any-return]
            except Exception as e:
                logger.error("MCP tool %s/%s failed: %s", self.server_name, tool_name, e)
                return f"Error: {e}"

        execute.__name__ = _prefix(self.server_name, tool_name)
        execute.__qualname__ = execute.__name__
        return execute

    def _make_structured_executor(self, tool_name: str) -> Callable:
        """Create a sync callable that returns a normalized MCP envelope."""

        def execute(**kwargs) -> dict[str, Any]:
            try:
                return run_async(
                    self._connection.call_tool_structured(tool_name, kwargs)
                )
            except Exception as e:
                logger.error("MCP tool %s/%s failed: %s", self.server_name, tool_name, e)
                return {
                    "status": "error",
                    "content": [{"type": "text", "text": f"Error: {e}"}],
                    "metadata": {"server": self.server_name, "tool": tool_name},
                }

        execute.__name__ = _prefix(self.server_name, tool_name)
        execute.__qualname__ = execute.__name__
        return execute

    @staticmethod
    def _adapt_schema(input_schema: dict) -> dict:
        """Ensure the schema has the required OpenAI function-calling format."""
        if not input_schema:
            return {"type": "object", "properties": {}}
        if "type" not in input_schema:
            input_schema["type"] = "object"
        if "properties" not in input_schema:
            input_schema["properties"] = {}
        return input_schema


# ── Top-Level Manager ──────────────────────────────────────────────────

_ACTIVE_MANAGERS: weakref.WeakSet[MCPManager] = weakref.WeakSet()


def _shutdown_all_mcp_managers() -> None:
    """Best-effort cleanup of live MCP connections on interpreter exit."""
    for manager in list(_ACTIVE_MANAGERS):
        with contextlib.suppress(Exception):
            manager.close()


atexit.register(_shutdown_all_mcp_managers)


def get_mcp_server_instructions() -> str:
    """Return handshake instructions from active, initialized MWS connections."""
    for manager in list(_ACTIVE_MANAGERS):
        for adapter in getattr(manager, "_adapters", []):
            if getattr(adapter, "server_name", "") != "mws":
                continue
            connection = getattr(adapter, "_connection", None)
            if connection is None:
                continue
            if not getattr(connection, "_initialized", False):
                continue
            instructions = str(getattr(connection, "server_instructions", "") or "").strip()
            if instructions:
                return instructions
    return ""


class MCPManager:
    """
    Manages all configured MCP servers and their tool adapters.

    Reads consolidated server configs via ``MCPConnectorRegistry`` and creates a
    connection + adapter for each enabled server.
    """

    def __init__(self, registry: MCPConnectorRegistry | None = None):
        self._registry = registry
        self._adapters: list[MCPToolAdapter] = []
        self._initialized = False

    def initialize(self):
        """Read consolidated config and create adapters for all enabled servers."""
        if self._initialized:
            return

        registry = self._registry or MCPConnectorRegistry()
        servers = registry.get_active_servers()

        if not servers:
            logger.debug("No MCP servers configured")
            self._initialized = True
            return

        for server_cfg in servers:
            if server_cfg.name != "mws":
                logger.warning(
                    "Ignoring non-MWS MCP server '%s'; foreign servers must be configured inside MWS",
                    server_cfg.name,
                )
                continue
            if not server_cfg.command:
                logger.warning("MCP server '%s' has no command, skipping", server_cfg.name)
                continue

            connection = MCPServerConnection(
                name=server_cfg.name,
                command=server_cfg.command,
                args=server_cfg.args,
                env=server_cfg.env or None,
                cwd=server_cfg.cwd,
            )
            adapter = MCPToolAdapter(server_cfg.name, connection)
            self._adapters.append(adapter)

        _ACTIVE_MANAGERS.add(self)
        self._initialized = True
        logger.info("MCP: %d server(s) configured", len(self._adapters))

    def all_initialized(self) -> bool:
        """Return True when every configured adapter has completed initialization."""
        return all(adapter._initialized for adapter in self._adapters)

    def get_all_schemas(self) -> list[dict]:
        """Aggregate schemas from all configured MCP servers."""
        self.initialize()
        all_schemas = []
        for adapter in self._adapters:
            all_schemas.extend(adapter.get_schemas())
        return all_schemas

    def get_tool_map(self) -> dict[str, Callable]:
        """Aggregate tool maps from all configured MCP servers."""
        self.initialize()
        tool_map: dict[str, Callable] = {}
        for adapter in self._adapters:
            tool_map.update(adapter.get_tool_map())
        return tool_map

    def close(self):
        """Close all MCP server connections."""
        for adapter in self._adapters:
            with contextlib.suppress(Exception):
                run_async(adapter._connection.close())
        self._adapters.clear()
        self._initialized = False

    def __enter__(self):
        self.initialize()
        return self

    def __exit__(self, *args):
        self.close()
