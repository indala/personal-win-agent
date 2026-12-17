# Iteration 3 Results - Phase 3

## Summary

Implemented provider-neutral message rendering, normalized usage extraction, redacted context
metrics logging, eager tool-result offloading in the orchestrator loops, and normalized MCP result
envelopes.

## Files and symbols created

- `orchestrator/context/renderers.py`
  - `render_for_provider()`
  - `extract_usage_metrics()`

- `orchestrator/context/metrics.py`
  - `ContextMetricsRecord`
  - `MetricsLogger`

- `tests/test_provider_renderers.py`
  - Provider rendering, opaque-field removal, usage extraction, and redacted JSONL tests.

- `tests/test_mcp_structured_results.py`
  - Text/image structured MCP results, text compatibility formatting, errors, and no-replay
    transport failures.

## Files and symbols modified

- `orchestrator/core.py`
  - `LLMClient._prepare_messages_for_endpoint()` delegates to `render_for_provider()`.
  - Added `LLMClient._offload_tool_result()` and `LLMClient._record_context_metrics()`.
  - Added `ExecutionLog`, `ArtifactStore`, and `MetricsLogger` state to `LLMClient`.
  - `chat()` and `chat_stream()` now emit normalized success/error context metrics.
  - Added eager tool-result offloading to the legacy tool loop and the primary streaming/non-streaming
    tool loops.
  - Added `RaphaelOrchestrator._offload_context_tool_result()` so mocked `LLMClient` instances and
    custom context engines remain compatible.

- `orchestrator/mcp/client.py`
  - Added `MCPServerConnection.call_tool_structured()`.
  - `call_tool()` now delegates to the structured envelope and formats text, image, resource,
    and unknown blocks safely.
  - Preserved no-replay reconnect behavior for post-dispatch transport failures.

- `orchestrator/mcp/mcp_tools.py`
  - Added `MCPToolAdapter.get_structured_tool_map()` and structured executors.
  - Existing `get_tool_map()` callables remain string-returning for `ToolExecutor` compatibility.

## Verification

### `python -m pytest tests/test_provider_renderers.py -v`

Exact result:

```text
3 passed in 0.08s
```

### `python -m pytest tests/test_mcp_structured_results.py -v`

Exact result:

```text
4 passed in 0.64s
```

### `python -m pytest tests/test_mcp_phase5.py -v`

Exact result:

```text
12 passed in 0.74s
```

### `python -m pytest tests/test_context_engine.py -v`

Exact result:

```text
6 passed in 0.07s
```

### `python -m pytest tests/test_prompt_caching.py -v`

Exact result:

```text
6 passed in 1.48s
```

### `python -m pytest tests/test_rate_limit_failover.py -v`

Exact result:

```text
4 passed in 1.45s
```

### `python -m pytest tests/test_orchestrator.py -v`

Exact result:

```text
25 passed in 2.58s
```

## Compatibility notes

- Canonical message dicts and provider rendering inputs remain unmodified.
- Existing MCP string callables and `ToolExecutor` behavior remain unchanged.
- Post-dispatch MCP transport failures still reconnect only for future calls and never replay the
  ambiguous tool invocation.
- Orchestrator tests using mocked `LLMClient` instances continue to work.

## Remaining risks

- Provider usage extraction is defensive but provider SDK shapes can vary; exact response objects
  should be checked against live APIs.
- Metrics currently use character-based estimated context tokens and do not yet measure actual
  provider tokenizer counts or model context-window reservations.
- Failover reason and compaction tier fields are present but not yet fully populated in live
  orchestrator paths.
- MCP resource/image payloads are normalized without adding media persistence or provider-specific
  multimodal rendering; larger artifacts should be delegated to the artifact store later.
- No vector retrieval or MWS static meta-tool replacement was implemented.

## Repository state

No unrelated user changes were overwritten. Pre-existing untracked documentation and `copilot/`
workspace files were preserved.
