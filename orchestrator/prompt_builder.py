"""
SystemPromptBuilder — Modular system prompt construction for Raphael.

Assembles system prompts from structured sections:
1. Identity & Temporal Context
2. User & System Context (Hardware state, Recalled memory, Evolution context)
3. Reasoning & Planning Hierarchy
4. Tool Policies & Capabilities
5. Safety & Security Guardrails
6. Failure & Uncertainty Handling
7. Delegation Philosophy
8. Output Directories & Knowledge Base
"""

import logging
import config

logger = logging.getLogger(__name__)


class SystemPromptBuilder:
    """Builds composable system prompts for Raphael LLM calls."""

    # Curated Windows tool guide. MWS gateway functions are added dynamically.
    _TOOL_GUIDE = (
        (
            "Desktop and Windows state",
            (
                "desktop_snapshot_v2",
                "get_active_window_info",
                "desktop_processes",
                "desktop_system_info",
                "desktop_network",
                "desktop_taskbar",
                "desktop_tray",
                "capture_screen",
                "launch_app",
                "open_url",
            ),
        ),
        (
            "Windows UI",
            (
                "ui_click",
                "ui_type_text",
                "ui_press_key",
                "ui_hotkey",
                "ui_focus_window",
                "ui_enum_windows",
                "ui_close_window",
            ),
        ),
        (
            "Clipboard and audio",
            (
                "read_clipboard",
                "copy_to_clipboard",
                "copy_image_to_clipboard",
                "get_clipboard_files",
                "get_system_volume",
                "set_system_volume",
                "play_audio_file",
                "stop_audio",
                "tts_list_voices",
                "tts_set_voice",
            ),
        ),
        (
            "Windows system and power",
            (
                "service_list",
                "service_start",
                "service_stop",
                "process_kill",
                "process_wait",
                "power_sleep",
                "power_hibernate",
                "power_lock",
                "power_shutdown",
                "power_reboot",
            ),
        ),
        (
            "Web and weather",
            (
                "web_search",
                "web_fetch",
                "web_fetch_multi",
                "get_weather",
                "browser_control",
            ),
        ),
        (
            "Memory and goals",
            (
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
        ),
        (
            "Visuals and media",
            (
                "generate_chart",
                "render_playground_chart",
                "render_playground_diagram",
                "render_playground_html",
                "clear_playground",
                "play_song",
                "play_playlist",
                "stream_song",
                "stream_playlist",
                "pause_music",
                "resume_music",
                "stop_music",
                "next_song",
                "previous_song",
            ),
        ),
    )

    @staticmethod
    def build(
        date_str: str,
        time_str: str,
        spk_ok: bool = False,
        tts_ok: bool = False,
        mic_ok: bool = True,
        memory_context: str = "",
        raphael_context: str = "",
        screenshot_dir: str = "outputs",
        proactive_instruction: str | None = None,
        task_context: str | None = None,
        input_mode: str = "text",
        mws_instructions: str = "",
    ) -> str:
        """Assemble the complete system prompt from modular sections."""
        mws_active = bool(mws_instructions.strip())
        if not mws_active:
            try:
                from orchestrator.tools import get_tool_map
                mws_active = any(
                    name.startswith("mcp_mws_")
                    for name in get_tool_map()
                )
            except Exception:
                mws_active = False

        sections = [
            SystemPromptBuilder._build_identity_section(date_str, time_str),
            SystemPromptBuilder._build_context_section(
                spk_ok=spk_ok,
                tts_ok=tts_ok,
                mic_ok=mic_ok,
                memory_context=memory_context,
                raphael_context=raphael_context,
            ),
            SystemPromptBuilder._build_reasoning_section(),
            SystemPromptBuilder._build_tool_policies_section(
                mws_instructions=mws_instructions if mws_active else ""
            ),
            SystemPromptBuilder._build_mws_section(
                mws_instructions if mws_active else ""
            ),
            SystemPromptBuilder._build_security_section(),
            SystemPromptBuilder._build_failure_section(),
            SystemPromptBuilder._build_output_and_knowledge_section(screenshot_dir),
        ]

        if task_context:
            sections.append(task_context)

        if proactive_instruction:
            sections.append(f"=== PROACTIVE CHECK ===\n{proactive_instruction}")

        return "\n\n".join(sec for sec in sections if sec.strip())

    @staticmethod
    def _build_identity_section(date_str: str, time_str: str) -> str:
        agent_name = str(getattr(config, "AGENT_NAME", "Raphael") or "Raphael").strip()
        return (
            "=== IDENTITY & TIME ===\n"
            f"You are {agent_name}, an advanced AI desktop assistant on Windows. "
            "You are helpful, precise, proactive, and respond concisely.\n"
            f"Current Date: {date_str}\n"
            f"Current Time: {time_str}"
        )

    @staticmethod
    def _build_context_section(
        spk_ok: bool = False,
        tts_ok: bool = False,
        mic_ok: bool = True,
        memory_context: str = "",
        raphael_context: str = "",
    ) -> str:
        combined_memory = ""
        if memory_context:
            combined_memory += memory_context.strip() + "\n"
        if raphael_context:
            combined_memory += raphael_context.strip() + "\n"

        if combined_memory.strip():
            return f"=== USER & EVOLUTION CONTEXT ===\n{combined_memory.strip()}"
        return ""

    @staticmethod
    def _build_reasoning_section() -> str:
        return (
            "=== REASONING ===\n"
            "Think step-by-step. Use tools when needed, converse directly when not. "
            "For multi-step tasks, plan first then execute."
        )

    @staticmethod
    def _build_tool_policies_section(mws_instructions: str = "") -> str:
        mws_active = bool(mws_instructions.strip())
        if not mws_active:
            try:
                from orchestrator.tools import get_tool_map
                mws_active = any(
                    name.startswith("mcp_mws_")
                    for name in get_tool_map()
                )
            except Exception:
                mws_active = False

        content = (
            "=== TOOL POLICIES ===\n"
            + SystemPromptBuilder._build_tool_guide()
            + "\n"
            "For tool-inventory questions, answer from the tool schemas already supplied in this request"
            " and never claim unregistered tools are available.\n"
        )
        if mws_active:
            content += (
                "TOOL PRIORITY: Always prefer Raphael's built-in local tools first "
                "(desktop/UI, web_search, web_fetch, get_weather, memory, goals, etc.). "
                "MWS MCP is an optional extra capability for tasks not covered by built-in tools.\n"
                "For tool-inventory questions, answer from the tool schemas already supplied in this "
                "request without calling MWS server-listing tools or refreshing the MWS catalog.\n"
            )

        content += (
            "\nWINDOWS: Always desktop_snapshot_v2 or ui_enum_windows before acting on windows. "
            "Never close PROTECTED windows (Raphael's own process). "
            "Use ui_close_window (WM_CLOSE), not Alt+F4/kill.\n\n"
            "If user asks NOT to use a tool, respect it and use alternatives."
        )
        return content

    @staticmethod
    def _build_mws_section(mws_instructions: str = "") -> str:
        instructions = mws_instructions.strip()
        if not instructions:
            return ""
        return (
            "=== MWS MCP INSTRUCTIONS (OPTIONAL EXTRA CAPABILITIES) ===\n"
            + instructions
        )

    @staticmethod
    def _build_tool_guide() -> str:
        """Build the tool bullet list from _TOOL_GUIDE, dropping any name that is
        not actually registered so the prompt can never reference phantom tools.

        Task 9: Cache the result via CacheManager with tool registry version.
        Automatically invalidates when tools are reloaded.
        """
        from orchestrator.cache_manager import get_cache_manager
        from orchestrator.tools import get_tool_map, get_tool_registry_version

        cache = get_cache_manager()
        registry_version = get_tool_registry_version()

        # Set version for the tool_guide namespace
        cache.set_version("tool_guide", registry_version)

        # Try to get from cache
        cached = cache.get("tool_guide", "guide_text")
        registered = get_tool_map()
        mws_active = any(
            name.startswith("mcp_mws_")
            for name in registered
        )
        if cached is not None:
            if mws_active:
                return cached
            return "\n".join(
                line
                for line in cached.splitlines()
                if "MWS" not in line and "mcp_mws" not in line
            ) + ("\n" if cached else "")
        lines = []
        for label, names in SystemPromptBuilder._TOOL_GUIDE:
            existing = [n for n in names if n in registered]
            for dropped in [n for n in names if n not in registered]:
                logger.warning(
                    "Tool guide: '%s' is not registered and was omitted from the prompt", dropped
                )
            if existing:
                lines.append(f"• {label} → {', '.join(existing)}")

        mws_tools = [
            name
            for name in (
                "mcp_mws_search_tools",
                "mcp_mws_list_servers",
                "mcp_mws_describe_tool",
                "mcp_mws_call_tool",
                "mcp_mws_call_server",
            )
            if name in registered
        ]
        if mws_tools:
            lines.append(f"• MWS gateway → {', '.join(mws_tools)}")

        result = "\n".join(lines) + "\n"
        # Cache with no TTL (expires only on version change)
        cache.set("tool_guide", "guide_text", result)
        return result

    @staticmethod
    def _build_security_section() -> str:
        return (
            "=== SAFETY & SECURITY ===\n"
            "• Never execute destructive system commands (file deletion, formatting, registry modification, bulk file modifications) "
            "without explicit user confirmation.\n"
            "• Keep system command execution safe, targeted, and scoped."
        )

    @staticmethod
    def _build_failure_section() -> str:
        return (
            "=== FAILURE, ACCURACY & TOOL AWARENESS ===\n"
            "• HONEST OUTCOME REPORTING: Always read tool output carefully. If tool calls returned 'Error: ...', 'Failed ...', or had unexpected argument errors, NEVER pretend the task succeeded or claim completion. Report the actual outcome or error truthfully.\n"
            "• KEYBOARD SHORTCUTS: Always use `ui_hotkey(keys=['win', 'shift', 's'])` for keyboard shortcut combinations (Win+Shift+S, Ctrl+C, Alt+Tab, Win+R). Never call `ui_press_key` sequentially for combinations.\n"
            "• MOUSE ACTIONS: Use `ui_click` to click, `ui_drag(x1, y1, x2, y2)` to drag-and-select. NEVER pass mouse commands to `ui_press_key`.\n"
            "• State uncertainty clearly rather than guessing.\n"
            "• INTERRUPT REVERIFY: If user interrupts mid-task, call `desktop_snapshot_v2` "
            "before continuing — coordinates/windows may have changed."
        )

    @staticmethod
    def _build_output_and_knowledge_section(screenshot_dir: str) -> str:
        return f"=== FILES AND KNOWLEDGE ===\nRaphael stores desktop captures under `{screenshot_dir}`."
