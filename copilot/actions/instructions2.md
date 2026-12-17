# Iteration 2 Instructions — Phase 1 & 2: Canonical Context, Immutable Log, Eager Artifact Offloading & One-Boundary Compaction

**Reference architecture:** `docs/context-engine-provider-aware-conversion.md` (Sections 4, 8, 10, 11) and `docs/conversion.md`.  
**Scope:** Implement the lean canonical context, immutable execution log, eager artifact offloading, and one-boundary compaction modules under `orchestrator/context/`, and wire them cleanly into `orchestrator/context_engine.py` while preserving existing behavior and tests. Do **not** implement vector retrieval, MWS static meta-tools, or provider-specific Gemini/OpenAI cache adapters yet (those belong to later iterations).

---

## 1. Verified Current-State Gaps to Fix

1. **`DefaultContextEngine.select_context()` (`orchestrator/context_engine.py` L138–182):**
   - Currently runs `self._compressor.prune_tool_results_only(history)` on **every** request and performs rolling-window character slicing. This mutates historical tool outputs and breaks append-only prompt-cache prefix stability.
2. **`ContextCompressor.prune_tool_results_only()` (`orchestrator/context_compressor.py` L98–109):**
   - Truncates tool outputs in-place via `compress_tool_result()` without offloading the original full output to an artifact store, causing permanent data loss for large outputs.
3. **`ContextCompressor.compress()` (`orchestrator/context_compressor.py` L116–128):**
   - Replaces middle turns with a static placeholder (`"[System Summary: omitted N middle context turns]"`), losing `objective`, `constraints`, `completed_steps`, `findings`, `decisions`, `failed_attempts`, and `artifact_refs`.

---

## 2. Required Design & Implementation

First, inspect all callers of `DefaultContextEngine`, `get_default_engine`, `select_context`, `compress`, and `ContextCompressor` across `orchestrator/` and `tests/` so existing public signatures and callers remain compatible.

### A. Create `orchestrator/context/canonical.py`
Define clean, provider-neutral structures (using `dataclasses`):
1. `FailedAttempt`:
   - `action: str`
   - `error: str`
   - `reason_not_to_repeat: str = ""`
   - `timestamp: str = ""`
2. `ArtifactRef`:
   - `artifact_id: str`
   - `tool_name: str`
   - `content_type: str`
   - `byte_size: int`
   - `estimated_tokens: int`
   - `preview: str`
   - `created_at: str = ""`
3. `TaskCheckpoint`:
   - Fields: `task_id`, `original_objective`, `constraints: list[str]`, `completed_steps: list[str]`, `findings: list[str]`, `decisions: list[str]`, `failed_attempts: list[FailedAttempt]`, `pending_actions: list[str]`, `artifact_refs: list[ArtifactRef]`, `checkpoint_version: int = 0`, `updated_at: str = ""`.
   - Methods: `to_dict()`, `from_dict()`, and `to_prompt_block() -> str` (renders a concise, deterministic structured checkpoint block for the prompt; never includes private chain-of-thought).
4. `CanonicalContext`:
   - Fields: `system_prompt: str`, `checkpoint: TaskCheckpoint | None`, `messages: list[dict]` (append-only between compaction boundaries), `checkpoint_version: int = 0`.
   - Helper `static_prefix_hash() -> str` (SHA-256 of `system_prompt` + serialized checkpoint version if pinned) and `append_message(msg: dict)` (returns/appends without mutating earlier items).

### B. Create `orchestrator/context/store.py`
1. `ExecutionLog`:
   - Immutable append-only event log (in-memory list + optional JSONL persistence under `RAPHAEL_DATA_DIR` / `_user_settings/paths.py` data dir).
   - Records `user`, `assistant`, `tool_call`, `tool_result`, `artifact_offload`, `checkpoint`, and `error` events with timestamps and correlation/tool_call IDs.
   - Never pruned or mutated by compaction.
2. `ArtifactStore`:
   - Persists full raw tool outputs on disk (respecting `RAPHAEL_DATA_DIR` or an explicit `base_dir` for test isolation) and indexes them by `artifact_id`.
   - `put(content: str, *, tool_name: str, content_type: str = "text/plain") -> ArtifactRef`
   - `get(artifact_id: str) -> str | None`
   - `offload_if_large(content: str, *, tool_name: str, max_chars: int = 4000, preview_chars: int = 600) -> tuple[str, ArtifactRef | None]`:
     - If `len(content) <= max_chars`: return `(content, None)` untouched.
     - Otherwise: store full `content` in `ArtifactStore`, return `(formatted_preview_with_artifact_handle, artifact_ref)` **before** the result is appended to `CanonicalContext.messages`. The formatted preview must state the `artifact_id`, byte/token estimate, and how to retrieve the full content.

