# Instructions 17 Results - MWS Handshake Prompt Gating

## Summary

Captured MWS MCP handshake `instructions`, exposed them through the MCP manager, and gated all MWS
prompt text on active `mcp_mws_*` registration or handshake instructions. Built-in tools remain the
first priority; MWS is optional and absent when not connected.

## Files and symbols changed

- `orchestrator/mcp/client.py`
  - Added `MCPServerConnection.server_instructions`.
  - `_initialize_unlocked()` captures `(init_result.instructions or "").strip()`.
  - `_cleanup_unlocked()` resets handshake instructions.

- `orchestrator/mcp/mcp_tools.py`
  - Added module-level `get_mcp_server_instructions()`.
  - Returns instructions only from active, initialized MWS adapters.

- `orchestrator/prompt_builder.py`
  - Added `mws_instructions` parameter to `SystemPromptBuilder.build()`.
  - `_build_tool_policies_section()` emits MWS text only when MWS is active.
  - Added built-in-first priority and tool-inventory rules for active MWS.
  - Added `_build_mws_section()` for handshake instructions.
  - `_build_tool_guide()` filters stale MWS lines from cached tool-guide text when MWS is inactive.

- `orchestrator/core.py`
  - `_get_system_prompt()` detects active MWS tools.
  - Fetches `get_mcp_server_instructions()` only for active MWS.
  - Includes MWS handshake instructions in the static/session prompt prefix.
  - Static cache version includes MCP generation and instruction length.

- `tests/test_instructions17_regression.py`
  - Verifies handshake instructions are captured.
  - Verifies inactive MWS produces zero `"MWS"` / `"mcp_mws"` prompt text.
  - Verifies active MWS includes built-in-first priority and handshake instructions.

## Verification

Targeted Ruff:

```text
uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .
All checks passed!
```

Compile:

```text
uv run --no-sync python -m compileall -q modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py
```

Exit status: passed.

Tool audit:

```text
uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"
```

Exit status: passed.

Focused pytest:

```text
$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/test_instructions17_regression.py tests/test_mws_only_mcp.py tests/test_orchestrator.py tests/test_prompt_caching.py -q --tb=short
```

Exact result:

```text
40 passed in 3.55s
```

Full pytest:

```text
$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short
```

Exact result:

```text
570 passed, 30 subtests passed in 26.72s
```

## Git status

`git --no-pager status -s` was captured. The workspace contains substantial pre-existing and
subsequent staged/untracked changes. No unrelated workspace changes were reset or rewritten, and no
commit or push was performed.
