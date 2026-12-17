# Iteration 1 Instructions — Phase 0: Provider-Attempt Preparation & Prompt-Cache Failover Safety

**Reference architecture:** `docs/context-engine-provider-aware-conversion.md` (Phase 0) and `docs/conversion.md` (Critical Findings 1 & 2).  
**Scope:** Keep changes tightly scoped to `orchestrator/prompt_caching.py`, `orchestrator/core.py`, and a new `tests/test_prompt_caching.py` (plus any minimal existing-test updates if needed). Do **not** start Phase 1/2 context-compactor or MWS changes in this iteration.

---

## 1. Problem to Solve

1. **Cache metadata leakage across failover (`orchestrator/core.py`):**
   - `LLMClient.chat()` (around L461–468) and `LLMClient.chat_stream()` (around L708–715) call `build_prompt_cache_plan()` **once before** their retry/failover loops.
   - When `_switch_backend()` switches to a non-Anthropic fallback (or `chat()` switches to `fallback_m`), `kwargs["messages"]` still contains `cache_control` blocks from the initial attempt. `strip_cache_control()` exists in `orchestrator/prompt_caching.py` (L113) but is never called during failover.
2. **Divergent attempt preparation between `chat()` and `chat_stream()` (`orchestrator/core.py`):**
   - Both methods implement separate retry/failover loops and mutate `kwargs["model"]` / `self.backend` without re-rendering `kwargs["messages"]` for the new endpoint/model.
3. **Over-broad Anthropic detection (`orchestrator/prompt_caching.py`):**
   - `is_anthropic_backend(base_url, model)` (L55–60) returns `True` whenever `_CLAUDE_MODEL_RE.match(model or "")` matches `^claude`, even if `base_url` is an incompatible non-Anthropic endpoint (e.g., a local OpenAI-compatible proxy or Azure/custom endpoint).

---

## 2. Required Design & Implementation

### A. Tighten `is_anthropic_backend()` in `orchestrator/prompt_caching.py`
1. Inspect all callers of `is_anthropic_backend` and `build_prompt_cache_plan` across the repo first.
2. Update `is_anthropic_backend(base_url: str, model: str) -> bool` so that:
   - If `base_url` is provided and matches `_ANTHROPIC_HOST_RE` (e.g., `api.anthropic.com`, `openrouter.ai`, etc. — preserve existing supported hosts), return `True` (for OpenRouter, only when targeting a Claude model if that is the existing contract; verify in `prompt_caching.py` L1–55).
   - If `base_url` is provided and points to a **non-Anthropic** host (e.g. `api.openai.com`, `localhost`, `127.0.0.1`, custom OpenAI-compatible URL), return `False` even if `model` starts with `claude`.
   - Only fall back to `_CLAUDE_MODEL_RE` when `base_url` is empty/unset (if needed for default Anthropic SDK/client configs) or check `endpoint` type if available.

### B. Extract a Shared Provider-Attempt Preparation Helper in `orchestrator/core.py`
1. Keep the caller's `messages` (canonical history) **unmutated** across all attempts.
2. Add a clean helper on `LLMClient` (e.g., `_prepare_messages_for_endpoint(self, canonical_messages: list[dict], *, base_url: str, model: str) -> list[dict]`):
   - Always start from `canonical_messages` (never from a previously annotated `kwargs["messages"]`).
   - Run `strip_cache_control(canonical_messages)` first so no stale provider-specific `cache_control` blocks can ever survive.
   - Run `build_prompt_cache_plan(prepared, base_url=base_url, model=model)` for the **current** attempt's `self._ep.base_url` and `model`.
3. Use this helper in **both** `LLMClient.chat()` and `LLMClient.chat_stream()`:
   - On the initial attempt.
   - Before every fallback model attempt (`fallback_m`).
   - Immediately after every `_switch_backend(...)` failover (both in `chat()` and in `chat_stream()`).
   - When `chat_stream()` falls back to `self.chat(messages, ...)`, ensure it passes the original unmutated `messages`, not annotated `kwargs["messages"]`.
4. Check `"stream_options": {"include_usage": False}` in `chat_stream()` (L702): inspect whether any existing tests or providers rely on `False` vs `True`. Do **not** blindly flip it if incompatible endpoints reject `stream_options`; document your finding in the results file.

### C. Add `tests/test_prompt_caching.py`
Create `tests/test_prompt_caching.py` covering at minimum:
1. **Anthropic primary → OpenAI fallback (`chat`):** `cache_control` is present on the Anthropic attempt and completely stripped on the OpenAI fallback attempt.
2. **OpenAI primary → Anthropic fallback (`chat`):** `cache_control` is absent on the OpenAI attempt and injected on the Anthropic fallback attempt.
3. **Claude model on incompatible endpoint:** `is_anthropic_backend("https://api.openai.com/v1", "claude-3-5-sonnet")` (and localhost OpenAI proxy) returns `False` and does not inject `cache_control`.
4. **Streaming rate-limit failover (`chat_stream`):** 429 on Anthropic primary switches to OpenAI fallback and sends messages without `cache_control`.
5. **Repeated retries without breakpoint accumulation:** Canonical `messages` passed in by caller are never mutated, and repeated preparation calls do not duplicate `cache_control` blocks.
6. **`strip_cache_control` edge cases:** Single text block collapses cleanly to string; multi-block content preserves list structure without `cache_control`; non-list content is preserved untouched.

---

## 3. Verification

Run focused pytest suites after your edits and report exact pass/fail counts:
- `pytest tests/test_prompt_caching.py -v`
- `pytest tests/test_rate_limit_failover.py -v`
- `pytest tests/test_orchestrator.py -v`

Write your complete response (summary of changes, exact files/symbols modified, `stream_options` finding, test commands and exact output, and any remaining risks) in `e:\mohan\raphael\copilot\results\results1.md`.
