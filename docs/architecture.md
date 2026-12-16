# Raphael Architecture: Current-State Study

This document describes Raphael as implemented in this repository and is intended
as a baseline for a future modernization. It covers the desktop runtime, voice and
chat flows, agents, tools, integrations, persistence, and packaging. It distinguishes
current behavior from proposed designs in other documents; verify details against
the referenced source when changing the system.

## 1. System at a glance

Raphael is a Windows-first desktop assistant. Its main application is Python, with a
PyQt6 HUD, a central LLM/tool loop, local Windows desktop capabilities, and an
optional MWS MCP gateway for general-purpose work. MWS is separately distributed
and installed; when it is unavailable, Raphael does not substitute retired local
file, web, code, document, or data tools. The checked-in `agents/` package supplies
an agent base and dynamic profile agents; it does not contain a fixed suite of
built-in coding, browser, researcher, or desktop agent classes. Windows
capabilities are implemented primarily in Python in the current checkout. The
repository additionally provides an MCP server mode.

```mermaid
flowchart TD
    User[User: voice or text] --> UI[PyQt6 HUD / controller]
    UI --> Controller[RaphaelController]
    Controller --> VP[Voice pipeline: STT and TTS]
    VP --> Controller
    Controller --> Core[RaphaelOrchestrator / LLMClient]
    Core --> TO[Tool schema selection and execution]
    TO --> TM[Tool registry and tool implementations]
    TM --> Modules[Approved local Windows tool modules]
    Modules --> OS[Windows APIs, apps, windows, devices]
    Core --> Providers[Configured LLM providers]
    Core --> Memory[Conversation context, memory, knowledge]
    Core --> MWS[MWS MCP gateway: optional stdio child process]
    MWS --> MWSChildren[MWS-managed capability servers]
    MWS --> Work[Code, files, web, Git, databases, documents, workflows]
    AgentRouter[Agent routing helper] -. not called by default desktop request path .-> Profiles
    MCPServer[Raphael MCP gateway] --> Policy[Stateless policy boundary]
    Policy --> TO
    MCPServer --> Profiles[Client-created MCP agent profiles]
    Policy --> Profiles
```

The diagram is a logical view. Local callable tools are limited to Windows
desktop, system, audio, and power operations. General-purpose tool execution
routes through MWS when installed and enabled. Internal memory, voice, task
management, and other application subsystems may still be called directly by
Raphael code without being exposed as general-purpose LLM tools.

## 2. Startup and configuration

`main.py` owns the desktop GUI startup. `python -m raphael_app` enters through
`raphael_app/__main__.py` and then calls `main.main()`. The installed `raphael`
command and `python -m raphael` enter `raphael/cli.py`; `raphael-mcp` enters
`raphael/server.py`. `--dev` enables startup dependency checks.

GUI startup loads the user settings into `config`, creates the Qt application,
checks for an existing instance and configured LLM endpoints, validates
configuration, discovers/starts plugins, shows the HUD/splash, then creates
`RaphaelController` on a deferred callback. The controller builds
`RaphaelOrchestrator` in a worker thread and stages audio/VAD, tray/floating
window/hotkeys, event subscriptions, startup briefing, and background tool
preloading. The cron ticker is started by GUI startup when enabled and stopped
during application cleanup.

There are two distinct MCP launch paths: `raphael mcp` uses
`raphael/server.py` and parses profile/read-only options; `python main.py --mcp`
imports the server singleton directly and runs it without that CLI parser. The
latter is controlled by `RAPHAEL_MCP_*` environment values and the singleton's
defaults.

Configuration is assembled in this order:

1. Defaults in `config.py`.
2. User settings from `_user_settings/settings.toml` via
   `_user_settings/settings_toml/apply_config(config)`.
3. Environment variables, which take precedence.

Runtime config, data, and roaming locations are resolved through
`_user_settings/paths.py`. Tests set `RAPHAEL_CONFIG_DIR`, `RAPHAEL_DATA_DIR`,
and `RAPHAEL_ROAMING_DIR` before importing `config`; `tests/conftest.py` establishes
that test-session setup.

**Modernization implication:** configuration and path resolution are foundational
dependencies. Keep their precedence and test isolation explicit if configuration
is moved to a new settings service or schema.

## 3. Desktop request lifecycle

The ordinary desktop path submits text or an STT transcript to
`RaphaelController`, then into the central `RaphaelOrchestrator` loop. The
controller also handles local voice controls and deterministic intents before
starting an LLM request. At a high level:

```mermaid
sequenceDiagram
    actor User
    participant HUD as PyQt6 HUD / controller
    participant Voice as Voice pipeline
    participant Controller as RaphaelController
    participant LLM as Core / provider routing
    participant Tools as Tool orchestration / executor
    participant OS as Capability modules / Windows
    User->>HUD: Text or voice request
    opt Voice input
        Controller->>Voice: VAD/wake gate and STT
        Voice-->>Controller: Transcript
    end
    HUD->>Controller: Submit message / dropped file
    Controller->>LLM: process_message_events()
    LLM->>LLM: Build prompt/context, sanitize history, initialize task
    LLM-->>Controller: Stream token/progress/tool/final events
    opt Tool call
        LLM->>Tools: Tool name and arguments
        Tools->>OS: Execute a capability
        OS-->>Tools: Result or error
        Tools-->>LLM: Tool result
        LLM->>LLM: Continue tool loop (up to 25 rounds)
        LLM-->>Controller: Final task event
    end
    opt Speech output enabled
        Controller->>Voice: Filter/queue response for TTS
    end
    Controller-->>HUD: Update transcript, steps, response and state
    HUD-->>User: Display response
```

Concrete calls are `RaphaelController._on_chat_submit()` /
`_submit_message()` → `RaphaelController._process_llm()` →
`RaphaelOrchestrator.process_message_events()` →
`_process_message_events_raw()`. `_submit_message()` recognizes built-in
sleep/wake/mute/exit/reset commands and tries `orchestrator.local_intents` before
launching the worker thread. The event generator emits typed token, thinking,
tool-start/result/error, task-complete/error, and interruption events; the
controller updates the log/status ticker and emits final output to the HUD.

