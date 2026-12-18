# Raphael Architecture

Raphael is a Windows-first desktop assistant built in Python with a PySide6 HUD, a central LLM/tool orchestration loop, a provider-agnostic context engine, local Windows desktop capabilities, an inbound MWS MCP gateway for general-purpose work, and an outbound MCP server mode.

---

## 1. System at a glance

Raphael separates **canonical conversation/task state**, **provider-specific request rendering**, **local Windows capabilities**, and **MWS-backed general-purpose execution**:

- **Desktop runtime:** PySide6 HUD (`ui/`), `RaphaelController`, voice pipeline (`modules/voice_pipeline.py`), and `RaphaelOrchestrator` / `LLMClient` (`orchestrator/core.py`).
- **Context & caching layer (`orchestrator/context/`):** Canonical conversation and checkpoint state (`canonical.py`), immutable execution log and disk-backed artifact store (`store.py`), one-boundary Tier 1/Tier 2 compaction (`compactor.py`), provider-aware request rendering and usage extraction (`renderers.py`), and redacted per-request metrics (`metrics.py`).
- **Local Windows tools:** Eight allowlisted native modules (`audio`, `clipboard`, `desktop`, `power`, `screen`, `system`, `tts`, `ui`) implemented in Python via `modules/win32_native.py` and Windows APIs.
- **Inbound MCP client (`orchestrator/mcp/`):** Connects over stdio only to the optional MWS gateway (`mcp-win-stdio`) for code, files, web, Git, databases, documents, workflows, and foreign MCP servers managed inside MWS.
- **Outbound MCP server (`raphael_mcp_server.py`):** Exposes Raphael's Windows tools and stateless client-created agent profiles to external MCP hosts.

```mermaid
flowchart TD
    User[User: voice or text] --> UI[PySide6 HUD]
    UI --> Controller[RaphaelController]
    Controller --> VP[Voice pipeline: STT and TTS]
    VP --> Controller
    Controller --> Core[RaphaelOrchestrator / LLMClient]
    Core --> Ctx[Context Engine: CanonicalContext, ArtifactStore, Compactor]
    Ctx --> Render[Provider Renderers & Prompt Caching]
    Render --> Providers[Configured LLM Providers]
    Core --> TO[ToolOrchestrator & ToolExecutor]
    TO --> Policy[Policy Engine: evaluate_tool_call / evaluate_wrapped_tool_call]
    Policy --> TM[Tool Registry]
    TM --> Modules[Approved Local Windows Tools]
    Modules --> OS[Windows APIs, apps, windows, devices]
    Policy --> MWS[MWS MCP Gateway: stdio child process]
    MWS --> MWSChildren[MWS-managed capability servers]
    MWS --> Work[Code, files, web, Git, databases, documents, workflows]
    Core --> Memory[Persistent Memory, Knowledge, Goals]
    MCPServer[Raphael MCP Server] --> Policy
    MCPServer --> Profiles[Client-created MCP agent profiles]
```

---

## 2. Startup and configuration

### Entrypoints
- `main.py` owns desktop GUI startup (`python main.py` or `raphael hud` launches the PySide6 HUD).
- `personal_win_agent/cli.py` serves the `pai` and `personal-win-agent` CLI entries (`python -m personal_win_agent`).
- `personal_win_agent/server.py` serves the `pai-mcp`, `personal-win-agent-mcp`, and `pai mcp` entrypoints with profile and permission-mode flags; `python main.py --mcp` runs the server singleton directly using `RAPHAEL_MCP_*` environment variables.

### GUI startup sequence
1. Load layered configuration, initialize Qt, check single-instance lock and configured LLM endpoints, validate dependencies (`--dev`), and start plugins.
2. Show HUD/splash, then construct `RaphaelController` on a deferred callback.
3. `RaphaelController` initializes `RaphaelOrchestrator` on a worker thread and stages audio/VAD, tray/floating window/hotkeys, event subscriptions, startup briefing, background tool preloading, and the cron ticker.

