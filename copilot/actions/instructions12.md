# Instructions 12 — Windows API-Only TTS & STT (Remove Fallbacks) and Prune Unused Packages

## Goal

1. Switch Raphael's voice output (TTS) and voice input (STT) to **Windows API only** (`sapi5` TTS and a Windows SAPI/Speech STT backend), **removing all cloud and local-model fallback chains** (`edge-tts`, `moonshine`, `cloud` STT).
2. Remove unused and newly obsolete packages (`edge-tts`, `miniaudio`, `pygetwindow`, `schedule`, and `local-stt` / `useful-moonshine-onnx`) from `pyproject.toml`, `requirements.txt`, and `uv.lock`.

## Mandatory Inspection Before Editing

Inspect `git status -s` first and preserve all unrelated pre-existing changes.

Read at minimum:

- `config.py` (TTS and STT configuration sections)
- `modules/tts.py`, `modules/tts_registry.py`, `modules/tts_backends/__init__.py`, `modules/tts_backends/sapi5_backend.py`, `modules/tts_backends/edgetts_backend.py`
- `modules/stt.py`, `modules/stt_backends/__init__.py`, `modules/stt_backends/base.py`, `modules/stt_backends/registry.py`, `modules/stt_backends/moonshine.py`, `modules/stt_backends/cloud.py`, `modules/stt_backends/isolated.py`
- `modules/voice_pipeline.py`
- `orchestrator/dep_check.py` and `ui/settings_dialog.py` (voice/TTS/STT tabs)
- `pyproject.toml` and `requirements.txt`
- `tests/test_voice_pipeline.py`, `tests/test_instructions11_regression.py`, and any TTS/STT tests

---

## Tasks

### 1. Windows API-Only TTS (`sapi5`) — Remove `edge-tts` and Fallbacks

- Remove `modules/tts_backends/edgetts_backend.py` and its import from `modules/tts_backends/__init__.py`.
- Keep `modules/tts_backends/sapi5_backend.py` (`@TTSRegistry.register("sapi5")`) as the sole TTS backend.
- Update `config.py`: set `TTS_BACKEND = "sapi5"` and `TTS_ORDER = ["sapi5"]` (remove EdgeTTS-specific defaults or update any settings UI references cleanly).
- Update `modules/tts.py` / `modules/tts_registry.py` so synthesis invokes the configured Windows SAPI5 backend directly **with no fallback loop** to other backends.
- Update `ui/settings_dialog.py` (remove EdgeTTS voice list/controls or populate from `SAPI5Backend.voices()`) and `orchestrator/dep_check.py` (remove `edge-tts` check).

### 2. Windows API-Only STT — Add Windows SAPI STT Backend and Remove Fallbacks

- Create `modules/stt_backends/windows_sapi.py` (registered via `@STTRegistry.register("sapi5")`) using Windows SAPI (`win32com.client` via `pywin32` with proper `pythoncom.CoInitialize()` / `CoUninitialize()` pairing) implementing `transcribe(audio_f32)` (feeding PCM audio into an in-proc SAPI stream/recognizer so `modules/voice_pipeline.py`'s Silero VAD gate and raw `float32` audio capture continue to work).
- Remove `modules/stt_backends/moonshine.py` and `modules/stt_backends/cloud.py` (and remove their imports from `modules/stt_backends/__init__.py`).
- Update `config.py`: set `STT_BACKEND = "sapi5"` and `STT_PREFERRED_BACKENDS = ["sapi5"]` (remove `STT_MOONSHINE_MODEL`).
- Simplify `modules/stt.py`, `modules/stt_backends/registry.py`, and `modules/voice_pipeline.py` so only the Windows SAPI backend is used **with no multi-backend fallback loop**.
- Keep `tests/test_voice_pipeline.py` passing with mocked SAPI/COM so CI and headless environments require no microphone.

### 3. Prune Unused & Obsolete Packages

- Remove the following packages from both `pyproject.toml` and `requirements.txt`:
  - `edge-tts` (removed in Task 1)
  - `miniaudio` (only used by `edgetts_backend.py`)
  - `pygetwindow` (zero references in the codebase; replaced by `modules/win32_native.py`)
  - `schedule` (only referenced by standalone `market_profile_analyzer.py`; Raphael uses `cron/` + `croniter`)
  - `[project.optional-dependencies].local-stt` (`useful-moonshine-onnx`, removed in Task 2)
- **Keep** `yt-dlp` (used by `audio/music_library.py` and `audio/music_player.py`) and `onnxruntime` (used by Silero VAD in `modules/voice_pipeline.py`).
- If `uv` is installed, run `uv lock` and `uv sync --extra dev --no-install-project` so `uv.lock` and `.venv` stay synchronized.

### 4. Update & Add Regression Tests

- Update `tests/test_instructions11_regression.py` (replace the EdgeTTS-403-to-SAPI5 fallback test with a test proving `sapi5` is the sole TTS backend and errors are not masked by a fallback).
- Add tests in `tests/test_instructions12_regression.py` covering:
  1. `TTSRegistry` only registers `sapi5` (no `edgetts`) and `modules/tts.py` performs no fallback on failure.
  2. `STTRegistry` only registers `sapi5` (no `moonshine` or `cloud`) and `windows_sapi.py` properly pairs `CoInitialize` / `CoUninitialize` and handles mocked SAPI transcription.
  3. `pyproject.toml` and `requirements.txt` do not declare `edge-tts`, `miniaudio`, `pygetwindow`, `schedule`, or `useful-moonshine-onnx`.

---

## Verification

Run:
1. `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .` (or `ruff check --select E9,F63,F7,F82,B023 .`)
2. `uv run --no-sync python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py`
3. `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
4. `uv run --no-sync python -m pytest tests/ -q --tb=short`
5. `git status -s` (do not commit or push)

## Output Requirement

Write the complete summary of implementation, rationale, files/symbols changed, exact commands and pass/fail counts, and final `git status -s` to:

`z:\projects\raphael\copilot\results\results12.md`
