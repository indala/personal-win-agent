# Instructions 18: Memory Persistence, Concurrency & Optimization Fixes (P0 + P1)

Implement the following **P0** and **P1** fixes for Raphael's two memory systems (`memory/` + `orchestrator/memory_agent.py` + `memory/agent_memory.py` + `controller/raphael_controller.py` + `orchestrator/core.py`), keeping **Long-Term Memory** (`memory.db`) and **Agent Evolution Memory** (`agent_evolution.json`) cleanly separated.

---

## P0.1 — Transactional SQLite Replacement & Deletion on Consolidation

**Problem:** In `memory/memory_manager.py`, `_save_memory_sqlite(memory)` only calls `_store.upsert(...)`. When `consolidate_memory()` prunes old `chat_memory`, removes completed `daily_task_memory` items, or deduplicates entries and calls `save_memory(consolidated)`, deleted keys remain in SQLite (`memory.db`) and FTS5 (`memories_fts`) and reappear on the next `load_memory()`.

**Changes:**
1. **`memory/sqlite_store.py`:** Add a transactional method `replace_categories(self, memory: dict[str, dict]) -> None` on `MemoryStore` (under `self._write_lock`):
   - Only operate on categories explicitly present in `memory` (so categories outside consolidation scope, such as `capability_memory` / `planning_memory` if omitted by a partial caller, are preserved untouched).
   - Inside a single SQLite transaction (`conn.execute("BEGIN")` / `conn.commit()`, with `conn.rollback()` on any exception):
     - For each `(category, items)` in `memory.items()`:
       - Normalize `category = _normalise_category(category)`.
       - Build the set of kept normalized keys (`k.strip()[:255]` with non-empty `value`).
       - Delete records in `memories` for `category` whose `key` is NOT in the kept keys (or delete all for `category` when `items` is empty). Because `memories_fts` is trigger-synced, `DELETE FROM memories` keeps FTS5 in sync automatically.
       - Upsert all retained/modified entries for `category` (preserving `updated` if provided, otherwise `now_str`).
2. **`memory/memory_manager.py`:**
   - Update `_save_memory_sqlite(memory)` to call `_store.replace_categories(memory)`.
   - In `save_memory(memory)`: only after the SQLite or JSON save succeeds, invalidate the retrieval context cache by calling `orchestrator.memory_agent._invalidate_context_cache()` (guarded in `try/except ImportError` or lazy import, matching `update_memory()`).

---

## P0.2 — Preserve All 6 Memory Categories & Fix Destructive Value-Only Deduplication

**Problem:**
- `memory_manager.py` defines 6 categories: `user_memory`, `daily_task_memory`, `chat_memory`, `feature_memory`, `capability_memory`, `planning_memory`.
- `orchestrator/memory_agent.py::_normalize_memory_categories()` only processes 4 categories (dropping `capability_memory` and `planning_memory`—which can wipe them in JSON fallback mode).
- `_normalize_memory_categories()` deduplicates via `dedupe_key = value.lower()`, which destroys distinct keys that happen to share the same value (e.g., `feature_memory.default_editor = "VS Code"` and `feature_memory.preferred_ide = "VS Code"`).

**Changes in `orchestrator/memory_agent.py` & `memory/memory_manager.py`:**
1. Update `_normalize_memory_categories(memory)` to iterate over all 6 categories (`user_memory`, `daily_task_memory`, `chat_memory`, `feature_memory`, `capability_memory`, `planning_memory`).
2. Remove `seen_values` / `value.lower()` deduplication in `_normalize_memory_categories()`. Normalize/strip empty values and preserve distinct keys (`category + key` identity).
3. In `consolidate_memory()`:
   - Preserve `capability_memory` and `planning_memory` from `memory` onto `consolidated` before calling `save_memory(consolidated)` (consolidation prompt continues to manage the 4 conversational categories without risking loss of `capability_memory` / `planning_memory`).
4. In `memory/memory_manager.py::_save_memory_json()`:
   - If the incoming `memory` dict omits any existing category present on disk (e.g. `capability_memory` or `planning_memory`), merge/preserve existing categories unless explicitly included in `memory`, and keep `_empty_memory()` keys intact.

---

## P0.3 — Fix `agent_memory.py` Read-Modify-Write Concurrency & Monotonic Interaction Counter

**Problem:**
- `memory/agent_memory.py` uses atomic temp-file replacement in `_save()`, but `_load()` -> mutate -> `_save()` in `record_interaction()`, `process_correction()`, `consolidate()`, etc. is not protected by a lock, allowing concurrent background threads to overwrite each other's updates.
- `maybe_consolidate()` checks `len(interactions) - last_count >= _CONSOLIDATION_THRESHOLD` (`30`), while `interactions` is a ring buffer capped at `_MAX_INTERACTIONS = 50`. Once `last_consolidated_count` reaches `50`, `len(interactions) - last_count` can never reach `30` again, permanently disabling auto-consolidation.

