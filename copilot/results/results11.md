# Results 11 — Live-Test Regressions

## Summary

Addressed the four regressions from `user tests/testResult3.md`: dynamic request-budget messaging, burst reload debounce, cached tool inventory answers, and offline Windows SAPI5 TTS fallback.

## Changes and rationale

- `orchestrator/core.py`
  - Added `RequestBudget.format_exceeded_message(current_tokens=0)`.
  - Both `process()` and `process_stream()` now report configured token/time limits and identify the exceeded limit(s), instead of claiming the limits are always 30 seconds and 4096 tokens.
- `controller/raphael_controller.py`
  - Added a lock-protected 10-second reload debounce gate.
  - Consecutive reload requests now trigger at most one configuration/MCP reload during the debounce window.
- `orchestrator/tools/__init__.py`
  - Added `get_cached_tool_schemas()`, which returns registered local schemas and already-loaded MCP schemas without calling MCP discovery or refresh.
- `orchestrator/local_intents.py`
  - Added an exact-query `tool_inventory` fast path using the cached schemas.
  - Compound messages such as “can you list all tools you have, also my name was Mohan” do not match the fast path, so additional facts are not swallowed.
- `orchestrator/prompt_builder.py`
  - Instructs the LLM to answer inventory questions from schemas already supplied and not call `mcp_mws_list_servers` or refresh the catalog just to list tools; other parts of compound requests must still be handled.
- `modules/tts_backends/__init__.py`
  - Imports `sapi5_backend`, registering the existing offline SAPI5 backend so it can be selected as a fallback.
- `modules/tts_backends/sapi5_backend.py`
  - Corrected COM initialization cleanup so `CoUninitialize()` is called after successful `CoInitialize()`, including when the return value is `None`.
- `config.py` and `ui/settings_dialog.py`
  - Kept Edge TTS first and added SAPI5 as the offline Windows fallback in the default order and settings list.
- `tests/test_instructions11_regression.py`
  - Added regressions for configured budget messages, burst reload coalescing, a mocked Edge 403 followed by SAPI5 synthesis, and tool inventory from cached schemas without MCP discovery.
- `tests/test_local_intents.py` was not changed; the new tests verify the compound-fact guard.

## Verification

Commands and results:

1. `ruff check --select E9,F63,F7,F82,B023 .`
   - Passed: all checks passed.
2. `python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py`
   - Passed.
3. `python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
   - Passed.
4. `python -m pytest tests/test_instructions11_regression.py tests/test_local_intents.py tests/test_request_budget.py -q --tb=short`
   - Passed: 10 tests and 30 subtests.
5. `python -m pytest tests/test_hot_path_latency.py::test_get_system_prompt_times_out_without_waiting_on_hung_futures -q --tb=short`
   - Passed: 1 test. It was timing-sensitive under combined test load but passed in isolation and in the full suite.
6. `python -m pytest tests/ -q --tb=short`
   - Passed: 555 tests and 30 subtests.

## Final `git status -s`

```text
 M .github/workflows/ci.yml
 M .gitignore
 M build_app.py
 M config.py
 M controller/raphael_controller.py
 M crates/raphael_core/src/lib.rs
 D currency-game-FIXED.html
 D demo_speech.wav
 M docs/architecture.md
 D fx.mp3
 D last_recording.wav
 M main.py
 M memory/memory_manager.py
 M modules/tts_backends/__init__.py
 M modules/tts_backends/sapi5_backend.py
 M orchestrator/core.py
 M orchestrator/local_intents.py
 M orchestrator/mcp/connectors.py
 M orchestrator/memory_agent.py
 M orchestrator/policy.py
 M orchestrator/prompt_builder.py
 M orchestrator/task_manager.py
 M orchestrator/tools/__init__.py
 M orchestrator/tools/native/audio.py
 M orchestrator/tools/native/system.py
 M pyproject.toml
 M raphael_mcp_server.py
 M skills/__init__.py
 M skills/task_executor.py
 M tests/test_mws_only_mcp.py
 M tests/test_orchestrator.py
 M tests/test_raphael_mcp_gateway.py
 M tests/test_system_metrics_idle.py
 M tools_meta/manager.py
 M tools_meta/registry.json
 M tools_meta/remote_cache/index.json
 M ui/main_window.py
 M ui/settings_dialog.py
?? copilot/actions/instructions10.md
?? copilot/actions/instructions11.md
?? copilot/actions/instructions9.md
?? copilot/results/results10.md
?? copilot/results/results11.md
?? copilot/results/results9.md
?? orchestrator/llm_client.py
?? orchestrator/tool_executor.py
?? tests/test_instructions10_regression.py
?? tests/test_instructions11_regression.py
?? tests/test_instructions9_regression.py
?? "user tests/testResult3.md"
?? uv.lock
```
