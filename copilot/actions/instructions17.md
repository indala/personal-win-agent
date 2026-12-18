# Instructions 17: Capture & Inject MWS Handshake Instructions Only When MWS Is Installed/Connected + Prioritize Built-In Tools

## Goal
1. Make **Raphael's built-in tools first priority**, treating **MWS MCP as an optional extra capability**.
2. **Never mention MWS MCP in the system prompt unless MWS is actually installed/connected** (i.e., `mcp_mws_*` tools are registered / MWS server initialized).
3. **Capture the `instructions` string returned by MWS during the MCP `initialize()` handshake** and inject it into the system prompt when MWS is active.

---

## Tasks

### 1. Capture MCP Handshake `instructions` (`orchestrator/mcp/client.py`, `orchestrator/mcp/mcp_tools.py`)
- In `orchestrator/mcp/client.py::MCPServerConnection`:
  - Add `self.server_instructions: str = ""` in `__init__()` and reset it in `_cleanup_unlocked()`.
  - In `_initialize_unlocked()`, capture:
    ```python
    init_result = await self._session.initialize()
    self.server_instructions = (getattr(init_result, "instructions", None) or "").strip()
    ```
- In `orchestrator/mcp/mcp_tools.py::MCPManager` (and a module-level helper e.g. `get_mcp_server_instructions() -> str` in `orchestrator/mcp/mcp_tools.py` or `orchestrator/tools/__init__.py`):
  - Return the combined `server_instructions` from active/initialized MWS connections (or `""` if MWS is not installed/connected).
  - Optionally persist `server_instructions` alongside the MWS disk schema cache so it stays consistent with cached MWS schemas, while returning `""` whenever MWS is disabled or unconfigured.

### 2. Gate All MWS Prompt Text on Active MWS Availability (`orchestrator/prompt_builder.py`, `orchestrator/core.py`)
- In `orchestrator/prompt_builder.py`:
  - In `_build_tool_policies_section()`:
    - Check whether MWS tools (`any(name.startswith("mcp_mws_") for name in get_tool_map())`) or `mws_instructions` are present.
    - **If MWS is NOT installed/registered:** emit **zero** mention of MWS anywhere in the system prompt (do not mention MWS server-listing tools, MWS catalog, or MWS gateway).
    - **If MWS IS installed/registered:**
      - Include the concise priority rule:
        `"TOOL PRIORITY: Always prefer Raphael's built-in local tools first (desktop/UI, web_search, web_fetch, get_weather, memory, goals, etc.). MWS MCP is an optional extra capability for tasks not covered by built-in tools."`
      - Include the inventory rule (`"For tool-inventory questions, answer from the tool schemas already supplied in this request without calling MWS server-listing tools or refreshing the MWS catalog."`).
  - Add an optional `mws_instructions: str = ""` parameter to `SystemPromptBuilder.build(...)` (and a helper e.g. `_build_mws_section(mws_instructions)`):
    - When `mws_instructions.strip()` is non-empty (and MWS is active), include:
      `=== MWS MCP INSTRUCTIONS (OPTIONAL EXTRA CAPABILITIES) ===\n<mws_instructions>`
    - When empty / MWS not installed, omit the section completely.
- In `orchestrator/core.py::_get_system_prompt()`:
  - Fetch `mws_instructions` from `MCPManager` / helper only when MWS is active/registered and pass it into the system prompt (keeping it in the static/session prefix before dynamic date/time/memory so prompt caching stays intact).

### 3. Add Regression Tests & Verify
- Create `tests/test_instructions17_regression.py` covering:
  1. `MCPServerConnection._initialize_unlocked()` captures `init_result.instructions` onto `self.server_instructions` (mocked `ClientSession.initialize()`).
  2. When MWS is **not** registered/connected, `SystemPromptBuilder.build()` contains **zero** occurrences of `"MWS"` / `"mcp_mws"`.
  3. When MWS **is** registered/connected with `mws_instructions`, `SystemPromptBuilder.build()` includes the built-in-first priority rule AND the captured MWS handshake instructions.
- Run:
  - `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
  - `uv run --no-sync python -m compileall -q modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py`
  - `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
  - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/test_instructions17_regression.py tests/test_mws_only_mcp.py tests/test_orchestrator.py tests/test_prompt_caching.py -q --tb=short`
  - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short`

---

## Output Requirement
Write your complete summary of changes, modified files, and exact verification results to:
`e:\mohan\raphael\copilot\results\results17.md`
