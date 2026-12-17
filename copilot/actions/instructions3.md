# Iteration 3 Instructions — Phase 3: Provider Renderers, Per-Request Metrics, Orchestrator Loop Wiring & Normalized MCP Results

**Reference architecture:** `docs/context-engine-provider-aware-conversion.md` (Sections 6, 7, 8, 10, 11) and `docs/conversion.md` (Finding 3).  
**Scope:** Build `orchestrator/context/renderers.py` and `orchestrator/context/metrics.py`, wire eager artifact offloading + `ExecutionLog` + `MetricsLogger` into `orchestrator/core.py`, and add normalized structured MCP results in `orchestrator/mcp/client.py` / `orchestrator/mcp/mcp_tools.py`. Do **not** implement vector/FTS5 retrieval or MWS static meta-tool replacement yet.

---

## 1. Required Design & Implementation

### A. Create `orchestrator/context/renderers.py`
Centralize provider-aware message rendering and usage extraction without mutating canonical messages:
1. `render_for_provider(messages: list[dict], *, base_url: str = "", model: str = "", provider: str = "") -> list[dict]`:
   - Start from canonical `messages` (never mutate the input list or its dicts).
   - Strip `cache_control` via `strip_cache_control()`.
   - Strip opaque provider-specific reasoning/signature fields (`reasoning_content`, `thinking`, `thought_signature`, `encrypted_content`) when rendering for a different/generic provider so cross-provider failover never leaks incompatible fields.
   - Normalize tool-call/tool-result ordering and empty/unsupported content blocks safely (reusing `orchestrator/message_sanitizer.py` helpers where appropriate, without mutating canonical state).
   - Apply minimal Anthropic `cache_control` breakpoints via `build_prompt_cache_plan(..., base_url=base_url, model=model)` only when eligible.
2. `extract_usage_metrics(response: Any, *, provider: str = "", model: str = "") -> dict`:
   - Safely extract (returning `0` when absent, never raising on missing attributes):
     - `input_tokens` (`prompt_tokens` / `input_tokens`)
     - `output_tokens` (`completion_tokens` / `output_tokens`)
     - `cached_input_tokens` (OpenAI `prompt_tokens_details.cached_tokens`, Anthropic `cache_read_input_tokens`, Gemini `cached_content_token_count`)
     - `cache_write_tokens` (Anthropic `cache_creation_input_tokens`)
3. Update `LLMClient._prepare_messages_for_endpoint()` in `orchestrator/core.py` to delegate to `render_for_provider()`.

### B. Create `orchestrator/context/metrics.py`
1. `ContextMetricsRecord` dataclass:
   - `request_id`, `timestamp`, `provider`, `model`, `input_tokens`, `cached_input_tokens`, `cache_write_tokens`, `output_tokens`, `estimated_context_tokens`, `static_prefix_hash`, `checkpoint_version`, `compaction_tier`, `offloaded_artifacts_count`, `latency_ms`, `failover_from`, `failover_to`, `failover_reason`, `outcome`.
2. `MetricsLogger`:
   - Writes redacted JSONL records to `RAPHAEL_DATA_DIR/context_metrics.jsonl` (or an explicit `log_path` / in-memory list for tests).
   - Must **never** log API keys, secrets, raw prompts, or full tool arguments/results.

### C. Wire Eager Offloading, `ExecutionLog`, and `MetricsLogger` into `orchestrator/core.py`
1. Inspect how `RaphaelOrchestrator` appends `"role": "tool"` messages during its tool loop in `orchestrator/core.py`.
2. Before appending a tool result to the active message list, pass it through `ArtifactStore.offload_if_large()` (via `DefaultContextEngine`'s `ArtifactStore` or a shared session store) so oversized tool outputs are offloaded on arrival and the active message receives the concise preview + `artifact_id` handle.
3. Record user, assistant, tool-call, tool-result, artifact-offload, and failover events into `ExecutionLog` (and emit `ContextMetricsRecord` per LLM call in `LLMClient.chat()` / `chat_stream()`), without breaking existing `tests/test_orchestrator.py` or `tests/test_rate_limit_failover.py` mocks.

### D. Normalized MCP Result Envelope (`orchestrator/mcp/client.py`, `orchestrator/mcp/mcp_tools.py`)
1. In `orchestrator/mcp/client.py`:
   - Add `call_tool_structured(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]` on `MCPServerConnection` returning a normalized envelope:
     ```python
     {
         "status": "success" | "error",
         "content": [
             {"type": "text", "text": "..."},
             {"type": "image", "mime_type": "image/png", "data": "..."},
             # or {"type": "resource" | "unknown", "data": ...}
         ],
         "metadata": {"server": self.name, "tool": name},
     }
     ```
   - Preserve the existing no-replay-after-dispatch transport error handling.
   - Keep `call_tool(...) -> str` backwards-compatible by delegating to `call_tool_structured()` and formatting text blocks + concise image/resource placeholders (instead of raw `str(ImageContent(...))` dumps), raising `RuntimeError` on `status == "error"`.
2. In `orchestrator/mcp/mcp_tools.py`:
   - Expose or preserve structured result access where appropriate (e.g., helper or optional structured executor) while keeping `get_tool_map()` callables returning `str` for existing `ToolExecutor` callers.

---

## 2. Tests to Add

1. **`tests/test_provider_renderers.py`:**
   - Cross-provider rendering strips `cache_control` and opaque reasoning/signature fields without mutating canonical messages.
   - `extract_usage_metrics()` handles OpenAI (`prompt_tokens_details.cached_tokens`), Anthropic (`cache_read_input_tokens`, `cache_creation_input_tokens`), Gemini (`cached_content_token_count`), and missing usage safely.
   - `MetricsLogger` writes valid JSONL to `tmp_path` and never leaks raw prompt/secret fields.
2. **`tests/test_mcp_structured_results.py`:**
   - `MCPServerConnection.call_tool_structured()` preserves `TextContent` and `ImageContent` blocks cleanly.
   - `MCPServerConnection.call_tool()` remains backwards-compatible for text and formats image blocks cleanly without dumping raw reprs.
   - Error responses (`isError=True`) and post-dispatch transport failures (no replay) behave safely.

---

## 3. Verification

Run focused pytest suites after your edits and report exact pass/fail counts:
- `python -m pytest tests/test_provider_renderers.py -v`
- `python -m pytest tests/test_mcp_structured_results.py -v`
- `python -m pytest tests/test_mcp_phase5.py -v`
- `python -m pytest tests/test_context_engine.py -v`
- `python -m pytest tests/test_prompt_caching.py -v`
- `python -m pytest tests/test_rate_limit_failover.py -v`
- `python -m pytest tests/test_orchestrator.py -v`

Write your complete response (summary of changes, exact files/symbols created or modified, test commands and exact output, and any remaining risks) in `e:\mohan\raphael\copilot\results\results3.md`.
