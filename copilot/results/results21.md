# Instructions 21 Results - MWS Settings Cleanup

## Summary

Cleaned the MWS MCP Settings section to use the dynamic PAI/desktop agent name, show detected MWS
commands clearly, and hide installer process/log clutter until installation is needed.

## Files changed

- `ui/settings_dialog.py`
  - MWS description now uses `config.AGENT_NAME` and explains built-in tools plus optional MWS.
  - `_refresh_mws_status()` displays configured/detected command and args.
  - `_mws_install_btn` dynamically says `"Update MWS"` or `"Install MWS Full Suite"`.
  - `_mws_process_lbl`, `_mws_cancel_btn`, and `_mws_output` start hidden.
  - `_on_install_mws()` reveals installer controls/log before starting.
  - `_on_mws_worker_finished()` and `cancel_install()` keep log output visible and reset controls.

- `tests/test_instructions21_regression.py`
  - Added dynamic-name description coverage.
  - Added detected/not-detected button label coverage.
  - Added hidden/unhidden installer widget coverage using lightweight fake widgets.

## Verification

Focused UI regressions:

```text
tests/test_instructions21_regression.py
3 passed in 0.61s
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
592 passed, 30 subtests passed in 34.61s
```

## Git status

`git --no-pager status -s` showed:

```text
 M tools_meta/registry.json
 M ui/settings_dialog.py
?? copilot/actions/instructions21.md
?? tests/test_instructions21_regression.py
```

No commit or push was performed. `tools_meta/registry.json` was not modified by this instruction
implementation and remains an unrelated workspace change.
