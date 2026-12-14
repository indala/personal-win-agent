# Raphael Tool Core Static Manifest (Phase 1)

**Status:** Phase 1 deliverable (static inventory only; no code changes, no tests run, no telemetry added).
**Source baseline:** `orchestrator/tools/__init__.py`, `orchestrator/tool_orchestrator.py`, `orchestrator/policy.py`, `agents/*.py`, `raphael_mcp_server.py`.

## Summary

- **Registered native + generated schemas:** 190 (across 27 modules: 26 native, 1 generated `mkt_tool`)
- **Dynamic external MCP schemas (`mcp_*`):** 0 active in static repo (`config.MCP_SERVERS` and `config.MCP_SERVERS_JSON` default to `""`; injected dynamically when configured)
- **Duplicate schema names:** 0
- **Callable name collisions in `_TOOL_MAP`:** `play_song` is defined as a public callable in both `orchestrator.tools.native.music` and `orchestrator.tools.native.music_player_tools` (`music_player_tools` loads second and overwrites `music.play_song`). Public non-schema callables `get_schemas`, `Path`, and `MusicPlayer` also collide in `_TOOL_MAP` before schema filtering.
- **Boot audit (`audit_tool_registry()`):** 0 phantom tools, 0 unreachable tools, 1 weak description (`git_diff`, 53 chars < 60).
- **Global unconditional exposure paths:** `PersonalAgent` (`agents/executor_agent.py:86`) and `RaphaelToolsMCP` (`raphael_mcp_server.py:44`) expose **all** registered schemas. `ToolOrchestrator.get_filtered_schemas()` (`orchestrator/tool_orchestrator.py:380-386`) unconditionally injects **all `mcp_*`** schemas into every query.
- **Policy boundary gap:** `ToolExecutor.execute()` (`orchestrator/core.py:1179`) calls `evaluate_tool_call()`, which only checks `run_command`, `launch_app`, and `HIGH_IMPACT_TOOLS` (10 tools). All other 178 native/generated tools and all `mcp_*` tools return `auto_allowed`. `RaphaelToolsMCP` does not invoke `evaluate_tool_call()`.

## Agent Exposure Summary

| Agent | Exposure Mode | Explicitly Listed Tools (+ auto-injected delegation) |
| --- | --- | --- |
| `analytics` | `get_filtered_schemas(available_tools)` | 13 tools |
| `browser` | `get_filtered_schemas(available_tools)` | 10 tools |
| `coding` | `get_filtered_schemas(available_tools)` | 33 tools |
| `desktop` | `get_filtered_schemas(available_tools)` | 22 tools |
| `librarian` | `get_filtered_schemas(available_tools)` | 10 tools |
| `manager` | `get_filtered_schemas(available_tools)` | 14 tools |
| `personal` | `get_tool_schemas()` (ALL) | `*` (all 190 + all `mcp_*`) |
| `researcher` | `get_filtered_schemas(available_tools)` | 8 tools |
| `tool_manager` | `get_filtered_schemas(available_tools)` | 16 tools |

## Complete Tool Manifest

> Every tool below has **Usage = `unknown`** because no persisted per-tool call telemetry exists in the codebase.