### Configuration precedence and isolation
Configuration is assembled in strict order:
1. Defaults in `config.py`.
2. User settings from `_user_settings/settings.toml` via `_user_settings/settings_toml/apply_config(config)`.
3. Environment variables (highest precedence).

Runtime config, data, and roaming directories are resolved through `_user_settings/paths.py`. Test suites isolate runtime state by setting `RAPHAEL_CONFIG_DIR`, `RAPHAEL_DATA_DIR`, and `RAPHAEL_ROAMING_DIR` before importing `config` (established in `tests/conftest.py`).

---

## 3. Desktop request lifecycle

```mermaid
sequenceDiagram
    actor User
    participant HUD as PySide6 HUD
    participant Voice as Voice pipeline
    participant Controller as RaphaelController
    participant Core as RaphaelOrchestrator / LLMClient
    participant Ctx as Context Engine & Renderers
    participant Tools as ToolExecutor / Policy
    participant Exec as Windows Tools or MWS

    User->>HUD: Text or voice request
    opt Voice input
        Controller->>Voice: VAD/wake gate and STT
        Voice-->>Controller: Transcript
    end
    HUD->>Controller: Submit message / dropped file
    Controller->>Core: process_message_events()
    Core->>Ctx: Load CanonicalContext + append-only active stream
    loop Up to 25 tool-call rounds
        Core->>Ctx: Render provider request + cache controls
        Ctx-->>Core: Provider-specific messages
        Core->>Core: Call LLM (with retry/failover from canonical state)
        opt Tool calls returned
            Core->>Tools: Resolve tool identity + trusted catalog + policy
            Tools->>Exec: Execute tool (parallel-safe up to 5 workers)
            Exec-->>Tools: Raw or structured MCP result
            Tools-->>Core: Eagerly offload large output to ArtifactStore
            Core->>Ctx: Append preview/handle to active stream + ExecutionLog
            opt Budget boundary reached
                Core->>Ctx: OneBoundaryCompactor (Tier 1 prune -> optional Tier 2 checkpoint)
            end
        end
    end
    Core-->>Controller: Typed stream events (EventBus)
    opt Speech output enabled
        Controller->>Voice: Filter/queue response for TTS
    end
    Controller-->>HUD: Update transcript, steps, response, state
```

### Execution mechanics
- `RaphaelController._submit_message()` handles built-in deterministic voice/local intents (`orchestrator/local_intents.py`) before dispatching `RaphaelOrchestrator.process_message_events()` → `_process_message_events_raw()`.
- `orchestrator/event_adapter.stream_with_events()` publishes typed events to `orchestrator/event_bus.EventBus`, decoupling UI/metrics subscribers from the producer.
- Request execution is bounded by up to 25 tool-call rounds, `orchestrator/loop_guard.py`, and `RequestBudget` (configurable via `config.REQUEST_TIME_BUDGET_SECONDS`, default `90.0`s, and `config.REQUEST_MAX_TOKENS`, default `16384`).
- Calls in `PARALLEL_SAFE_TOOLS` run concurrently (up to 5 workers); all other calls run sequentially.
- Proactive, background, and user work run on separate processing lanes (`controller/processing_lanes.py`); user requests invalidate lower-priority result generations so stale results cannot overwrite active user work.

---

## 4. Context engine, provider rendering, and failover

### 4.1 Canonical context and immutable storage (`orchestrator/context/`)

Raphael owns canonical conversation and task continuity independently of any LLM provider:

- **`orchestrator/context/canonical.py`:**
  - `CanonicalContext`: Holds `system_prompt`, optional `TaskCheckpoint`, append-only `messages`, and `checkpoint_version`, with `static_prefix_hash()` and `append_message()`.
  - `TaskCheckpoint`: Structured continuity state (`task_id`, `original_objective`, `constraints`, `completed_steps`, `findings`, `decisions`, `failed_attempts`, `pending_actions`, `artifact_refs`, `checkpoint_version`, `updated_at`) rendered deterministically via `to_prompt_block()`. Private chain-of-thought is never persisted.
