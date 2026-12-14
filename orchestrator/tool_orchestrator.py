"""
ToolOrchestrator — Intelligent tool routing, domain categorization, schema filtering,
and health tracking for Raphael.

Prevents prompt bloat and LLM confusion by injecting only relevant tool schemas
for a given user query while maintaining a fallback core set.
"""

import enum
import logging
import re
import time
from collections.abc import Sequence
from typing import Any

from orchestrator.tools import (
    PARALLEL_SAFE_TOOLS,
    get_tool_schemas,
)

logger = logging.getLogger(__name__)


class ToolDomain(str, enum.Enum):
    AUDIO = "audio"
    MUSIC = "music"
    FILES = "files"
    DESKTOP = "desktop"
    SYSTEM = "system"
    POWER = "power"
    WEB = "web"
    MEMORY = "memory"
    AGENTS = "agents"
    MCP = "mcp"
    GENERAL = "general"


# Tool mapping per domain
DOMAIN_TOOL_MAP: dict[ToolDomain, tuple[str, ...]] = {
    ToolDomain.AUDIO: (
        "set_system_volume",
        "get_system_volume",
        "check_tool_health",
        "play_audio_file",
        "stop_audio",
    ),
    ToolDomain.MUSIC: (
        "play_song",
        "stream_song",
        "add_to_library",
        "save_song",
        "pause_music",
        "resume_music",
        "stop_music",
        "list_local_songs",
        "list_playlists",
        "play_playlist",
        "create_playlist",
        "get_current_song",
        "set_music_volume",
        "get_music_volume",
        "next_song",
        "previous_song",
        "seek_music",
        "set_shuffle",
        "set_repeat_mode",
        "add_to_playlist",
        "add_to_queue",
        "remove_from_library",
        "save_playlist",
        "scan_local_library",
        "show_queue",
        "show_recently_played",
        "clear_queue",
        "delete_playlist",
        "get_playback_status",
        "get_playback_progress",
        "stream_playlist",
        "like_current_song",
        "unlike_current_song",
        "list_liked_songs",
        "play_liked_songs",
    ),
    ToolDomain.FILES: (
        "view_file",
        "read_file",
        "replace_file_content",
        "write_file",
        "edit_file",
        "list_directory",
        "tree_directory",
        "count_lines_of_code",
        "grep_search",
        "find_files",
        "search_codebase",
        "index_codebase",
        "get_code_outline",
        "read_file_range",
        "query_json",
        "scan_secrets",
        "git_status",
        "git_diff",
        "run_tests",
        "run_linter",
        "process_file",
        "analyze_image",
        "read_clipboard",
        "copy_to_clipboard",
        "copy_image_to_clipboard",
        "get_clipboard_files",
        "save_output",
        "generate_chart",
        "render_playground_chart",
        "render_playground_diagram",
        "render_playground_html",
        "clear_playground",
        "create_shortcut",
        "recycle_bin_get",
        "recycle_bin_empty",
    ),
    ToolDomain.DESKTOP: (
        "desktop_snapshot_v2",
        "get_active_window_info",
        "desktop_taskbar",
        "desktop_tray",
        "desktop_processes",
        "desktop_system_info",
        "desktop_network",
        "desktop_environment",
        "get_raphael_ui_state",
        "show_raphael_window",
        "hide_raphael_window",
        "capture_screen",
        "launch_app",
        "run_command",
        "ui_click",
        "ui_type_text",
        "ui_press_key",
        "ui_hotkey",
        "ui_focus_window",
        "ui_enum_windows",
        "ui_close_window",
        "ui_minimize_window",
        "ui_maximize_window",
        "ui_get_window_rect",
        "ui_move_window",
        "ui_resize_window",
        "ui_set_always_on_top",
        "ui_set_window_opacity",
        "ui_hide_window",
        "ui_show_window",
        "ui_double_click",
        "ui_drag",
        "ui_get_explorer_selection",
        "ui_get_monitors",
        "ui_get_mouse_position",
        "ui_get_screen_size",
        "ui_get_system_state",
        "ui_scroll",
        "ui_scroll_at",
        "ui_smooth_move",
        "monitor_get_dpi",
        "get_brightness",
        "set_brightness",
    ),
    ToolDomain.SYSTEM: (
        "service_list",
        "service_start",
        "service_stop",
        "env_get",
        "env_set",
        "process_kill",
        "process_wait",
        "get_session_cost",
    ),
    ToolDomain.POWER: (
        "power_sleep",
        "power_hibernate",
        "power_lock",
        "power_shutdown",
        "power_reboot",
        "show_toast",
    ),
    ToolDomain.WEB: (
        "web_search",
        "web_fetch",
        "web_fetch_multi",
        "open_url",
        "get_weather",
        "browser_control",
        "search_online",
    ),
    ToolDomain.MEMORY: (
        "recall_memory",
        "save_memory",
        "list_memories",
        "delete_memory_entry",
        "flush_memory",
        "learn_from_feedback",
        "create_goal",
        "list_goals",
        "update_goal",
        "archive_goal",
        "read_knowledge_file",
        "list_knowledge_files",
    ),
    ToolDomain.AGENTS: (
        "spawn_agent",
        "list_agents",
        "delegate_to_agent",
        "delegate_parallel",
        "get_agent_performance",
        "run_in_background",
        "delegate_background",
        "check_task",
        "cancel_task",
        "get_task_result",
        "get_task_status",
        "list_background_tasks",
        "list_tasks",
        "get_immediate_response",
        "execute_workflow",
        "generate_workflow",
        "list_workflows",
    ),
}

