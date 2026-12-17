# Instructions 7 Results - Hot-Path Latency

## Summary

Removed interactive-turn LLM calls from agent evolution memory, eliminated the
`ThreadPoolExecutor` shutdown wait leak, stopped memory/system-prompt rebuilding inside tool rounds,
and raised configurable request budgets to practical defaults.

## Files modified

- `memory/agent_memory.py`
  - `get_context()` is now fully local and never calls `_call_llm()`.
  - Added normalized token scoring for rules/corrections.
  - Empty queries return up to 5 active rules.
  - Non-empty queries return overlap-ranked rules/corrections with a clean 8-item cap.
  - Added TTL/in-memory cache invalidation from `_save()`.

- `orchestrator/core.py`
  - `_get_system_prompt()` now uses an explicit shared-deadline `ThreadPoolExecutor` and
    `shutdown(wait=False, cancel_futures=True)`.
  - `process()` and `process_message_events()` no longer rebuild `_get_system_prompt()` inside tool
    rounds.
  - Later rounds only replace the `[TASK CONTEXT]` tail, preserving the static prefix.
  - `RequestBudget` now defaults from `config.REQUEST_TIME_BUDGET_SECONDS` and
    `config.REQUEST_MAX_TOKENS`.

- `config.py`
  - Added `REQUEST_TIME_BUDGET_SECONDS = 90.0`.
  - Added `REQUEST_MAX_TOKENS = 16384`.

- `tests/test_hot_path_latency.py`
  - Added zero-LLM memory, bounded prompt-fetch, single-memory-fetch multi-round, and budget
    configuration coverage.

## Verification

Exact combined command:

```text
python -m pytest tests/test_hot_path_latency.py tests/test_orchestrator.py tests/test_context_conversion_e2e.py tests/test_prompt_caching.py -v
```

Exact result:

```text
41 passed in 3.20s
```

## Git status

`git status -s` showed modified source/test files plus existing untracked workspace paths. No commit
or push was performed.
