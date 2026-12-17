# Instructions 12 — Results

## Outcome

Raphael now defaults to Windows SAPI5 for speech input and output, while Settings also offers explicitly configured OpenAI-compatible endpoints that declare `stt_model` or `tts_model`. The user selects one backend for each direction; a failed SAPI or endpoint request returns an error and does not switch providers. Legacy unsupported backend settings are normalized to SAPI5 with a warning.

SAPI STT consumes the VAD gate's 16 kHz mono `float32` samples, converts them to 16-bit PCM, and supplies them to an in-process SAPI recognizer through an in-memory stream. Native recognition runs in a dedicated restartable child process: a native crash or timeout is reported as an STT error instead of terminating the HUD. COM is initialized explicitly as STA in the worker, and the SAPI proxies are released on that same thread before `CoUninitialize`. SAPI TTS similarly initializes COM explicitly, checks that a voice exists and that a requested voice is installed, and releases voice/speaker proxies on the calling thread before uninitializing COM.

The native-helper review found no retained `ctypes` callbacks in `modules/win32_native.py`; its `byref` structures are local to synchronous native calls. UI Automation, Explorer automation, and shortcut COM proxies are now explicitly released before their COM apartment is uninitialized. TTS SAPI remains in Raphael's TTS worker thread rather than a separate process; its COM access is thread-confined, but process isolation for TTS is not provided.

## Main changes

- **Endpoint selection:** Added endpoint-backed STT and TTS adapters. Settings lists configured endpoints only when the corresponding model and base URL exist; endpoint identifiers are explicit (`endpoint:<name>`). STT uses `/audio/transcriptions`; TTS uses `/audio/speech` and WAV playback. No automatic endpoint discovery or provider fallback is used during execution.
- **SAPI STT:** Added `modules/stt_backends/windows_sapi.py` and refactored `modules/stt_backends/isolated.py` into a request/response SAPI worker. Updated `modules/stt.py`, `modules/stt_backends/base.py`, `modules/stt_backends/registry.py`, and `modules/voice_pipeline.py` to pass float32 utterances to the selected backend once.
- **TTS and UI:** `modules/tts.py` dispatches directly to the configured backend. `modules/tts_registry.py` registers SAPI5 plus explicit endpoint construction. The Voice Settings tab exposes installed SAPI voices, SAPI rate, endpoint voice ID, and configured endpoint models.
- **Removed retired implementations:** Deleted Edge TTS, Moonshine STT, and the former cloud STT fallback backend. Removed the Edge dependency startup check and stale Edge/Moonshine voice controls and configuration.
- **Packages and docs:** Removed `edge-tts`, `miniaudio`, `pygetwindow`, `schedule`, and `local-stt`/`useful-moonshine-onnx` from both manifests and regenerated `uv.lock`. Kept `yt-dlp` and `onnxruntime`. Updated `docs/architecture.md`.
- **Regression coverage:** Replaced the Edge-to-SAPI fallback test and added tests for sole SAPI registration, no TTS fallback, mocked COM initialization/recognition, selected endpoint dispatch, and obsolete dependency removal.

## Verification

| Command/check | Result |
|---|---|
| `uv lock` | Passed; resolved 154 packages and removed the obsolete dependency graph. |
| `uv sync --extra dev --no-install-project` | Passed; synchronized the environment and uninstalled 13 packages. |
| `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .` | Passed. |
| `uv run --no-sync python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py` | Passed. |
| `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"` | Passed; no audit warnings. |
| Obsolete-package assertion across `pyproject.toml`, `requirements.txt`, and `uv.lock` | Passed; all five packages/extra are absent. |
| `git diff --check` | Passed; only Git's existing working-tree line-ending notices remained. |
| `$env:PYTHONUTF8='1'; uv run --no-sync python -m pytest tests/ -q --tb=short` | Passed: **561 passed, 30 subtests passed**. |

The first full pytest run without `PYTHONUTF8=1` hit an unrelated Windows console encoding issue in `tests/test_dev_tools.py::test_git_diff` (`cp1252` could not decode Git output); the test passed when rerun with UTF-8 mode, and the complete suite then passed.

The SAPI/COM recognition behavior was verified with mocked COM objects. No live microphone, installed speech-language pack, or physical audio-device test was run.

## Final `git status -s`

```text
 M .github/workflows/ci.yml
 M .gitignore
 M _user_settings/settings_manager.py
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
 M modules/shortcuts.py
 M modules/stt.py
 M modules/stt_backends/__init__.py
 M modules/stt_backends/base.py
 D modules/stt_backends/cloud.py
 M modules/stt_backends/isolated.py
 D modules/stt_backends/moonshine.py
 M modules/stt_backends/registry.py
 M modules/tts.py
 M modules/tts_backends/__init__.py
 D modules/tts_backends/edgetts_backend.py
 M modules/tts_backends/sapi5_backend.py
 M modules/tts_engines.py
 M modules/tts_registry.py
 M modules/voice_pipeline.py
 M modules/win32_native.py
 M orchestrator/core.py
 M orchestrator/dep_check.py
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
 M raphael/cli.py
 M raphael_mcp_server.py
 M requirements.txt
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
?? copilot/actions/instructions12.md
?? copilot/actions/instructions9.md
?? copilot/results/results10.md
?? copilot/results/results11.md
?? copilot/results/results12.md
?? copilot/results/results9.md
?? modules/stt_backends/endpoint.py
?? modules/stt_backends/windows_sapi.py
?? modules/tts_backends/endpoint.py
?? orchestrator/llm_client.py
?? orchestrator/tool_executor.py
?? tests/test_instructions10_regression.py
?? tests/test_instructions11_regression.py
?? tests/test_instructions12_regression.py
?? tests/test_instructions9_regression.py
?? "user tests/testResult3.md"
?? uv.lock
```