# Domain keyword patterns for fast intent matching
DOMAIN_PATTERNS: dict[ToolDomain, re.Pattern] = {
    ToolDomain.AUDIO: re.compile(
        r"\b(volume|sound|speaker|audio|mute|unmute|louder|quieter|db)\b", re.IGNORECASE
    ),
    ToolDomain.MUSIC: re.compile(
        r"\b(music|song|playlist|play|stream|track|album|artist|lofi|youtube|library|download|save song|listen)\b",
        re.IGNORECASE,
    ),
    ToolDomain.FILES: re.compile(
        r"\b(file|folder|dir|directory|read|write|edit|create file|delete file|path|txt|json|code|csv|clipboard)\b",
        re.IGNORECASE,
    ),
    ToolDomain.DESKTOP: re.compile(
        r"\b(window|click|type|keypress|screenshot|taskbar|tray|process|app|open app|close window|monitor|screen)\b",
        re.IGNORECASE,
    ),
    ToolDomain.SYSTEM: re.compile(
        r"\b(service|services|environment variable|env var|env|process|pid)\b",
        re.IGNORECASE,
    ),
    ToolDomain.POWER: re.compile(
        r"\b(power|shutdown|shut down|restart|reboot|sleep|hibernate|lock screen|lock workstation|toast|notification)\b",
        re.IGNORECASE,
    ),
    ToolDomain.WEB: re.compile(
        r"\b(search|find online|browse|website|url|http|weather|forecast|google|fetch|web)\b",
        re.IGNORECASE,
    ),
    ToolDomain.MEMORY: re.compile(
        r"\b(remember|memory|recall|forget|goal|target|knowledge|note)\b",
        re.IGNORECASE,
    ),
    ToolDomain.AGENTS: re.compile(
        r"\b(agent|subagent|delegate|spawn|background task|performance|worker)\b",
        re.IGNORECASE,
    ),
    ToolDomain.MCP: re.compile(
        r"\b(mcp|external tool|plugin|connector|server tool)\b",
        re.IGNORECASE,
    ),
}

# Curated core tools for general queries when domain is broad/ambiguous
CORE_FALLBACK_TOOLS: tuple[str, ...] = (
    "web_search",
    "web_fetch",
    "read_file",
    "edit_file",
    "write_file",
    "recall_memory",
    "save_memory",
    "list_memories",
    "set_system_volume",
    "get_system_volume",
    "play_song",
    "desktop_snapshot_v2",
    "spawn_agent",
    "run_command",
    "launch_app",
    "open_url",
    "get_weather",
    "speak",
    "tts_list_voices",
    "tts_set_voice",
    "save_output",
    "list_tasks",
    "check_task",
    "render_playground_chart",
    "render_playground_diagram",
    "render_playground_html",
    "get_raphael_ui_state",
)


