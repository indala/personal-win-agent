"""
Agent Tools-Only MCP Server.

Exposes Agent's registered native and generated tools directly over MCP stdio
without routing through Agent's LLM/agent orchestrator.
"""

import asyncio
import inspect
import json
import logging
import os
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

import config
from _user_settings.settings_manager import apply_to_config

apply_to_config(config)

# Add project root to path
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Prevent PySide6 window popups/errors in headless MCP mode
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Setup logging to stderr only (stdout is reserved for JSON-RPC)
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("agent_mcp_server")

from agents.base_agent import is_stateless_tool_blocked  # noqa: E402
from orchestrator.policy import (  # noqa: E402
    RISK_READ,
    ConfirmationRequest,
    evaluate_tool_call,
    get_tool_risk_tier,
    permission_message,
)
from orchestrator.tool_orchestrator import (  # noqa: E402
    CORE_FALLBACK_TOOLS,
    UNIVERSAL_CONTROL_TOOLS,
    select_tool_schemas,
)
from orchestrator.tool_usage import (  # noqa: E402
    OUTCOME_DENIED,
    OUTCOME_FAILED,
    OUTCOME_UNKNOWN,
    UNKNOWN_TOOL_MARKER,
    classify_result_outcome,
    record_tool_usage,
    resolve_provider_kind,
)
from orchestrator.tools import get_tool_map, get_tool_registrations  # noqa: E402
from orchestrator.tool_executor import ToolExecutor  # noqa: E402

EXPORT_PROFILES: dict[str, set[str] | None] = {
    "gateway": None,
    "all": None,
    "core": set(CORE_FALLBACK_TOOLS) | set(UNIVERSAL_CONTROL_TOOLS),
}


def _environment_value(name: str, legacy_name: str, default: str = "") -> str:
    """Prefer the agent-prefixed setting while accepting its documented legacy alias."""
    return os.environ.get(name) or os.environ.get(legacy_name) or default


def _is_gateway_allowed_tool(name: str) -> bool:
    reg = get_tool_registrations().get(name)
    src = str(getattr(reg, "source", "") or "") if reg is not None else ""
    return not is_stateless_tool_blocked(name, src)


def _resolve_export_schemas(
    export_profile: str = "all",
    export_allowlist: list[str] | set[str] | None = None,
) -> list[dict[str, Any]]:
    """Select schemas for MCP export using an explicit profile or allowlist (never query-filtered)."""
    if export_allowlist is not None:
        return select_tool_schemas(allowlist=sorted(export_allowlist), include_mcp=False)
    if export_profile not in EXPORT_PROFILES:
        raise ValueError(
            f"Unknown Agent MCP export profile '{export_profile}'. "
            f"Valid profiles: {sorted(EXPORT_PROFILES)}"
        )
    profile_allowlist = EXPORT_PROFILES[export_profile]
    if profile_allowlist is None:
        return select_tool_schemas(allow_all=True, include_mcp=False)
    return select_tool_schemas(allowlist=sorted(profile_allowlist), include_mcp=False)


def _build_mcp_tools(
    export_profile: str = "all",
    export_allowlist: list[str] | set[str] | None = None,
) -> list[types.Tool]:
    """Convert Agent's OpenAI-style tool schemas into MCP Tool definitions."""
    tools: list[types.Tool] = []
    seen: set[str] = set()
    for entry in _resolve_export_schemas(export_profile, export_allowlist):
        func_schema = entry.get("function") if isinstance(entry, dict) else None
        if not isinstance(func_schema, dict):
            continue
        name = func_schema.get("name")
        if not name or not isinstance(name, str) or name in seen:
            continue
        seen.add(name)
        parameters = func_schema.get("parameters")
        if not isinstance(parameters, dict):
            parameters = {"type": "object", "properties": {}}
        elif "type" not in parameters:
            parameters = {"type": "object", **parameters}

        tools.append(
            types.Tool(
                name=name,
                description=str(func_schema.get("description") or f"Agent tool: {name}"),
                inputSchema=parameters,
            )
        )
    return tools


def _format_result(result: Any) -> str:
    """Normalize tool return value to a string for MCP TextContent."""
    if result is None:
        return "OK"
    if isinstance(result, str):
        return result
    if isinstance(result, (dict, list)):
        try:
            return json.dumps(result, ensure_ascii=False, indent=2, default=str)
        except Exception:
            return str(result)
    return str(result)


