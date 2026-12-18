# Instructions 21: Clean Up MWS MCP Gateway Settings UI (`ui/settings_dialog.py`)

Clean up the **MWS MCP Gateway** section in `ui/settings_dialog.py` so it reflects `AGENT_NAME` / PAI and hides installer clutter when `mcp-win-stdio` (`mws`) is already detected.

---

## 1. Update Copy & Branding (`ui/settings_dialog.py`)
- In the `"MWS MCP Gateway"` section (`desc` label around line 2065):
  - Replace hardcoded `"Raphael"` with `agent_name = str(getattr(config, "AGENT_NAME", "PAI") or "PAI").strip()`.
  - Update the description to accurately reflect built-in tools + optional MWS:
    `f"{agent_name} includes built-in Windows desktop, web, memory, and goal tools. Connect the optional MWS gateway (mcp-win-stdio) for coding, files, databases, documents, spreadsheets, Git, SSH, and terminal capabilities."`

## 2. Clearer MWS Detection & Button Labels
- In `_refresh_mws_status()` (around line 2136):
  - When MWS is configured or detected via `_detect_mws_runtime()`, show the detected/configured command clearly in `_mws_status` (e.g. `f"MWS gateway ready ({command}). Installed child packages determine available capabilities."` or `"MWS gateway detected and enabled..."`).
  - Update `_mws_install_btn` text dynamically:
    - `"Update MWS"` when MWS is already configured/detected.
    - `"Install MWS Full Suite"` when MWS is not detected.
  - Keep `_add_mws_btn` (`"Configure MWS"`) for optional manual command/args/env overrides.

## 3. Hide Idle Installer Clutter Until Needed
- By default on init (when no installation is running), hide:
  - `self._mws_process_lbl.setVisible(False)`
  - `self._mws_cancel_btn.setVisible(False)`
  - `self._mws_output.setVisible(False)`
- In `_on_install_mws()`:
  - Make `self._mws_process_lbl`, `self._mws_cancel_btn`, and `self._mws_output` visible (`setVisible(True)`) before starting `_MwsInstallWorker`.
- In `_on_mws_worker_finished()` / `cancel_install()`:
  - Re-enable `_mws_install_btn`, disable `_mws_cancel_btn`, and keep `_mws_output` visible so the user can inspect the install/error log for that session.

## 4. Regression Tests & Verification
1. Check existing MCP settings UI tests (e.g., `tests/test_mcp_phase5.py` or other tests referencing `_mws_install_btn`, `_mws_cancel_btn`, `_mws_output`, `_mws_status`) and update any brittle label assertions if needed, or add focused assertions in `tests/test_instructions21_regression.py` verifying:
   - MWS description uses `config.AGENT_NAME` instead of hardcoded `"Raphael"`.
   - `_mws_output`, `_mws_process_lbl`, and `_mws_cancel_btn` start hidden (`isHidden()` / `not isVisibleTo(...)`) and become visible when `_on_install_mws()` runs.
   - `_mws_install_btn` shows `"Update MWS"` when MWS is detected/configured and `"Install MWS Full Suite"` when not detected.
2. Run the full verification suite:
   - `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
   - `uv run --no-sync python -m compileall -q personal_win_agent modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py`
   - `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
   - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short`

When finished, write a concise summary of all changes, files modified, and exact verification outputs to `e:\mohan\raphael\copilot\results\results21.md`.
