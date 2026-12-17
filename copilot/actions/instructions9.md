# Instructions 9 — Correctness Fixes, Policy Confirmation Hardening, Memory Consolidation Safety, and CI Lint Gate

## Goal

Resolve the high-priority correctness, safety, and reliability gaps identified in the end-to-end codebase audit without introducing unnecessary new abstractions or agents. Specifically:

1. Fix latent runtime `NameError`s (`F821`), parallel-execution label races (`B023`), and docstring mismatches.
2. Harden `orchestrator/policy.py` so high-impact tools cannot bypass `confirmation_provider` via LLM-supplied `confirm=True` arguments, and remove the hardcoded signing password in `build_app.py`.
3. Make the existing `consolidate_memory()` pipeline in `orchestrator/memory_agent.py` safe against silent data loss (without adding a separate optimization agent).
4. Wire high-signal Ruff checks into `.github/workflows/ci.yml` (which already installs `ruff` but does not run it).

## Mandatory Inspection Before Editing

Inspect current working-tree changes first (`git status -s`). Preserve all existing unrelated changes; do not reset, revert, or rewrite unrelated work.

Read at minimum:

- `memory/memory_manager.py` (around `_load_memory_json` and legacy schema handling)
- `orchestrator/task_manager.py` (around imports and `_save_checkpoint`)
- `skills/task_executor.py` (around `run_step` and `ThreadPoolExecutor`)
- `skills/__init__.py` and `tools_meta/manager.py` (around `# type: ignore[name-defined]`)
- `orchestrator/tools/native/system.py` (around `run_command`)
- `orchestrator/policy.py`, `orchestrator/tools/native/power.py`, `orchestrator/tools/native/files.py`, and `tests/test_tool_audit.py` / policy tests
- `orchestrator/memory_agent.py` (around `run_memory_agent` and `consolidate_memory`)
- `build_app.py` and `.github/workflows/ci.yml`

---

## Tasks

### 1. Fix Latent Runtime Bugs (`F821`, `B023`) and Docstring Drift

- **`memory/memory_manager.py`**: Implement or restore `_migrate_legacy_memory_unlocked(data)` (mapping legacy keys `{"identity", "preferences", "projects", "relationships", "wishes", "notes"}` into the current 4-category structure: `user_memory`, `daily_task_memory`, `chat_memory`, `feature_memory`) so legacy JSON files migrate cleanly instead of raising `NameError` and resetting memory to `_empty_memory()`.
- **`orchestrator/task_manager.py`**: Define `logger = logging.getLogger(__name__)` at module level so `_save_checkpoint()` error handling does not raise `NameError`.
- **`skills/task_executor.py`**: Fix the `B023` race where `run_step()` reads the outer `step_index` inside worker threads while the main thread increments `step_index += 1` in `as_completed(futures)`. Assign sequential step numbers deterministically when collecting futures (or pass the step's stable index) so parallel steps never share or race on `Step {n}` labels.
- **`skills/__init__.py` and `tools_meta/manager.py`**: Add proper imports (`from typing import Any`, `TYPE_CHECKING` / `from __future__ import annotations` for `Skill`) and remove the `# type: ignore[name-defined]` workarounds.
- **`orchestrator/tools/native/system.py`**: Align `run_command`'s docstring with its actual Windows implementation (`cmd.exe /d /c`), or if PowerShell is intended, update carefully with tests. Updating the docstring to match `cmd.exe /d /c` is preferred if existing callers/tests expect `cmd.exe` semantics.

### 2. Harden High-Impact Tool Confirmation & Build Signing

- **`orchestrator/policy.py`**:
  - Inspect all tests that assert on `confirm=True` for `power_shutdown`, `power_reboot`, `recycle_bin_empty`, `evaluate_tool_call`, and `evaluate_wrapped_tool_call`.
  - Ensure `RISK_HIGH_IMPACT` tools always return `requires_confirmation=True` when evaluated by `evaluate_tool_call` / `evaluate_wrapped_tool_call` rather than letting an LLM-supplied `args.get("confirm") is True` skip `confirmation_provider` (and headless auto-deny).
  - Keep tool-level `confirm: bool` parameter checks in `power.py` / `files.py` as defense-in-depth if existing schemas/tests rely on them, or document any schema/test updates clearly.
- **`build_app.py`**:
  - Remove the hardcoded `"RaphaelCert123"` password in `sign_binary()`. Read it from `os.environ.get("RAPHAEL_CODESIGN_PASSWORD")` and skip signing with a clear warning if the environment variable is not set.

### 3. Make `consolidate_memory()` Safe and Deterministic-First (No New Agent)

- In `orchestrator/memory_agent.py::consolidate_memory()`:
  - **Deterministic pre-pass**: Before calling the LLM, prune/archive stale `chat_memory` date entries beyond a configurable retention window (e.g., `MEMORY_CHAT_RETENTION_DAYS` in `config.py`, defaulting to 30 days) and normalize/deduplicate trivial empty values locally.
  - **Data-loss guard**: Before calling `save_memory(consolidated)`, verify that non-empty categories are not unexpectedly wiped (e.g., reject/abort saving if total non-empty entries across `user_memory` + `feature_memory` drop by more than a safe threshold such as 50% without a clear reason, and preserve existing categories if omitted or empty when they previously had data).
  - Keep all existing `run_memory_agent()` and `RaphaelController` triggers intact; do not create a separate optimization agent.

### 4. Enforce High-Signal Ruff Checks in CI

- In `.github/workflows/ci.yml`:
  - `ruff` is already installed in the `test` job. Add a step running `ruff check --select E9,F63,F7,F82,B023 .` so undefined names, syntax-level errors, and loop-variable closure bugs fail CI immediately.
  - Do not fail CI on cosmetic rules (`W293`, `I001`, etc.) unless you also clean them up cleanly without touching unrelated files.

### 5. Add Focused Regression Tests

Add or update tests in `tests/` covering:
1. Legacy memory JSON migration in `memory/memory_manager.py` (verifying old keys migrate into the new 4-category schema without data loss).
2. `TaskManager._save_checkpoint()` failure path (verifying `logger.warning` is called without raising `NameError`).
3. `skills/task_executor.py` parallel layer execution produces unique, deterministic `Step` numbers.
4. `orchestrator/policy.py` high-impact tools (`power_shutdown`, `process_kill`, `delete_memory_entry`, wrapped `mws` tools) still require `confirmation_provider` even if `confirm=True` is passed in `args`.
5. `orchestrator/memory_agent.py::consolidate_memory()` retention pre-pass and data-loss guard (aborts overwrite if LLM output drops most entries).
6. `build_app.py` skips signing cleanly when `RAPHAEL_CODESIGN_PASSWORD` is unset.

---

## Verification

Run:
1. `ruff check --select E9,F63,F7,F82,B023 .`
2. `python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py build_app.py`
3. `python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
4. Focused pytest runs for all new/updated tests, followed by the full suite:
   `python -m pytest tests/ -q --tb=short`
5. `git status -s` to confirm unrelated pre-existing workspace changes remain untouched. Do not commit or push.

## Output Requirement

Write the complete summary of implementation, rationale, files/symbols changed, exact commands and pass/fail counts, and final `git status -s` to:

`z:\projects\raphael\copilot\results\results9.md`
