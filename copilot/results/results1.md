# Iteration 1 Results - Phase 0

## Summary

Implemented provider-attempt message preparation and prompt-cache failover safety.

## Files and symbols changed

- `orchestrator/prompt_caching.py`
  - Tightened `is_anthropic_backend()`:
    - Anthropic hosts return Anthropic-cache compatible.
    - OpenRouter is compatible only for Claude models.
    - OpenAI, localhost, loopback, and custom non-Anthropic hosts return `False`.
    - Empty base URLs fall back to Claude-model detection.

- `orchestrator/core.py`
  - Added `LLMClient._prepare_messages_for_endpoint()`.
  - The helper always starts from canonical messages, strips all `cache_control` blocks, then
    adds breakpoints only for the current endpoint/model.
  - Updated `LLMClient.chat()` to prepare messages initially and after fallback-model and
    fallback-backend selection.
  - Updated `LLMClient.chat_stream()` to prepare messages initially and after rate-limit endpoint
    switching.
  - Streaming fallback to non-streaming chat continues to pass the original unannotated
    `messages` list.

- `tests/test_prompt_caching.py`
  - Added Anthropic-to-OpenAI and OpenAI-to-Anthropic chat failover tests.
  - Added incompatible Claude-endpoint detection tests.
  - Added streaming rate-limit failover coverage.
  - Added repeated-preparation and cache strip edge-case coverage.

## `stream_options` finding

No existing test or provider-specific code in the inspected Python source relied on
`stream_options.include_usage = True`. The existing `False` setting remains unchanged because
some OpenAI-compatible endpoints reject `stream_options`, and the setting suppresses usage/cache
telemetry rather than changing provider correctness. Cache usage metrics should be added separately
when provider support is verified.

## Verification

### `python -m pytest tests/test_prompt_caching.py -v`

Exact result:

```text
6 passed in 1.44s
```

### `python -m pytest tests/test_rate_limit_failover.py -v`

Exact result:

```text
4 passed in 1.02s
```

### `python -m pytest tests/test_orchestrator.py -v`

Exact result:

```text
25 passed in 2.78s
```

## Remaining risks

- Anthropic cache breakpoint positioning and provider pricing/support should be verified against
  current official documentation before expanding cache behavior.
- Streaming cache usage metrics are not currently captured because `include_usage` remains false.
- Provider failover still requires broader canonical history/provider wire-format work; this
  iteration is limited to cache metadata safety.

## Repository state

No unrelated user changes were overwritten. Existing untracked documentation files and the
`copilot/` workspace remain untouched aside from this iteration's requested results file.