# Raphael Context Engine + Provider-Aware Prompt Caching
## Local-agent implementation handoff

**Project:** `E:\mohan\raphael`  
**Primary inputs:** `docs/conversion.md`, `docs/architecture.md`  
**Last reconciled against source:** 2026-12-17  
**Purpose:** Perform an evidence-led, end-to-end conversion of Raphael's context construction, compaction, tool exposure, and provider-aware prompt caching while preserving existing behavior and multi-provider failover.

---

## 0. Instructions to the implementing agent

You are working in the Raphael repository. Use the MWS MCP gateway for repository exploration, code reading/writing, tests, and Git inspection. Do not rely on this handoff as a substitute for inspecting the current source.

Before editing anything:

1. Read all of `docs/conversion.md`. Treat it as the existing conversion plan/report and reconcile every relevant item with the current checkout.
2. Read all of `docs/architecture.md`. It is a current-state study, not necessarily perfectly current; verify all important claims against source.
3. Inspect the working tree and existing changes. Do not overwrite, reset, stash, or discard user work.
4. Inspect the actual implementation and tests listed in section 2.
5. Produce a short evidence-backed implementation plan with file paths, symbols, risks, migration order, and tests. Then execute the plan in small, testable phases.
6. Update the conversion report with completed work, decisions, tests, and unresolved issues. Do not silently replace historical findings; add a dated/current implementation section or clearly revise stale claims.
7. Do not commit or push unless explicitly requested.

Use MWS artifact handles for large command/search outputs. Do not dump entire repositories or large tool outputs into the LLM context. Read relevant ranges, symbols, and targeted matches.

### Evidence discipline

For every important claim, record:
- Exact file and symbol (and line range when available).
- Current behavior observed in source.
- Intended behavior.
- Change made.
- Test proving the behavior.

Distinguish **verified current behavior**, **proposed behavior**, and **open questions**. Do not infer that a feature works merely because a module or class exists.

---

## 1. Architectural goal

Adopt this principle:

> **Raphael owns canonical context and task continuity. Providers optimize inference and prompt caching.**

The canonical conversation/task state must survive provider changes. Provider caches are optional performance optimizations and must never be treated as Raphael's memory or as a correctness dependency.

The target design should achieve:

- One provider-independent context/history representation.
- Provider-specific rendering only where wire formats differ.
- Append-only active message history between compaction boundaries.
- One compaction boundary per context rebuild: deterministic pruning first, LLM checkpointing only if still necessary.
- Eager artifact offloading of large tool outputs before they enter the active prompt.
- A stable, compact tool surface where practical, using MWS's gateway/meta-tool pattern.
- Safe policy enforcement for the actual underlying MWS tool, not merely the generic `call_tool` wrapper.
- Correct failover from any configured provider to another without losing task state or replaying uncertain side effects.
- Per-request token, cache, latency, compaction, retrieval, and failover metrics.

Do not build a large framework prematurely. Start with the five focused modules in section 8 and extend only when actual complexity requires it.

---

## 2. Mandatory source reconnaissance

Read and map these files before deciding what to replace or reuse:

### Main request and provider path

- `orchestrator/core.py`
  - `RaphaelOrchestrator` / LLM client and request loop.
  - History preparation, context selection, message assembly.
  - Tool-call loop and maximum rounds.
  - Provider selection, retry, failover and response normalization.
  - Request budget and cancellation behavior.
- `orchestrator/endpoint_registry.py`
  - Configured endpoint ordering, text/vision priorities, active endpoint selection.
- `orchestrator/error_classifier.py`
  - Retryable/non-retryable errors and failover reason classification.
- `orchestrator/prompt_builder.py`
  - System prompt and instruction assembly.
- `orchestrator/prompt_caching.py`
  - Existing cache integration and provider-specific behavior.
- `orchestrator/token_tracker.py`
  - Token estimates, accounting, model/provider assumptions.
- `orchestrator/cache_manager.py`
  - Existing application cache. Determine what it actually caches; do not conflate it with provider KV/prompt caching.