**Changes in `memory/agent_memory.py`:**
1. Add a process-wide reentrant lock (`_io_lock = threading.RLock()`) and wrap all read-modify-write operations (`record_interaction`, `process_correction`, `consolidate`, and any other mutating functions) as well as `_load()` / `_save()` with `_io_lock`.
2. Add a monotonic counter `total_interactions` in each agent namespace (defaulting to `len(ns["interactions"])` on load if missing for backward compatibility):
   - Increment `agent_data["total_interactions"] += 1` in `record_interaction()`.
   - In `maybe_consolidate()`, check `(total_interactions - last_consolidated_count) >= _CONSOLIDATION_THRESHOLD` (falling back safely if `last_consolidated_count > total_interactions` from legacy files by resetting `last_consolidated_count = total_interactions`).
   - In `consolidate()`, set `agent_data["last_consolidated_count"] = agent_data.get("total_interactions", len(agent_data.get("interactions", [])))`.

---

## P1.1 — Skip Trivial Turns in `run_memory_agent()` & Reduce Duplicate Background LLM Calls

**Problem:** `orchestrator/core.py` triggers both `spawn_background_review()` (which skips trivial/short turns under 60 chars via `_should_review()`) and `run_memory_agent()` (which fires unconditionally on every turn, even `"ok"` / `"thanks"`, and forces a `chat_memory` LLM call).

**Changes:**
1. **`orchestrator/memory_agent.py`:** Add a fast pre-filter in `run_memory_agent(user_text, assistant_text)` (e.g., `_should_extract_memory(user_text, assistant_text)`):
   - Skip if combined meaningful text is below a small threshold (e.g., `< 40` chars) unless the user text contains explicit memory/task/preference intent keywords (`remember`, `forget`, `my name`, `i prefer`, `always`, `never`, `remind`, `todo`, `task`, `deadline`, `favorite`, `call me`).
   - Keep `run_memory_agent()`'s signature and existing behavior intact for substantive turns.

---

## P1.2 — Bound `consolidate_memory()` Input Size & Harden Idle Consolidation Retry State

**Problem:**
- `consolidate_memory(history)` serializes the entire `memory` dict (`json.dumps(memory, indent=2)`) and the entire `history` without size bounds, risking token/context overflow as `memory.db` grows.
- `controller/raphael_controller.py` clears `state.memory_needs_consolidation = False` *before* `_run_idle_consolidation()` succeeds, losing the pending signal if consolidation fails.

**Changes:**
1. **`orchestrator/memory_agent.py`:**
   - Bound `history_text` in `consolidate_memory()` to the most recent turns (e.g., last 20 turns, capped at ~6,000 chars) and keep only the 4 consolidated categories (`user_memory`, `daily_task_memory`, `chat_memory`, `feature_memory`) in the LLM payload (never send `capability_memory` / `planning_memory` to the consolidation LLM).
   - If the serialized 4-category `memory` JSON exceeds a safe cap (e.g., `24_000` chars), trim `chat_memory` in the LLM prompt to the most recent 30 entries (while keeping non-sent entries untouched or pruned only by retention policy) so the prompt stays bounded.
   - Return `bool` (`True` on successful consolidation/save or clean no-op when empty, `False` on LLM/JSON/guard failure) from `consolidate_memory(history) -> bool`.
2. **`controller/raphael_controller.py`:**
   - Track idle consolidation retry state cleanly (e.g., `_consolidation_retry_count` / `_next_consolidation_retry_at` with exponential backoff up to a max retry cap such as 3 attempts):
     - Clear `state.memory_needs_consolidation = False` only when `consolidate_memory()` returns `True` (or after max retries are exhausted), and re-arm with backoff on failure instead of silently dropping it.

---

## Regression Tests & Verification

1. Add `tests/test_instructions18_regression.py` covering:
   - SQLite `save_memory()` / `replace_categories()` actually deletes removed keys from `memory.db` and `memories_fts` (`search_memory()` does not return deleted entries), while preserving untouched categories (`capability_memory`, `planning_memory`).
   - SQLite `replace_categories()` rolls back cleanly if an error occurs mid-transaction (original data untouched).
   - `save_memory()` invalidates `_context_cache` after commit.
   - `_normalize_memory_categories()` preserves all 6 categories and preserves distinct keys with identical values.
   - `agent_memory.py` concurrent `record_interaction()` / `process_correction()` threads do not lose updates, and `maybe_consolidate()` still triggers after >50 interactions using `total_interactions`.
   - `run_memory_agent()` skips trivial short turns (`"ok"`, `"thanks"`) without calling `LLMClient.chat()`, while still processing explicit `"remember ..."` turns.
   - `consolidate_memory()` returns `bool` and bounds large `history` / `chat_memory` payloads; failed consolidation preserves data and allows bounded retry.
2. Run the full verification suite:
   - `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
   - `uv run --no-sync python -m compileall -q modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py`
   - `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
   - `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short`

When finished, write a concise summary of all changes, files modified, and exact verification outputs to `e:\mohan\raphael\copilot\results\results18.md`.
