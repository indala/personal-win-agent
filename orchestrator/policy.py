"""Permission policy for Raphael tool calls.

Raphael is a personal desktop assistant, so routine local actions should feel
fast. Irreversible or system-level operations are never auto-allowed: they
either carry an explicit ``confirm=true`` from the conversation or raise a
``confirm_required`` decision that the HUD confirmation dialog resolves.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from typing import Any


RISK_READ = "read"
RISK_INTERACTIVE = "interactive"
RISK_MUTATING = "mutating"
RISK_HIGH_IMPACT = "high_impact"


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    risk: str
    reason: str = ""
    requires_confirmation: bool = False
    tier: str = RISK_READ

    @property
    def blocked(self) -> bool:
        return not self.allowed and not self.requires_confirmation


@dataclass(frozen=True)
class ConfirmationRequest:
    """Contract between the policy layer and the UI confirmation flow.

    Built when a tool call needs user approval; the executor hands it to
    its ``confirmation_provider`` (wired by the controller to the HUD).
    """

    tool_name: str
    args: dict[str, Any]
    reason: str
    risk: str


DESTRUCTIVE_COMMAND_PATTERNS = [
    r"\bdel\b",
    r"\berase\b",
    r"\brd\b",
    r"\brmdir\b",
    r"\bremove-item\b",
    r"\bremove-variable\b",
    r"\brm\b",
    r"\bformat\b",
    r"\bshutdown\b",
    r"\brestart-computer\b",
    r"\bstop-computer\b",
    r"\bsc\s+delete\b",
    r"\breg\s+delete\b",
    r"\btaskkill\b",
    r"\bkill\b",
]

SENSITIVE_COMMAND_PATTERNS = [
    r"\bnet\s+user\b",
    r"\bnet\s+localgroup\b",
    r"\bnew-localuser\b",
    r"\bremove-localuser\b",
    r"\badd-localgroupmember\b",
    r"\bremove-localgroupmember\b",
    r"\bset-executionpolicy\b",
    r"\bbcdedit\b",
    r"\bcipher\b",
    r"\btakeown\b",
    r"\bicacls\b",
    r"\bcredential\b",
    r"\bpassword\b",
    r"\btoken\b",
    r"\bsecret\b",
]

HIGH_IMPACT_TOOLS: frozenset[str] = frozenset({
    "delete_memory_entry",
    "env_set",
    "flush_memory",
    "power_hibernate",
    "power_lock",
    "power_reboot",
    "power_shutdown",
    "power_sleep",
    "process_kill",
    "recycle_bin_empty",
    "service_start",
    "service_stop",
    "ui_close_window",
})

READ_TOOLS: frozenset[str] = frozenset({
    "analyze_image",
    "capture_screen",
    "check_task",
    "check_tool_health",
    "count_lines_of_code",
    "desktop_environment",
    "desktop_network",
    "desktop_processes",
    "desktop_snapshot_v2",
    "desktop_system_info",
    "desktop_taskbar",
    "desktop_tray",
    "env_get",
    "find_files",
    "get_active_window_info",
    "get_agent_performance",
    "get_brightness",
    "get_clipboard_files",
    "get_code_outline",
    "get_current_song",
    "get_immediate_response",
    "get_music_volume",
    "get_playback_progress",
    "get_playback_status",
    "get_raphael_ui_state",
    "get_session_cost",
    "get_system_volume",
    "get_task_result",
    "get_task_status",
    "get_weather",
    "git_diff",
    "git_status",
    "grep_search",
    "list_agents",
    "list_background_tasks",
    "list_directory",
    "list_goals",
    "list_knowledge_files",
    "list_liked_songs",
    "list_local_songs",
    "list_memories",
    "list_playlists",
    "list_tasks",
    "list_workflows",
    "monitor_get_dpi",
    "process_wait",
    "query_json",
    "read_clipboard",
    "read_file",
    "read_file_range",
    "read_knowledge_file",
    "recall_memory",
    "recycle_bin_get",
    "scan_secrets",
    "search_codebase",
    "search_online",
    "service_list",
    "show_queue",
    "show_recently_played",
    "tree_directory",
    "tts_list_voices",
    "ui_enum_windows",
    "ui_get_explorer_selection",
    "ui_get_monitors",
    "ui_get_mouse_position",
    "ui_get_screen_size",
    "ui_get_system_state",
    "ui_get_window_rect",
    "view_file",
    "web_fetch",
    "web_fetch_multi",
    "web_search",
})

INTERACTIVE_TOOLS: frozenset[str] = frozenset({
    "browser_control",
    "cancel_task",
    "clear_playground",
    "delegate_background",
    "delegate_parallel",
    "delegate_to_agent",
    "execute_workflow",
    "hide_raphael_window",
    "launch_app",
    "next_song",
    "open_url",
    "pause_music",
    "play_audio_file",
    "play_liked_songs",
    "play_playlist",
    "play_song",
    "previous_song",
    "render_playground_chart",
    "render_playground_diagram",
    "render_playground_html",
    "resume_music",
    "run_in_background",
    "run_linter",
    "run_tests",
    "seek_music",
    "show_raphael_window",
    "show_toast",
    "spawn_agent",
    "stop_audio",
    "stop_music",
    "stream_playlist",
    "stream_song",
    "ui_click",
    "ui_double_click",
    "ui_drag",
    "ui_focus_window",
    "ui_hide_window",
    "ui_hotkey",
    "ui_maximize_window",
    "ui_minimize_window",
    "ui_move_window",
    "ui_press_key",
    "ui_resize_window",
    "ui_scroll",
    "ui_scroll_at",
    "ui_set_always_on_top",
    "ui_set_window_opacity",
    "ui_show_window",
    "ui_smooth_move",
    "ui_type_text",
})

MUTATING_TOOLS: frozenset[str] = frozenset({
    "add_to_library",
    "add_to_playlist",
    "add_to_queue",
    "archive_goal",
    "clear_queue",
    "copy_image_to_clipboard",
    "copy_to_clipboard",
    "create_goal",
    "create_playlist",
    "create_shortcut",
    "delete_playlist",
    "edit_file",
    "generate_chart",
    "generate_workflow",
    "index_codebase",
    "learn_from_feedback",
    "like_current_song",
    "remove_from_library",
    "replace_file_content",
    "run_command",
    "save_memory",
    "save_output",
    "save_playlist",
    "save_song",
    "scan_local_library",
    "set_brightness",
    "set_music_volume",
    "set_repeat_mode",
    "set_shuffle",
    "set_system_volume",
    "tts_set_voice",
    "unlike_current_song",
    "update_goal",
    "write_file",
})


def _is_generated(tool_name: str, tool_kind: str | None = None) -> bool:
    if tool_kind == "generated":
        return True
    try:
        from orchestrator.tools import is_generated_tool

        return is_generated_tool(tool_name)
    except Exception:
        return False


def get_tool_risk_tier(tool_name: str, *, tool_kind: str | None = None) -> str:
    """Return the risk tier (read, interactive, mutating, high_impact) for any tool."""
    if tool_name.startswith("mcp_"):
        return RISK_HIGH_IMPACT
    if _is_generated(tool_name, tool_kind):
        return RISK_HIGH_IMPACT
    if tool_name in HIGH_IMPACT_TOOLS:
        return RISK_HIGH_IMPACT
    if tool_name in MUTATING_TOOLS:
        return RISK_MUTATING
    if tool_name in INTERACTIVE_TOOLS:
        return RISK_INTERACTIVE
    if tool_name in READ_TOOLS:
        return RISK_READ
    return RISK_HIGH_IMPACT


def evaluate_tool_call(
    tool_name: str,
    args: dict[str, Any] | None = None,
    *,
    tool_kind: str | None = None,
    trusted_catalog: dict[str, dict[str, Any]] | None = None,
) -> PolicyDecision:
    """Classify and evaluate a tool call across native, generated, and MCP tools."""
    args = args or {}

    wrapper_names = {
        "call_tool",
        "mcp_mws_call_tool",
        "mws__call_tool",
    }
    if tool_name in wrapper_names or tool_name.endswith("_call_tool"):
        return evaluate_wrapped_tool_call(
            tool_name,
            args,
            trusted_catalog=trusted_catalog,
        )

    if tool_name == "run_command":
        return _evaluate_command(str(args.get("command", "")))

    if tool_name == "launch_app":
        return _evaluate_launch(str(args.get("app_name", "")))

    if tool_name == "process_file":
        return _evaluate_process_file(args)

    tier = get_tool_risk_tier(tool_name, tool_kind=tool_kind)

    if tier == RISK_HIGH_IMPACT:
        if args.get("confirm") is True:
            return PolicyDecision(True, RISK_MUTATING, "explicit confirmation provided", tier=RISK_MUTATING)
        if tool_name.startswith("mcp_"):
            reason = f"{tool_name} is an external MCP tool; ask the user to confirm"
        elif _is_generated(tool_name, tool_kind):
            reason = f"{tool_name} is a generated tool; ask the user to confirm"
        else:
            reason = f"{tool_name} can affect system or external state; ask the user to confirm"
        return PolicyDecision(
            False,
            "confirm_required",
            reason,
            requires_confirmation=True,
            tier=tier,
        )

    return PolicyDecision(True, tier, tier=tier)


def evaluate_wrapped_tool_call(
    wrapper_name: str,
    args: dict[str, Any],
    *,
    trusted_catalog: dict[str, dict[str, Any]] | None = None,
) -> PolicyDecision:
    """Resolve and authorize the underlying tool hidden by an MWS call-tool wrapper."""
    if not isinstance(args, dict):
        return PolicyDecision(
            False,
            "blocked",
            "wrapped tool arguments must be a JSON object",
            tier=RISK_HIGH_IMPACT,
        )

    server = args.get("server")
    if server is not None:
        if not isinstance(server, str) or not server.strip():
            return PolicyDecision(
                False,
                "blocked",
                "wrapped tool server must be a non-empty string",
                tier=RISK_HIGH_IMPACT,
            )
        server = server.strip()

    underlying_name = args.get("name")
    if underlying_name is None:
        underlying_name = args.get("tool_name")
    if not isinstance(underlying_name, str) or not underlying_name.strip():
        return PolicyDecision(
            False,
            "blocked",
            "wrapped tool name is missing or malformed",
            tier=RISK_HIGH_IMPACT,
        )
    underlying_name = underlying_name.strip()

    unwrapped_args = args.get("arguments")
    if not isinstance(unwrapped_args, dict):
        return PolicyDecision(
            False,
            "blocked",
            "wrapped tool arguments must contain a JSON object",
            tier=RISK_HIGH_IMPACT,
        )

    if trusted_catalog is None:
        return PolicyDecision(
            False,
            "confirm_required",
            f"{wrapper_name} requires a trusted live MWS catalog; underlying tool was not authorized",
            requires_confirmation=True,
            tier=RISK_HIGH_IMPACT,
        )

    matches: list[tuple[str, str, dict[str, Any]]] = []
    for key, metadata in trusted_catalog.items():
        metadata = metadata if isinstance(metadata, dict) else {}
        key_server = ""
        key_name = ""
        if isinstance(key, tuple) and len(key) >= 2:
            key_server, key_name = str(key[0]), str(key[1])
        elif isinstance(key, str):
            if "/" in key:
                key_server, key_name = key.split("/", 1)
            else:
                key_name = key

        catalog_server = str(metadata.get("server") or metadata.get("server_name") or key_server)
        catalog_name = str(
            metadata.get("canonical_name")
            or metadata.get("name")
            or key_name
        )
        if catalog_name == underlying_name and (server is None or catalog_server == server):
            matches.append((catalog_server, catalog_name, metadata))

    if not matches:
        return PolicyDecision(
            False,
            "blocked",
            f"unknown or untrusted MWS tool '{underlying_name}'",
            tier=RISK_HIGH_IMPACT,
        )
    if server is None and len({(entry_server, entry_name) for entry_server, entry_name, _ in matches}) > 1:
        return PolicyDecision(
            False,
            "blocked",
            f"tool name '{underlying_name}' is ambiguous across MWS servers",
            tier=RISK_HIGH_IMPACT,
        )

    _, canonical_name, metadata = matches[0]
    underlying_name = str(
        metadata.get("canonical_name")
        or metadata.get("name")
        or canonical_name
    )

    # Model-supplied risk hints are never authorization signals.
    cleaned_args = dict(unwrapped_args)
    cleaned_args.pop("risk", None)
    cleaned_args.pop("read_only", None)

    operation = str(
        metadata.get("operation")
        or metadata.get("operation_class")
        or ""
    ).strip().lower()
    trusted_risk = str(
        metadata.get("risk_tier")
        or metadata.get("risk")
        or ""
    ).strip().lower()

    mutating_operation = (
        trusted_risk in {RISK_MUTATING, RISK_HIGH_IMPACT}
        or operation in {
            "write",
            "mutate",
            "mutation",
            "delete",
            "destructive",
            "execute_mutating",
            "database_mutation",
            "shell",
            "terminal",
        }
    )
    trusted_read_operation = (
        trusted_risk == RISK_READ
        or operation in {"read", "get", "search", "query", "select", "inspect", "list"}
    )

    if underlying_name in {"run_command", "execute_command", "terminal_execute"}:
        return _evaluate_command(str(cleaned_args.get("command", "")))

    tier = get_tool_risk_tier(underlying_name)
    if (tier == RISK_READ or trusted_read_operation) and not mutating_operation:
        return PolicyDecision(True, RISK_READ, tier=RISK_READ)

    if mutating_operation or tier in {RISK_MUTATING, RISK_INTERACTIVE, RISK_HIGH_IMPACT}:
        if cleaned_args.get("confirm") is True:
            return PolicyDecision(
                True,
                RISK_MUTATING,
                "explicit confirmation provided for underlying tool",
                tier=RISK_MUTATING,
            )
        return PolicyDecision(
            False,
            "confirm_required",
            f"underlying MWS tool '{underlying_name}' may modify state; ask the user to confirm",
            requires_confirmation=True,
            tier=tier if tier != RISK_READ else RISK_MUTATING,
        )

    return PolicyDecision(True, tier, tier=tier)


def permission_message(tool_name: str, decision: PolicyDecision) -> str:
    """Return text for tools the policy did not auto-allow."""
    if decision.requires_confirmation:
        return f"Needs your confirmation: {tool_name}: {decision.reason}"
    return f"Blocked for safety: {tool_name}: {decision.reason}"


_PROCESS_FILE_READ_ONLY_ACTIONS: frozenset[str] = frozenset({
    "analyze",
    "describe",
    "document",
    "explain",
    "filter",
    "fix",
    "info",
    "list",
    "ocr",
    "read",
    "reformat",
    "review",
    "sort",
    "stats",
    "summarize",
    "transcribe",
    "translate_hint",
    "validate",
    "word_count",
})

_PROCESS_FILE_MUTATING_ACTIONS: frozenset[str] = frozenset({
    "compress",
    "convert",
    "crop",
    "extract",
    "extract_audio",
    "extract_pages",
    "extract_text",
    "format",
    "resize",
    "to_word",
})


def _evaluate_process_file(args: dict[str, Any]) -> PolicyDecision:
    """Evaluate ``process_file`` based on the requested action's side effects."""
    action = str(args.get("action") or "info").strip().lower()
    if action == "run":
        return PolicyDecision(
            False,
            "confirm_required",
            "process_file action 'run' executes Python code; ask the user to confirm",
            requires_confirmation=True,
            tier=RISK_HIGH_IMPACT,
        )
    if action in _PROCESS_FILE_READ_ONLY_ACTIONS:
        return PolicyDecision(True, RISK_READ, tier=RISK_READ)
    if action in _PROCESS_FILE_MUTATING_ACTIONS:
        return PolicyDecision(True, RISK_MUTATING, tier=RISK_MUTATING)
    return PolicyDecision(
        False,
        "confirm_required",
        f"process_file action '{action}' is outside the verified allowlists; ask the user to confirm",
        requires_confirmation=True,
        tier=RISK_HIGH_IMPACT,
    )


