# Instructions 19 Results - Dynamic Identity and Agent Registry

## Summary

Added dynamic desktop identity support and a SQLite-backed agent definition registry with capability
aware construction. Existing MCP profile JSON compatibility remains intact through migration and a
legacy JSON mirror.

## Files and symbols changed

- `config.py`
  - Added `AGENT_NAME = "Raphael"`.
  - Dynamically adds a customized agent name to `STT_WAKE_WORDS`.

- `orchestrator/prompt_builder.py`
  - `_build_identity_section()` now resolves `config.AGENT_NAME` dynamically.

- `agents/registry.py`
  - Added `AgentRegistry`, `AgentDefinition`, desktop identity APIs,
    `desktop_identity` and `agent_definitions` SQLite tables, channel enforcement,
    namespace separation, and idempotent MCP profile migration.
  - Added `get_desktop_identity()` / `set_desktop_identity()`.

- `agents/factory.py`
  - Added `AgentCapabilities`, persistent and MCP-stateless capability constants,
    and `AgentFactory.create()`.

- `agents/base_agent.py`
  - Added capability-aware memory/evolution guards and default capabilities.

- `agents/dynamic_agent.py`
  - Added capability-aware MCP tool selection and memory/evolution behavior.

- `orchestrator/mcp_agent_profiles.py`
  - Migrated CRUD/list/get operations to `AgentRegistry` while preserving legacy
    dict return shapes and JSON mirror behavior.

- `tests/test_instructions19_regression.py`
  - Added identity, channel, namespace, migration, capability, and stateless-memory tests.

## Verification

Instructions 19 regressions:

```text
5 passed in 4.61s
```

Ruff:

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

Full pytest:

```text
$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short
```

Exact result:

```text
585 passed, 30 subtests passed in 30.38s
```

## Git status

`git --no-pager status -s` was captured. The workspace contains substantial pre-existing and
subsequent staged/untracked changes. No unrelated workspace changes were reset or rewritten, and no
commit or push was performed.