### C. Create `orchestrator/context/compactor.py`
Implement **one-boundary compaction** (single configurable budget threshold, default `0.70` of `usable_input_tokens`):
1. `estimate_tokens(messages: list[dict]) -> int`: deterministic token estimator (e.g., `chars // 4` + per-message overhead, or reuse `token_tracker` helper if appropriate).
2. `OneBoundaryCompactor`:
   - `should_compact(messages: list[dict], *, max_input_tokens: int, threshold: float = 0.70) -> bool`
   - `compact(context: CanonicalContext, *, max_input_tokens: int, target_floor_ratio: float = 0.50, protect_last_n: int = 4, llm: Any = None, artifact_store: ArtifactStore | None = None) -> tuple[CanonicalContext, dict]`:
     - **Tier 1 (deterministic pruning, 0ms, free):**
       - Preserve `protect_last_n` recent messages verbatim (keep tool-call/tool-result pairs intact—do not split an assistant `tool_calls` message from its `tool` responses).
       - In older turns: deduplicate identical repeated tool/file/search outputs, offload any remaining large historical tool payloads via `artifact_store` (if provided) or replace with concise deterministic stubs while recording `ArtifactRef`s.
       - Never drop `failed_attempts` or `TaskCheckpoint` state.
     - Recount estimated tokens. If `<= int(max_input_tokens * target_floor_ratio)`:
       - **Skip Tier 2 completely** and return rebuilt `CanonicalContext` (`checkpoint_version += 1`) + metrics dict (`{"tier1_ran": True, "tier2_ran": False, ...}`).
     - **Tier 2 (LLM checkpoint summary, only if still above target floor):**
       - If `llm` is provided, request a structured JSON/key-value checkpoint update summarizing older turns into `TaskCheckpoint` (preserving `original_objective`, `constraints`, `completed_steps`, `findings`, `decisions`, `failed_attempts`, `pending_actions`, `artifact_refs`).
       - If `llm` is `None` or the LLM call fails/returns invalid output, fall back gracefully to a deterministic structured `TaskCheckpoint` update without raising.
       - Rebuild `CanonicalContext` once: `[checkpoint_system_or_context_message] + protected_tail`, increment `checkpoint_version`, and return metrics dict (`{"tier1_ran": True, "tier2_ran": True, ...}`).

### D. Wire into `orchestrator/context_engine.py`
1. Update `DefaultContextEngine` (or add a clean integration path) so that:
   - Between compaction boundaries, `select_context()` does **not** mutate or prune earlier messages (preserving append-only prefix stability).
   - `compress()` delegates to `OneBoundaryCompactor` (Tier 1 first, Tier 2 only if still over target).
   - Keep `message_sanitizer.py` strictly for structural repairs; do not merge compaction logic into `message_sanitizer.py`.
   - Keep all existing public method signatures (`select_context`, `on_turn_complete`, `compress`, `get_default_engine`, `set_default_engine`) backwards-compatible.

### E. Add `tests/test_context_engine.py`
Write focused unit tests covering:
1. **Append-only invariant:** Between compaction boundaries, `DefaultContextEngine.select_context()` does not mutate earlier tool results or change prefix hashes.
2. **Eager artifact offloading:** `ArtifactStore.offload_if_large()` offloads oversized output before insertion, returns a preview with `artifact_id`, and `ArtifactStore.get(artifact_id)` returns the exact original string.
3. **Immutable `ExecutionLog`:** Retains all raw events even after Tier 1 + Tier 2 compaction.
4. **Tier 1 sufficient → Tier 2 skipped:** Verify mock `llm` is called `0` times when Tier 1 deterministic pruning brings tokens below `target_floor_ratio`.
5. **Tier 1 insufficient → Tier 2 runs once:** Verify `TaskCheckpoint` preserves `failed_attempts`, `decisions`, `artifact_refs`, and `protect_last_n` raw tail turns verbatim (without splitting tool-call/result pairs), and `checkpoint_version` increments by 1.
6. **Graceful fallback when `llm=None` or LLM errors during Tier 2.**

---

## 3. Verification

Run focused pytest suites after your edits and report exact pass/fail counts:
- `python -m pytest tests/test_context_engine.py -v`
- `python -m pytest tests/test_prompt_caching.py -v`
- `python -m pytest tests/test_orchestrator.py -v`

Write your complete response (summary of changes, exact files/symbols created or modified, compatibility notes for existing callers, test commands and exact output, and any remaining risks) in `e:\mohan\raphael\copilot\results\results2.md`.