- `orchestrator/runtime_state.py`, `orchestrator/model_state_manager.py`
  - Existing session and model state that may already support canonical context.

### Context, task and memory

- `orchestrator/context_engine.py`
- `orchestrator/context_compressor.py`
- `orchestrator/context_scrubber.py`
- `orchestrator/task_manager.py`
- `orchestrator/evidence_ledger.py`
- `orchestrator/memory_agent.py`
- `memory/agent_memory.py`, `memory/memory_manager.py`, `memory/sqlite_store.py` as relevant.

Determine whether an existing message list can serve as the canonical representation. Prefer adapting/reusing the current structure over introducing a second parallel conversation model. Add a new canonical abstraction only if current structures cannot safely represent provider-neutral assistant messages, tool calls/results, artifacts, and checkpoints.

### Tool discovery, execution and policy

- `orchestrator/tool_orchestrator.py`
- `orchestrator/tools/__init__.py`
- `orchestrator/mcp/client.py`
- `orchestrator/mcp/connectors.py`
- `orchestrator/mcp/mcp_tools.py`
- `orchestrator/policy.py`
- `orchestrator/tool_audit.py`
- `orchestrator/tool_usage.py`

Verify whether desktop requests currently receive local schemas, general-purpose requests receive MWS schemas, and whether the MWS tool list changes by query or MCP generation. Verify the exact currently exposed MWS tool names and how schema refresh is handled.

### Existing tests to map

At minimum inspect:
- `tests/test_orchestrator.py`
- `tests/test_tool_orchestrator.py`
- `tests/test_lazy_tools.py`
- `tests/test_rate_limit_failover.py`
- `tests/test_request_budget.py`
- `tests/test_task_checkpoint.py`
- `tests/test_cache_manager.py`
- `tests/test_mcp_phase5.py`
- `tests/test_raphael_mcp_gateway.py`
- `tests/test_agent_metrics.py`

Also search for tests covering `prompt_caching`, context compression, provider renderers, tool-call IDs, message-role validation, MWS artifacts, and policy confirmation.

---

### Verified current-state findings (reconciled against source)

The following items have been directly verified in the current checkout and should be treated as confirmed baseline facts (still re-verify line numbers if files have been edited since):

1. **Provider cache metadata leaks across failover (`orchestrator/core.py`, `orchestrator/prompt_caching.py`)**
   - `LLMClient.chat()` (`orchestrator/core.py` L461–468) and `LLMClient.chat_stream()` (`orchestrator/core.py` L708–715) call `build_prompt_cache_plan(kwargs["messages"], base_url=_ep_base_url, model=str(kwargs["model"]))` **once before** the retry/failover loop.
   - `orchestrator/prompt_caching.py` defines `strip_cache_control(messages)` (L113+), which returns a new list with `cache_control` removed, but neither `chat()` nor `chat_stream()` calls it when `_switch_backend()` switches to a non-Anthropic fallback.
   - `is_anthropic_backend(base_url, model)` (`orchestrator/prompt_caching.py` L55–60) returns `True` if `_ANTHROPIC_HOST_RE.search(base_url or "")` **or** `_CLAUDE_MODEL_RE.match(model or "")` (`^claude`), which can inject Anthropic `cache_control` blocks even for non-Anthropic-compatible endpoints serving Claude models.
   - `chat_stream()` sets `"stream_options": {"include_usage": False}` (`orchestrator/core.py` L702), which suppresses streaming token/cache usage telemetry on supporting OpenAI-compatible endpoints.
   - **Test gap:** `tests/test_prompt_caching.py` does not exist in `tests/`.

2. **Streaming and non-streaming failover paths diverge (`orchestrator/core.py`)**
   - `chat()` and `chat_stream()` implement separate retry/failover loops. Extracting a shared provider-attempt preparation layer (endpoint selection, per-attempt message rendering & cache metadata, error classification, failover eligibility, attempt telemetry) is required so both paths behave consistently.