| # | Schema | Owning Module | Kind | Callable | Exposure Paths (`personal` & `RaphaelToolsMCP` = all) | Policy Risk Class | Parallel Safe | Suspected Duplicate / Provider Candidate | Usage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `add_to_library` | `native.music_player_tools` | native | `add_to_library` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 2 | `add_to_playlist` | `native.music_player_tools` | native | `add_to_playlist` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 3 | `add_to_queue` | `native.music_player_tools` | native | `add_to_queue` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 4 | `analyze_image` | `native.files` | native | `analyze_image` | domains:files; agents:browser,desktop,manager; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 5 | `archive_goal` | `native.goals` | native | `archive_goal` | domains:memory | auto_allowed (unclassified) | no | — | unknown |
| 6 | `browser_control` | `native.browser` | native | `browser_control` | domains:web; agents:browser; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 7 | `cancel_task` | `native.background_tools` | native | `cancel_task` | domains:agents | auto_allowed (unclassified) | no | — | unknown |
| 8 | `caps_lock_state` | `native.ui` | native | `caps_lock_state` | domains:desktop | auto_allowed (unclassified) | yes | — | unknown |
| 9 | `capture_screen` | `native.screen` | native | `capture_screen` | domains:desktop; agents:browser,desktop,manager | auto_allowed (unclassified) | yes | Overlap: desktop_snapshot / desktop_snapshot_v2; Windows-MCP/screen-use | unknown |
| 10 | `check_task` | `native.delegation` | native | `check_task` | domains:agents; core_fallback; agents:analytics,browser,coding,desktop,librarian,manager,researcher,tool_manager; prompt_ref | auto_allowed (unclassified) | yes | Overlap: get_task_status (background_tools.py) | unknown |
| 11 | `check_tool_health` | `native.system` | native | `check_tool_health` | domains:audio; agents:tool_manager | auto_allowed (unclassified) | no | — | unknown |
| 12 | `clear_playground` | `native.playground_tools` | native | `clear_playground` | domains:files | auto_allowed (unclassified) | no | — | unknown |
| 13 | `clear_queue` | `native.music_player_tools` | native | `clear_queue` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 14 | `copy_image_to_clipboard` | `native.clipboard` | native | `copy_image_to_clipboard` | domains:files | auto_allowed (unclassified) | no | — | unknown |
| 15 | `copy_to_clipboard` | `native.clipboard` | native | `copy_to_clipboard` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 16 | `count_lines_of_code` | `native.dev_tools` | native | `count_lines_of_code` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 17 | `create_goal` | `native.goals` | native | `create_goal` | domains:memory | auto_allowed (unclassified) | no | — | unknown |
| 18 | `create_playlist` | `native.music_player_tools` | native | `create_playlist` | domains:music; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 19 | `create_shortcut` | `native.files` | native | `create_shortcut` | domains:files | auto_allowed (unclassified) | no | — | unknown |
| 20 | `delegate_background` | `native.delegation` | native | `delegate_background` | domains:agents; agents:analytics,browser,coding,desktop,librarian,manager,researcher,tool_manager; prompt_ref | auto_allowed (unclassified) | no | Overlap: run_in_background (background_tools.py) | unknown |
| 21 | `delegate_parallel` | `native.delegation` | native | `delegate_parallel` | domains:agents; agents:analytics,browser,coding,desktop,librarian,manager,researcher,tool_manager | auto_allowed (unclassified) | no | — | unknown |
| 22 | `delegate_to_agent` | `native.delegation` | native | `delegate_to_agent` | domains:agents; agents:analytics,browser,coding,desktop,librarian,manager,researcher,tool_manager; prompt_ref | auto_allowed (unclassified) | no | Overlap: spawn_agent (agent.py) | unknown |
| 23 | `delete_memory_entry` | `native.memory` | native | `delete_memory_entry` | domains:memory; agents:librarian | auto_allowed (unclassified) | no | — | unknown |
| 24 | `delete_playlist` | `native.music_player_tools` | native | `delete_playlist` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 25 | `desktop_environment` | `native.desktop` | native | `desktop_environment` | domains:desktop; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 26 | `desktop_network` | `native.desktop` | native | `desktop_network` | domains:desktop; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 27 | `desktop_processes` | `native.desktop` | native | `desktop_processes` | domains:desktop; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 28 | `desktop_snapshot` | `native.ui` | native | `desktop_snapshot` | domains:desktop; prompt_ref | auto_allowed (unclassified) | no | Duplicate/legacy of desktop_snapshot_v2 (desktop.py); Windows-MCP snapshot | unknown |
| 29 | `desktop_snapshot_v2` | `native.desktop` | native | `desktop_snapshot_v2` | domains:desktop; core_fallback; prompt_ref | auto_allowed (unclassified) | yes | Overlap: desktop_snapshot (ui.py); Windows-MCP snapshot | unknown |
| 30 | `desktop_system_info` | `native.desktop` | native | `desktop_system_info` | domains:desktop; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 31 | `desktop_taskbar` | `native.desktop` | native | `desktop_taskbar` | domains:desktop; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 32 | `desktop_tray` | `native.desktop` | native | `desktop_tray` | domains:desktop; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 33 | `edit_file` | `native.files` | native | `edit_file` | domains:files; core_fallback; agents:coding; prompt_ref | auto_allowed (unclassified) | no | Overlap: replace_file_content (dev_tools.py) | unknown |
| 34 | `env_get` | `native.system` | native | `env_get` | domains:system | auto_allowed (unclassified) | yes | — | unknown |
| 35 | `env_set` | `native.system` | native | `env_set` | domains:system | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 36 | `execute_workflow` | `native.delegation` | native | `execute_workflow` | domains:agents | auto_allowed (unclassified) | no | — | unknown |
| 37 | `export_tool` | `native.system` | native | `export_tool` | domains:agents; agents:tool_manager | auto_allowed (unclassified) | no | — | unknown |
| 38 | `find_files` | `native.dev_tools` | native | `find_files` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 39 | `flush_memory` | `native.memory` | native | `flush_memory` | domains:memory | auto_allowed (unclassified) | no | — | unknown |
| 40 | `generate_chart` | `native.chart` | native | `generate_chart` | domains:files; agents:analytics | auto_allowed (unclassified) | no | Overlap: render_playground_chart (playground_tools.py) | unknown |
| 41 | `generate_workflow` | `native.delegation` | native | `generate_workflow` | domains:agents | auto_allowed (unclassified) | no | — | unknown |
| 42 | `get_active_window_info` | `native.desktop` | native | `get_active_window_info` | domains:desktop; agents:desktop | auto_allowed (unclassified) | no | Overlap: ui_enum_windows / desktop_snapshot_v2 | unknown |
| 43 | `get_agent_performance` | `native.system` | native | `get_agent_performance` | domains:agents | auto_allowed (unclassified) | no | — | unknown |
| 44 | `get_brightness` | `native.ui` | native | `get_brightness` | domains:desktop | auto_allowed (unclassified) | yes | — | unknown |
| 45 | `get_clipboard_files` | `native.clipboard` | native | `get_clipboard_files` | domains:files | auto_allowed (unclassified) | no | — | unknown |
| 46 | `get_code_outline` | `native.dev_tools` | native | `get_code_outline` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 47 | `get_current_song` | `native.music_player_tools` | native | `get_current_song` | domains:music | auto_allowed (unclassified) | yes | — | unknown |
| 48 | `get_historical_data` | `native.upstox` | native | `get_historical_data` | domains:trading; agents:analytics | auto_allowed (unclassified) | no | — | unknown |
| 49 | `get_immediate_response` | `native.background_tools` | native | `get_immediate_response` | domains:agents | auto_allowed (unclassified) | no | — | unknown |
| 50 | `get_market_quote` | `native.upstox` | native | `get_market_quote` | domains:trading; agents:analytics | auto_allowed (unclassified) | no | — | unknown |
| 51 | `get_music_volume` | `native.music_player_tools` | native | `get_music_volume` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 52 | `get_playback_progress` | `native.music_player_tools` | native | `get_playback_progress` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 53 | `get_playback_status` | `native.music_player_tools` | native | `get_playback_status` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 54 | `get_portfolio_holdings` | `native.upstox` | native | `get_portfolio_holdings` | domains:trading; agents:analytics | auto_allowed (unclassified) | no | — | unknown |
| 55 | `get_portfolio_summary` | `native.upstox` | native | `get_portfolio_summary` | domains:trading; agents:analytics | auto_allowed (unclassified) | no | — | unknown |
| 56 | `get_positions` | `native.upstox` | native | `get_positions` | domains:trading; agents:analytics | auto_allowed (unclassified) | no | — | unknown |
| 57 | `get_raphael_ui_state` | `native.ui` | native | `get_raphael_ui_state` | domains:desktop; core_fallback; universal | auto_allowed (unclassified) | no | — | unknown |
| 58 | `get_session_cost` | `native.system` | native | `get_session_cost` | domains:system | auto_allowed (unclassified) | no | — | unknown |
| 59 | `get_system_volume` | `native.system` | native | `get_system_volume` | domains:audio; core_fallback; universal; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 60 | `get_task_result` | `native.agent` | native | `get_task_result` | domains:agents | auto_allowed (unclassified) | no | — | unknown |
| 61 | `get_task_status` | `native.background_tools` | native | `get_task_status` | domains:agents | auto_allowed (unclassified) | no | Overlap: check_task (background_tools.py) | unknown |
| 62 | `get_weather` | `native.weather` | native | `get_weather` | domains:web; core_fallback; agents:manager,researcher | auto_allowed (unclassified) | yes | — | unknown |
| 63 | `git_diff` | `native.dev_tools` | native | `git_diff` | domains:files; agents:coding | auto_allowed (unclassified) | no | Provider candidate: mcp-win-stdio git tools | unknown |
| 64 | `git_status` | `native.dev_tools` | native | `git_status` | domains:files; agents:coding | auto_allowed (unclassified) | no | Provider candidate: mcp-win-stdio git tools | unknown |
| 65 | `grep_search` | `native.dev_tools` | native | `grep_search` | domains:files; agents:coding | auto_allowed (unclassified) | no | Overlap: search_codebase (dev_tools.py) | unknown |
| 66 | `hide_raphael_window` | `native.ui` | native | `hide_raphael_window` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 67 | `import_tool` | `native.system` | native | `import_tool` | domains:agents | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 68 | `index_codebase` | `native.dev_tools` | native | `index_codebase` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 69 | `key_is_pressed` | `native.ui` | native | `key_is_pressed` | domains:desktop | auto_allowed (unclassified) | yes | — | unknown |
| 70 | `launch_app` | `native.system` | native | `launch_app` | domains:desktop; core_fallback; agents:desktop; prompt_ref | special_case (`_evaluate_launch`: blocked on empty/metachars, else safe) | no | — | unknown |
| 71 | `learn_from_feedback` | `native.memory` | native | `learn_from_feedback` | domains:memory; agents:librarian | auto_allowed (unclassified) | no | — | unknown |
| 72 | `like_current_song` | `native.music_player_tools` | native | `like_current_song` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 73 | `list_agents` | `native.delegation` | native | `list_agents` | domains:agents; agents:analytics,browser,coding,desktop,librarian,manager,researcher,tool_manager; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 74 | `list_background_tasks` | `native.background_tools` | native | `list_background_tasks` | domains:agents | auto_allowed (unclassified) | no | Overlap: list_tasks (background_tools.py) | unknown |
| 75 | `list_directory` | `native.files` | native | `list_directory` | domains:files; agents:coding; prompt_ref | auto_allowed (unclassified) | no | Overlap: tree_directory (dev_tools.py) | unknown |
| 76 | `list_goals` | `native.goals` | native | `list_goals` | domains:memory | auto_allowed (unclassified) | yes | — | unknown |
| 77 | `list_knowledge_files` | `native.knowledge` | native | `list_knowledge_files` | domains:memory; agents:coding; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 78 | `list_liked_songs` | `native.music_player_tools` | native | `list_liked_songs` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 79 | `list_local_songs` | `native.music_player_tools` | native | `list_local_songs` | domains:music; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 80 | `list_marketplace` | `native.system` | native | `list_marketplace` | domains:agents | auto_allowed (unclassified) | no | — | unknown |
| 81 | `list_memories` | `native.memory` | native | `list_memories` | domains:memory; core_fallback; agents:librarian; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 82 | `list_playlists` | `native.music_player_tools` | native | `list_playlists` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 83 | `list_tasks` | `native.delegation` | native | `list_tasks` | domains:agents; core_fallback; prompt_ref | auto_allowed (unclassified) | yes | Overlap: list_background_tasks (background_tools.py) | unknown |
| 84 | `list_workflows` | `native.delegation` | native | `list_workflows` | domains:agents | auto_allowed (unclassified) | yes | — | unknown |
| 85 | `monitor_get_dpi` | `native.ui` | native | `monitor_get_dpi` | domains:desktop | auto_allowed (unclassified) | yes | — | unknown |
| 86 | `next_song` | `native.music_player_tools` | native | `next_song` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 87 | `num_lock_state` | `native.ui` | native | `num_lock_state` | domains:desktop | auto_allowed (unclassified) | yes | — | unknown |
| 88 | `open_url` | `native.system` | native | `open_url` | domains:web; core_fallback; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 89 | `pause_music` | `native.music_player_tools` | native | `pause_music` | domains:music; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 90 | `play_audio_file` | `native.audio` | native | `play_audio_file` | domains:audio | auto_allowed (unclassified) | no | — | unknown |
| 91 | `play_liked_songs` | `native.music_player_tools` | native | `play_liked_songs` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 92 | `play_playlist` | `native.music_player_tools` | native | `play_playlist` | domains:music; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 93 | `play_song` | `native.music_player_tools` | native | `play_song` (COLLISION) | domains:music; core_fallback; prompt_ref | auto_allowed (unclassified) | no | COLLISION: callable in both music.py and music_player_tools.py; music_player_tools overwrites music in _TOOL_MAP | unknown |
| 94 | `power_hibernate` | `native.power` | native | `power_hibernate` | domains:power | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 95 | `power_lock` | `native.power` | native | `power_lock` | domains:power | auto_allowed (unclassified) | no | — | unknown |
| 96 | `power_reboot` | `native.power` | native | `power_reboot` | domains:power | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 97 | `power_shutdown` | `native.power` | native | `power_shutdown` | domains:power | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 98 | `power_sleep` | `native.power` | native | `power_sleep` | domains:power | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 99 | `previous_song` | `native.music_player_tools` | native | `previous_song` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 100 | `process_file` | `native.files` | native | `process_file` | domains:files; agents:coding,manager,tool_manager; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 101 | `process_kill` | `native.system` | native | `process_kill` | domains:system | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 102 | `process_wait` | `native.system` | native | `process_wait` | domains:system | auto_allowed (unclassified) | no | — | unknown |
| 103 | `query_json` | `native.dev_tools` | native | `query_json` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 104 | `read_clipboard` | `native.clipboard` | native | `read_clipboard` | domains:files; agents:coding | auto_allowed (unclassified) | yes | — | unknown |
| 105 | `read_file` | `native.files` | native | `read_file` | domains:files; core_fallback; agents:coding,tool_manager; prompt_ref | auto_allowed (unclassified) | yes | Overlap: view_file / read_file_range (dev_tools.py) | unknown |
| 106 | `read_file_range` | `native.dev_tools` | native | `read_file_range` | domains:files; agents:coding | auto_allowed (unclassified) | no | Overlap: view_file (dev_tools.py), read_file (files.py) | unknown |
| 107 | `read_inbox` | `native.email` | native | `read_inbox` | domains:email; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 108 | `read_knowledge_file` | `native.knowledge` | native | `read_knowledge_file` | domains:memory; agents:coding; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 109 | `recall_memory` | `native.memory` | native | `recall_memory` | domains:memory; core_fallback; agents:librarian,manager,tool_manager; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 110 | `recycle_bin_empty` | `native.files` | native | `recycle_bin_empty` | domains:files | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 111 | `recycle_bin_get` | `native.files` | native | `recycle_bin_get` | domains:files | auto_allowed (unclassified) | yes | — | unknown |
| 112 | `remove_from_library` | `native.music_player_tools` | native | `remove_from_library` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 113 | `render_playground_chart` | `native.playground_tools` | native | `render_playground_chart` | domains:files; core_fallback; agents:analytics | auto_allowed (unclassified) | no | Overlap: generate_chart (chart.py) | unknown |
| 114 | `render_playground_diagram` | `native.playground_tools` | native | `render_playground_diagram` | domains:files; core_fallback | auto_allowed (unclassified) | no | — | unknown |
| 115 | `render_playground_html` | `native.playground_tools` | native | `render_playground_html` | domains:files; core_fallback; agents:analytics | auto_allowed (unclassified) | no | — | unknown |
| 116 | `replace_file_content` | `native.files` | native | `replace_file_content` | domains:files; agents:coding | auto_allowed (unclassified) | no | Overlap: edit_file (files.py) | unknown |
| 117 | `resume_music` | `native.music_player_tools` | native | `resume_music` | domains:music; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 118 | `run_command` | `native.system` | native | `run_command` | domains:desktop; core_fallback; agents:coding,manager,tool_manager; prompt_ref | special_case (`_evaluate_command`: blocked on destructive/sensitive regex, else safe) | no | Provider candidate: mcp-win-stdio shell/process pool | unknown |
| 119 | `run_in_background` | `native.background_tools` | native | `run_in_background` | domains:agents; prompt_ref | auto_allowed (unclassified) | no | Overlap: delegate_background (delegation.py) | unknown |
| 120 | `run_linter` | `native.dev_tools` | native | `run_linter` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 121 | `run_tests` | `native.dev_tools` | native | `run_tests` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 122 | `save_memory` | `native.memory` | native | `save_memory` | domains:memory; core_fallback; agents:librarian,manager,tool_manager; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 123 | `save_output` | `native.files` | native | `save_output` | domains:files; core_fallback; universal; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 124 | `save_playlist` | `native.music_player_tools` | native | `save_playlist` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 125 | `save_song` | `native.music` | native | `save_song` | domains:music; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 126 | `scan_local_library` | `native.music_player_tools` | native | `scan_local_library` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 127 | `scan_secrets` | `native.dev_tools` | native | `scan_secrets` | domains:files; agents:coding | auto_allowed (unclassified) | no | — | unknown |
| 128 | `search_codebase` | `native.dev_tools` | native | `search_codebase` | domains:files; agents:coding | auto_allowed (unclassified) | no | Overlap: grep_search (dev_tools.py) | unknown |
| 129 | `search_emails` | `native.email` | native | `search_emails` | domains:email; prompt_ref | auto_allowed (unclassified) | yes | — | unknown |
| 130 | `search_online` | `native.music_player_tools` | native | `search_online` | domains:web; prompt_ref | auto_allowed (unclassified) | no | Overlap: web_search (web.py) — verify music-specific provider before pruning | unknown |
| 131 | `seek_music` | `native.music_player_tools` | native | `seek_music` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 132 | `send_email` | `native.email` | native | `send_email` | domains:email; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 133 | `service_list` | `native.system` | native | `service_list` | domains:system | auto_allowed (unclassified) | yes | — | unknown |
| 134 | `service_start` | `native.system` | native | `service_start` | domains:system | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 135 | `service_stop` | `native.system` | native | `service_stop` | domains:system | confirm_required (`HIGH_IMPACT_TOOLS`) | no | — | unknown |
| 136 | `set_brightness` | `native.ui` | native | `set_brightness` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 137 | `set_music_volume` | `native.music_player_tools` | native | `set_music_volume` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 138 | `set_repeat_mode` | `native.music_player_tools` | native | `set_repeat_mode` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 139 | `set_shuffle` | `native.music_player_tools` | native | `set_shuffle` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 140 | `set_system_volume` | `native.system` | native | `set_system_volume` | domains:audio; core_fallback; universal; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 141 | `show_capability_graph` | `native.system` | native | `show_capability_graph` | domains:agents; agents:tool_manager | auto_allowed (unclassified) | no | — | unknown |
| 142 | `show_queue` | `native.music_player_tools` | native | `show_queue` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 143 | `show_raphael_window` | `native.ui` | native | `show_raphael_window` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 144 | `show_recently_played` | `native.music_player_tools` | native | `show_recently_played` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 145 | `show_toast` | `native.power` | native | `show_toast` | domains:power | auto_allowed (unclassified) | no | — | unknown |
| 146 | `spawn_agent` | `native.agent` | native | `spawn_agent` | domains:agents; core_fallback; prompt_ref | auto_allowed (unclassified) | no | Overlap: delegate_to_agent / delegate_background / run_in_background | unknown |
| 147 | `speak` | `native.tts` | native | `speak` | core_fallback; universal | auto_allowed (unclassified) | no | — | unknown |
| 148 | `stop_audio` | `native.audio` | native | `stop_audio` | domains:audio | auto_allowed (unclassified) | no | — | unknown |
| 149 | `stop_music` | `native.music_player_tools` | native | `stop_music` | domains:music; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 150 | `stream_playlist` | `native.music_player_tools` | native | `stream_playlist` | domains:music; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 151 | `stream_song` | `native.music_player_tools` | native | `stream_song` | domains:music; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 152 | `tree_directory` | `native.dev_tools` | native | `tree_directory` | domains:files; agents:coding | auto_allowed (unclassified) | no | Overlap: list_directory (files.py) | unknown |
| 153 | `tts_list_voices` | `native.tts` | native | `tts_list_voices` | core_fallback | auto_allowed (unclassified) | no | — | unknown |
| 154 | `tts_set_voice` | `native.tts` | native | `tts_set_voice` | core_fallback | auto_allowed (unclassified) | no | — | unknown |
| 155 | `ui_click` | `native.ui` | native | `ui_click` | domains:desktop; agents:desktop; prompt_ref | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP / screen-use | unknown |
| 156 | `ui_close_window` | `native.ui` | native | `ui_close_window` | domains:desktop; agents:desktop; prompt_ref | auto_allowed (unclassified) | no | — | unknown |
| 157 | `ui_double_click` | `native.ui` | native | `ui_double_click` | domains:desktop | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP / screen-use | unknown |
| 158 | `ui_drag` | `native.ui` | native | `ui_drag` | domains:desktop; prompt_ref | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP / screen-use | unknown |
| 159 | `ui_enum_windows` | `native.ui` | native | `ui_enum_windows` | domains:desktop; agents:desktop; prompt_ref | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP | unknown |
| 160 | `ui_focus_window` | `native.ui` | native | `ui_focus_window` | domains:desktop; agents:desktop; prompt_ref | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP | unknown |
| 161 | `ui_get_explorer_selection` | `native.ui` | native | `ui_get_explorer_selection` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 162 | `ui_get_monitors` | `native.ui` | native | `ui_get_monitors` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 163 | `ui_get_mouse_position` | `native.ui` | native | `ui_get_mouse_position` | domains:desktop; agents:desktop | auto_allowed (unclassified) | no | — | unknown |
| 164 | `ui_get_screen_size` | `native.ui` | native | `ui_get_screen_size` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 165 | `ui_get_system_state` | `native.ui` | native | `ui_get_system_state` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 166 | `ui_get_window_rect` | `native.ui` | native | `ui_get_window_rect` | domains:desktop; agents:desktop | auto_allowed (unclassified) | no | — | unknown |
| 167 | `ui_hide_window` | `native.ui` | native | `ui_hide_window` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 168 | `ui_hotkey` | `native.ui` | native | `ui_hotkey` | domains:desktop; agents:desktop; prompt_ref | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP | unknown |
| 169 | `ui_maximize_window` | `native.ui` | native | `ui_maximize_window` | domains:desktop; agents:desktop | auto_allowed (unclassified) | no | — | unknown |
| 170 | `ui_minimize_window` | `native.ui` | native | `ui_minimize_window` | domains:desktop; agents:desktop | auto_allowed (unclassified) | no | — | unknown |
| 171 | `ui_mouse_down` | `native.ui` | native | `ui_mouse_down` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 172 | `ui_mouse_up` | `native.ui` | native | `ui_mouse_up` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 173 | `ui_move_relative` | `native.ui` | native | `ui_move_relative` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 174 | `ui_move_window` | `native.ui` | native | `ui_move_window` | domains:desktop; agents:desktop | auto_allowed (unclassified) | no | — | unknown |
| 175 | `ui_press_key` | `native.ui` | native | `ui_press_key` | domains:desktop; agents:desktop; prompt_ref | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP | unknown |
| 176 | `ui_resize_window` | `native.ui` | native | `ui_resize_window` | domains:desktop; agents:desktop | auto_allowed (unclassified) | no | — | unknown |
| 177 | `ui_scroll` | `native.ui` | native | `ui_scroll` | domains:desktop | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP | unknown |
| 178 | `ui_scroll_at` | `native.ui` | native | `ui_scroll_at` | domains:desktop | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP | unknown |
| 179 | `ui_set_always_on_top` | `native.ui` | native | `ui_set_always_on_top` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 180 | `ui_set_window_opacity` | `native.ui` | native | `ui_set_window_opacity` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 181 | `ui_show_window` | `native.ui` | native | `ui_show_window` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 182 | `ui_smooth_move` | `native.ui` | native | `ui_smooth_move` | domains:desktop | auto_allowed (unclassified) | no | — | unknown |
| 183 | `ui_type_text` | `native.ui` | native | `ui_type_text` | domains:desktop; agents:desktop; prompt_ref | auto_allowed (unclassified) | no | Provider candidate: Windows-MCP | unknown |
| 184 | `unlike_current_song` | `native.music_player_tools` | native | `unlike_current_song` | domains:music | auto_allowed (unclassified) | no | — | unknown |
| 185 | `update_goal` | `native.goals` | native | `update_goal` | domains:memory | auto_allowed (unclassified) | no | — | unknown |
| 186 | `view_file` | `native.files` | native | `view_file` | domains:files; agents:coding | auto_allowed (unclassified) | no | Overlap: read_file (files.py), read_file_range (dev_tools.py) | unknown |
| 187 | `web_fetch` | `native.web_fetch` | native | `web_fetch` | domains:web; core_fallback; agents:browser,coding,manager,researcher,tool_manager; prompt_ref | auto_allowed (unclassified) | yes | Overlap: web_fetch_multi (web_fetch.py) | unknown |
| 188 | `web_fetch_multi` | `native.web_fetch` | native | `web_fetch_multi` | domains:web | auto_allowed (unclassified) | yes | Overlap: web_fetch (web_fetch.py) | unknown |
| 189 | `web_search` | `native.web` | native | `web_search` | domains:web; core_fallback; agents:browser,coding,manager,researcher,tool_manager; prompt_ref | auto_allowed (unclassified) | yes | Overlap: search_online (music_player_tools.py) | unknown |
| 190 | `write_file` | `native.files` | native | `write_file` | domains:files; core_fallback; agents:coding,tool_manager; prompt_ref | auto_allowed (unclassified) | no | Overlap: mcp-win-stdio file tools | unknown |

