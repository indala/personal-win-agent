# Instructions 16: Remove Deprecated `raphael_app`/`skills`, Re-Register Raphael Built-In Tools, and Remove Redundant MWS Prompt Instructions

## Background
1. `raphael_app/` is a legacy CLI wrapper superseded by `raphael/`, and `skills/` has zero runtime imports (superseded by dynamic agents / MWS).
2. `web_search`, `web_fetch`, `web_fetch_multi`, `get_weather`, `browser_control`, and Raphael's personal memory/goals/playground/music built-in tools exist in `orchestrator/tools/native/` and `actions/`, but were excluded from `orchestrator/tools/__init__.py::_NATIVE_MODULE_NAMES`.
3. `orchestrator/prompt_builder.py` currently duplicates MWS usage instructions (`GENERAL CAPABILITIES`, `CAPABILITY ROUTING`, `FILES AND KNOWLEDGE`) that MWS already delivers during the MCP `initialize` handshake—and wrongly tells the LLM to use MWS for web research instead of Raphael's built-in `web_search` / `web_fetch`.

---

## Tasks

### 1. Remove Deprecated Directories & Dead References (`raphael_app/`, `skills/`)
- Delete `raphael_app/` (legacy wrapper superseded by `raphael/`).
- Delete `skills/` (zero runtime imports).
- Remove `"raphael_app"` and `"skills"` from `[tool.maturin] python-packages` in `pyproject.toml`.
- Remove `skills` from `compileall` in `.github/workflows/ci.yml` (and check `docs/architecture.md` / other files for any remaining references to `raphael_app` or `skills`).
- Update `tests/test_instructions9_regression.py` to remove the `skills.task_executor` test (since `skills/` is removed).

### 2. Re-Register Raphael's Built-In Tools (`orchestrator/tools/__init__.py`, `orchestrator/tool_orchestrator.py`)
- Keep workspace file/dev/shell tools (`files`, `dev_tools`, `run_command`, `env_get`, `env_set`) retired locally in favor of MWS (preserving `tests/test_raphael_mcp_gateway.py` expectations).
- Re-enable Raphael's built-in assistant/desktop modules in `orchestrator/tools/__init__.py::_NATIVE_MODULE_NAMES`:
  - `"web"` (`web_search`)
  - `"web_fetch"` (`web_fetch`, `web_fetch_multi`)
  - `"weather"` (`get_weather`)
  - `"browser"` (`browser_control`)
  - `"memory"` (`list_memories`, `save_memory`, `recall_memory`, `learn_from_feedback`, `flush_memory`, `delete_memory_entry`)
  - `"goals"` (`create_goal`, `list_goals`, `update_goal`, `archive_goal`)
  - `"playground_tools"` (`render_playground_chart`, `render_playground_diagram`, `render_playground_html`, `clear_playground`)
  - `"chart"` (`generate_chart`)
  - `"music_player_tools"` / `"music"` (verify schemas load cleanly with valid descriptions and no missing callables)
- Update `orchestrator/tool_orchestrator.py` (`DOMAIN_TOOL_MAP` and `CORE_FALLBACK_TOOLS`) so every newly registered built-in tool is reachable in its appropriate domain (and `audit_tool_registry()` reports **0 warnings**: no unreachable tools, no phantom tools, no weak descriptions `< MIN_DESCRIPTION_LENGTH`).
- Update `SystemPromptBuilder._TOOL_GUIDE` in `orchestrator/prompt_builder.py` to include the built-in Web/Weather/Memory/Goals/Media tools as appropriate.
- Update `tests/test_orchestrator.py` (`retired_local_tools` test) so it no longer asserts that `web_search` / `get_weather` (or other re-enabled built-ins) are retired, while still asserting workspace file/dev tools remain retired locally.

### 3. Remove Redundant MWS Handshake Instructions from `orchestrator/prompt_builder.py`
- Since MWS already supplies its own server `instructions` during the MCP `initialize` handshake, remove the redundant/conflicting MWS prose from `orchestrator/prompt_builder.py`:
  - In `_build_tool_policies_section()`, remove the `"GENERAL CAPABILITIES: Use MWS for code, files, web research..."` paragraph (keep the dynamic `_build_tool_guide()`, the `WINDOWS:` rules, and `"If user asks NOT to use a tool, respect it and use alternatives."`; optionally keep the concise 1-line tool-inventory rule: `"For tool-inventory questions, answer from the tool schemas already supplied in this request."`).
  - Remove `_build_delegation_section()` (`=== CAPABILITY ROUTING ===` duplicating MWS routing) and remove its call in `SystemPromptBuilder.build()` and `orchestrator/core.py`.
  - Simplify `_build_output_and_knowledge_section()` (`=== FILES AND KNOWLEDGE ===`) so it only states `"Raphael stores desktop captures under '<screenshot_dir>'."` without duplicating MWS workspace/file/knowledge routing.

### 4. Verify
- Run:
  - `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
  - `uv run --no-sync python -m compileall -q modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py`
  - `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
  - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short`

---

## Output Requirement
Write your complete summary of changes, deleted files, registered tool count, and exact verification results to:
`e:\mohan\raphael\copilot\results\results16.md`