Each user turn writes history before calling the LLM, compacts/selects context,
sanitizes tool history, creates a task checkpoint, and loops for up to 25
tool-call rounds. `process_message_events()` passes the raw generator through
`orchestrator.event_adapter.stream_with_events()`, which also publishes typed
events to `orchestrator.event_bus.EventBus`; event subscribers (controller,
metrics, and other features) do not need direct imports of the producer.
The loop guard and request budget can stop repetitive or
over-budget execution; the budget is 30 seconds or 4096 estimated tokens.
Vision file drops use a vision call without tools on that first round. Calls in
`PARALLEL_SAFE_TOOLS` may run concurrently (up to five workers); other calls
run sequentially. Results return to the LLM for the next round. No microphone
means chat-only mode remains available.

Proactive, background, and user work use separate processing lanes. A new user
request invalidates lower-priority proactive/background result generations so
stale results are not delivered over newer user work; that generation change
does not necessarily cancel the underlying work.

## 4. LLM routing and failure handling

`orchestrator/core.py` is the LLM client and central response/tool-call loop. It
selects a backend through `orchestrator/endpoint_registry.py`. On provider failure,
it classifies errors with `orchestrator/error_classifier.py` and may retry or fail
over to another configured provider. `FailoverReason` distinguishes categories
such as billing, rate limit, authentication, and context overflow. The private
`_is_llm_error` response-content detector lives in `orchestrator/core.py`.

The endpoint registry, provider configuration, error classification, and core
retry behavior form a connected subsystem: provider availability and error
classification affect whether a request retries, moves to a fallback, or returns
an error. Keep these decisions observable in logs and tests during a backend
migration.

`providers/provider.json` is a provider catalog used for endpoint discovery and
settings autocomplete; it is not the active endpoint list. `endpoint_registry`
loads configured endpoint definitions and text/vision priorities from user
settings. `orchestrator/provider_catalog.py` reads the provider catalog, while
`orchestrator/agent_models.py` applies per-agent model overrides/priority
selection when an agent execution path requests a dedicated client.

## 5. Agents, delegation, and task routing

The checked-in agent implementation is smaller than older repository prose
suggests. `agents/base_agent.py` defines `BaseAgent`; `agents/dynamic_agent.py`
defines `DynamicProfileAgent`; `agents/__init__.py` maintains `_AGENT_REGISTRY`.
`discover_agents()` syncs client-created MCP profiles from
`orchestrator/mcp_agent_profiles.py`. There are no built-in coding/browser/
researcher/desktop agent classes in this checkout, and a fresh registry can be
empty until profiles are created.

`orchestrator/agent_orchestrator.py` contains `select_agent()` and
`route_to_agent()` with confidence scoring, a routing cache, and per-agent LLM
creation. However, the current primary `RaphaelOrchestrator` request path does
not call `route_to_agent()`; it runs the central LLM/tool loop. Do not diagram
automatic agent routing as a mandatory step on every chat request.

The profile/delegation implementation remains in the source tree, but its
`agent` and `delegation` modules are not in the local callable-tool allowlist.
The desktop LLM therefore does not receive Raphael-local delegation tools.
`run_raphael_agent` remains a separate stateless operation on Raphael's inbound
MCP server and is restricted to client-created profiles.