- **`orchestrator/context/store.py`:**
  - `ExecutionLog`: Immutable append-only event log (in-memory + JSONL under `RAPHAEL_DATA_DIR`) recording `user`, `assistant`, `tool_call`, `tool_result`, `artifact_offload`, `checkpoint`, and `error` events. Never pruned or mutated by compaction.
  - `ArtifactStore`: Disk-backed artifact storage under `RAPHAEL_DATA_DIR`. `offload_if_large()` offloads oversized tool outputs **before** they enter the active message stream, returning a concise preview with an `artifact_id` handle and byte/token estimate. `read_range()` provides bounded, path-traversal-safe slice retrieval.
- **`orchestrator/context/compactor.py`:**
  - `OneBoundaryCompactor`: Between compaction boundaries, `DefaultContextEngine.select_context()` (`orchestrator/context_engine.py`) keeps the active stream strictly append-only so provider prompt-cache prefixes remain stable. When the budget threshold is crossed, a single rebuild pass runs:
    1. **Tier 1 (deterministic, zero-cost):** Deduplicates repeated tool/file/search outputs, offloads any remaining large historical payloads, and preserves `protect_last_n` raw turns verbatim (keeping assistant `tool_calls` paired with their `tool` responses) alongside `failed_attempts` and `artifact_refs`.
    2. **Tier 2 (LLM checkpoint summary, conditional):** Runs **only** if Tier 1 still leaves estimated tokens above the target floor; updates `TaskCheckpoint` (with deterministic fallback if the LLM is unavailable) and rebuilds the active context once.

### 4.2 Provider rendering, prompt caching, and failover

- **`orchestrator/context/renderers.py` & `orchestrator/prompt_caching.py`:**
  - `render_for_provider()` transforms canonical messages per attempt without mutating canonical history: strips `cache_control` (`strip_cache_control()`), strips opaque provider-specific reasoning/signature fields (`reasoning_content`, `thinking`, `thought_signature`, `encrypted_content`), normalizes tool-call/result ordering, and applies Anthropic `cache_control` breakpoints via `build_prompt_cache_plan()` only when `is_anthropic_backend(base_url, model)` confirms endpoint compatibility.
  - `extract_usage_metrics()` normalizes input, output, cached-read, and cache-write token counts across OpenAI, Anthropic, and Gemini response shapes.
- **`orchestrator/core.py` (`LLMClient`), `endpoint_registry.py`, `error_classifier.py`:**
  - `LLMClient._prepare_messages_for_endpoint()` invokes `render_for_provider()` before every attempt—initial call, fallback models, and `_switch_backend()` failovers—in both `chat()` and `chat_stream()`.
  - `endpoint_registry.py` manages configured endpoints and text/vision priorities (`providers/provider.json` provides catalog metadata for discovery/autocomplete).
  - `error_classifier.py` classifies `FailoverReason` categories (billing, rate limit, auth, context overflow) and retry eligibility.
- **`orchestrator/context/metrics.py`:**
  - `MetricsLogger` emits redacted `ContextMetricsRecord` JSONL entries (`request_id`, `provider`, `model`, token/cache counts, `static_prefix_hash`, `checkpoint_version`, `compaction_tier`, `offloaded_artifacts_count`, `latency_ms`, `failover_from`/`to`/`reason`, `outcome`) without logging API keys, raw prompts, or full tool payloads.

---

## 5. Agents, delegation, and task routing