3. **MCP results are flattened into strings (`orchestrator/mcp/client.py`)**
   - `orchestrator/mcp/client.py` (L151–152) flattens `CallToolResult.content` via `content.text if isinstance(content, TextContent) else str(content)` joined by `"\n"`, losing structured blocks such as images and binary/document payloads.

4. **Existing context/sanitizer modules confirmed present in `orchestrator/`**
   - Confirmed present: `context_engine.py`, `context_compressor.py`, `context_scrubber.py`, `message_sanitizer.py`, `evidence_ledger.py`, `prompt_builder.py`, `prompt_caching.py`, `cache_manager.py`, `token_tracker.py`, `runtime_state.py`, `model_state_manager.py`, `task_manager.py`, `skill_registry.py`, `tool_orchestrator.py`.
   - `message_sanitizer.py` is strictly for structural repairs (closing interrupted tool calls, removing orphaned tool results, repairing empty assistant messages, merging consecutive turns)—keep it separate from compaction and artifact storage.

5. **MWS ownership boundary (`docs/conversion.md`, `docs/architecture.md`)**
   - MWS `manage_context` holds session-scoped execution state (workspace, DB connection, SSH host, workbook, terminal config), **not** Raphael's conversation history or LLM prompt context.
   - Ownership split: **Raphael** owns conversation history and task continuity; **Context engine** owns compaction, retrieval, and artifact references; **Provider adapter** owns wire format and cache metadata; **MWS** owns workspace and child-server execution context.

---

## 3. Important current-state constraints to verify

The architecture study currently documents these facts; revalidate them in source because the checkout may have changed:

1. The primary desktop path is a central `RaphaelOrchestrator` LLM/tool loop.
2. The loop can run up to 25 tool-call rounds.
3. A request budget is documented as 30 seconds or 4096 estimated tokens. **Do not assume 4096 is the model context-window limit.** Trace exactly what this budget measures and where it is enforced.
4. Tool schema selection is currently query-dependent through `orchestrator/tool_orchestrator.py`.
5. The architecture snapshot counted 64 local Windows schemas and 19 MWS schemas. These are historical observations, not constants.
6. The MWS connector is optional and separately installed/configured.
7. `ToolExecutor` is the common execution/policy/confirmation boundary for registered tools.
8. `evaluate_tool_call()` is a high-impact policy boundary.
9. MWS discovery/schema generation can refresh during a session.
10. The endpoint registry and error classifier already provide multi-provider selection/failover behavior.

If current code differs, trust source and tests over the document and update the documentation.

---

## 4. Target context lifecycle

### 4.1 Immutable execution history

Persist an append-only execution/event history separately from the active prompt.

Store explicit, useful records:
- User messages.
- Assistant text and tool-call requests.
- Tool execution status and results.
- Tool call IDs and correlation IDs.
- Artifact handles and metadata.
- Explicit decisions/findings.
- Failed attempts and errors.
- Task checkpoint versions.
- Provider/model/iteration metadata where useful.

Do **not** store hidden chain-of-thought or attempt to transfer provider-private reasoning. Preserve explicit assistant text, tool requests/results, evidence, decisions, and task state.

Large tool outputs must be offloaded **on arrival, before adding the result to the model message stream**. Return a concise preview, stable artifact handle, content type, byte/token estimate, and instructions for retrieving the full content. Preserve exact output in the artifact store.

MWS already has an artifact spill/read capability. Reuse it where the MWS integration exposes a valid handle. Implement equivalent local artifact storage only if local tools can produce large outputs that are not already safely offloaded. Do not duplicate MWS's artifact system unnecessarily.

### 4.2 Canonical active context

Use the smallest practical provider-neutral representation. Prefer the current internal message representation if it is already adequate.

Conceptual structure:

- Stable system instructions.
- Stable core callable tool surface.
- Compact skill index.
- Task checkpoint.
- Active message stream.
- Artifact references.
- Provider-neutral tool call/result records.

Do not maintain separate histories per provider.