UNIVERSAL_CONTROL_TOOLS: tuple[str, ...] = (
    "set_system_volume",
    "get_system_volume",
    "get_raphael_ui_state",
    "speak",
    "save_output",
)


_TOKEN_RE = re.compile(r"[a-z0-9]{3,}")


def classify_query_domains(query: str) -> set[ToolDomain]:
    """Classify user query into matching tool domains using keyword patterns."""
    if not query or not query.strip():
        return {ToolDomain.GENERAL}

    matched: set[ToolDomain] = set()
    for domain, pattern in DOMAIN_PATTERNS.items():
        if pattern.search(query):
            matched.add(domain)

    return matched if matched else {ToolDomain.GENERAL}


def _is_mcp_tool_relevant(
    schema: dict[str, Any],
    query: str,
    domains: set[ToolDomain],
) -> bool:
    """Classify whether an ``mcp_*`` schema is relevant to the current query."""
    if ToolDomain.MCP in domains:
        return True
    if not query or not query.strip():
        return False

    func = schema.get("function", {})
    name = str(func.get("name", ""))
    desc = str(func.get("description", ""))

    query_tokens = set(_TOKEN_RE.findall(query.lower()))
    if not query_tokens:
        return False

    # Strip leading 'mcp_' server prefix noise and compare name/description tokens
    trimmed_name = name[4:] if name.startswith("mcp_") else name
    tool_tokens = set(_TOKEN_RE.findall(f"{trimmed_name.replace('_', ' ')} {desc}".lower()))
    tool_tokens.discard("mcp")
    return bool(query_tokens & tool_tokens)


