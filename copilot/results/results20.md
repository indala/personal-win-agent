# Instructions 20 Results - PAI Package Rename

## Summary

Renamed the distributable package identity to `personal-win-agent` / `personal_win_agent` and added
`pai` / `pai-mcp` command aliases. Implemented PAI-first user paths with backward-compatible
environment precedence and non-destructive legacy migration. Dynamic desktop identity now drives
main UI branding surfaces.

## Files and symbols changed

- `pyproject.toml`
  - Package name, description, keywords, scripts, and Maturin python package updated.

- `raphael/` removed
  - Replaced by `personal_win_agent/__init__.py`, `__main__.py`, `cli.py`, and `server.py`.

- `_user_settings/paths.py`
  - Added PAI env precedence and `.pai` / `PAI` defaults.
  - Added `migrate_legacy_paths()` with settings copy and missing-only legacy tree migration.

- `ui/main_window.py`, `ui/tray_icon.py`, `ui/settings_dialog.py`, `ui/hotkey_dialog.py`,
  `ui/floating_icon.py`, `ui/confirmation_dialog.py`, `ui/spotify_music_window.py`,
  `ui/playground_window.py`
  - Window titles, tray text, placeholders, and tooltips use dynamic `config.AGENT_NAME`.

- `tests/test_raphael_mcp_gateway.py`
  - Updated CLI guide assertion to `personal_win_agent.cli` and
    `personal_win_agent.server`.

- `tests/test_instructions20_regression.py`
  - Added PyPI/Maturin entrypoint, import/guide, PAI path, env precedence, and migration tests.

- `.github/workflows/ci.yml`, `docs/mcp-guide.md`, `docs/architecture.md`
  - Updated PAI executable and module references.

## Verification

Package regressions:

```text
tests/test_instructions20_regression.py tests/test_raphael_mcp_gateway.py
18 passed in 3.22s
```

Dynamic identity/UI regressions:

```text
10 passed in 10.07s
```

Ruff:

```text
uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .
All checks passed!
```

Compile:

```text
uv run --no-sync python -m compileall -q personal_win_agent modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py
```

Exit status: passed.

Tool audit:

```text
uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"
```

Exit status: passed.

Full pytest:

```text
$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short
```

Exact result:

```text
589 passed, 30 subtests passed in 33.17s
```

## Git status

`git --no-pager status -s` was captured. The old `raphael/` package is deleted and
`personal_win_agent/` is untracked until the next repository staging step. The workspace also
contains substantial pre-existing/staged/untracked changes. No unrelated changes were reset or
rewritten, and no commit or push was performed.