### 4.3 Strict append-only active window

Between compaction boundaries, do not mutate or replace earlier messages in the active prompt.

- Append new user/assistant/tool messages.
- Do not continuously rewrite old tool results into stubs.
- Do not slide a rolling window every turn.
- Do not regenerate summaries on every iteration.
- Do not reorder stable tool definitions or system instructions.

The only exception is **eager offloading of a newly produced large result before it is appended**. The active stream receives the preview and artifact handle on its first insertion; the original content is stored outside the prompt.

This is a design target for cache reuse, not a promise that every provider will report a 100% cache hit. Provider cache eligibility, token thresholds, retention, and cache block granularity differ.

### 4.4 One compaction boundary

Use one context-budget boundary (initial starting point: approximately 70% of the usable input budget, subject to actual token accounting and output reservation).

A single oversized result that would exceed the budget can trigger the boundary immediately; eager offloading should prevent most such cases.

At the boundary, perform exactly one rebuild pass:

**Tier 1 — deterministic pruning**
- Deduplicate repeated file/search/tool results.
- Replace historical large payloads with artifact references only during this rebuild.
- Remove irrelevant intermediate outputs.
- Retain exact identifiers, errors, source paths, and important evidence.
- Preserve the last 2–3 raw interaction turns verbatim as an initial heuristic.
- Preserve explicit `failed_attempts`, completed work, pending work, and decisions.
- Keep original immutable execution history untouched.

Recount tokens.

**Tier 2 — LLM checkpoint summary**
- Run only if Tier 1 still leaves the context above the target safe floor.
- Produce a structured checkpoint, not a vague narrative summary.
- Include objective, constraints, completed work, evidence, decisions, failed attempts, pending actions, relevant artifacts, and exact references.
- Do not summarize away data that must remain exact or auditable.

Then rebuild the active context once and establish a new append-only baseline.

Do not implement separate early pruning and later compaction thresholds that each mutate the active prefix. Do not force a summary call if deterministic pruning already returns the prompt to a safe budget.

Thresholds must be configurable/tunable, not hardcoded assumptions. Account for output-token reservation and provider/model tokenization.

---

## 5. MWS gateway strategy: static meta-tools, dynamic underlying tools

### 5.1 Why this matters

A key opportunity is MWS's dynamic gateway model. Instead of exposing every specialized MWS child-tool schema in the provider's top-level `tools` array, Raphael may expose a small fixed set of MWS meta-tools:

- `search_tools`
- `describe_tool`
- `call_tool`
- `read_artifact`

Use the actual names and schemas available in the installed MWS version; do not assume these exact names without inspecting the connector and live gateway.

This can keep the provider-level tool list stable while allowing the model to discover specialized capabilities dynamically. A discovered child schema is returned as information; the model invokes the underlying tool through the already-registered `call_tool` meta-tool.

### 5.2 This is a proposed conversion, not current-state fact

The current architecture document describes query-dependent selection of local schemas and MWS schemas. It does **not** establish that the desktop LLM currently uses the static MWS meta-tool surface. Verify current code and implement this as an explicit architectural change if approved by the source evidence.

Do not silently replace the current tool strategy. Compare:
- Token cost of current query-specific schema sets.
- Token cost of fixed core tools + MWS meta-tools.
- Discovery latency and number of extra model turns.
- Tool selection accuracy.
- Cache reuse and prefix stability.
- Failure behavior when MWS is disabled or unavailable.

### 5.3 Critical policy requirement: preserve underlying-tool authorization

**Do not let the generic `call_tool` wrapper hide the actual tool's risk.**

If the provider only calls `call_tool(server, name, arguments)`, the policy layer must resolve the requested underlying tool before authorization.

Required execution sequence:

1. Validate the requested server and tool name against the live, trusted MWS catalog.
2. Resolve the actual child-tool schema and canonical tool identity.
3. Resolve the actual risk tier/operation class using Raphael's policy rules and trusted metadata.
4. Apply allow/deny rules and confirmation requirements to the underlying tool, not merely to `call_tool`.
5. Validate arguments against the underlying schema.
6. Execute through MWS.
7. Preserve cancellation, timeout, audit, redaction, and usage telemetry.
8. Return a normalized result/artifact reference.