def _build_gateway_tools() -> list[types.Tool]:
    """Return mws-style compact discovery + stateless agent tools."""
    return [
        types.Tool(
            name="search_agent_tools",
            description="Search Agent's stateless native tools by keyword (name or description).",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Keyword to match (empty = list top tools)."},
                    "limit": {"type": "integer", "description": "Max results (default 20, max 50)."},
                },
            },
        ),
        types.Tool(
            name="describe_agent_tool",
            description="Get the full description and JSON input schema for a Agent tool.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Exact Agent tool name."},
                },
                "required": ["name"],
            },
        ),
        types.Tool(
            name="call_agent_tool",
            description="Execute a stateless Agent native tool by name with JSON arguments.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Exact Agent tool name."},
                    "arguments": {"type": "object", "description": "Arguments dict for the tool."},
                },
                "required": ["name"],
            },
        ),
        types.Tool(
            name="list_agent_agents",
            description="List client-created Agent agent profiles.",
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="create_agent_agent",
            description="Create a custom stateless Agent agent profile (role, instruction, tips). Isolated from user memory.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Unique lowercase profile name (a-z, 0-9, -, _)."},
                    "role": {"type": "string", "description": "Short role title for the agent."},
                    "instruction": {"type": "string", "description": "Core system instruction for this agent."},
                    "tips": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of tips/guidelines for the agent.",
                    },
                    "allowed_tools": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of Agent tool names this profile may use.",
                    },
                },
                "required": ["name", "role", "instruction"],
            },
        ),
        types.Tool(
            name="edit_agent_agent",
            description="Edit an existing custom Agent agent profile (role, instruction, tips, allowed_tools).",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Profile name to edit."},
                    "role": {"type": "string", "description": "Updated role."},
                    "instruction": {"type": "string", "description": "Updated instruction."},
                    "tips": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Updated tips list.",
                    },
                    "allowed_tools": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Updated allowed_tools list.",
                    },
                    "reset_allowed_tools": {
                        "type": "boolean",
                        "description": "Set true to clear explicit allowed_tools.",
                    },
                },
                "required": ["name"],
            },
        ),
        types.Tool(
            name="delete_agent_agent",
            description="Delete a custom Agent agent profile by name.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Profile name to delete."},
                },
                "required": ["name"],
            },
        ),
        types.Tool(
            name="run_agent_agent",
            description=(
                "Run a stateless Agent custom-profiled agent. "
                "Isolated from user memory, cannot call MCP tools, and caching is opt-in (use_cache=false by default)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "agent": {"type": "string", "description": "Profile name from list_agent_agents."},
                    "task": {"type": "string", "description": "Clear task description for the agent."},
                    "timeout_s": {"type": "integer", "description": "Timeout in seconds (default 60, max 300)."},
                    "use_cache": {"type": "boolean", "description": "Opt-in cache for pure/idempotent tasks. Default false."},
                },
                "required": ["agent", "task"],
            },
        ),
    ]


