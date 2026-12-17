# Instructions 10 — Rust Hot-Path Slice Optimization, `core.py` Modularization, MCP Executor Unification, and Stale Reference Cleanup

## Goal

Address the medium-priority architecture, performance, and maintainability items from the codebase audit while keeping 100% backward compatibility across existing imports, tests, and packaging:

1. Remove per-call `Vec<f32>` allocations on the Rust hot path in `crates/raphael_core/src/lib.rs`.
2. Modularize `orchestrator/core.py` (3,091 lines) without breaking any existing imports or monkeypatches.
3. Deduplicate tool policy/confirmation/usage execution between `raphael_mcp_server.py` and `ToolExecutor`.
4. Clean up stale C#/.NET bridge comments and verify/archive unused root-level scratch artifacts.

## Mandatory Inspection Before Editing

Inspect `git status -s` first and preserve all unrelated pre-existing changes.

Read at minimum:

- `crates/raphael_core/src/lib.rs` and `tests/test_native_core.py`
- `orchestrator/core.py` (structure of `RequestBudget`, `_is_llm_error`, `LLMClient`, `ToolExecutor`, `RaphaelOrchestrator`)
- `raphael_mcp_server.py` (especially `_execute_registered_tool` and `_format_result`)
- `main.py` (line 7) and `orchestrator/tools/native/audio.py` (line 14)
- `raphael.spec`, `raphael.iss`, `pyproject.toml`, and `tests/` for any references to root-level scratch files (`currency-game-FIXED.html`, `demo_speech.wav`, `fx.mp3`, `last_recording.wav`, `test_stt.py`, `market_profile_analyzer.py`, `stock_monitor.py`)

---

## Tasks

### 1. Optimize Rust Hot-Path Signatures in `crates/raphael_core/src/lib.rs`

- Change `audio_rms(samples: Vec<f32>)`, `fast_vad_energy(samples: Vec<f32>, threshold: f32)`, and `cosine_similarity(vec_a: Vec<f32>, vec_b: Vec<f32>)` to accept borrowed slices (`&[f32]`) instead of owned `Vec<f32>` (matching `perceptual_diff(buf_a: &[u8], buf_b: &[u8])`).
- Also update `batch_cosine_similarity(query: &[f32], candidates: Vec<Vec<f32>>)` so `query` is borrowed rather than copied.
- Reuse the RMS calculation helper in both `audio_rms` and `fast_vad_energy` instead of duplicating the loop.
- If `cargo` / `maturin` is available in the environment, run `cargo check` / `cargo test` and rebuild/verify against `tests/test_native_core.py`. If Rust is not installed locally, note that clearly in `results10.md` and rely on CI's `build-validation` job.

### 2. Modularize `orchestrator/core.py` with Full Re-Export Compatibility

- `orchestrator/core.py` is currently ~3,091 lines combining `RequestBudget`, `LLMClient`, `ToolExecutor`, and `RaphaelOrchestrator`.
- Extract:
  - `RequestBudget`, `_LLMResponse`, `_parse_tool_args`, `_is_llm_error`, and `LLMClient` into `orchestrator/llm_client.py`.
  - `ToolExecutor` into `orchestrator/tool_executor.py`.
- Keep `RaphaelOrchestrator` in `orchestrator/core.py` (or `orchestrator/orchestrator.py` re-exported in `core.py`) and **explicitly re-export** all extracted symbols in `orchestrator/core.py` (`from orchestrator.llm_client import ...`, `from orchestrator.tool_executor import ToolExecutor`) so every existing caller, test, and `monkeypatch.setattr("orchestrator.core....", ...)` continues to work without modification.
- Verify `from orchestrator.core import _is_llm_error` continues to work per `CLAUDE.md`.
- Note: if any tests monkeypatch module-level globals on `orchestrator.core` (e.g., `config` or `endpoint_registry`), inspect those tests first and ensure extracted modules resolve them cleanly without breaking monkeypatching.

### 3. Unify Tool Execution / Policy Enforcement in `raphael_mcp_server.py`

- In `raphael_mcp_server.py`, `_execute_registered_tool` currently reimplements `evaluate_tool_call`, `confirmation_provider` invocation, `record_tool_usage`, and error classification.
- Refactor `RaphaelToolsMCP` to delegate registered tool execution/policy/confirmation/usage tracking to a shared `ToolExecutor` (or a shared execution helper in `orchestrator/tool_executor.py`) while preserving `RaphaelToolsMCP`'s `read_only` mode check, `caller_surface="raphael_mcp_server"`, async `asyncio.to_thread` execution, and MCP `CallToolResult` formatting.
- Verify `tests/test_raphael_mcp_gateway.py`, `tests/test_mcp_structured_results.py`, and `tests/test_mws_policy_dispatch.py` pass without regression.

### 4. Clean Up Stale Comments & Audit Root-Level Scratch Files

- Update the stale C#/.NET bridge comments in `main.py` (line 7) and `orchestrator/tools/native/audio.py` (line 14) to accurately reflect the pure-Python Win32 layer (`modules/win32_native.py`).
- Search the entire repository for references to root-level scratch/demo files (`currency-game-FIXED.html`, `demo_speech.wav`, `fx.mp3`, `last_recording.wav`).
  - Only remove or move files that have **zero** references in code, tests, docs, `raphael.spec`, or `raphael.iss`. If any file is referenced (for example by `test_stt.py` or a UI sound effect), leave it in place and document why in `results10.md`.

### 5. Add Focused Tests & Verify

- Add or update tests in `tests/` covering:
  1. Backward-compatible imports from `orchestrator.core` (`RequestBudget`, `LLMClient`, `ToolExecutor`, `RaphaelOrchestrator`, `_is_llm_error`, `_parse_tool_args`).
  2. `RaphaelToolsMCP` preserving `read_only` denial, `confirmation_provider` enforcement, and structured `CallToolResult` output after delegating to the shared executor/helper.
  3. `tests/test_native_core.py` passing with the updated Rust slice signatures (if rebuilt) and Python fallback.

---

## Verification

Run:
1. `ruff check --select E9,F63,F7,F82,B023 .`
2. `python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py build_app.py`
3. `python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
4. `cargo check --manifest-path crates/raphael_core/Cargo.toml` (if `cargo` is installed; otherwise report unavailable)
5. `python -m pytest tests/ -q --tb=short`
6. `git status -s` (do not commit or push)

## Output Requirement

Write the complete summary of implementation, rationale, files/symbols changed, exact commands and pass/fail counts, and final `git status -s` to:

`z:\projects\raphael\copilot\results\results10.md`