Never trust a model-supplied risk label or a free-form tool description as authorization. Tool metadata is input to classification, not an authority to grant permission.

If the actual risk cannot be determined, fail closed or require confirmation according to the existing policy model. Do not make every read operation require confirmation merely because the wrapper is generic, and do not allow writes to bypass confirmation.

Test at least:
- Safe read operation.
- File write.
- Delete/destructive operation.
- Shell/terminal execution.
- Database mutation.
- Unknown server/tool.
- Tool name collision across servers.
- Tool schema refresh/generation change.
- Malformed or hostile arguments.

### 5.4 Keep local Windows tools separate

Do not force all local desktop tools through MWS. Keep the minimal, stable set of Raphael-native Windows capabilities that the agent needs. The exact core set must be derived from current tool usage and safety policy.

The desired provider tool list is:

- Stable Raphael core local tools.
- Stable MWS meta-tools.
- No hundreds of dynamically changing child schemas.

Do not assume that this static design is always cheaper. Measure the token overhead of the meta-tools and the extra discovery turns against the existing query-specific schema selection.

---

## 6. Provider-aware rendering and prompt caching

### 6.1 One canonical context, provider renderers

The canonical history and task checkpoint must be provider-independent.

Render it into the provider's request format at call time. Do not create separate persistent conversation histories for OpenAI, Anthropic, Gemini, or local models.

Initially keep the renderer layer small:
- Reuse the existing OpenAI-style internal message representation if it is already canonical.
- Add focused conversion functions for providers with incompatible message/tool formats.
- Avoid a large abstract provider framework unless current code requires it.

### 6.2 Cache behavior

Keep two distinct concepts:

**Raphael application-managed reuse**
- Artifact storage.
- Retrieved context.
- Skill content.
- Checkpoint state.
- Canonical prompt fragments.
- Any existing application caches.

**Provider-managed prompt/KV cache**
- Reuses model-side prompt computation when the provider supports it.
- May reduce prefill latency and/or input cost.
- Does not reduce the logical prompt token count or context-window usage.
- Is not portable across providers or necessarily across models/regions.

Never rely on provider cache state for task correctness.

### 6.3 Minimal P0 provider handling

Do not implement an elaborate generic cache-object lifecycle in P0.

- OpenAI: preserve deterministic prefixes and capture cache usage metrics when returned by the API.
- Anthropic: add the minimal renderer-specific cache breakpoints required by the current supported API/model; verify exact placement and TTL/pricing against current official docs before implementation.
- Gemini: start with supported implicit/automatic prefix caching where available; defer explicit cached-content resource lifecycle until measurements justify it.
- Providers without prompt caching: send the normal request with no functional degradation.

Provider capabilities should be detected from the actual endpoint/model configuration or a small capability mapping. Avoid broad assumptions based solely on provider brand.

Do not hardcode TTL, cache minimum-token thresholds, cache retention, pricing multipliers, or model support without verifying current official provider documentation and the exact model endpoint.

### 6.4 Cache-write economics

A cache write can cost more than an ordinary input token on some providers. A cache only pays off if it is reused enough.

Therefore:
- Avoid rebuilding the prompt every 2–3 turns without evidence.
- Prefer a stable prefix and append-only turns.
- Measure cache reads, cache writes, uncached input, and actual cost where data is available.
- Tune compaction cadence from real tasks and provider pricing.
- Do not assume voice-assistant idle gaps preserve short-lived provider caches between user turns.

The agent should report provider cache economics and the source/date used for pricing assumptions.

---

## 7. Failover correctness and provider wire-format traps

Provider failover must start from canonical state, not from provider-private cache or reasoning state.

When Provider A fails and Provider B is selected:

