# Iteration 6 Results - MWS-Only Inbound MCP

## Summary

Narrowed Raphael's inbound MCP client to the single `mws` gateway, ignored non-MWS legacy
configuration entries, removed arbitrary foreign-server controls from the Settings UI, and updated
the architecture document. The outbound `raphael_mcp_server.py` path was not modified.

## Files and symbols modified

- `orchestrator/mcp/connectors.py`
  - `MCPConnectorRegistry` now exposes only `mws`.
  - `_apply_raw_entries()` accepts only an explicit `mws` entry.
  - Legacy non-MWS entries are logged and ignored instead of spawned.
  - `register_server()` rejects non-MWS connectors.

- `orchestrator/mcp/mcp_tools.py`
  - `MCPManager.initialize()` filters adapters to `mws` only.

- `orchestrator/tool_orchestrator.py`
  - Non-MWS `mcp_*` routing additions were removed.
  - `include_mcp=True` now admits only `mcp_mws_*`.
  - `include_mcp=False`, static meta-tools, and `mcp_mws_raphael_*` recursion filtering remain intact.

- `ui/settings_dialog.py`
  - `ToolsTab` is presented as the MWS MCP Gateway.
  - Arbitrary New MCP, Edit, Enable/Disable, and Delete controls were removed.
  - Initial and saved server entries are filtered to `mws`.
  - MWS install/update and enable/override controls remain.

- `config.py`
  - `MCP_SERVERS` is documented as an optional `mws` override only.
  - `MCP_SERVERS_JSON` is documented as deprecated.

- `tests/test_mcp_phase5.py`
  - Updated configuration consolidation expectations to reject arbitrary non-MWS servers.

- `tests/test_mws_only_mcp.py`
  - Added MWS-only discovery, override, manager, and foreign-policy coverage.

- `docs/architecture.md`
  - Section 9 and Section 9.2 now describe MWS as the sole inbound MCP gateway.

## Foreign MCP policy check

`evaluate_wrapped_tool_call()` already fails closed when no trusted catalog is supplied and blocks
unknown targets against a trusted catalog. Foreign MWS tools without a verified safe-read
classification remain confirmation-required or denied, rather than auto-allowed.

## Verification

Exact command:

```text
python -m pytest tests/test_mws_only_mcp.py tests/test_mcp_phase5.py tests/test_mcp_structured_results.py tests/test_mws_policy_dispatch.py tests/test_raphael_mcp_gateway.py tests/test_tool_orchestrator.py tests/test_context_conversion_e2e.py tests/test_orchestrator.py -v
```

Exact result:

```text
80 passed in 3.18s
```

## Git status

`git status -s` reported the modified sources/tests and existing untracked workspace paths,
including `copilot/`, `docs/`, `orchestrator/context/`, test files, and an unrelated untracked
`user tests/` directory. No commit or push was performed.

## Remaining UI/config notes

- The Settings UI retains MWS install/update and `Configure MWS` override behavior.
- Arbitrary foreign MCP server configuration is intentionally absent from Raphael Settings.
- Foreign MCP servers must be configured inside MWS.
- The deprecated `MCP_SERVERS_JSON` fallback may still be read for an optional `mws` entry, but
  non-MWS entries are ignored.