- `agents/base_agent.py` defines `BaseAgent`; `agents/dynamic_agent.py` defines `DynamicProfileAgent`; `agents/__init__.py` maintains `_AGENT_REGISTRY`.
- `discover_agents()` syncs client-created MCP profiles from `orchestrator/mcp_agent_profiles.py`.
- `orchestrator/agent_orchestrator.py` provides `select_agent()`, `route_to_agent()`, and `run_agent_stateless()`. The primary desktop request path executes the central `RaphaelOrchestrator` loop directly rather than auto-routing every chat turn through `route_to_agent()`.
- `orchestrator/agent_models.py` applies `[agents.models]` overrides or configured endpoint priorities when an agent path requests a dedicated client.
- Local `agent` and `delegation` modules are excluded from the desktop callable-tool allowlist; stateless profile execution is exposed on the outbound MCP server via `run_raphael_agent`.

---

## 6. Tools: registration, discovery, and execution

- **Local registry (`orchestrator/tools/__init__.py`):** Imports only the eight approved Windows modules (`audio`, `clipboard`, `desktop`, `power`, `screen`, `system`, `tts`, `ui`), validates schema/callable pairs (`ToolRegistration`), and merges discovered MCP schemas/callables. `orchestrator/tool_audit.py` audits reachability, descriptions, and load errors.
- **Schema selection (`orchestrator/tool_orchestrator.py`):**
  - Default mode classifies queries into Windows capability domains or MWS/general-purpose work (`select_tool_schemas()`), keeping unrelated desktop/audio requests free of MWS schemas and enforcing `include_mcp=False` exclusions.
  - Opt-in `static_meta_tools=True` mode selects a stable schema set (core local tools + MWS meta-tools `search_tools`, `describe_tool`, `call_tool`, `read_artifact`) across turns for prefix-cache stability.
- **Execution & policy boundary (`ToolExecutor.execute()`, `orchestrator/policy.py`):**
  - Checks cancellation, invalidates file caches before writes, serves TTL/mtime-keyed read caches where configured, refreshes tool maps on MCP discovery generation changes, resolves the live `trusted_catalog`, and evaluates `evaluate_tool_call()`.
  - For generic MWS `call_tool` wrappers, `evaluate_wrapped_tool_call()` validates `(server, name)` against the live `trusted_catalog`, ignores model-supplied `risk`/`read_only` hints, fails closed on unknown/colliding/malformed targets, and enforces `get_tool_risk_tier()` + `evaluate_tool_call()` on the **underlying** tool and unwrapped arguments.
  - Requests GUI confirmation through `RaphaelController` (`confirmation_provider`) when required—LLM-supplied `confirm=True` arguments cannot bypass `RISK_HIGH_IMPACT` confirmation—runs plugin hooks, records redacted usage (`orchestrator/tool_usage.py`), and returns the result.

---

## 7. Voice and device capabilities

- **Voice pipeline (`modules/voice_pipeline.py`):** Captures float32 microphone audio, gates complete utterances with Silero/energy VAD, and sends them to the explicitly selected STT backend. TTS uses `modules/tts.py` and `modules/tts_registry.py`.
- **Voice backends:** Windows SAPI5 is the offline default. Configured OpenAI-compatible endpoints with `stt_model` or `tts_model` are selectable explicitly in Settings; endpoint failures do not switch providers. The SAPI STT recognizer runs in `modules/stt_backends/isolated.py` so native COM/SAPI failures cannot directly terminate the HUD.
- **Windows native integration (`modules/win32_native.py`):** Pure-Python Windows integration via `ctypes`, `pywin32`, `comtypes`, `psutil`, `pycaw`, and `plyer`.

---

## 8. Memory, state, and proactive behavior

- **Persistent memory:** SQLite/FTS5 storage (`memory/memory_manager.py`, `memory/sqlite_store.py`, `orchestrator/memory_agent.py`) with JSON fallback, transactional category replacement (`replace_categories()`), and post-commit cache invalidation. Idle-time consolidation (`consolidate_memory()`) applies `MEMORY_CHAT_RETENTION_DAYS` (default `30` days), bounded history/chat payloads, core-memory data-loss guards, and exponential-backoff retries. Agent evolution memory (`memory/agent_memory.py`) is kept separate and uses `_io_lock` + monotonic `total_interactions`. Knowledge (`knowledge/`) and goals (`goals/`) are separate local stores.
- **Autonomy & safety:** `orchestrator/proactive_engine.py`, `orchestrator/loop_guard.py`, and `orchestrator/health_monitor.py` govern proactive triggers, loop termination, and capability health.

