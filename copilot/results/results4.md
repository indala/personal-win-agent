# Iteration 4 Results - Phase 4

## Summary

Implemented policy-safe MWS wrapped-tool dispatch, bounded artifact range reads, and an opt-in
static meta-tool schema mode while preserving query-dependent selection as the default.

## Files and symbols created or modified

- `orchestrator/policy.py`
  - Added `evaluate_wrapped_tool_call()`.
  - Added wrapped MWS detection to `evaluate_tool_call()`.
  - Validates server/tool identity against an optional trusted catalog.
  - Fails closed for unknown tools, malformed arguments, missing catalogs, and name collisions.
  - Ignores model-supplied `risk` and `read_only` hints.
  - Applies underlying tool policy for reads, writes, deletes, shell commands, and database mutation.

- `orchestrator/context/store.py`
  - Added `ArtifactStore.read_range()`.
  - Strictly validates artifact IDs.
  - Clamps offsets and limits and returns bounded slice metadata or clean not-found results.

- `orchestrator/tool_orchestrator.py`
  - Added `static_meta_tools: bool = False` to `select_tool_schemas()`.
  - Added static mode support to `ToolOrchestrator.select_schemas()` and
    `ToolOrchestrator.get_filtered_schemas()`.
  - Static mode selects core local schemas plus MWS search/describe/call/read-artifact schemas
    without individual MWS child schemas.

- `tests/test_mws_policy_dispatch.py`
  - Added ten policy, collision, spoofing, artifact, and stable-schema tests.

## Verification

### `python -m pytest tests/test_mws_policy_dispatch.py -v`

Exact result:

```text
10 passed in 0.07s
```

### `python -m pytest tests/test_tool_orchestrator.py -v`

Exact result:

```text
5 passed in 1.77s
```

### `python -m pytest tests/test_mcp_phase5.py -v`

Exact result:

```text
12 passed in 0.71s
```

### `python -m pytest tests/test_context_engine.py -v`

Exact result:

```text
6 passed in 0.07s
```

### `python -m pytest tests/test_orchestrator.py -v`

Exact result:

```text
25 passed in 2.96s
```

## Compatibility and rollout

- Existing query-dependent `select_tool_schemas()` behavior remains the default.
- Static meta-tool mode is opt-in and does not replace child schemas unless explicitly enabled.
- Existing policy behavior for native tools remains unchanged.
- Generic wrapped MWS calls without a trusted live catalog fail closed/require confirmation.
- No vector/FTS5 retrieval or static gateway replacement was added.

## Remaining risks

- The live MWS discovery catalog is not yet passed into every `ToolExecutor` wrapper call; until
  that integration is complete, wrapper dispatch without a trusted catalog remains conservative.
- Trusted catalog metadata for operation/risk classification should come from live MWS schemas and
  be refreshed with the MCP generation.
- The static meta-tool set should be benchmarked for discovery-turn overhead and policy/latency
  behavior before it becomes the default.
- Artifact range reads are local disk-only and do not yet bridge MWS artifact handles.
