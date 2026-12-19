# Instructions 22 Results — Desktop Identity UI & Startup Sync

## Summary

- Added persisted desktop identity synchronization to startup and after first-run settings are applied.
- Added Assistant Name and optional Wake Word fields to General Settings.
- Settings saves persist identity, update `config.AGENT_NAME` and wake words, and refresh the live HUD title and tray tooltip. Identity persistence errors are shown as save failures; refresh/load errors are logged.
- Removed duplicate startup sync calls and updated the PAI settings path and dynamic assistant-name message.
- Added regression coverage for identity synchronization and the actual Settings save handler.

## Files changed

- `agents/registry.py`
- `config.py`
- `main.py`
- `_user_settings/settings_manager.py`
- `ui/settings_dialog.py`
- `tests/test_instructions22_regression.py`

## Verification

Focused regression tests:

```text
uv run --no-sync python -m pytest tests/test_instructions22_regression.py -q --tb=short
2 passed in 1.90s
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

Full test suite:

```text
$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short
594 passed, 30 subtests passed in 32.88s
```

An unrelated pre-existing modification to `tools_meta/registry.json` was left untouched.