### Target Identity & Capability-Based Agent Model (Planned)

To decouple the runtime from a hardcoded `"Raphael"` assistant name and cleanly separate persistent user agents from stateless MCP client agents:

| Concept | Role | Storage & Lifecycle |
|---|---|---|
| `DesktopIdentity` | User-configurable main desktop assistant (`agent_name`, `wake_word`) sharing the core `SystemPromptBuilder` instructions | SQLite / config |
| `AgentDefinition` (`persistent`) | Full user/desktop-created agents with dedicated memory, evolution rules, tool allowlists, and model config | SQLite `agent_definitions` (long-lived) |
| `AgentDefinition` (`mcp_stateless`) | External MCP client agents with explicit instructions, task-scoped context, and tool allowlists; no persistent memory, evolution, or nested MCP tools | SQLite `agent_definitions` (long-lived definition, temporary run context) |
| `AgentInstance` | Runtime execution constructed by `AgentFactory` from `AgentDefinition` + explicit `AgentCapabilities` (`memory`, `evolution`, `persistent_context`, `allow_mcp_tools`) | Shared `BaseAgent` + `ToolExecutor` engine |
| `UserProfile` | Human user / future speaker-recognition (`ECAPA-TDNN`) identity | SQLite |

Creation channels enforce `agent_type` server-side (Settings UI / Main Desktop Agent → `persistent`; External MCP Server → `mcp_stateless`). Existing `DATA_DIR/mcp_agent_profiles.json` definitions will migrate into SQLite `agent_definitions` as the single source of truth.

### Adjacent runtime subsystems

| Subsystem | Repository area | Role |
|---|---|---|
| Background work & tasks | `orchestrator/background.py`, `orchestrator/task_manager.py`, `orchestrator/background_reviewer.py`, `controller/processing_lanes.py` | Internal work lanes, task tracking, and background review. |
| Workflows & routines | `workflows/`, `orchestrator/routines.py` | Internal named sequences; general-purpose workflow authoring routes through MWS. |
| Scheduled jobs | `cron/` | Persisted/runtime cron scheduler for recurring work. |
| Plugins and marketplace | `plugins/`, `orchestrator/plugin.py`, `orchestrator/skill_registry.py`, `tools_meta/` | Extension points and tool lifecycle metadata. |
| Audio playback | `audio/`, `modules/audio_playback.py` | Local audio file playback (`play_audio_file`, `stop_audio`). |
| UI & events | `ui/`, `orchestrator/event_bus.py`, `orchestrator/event_payloads.py`, `orchestrator/event_adapter.py` | HUD facade, settings dialog, and typed event pub/sub. |
| Native acceleration | `crates/raphael_core/`, `modules/native_core.py` | Optional Rust-assisted native core checked via `raphael doctor`. |

---

## 9. MCP integrations: both directions, end to end

Raphael implements two independent stdio MCP integrations:
1. **Outbound MCP server (`raphael_mcp_server.py`):** Exposes Raphael's Windows tools and stateless agent profiles to external MCP hosts.
2. **Inbound MCP client (`orchestrator/mcp/`):** Launches only the MWS gateway child process and bridges MWS/meta-tool schemas into Raphael's tool loop. Foreign MCP servers are configured and launched inside MWS, not through Raphael's `MCP_SERVERS`.

### 9.1 Raphael as an MCP server (outbound exposure)

