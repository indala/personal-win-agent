# Instructions 22: Desktop Identity UI & Startup Sync (`DesktopIdentity`)

Wire `get_desktop_identity()` / `set_desktop_identity()` (`agents/registry.py`) into startup (`main.py`), `SettingsDialog` (`ui/settings_dialog.py`), and live UI title refreshes so users can name and rename their main desktop assistant both during initial setup and anytime in Settings.

---

## 1. Startup Sync (`main.py` & `agents/registry.py`)
- Add a clean helper (e.g., `sync_desktop_identity_to_config()` in `agents/registry.py` or `config.py`):
  - Calls `get_desktop_identity()` and updates `config.AGENT_NAME` (if non-empty) and ensures `config.STT_WAKE_WORDS` includes the active `wake_word` / `agent_name.lower()` when customized.
- In `main.py`:
  - Call `sync_desktop_identity_to_config()` during startup **before** the initial `SettingsDialog` / `RaphaelUI()` creation, and again after `_apply_settings(config)` when first-run setup completes.
  - Clean up the two remaining hardcoded strings in `main.py`:
    - Line ~257: `~/.raphael/settings.toml` -> `~/.pai/settings.toml`
    - Line ~289: `"to use Raphael. Exiting."` -> `f"to use {getattr(config, 'AGENT_NAME', 'PAI')}. Exiting."`

## 2. Settings UI — `GeneralTab` (`ui/settings_dialog.py`)
- At the top of `GeneralTab` (around line 1759), add an **"Assistant Identity"** section (`_make_section("Assistant Identity", self.container)`):
  - **Assistant Name** (`QLineEdit`, pre-filled from `get_desktop_identity().agent_name` or `getattr(config, "AGENT_NAME", "Raphael")`).
  - **Wake Word** (`QLineEdit`, optional; placeholder `"Defaults to assistant name (lowercase)"`, pre-filled from `get_desktop_identity().wake_word` if set).
- When `SettingsDialog` saves settings:
  - Validate that Assistant Name is non-empty (falling back to `"PAI"` or current `config.AGENT_NAME` if blank).
  - Call `set_desktop_identity(agent_name, wake_word=wake_word or None)`.
  - Sync `config.AGENT_NAME` and `config.STT_WAKE_WORDS`.
  - If the main HUD / tray icon is already open (`parent` / `RaphaelUI`), update the main window title and tray tooltip immediately (and `SystemPromptBuilder` will pick up `config.AGENT_NAME` on the next turn).

## 3. Regression Tests & Verification
1. Add `tests/test_instructions22_regression.py` covering:
   - `sync_desktop_identity_to_config()` loads persisted `desktop_identity` into `config.AGENT_NAME` and `config.STT_WAKE_WORDS`.
   - `GeneralTab` / `SettingsDialog` save path persists `set_desktop_identity()` and updates `config.AGENT_NAME` (using lightweight Qt/mock harness consistent with existing `ui/settings_dialog.py` tests).
2. Run the full verification suite:
   - `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
   - `uv run --no-sync python -m compileall -q personal_win_agent modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py`
   - `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
   - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short`

When finished, write a concise summary of all changes, files modified, and exact verification outputs to `e:\mohan\raphael\copilot\results\results22.md`.