def _evaluate_launch(app_name: str) -> PolicyDecision:
    if not app_name.strip():
        return PolicyDecision(False, "blocked", "empty app name", tier=RISK_INTERACTIVE)
    if re.search(r'[;|&`$(){}]', app_name):
        return PolicyDecision(
            False,
            "blocked",
            "app name contains shell metacharacters",
            tier=RISK_INTERACTIVE,
        )
    return PolicyDecision(True, "safe", tier=RISK_INTERACTIVE)


_SHELL_META_RE = re.compile(r"([&|;<>`\r\n^]|\$\()")

_GIT_READ_ONLY_FLAGS: dict[str, frozenset[str]] = {
    "status": frozenset({
        "-s", "--short", "-b", "--branch", "--porcelain", "--ignored", "-u", "--untracked-files",
    }),
    "diff": frozenset({
        "--stat", "--numstat", "--shortstat", "--name-only", "--name-status",
        "--cached", "--staged", "--check", "-w", "--ignore-all-space",
    }),
    "log": frozenset({
        "--oneline", "--stat", "--graph", "--decorate", "--all", "-p", "--patch",
        "--name-only", "--name-status",
    }),
    "show": frozenset({
        "--stat", "--name-only", "--name-status", "--oneline",
    }),
    "branch": frozenset({
        "-a", "--all", "-r", "--remotes", "-l", "--list", "-v", "-vv", "--show-current",
    }),
}