1. Persist the latest completed user/assistant/tool events before attempting recovery.
2. Determine whether any tool call was dispatched and whether execution completed.
3. Never blindly replay an ambiguous non-idempotent operation.
4. Preserve completed tool results and artifact handles.
5. Render canonical state for Provider B.
6. Normalize provider-specific message and tool-call structures.
7. Continue the task with a fresh provider cache baseline.

### Required normalization checks

- Tool-call IDs: use a stable internal ID and provider-specific wire IDs. Do not mutate the canonical ID merely to satisfy a provider's constraints.
- Message role alternation: coalesce adjacent compatible blocks only in the renderer when a provider requires it; do not mutate canonical history.
- Tool call/result pairing: ensure each tool result maps to the correct request and ordering.
- Provider-specific encrypted/opaque reasoning signatures: do not transfer them to another provider. Preserve only portable explicit text, tool calls, tool results, and task checkpoint data.
- Unsupported content blocks: convert safely or mark as unavailable; do not silently corrupt or discard user-visible content.
- Partial streaming responses: persist only valid completed structures; handle interrupted/incomplete tool-call JSON safely.
- Idempotency: classify operations and persist execution state before retrying.

Do not claim all providers enforce identical role alternation or ID constraints. Verify current API rules for each supported provider and encode differences in the relevant renderer.

---

## 8. Lean P0 module layout

Start with these focused modules. Reuse existing modules where they already own the responsibility; do not create duplicate implementations merely to match this proposed layout.

```text
orchestrator/context/
    store.py        # Immutable event history + artifact offload integration
    canonical.py    # CanonicalContext, TaskCheckpoint, failed_attempts
    compactor.py    # One boundary: Tier 1 prune -> optional Tier 2 checkpoint
    renderers.py    # Provider wire-format rendering and minimal cache markers
    metrics.py      # Per-request JSONL/structured metrics
```

Potentially retain current `orchestrator/prompt_caching.py`, `context_engine.py`, `context_compressor.py`, `prompt_builder.py`, and `token_tracker.py` as implementation locations if that avoids unnecessary churn. The target is clean responsibility boundaries, not a forced directory rename.

### Canonical task checkpoint

At minimum, represent:

- `task_id`
- `original_objective`
- `constraints`
- `completed_steps`
- `findings` with evidence/source references
- `decisions`
- `failed_attempts` with attempted action, error, and why not to repeat
- `pending_actions`
- `artifact_refs`
- `checkpoint_version`
- `updated_at`

Do not put private chain-of-thought into this structure.

### Metrics record

Capture, where available:

- Request/turn/iteration ID.
- Provider and model.
- Input token count.
- Cached input token count.
- Cache-write tokens or cache creation metrics.
- Output/reasoning token count.
- Estimated and actual context budget.
- Tool schema hash.
- Static prefix hash.
- Context/checkpoint version.
- Compaction performed and tier(s) used.
- Number/size of offloaded artifacts.
- Retrieval performed and latency.
- Provider request latency.
- Failover source/destination/reason.
- Tool calls repeated or blocked due to uncertain execution.
- Success/error outcome.

Do not log secrets, API keys, raw private prompts, or entire tool arguments/results by default. Follow existing redaction/privacy rules.

---

## 9. Runtime algorithm

Implement and test this conceptual flow against the actual current orchestration loop:

```text
USER TURN
   |
   v
Load canonical conversation + task checkpoint
   |
   v
Build stable prefix + active append-only stream
   |
   v
Select provider/model
   |
   v
Render provider request + cache controls
   |
   v
Call LLM
   |
   +---- provider failure? ---- yes ----> classify/retry/failover
   |                                      |
   |                                      v
   |                             rebuild request from canonical state
   |                             (never depend on previous provider cache)
   |
   v
Assistant text / tool calls
   |
   v
Resolve tool identity + underlying policy
   |
   v
Execute tool with durable execution status
   |
   v
Large result?
   | yes
   +----> offload before message append; return preview + artifact handle
   |
   v
Append assistant/tool result to active stream
   |
   v
Budget boundary reached?
   | no
   +----> next LLM iteration (append-only)
   |
   | yes
   v
Tier 1 deterministic prune/dedupe/offload references
   |
   v
Still above safe budget?
   | yes
   +----> Tier 2 checkpoint summary
   |
   v
Rebuild active context once
   |
   v
New append-only baseline
```

