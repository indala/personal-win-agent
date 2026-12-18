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


class ToolDomain(enum.StrEnum):
    AUDIO = "audio"
    DESKTOP = "desktop"
    SYSTEM = "system"
    POWER = "power"
    WEB = "web"
    PERSONAL = "personal"
    MEDIA = "media"
    MWS = "mws"
    GENERAL = "general"


DOMAIN_TOOL_MAP: dict[ToolDomain, tuple[str, ...]] = {
    ToolDomain.AUDIO: (
        "set_system_volume",
        "get_system_volume",
        "play_audio_file",
        "stop_audio",
        "tts_list_voices",
        "tts_set_voice",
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
        "read_clipboard",
        "copy_to_clipboard",
        "copy_image_to_clipboard",
        "get_clipboard_files",
        "launch_app",
        "open_url",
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
        "process_kill",
        "process_wait",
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
        "get_weather",
        "browser_control",
    ),
    ToolDomain.PERSONAL: (
        "list_memories",
        "save_memory",
        "recall_memory",
        "learn_from_feedback",
        "flush_memory",
        "delete_memory_entry",
        "create_goal",
        "list_goals",
        "update_goal",
        "archive_goal",
    ),
    ToolDomain.MEDIA: (
        "generate_chart",
        "render_playground_chart",
        "render_playground_diagram",
        "render_playground_html",
        "clear_playground",
        "play_song",
        "play_playlist",
        "stream_song",
        "stream_playlist",
        "search_online",
        "add_to_queue",
        "clear_queue",
        "show_queue",
        "pause_music",
        "resume_music",
        "stop_music",
        "next_song",
        "previous_song",
        "seek_music",
        "set_music_volume",
        "get_music_volume",
        "set_repeat_mode",
        "set_shuffle",
        "get_current_song",
        "get_playback_status",
        "get_playback_progress",
        "scan_local_library",
        "list_local_songs",
        "add_to_library",
        "remove_from_library",
        "create_playlist",
        "add_to_playlist",
        "delete_playlist",
        "list_playlists",
        "save_playlist",
        "like_current_song",
        "unlike_current_song",
        "list_liked_songs",
        "play_liked_songs",
        "show_recently_played",
    ),
    ToolDomain.MWS: (),
}

DOMAIN_PATTERNS: dict[ToolDomain, re.Pattern] = {
    ToolDomain.AUDIO: re.compile(
        r"\b(volume|sound|speaker|audio|mute|unmute|louder|quieter|voice|tts)\b",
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
        r"\b(web|internet|weather|forecast|browser|search the web|fetch url|url)\b",
        re.IGNORECASE,
    ),
    ToolDomain.PERSONAL: re.compile(
        r"\b(memory|memories|remember|recall|goal|goals|task|preference|feedback)\b",
        re.IGNORECASE,
    ),
    ToolDomain.MEDIA: re.compile(
        r"\b(chart|playground|music|song|playlist|play|pause|resume|queue|recently played)\b",
        re.IGNORECASE,
    ),
    ToolDomain.MWS: re.compile(
        r"\b(code|repository|repo|database|excel|spreadsheet|word|document|terminal|shell|ssh|"
        r"architecture|file|folder|write|read|query|workflow|mcp|tool)\b",
        re.IGNORECASE,
    ),
}

CORE_FALLBACK_TOOLS: tuple[str, ...] = (
    "set_system_volume",
    "get_system_volume",
    "desktop_snapshot_v2",
    "launch_app",
    "open_url",
    "tts_list_voices",
    "tts_set_voice",
    "get_raphael_ui_state",
    "list_memories",
    "recall_memory",
    "create_goal",
    "list_goals",
    "generate_chart",
    "render_playground_chart",
    "play_song",
)

MWS_CORE_TOOLS: tuple[str, ...] = (
    "mcp_mws_search_tools",
    "mcp_mws_list_servers",
    "mcp_mws_describe_tool",
    "mcp_mws_call_tool",
)


UNIVERSAL_CONTROL_TOOLS: tuple[str, ...] = (
    "set_system_volume",
    "get_system_volume",
    "get_raphael_ui_state",
)


def classify_query_domains(query: str) -> set[ToolDomain]:
    """Classify user query into matching tool domains using keyword patterns."""
    if not query or not query.strip():
        return {ToolDomain.GENERAL}

    matched: set[ToolDomain] = set()
    for domain, pattern in DOMAIN_PATTERNS.items():
        if pattern.search(query):
            matched.add(domain)

    return matched if matched else {ToolDomain.GENERAL}