`orchestrator/agent_models.py` applies `[agents.models]` settings overrides or
the configured text/vision endpoint priorities when those agent execution
paths create an agent-specific LLM. The MCP profile storage/permissions/cache
details are in [MCP integrations](#9-mcp-integrations-both-directions-end-to-end).

## 6. Tools: registration, discovery, and execution

At runtime, `orchestrator/tools/__init__.py` explicitly imports the approved
Windows tool modules, validates each module's schema/callable pairing, then
merges schemas and callables discovered from configured MCP servers. A
`ToolRegistration` binds a local schema, callable, and module. Local modules
outside the allowlist are not imported by the callable-tool registry; their
presence in the source tree does not make them LLM-callable.

The local allowlist is `clipboard`, `system`, `tts`, `ui`, `screen`, `desktop`,
`audio`, and `power`. The `system` module is further filtered to explicitly
approved desktop operations. No local generated-tool discovery is performed.
The loader checks each declared schema against a same-named callable, skips
malformed/duplicate entries, retries failed module imports on later access,
and exposes diagnostics via `get_registry_diagnostics()`.

In the inspected runtime, these eight modules registered 64 local schemas. The
installed `mcp-win-stdio` 0.5.8 gateway exposed 19 additional schemas through
stdio. Both counts are snapshots, not constants: local registrations can change
with source changes, while MWS schemas are discovered from the installed package
and may evolve independently. The local tool-name inventory is in
section 15; the live MWS gateway names
are listed in [MWS integration](#92-raphael-as-an-mcp-client-inbound-tool-discovery).

`orchestrator/tool_orchestrator.py` classifies queries into Windows capability
domains or MWS/general-purpose work. Desktop requests receive matching local
schemas; general-purpose requests receive MWS schemas when MWS is configured.
There is no general-purpose local fallback. Explicit allowlists and
`include_mcp=False` remain hard exclusions. `orchestrator/tool_audit.py` checks
for phantom prompt references, unreachable registered tools, weak descriptions,
and registry-load errors.

`tools_meta/registry.json` and `tools_meta/manager.py` remain separate
tool-lifecycle/marketplace metadata systems. They do not add callable tools to
the LLM registry.

`ToolExecutor.execute()` is the common local/MCP tool invocation boundary:
it checks cancellation, invalidates file caches before writes, serves fresh
TTL/mtime-keyed results where configured, refreshes the map after MCP discovery
changes, resolves the callable, applies `evaluate_tool_call()`, requests GUI
confirmation through the controller when required, invokes the callable,
runs plugin hooks, records redacted usage, and returns a string result. Its
read-only TTL and file mtime caches are optimizations, not authorization or
correctness checks.

Windows implementations are distributed across runtime tool modules and
`modules/`; the `modules/` package also contains direct-call helpers and
capabilities that are intentionally not exposed as general-purpose tools.
Tool-to-module relationships should be followed from the actual registered
callable; names alone do not guarantee a one-to-one mapping.

Useful references:

- `docs/tool-core-manifest.md` — historical inventory; it may describe tools
  that are no longer registered and is not the source of runtime availability.
- `docs/tool-core-audit-and-pruning-plan.md` — audit and pruning context.
- `orchestrator/tools/__init__.py` — runtime schema/callable registry.
- `orchestrator/tool_audit.py` — runtime reachability audit.
- `tools_meta/registry.json` and `tools_meta/manager.py` — separate tool
  lifecycle metadata.

## 7. Voice and device capabilities

The voice path is centered on `modules/voice_pipeline.py`, with STT and TTS
components in `modules/stt.py`, `modules/tts.py`, and `modules/tts_engines.py` /
`modules/tts_registry.py`.

### Speech-to-text

`modules/stt_backends/` contains the WinRT streaming backend, local Whisper, and
Groq options. Backend selection is configurable. The optional VAD/wake-word gate
is not suitable for streaming-only WinRT; settings such as
`STT_PROCESS_ISOLATION`, `STT_PREFERRED_BACKENDS`, and `STT_WAKE_WORDS` affect
backend and wake/VAD behavior. WinRT must remain in the main process when
`STT_PROCESS_ISOLATION` is disabled because it uses main-process COM.

### Text-to-speech

TTS uses `tts_engines.py` and `tts_registry.py`; edge-tts is the default engine
described by the repository configuration. The selected engine and availability
affect whether responses are spoken or only shown in the HUD.

### Native Windows features

`modules/win32_native.py` supplies direct Windows integration through mechanisms
including `ctypes`, `pywin32`, `comtypes`, `psutil`, `pycaw`, and `plyer`.
The current README describes the Python native layer as the Windows integration
path. A separate C# bridge design is discussed in an architecture draft, but a
corresponding `hybrid/` implementation directory is not present in this checkout.

## 8. Memory, state, and proactive behavior

Persistent memory is file-based and supports private and team scopes, each with a
`MEMORY.md` index. SQLite/FTS5-backed memory functionality is implemented around
`orchestrator/memory_agent.py`, `memory/memory_manager.py`, and
`memory/sqlite_store.py`. Raphael history is persisted by the orchestrator;
memory updates/consolidation can run after interactions or during idle periods.
Startup loads memory, resumes applicable task/session context, and can compose a
startup briefing. Knowledge files and goals are separate local stores. These
are distinct from ephemeral conversation context and MCP agent-profile storage.

Autonomy and background behavior are in modules such as
`orchestrator/proactive_engine.py`, `orchestrator/loop_guard.py`, and
`orchestrator/health_monitor.py`. The loop guard and health monitor are important
operational boundaries: modernized automation should retain limits against
runaway loops and keep health failures visible.

### Adjacent runtime subsystems

These are supporting capabilities around the main interaction path; not every
request uses every subsystem.

| Subsystem | Repository area | Role in the system |
|---|---|---|
| Background work and task tracking | `orchestrator/background.py`, `orchestrator/task_manager.py`, `orchestrator/background_reviewer.py`, `controller/processing_lanes.py` | Internal work lanes, task state/results, and background review. The previous local task/delegation callables are not in the current tool registry. |
| Workflows and routines | `workflows/`, `orchestrator/routines.py`, `orchestrator/` routine modules | Internal named/reusable sequences and their execution. General-purpose workflow authoring/execution is routed through MWS. |
| Scheduled jobs | `cron/` | Scheduler and persisted/runtime job coordination for recurring or time-triggered work. |
| Plugins, skills, and marketplaces | `plugins/`, `orchestrator/plugin.py`, `orchestrator/skill_registry.py`, `skills/`, `tools_meta/marketplace.py` | Extension points, discoverable skill content, and tool marketplace metadata; these are separate from registered callable tools and MCP servers. Remote marketplace integration is configuration-gated. |
| Music/audio | `audio/`, `modules/audio_playback.py`, `modules/tts*` | Local playback of audio files and speech output; general music-library and online music tools are not in the callable registry. |
| Browser/web/file actions | `actions/browser_control.py`, `actions/web_search.py`, `actions/web_fetch.py`, `actions/file_processor.py`, `modules/` browser integrations | These implementation modules may remain in the source tree, but general web/file operations are not registered locally; use MWS. |
| Market analysis utilities | `market_profile_analyzer.py`, `stock_monitor.py`, `market_analysis_system/` | Standalone/adjacent financial-analysis code in the repository; these paths are not called from the primary `main.py` desktop launch path and are not listed as Python packages in `pyproject.toml`. |
| Startup and runtime health | `orchestrator/startup.py`, `orchestrator/startup_briefing.py`, `orchestrator/health_check.py`, `orchestrator/health_monitor.py`, `orchestrator/updater.py` | Startup checks/briefing, capability health, monitoring, and update-related orchestration. |
| UI and event integration | `ui/raphael_ui.py`, `ui/main_window.py`, `ui/hud_canvas.py`, `ui/log_widget.py`, `ui/settings_dialog.py`, `orchestrator/event_bus.py`, `orchestrator/event_payloads.py`, `orchestrator/event_adapter.py` | HUD facade/window/panels; settings and status; typed/synchronous/asynchronous events for tool, task, memory, agent, and system lifecycle signals. |
| Native acceleration | `crates/raphael_core/`, `modules/native_core.py` | Optional native/Rust-assisted path. CLI `doctor` checks whether the native core is available; Python remains the app's primary orchestration layer. |
| Goals and reference knowledge | `goals/`, `knowledge/`, `memory/` | Separate goal, static knowledge, and persistent memory stores. Local stores still support internal app logic but their former general-purpose callable tools are not exposed. |

## 9. MCP integrations: both directions, end to end

MCP is not one subsystem. Raphael implements two independent stdio integrations:

1. **MCP server:** an external MCP host starts Raphael; Raphael exposes its tools
   and stateless agent-profile operations to that host.
2. **MCP client:** the desktop Raphael process starts user-configured external
   MCP server processes; their tools are adapted and offered to Raphael's own
   LLM/agent tool loop.

The client and server paths share tool naming, policy, usage telemetry, and some
agent restrictions, but they have different processes, schemas, entry points,
and data flows. The external-server side is stdio/subprocess based in this
checkout; this is not evidence of remote HTTP/SSE MCP client support.

### 9.1 Raphael as an MCP server (outbound exposure)

#### Entrypoints and transport

The stdio server implementation is `raphael_mcp_server.py` (`RaphaelToolsMCP`).
It registers MCP `tools/list` and `tools/call` request handlers using the MCP
Python SDK and runs `stdio_server()`. Standard output is reserved for JSON-RPC;
logging is directed to standard error. Qt is put in offscreen mode so importing
the tool/app stack does not try to open the HUD in a headless client process.
The current server registers tool handlers only; it does not expose MCP
resources or prompts in this implementation.

Supported entrypoints include:

- `python main.py --mcp` — `main.py` imports the module server and runs its
  singleton `mcp`.
- `raphael mcp` / `raphael server` — CLI dispatches to `raphael.server.main`.
- `python -m raphael.server` (also the `raphael-mcp` entrypoint) — parser sets
  profile and permission environment, creates a `RaphaelToolsMCP`, and runs it.
- `raphael guide` / `raphael config` — prints client configuration snippets.

There is no HUD confirmation dialog in the default stdio process. Launching
Raphael as an MCP server is a separate process/surface from using it
interactively. The server can expose native tools without starting an LLM
request; profile-agent execution does require a usable configured LLM endpoint.

#### Export profiles and schema selection

`RaphaelToolsMCP` supports three named profiles:

| Profile | What `tools/list` exposes |
|---|---|
| `gateway` (default) | Eight compact meta-tools for search, describe, call, and client-created stateless agent profiles. The server separately builds a catalog from registered Windows tools for those meta-tools to address. |
| `core` | Direct schemas selected from `CORE_FALLBACK_TOOLS` plus `UNIVERSAL_CONTROL_TOOLS`. |
| `all` | All schemas selected by the tool registry, excluding external `mcp_*` client tools. |

`RAPHAEL_MCP_EXPORT_PROFILE` selects a profile when not explicitly passed.
`RAPHAEL_MCP_EXPORT_TOOLS` supplies a comma-separated explicit allowlist; the
constructor also accepts an allowlist. With an explicit allowlist, the server
exports direct tool schemas, even if the profile string is `gateway`. The
allowlist/profile is not a request-time search filter.

For direct profiles, `_build_mcp_tools()` converts the Raphael OpenAI-style
function schema (`name`, `description`, `parameters`) to MCP `Tool` objects
(`name`, `description`, `inputSchema`) and removes malformed/duplicate names.
These exports do not include external MCP tools: `include_mcp=False` is used.

#### Gateway surface: exact eight tools

In the default gateway profile, the eligible registered Windows tool catalog is
kept server-side and the MCP client sees these eight tools:

| Gateway tool | End-to-end behavior |
|---|---|
| `search_raphael_tools(query="", limit=20)` | Case-insensitive substring match in catalog tool name/description; empty query lists catalog entries. Limit is clamped to 1–50. Returns name/description summaries. |
| `describe_raphael_tool(name)` | Returns exact tool name, description, and `inputSchema`; unknown names return MCP `isError`. |
| `call_raphael_tool(name, arguments={})` | Looks up the exact catalog name and invokes its registered callable through the same policy/execution handler as direct exports. |
| `list_raphael_agents()` | Lists client-created MCP agent profiles (not the whole built-in agent registry). |
| `create_raphael_agent(name, role, instruction, tips?, allowed_tools?)` | Validates and atomically persists a profile; it is isolated from user memory. |
| `edit_raphael_agent(name, role?, instruction?, tips?, allowed_tools?, reset_allowed_tools?)` | Updates fields, increments version, and syncs the dynamic agent registry. |
| `delete_raphael_agent(name)` | Deletes a client-created profile; returns an error if not found. |
| `run_raphael_agent(agent, task, timeout_s=60, use_cache=false)` | Runs a created profile in stateless mode; timeout is clamped to 5–300 seconds; caching is opt-in. |

The gateway catalog is selected from the full registered catalog then filtered
through `is_stateless_tool_blocked()`. Blocked tool names/prefixes include
`memory_*`, `knowledge_*`, `mcp_*`, memory/knowledge/goal operations, and nested
agent/delegation operations; blocked source modules are also excluded. The
compact gateway therefore avoids sending hundreds of schemas to the host without
making those tools callable through the gateway.

The implementation applies name-based exclusions and also attempts source-module
exclusions. Before relying on module attribution as a privacy boundary, verify
that each call site supplies the source field expected by the filter; the
runtime registration object exposes a `module_name` field. Name-based exclusions
remain the primary explicit denylist and should be tested whenever tools are
added or renamed.

#### Direct tool execution, permission decisions, and results

`_execute_registered_tool()` is the common path for a direct exported tool and a
gateway `call_raphael_tool` request:

1. Resolve the name against `_tool_map`; unknown names are recorded as failed
   and returned as MCP `isError`.
2. Resolve registration kind/provider and evaluate
   `orchestrator.policy.evaluate_tool_call()`.
3. If in `read_only` mode, require the tool's risk tier to equal `read`; all
   other tiers are denied, independently of the ordinary confirmation path.
4. If policy requires confirmation, use the configured
   `confirmation_provider`; the default stdio server has none, so calls needing
   confirmation are denied unless the caller supplied an accepted
   `confirm=true` argument to the policy-classified tool.
5. Execute coroutine functions asynchronously and synchronous functions with
   `asyncio.to_thread()`.
6. Normalize the result to MCP text content: `None` becomes `OK`; strings remain
   strings; dictionaries/lists are JSON formatted; other values are stringified.
   Tool errors, invalid arguments, denials, and unknown names are returned with
   `isError=true`.
7. Record redacted usage metadata (tool name, caller surface, provider kind,
   outcome, duration) through `orchestrator/tool_usage.py`. Arguments, prompts,
   and results are not persisted by that recorder.

The CLI-generated integration snippet is read-only and passes
`--read-only`; the server implementation's fallback when launched without a
mode flag is `read_write`. `--read-write` or `RAPHAEL_MCP_PERMISSION_MODE`
explicitly selects that mode. Treat the generated read-only config as the
recommended client setup and do not infer that every direct invocation defaults
to read-only.

#### Stateless profile storage and execution

Profiles are stored separately from private/team memory in
`DATA_DIR/mcp_agent_profiles.json`. `orchestrator/mcp_agent_profiles.py` uses a
process-local reentrant lock and writes through a temporary file, `fsync`, and
atomic replacement. Names are normalized to lowercase and must match the
2–40-character name pattern; role and instruction are required. Corrupt profile
JSON raises `ProfileStorageError` and is preserved rather than silently
overwritten.

`allowed_tools` has three meanings that must remain distinct:

- `null` / omitted: inherit the dynamic agent's normal query-based tool
  selection.
- `[]`: explicitly expose no tools.
- a non-empty list: restrict to those exact tool names.

Editing increments `version` and updates `updated_at`; CRUD synchronizes
`agents._AGENT_REGISTRY` with `DynamicProfileAgent`. The gateway list operation
enumerates client-created profiles only. `run_agent_stateless()` rejects names
that are not profiles, even if a built-in agent with a similar name exists.

Each run builds a `ToolExecutor`, removes blocked tools and (when requested)
tools outside the profile allowlist, then enters `stateless_agent_mode`. That
context disables agent-memory load/write and nested MCP/delegation access;
read-only runs additionally filter schemas and executor functions to the
`read` risk tier. A thread event supports cooperative cancellation when the
gateway timeout fires; the agent checks it between LLM/tool rounds. With
`use_cache=true`, results are cached for five minutes under a key containing
profile name/version, read-only mode, and task text. Default is false because a
cached answer may be stale or inappropriate for side-effecting work.

### 9.2 Raphael as an MCP client (inbound tool discovery)

#### Configuration and server process trust boundary

The MWS connector is auto-discovered when enabled and installed. Discovery order
is the Raphael-managed runtime at `DATA_DIR/mws-runtime`, the active Python
environment (for a non-frozen app), then the `mws` executable on `PATH`.
Settings → MWS MCP can also configure/enable/disable the gateway and other
MCP servers. These definitions persist under `config.MCP_SERVERS` in
`settings.toml`; the legacy `MCP_SERVERS_JSON` field is still accepted by the
connector registry but is not written by Settings. Entries contain `name`,
`command`, `args`, `env`, `cwd`, and `enabled`. A user entry named `mws`
overrides auto-discovery.

MWS is optional and separately distributed (`mcp-win-stdio[all]`). Raphael
defaults its integration setting to enabled, promotes installation in Settings,
and deliberately does not expose a local general-purpose fallback when MWS is
missing or disabled. The installer uses a `QThread` to create a per-user venv,
install/upgrade the full MWS suite, verify its import, and report pip output and
the child process ID. The user can cancel an active install; saving settings
while installation is running is blocked. On successful save, Raphael updates
the runtime configuration and resets the MCP registry so the next schema
discovery starts a fresh gateway process.

The command and arguments launch a local child process under the current user's
account. Configure only servers you trust; this is a process-execution boundary,
not a sandbox. The implementation uses MCP SDK stdio transport; the current
client code does not configure remote URLs or HTTP transports.

#### Lazy connection and tool discovery

The runtime path is:

```mermaid
sequenceDiagram
    participant Settings as settings.toml / Settings UI
    participant Registry as MCPConnectorRegistry
    participant Manager as MCPManager
    participant Adapter as MCPToolAdapter
    participant Child as MWS or configured MCP child process
    participant Tools as Raphael tool registry
    participant Core as ToolOrchestrator / ToolExecutor
    Settings->>Registry: MCP_SERVERS list (name/command/args/env/cwd/enabled)
    Core->>Tools: get_tool_schemas() or get_tool_map()
    Tools->>Manager: lazy _load_mcp_tools()
    Manager->>Registry: load enabled configurations
    Manager->>Adapter: one connection + adapter per enabled server
    Adapter->>Child: stdio initialize, then tools/list
    Child-->>Adapter: MCP tool names/descriptions/inputSchema
    Adapter-->>Tools: mcp_<server>_<tool> schemas + callables
    Tools-->>Core: merged Windows and MCP schemas
    Core->>Adapter: invoke selected prefixed tool
    Adapter->>Child: tools/call(original_name, arguments)
    Child-->>Adapter: MCP result/error
    Adapter-->>Core: joined text result
```

The implementation stages are:

1. `MCPConnectorRegistry` auto-detects MWS, then parses user `MCP_SERVERS` list
   or mapping forms and accepts a JSON string. User entries override matching
   built-ins; legacy `MCP_SERVERS_JSON` is read with a deprecation warning.
2. `MCPManager` constructs one `MCPServerConnection` and `MCPToolAdapter` per
   enabled entry. Connections are lazy: the adapter initializes the child when
   schemas are first requested.
3. `MCPServerConnection` creates MCP SDK `stdio_client` and `ClientSession`
   contexts, calls `initialize()`, then `list_tools()`. It has a per-connection
   async lock and a `health()` ping operation; the manager does not run a
   periodic health-poll loop.
4. `MCPToolAdapter` caches discovered definitions and adapts each input schema
   to an OpenAI function schema. Function names use
   `mcp_<server_name>_<tool_name>` to avoid collisions. It creates a sync
   callable for each schema, bridged to a persistent background asyncio loop.
   Returned text content is joined into one string; other content blocks are
   stringified rather than preserved as typed/image/resource payloads. The
   adapter's callable logs failures and returns an `Error: ...` string to the
   tool executor.
5. `orchestrator.tools.get_tool_schemas()` and `get_tool_map()` merge MCP
   schemas/callables with the approved local Windows tools. The registry tracks
   an MCP generation counter; `LLMClient` refreshes cached schemas and executor
   maps after discovery changes.
6. `ToolOrchestrator` selects local Windows schemas for Windows actions and MWS
   schemas for general-purpose queries. Unclassified requests get the four
   basic MWS discovery/dispatch functions; queries classified as MWS work get
   the full discovered MWS gateway surface. The default selector does not add
   MWS schemas to unrelated audio/desktop requests. `include_mcp=False`
   excludes MCP schemas; explicit `True` is an opt-in to all configured MCP
   schemas, including manually configured non-MWS servers.
7. `ToolExecutor` dispatches the selected prefixed name to the adapter callable.
   MCP names are high-impact under `orchestrator.policy`, so the normal tool
   executor requires confirmation (or denies if no confirmation provider is
   wired).

#### MWS gateway and child-server catalog

Raphael launches one MWS gateway process, not one process per MWS capability.
MWS discovers and supervises its child servers and routes tool invocations to
them. The MWS project lists these 11 built-in servers: Arch, DB, Excel,
Excel-DB, Explorer, Git, RAG, SSH, TSC, Terminal, and Word. Its current catalog
contains 243 child tools; child packages/processes are managed by MWS and are
not imported into Raphael.

| MWS server | Capability area | Catalog tools |
|---|---|---:|
| Arch | Codebase architecture, execution traces, ERDs, and impact analysis | 5 |
| DB | Database connections, schema inspection, queries, migrations, and diagnostics | 37 |
| Excel | Workbook inspection/editing, querying, reconciliation, and export | 45 |
| Excel-DB | Spreadsheet/database transfer, cross-source queries, reconciliation, and migration | 11 |
| Explorer | Workspace navigation, code search, file inspection, and scoped edits | 16 |
| Git | Repository state, branches, commits, worktrees, conflicts, and GitHub CLI workflows | 46 |
| RAG | Indexing and retrieval across local/remote repositories and documentation | 11 |
| SSH | Remote command execution, jobs, PTY, SFTP, tunnels, and service operations | 34 |
| TSC | Persistent TypeScript watcher diagnostics | 12 |
| Terminal | Bounded local command execution and pipelines | 6 |
| Word | Structured DOCX creation, inspection, editing, and PDF conversion | 20 |

These counts total 243 in the inspected MWS repository catalog. The exact tool
names and schemas belong to each installed child package; MWS's search and
describe functions are the live authority. See the [MWS complete tools
reference](https://github.com/indala/mcp-win-stdio/blob/main/docs/tools-reference.md)
for the versioned child-tool catalog.

MWS exposes a compact meta-tool interface to Raphael. The installed
`mcp-win-stdio` 0.5.8 package returned these 19 schemas during this
recheck; Raphael discovers them at runtime rather than hard-coding the full
list:

`call_tool`, `create_engineering_report`, `delete_workflow`, `describe_tool`,
`get_active_sessions`, `get_server_prompt`, `list_server_prompts`,
`list_server_resource_templates`, `list_server_resources`, `list_servers`,
`list_workflows`, `manage_context`, `parallel_execute`,
`plan_engineering_task`, `read_artifact`, `read_server_resource`,
`run_workflow`, `save_workflow`, `search_tools`.

The MWS repository's current source and the published package expose different
gateway surfaces: the source server and README include `call_server` and
`stop_server`, while the installed 0.5.8 package returned 19 schemas without
those two functions. Dynamic discovery is authoritative; do not make Raphael's
routing depend on a fixed tool count or optional meta-tool names.
For routine discovery, schema inspection, and execution, the installed gateway
provides `search_tools`, `list_servers`, `describe_tool`, and `call_tool`.
Additional MWS planning, reporting, resource, and workflow functions are
available when present in the discovered schema.

| Gateway function | Responsibility |
|---|---|
| `search_tools` | Discover child tools by natural-language terms across available servers. |
| `list_servers` | Enumerate or inspect installed/available child servers. |
| `describe_tool` | Retrieve the full schema and documentation for a child tool. |
| `call_tool` | Route one tool invocation through MWS's context, permissions, and child-process supervisor. |
| `plan_engineering_task` | Produce an evidence-oriented multi-server investigation plan without executing it. |
| `parallel_execute` | Run bounded independent or dependency-linked child calls. |
| `create_engineering_report` | Validate gathered engineering evidence and persist a report. |
| `manage_context` | Read or change the MWS session's scoped context stack. |
| `get_active_sessions` | Inspect live metrics for warm child processes. |
| `get_server_prompt`, `list_server_prompts` | Retrieve or enumerate prompt templates exposed by a child server. |
| `list_server_resources`, `list_server_resource_templates`, `read_server_resource` | Discover and read child-server MCP resources. |
| `read_artifact` | Page through large results spilled to an artifact. |
| `list_workflows`, `save_workflow`, `run_workflow`, `delete_workflow` | Discover, persist, execute, and remove reusable MWS workflows. |

#### Reliability, retry, and duplicate/loop handling

- Failed adapter discovery is not permanently sticky: it tracks failures and
  retries after exponential cooldown (default base 5 seconds, capped at 30
  seconds). `refresh_tools()` invalidates the schema cache.
- `list_tools()` retries once after a transport failure by reconnecting.
- `call_tool()` does **not** replay a dispatched call after a transport failure:
  the remote side effect may have occurred, so the result is reported as an
  unknown outcome and the connection is re-established only for future calls.
- An MCP result marked `isError` becomes an execution error; text blocks are
  joined into one string for Raphael's executor. The current client path is
  limited to tool discovery/calls (plus ping); it does not proxy MCP resources
  or prompts into Raphael.
- Active managers are closed at interpreter exit; the MCP SDK stdio teardown
  handles child/process-tree cleanup on Windows.
- By default, general-purpose queries route through MWS only; manually
  configured non-MWS servers require an explicit tool allowlist or broad MCP
  opt-in.
- MWS tools that proxy Raphael back into itself (`mcp_mws_raphael_*`) are
  filtered from every selection mode to prevent recursive call loops.
- Raphael does not fall back to its retired local file/web/code/data tools when
  MWS is unavailable.
- `reset_mcp_tools()` closes connections, clears cached schemas/maps, and bumps
  the generation counter. MCP-derived cached tool results include the generation
  in their cache key where those cache entries are configured.

The desktop Settings layer persists configuration, but changing settings does
not by itself prove a live connection has been reloaded; the tool-registry reset
path is the explicit connection/cache invalidation mechanism.

### 9.3 Boundaries and compatibility notes

- MCP is a schema and invocation bridge, not an independent LLM provider. The
  external server does not receive Raphael's full agent loop unless Raphael is
  explicitly invoked as a tool/server.
- Server export profiles exclude client-configured external MCP schemas. This
  prevents automatically re-exporting connected servers through Raphael's
  gateway.
- Stateless agents block user memory, knowledge, goals, MCP tools, and
  delegation. Gateway direct tool calls are filtered to the stateless catalog
  and separately policy-checked.
- The MCP Python SDK currently exposes the schema field as `input_schema`
  internally while its wire-format key remains `inputSchema`; Raphael's client
  normalizes both SDK attribute spellings to the adapter's JSON schema format.
- The MWS gateway is separately versioned and dynamically discovers its
  functions. The 19 names recorded here describe the installed 0.5.8 package,
  not a fixed contract. Raphael discovers the functions at runtime.
- `docs/mcp-guide.md` may drift from current implementation. Verify setup,
  agent-profile behavior, and gateway export profiles against the source before
  treating its examples as authoritative.
- Relevant tests include `tests/test_raphael_mcp_gateway.py` (gateway surface,
  stateless restrictions, loop filtering, profiles, read-only mode, caching)
  and `tests/test_mcp_phase5.py` (config parsing, manager wiring, retries,
  reconnect/no-replay, cleanup).

### 9.4 MCP function-level map

These are the principal functions that implement the MCP request and connection
paths; the local tool inventory is in section 15 and the MWS gateway inventory
is in section 9.2.

| File | Function/class methods | Responsibility |
|---|---|---|
| `raphael_mcp_server.py` | `_resolve_export_schemas`, `_build_mcp_tools`, `_build_gateway_tools`, `_format_result`, `_is_gateway_allowed_tool` | Build direct schemas, define the compact gateway contract, filter its catalog, and serialize results. |
| `raphael_mcp_server.py` / `RaphaelToolsMCP` | `__init__`, `_ensure_loaded`, `_register_handlers`, `_handle_gateway_call`, `_execute_registered_tool`, `_serve`, `run` | Configure profiles/policy; lazily prepare catalog and tool map; serve `tools/list` / `tools/call`; dispatch requests and lifecycle. |
| `orchestrator/mcp/connectors.py` / `MCPConnectorRegistry` | `_load_custom_configs`, `_apply_raw_entries`, `get_active_servers`, `register_server`, `list_all_servers` | Normalize persisted/legacy configs, preserve enabled state, expose connector definitions. |
| `orchestrator/mcp/client.py` / `MCPServerConnection` | `initialize`, `_initialize_unlocked`, `ensure_connected`, `_reconnect`, `health`, `list_tools`, `call_tool`, `close`, `_cleanup_unlocked` | Spawn/initialize one stdio MCP session, discover/call tools, ping, reconnect, and tear down process resources. |
| `orchestrator/mcp/mcp_tools.py` / `MCPToolAdapter` | `get_schemas`, `get_tool_map`, `health`, `_refresh_tools`, `refresh_tools`, `_make_executor`, `_adapt_schema` | Cache remote tool metadata, adapt schemas and names, create sync tool callables, and retry discovery. |
| `orchestrator/mcp/mcp_tools.py` / `MCPManager` | `initialize`, `all_initialized`, `get_all_schemas`, `get_tool_map`, `close` | Own all configured connections/adapters and aggregate or close them. |
| `orchestrator/mcp_agent_profiles.py` | `list_profiles`, `get_profile`, `create_profile`, `edit_profile`, `delete_profile`, `_sync_registry` | Validate, persist, version, and register client-created profiles. |
| `orchestrator/agent_orchestrator.py` | `list_stateless_agents`, `run_agent_stateless` | List/run MCP-created profiles; the latter applies read-only/stateless restrictions, timeout cancellation context, and optional result cache. |
| `orchestrator/tools/__init__.py` | `_load_mcp_tools`, `are_mcp_tools_initialized`, `get_mcp_generation`, `reset_mcp_tools`, `get_tool_schemas`, `get_tool_map` | Merge live MCP schemas/callables, signal discovery changes, and reset connection/cache state. |
| `orchestrator/tool_orchestrator.py` | `classify_query_domains`, `select_tool_schemas` | Select Windows schemas or route general-purpose queries to the MWS gateway; non-MWS servers are opt-in. |
| `orchestrator/policy.py` / `orchestrator/tool_usage.py` | `get_tool_risk_tier`, `evaluate_tool_call`, `permission_message`, `record_tool_usage`, `get_tool_usage_summary`, `clear_tool_usage` | Classify/decide access and record redacted usage outcomes. |

## 10. C# bridge: draft, not current runtime

`docs/architecture/bridge-framework.md` describes a C# bridge using JSON over
stdin/stdout and refers to paths such as `hybrid/bridge.py` and
`RaphaelBridge.exe`. However, the current checkout has no `hybrid/` directory;
`modules/win32_native.py` explicitly describes the pure-Python Windows native
helpers as replacing the C# bridge and states there is no .NET /
`RaphaelBridge.exe` dependency. Treat the bridge document as a draft or
historical design, not evidence that the C# bridge is currently shipped or
called by the app.

There are stale bridge references in tool prose: `orchestrator/tools/native/audio.py`
describes a “C# media bridge,” but its callable delegates to
`modules/audio_playback.py`, which uses `ctypes.windll.winmm.mciSendStringW`
(Windows MCI). A bridge-unavailable phrase in its error string and an example
`hybrid/bridge.py` path in `dev_tools.py` are also not proof of an actual bridge
implementation.

The draft identifies these issues in the proposed/previous bridge implementation:

- Some C# dispatch methods do not have Python wrappers.
- `LazyBridge.call` catches exceptions and returns `None`, which can make bridge
  failures indistinguishable from legitimate empty results.
- There is no complete version/manifest handshake between Python and C#.
- A global lock can serialize slow bridge calls.
- Availability may be cached by callers at import time, and callers use
  hand-wired imports/fallbacks rather than a single provider registry.

Its manifest, generated stubs, provider registry, reflective dispatch, and
restart/recovery behavior must not be assumed to exist. If bridge-based
capabilities are reintroduced, first reconcile this draft with the checked-out
implementation and deployment artifacts.

## 11. Build, packaging, and tests

The primary runtime is Python 3.11+ (the project also documents Python 3.14).
`build_app.py` packages the desktop application with PyInstaller; the installer
is assembled through Inno Setup (`raphael.iss`). `assets/` contains application
icons and model assets; `bin/` contains bundled FFmpeg executables and DLLs.
Keep Python dependencies and bundled assets aligned across these build paths.
The bridge draft describes a separate C# project, but no such project directory
is present in this checkout.

Tests use pytest under `tests/`. `tests/conftest.py` sets isolated runtime
directories before configuration is imported. The README documents `ruff` for
linting and the test suite as the primary project checks. Windows GUI, audio,
COM, and device-dependent paths may require a real Windows user session and are
not equivalent to headless orchestration tests. The root-level `test_stt.py` is
an interactive microphone comparison utility (Moonshine and Groq), separate
from the pytest suite.

## 12. End-to-end flow summary

```text
Startup:
  main.py
    -> resolve paths and load layered config
    -> desktop: RaphaelUI -> RaphaelController -> RaphaelOrchestrator
    -> MCP: raphael.server / raphael_mcp_server.py stdio server

Interactive request:
  user -> HUD/controller -> (optional STT) -> local commands/intents
        -> RaphaelOrchestrator event loop -> LLMClient/endpoint
        -> selected tool -> ToolExecutor/policy/cache
        -> approved Windows module OR MWS gateway for general-purpose work
        -> tool result -> LLM loop -> typed stream events -> HUD/(optional TTS)

MCP gateway request:
  external host -> stdio JSON-RPC -> Raphael tools/list + tools/call handlers
                 -> profile/export catalog -> policy -> registered tool or
                    stateless profile operation -> MCP text result

MCP client request:
  Raphael tool registry -> configured child process via stdio
                         -> initialize/list_tools -> prefixed schemas in LLM
                         -> tools/call -> remote result/error
                         [no automatic replay after ambiguous transport failure]
```

## 13. Modernization-sensitive seams

These are architectural observations to guide investigation, not a prescribed
target stack:

1. **Tool contract and reachability:** tool registry, schema exposure, policy,
   execution, and audit are separate concerns. Define and test a clear contract
   across them before reorganizing the catalog.
2. **Provider routing:** isolate provider-specific request/response behavior
   from orchestration while preserving typed failover reasons and observable
   retry decisions.
3. **Native capability routing:** the current README describes the pure-Python
   Windows native layer; the separate C# bridge document is only a draft in this
   checkout. Reconcile documentation and shipped code before selecting a native
   abstraction or migration target.
4. **Long-running and side-effecting work:** separate UI responsiveness from
   slow tools and native calls; preserve explicit policy and user-confirmation
   behavior for actions that change the desktop or filesystem.
5. **State ownership:** document and migrate configuration, private/team memory,
   SQLite indexes, profile files, and MCP settings independently. They have
   different privacy, lifecycle, and compatibility requirements.
6. **Cross-cutting observability:** correlate a user request through agent
   selection, provider attempts, tool execution, native calls, and final
   response without logging secrets or private memory content.
7. **Windows-specific assumptions:** COM apartment/process constraints, device
   access, PyQt UI lifecycle, packaging, and installer behavior are part of the
   architecture—not incidental implementation details.

## 14. Source map

| Area | Primary references |
|---|---|
| Startup and app mode | `main.py`, `raphael_app/__main__.py`, `raphael/cli.py`, `raphael/server.py`, `config.py`, `_user_settings/paths.py` |
| LLM and failover | `orchestrator/core.py`, `orchestrator/endpoint_registry.py`, `orchestrator/error_classifier.py`, `orchestrator/provider_catalog.py`, `providers/provider.json` |
| Agent/delegation | `agents/`, `orchestrator/agent_orchestrator.py`, `orchestrator/agent_models.py`, `orchestrator/tools/native/delegation.py`, `orchestrator/tools/native/agent.py`, `orchestrator/mcp_agent_profiles.py` |
| Tool inventory and flow | `orchestrator/tools/__init__.py`, `orchestrator/tool_orchestrator.py`, `orchestrator/tool_audit.py`, section 15 |
| Voice | `modules/voice_pipeline.py`, `modules/stt.py`, `modules/stt_backends/`, `modules/tts.py`, `modules/tts_registry.py` |
| Windows capabilities | `modules/win32_native.py`, `modules/` |
| Memory and autonomy | `memory/`, `orchestrator/memory_agent.py`, `orchestrator/proactive_engine.py`, `orchestrator/loop_guard.py`, `orchestrator/health_monitor.py` |
| Controller and events | `controller/raphael_controller.py`, `controller/processing_lanes.py`, `orchestrator/events.py`, `orchestrator/event_adapter.py`, `orchestrator/event_bus.py`, `orchestrator/event_payloads.py` |
| MCP server | `raphael_mcp_server.py`, `raphael/server.py`, `raphael/cli.py`, `orchestrator/mcp_agent_profiles.py`, `orchestrator/policy.py` |
| MCP client | `orchestrator/mcp/connectors.py`, `orchestrator/mcp/client.py`, `orchestrator/mcp/mcp_tools.py`, `orchestrator/tools/__init__.py`, `ui/settings_dialog.py` |
| MCP docs/tests | `docs/mcp-guide.md`, `tests/test_raphael_mcp_gateway.py`, `tests/test_mcp_phase5.py` |
| Bridge proposal | `docs/architecture/bridge-framework.md` (draft; not implemented as a whole) |
| Packaging and tests | `build_app.py`, `raphael.iss`, `assets/`, `bin/`, `tests/`, `tests/conftest.py`, `test_stt.py` |

## 15. Current callable tool inventory

The local callable registry in this recheck contains 64 schemas across eight
approved Windows modules. The MWS schemas are intentionally separate and
dynamic; the installed 0.5.8 package exposed 19, listed in section 9.2.
User-configured non-MWS MCP servers are available only through explicit
configuration/selection and are not part of the default MWS route.

| Runtime tool module | Registered function names |
|---|---|
| `audio` | `play_audio_file`, `stop_audio` |
| `clipboard` | `copy_image_to_clipboard`, `copy_to_clipboard`, `get_clipboard_files`, `read_clipboard` |
| `desktop` | `desktop_environment`, `desktop_network`, `desktop_processes`, `desktop_snapshot_v2`, `desktop_system_info`, `desktop_taskbar`, `desktop_tray`, `get_active_window_info` |
| `power` | `power_hibernate`, `power_lock`, `power_reboot`, `power_shutdown`, `power_sleep`, `show_toast` |
| `screen` | `capture_screen` |
| `system` | `get_system_volume`, `launch_app`, `open_url`, `process_kill`, `process_wait`, `service_list`, `service_start`, `service_stop`, `set_system_volume` |
| `tts` | `tts_list_voices`, `tts_set_voice` |
| `ui` | `get_brightness`, `get_raphael_ui_state`, `hide_raphael_window`, `monitor_get_dpi`, `set_brightness`, `show_raphael_window`, `ui_click`, `ui_close_window`, `ui_double_click`, `ui_drag`, `ui_enum_windows`, `ui_focus_window`, `ui_get_explorer_selection`, `ui_get_monitors`, `ui_get_mouse_position`, `ui_get_screen_size`, `ui_get_system_state`, `ui_get_window_rect`, `ui_hide_window`, `ui_hotkey`, `ui_maximize_window`, `ui_minimize_window`, `ui_move_window`, `ui_press_key`, `ui_resize_window`, `ui_scroll`, `ui_scroll_at`, `ui_set_always_on_top`, `ui_set_window_opacity`, `ui_show_window`, `ui_smooth_move`, `ui_type_text` |

This is the LLM-callable local schema surface, not every function in the source
tree. Retired general-purpose tool modules and their helper code may remain on
disk but are not loaded by the registry. Dynamic MCP inventories must be read
from their connected servers at runtime; source definitions, package versions,
and active installations can differ.

