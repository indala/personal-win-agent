# Instructions 7: Eliminate Turn Hot-Path Latency, `get_context` LLM Overhead, Timeout Leak, and Premature Request Budget Cutoffs

## Background (from `user tests/testResult2.md`)
In live testing, even a trivial `"hi"` took `8.88s` and `"can you list tools you have end to end"` failed at `83.79s` with `Request budget exceeded (took >30s or >4096 tokens)` because:
1. `memory/agent_memory.py::get_context()` makes a **blocking LLM call** (`_call_llm(prompt, reason="get_context")`) on every single turn and even on `proactive_check` (`query=""`).
2. `orchestrator/core.py` calls `self._get_system_prompt(...)` **again after every tool round** (inside `process()` and `process_stream()`), re-running `get_context()` + memory fetches on every round and mutating `messages[0]`, which also busts provider prompt caches.
3. `orchestrator/core.py::_get_system_prompt()` wraps `ThreadPoolExecutor(max_workers=2)` in a `with` statement (`executor.shutdown(wait=True)` on `__exit__`), so when `get_context()` hangs past the 5s `future.result(timeout=5.0)`, `__exit__` blocks for up to `LLM_READ_TIMEOUT` (60s+ observed in `testResult2.md`) before logging `Memory context fetch timeout (5s)`.
4. `RequestBudget` in `orchestrator/core.py` hardcodes `time_budget_seconds = 30.0` and `max_tokens = 4096`, which is too tight for multi-round tool calls with 83 tools on slower/free endpoints.

---

## Tasks

### 1. Make `memory/agent_memory.py::get_context()` 100% Local (Zero LLM Calls on Hot Path)
- Update `get_context(agent_name: str, query: str) -> str` in `memory/agent_memory.py` so it **never** calls `_call_llm(..., reason="get_context")` during interactive turns.
- Instead, select relevant `rules` and `corrections` **locally in Python** (0 network latency):
  - If neither `rules` nor `corrections` exist, return `""`.
  - Normalize/tokenize `query` (alphanumeric lowercase words, ignoring common stopwords).
  - If `query` is empty/whitespace (e.g. `proactive_check`), return up to the top `5` active `rules` (or `""` if none) without calling any LLM.
  - Otherwise, score `rules` and `corrections` by keyword/token overlap against `query` (include always-relevant/high-overlap rules and top-K matching corrections, capped cleanly e.g. max 8 items total so prompt bloat is avoided; if no tokens overlap, include up to 3 most recent `rules` if any).
  - Add a lightweight in-memory TTL cache (or mtime-checked cache) invalidated whenever `_save()` writes to disk.
- Keep `_call_llm` strictly for background/offline evolution tasks (`maybe_consolidate()`, correction extraction, etc.) — never on `get_context()`.

### 2. Fix the `ThreadPoolExecutor` Timeout Leak in `orchestrator/core.py::_get_system_prompt()`
- In `_get_system_prompt()` (around lines 1862–1875), **remove** the `with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:` context manager because `__exit__` calls `shutdown(wait=True)` and blocks on hung futures.
- Manage the executor explicitly with a shared `5.0s` total deadline across both futures:
  ```python
  executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)
  try:
      user_mem_future = executor.submit(_fetch_user_memory)
      raphael_mem_future = executor.submit(_fetch_raphael_memory)
      deadline = time.monotonic() + 5.0
      ...
  except concurrent.futures.TimeoutError:
      logger.warning("Memory context fetch timeout (5s)")
      ...
  finally:
      executor.shutdown(wait=False, cancel_futures=True)
  ```
- Ensure a hung memory/context fetch returns within ~5s total rather than blocking for 60s+.

### 3. Stop Re-Fetching Memory & Mutating `messages[0]` Inside Tool Loops (`orchestrator/core.py`)
- In `process()` (around line 2498) and `process_stream()` (around line 2855), **stop** calling `self._get_system_prompt(user_input, task_context_str, input_mode=input_mode)` inside the tool-round loop.
- Build the base system prompt (including memory fetches) **once** at round 0.
- For subsequent tool rounds (`round_idx > 0`), only update/refresh the dynamic `[TASK CONTEXT]` section without re-running `_fetch_user_memory()` / `_fetch_raphael_memory()` or changing the static prefix/timestamp of `messages[0]` (e.g., via a helper or `reuse_cached_memory=True` / `task_context` update on the dynamic tail so prompt caching stays intact).

### 4. Make `RequestBudget` Configurable in `config.py` with Practical Defaults
- In `config.py`, add:
  - `REQUEST_TIME_BUDGET_SECONDS = 90.0`
  - `REQUEST_MAX_TOKENS = 16384`
- In `orchestrator/core.py`, update `RequestBudget` so its defaults read from `config.REQUEST_TIME_BUDGET_SECONDS` and `config.REQUEST_MAX_TOKENS` (with safe `getattr(config, ..., default)` fallbacks) instead of hardcoded `30.0` / `4096`.

### 5. Add Tests & Verify
- Create `tests/test_hot_path_latency.py` covering:
  1. `memory.agent_memory.get_context()` makes **0** `_call_llm` calls when `rules` and `corrections` are present (both with a query and with `query=""`).
  2. `_get_system_prompt()` returns promptly (~5s max, or mocked shorter timeout) without waiting on a slow/hanging memory future (`shutdown(wait=False)`).
  3. Multi-round tool calls in `process()` / `process_stream()` do not re-invoke `_fetch_user_memory` / `_fetch_raphael_memory` on rounds `>= 1`.
  4. `RequestBudget` picks up `config.REQUEST_TIME_BUDGET_SECONDS` and `config.REQUEST_MAX_TOKENS`.
- Run `pytest` on `tests/test_hot_path_latency.py`, `tests/test_orchestrator.py`, `tests/test_context_conversion_e2e.py`, and `tests/test_prompt_caching.py`.

---

## Output Requirement
Write your complete summary of changes, modified files, and exact `pytest` results to:
`e:\mohan\raphael\copilot\results\results7.md`