def select_tool_schemas(
    *,
    query: str = "",
    allowlist: Sequence[str] | None = None,
    allow_all: bool = False,
    include_mcp: bool | None = None,
    mcp_allowlist: Sequence[str] | None = None,
    extra_schemas: list[dict[str, Any]] | None = None,
    static_meta_tools: bool = False,
) -> list[dict[str, Any]]:
    """Unified schema selection for orchestrator, internal agents, and MCP export.

    - ``allow_all=True`` is an explicit opt-in for broad access (all registered schemas).
    - ``allowlist`` restricts selection to an explicit list of tool names (an empty
      ``allowlist=[]`` yields ``[]``, never all tools).
    - ``mcp_allowlist`` acts as a restriction (filter) on ``mcp_*`` schemas across
      every mode: when supplied, only ``mcp_*`` names in ``mcp_allowlist`` can be
      selected.
    - Unclassified requests receive the basic MWS discovery/dispatch schemas;
      classified general-purpose requests receive the full discovered MWS
      surface. Local Windows requests do not receive MWS schemas by default.
    """
    all_schemas = get_tool_schemas()
    mcp_allow_set = set(mcp_allowlist) if mcp_allowlist is not None else None

    if static_meta_tools:
        stable_names = set(CORE_FALLBACK_TOOLS)
        stable_names.update(UNIVERSAL_CONTROL_TOOLS)
        meta_suffixes = (
            "search_tools",
            "describe_tool",
            "call_tool",
            "read_artifact",
        )
        selected = []
        for schema in all_schemas:
            name = str(schema.get("function", {}).get("name", ""))
            lower_name = name.lower()
            is_mcp_meta = (
                lower_name.startswith("mcp_mws_")
                or lower_name.startswith("mws__")
                or lower_name.startswith("mcp_mws")
            ) and any(lower_name.endswith(suffix) for suffix in meta_suffixes)
            if name in stable_names or is_mcp_meta:
                if include_mcp is False and name.startswith("mcp_"):
                    continue
                if mcp_allow_set is not None and name.startswith("mcp_") and name not in mcp_allow_set:
                    continue
                selected.append(schema)

        if extra_schemas:
            existing_names = {s["function"]["name"] for s in selected}
            for extra in extra_schemas:
                extra_name = str(extra.get("function", {}).get("name", ""))
                lower_extra = extra_name.lower()
                is_extra_meta = (
                    lower_extra.startswith("mcp_mws_")
                    or lower_extra.startswith("mws__")
                ) and any(lower_extra.endswith(suffix) for suffix in meta_suffixes)
                if extra_name in stable_names or is_extra_meta:
                    if extra_name not in existing_names:
                        selected.append(extra)
                        existing_names.add(extra_name)

        return [
            schema
            for schema in selected
            if str(schema.get("function", {}).get("name", "")) != "mcp_mws_run_raphael_agent"
            and not str(schema.get("function", {}).get("name", "")).startswith("mcp_mws_raphael_")
            and (
                not str(schema.get("function", {}).get("name", "")).startswith("mcp_")
                or str(schema.get("function", {}).get("name", "")).startswith("mcp_mws_")
            )
        ]

    if allow_all:
        selected = list(all_schemas)
    elif allowlist is not None:
        allow_set = set(allowlist)
        selected = [s for s in all_schemas if s["function"]["name"] in allow_set]
        if include_mcp is True:
            existing = {s["function"]["name"] for s in selected}
            for s in all_schemas:
                name = s["function"]["name"]
                if name.startswith("mcp_mws_") and name not in existing:
                    selected.append(s)
    else:
        domains = classify_query_domains(query)
        tool_names: set[str] = set()

        if ToolDomain.GENERAL in domains or len(domains) > 4:
            tool_names.update(CORE_FALLBACK_TOOLS)
            if include_mcp is None:
                tool_names.update(
                    s["function"]["name"]
                    for s in all_schemas
                    if s["function"]["name"] in MWS_CORE_TOOLS
                )
        else:
            for d in domains:
                tool_names.update(DOMAIN_TOOL_MAP.get(d, ()))

        tool_names.update(UNIVERSAL_CONTROL_TOOLS)

        if include_mcp is True:
            tool_names.update(
                s["function"]["name"]
                for s in all_schemas
                if s["function"]["name"].startswith("mcp_mws_")
            )

        if include_mcp is None and ToolDomain.MWS in domains:
            tool_names.update(
                s["function"]["name"]
                for s in all_schemas
                if s["function"]["name"].startswith("mcp_mws_")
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
            or (
                s["function"]["name"].startswith("mcp_mws_")
                and s["function"]["name"] in mcp_allow_set
            )
        ]

    return [
        schema
        for schema in selected
        if str(schema.get("function", {}).get("name", "")) != "mcp_mws_run_raphael_agent"
        and not str(schema.get("function", {}).get("name", "")).startswith("mcp_mws_raphael_")
    ]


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
        static_meta_tools: bool = False,
    ) -> list[dict[str, Any]]:
        """Delegate to the unified ``select_tool_schemas`` selector."""
        return select_tool_schemas(
            query=query,
            allowlist=allowlist,
            allow_all=allow_all,
            include_mcp=include_mcp,
            mcp_allowlist=mcp_allowlist,
            extra_schemas=extra_schemas,
            static_meta_tools=static_meta_tools,
        )

    def get_filtered_schemas(
        self,
        query: str,
        extra_schemas: list[dict[str, Any]] | None = None,
        static_meta_tools: bool = False,
    ) -> list[dict[str, Any]]:
        """Return tool schemas filtered to matching query domains."""
        return select_tool_schemas(
            query=query,
            extra_schemas=extra_schemas,
            static_meta_tools=static_meta_tools,
        )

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