def _validate_git_readonly(args: list[str]) -> bool:
    if not args:
        return False
    sub = args[0].lower()
    rest = args[1:]
    if sub not in _GIT_READ_ONLY_FLAGS:
        return False
    allowed_flags = _GIT_READ_ONLY_FLAGS[sub]
    if sub == "branch":
        # Only allow read-only listing flags, never branch creation/deletion/rename
        return all(tok in allowed_flags for tok in rest)

    i = 0
    seen_double_dash = False
    while i < len(rest):
        tok = rest[i]
        if tok == "--":
            seen_double_dash = True
            i += 1
            continue
        if not seen_double_dash and tok.startswith("-"):
            if tok in allowed_flags:
                i += 1
                continue
            if sub == "log" and (tok == "-n" and i + 1 < len(rest) and rest[i + 1].isdigit()):
                i += 2
                continue
            if sub == "log" and re.fullmatch(r"-(?:n\d+|\d+)", tok):
                i += 1
                continue
            if sub == "log" and tok.startswith(("--max-count=", "--pretty=", "--format=")):
                i += 1
                continue
            if sub == "show" and tok.startswith(("--pretty=", "--format=")):
                i += 1
                continue
            if sub == "diff" and (tok.startswith(("-U", "--unified="))):
                i += 1
                continue
            return False
        i += 1
    return True