Keep existing maximum-round, request timeout, loop guard, cancellation, and processing-lane semantics unless the conversion explicitly requires a change and tests justify it.

---

## 10. Tests and acceptance criteria

### Context correctness

- Active message list remains append-only between compaction boundaries.
- A newly generated large tool result is offloaded before being appended.
- Immutable history retains the exact original output.
- Artifact preview and handle are sufficient to retrieve the full result.
- One threshold crossing causes at most one context rebuild.
- Tier 2 summarization is skipped when Tier 1 pruning meets the budget.
- Checkpoint preserves objective, constraints, completed work, findings, decisions, failed attempts, pending actions, and artifact references.
- Last 2–3 raw turns are preserved as configured.
- No private chain-of-thought is persisted.

### Provider and cache correctness

- Same canonical context renders valid requests for every supported provider.
- Provider-specific cache markers are added only by the appropriate renderer.
- Unsupported caching is a normal no-cache path, not an error.
- Provider/model changes do not discard canonical context.
- Cache hit/miss metrics are extracted correctly when available.
- Cache misses never alter correctness.
- Context token budgeting remains independent of cache-hit token savings.

### Failover correctness

- Simulated provider failure resumes from canonical state.
- Completed tool calls are not repeated.
- Ambiguous writes are not automatically replayed.
- Tool IDs are valid for each provider while stable internal IDs remain intact.
- Message role and tool-result ordering satisfy each provider's current API contract.
- Opaque provider reasoning/signature payloads are not forwarded across providers.
- Partial streaming/tool-call responses do not corrupt canonical state.

### MWS gateway and policy

- Fixed top-level MWS meta-tool definitions remain stable across turns.
- Child-tool discovery works for all configured providers.
- Underlying child-tool risk is resolved before execution.
- Reads, writes, deletes, shell commands, and database mutations follow policy.
- Unknown tools and ambiguous tool identities fail safely.
- MWS unavailable/disabled behavior remains graceful and explicit.
- Existing direct local Windows tools continue to work.
- Tool schema refresh does not silently bypass policy or corrupt an active tool call.

### Regression and performance

Run focused tests first, then the relevant broader suite. Avoid a slow full CI workflow as the first feedback loop.

Compare 3–5 representative multi-step tasks:
1. Multi-file code investigation with several file reads.
2. Task with large search/tool outputs and artifact retrieval.
3. Desktop/local Windows tool task.
4. MWS read followed by an authorized write.
5. Provider failure mid-task followed by successful failover.

Record baseline versus converted:
- Input tokens per request.
- Cached versus uncached tokens.
- Cache writes.
- Context construction and provider latency.
- Number of compactions and summary calls.
- Extra tool-discovery turns.
- Repeated tool calls.
- Task completion and correctness.

Do not claim performance improvement without measured evidence. A static gateway can reduce schema tokens but may add discovery turns; measure the trade-off.

---

## 11. Implementation phases

### Phase 0 — Baseline, failover parity, and evidence (P0)
- Inspect remaining unverified internals in `context_engine.py`, `context_compressor.py`, `message_sanitizer.py`, `tool_orchestrator.py`, and `mcp/mcp_tools.py`.
- Extract a shared provider-attempt preparation layer in `orchestrator/core.py` used by both `chat()` and `chat_stream()` so messages are rendered fresh per attempt (`strip_cache_control()` + `build_prompt_cache_plan()`).
- Tighten `is_anthropic_backend()` in `orchestrator/prompt_caching.py` so endpoint compatibility is respected, and enable usage reporting in streaming where supported.
- Add `tests/test_prompt_caching.py` covering Anthropic→OpenAI failover, OpenAI→Anthropic failover, Claude on incompatible endpoints, streaming rate-limit failover, and repeated retries without accumulating breakpoints.

