# Instructions 15: Migrate GUI Framework from `PySide6` to `PySide6` (`PySide6-Essentials`)

## Goal
Migrate Raphael from `PySide6` (GPLv3) to `PySide6` (`PySide6-Essentials`, LGPLv3) cleanly across source, tests, packaging, and PyInstaller spec, with zero `PySide6` runtime references remaining.

---

## Tasks

### 1. Update Dependencies (`pyproject.toml`, `requirements.txt`, `uv.lock`)
- Replace `PySide6>=6.10.0` with `PySide6-Essentials>=6.10.0` in both `pyproject.toml` and `requirements.txt`.
  *(If any imported module or `matplotlib.backends.backend_qtagg` requires an add-on not in `PySide6-Essentials`, document why and use `PySide6>=6.10.0` instead.)*
- Run `uv lock` and `uv sync --extra dev --no-install-project` so `PySide6` / `PySide6-Qt6` / `PySide6-sip` are uninstalled and `PySide6-Essentials` is active.

### 2. Migrate All Source & Test Imports (`PySide6` → `PySide6`)
- Search the entire repository for `PySide6`, `Signal`, `Slot`, `Property`, and `PYSIDE_VERSION`.
- Replace:
  - `from PySide6...` / `import PySide6...` → `PySide6...`
  - `Signal` → `Signal`
  - `Slot` → `Slot` (if any)
  - `Property` → `Property` (if any)
- Check `matplotlib` Qt backend usage (e.g. `ui/playground_window.py` or `main.py`): ensure `matplotlib.backends.backend_qtagg` resolves cleanly with `PySide6` (set `os.environ.setdefault("QT_API", "pyside6")` before importing `backend_qtagg` if needed).
- Verify any `QTimer`, `QThread`, `QAction`, `QSystemTrayIcon`, `QPropertyAnimation`, `QEasingCurve`, `Qt.*` enum/flag usages work identically under `PySide6`.

### 3. Remove `.exe`/Installer Files & Root Scratch Cleanup (Pure PyPI Package)
- **Remove `.exe` / installer / signing files:**
  - Delete `raphael.iss`, `raphael_public.cer`, `raphael.spec`, and `build_app.py`.
  - Remove `pyinstaller>=6.0.0` from `pyproject.toml` (and `uv.lock` on `uv lock`).
  - Update `tests/test_instructions9_regression.py` to remove the `build_app` signing test (since `build_app.py` is retired).
  - Check `.github/workflows/ci.yml` and `docs/architecture.md` for any remaining references to `build_app.py`, `raphael.iss`, `raphael.spec`, or `PySide6`, and update them to reflect pure PyPI packaging (`pyproject.toml` / `raphael/cli.py`) and `PySide6`.
- **Remove unreferenced root scratch scripts & old markdown notes:**
  - Confirm zero imports/references in `tests/`, `orchestrator/`, `modules/`, `ui/`, `controller/`, then delete:
    - `market_profile_analyzer.py`
    - `stock_monitor.py`
    - `test_stt.py`
    - `PLAYGROUND_WINDOW_IMPROVEMENTS.md`
    - `UI_IMPROVEMENT_SUGGESTIONS.md`

### 4. Verify
- Confirm zero `PySide6` imports remain in Python source/tests (`ruff` / `Select-String`).
- Run:
  - `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
  - `uv run --no-sync python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py`
  - `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
  - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short`

---

## Output Requirement
Write your complete summary of changes, modified files, lockfile/sync results, and exact verification results to:
`e:\mohan\raphael\copilot\results\results15.md`