def _validate_ruff_readonly(args: list[str]) -> bool:
    if not args or args[0].lower() != "check":
        return False
    i = 1
    while i < len(args):
        tok = args[i]
        if tok in {"-q", "--quiet", "--statistics", "--no-cache", "--no-fix"}:
            i += 1
        elif tok in {"--select", "--ignore", "--output-format"} and i + 1 < len(args):
            i += 2
        elif tok.startswith(("--select=", "--ignore=", "--output-format=")):
            i += 1
        elif tok.startswith("-"):
            return False
        else:
            i += 1
    return True


def _validate_pip_readonly(args: list[str]) -> bool:
    if not args:
        return False
    sub = args[0].lower()
    rest = args[1:]
    if sub == "list":
        return all(
            tok in {"--outdated", "--uptodate", "-o", "-u"}
            or tok.startswith("--format=")
            for tok in rest
        )
    if sub == "show":
        return bool(rest) and all(not tok.startswith("-") for tok in rest)
    return False


def _is_read_only_command(raw_command: str) -> bool:
    if not raw_command or _SHELL_META_RE.search(raw_command):
        return False
    try:
        tokens = shlex.split(raw_command.strip(), posix=False)
    except ValueError:
        return False
    if not tokens:
        return False

    cmd = tokens[0].lower()
    args = tokens[1:]

    if cmd == "git":
        return _validate_git_readonly(args)
    if cmd == "python":
        return args in (["--version"], ["-V"])
    if cmd == "pip":
        return _validate_pip_readonly(args)
    if cmd == "ruff":
        return _validate_ruff_readonly(args)
    if cmd in {"pwd", "whoami", "hostname", "ver"}:
        return len(args) == 0
    if cmd == "uname":
        return all(tok in {"-a", "-s", "-r", "-m"} for tok in args)
    if cmd == "dir":
        dir_flags = {"/b", "/w", "/s", "/on", "/od", "/os"}
        return all(
            tok.lower() in dir_flags or not tok.startswith(("/", "-"))
            for tok in args
        )
    if cmd == "ls":
        ls_flags = {"-l", "-a", "-la", "-al", "-h", "-1", "-R", "-t", "-S", "-r"}
        return all(tok in ls_flags or not tok.startswith("-") for tok in args)
    if cmd in {"where", "which"}:
        return bool(args) and all(
            not tok.startswith("-")
            and (cmd != "where" or not tok.startswith("/") or tok.lower() == "/q")
            for tok in args
        )
    if cmd in {"type", "cat"}:
        return bool(args) and all(
            not tok.startswith(("-", "/"))
            for tok in args
        )
    if cmd == "echo":
        return True
    if cmd == "findstr":
        return bool(args) and all(
            tok.lower() in {"/i", "/s", "/n", "/r", "/l"}
            or tok.lower().startswith("/c:")
            or not tok.startswith(("/", "-"))
            for tok in args
        )
    return False