### Phase 1 — Canonical continuity and metrics (P0)
- Establish or adapt canonical message/task state without mutating canonical history during provider rendering.
- Preserve immutable execution history.
- Add/verify task checkpoint fields, especially `failed_attempts` and artifact references.
- Add per-request metrics (including cache read/write/uncached tokens and failover telemetry).

### Phase 2 — Eager artifact offloading and one-boundary compaction (P0–P1)
- Offload large MWS/local tool results before prompt insertion (`artifact_store`), keeping `message_sanitizer.py` strictly for structural repairs.
- Implement deterministic Tier 1 pruning.
- Add optional Tier 2 checkpoint summarization.
- Ensure one rebuild per boundary and append-only behavior between boundaries.
- Add focused unit tests.

### Phase 3 — Provider rendering, cache adapters, and MCP structured results (P1)
- Reuse existing OpenAI-style structures if viable; isolate provider-specific renderers.
- Implement minimal supported cache markers and usage parsing.
- Introduce a normalized MCP result envelope in `orchestrator/mcp/client.py` / `mcp_tools.py` so images and structured blocks are preserved and large payloads use artifact references.
- Verify provider/model API behavior and current pricing documentation; test no-cache fallback.

### Phase 4 — MWS static gateway and policy-safe dispatch (P1–P2)
- Prototype stable local core tools + MWS meta-tools.
- Compare against current query-specific schema selection.
- Resolve actual underlying child-tool risk before confirmation/execution.
- Preserve MWS artifact retrieval and discovery generation handling.
- Keep a fallback/rollback path until tests and measurements pass.

### Phase 5 — Failover hardening and benchmarks
- Validate canonical-to-provider conversion.
- Normalize tool IDs/roles/content safely.
- Guard ambiguous non-idempotent operations.
- Run representative end-to-end tasks and compare metrics.
- Update architecture and conversion documentation with actual final behavior.

Do not start vector retrieval or explicit Gemini cached-content resource management in P0. Revisit them only after the P0 measurements show a real need.

---

## 12. Important design decisions to preserve

1. **Do not make prompt caching the memory system.**
2. **Do not mutate active history every turn.**
3. **Do not run two independent prune/compact passes that each reset the prefix.**
4. **Do not summarize exact source artifacts away.**
5. **Do not replay uncertain writes during failover.**
6. **Do not allow generic `call_tool` to bypass underlying-tool policy.**
7. **Do not assume MWS static meta-tools are already active in Raphael's desktop LLM path; verify and implement deliberately.**
8. **Do not force a 15-module abstraction. Reuse existing modules and start lean.**
9. **Do not hardcode provider TTLs/pricing/capabilities without current verification.**
10. **Do not confuse cached input tokens with reduced logical context tokens.**
11. **Do not treat the documented 4096-token request budget as the model context window without tracing its implementation.**
12. **Do not remove current behavior or tests merely to simplify the conversion.**

---

## 13. Required completion report

When implementation is complete, update `docs/conversion.md` with:

- What was already implemented before this work.
- What changed, with source paths and symbols.
- Final runtime architecture and request sequence.
- Final MWS tool exposure strategy and policy enforcement path.
- Provider-specific rendering/cache behavior actually implemented.
- Failover behavior and limitations.
- Compaction/offloading behavior and configuration.
- Test commands and exact results.
- Before/after measurements for the representative tasks.
- Known limitations and follow-up work.
- Any planned item intentionally deferred, with reason.

Update `docs/architecture.md` only where current-state descriptions have become inaccurate. Keep it a current-state architecture document, not a speculative roadmap.

### Final response from the agent

Return:
1. Concise summary of completed phases.
2. Files changed.
3. Tests run and results.
4. Before/after measurements.
5. Remaining risks or deferred work.
6. Confirmation that no unrelated user changes were overwritten.
7. Git status; do not commit/push unless asked.
