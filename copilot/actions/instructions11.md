# Instructions 11 — Fix `testResult3.md` Issues: Dynamic Budget Message, Reload Debounce, Fast Tool Listing, and Offline TTS Fallback

## Goal

Fix the live-test regressions observed in `user tests/testResult3.md`:

1. Replace the stale hardcoded `"took >30s or >4096 tokens"` budget error message in `orchestrator/core.py` with the actual configured `RequestBudget` limits.
2. Prevent `settings_dialog.py` / `RaphaelController` from firing 4 consecutive MWS reloads in 10 seconds.
3. Add a fast deterministic path (or local intent / cached summary) for `"list all tools"` requests so Raphael does not burn 2 slow LLM rounds + a 32-second `mcp_mws_list_servers(refresh=True)` re-scan.
4. Switch TTS and STT to **Windows API only** (`sapi5` TTS and Windows API STT) and **remove backend fallback chains entirely**.

## Mandatory Inspection Before Editing

Inspect `git status -s` first and preserve all unrelated pre-existing changes.

Read at minimum:

- `user tests/testResult3.md`
- `orchestrator/core.py` (around lines 2335–2350 and 2675–2690 where `budget_err` is formatted, and `RequestBudget`)
- `orchestrator/local_intents.py` and `controller/raphael_controller.py` (how local intents and config/MCP reloads are triggered)
- `ui/settings_dialog.py` (where `reload` / `settings_saved` signals are emitted)
- `modules/tts.py`, `modules/tts_registry.py`, and `modules/tts_backends/`

---

## Tasks

### 1. Format `RequestBudget` Exceeded Message Dynamically (`orchestrator/core.py`)

- At lines ~2340 and ~2682 in `orchestrator/core.py`, replace the hardcoded `"Request budget exceeded (took >30s or >4096 tokens). Stopped execution safely."` string with a dynamic message derived from the active `budget` instance (e.g., `int(budget.time_budget_seconds)`s and `budget.max_tokens` tokens, plus which limit was hit if known).
- Extract a small helper (e.g., `budget.format_exceeded_message()` on `RequestBudget`) so both `process()` and `process_stream()` share one source of truth.

### 2. Debounce Config / MCP Reloads (`controller/raphael_controller.py` & `ui/settings_dialog.py`)

- In `testResult3.md` (22:25:03–22:25:13), `Reloading configuration and connections...` ran 4 times in a row, restarting MWS 4 times.
- Inspect why multiple signals/callers trigger reload back-to-back, and add a thread-safe coalesce/debounce (or re-entrancy guard + short debounce window) in `RaphaelController` so rapid successive reload requests collapse into a single reload.

### 3. Fast Deterministic Tool Listing (`orchestrator/local_intents.py` / `orchestrator/tool_orchestrator.py`)

- When the user asks `"list all tools"` / `"what tools do you have"` (without also asking to run a specific external action), avoid triggering `mcp_mws_list_servers(refresh=True)` (which took 32.42s in `testResult3.md`).
- If the query is a pure tool-inventory question (note: in `testResult3.md` the user wrote `"can you list all tools you have , also my name was mohan"`, so be careful not to swallow multi-part user facts if handled by `local_intents` — or provide a fast `list_available_tools` local tool / prompt guidance that reads the already-loaded `get_tool_registrations()` cache with `refresh=False`).
- Document the chosen approach clearly in `results11.md`.

### 4. Windows API-Only TTS & STT (Remove Fallbacks Entirely)

- **TTS (`config.py`, `modules/tts.py`, `modules/tts_registry.py`, `modules/tts_backends/sapi5_backend.py`)**:
  - `sapi5_backend.py` already exists (`@TTSRegistry.register("sapi5")`).
  - Set `TTS_BACKEND = "sapi5"` and `TTS_ORDER = ["sapi5"]` in `config.py` (and remove `edge-tts` / multi-backend fallback logic from `modules/tts.py` so only the configured Windows SAPI5 backend runs, failing cleanly with a clear error if unavailable).
- **STT (`config.py`, `modules/stt.py`, `modules/stt_backends/`, `modules/voice_pipeline.py`)**:
  - `modules/stt_backends/` currently only has `moonshine` and `cloud` (no Windows API STT backend).
  - Add a Windows-native STT backend (e.g. `modules/stt_backends/windows_sapi.py` using Windows SAPI `SAPI.SpInProcRecoContext` / `SpSharedRecoContext` via `pywin32`, or `System.Speech.Recognition` / WinRT if available) that supports `transcribe(audio_f32)` so it plugs cleanly into the existing VAD-gated pipeline without breaking raw audio capture.
  - Set `STT_BACKEND` and `STT_PREFERRED_BACKENDS` to use only this Windows API backend, and remove multi-backend fallback loops in `modules/stt.py` / `modules/stt_backends/registry.py` / `modules/voice_pipeline.py`.
  - Keep `tests/test_voice_pipeline.py` and `tests/test_stt.py` / new tests passing with mocked Windows COM/Speech objects so CI/headless runs require no microphone.

### 5. Add Focused Regression Tests

Add tests in `tests/test_instructions11_regression.py` covering:
1. `RequestBudget.format_exceeded_message()` reflects configured `REQUEST_TIME_BUDGET_SECONDS` / `REQUEST_MAX_TOKENS` (never hardcoded `30s` / `4096`).
2. Rapid successive `reload` calls on the controller coalesce/debounce without spawning 4 sequential MWS restarts.
3. `modules/tts.py` and `modules/stt.py` use Windows API backends (`sapi5` TTS and Windows API STT) with no fallback to cloud/`edge-tts`/`moonshine`.
4. Tool-listing helper/intent returns registered tools without triggering `mcp_mws_list_servers(refresh=True)`.

---

## Verification

Run:
1. `ruff check --select E9,F63,F7,F82,B023 .`
2. `python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py`
3. `python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
4. Focused pytest for `tests/test_instructions11_regression.py` and related suites, followed by `python -m pytest tests/ -q --tb=short`
5. `git status -s` (do not commit or push)

## Output Requirement

Write the complete summary of implementation, rationale, files/symbols changed, exact commands and pass/fail counts, and final `git status -s` to:

`z:\projects\raphael\copilot\results\results11.md`