## Telemetry Needed to Confirm Unused Tools (Before Phase 6 Pruning)

Existing in-repo tracking is insufficient to prove a tool is unused:
- `ToolOrchestrator.track_tool_execution()` (`orchestrator/tool_orchestrator.py:411`) is defined but never called.
- `ToolExecutor.observe_tool()` (`orchestrator/core.py:1069`) only keeps in-memory per-session latency stats.
- `BaseAgent._record_outcome()` (`agents/base_agent.py:139`) records `self.available_tools` (the whole allowlist) for 6 specialized agents rather than the tools actually invoked.

To safely prune tools in Phase 6, collect **redacted, persisted tool-call counts** (no arguments, prompts, or file/message contents) with the following fields:
1. `tool_name` (exact schema name, including `mcp_*` tools)
2. `caller_surface` (`orchestrator`, `personal`, `<specialized_agent>`, `raphael_mcp_server`, `workflow`/`task_executor`)
3. `provider_kind` (`native`, `generated`, `mcp:<server_name>`)
4. `outcome` (`success`, `error`, `blocked_policy`, `denied_confirmation`, `unknown_tool`)
5. `timestamp_utc` (daily bucket or event timestamp) and `duration_ms`
6. Retention window: at least 2–4 weeks of representative desktop, coding, voice, and MCP workflows before marking a zero-count tool for deprecation.

### Implemented Recorder Storage & Clearing
- **Implementation:** `orchestrator/tool_usage.py` (wired into `ToolExecutor.execute()` in `orchestrator/core.py` and `RaphaelToolsMCP.handle_call_tool()` in `raphael_mcp_server.py`).
- **Location:** `<DATA_DIR>/tool_usage.db` (defaults to `data/tool_usage.db` via `config.DATA_DIR`), table `tool_usage` (`tool_name`, `caller_surface`, `provider_kind`, `outcome`, `duration_ms`, `timestamp_utc`). Never stores arguments, results, prompts, or content; all telemetry failures are non-fatal.
- **Outcomes:** `success`, `cache_hit`, `denied`, `failed`, `unknown_outcome`.
- **Inspect / Clear:** Call `orchestrator.tool_usage.get_tool_usage_summary()` to inspect counts, or `orchestrator.tool_usage.clear_tool_usage()` (or delete `data/tool_usage.db`) to clear all records.
