# Instructions 13: Fix `audit_tool_registry()` Failure, Eliminate Qt UI-Thread Hangs, and Adopt MWS-Style Process & Schema Caching

## Background
1. `python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"` currently fails with:
   `PROMPT REFERENCES UNREGISTERED TOOL: 'mcp_mws_list_servers' appears in the system prompt but is not registered.`
2. Raphael's UI still hangs during startup, Settings endpoint tests, and Reload because synchronous COM, network, and subprocess work runs on the Qt main thread.
3. By contrast, `E:\mohan\mcp-win-stdio` (`mws`) stays fast and leak-free by caching tool schemas on disk/in-memory, spawning/reaping subprocesses off the critical path, and binding Windows child processes to a Win32 Job Object (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`).

---

## Tasks

### 1. Fix `audit_tool_registry()` Prompt Reference (`orchestrator/prompt_builder.py`)
- In `orchestrator/prompt_builder.py` (line ~206, `_build_tool_policies_section()`), rephrase:
  `"do not call mcp_mws_list_servers or refresh the MWS catalog just to list tools."`
  to avoid hardcoding the dynamic MCP tool name `mcp_mws_list_servers` in static prompt prose (for example: `"do not call MWS server-listing tools or refresh the MWS catalog just to list tools."`, matching line ~202's `"the gateway's search or server-discovery functions"`).
- Note: `_build_tool_guide()` already includes `mcp_mws_list_servers` dynamically when MCP is registered.
- Verify `python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"` passes with zero warnings.

### 2. Move Blocking Operations Off the Qt Main Thread
- **`controller/raphael_controller.py::_on_reload()`:**
  - Do **not** run `reset_mcp_tools()`, `get_tool_schemas()`, `LLMClient()`, or `_start_vad()` synchronously on the Qt main thread.
  - Run the heavy reload work in a background worker thread (protected by `_reload_debouncer` and a reload-in-progress guard), and apply the resulting state/objects back on the main thread via a Qt signal (`QTimer.singleShot(0, ...)` / `Signal`).
  - Keep the UI responsive throughout reload.
- **`controller/raphael_controller.py::_init_phase2()`:**
  - Move blocking Windows Core Audio COM calls (`detect_physical_speaker()` and `get_audio_state()`) into a background startup thread (remembering explicit `CoInitialize`/`CoUninitialize` on that worker thread), and emit/post the audio state back to the Qt main thread to update `state` and `self.ui.set_audio_state(...)`.
- **`ui/settings_dialog.py::_run_test()`:**
  - Run `ping_endpoint(...)` in a background worker thread / `QThread` instead of blocking the dialog's UI thread after `QApplication.processEvents()`, then marshal the result back to the UI thread to re-enable `_save_btn` and show the result dialog.

### 3. MWS-Style Disk Schema Cache for Fast Startup & Reload (`orchestrator/mcp/mcp_tools.py` or `orchestrator/tools/`)
- Cache the last-known `mws` tool schemas to disk (e.g., under `data/` or user cache dir, atomic JSON write) + in-memory cache so:
  - `get_cached_tool_schemas()` / startup can supply cached `mws` schemas immediately without blocking on a cold MCP stdio handshake when a fresh cache exists, while live `MCPManager` initialization/refresh updates the cache asynchronously in the background.
  - Keep `get_cached_tool_schemas()` safe when no cache exists yet (returns local schemas only).

### 4. Win32 Job Object Child Process Cleanup (`orchestrator/mcp/client.py` and `modules/stt_backends/isolated.py`)
- Add a small shared Windows helper (e.g., `orchestrator/win32_job.py` or `modules/win32_job.py`, no-op on non-Windows) using `CreateJobObjectW`, `SetInformationJobObject` (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`), and `AssignProcessToJobObject` (matching `E:\mohan\mcp-win-stdio\src\mcp_win_stdio\core\hub\win32_job.py`).
- Assign Raphael's spawned MCP child processes and isolated SAPI STT child process to the Job Object so parent crashes, reloads, or exits never leave orphaned/wedged child processes.

### 5. Regression Tests & Verification
- Create `tests/test_instructions13_regression.py` covering:
  1. `audit_tool_registry()` passes with 0 warnings even when MCP is not initialized.
  2. `_on_reload()` offloads MCP/LLM reload off the calling/UI thread (non-blocking).
  3. `_init_phase2()` offloads audio COM detection off the calling/UI thread.
  4. `SettingsDialog` endpoint test runs `ping_endpoint()` off the UI thread.
  5. MWS schema disk cache round-trip (save, load, invalidation/update).
  6. Win32 Job Object helper safe no-op on non-Windows and mocked Win32 assignment path.
- Run:
  - `ruff check --select E9,F63,F7,F82,B023 .`
  - `python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py`
  - `python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
  - `$env:PYTHONUTF8='1'; python -m pytest tests/ -q --tb=short`

---

## Output Requirement
Write your complete summary of changes, modified files, and exact verification results to:
`e:\mohan\raphael\copilot\results\results13.md`
