# Iteration 6 Instructions — MWS-Only Inbound MCP Simplification

**Goal:** Simplify Raphael's **inbound** MCP client so MWS (`mws`) is the **sole** supported inbound MCP plugin/gateway. External/foreign MCP servers are configured inside MWS itself (not in Raphael's `MCP_SERVERS`).  
**Important boundary:** Keep **outbound** `raphael_mcp_server.py` (`RaphaelToolsMCP`) intact so external MCP hosts and MWS can still call Raphael's Windows tools.

---

## 1. Mandatory Inspection Before Editing

Inspect these files first so no UI, config, or test invariants are broken silently:
- `orchestrator/mcp/connectors.py`
- `orchestrator/mcp/mcp_tools.py`
- `orchestrator/tools/__init__.py`
- `orchestrator/tool_orchestrator.py`
- `ui/settings_dialog.py` (around L2480–2830 where `MCP_SERVERS` is read/written)
- `config.py` (around L155–165)
- `tests/test_mcp_phase5.py`

---

## 2. Required Design & Implementation

### A. Narrow `MCPConnectorRegistry` to MWS-Only (`orchestrator/mcp/connectors.py`)
1. `MCPConnectorRegistry` should only register and expose the single **`mws`** gateway entry (from `_installed_mws_connector()` or an explicit `mws` override in `config.MCP_SERVERS`).
2. If legacy non-MWS entries exist in `config.MCP_SERVERS` / `MCP_SERVERS_JSON`, ignore them with a clear `logger.info` / `logger.warning` message pointing users to MWS foreign MCP config—do **not** crash startup or spawn non-MWS child processes.
3. Keep `register_server()` / `get_active_servers()` / `list_all_servers()` clean and predictable for `mws`-only operation.

### B. Simplify `MCPManager` & Tool Routing (`orchestrator/mcp/mcp_tools.py`, `orchestrator/tool_orchestrator.py`)
1. `MCPManager` only constructs/manages the `mws` `MCPServerConnection` and `MCPToolAdapter`.
2. Keep `orchestrator/mcp/client.py` (`MCPServerConnection.call_tool_structured()`, `call_tool()`, no-replay-after-dispatch, reconnect) intact.
3. In `orchestrator/tool_orchestrator.py`:
   - Remove non-MWS multi-server routing branches while preserving `include_mcp=False` hard exclusion, `mcp_mws_raphael_*` recursion filtering, and both default query-domain selection and `static_meta_tools=True` mode.

### C. Simplify Settings UI (`ui/settings_dialog.py`, `config.py`)
1. In `ui/settings_dialog.py`, simplify the MCP Settings section to **MWS-only** (enable/disable MWS, MWS install/update, and MWS override config if present—remove arbitrary multi-server add/remove UI if present, keeping Qt layout clean).
2. In `config.py`, mark/keep `MCP_SERVERS` strictly for optional `mws` override (or deprecate/remove `MCP_SERVERS_JSON` fallback if safe; verify `tests/test_mcp_phase5.py` first).

### D. Foreign MCP Policy Safety Check (`orchestrator/policy.py`)
1. Verify `evaluate_wrapped_tool_call()` handles foreign MCP tools hosted inside MWS (e.g., `server="hostinger-dns"` or `name` from a foreign MWS child server):
   - Unknown/unclassified foreign tools must **fail closed** (require confirmation or deny per `PolicyDecision`, never auto-allow).

### E. Tests (`tests/test_mws_only_mcp.py` & `tests/test_mcp_phase5.py`)
1. Update `tests/test_mcp_phase5.py` (`TestMCPConfigConsolidation`) if it previously asserted arbitrary non-MWS server loading, so it validates the MWS-only contract.
2. Add `tests/test_mws_only_mcp.py` testing:
   - Non-MWS entries in `MCP_SERVERS` are ignored gracefully (never spawned).
   - `mws` auto-discovery and explicit `mws` override work cleanly.
   - `MCPManager` exposes only `mws` tools and preserves `call_tool_structured()` / no-replay safety.
   - Wrapped foreign MWS tool calls fail closed / require confirmation when not classified as safe reads.

### F. Update `docs/architecture.md`
1. Update Section 9.2 (Inbound MCP client) and any remaining references to multi-server user-configured non-MWS client servers in `docs/architecture.md` so it accurately reflects **MWS-only inbound MCP** (present-tense, no "new"/historical prose).

---

## 3. Verification

Run focused pytest suites after your edits and report exact pass/fail counts:
- `python -m pytest tests/test_mws_only_mcp.py tests/test_mcp_phase5.py tests/test_mcp_structured_results.py tests/test_mws_policy_dispatch.py tests/test_raphael_mcp_gateway.py tests/test_tool_orchestrator.py tests/test_context_conversion_e2e.py tests/test_orchestrator.py -v`

Also check `git status -s` (do **not** commit or push).

Write your complete response (summary of changes, exact files/symbols modified, exact pytest output, `git status -s`, and any remaining UI/config notes) in `e:\mohan\raphael\copilot\results\results6.md`.