- **Entrypoints & transport:** `raphael_mcp_server.py` (`RaphaelToolsMCP`) serves MCP `tools/list` and `tools/call` over `stdio_server()` with Qt in offscreen mode and logging directed to `stderr`. Launch via `pai mcp`, `pai-mcp`, `personal-win-agent-mcp`, `python -m personal_win_agent.server`, or `python main.py --mcp`.
- **Export profiles (`RAPHAEL_MCP_EXPORT_PROFILE`, `RAPHAEL_MCP_EXPORT_TOOLS`):**
  - `gateway` (default): Exposes 8 compact meta-tools (`search_raphael_tools`, `describe_raphael_tool`, `call_raphael_tool`, `list_raphael_agents`, `create_raphael_agent`, `edit_raphael_agent`, `delete_raphael_agent`, `run_raphael_agent`).
  - `core`: Direct schemas from `CORE_FALLBACK_TOOLS` + `UNIVERSAL_CONTROL_TOOLS`.
  - `all`: All eligible local schemas (`include_mcp=False` excludes external MCP client tools).
- **Stateless safety & permission modes:** `is_stateless_tool_blocked()` filters memory, knowledge, goal, MCP, and nested delegation tools from the gateway catalog. `_execute_registered_tool()` enforces `read_only` vs. `read_write` mode (`--read-only` / `--read-write` / `RAPHAEL_MCP_PERMISSION_MODE`) and delegates policy evaluation, `confirmation_provider` checks, and redacted usage recording (`orchestrator/tool_usage.py`) to `ToolExecutor`.
- **Profile storage (`orchestrator/mcp_agent_profiles.py`):** Atomic JSON persistence in `DATA_DIR/mcp_agent_profiles.json` with `allowed_tools` semantics (`null` = query selection, `[]` = no tools, `[...]` = explicit allowlist). `run_agent_stateless()` enforces `stateless_agent_mode`, cooperative timeout cancellation, and optional 5-minute result caching (`use_cache=false` default).

### 9.2 Raphael as an MCP client (inbound tool discovery)

- **Discovery & trust boundary:** `MCPConnectorRegistry` (`orchestrator/mcp/connectors.py`) auto-detects MWS (`DATA_DIR/mws-runtime`, active Python env, or `mws` on `PATH`) and accepts only an optional explicit `mws` override from `config.MCP_SERVERS`. Legacy non-MWS entries are ignored with a log message. Child processes run over stdio under the current user account.
- **Lazy connection & structured execution:**
  - `MCPManager` and `MCPToolAdapter` (`orchestrator/mcp/mcp_tools.py`) manage only the `mws` adapter, lazily spawning `MCPServerConnection` (`orchestrator/mcp/client.py`) on first schema request, adapting schemas to `mcp_mws_<tool>`, and bridging sync callables onto a persistent background asyncio loop.
  - `MCPServerConnection.call_tool_structured()` returns a normalized envelope (`status`, structured `content` blocks for `text`, `image`, `resource`, and `unknown`, plus `metadata`), while `call_tool()` delegates to it and formats string output for `ToolExecutor` compatibility. `MCPToolAdapter.get_structured_tool_map()` exposes structured executors alongside `get_tool_map()`.
  - **No-replay safety:** `call_tool()` / `call_tool_structured()` never replay a dispatched tool call after a post-dispatch transport failure; they reconnect only for subsequent calls and report an unknown outcome.
  - **Recursion & generation safety:** `mcp_mws_raphael_*` tools are filtered from all selection modes; `reset_mcp_tools()` closes connections, bumps the MCP generation counter, and invalidates cached schemas/catalogs.
- **MWS gateway role & ownership:**
  - MWS (`mcp-win-stdio`) supervises 11 built-in child servers (Arch, DB, Excel, Excel-DB, Explorer, Git, RAG, SSH, TSC, Terminal, Word) and exposes dynamic meta-tools (`search_tools`, `list_servers`, `describe_tool`, `call_tool`, `read_artifact`, `manage_context`, workflows, and engineering planning/reporting).
  - Ownership split: **Raphael** owns conversation history, `CanonicalContext`, compaction, retrieval, and provider rendering; **MWS** owns workspace/DB/SSH/workbook/terminal session context (`manage_context`) and child-server execution.