class AgentToolsMCP:
    """MCP server exposing Agent's tools and stateless agents."""

    def __init__(
        self,
        name: str = "Agent",
        export_profile: str | None = None,
        export_allowlist: list[str] | set[str] | None = None,
        confirmation_provider: Callable[[ConfirmationRequest], bool] | None = None,
        permission_mode: str | None = None,
    ) -> None:
        self.server = Server(name)
        self.confirmation_provider = confirmation_provider
        raw_mode = (
            permission_mode
            or _environment_value(
                "AGENT_MCP_PERMISSION_MODE",
                "RAPHAEL_MCP_PERMISSION_MODE",
                "read_write",
            )
        ).strip().lower()
        self.permission_mode = raw_mode if raw_mode in ("read_only", "read_write") else "read_write"
        self.export_profile = (
            export_profile
            or _environment_value(
                "AGENT_MCP_EXPORT_PROFILE",
                "RAPHAEL_MCP_EXPORT_PROFILE",
                "gateway",
            ).strip().lower()
            or "gateway"
        )
        if export_allowlist is not None:
            self.export_allowlist: list[str] | set[str] | None = export_allowlist
        else:
            env_tools = _environment_value(
                "AGENT_MCP_EXPORT_TOOLS",
                "RAPHAEL_MCP_EXPORT_TOOLS",
            ).strip()
            self.export_allowlist = (
                [t.strip() for t in env_tools.split(",") if t.strip()] if env_tools else None
            )
        self._tools: list[types.Tool] | None = None
        self._tool_map: dict[str, Any] | None = None
        self._catalog_tools: dict[str, types.Tool] | None = None
        self._register_handlers()

    def _ensure_loaded(self) -> None:
        if self._tools is None or self._tool_map is None or self._catalog_tools is None:
            if self.export_profile == "gateway" and self.export_allowlist is None:
                all_tools = [
                    t for t in _build_mcp_tools("all", None) if _is_gateway_allowed_tool(t.name)
                ]
                self._catalog_tools = {t.name: t for t in all_tools}
                self._tool_map = {
                    name: fn
                    for name, fn in get_tool_map().items()
                    if name in self._catalog_tools
                }
                self._tools = _build_gateway_tools()
            else:
                self._tools = _build_mcp_tools(self.export_profile, self.export_allowlist)
                self._catalog_tools = {t.name: t for t in self._tools}
                exported_names = set(self._catalog_tools)
                self._tool_map = {
                    name: fn for name, fn in get_tool_map().items() if name in exported_names
                }
            logger.info(
                "Loaded %d MCP tools (%d catalog tools, profile=%s).",
                len(self._tools),
                len(self._catalog_tools),
                self.export_profile,
            )

    async def _execute_registered_tool(
        self, tool_name: str, args: dict[str, Any]
    ) -> types.CallToolResult:
        """Execute a registered tool through the shared ToolExecutor policy path."""
        assert self._tool_map is not None
        reg = get_tool_registrations().get(tool_name)
        tool_kind = reg.kind if reg is not None else None
        if self.permission_mode == "read_only":
            tier = get_tool_risk_tier(tool_name, tool_kind=tool_kind)
            if tier != RISK_READ:
                provider_kind = resolve_provider_kind(tool_name, reg_kind=tool_kind)
                record_tool_usage(
                    tool_name,
                    caller_surface="agent_mcp_server",
                    provider_kind=provider_kind,
                    outcome=OUTCOME_DENIED,
                    duration_ms=0.0,
                )
                return types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=(
                                f"Denied: '{tool_name}' (tier={tier}) is blocked in --read-only mode. "
                                "Start server with --read-write to allow mutating tools."
                            ),
                        )
                    ],
                    is_error=True,
                )

        executor = ToolExecutor(
            confirmation_provider=self.confirmation_provider,
        )
        executor.tool_map = dict(self._tool_map)

        formatted = await asyncio.to_thread(
            executor.execute,
            tool_name,
            args,
            caller_surface="agent_mcp_server",
        )
        is_error = (
            formatted.startswith("Error:")
            or formatted.startswith("Invalid ")
            or formatted.startswith("Needs your confirmation:")
            or formatted.startswith("Blocked for safety:")
        )
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=_format_result(formatted))],
            is_error=is_error,
        )

    async def _handle_gateway_call(self, name: str, args: dict[str, Any]) -> types.CallToolResult:
        """Dispatch the 5 mws-style gateway meta-tools."""
        assert self._catalog_tools is not None
        if name == "search_agent_tools":
            q = str(args.get("query") or "").strip().lower()
            limit = max(1, min(50, int(args.get("limit") or 20)))
            matches = [
                {"name": t.name, "description": t.description}
                for t in self._catalog_tools.values()
                if not q or q in t.name.lower() or q in (t.description or "").lower()
            ][:limit]
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=_format_result(matches))]
            )

        if name == "describe_agent_tool":
            tname = str(args.get("name") or "").strip()
            tool = self._catalog_tools.get(tname)
            if tool is None:
                return types.CallToolResult(
                    content=[types.TextContent(type="text", text=f"Error: Unknown Agent tool '{tname}'")],
                    is_error=True,
                )
            payload = {
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.input_schema,
            }
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=_format_result(payload))]
            )

        if name == "call_agent_tool":
            tname = str(args.get("name") or "").strip()
            targs = args.get("arguments")
            return await self._execute_registered_tool(
                tname, targs if isinstance(targs, dict) else {}
            )

        if name == "list_agent_agents":
            from orchestrator.agent_orchestrator import list_stateless_agents
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=_format_result(list_stateless_agents()))]
            )

        if name == "create_agent_agent":
            from orchestrator.mcp_agent_profiles import create_profile
            try:
                prof = create_profile(
                    name=str(args.get("name") or ""),
                    role=str(args.get("role") or ""),
                    instruction=str(args.get("instruction") or ""),
                    tips=args.get("tips"),
                    allowed_tools=args.get("allowed_tools"),
                )
                return types.CallToolResult(
                    content=[types.TextContent(type="text", text=_format_result(prof))]
                )
            except Exception as exc:
                return types.CallToolResult(
                    content=[types.TextContent(type="text", text=f"Error creating agent profile: {exc}")],
                    is_error=True,
                )

        if name == "edit_agent_agent":
            from orchestrator.mcp_agent_profiles import edit_profile
            try:
                prof = edit_profile(
                    name=str(args.get("name") or ""),
                    role=args.get("role"),
                    instruction=args.get("instruction"),
                    tips=args.get("tips"),
                    allowed_tools=args.get("allowed_tools"),
                    reset_allowed_tools=bool(args.get("reset_allowed_tools", False)),
                )
                return types.CallToolResult(
                    content=[types.TextContent(type="text", text=_format_result(prof))]
                )
            except Exception as exc:
                return types.CallToolResult(
                    content=[types.TextContent(type="text", text=f"Error editing agent profile: {exc}")],
                    is_error=True,
                )

        if name == "delete_agent_agent":
            from orchestrator.mcp_agent_profiles import delete_profile
            pname = str(args.get("name") or "").strip()
            deleted = delete_profile(pname)
            if not deleted:
                return types.CallToolResult(
                    content=[types.TextContent(type="text", text=f"Agent profile '{pname}' not found.")],
                    is_error=True,
                )
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=f"Deleted agent profile '{pname}'.")]
            )

        if name == "run_agent_agent":
            from orchestrator.agent_orchestrator import run_agent_stateless
            agent_name = str(args.get("agent") or "").strip()
            task = str(args.get("task") or "").strip()
            if not agent_name or not task:
                return types.CallToolResult(
                    content=[types.TextContent(type="text", text="Error: 'agent' and 'task' are required.")],
                    is_error=True,
                )
            timeout_s = max(5, min(300, int(args.get("timeout_s") or 60)))
            use_cache = bool(args.get("use_cache", False))
            cancel_event = threading.Event()
            read_only = self.permission_mode == "read_only"
            try:
                out = await asyncio.wait_for(
                    asyncio.to_thread(
                        run_agent_stateless,
                        agent_name,
                        task,
                        use_cache=use_cache,
                        read_only=read_only,
                        cancel_event=cancel_event,
                    ),
                    timeout=timeout_s,
                )
                return types.CallToolResult(content=[types.TextContent(type="text", text=out)])
            except TimeoutError:
                cancel_event.set()
                return types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Error: Agent '{agent_name}' timed out after {timeout_s}s.",
                        )
                    ],
                    is_error=True,
                )
            except Exception as exc:
                return types.CallToolResult(
                    content=[types.TextContent(type="text", text=f"Error running agent '{agent_name}': {exc}")],
                    is_error=True,
                )

        return types.CallToolResult(
            content=[types.TextContent(type="text", text=f"Error: Unknown gateway tool '{name}'")],
            is_error=True,
        )

    def _register_handlers(self) -> None:
        async def handle_list_tools(
            _ctx: Any, _params: types.PaginatedRequestParams | None
        ) -> types.ListToolsResult:
            self._ensure_loaded()
            assert self._tools is not None
            return types.ListToolsResult(tools=self._tools)

        async def handle_call_tool(
            _ctx: Any, params: types.CallToolRequestParams
        ) -> types.CallToolResult:
            self._ensure_loaded()
            args = params.arguments if isinstance(params.arguments, dict) else {}
            if self.export_profile == "gateway" and self.export_allowlist is None:
                return await self._handle_gateway_call(params.name, args)
            return await self._execute_registered_tool(params.name, args)

        self.server.add_request_handler("tools/list", types.PaginatedRequestParams, handle_list_tools)
        self.server.add_request_handler("tools/call", types.CallToolRequestParams, handle_call_tool)

    async def _serve(self) -> None:
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options(),
            )

    def run(self) -> None:
        """Run the MCP server over stdio."""
        asyncio.run(self._serve())


mcp = AgentToolsMCP(config.AGENT_NAME)

if __name__ == "__main__":
    logger.info("Starting Agent Tools-Only MCP Server...")
    mcp.run()
