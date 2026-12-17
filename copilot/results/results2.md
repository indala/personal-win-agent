# Iteration 2 Results - Phase 1 and Phase 2

## Summary

Implemented the lean canonical context structures, immutable execution log, disk-backed artifact
store, eager large-output offloading, and one-boundary Tier 1/Tier 2 compaction. Integrated the
new compactor into `DefaultContextEngine` and removed append-breaking pruning from context
selection and the orchestrator fast path.

## Files and symbols created

- `orchestrator/context/canonical.py`
  - `FailedAttempt`
  - `ArtifactRef`
  - `TaskCheckpoint`
  - `CanonicalContext`
  - `CanonicalContext.static_prefix_hash()`
  - `CanonicalContext.append_message()`

- `orchestrator/context/store.py`
  - `ExecutionLog`
  - `ArtifactStore`
  - `ArtifactStore.offload_if_large()`

- `orchestrator/context/compactor.py`
  - `estimate_tokens()`
  - `OneBoundaryCompactor`
  - One-boundary Tier 1 deterministic pruning and optional Tier 2 structured checkpoint summary

- `tests/test_context_engine.py`
  - Added append-only, artifact, immutable-log, Tier 1, Tier 2, and graceful-fallback tests.

## Files and symbols modified

- `orchestrator/context_engine.py`
  - `DefaultContextEngine.__init__()` now owns an optional artifact store and execution log.
  - `DefaultContextEngine.select_context()` now only returns shallow copies and never trims or
    mutates history.
  - `DefaultContextEngine.compress()` delegates to `OneBoundaryCompactor`.
  - Existing `select_context`, `on_turn_complete`, `compress`,
    `get_default_engine`, and `set_default_engine` signatures remain intact.

- `orchestrator/context_compressor.py`
  - `ContextCompressor.prune_tool_results_only()` is now a compatibility copy-only operation.
  - Its legacy fallback `compress()` no longer emits the vague static summary placeholder.

- `orchestrator/core.py`
  - `_compact_history()` no longer calls in-place tool-result pruning.
  - The default engine receives compression work only after the minimum-history guard.
  - Prompt-cache provider-attempt preparation from Iteration 1 remains in place.

## Compatibility notes

- `ContextEngine`, `DefaultContextEngine`, `get_default_engine()`, `set_default_engine()`,
  `select_context()`, `on_turn_complete()`, and `compress()` signatures remain backward-compatible.
- Custom context engines still receive the existing `compress(history, llm, max_history)` call.
- `ContextCompressor.prune_tool_results_only()` now avoids permanent data mutation instead of
  truncating tool results.
- Tool-call/tool-result pairs are protected together in the compactor's raw tail.
- The immutable execution log remains separate from canonical prompt compaction.

## Verification

### `python -m pytest tests/test_context_engine.py -v`

Exact result:

```text
6 passed in 0.08s
```

### `python -m pytest tests/test_prompt_caching.py -v`

Exact result:

```text
6 passed in 1.16s
```

### `python -m pytest tests/test_orchestrator.py -v`

Exact result:

```text
25 passed in 2.79s
```

## Remaining risks

- The compactor's token estimate is deterministic character-based accounting, not provider/model
  tokenizer accounting. It should be replaced or calibrated by provider-specific token counts later.
- The integration currently uses an 8000-token default ceiling in `DefaultContextEngine`; actual
  usable model budgets and output reservations are not yet provider-aware.
- Tier 2 summaries currently use `LLMClient.chat()` and deterministic fallback. Provider-specific
  structured-output parsing and exact checkpoint persistence across new orchestrator sessions still
  need further integration.
- ExecutionLog JSONL and ArtifactStore disk persistence are implemented, but the orchestrator
  request loop does not yet record every event through `ExecutionLog` by default.
- No vector retrieval, MWS static meta-tools, or Gemini/OpenAI explicit cache adapters were added.

## Repository state

No unrelated user changes were overwritten. Pre-existing untracked documentation and `copilot/`
workspace files were preserved.
