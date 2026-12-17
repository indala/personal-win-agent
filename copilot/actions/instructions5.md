# Iteration 5 Instructions — Phase 5: Live Catalog Wiring, End-to-End Conversion Suite & Final Doc Reconciliation

**Reference architecture:** `docs/context-engine-provider-aware-conversion.md` (Sections 10, 11, 13).  
**Scope:** Close the remaining Phase 4/5 integration seams, add an end-to-end conversion test suite covering all 5 representative workflows, run the full converted test suite, and append the dated completion report to `docs/conversion.md`.

---

## 1. Required Implementation & Integration

### A. Wire Live Trusted MCP Catalog into `ToolExecutor`
1. Inspect `ToolExecutor.execute()` (in `orchestrator/core.py` or wherever `ToolExecutor` is defined) and `MCPToolManager` / `MCPToolAdapter` in `orchestrator/mcp/mcp_tools.py`.
2. When `ToolExecutor.execute()` evaluates a generic MWS `call_tool` / `mws__call_tool` wrapper via `evaluate_tool_call()`, pass the live `trusted_catalog` built from the active MCP schemas/tool map (refreshed when MCP discovery generation changes) so wrapped reads/writes/deletes/shell/DB calls resolve against the live catalog automatically rather than always falling back to missing-catalog mode.

### B. Populate Remaining Context Metrics Fields (`orchestrator/core.py`)
1. Ensure `LLMClient._record_context_metrics()` populates `failover_from`, `failover_to`, and `failover_reason` when `_switch_backend()` occurs, and records `offloaded_artifacts_count` when tool results are offloaded.

### C. Add End-to-End Conversion & Regression Suite (`tests/test_context_conversion_e2e.py`)
Cover the 5 representative multi-step scenarios from `docs/context-engine-provider-aware-conversion.md` Section 10:
1. **Multi-step investigation & append-only prefix:** Multiple turns stay strictly append-only until the boundary, then Tier 1 deduplicates repeated outputs without calling Tier 2 when below floor.
2. **Large tool output → eager offload → bounded retrieval:** Oversized output is offloaded before appending to `CanonicalContext`, `ExecutionLog` preserves the full payload, and `ArtifactStore.read_range()` retrieves exact slices.
3. **Wrapped MWS read + authorized write via `ToolExecutor`:** With live `trusted_catalog`, a wrapped read is allowed and a wrapped write triggers confirmation/policy enforcement.
4. **Mid-task provider failover (Anthropic ↔ OpenAI, streaming & non-streaming):** Canonical state survives failover, `cache_control` and opaque reasoning fields are stripped on OpenAI fallback, and ambiguous post-dispatch MCP transport failures are never replayed.
5. **Static meta-tools vs. query-specific schema token comparison:** Deterministic test comparing schema token count of `select_tool_schemas(..., static_meta_tools=True)` vs. query-specific selection on a representative multi-tool registry.

### D. Update `docs/conversion.md` Completion Report
Per `docs/context-engine-provider-aware-conversion.md` Section 13:
- Append a dated `## Implementation Completion Report (2026-12-17)` section at the end of `docs/conversion.md` (do **not** delete historical sections).
- Document:
  - Exact files and symbols created/modified across Iterations 1–5.
  - Final context lifecycle (canonical structures, `ExecutionLog`, `ArtifactStore`, `OneBoundaryCompactor`).
  - Final provider rendering, cache handling, and failover behavior (`render_for_provider`, `extract_usage_metrics`, `MetricsLogger`).
  - Final MCP structured envelope and underlying-tool policy dispatch (`call_tool_structured`, `evaluate_wrapped_tool_call`, `static_meta_tools` opt-in).
  - Exact test commands and observed results.
  - Intentionally deferred items (vector/FTS5 retrieval, explicit Gemini cached-content resources, live provider tokenizer/pricing calibration).
- Only touch `docs/architecture.md` if a specific current-state statement is now factually wrong; otherwise leave it untouched.

---

## 2. Verification

Run all converted suites together in one command and report exact pass/fail counts:
- `python -m pytest tests/test_context_conversion_e2e.py tests/test_mws_policy_dispatch.py tests/test_provider_renderers.py tests/test_mcp_structured_results.py tests/test_mcp_phase5.py tests/test_context_engine.py tests/test_prompt_caching.py tests/test_rate_limit_failover.py tests/test_tool_orchestrator.py tests/test_orchestrator.py -v`

Also check `git status -s` (do **not** commit or push).

Write your complete response (summary of changes, exact files/symbols modified, full pytest results, `git status -s` summary, and remaining deferred items) in `e:\mohan\raphael\copilot\results\results5.md`.
