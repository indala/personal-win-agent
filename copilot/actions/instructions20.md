# Instructions 20: Rename Project to `personal-win-agent` (`pai` CLI / `~/.pai` Paths)

Replicate the `mcp-win-stdio` / `mws` packaging and CLI convention for this project:
- **PyPI package name:** `personal-win-agent`
- **Python import package:** `personal_win_agent` (avoids colliding with Alibaba's `pai` package on PyPI)
- **Terminal shortform commands:** `pai` and `pai-mcp` (alongside `personal-win-agent` and `personal-win-agent-mcp`)
- **User config/data/roaming directories:** `~/.pai`, `%LOCALAPPDATA%/PAI`, `%APPDATA%/PAI` (with safe migration from legacy `~/.raphael` / `Raphael` and backward-compatible `RAPHAEL_*_DIR` env vars)

Keep the internal Rust crate (`crates/raphael_core`) and internal module names (`orchestrator`, `agents`, `memory`, `controller`, `ui`, `raphael_mcp_server.py`) unchanged in this iteration so imports and Maturin builds stay stable.

---

## 1. `pyproject.toml`
- Update `[project]`:
  - `name = "personal-win-agent"`
  - `description = "PAI (Personal AI) — Voice-first AI Desktop Agent Runtime for Windows"`
  - `keywords`: include `"personal-win-agent"`, `"pai"`, `"mcp"`, `"ai-assistant"`, `"windows"`, `"voice"`, `"desktop-automation"`, `"stdio"`
- Update `[project.scripts]` (matching `mcp-win-stdio` + `mws`):
  ```toml
  personal-win-agent = "personal_win_agent.cli:main"
  pai = "personal_win_agent.cli:main"
  personal-win-agent-mcp = "personal_win_agent.server:main"
  pai-mcp = "personal_win_agent.server:main"
  ```
- Update `[tool.maturin]` `python-packages`: replace `"raphael"` with `"personal_win_agent"`.

## 2. Package Rename (`raphael/` -> `personal_win_agent/`)
- Rename/move `raphael/` (`__init__.py`, `__main__.py`, `cli.py`, `server.py`) to `personal_win_agent/`.
- Update internal references in `personal_win_agent/`:
  - `__main__.py`: `from personal_win_agent.cli import main`
  - `cli.py`: `prog="pai"`, `from personal_win_agent.server import main as server_main`, and MCP guide snippet `"-m", "personal_win_agent.server"`
  - `server.py`: `logger = logging.getLogger("personal_win_agent.server")`, `prog="personal_win_agent.server"`
- Remove the old `raphael/` directory once moved (check `rg` across the repo for `raphael.cli` or `raphael.server` and update any references, including `tests/test_raphael_mcp_gateway.py`).

## 3. User Paths & Safe Migration (`_user_settings/paths.py`)
- Update directory resolution:
  - `get_config_dir()`: check `PAI_CONFIG_DIR`, then `RAPHAEL_CONFIG_DIR`, else `Path.home() / ".pai"`.
  - `get_data_dir()`: check `PAI_DATA_DIR`, then `RAPHAEL_DATA_DIR`, else `Path(local_appdata) / "PAI"` (or `Path.home() / ".local" / "share" / "pai"`).
  - `get_roaming_dir()`: check `PAI_ROAMING_DIR`, then `RAPHAEL_ROAMING_DIR`, else `Path(appdata) / "PAI"` (or `Path.home() / ".config" / "pai"`).
- Add a non-destructive migration helper when **no env override is set**:
  - If the new `~/.pai/settings.toml` does not exist and `~/.raphael/settings.toml` exists, copy `settings.toml` (and similarly migrate `PAI` roaming `memory/` / `goals/` only if the new dir is empty and the legacy `Raphael` dir has data; never overwrite existing files or delete legacy dirs).

## 4. UI Window Titles & Tray Branding
- Check `ui/` and `main.py` for hardcoded `"Raphael"` window titles or tray tooltips and ensure they use `getattr(config, "AGENT_NAME", "PAI")` (from `DesktopIdentity` / `config.py`) so the user-chosen agent name appears dynamically.

## 5. Regression Tests & Verification
1. Update `tests/test_raphael_mcp_gateway.py` (any `raphael.cli` / `"raphael.server"` assertions -> `personal_win_agent.cli` / `"personal_win_agent.server"`).
2. Add `tests/test_instructions20_regression.py` verifying:
   - `pyproject.toml` defines `personal-win-agent`, `pai`, `personal-win-agent-mcp`, `pai-mcp` pointing to `personal_win_agent.cli:main` / `personal_win_agent.server:main`.
   - `personal_win_agent.cli` and `personal_win_agent.server` import cleanly and `guide` output references `personal_win_agent.server`.
   - `_user_settings.paths` defaults to `.pai` / `PAI`, honors `PAI_*_DIR` and `RAPHAEL_*_DIR`, and safely copies `settings.toml` from legacy `.raphael` when `.pai` is fresh.
3. Run the full verification suite:
   - `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
   - `uv run --no-sync python -m compileall -q personal_win_agent modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py`
   - `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
   - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short`

When finished, write a concise summary of all changes, files modified, and exact verification outputs to `e:\mohan\raphael\copilot\results\results20.md`.