```mermaid
sequenceDiagram
    participant Settings as settings.toml / Settings UI
    participant Registry as MCPConnectorRegistry
    participant Manager as MCPManager
    participant Adapter as MCPToolAdapter
    participant Child as MWS gateway
    participant Tools as Raphael tool registry
    participant Core as ToolOrchestrator / ToolExecutor

    Settings->>Registry: MCP_SERVERS list
    Core->>Tools: get_tool_schemas() / get_tool_map()
    Tools->>Manager: lazy _load_mcp_tools()
    Manager->>Registry: load enabled configurations
    Manager->>Adapter: one connection + adapter per enabled server
    Adapter->>Child: stdio initialize, then tools/list
    Child-->>Adapter: MCP tool names/descriptions/inputSchema
    Adapter-->>Tools: mcp_<server>_<tool> schemas + callables
    Tools-->>Core: merged Windows and MCP schemas + trusted catalog
    Core->>Adapter: invoke tool (after underlying policy check)
    Adapter->>Child: tools/call(original_name, arguments)
    Child-->>Adapter: CallToolResult
    Adapter-->>Core: structured envelope / formatted text
```

### 9.3 MCP function-level map

| File | Primary symbols | Responsibility |
|---|---|---|
| `raphael_mcp_server.py` | `RaphaelToolsMCP`, `_resolve_export_schemas`, `_build_gateway_tools`, `_execute_registered_tool` | Serve outbound `tools/list` / `tools/call`, gateway catalog filtering, policy, and serialization. |
| `orchestrator/mcp/connectors.py` | `MCPConnectorRegistry` | Auto-detect MWS and normalize `MCP_SERVERS` configurations. |
| `orchestrator/mcp/client.py` | `MCPServerConnection`, `call_tool_structured`, `call_tool`, `list_tools`, `_reconnect` | Manage stdio MCP session, structured/string tool execution, and no-replay recovery. |
| `orchestrator/mcp/mcp_tools.py` | `MCPToolAdapter`, `MCPManager`, `get_tool_map`, `get_structured_tool_map`, `refresh_tools` | Cache schemas, adapt OpenAI-style schemas, and bridge async calls to sync executors. |
| `orchestrator/mcp_agent_profiles.py` | `list_profiles`, `create_profile`, `edit_profile`, `delete_profile` | Persist and version client-created stateless agent profiles. |
| `orchestrator/agent_orchestrator.py` | `list_stateless_agents`, `run_agent_stateless` | Execute stateless profiles with read-only/allowlist/timeout enforcement. |
| `orchestrator/tools/__init__.py` | `get_tool_schemas`, `get_tool_map`, `get_mcp_generation`, `reset_mcp_tools` | Merge local and MCP tools and track discovery generation. |
| `orchestrator/tool_orchestrator.py` | `classify_query_domains`, `select_tool_schemas`, `ToolOrchestrator` | Select domain-filtered schemas or stable `static_meta_tools` schemas. |
| `orchestrator/policy.py` | `get_tool_risk_tier`, `evaluate_tool_call`, `evaluate_wrapped_tool_call`, `permission_message` | Resolve underlying tool risk and enforce allow/confirm/deny policy. |

---

## 10. Architectural invariants and boundaries

1. **Canonical state vs. provider cache:** `CanonicalContext` and `ExecutionLog` are the source of truth; provider caches (`cache_control`, implicit prefix caches) are optimizations and never a correctness dependency.
2. **Append-only prefix stability:** Active messages are not mutated between compaction boundaries; oversized tool results are offloaded to `ArtifactStore` before message insertion, and compaction runs at a single budget boundary.
3. **Failover without leakage or replay:** Every provider attempt renders fresh from canonical state (stripping incompatible cache and reasoning metadata), and post-dispatch MCP transport failures are never automatically replayed.
4. **Underlying-tool policy:** Generic `call_tool` wrappers always resolve the live `(server, name)` against the trusted catalog and enforce policy on the underlying tool rather than trusting wrapper names or model-supplied risk hints.
5. **Process and state isolation:** `RAPHAEL_CONFIG_DIR`, `RAPHAEL_DATA_DIR`, and `RAPHAEL_ROAMING_DIR` isolate test and runtime state; `RaphaelToolsMCP` excludes external MCP schemas and user memory in stateless mode.