def select_tool_schemas(
    *,
    query: str = "",
    allowlist: Sequence[str] | None = None,
    allow_all: bool = False,
    include_mcp: bool | None = None,
    mcp_allowlist: Sequence[str] | None = None,
    extra_schemas: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Unified schema selection for orchestrator, internal agents, and MCP export.

    - ``allow_all=True`` is an explicit opt-in for broad access (all registered schemas).
    - ``allowlist`` restricts selection to an explicit list of tool names (an empty
      ``allowlist=[]`` yields ``[]``, never all tools).
    - ``mcp_allowlist`` acts as a restriction (filter) on ``mcp_*`` schemas across
      every mode: when supplied, only ``mcp_*`` names in ``mcp_allowlist`` can be
      selected.
    - Otherwise, selects schemas by query/domain classification without
      unconditional ``mcp_*`` injection.
    """
    all_schemas = get_tool_schemas()
    mcp_allow_set = set(mcp_allowlist) if mcp_allowlist is not None else None

    if allow_all:
        selected = list(all_schemas)
    elif allowlist is not None:
        allow_set = set(allowlist)
        selected = [s for s in all_schemas if s["function"]["name"] in allow_set]
        if include_mcp is True:
            existing = {s["function"]["name"] for s in selected}
            for s in all_schemas:
                name = s["function"]["name"]
                if name.startswith("mcp_") and name not in existing:
                    selected.append(s)
    else:
        domains = classify_query_domains(query)
        tool_names: set[str] = set()

        if ToolDomain.GENERAL in domains or len(domains) > 4:
            tool_names.update(CORE_FALLBACK_TOOLS)
        else:
            for d in domains:
                tool_names.update(DOMAIN_TOOL_MAP.get(d, ()))

        tool_names.update(UNIVERSAL_CONTROL_TOOLS)

        if include_mcp is True:
            tool_names.update(
                s["function"]["name"]
                for s in all_schemas
                if s["function"]["name"].startswith("mcp_")
            )
        elif include_mcp is None:
            tool_names.update(
                s["function"]["name"]
                for s in all_schemas
                if s["function"]["name"].startswith("mcp_")
                and _is_mcp_tool_relevant(s, query, domains)
            )

        selected = [s for s in all_schemas if s["function"]["name"] in tool_names]

        logger.debug(
            "ToolOrchestrator: domains=%s -> %d tool schema(s) selected (out of %d)",
            [d.value for d in domains],
            len(selected),
            len(all_schemas),
        )

    if extra_schemas:
        existing_names = {s["function"]["name"] for s in selected}
        for extra in extra_schemas:
            extra_name = extra.get("function", {}).get("name")
            if extra_name and extra_name not in existing_names:
                selected.append(extra)
                existing_names.add(extra_name)

    if include_mcp is False:
        selected = [
            s for s in selected if not str(s.get("function", {}).get("name", "")).startswith("mcp_")
        ]
    elif mcp_allow_set is not None:
        selected = [
            s
            for s in selected
            if not str(s.get("function", {}).get("name", "")).startswith("mcp_")
            or s["function"]["name"] in mcp_allow_set
        ]

    # Prevent mws <-> Raphael circular calls and native tool shadow duplicates
    native_names = {
        str(s.get("function", {}).get("name", ""))
        for s in selected
        if not str(s.get("function", {}).get("name", "")).startswith("mcp_")
    }
    _mws_raphael_markers = (
        "mcp_mws_raphael_",
        "mcp_mws_search_raphael_tools",
        "mcp_mws_describe_raphael_tool",
        "mcp_mws_call_raphael_tool",
        "mcp_mws_list_raphael_agents",
        "mcp_mws_run_raphael_agent",
    )
    filtered: list[dict[str, Any]] = []
    for s in selected:
        sname = str(s.get("function", {}).get("name", ""))
        if sname.startswith(_mws_raphael_markers):
            continue
        if sname.startswith("mcp_mws_") and sname[len("mcp_mws_"):] in native_names:
            continue
        filtered.append(s)

    return filtered


class ToolOrchestrator:
    """Manages tool routing, intent classification, schema filtering, and execution health."""

    def __init__(self):
        self._metrics: dict[str, dict[str, Any]] = {}

    def classify_query(self, query: str) -> set[ToolDomain]:
        """Classify user query into matching tool domains using keyword patterns."""
        return classify_query_domains(query)

    def select_schemas(
        self,
        *,
        query: str = "",
        allowlist: Sequence[str] | None = None,
        allow_all: bool = False,
        include_mcp: bool | None = None,
        mcp_allowlist: Sequence[str] | None = None,
        extra_schemas: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        """Delegate to the unified ``select_tool_schemas`` selector."""
        return select_tool_schemas(
            query=query,
            allowlist=allowlist,
            allow_all=allow_all,
            include_mcp=include_mcp,
            mcp_allowlist=mcp_allowlist,
            extra_schemas=extra_schemas,
        )

    def get_filtered_schemas(
        self, query: str, extra_schemas: list[dict[str, Any]] | None = None
    ) -> list[dict[str, Any]]:
        """Return tool schemas filtered to matching query domains."""
        return select_tool_schemas(query=query, extra_schemas=extra_schemas)

    def is_parallel_safe(self, tool_name: str) -> bool:
        """Check if a tool is read-only and safe for parallel execution."""
        return tool_name in PARALLEL_SAFE_TOOLS

    def track_tool_execution(
        self, tool_name: str, success: bool, duration_ms: float, error: str = ""
    ) -> None:
        """Track runtime health metrics for tool execution."""
        if tool_name not in self._metrics:
            self._metrics[tool_name] = {
                "calls": 0,
                "successes": 0,
                "failures": 0,
                "total_duration_ms": 0.0,
                "last_error": "",
                "last_called_at": 0.0,
            }

        m = self._metrics[tool_name]
        m["calls"] += 1
        if success:
            m["successes"] += 1
        else:
            m["failures"] += 1
            m["last_error"] = error

        m["total_duration_ms"] += duration_ms
        m["last_called_at"] = time.time()

    def get_tool_health_report(self) -> dict[str, dict[str, Any]]:
        """Return snapshot of tool execution metrics."""
        report = {}
        for name, m in self._metrics.items():
            calls = m["calls"]
            report[name] = {
                "calls": calls,
                "success_rate": (m["successes"] / calls) * 100 if calls > 0 else 0.0,
                "avg_latency_ms": (m["total_duration_ms"] / calls) if calls > 0 else 0.0,
                "last_error": m["last_error"],
            }
        return report
