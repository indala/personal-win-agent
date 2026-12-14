# Raphael Tool Core Audit and Pruning Plan

**Audience:** Raphael maintainers and Gemini (implementation agent)  
**Scope:** Static architecture audit of Raphael's native, generated, and MCP tool paths, with sibling MCP projects considered as possible providers.  
**Constraint:** No tests were run. This document makes no code changes.

## Goal

Reduce duplicated and unnecessary tool code while preserving Raphael's product-specific capabilities. Treat `mcp-win-stdio` and Windows-MCP as optional providers for capabilities they own well; keep Raphael responsible for orchestration, voice, memory, policy, and UI integration. Do not remove a native implementation until its callers, shipped configurations, and user-facing behavior have a replacement path.

## Findings

### P0 — Tool exposure has multiple paths, so pruning the registry alone will not reduce model-visible tools

- `orchestrator/tools/__init__.py` maintains the native module list, generated tools, MCP schemas, and callable map.
- The query router in `orchestrator/tool_orchestrator.py` does intent-based filtering, but adds **every** schema whose name begins with `mcp_` to every query at lines 380–386. MCP therefore bypasses the domain filter.
- `agents/executor_agent.py` sets `available_tools = []` (“all tools”) and passes `get_tool_schemas()` directly at line 86. This general executor bypasses query filtering altogether.
- Specialized agents do use filtered schemas. There is no single enforced exposure policy across all execution paths.

**Recommendation:** Make a single schema-selection service the source for all agents and execution modes. Apply per-agent allowlists and query/domain selection there; classify MCP tools too. Support an explicit opt-in for broad access rather than treating an empty allowlist as “all.”

### P0 — Risk policy does not cover the whole exposed tool surface

`orchestrator/policy.py` has special handling for `run_command` and `launch_app`, then a short `HIGH_IMPACT_TOOLS` name set (lines 79–104). The exposed registry also includes filesystem writes/deletes, email send, desktop input/window actions, power actions, generated tools, and arbitrary MCP tools. The MCP prefix does not carry a risk class. This makes retirement or provider substitution unsafe until policy applies consistently at the common executor boundary.

**Recommendation:** Add metadata per tool (`read`, `interactive`, `mutating`, `high_impact`) and evaluate it immediately before dispatch, independent of whether a tool is native, generated, or MCP. Define confirmation behavior for each class. Reuse winremote-mcp's tiering as a reference, not its implementation wholesale.

### P1 — Registry construction can silently mask name collisions and partially fail

`orchestrator/tools/__init__.py` imports 26 native modules (`_NATIVE_MODULE_NAMES`, lines 23–28). `_register()` stores every public callable by bare function name (lines 32–39), replacing an existing entry with the same name. Schema names are later used to filter the map, but duplicate schema names are not rejected and a collision can bind a schema to an unintended implementation. `_ensure_tools_loaded()` marks loading complete before imports finish (line 46), so a transient import failure leaves a partial registry until an explicit reload.

**Recommendation:** Register explicit `(schema, callable, metadata)` entries; reject duplicate names with a clear startup diagnostic; record module load failures and permit retry. Do not dynamically register every public callable found in a module.

### P1 — MCP setup is split and failure is sticky

`config.py` declares `MCP_SERVERS` and `MCP_SERVERS_JSON` as strings (lines 155–157). `orchestrator/mcp/connectors.py` reads/parses `MCP_SERVERS_JSON`, while `MCPManager` in `orchestrator/mcp/mcp_tools.py` iterates `MCP_SERVERS` as a list of mappings. These are separate config paths. In `MCPToolAdapter._refresh_tools()` (lines 132–157), initialization/list failures set `_initialized = True`, so the adapter won't retry during the session.

**Recommendation:** Select one typed server-config source and one config owner. Make connection lifecycle/retry explicit, and expose provider tools only when enabled and policy-approved. The prior pasted audit also flagged missing reconnect/process-tree cleanup; verify the current `client.py` before implementation.

### P1 — Native and external providers overlap, but overlap is not yet evidence that code is unused

Static inventory shows likely consolidation areas:

- **Desktop observation/control:** `orchestrator/tools/native/desktop.py` exposes process/system/network/environment inspection, taskbar/tray, snapshot, and active-window info. `ui.py` exposes a second `desktop_snapshot`, monitor/state queries, window actions, and low-level mouse/keyboard primitives. `screen.py` adds `capture_screen`. Windows-MCP and screen-use can provide richer UIA trees, annotated screenshots, and scaled clicks when deliberately configured.
- **Files and coding utilities:** `files.py` provides general file operations, while `dev_tools.py` adds search, code navigation, git, test/linter, secret scan, and JSON tools. Some are complementary; avoid merging the coding tools into an all-purpose file tool.
- **Web access:** `web.py`, `web_fetch.py`, `browser.py`, and `music_player_tools.py` (`search_online`) have adjacent web/search behavior. Keep browser interaction distinct from search/fetch; verify whether the music search tool has a unique provider before pruning it.
- **Audio/music:** system volume/audio playback tools and the larger local music-player surface have different responsibilities; keep them separate unless usage confirms otherwise.

The inventory is not a usage report. The current sources reviewed do not establish which tools users actually call. No tool should be labelled “unused” solely because it is absent from the core fallback list.

**Recommendation:** First collect redacted tool-call counts by tool name and outcome, including agent/provider, over a representative period. Then decide: retain, merge behind a stable facade, feature-gate, or deprecate. Publish aliases/deprecation windows where prompts, user workflows, or MCP clients may depend on names.

### P2 — Routing maps and fallback lists are hand-maintained copies of the registry

`DOMAIN_TOOL_MAP`, `CORE_FALLBACK_TOOLS`, `UNIVERSAL_CONTROL_TOOLS`, agent allowlists, and `PARALLEL_SAFE_TOOLS` repeat tool names independently. `orchestrator/tool_audit.py` already detects phantom/unreachable names and weak descriptions, which is useful, but does not establish uniqueness, policy coverage, runtime usage, or whether a provider replacement preserves behavior.

**Recommendation:** Move domain, risk, parallel-safety, and agent-eligibility metadata next to each registered tool. Derive filtered schemas and audits from that manifest. Keep only a small intentional fallback list.

## Keep, consolidate, or providerize

| Area | Guidance |
| --- | --- |
| Raphael voice, model routing/failover, memory, goals, orchestration, HUD/controller integration | Keep in Raphael; these are product/runtime capabilities rather than generic desktop MCP tools. |
| `mcp-win-stdio` Office, DB, Git/SSH, workflow, and process-pool capabilities | Prefer an optional MCP provider for domain capabilities with parity; remove Raphael duplicates only after an explicit provider dependency and fallback decision. |
| Windows-MCP UIA tree, consent/yield-to-user, annotated capture, virtual desktops | Prefer as an optional provider for advanced desktop automation. Keep a minimal native fallback if Raphael must work without that server. |
| Raphael low-level `ui_*` controls and broad desktop inspection | Audit by usage and safety. Consolidate behind a small stable desktop facade; do not expose every primitive to every agent by default. |
| Generated tool marketplace | Keep isolated from built-ins, with explicit trust, policy, lifecycle, and exposure metadata. Current production directory contains only the package stub and `mkt_tool.py`; it is not a large duplicate-tool source today. |
| Minimal wrappers (`weather`, `web`, `screen`, etc.) | Their small size alone is not a reason to remove them. Decide based on dependencies, overlap, and user value. |

## Recommended implementation sequence for Gemini

1. **Inventory, no deletion:** Produce a manifest of each schema name, owning module, callable, agents/domains that expose it, risk class, and known duplicate/alias. Add usage counters only if approved as part of implementation; do not collect argument or content data.
2. **Centralize registration and metadata:** Replace public-callable discovery with explicit entries. Detect duplicate schema names and unresolved map references. Preserve current names during this phase.
3. **Unify exposure:** Route personal, specialized, and MCP-backed agents through one schema selector. Remove unconditional MCP injection; add MCP domain/risk metadata and opt-in behavior.
4. **Enforce policy at dispatch:** Apply risk decisions to native, generated, and MCP tools in one boundary. Ensure direct MCP server exposure uses the same rules or is explicitly a separate trusted interface.
5. **Resolve config and lifecycle:** Consolidate `MCP_SERVERS` / `MCP_SERVERS_JSON`, then implement retry/reconnect and Windows process cleanup as a separately reviewable change.
6. **Prune with evidence:** Use observed usage plus feature parity to deprecate exact tool names/modules. For providerized capabilities, document offline behavior, config, permissions, and migration/alias behavior before deleting native code.

Do not combine all phases into one broad cleanup patch. Keep each phase reviewable and preserve a simple rollback path.

## Static review limits

- No tests or runtime probes were run, as requested.
- This is a source-level architecture review, not a usage analysis. It cannot identify genuinely unused tools without runtime telemetry, user requirements, and deployment/configuration review.
- Sibling repository details are based on the supplied conversation notes and the repositories present under `E:\mohan`; provider parity should be checked against the exact versions you intend to ship.