---

## 11. Build, packaging, and tests

- **Runtime & packaging:** Python 3.11+, distributed as a pure PyPI package through `pyproject.toml` and the `raphael/cli.py` entry points, with assets and runtime data resolved by the installed package.
- **Testing & linting:** `pytest` under `tests/` (`tests/conftest.py` isolates runtime directories) and `ruff` for linting. `.github/workflows/ci.yml` runs `compileall`, `audit_tool_registry()`, high-signal `ruff check --select E9,F63,F7,F82,B023 .`, `pytest`, and Maturin wheel/sdist validation.
  - Core context, caching, failover, MCP, and policy test suites: `tests/test_context_conversion_e2e.py`, `tests/test_context_engine.py`, `tests/test_prompt_caching.py`, `tests/test_provider_renderers.py`, `tests/test_rate_limit_failover.py`, `tests/test_mws_policy_dispatch.py`, `tests/test_mcp_structured_results.py`, `tests/test_mcp_phase5.py`, `tests/test_raphael_mcp_gateway.py`, `tests/test_tool_orchestrator.py`, `tests/test_orchestrator.py`.

---

## 12. Source map

| Area | Primary references |
|---|---|
| Startup and app mode | `main.py`, `raphael/cli.py`, `raphael/server.py`, `config.py`, `_user_settings/paths.py` |
| Context engine & caching | `orchestrator/context/canonical.py`, `orchestrator/context/store.py`, `orchestrator/context/compactor.py`, `orchestrator/context/renderers.py`, `orchestrator/context/metrics.py`, `orchestrator/context_engine.py`, `orchestrator/prompt_caching.py`, `orchestrator/message_sanitizer.py` |
| LLM and failover | `orchestrator/core.py`, `orchestrator/llm_client.py`, `orchestrator/endpoint_registry.py`, `orchestrator/error_classifier.py`, `orchestrator/provider_catalog.py`, `providers/provider.json` |
| Agent/delegation | `agents/`, `orchestrator/agent_orchestrator.py`, `orchestrator/agent_models.py`, `orchestrator/mcp_agent_profiles.py` |
| Tool inventory and policy | `orchestrator/tools/__init__.py`, `orchestrator/tool_executor.py`, `orchestrator/tool_orchestrator.py`, `orchestrator/tool_audit.py`, `orchestrator/policy.py`, `orchestrator/tool_usage.py` |
| Voice | `modules/voice_pipeline.py`, `modules/stt.py`, `modules/stt_backends/`, `modules/tts.py`, `modules/tts_registry.py` |
| Windows capabilities | `modules/win32_native.py`, `modules/` |
| Memory and autonomy | `memory/`, `orchestrator/memory_agent.py`, `orchestrator/proactive_engine.py`, `orchestrator/loop_guard.py`, `orchestrator/health_monitor.py` |
| Controller and events | `controller/raphael_controller.py`, `controller/processing_lanes.py`, `orchestrator/events.py`, `orchestrator/event_adapter.py`, `orchestrator/event_bus.py`, `orchestrator/event_payloads.py` |
| MCP server & client | `raphael_mcp_server.py`, `orchestrator/mcp/connectors.py`, `orchestrator/mcp/client.py`, `orchestrator/mcp/mcp_tools.py`, `ui/settings_dialog.py` |
| Packaging and tests | `pyproject.toml`, `raphael/cli.py`, `assets/`, `tests/`, `tests/conftest.py` |

---

## 13. Current callable local tool inventory

The local callable registry contains 64 schemas across eight approved Windows modules (MWS schemas are discovered dynamically at runtime):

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