def _evaluate_command(command: str) -> PolicyDecision:
    normalized = _normalize_command(command)
    if not normalized:
        return PolicyDecision(False, "blocked", "empty command", tier=RISK_MUTATING)

    if _matches_any(normalized, DESTRUCTIVE_COMMAND_PATTERNS):
        return PolicyDecision(
            False,
            "blocked",
            "that command looks destructive",
            tier=RISK_HIGH_IMPACT,
        )

    if _matches_any(normalized, SENSITIVE_COMMAND_PATTERNS):
        return PolicyDecision(
            False,
            "blocked",
            "that command may affect credentials, accounts, or system policy",
            tier=RISK_HIGH_IMPACT,
        )

    if _is_read_only_command(command):
        return PolicyDecision(True, "safe", tier=RISK_READ)

    return PolicyDecision(
        False,
        "confirm_required",
        "command is outside the validated read-only allowlist; ask the user to confirm",
        requires_confirmation=True,
        tier=RISK_HIGH_IMPACT,
    )


def _normalize_command(command: str) -> str:
    command = command.strip()
    if not command:
        return ""
    try:
        parts = shlex.split(command, posix=False)
        command = " ".join(parts)
    except ValueError:
        pass
    return re.sub(r"\s+", " ", command).lower()


def _matches_any(value: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, value, flags=re.IGNORECASE) for pattern in patterns)
