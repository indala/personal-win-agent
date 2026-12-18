# Instructions 13 — Speaker Recognition Phase 1 Standalone Evaluation & Calibration + UI/Repo Sync

## Goal

Keep Raphael's production voice pipeline (`modules/voice_pipeline.py`, `modules/stt_backends/`, `memory/memory_manager.py`, `orchestrator/policy.py`) untouched while:

1. Putting the standalone **Phase 1 Speaker Identification & Calibration** tool into `tests/` / `scripts/` (or `tools/`—separate from runtime `modules/` and `orchestrator/`) with full unit-test coverage for leak-free 3-way evaluation, 3 matching strategies, and Wilson 95% confidence intervals.
2. Preserving recent UI & repository-rename updates (`ui/settings_dialog.py` Priority/Voice sync, `orchestrator/updater.py` & `raphael.iss` `indala/personal-win-agent`, `modules/tts_backends/sapi5_backend.py` `SpMemoryStream` + `sounddevice` playback, and `modules/stt_backends/endpoint.py` silence guard).
3. Fixing the pre-existing `test_windows_sapi_stt_pairs_com_and_transcribes_mocked_audio` mock mismatch in `tests/test_instructions12_regression.py` (`FakeWin32Com.Dispatch` receiving a `FakeResult` object from `windows_sapi.py:33`).

## Mandatory Inspection Before Editing

Inspect `git status -s` first and preserve all existing working-tree changes (`ui/settings_dialog.py`, `modules/tts_backends/sapi5_backend.py`, `modules/stt_backends/endpoint.py`, `orchestrator/updater.py`, `raphael.iss`, `test_stt.py`).

Read at minimum:

- `C:\Users\Mohan Kumar Indala\.gemini\antigravity\brain\183a3f54-fe1a-4ed9-a974-2bd8de07dc50\speaker_recognition_design.md`
- `C:\Users\Mohan Kumar Indala\.gemini\antigravity\brain\183a3f54-fe1a-4ed9-a974-2bd8de07dc50\scratch\speaker_phase1_eval.py`
- `modules/stt_backends/windows_sapi.py` (line 33 `win32com.client.Dispatch(result)`)
- `tests/test_instructions12_regression.py` (around `FakeWin32Com.Dispatch`)
- `ui/settings_dialog.py` (`PriorityTab`, `VoiceTab`, `_on_tab_changed`)

---

## Tasks

### 1. Fix `tests/test_instructions12_regression.py` Mock Mismatch

- In `modules/stt_backends/windows_sapi.py:33`, `OnRecognition` wraps the raw `PyIDispatch` event argument with `win32com.client.Dispatch(result)` (required for real Windows COM `DispatchWithEvents`).
- In `tests/test_instructions12_regression.py`, `FakeWin32Com.Dispatch` currently only accepts string ProgIDs and raises `AssertionError` when passed `FakeResult`.
- Update `FakeWin32Com.Dispatch` in `tests/test_instructions12_regression.py` to return the object itself when passed a non-string `FakeResult` (matching real `win32com.client.Dispatch(dispatch_obj)` behavior).

### 2. Add Tests for `PriorityTab` TTS/STT Priority & Dynamic `VoiceTab` Sync

- Add focused offscreen PyQt6 tests in `tests/test_instructions13_regression.py` verifying:
  1. `PriorityTab` exposes `TTS_ORDER` and `STT_PREFERRED_BACKENDS` alongside `TEXT_PRIORITY` and `VISION_PRIORITY`.
  2. `VoiceTab.refresh(...)` dynamically updates `Speech Engine` and `Speech Recognizer` items in priority order (marking `(Priority #1)`) when endpoints or priorities change.
  3. `VoiceTab.collect()` does not overwrite `PriorityTab`'s `TTS_ORDER` / `STT_PREFERRED_BACKENDS`.
  4. `orchestrator/updater.py` targets `indala/personal-win-agent`.
  5. `modules/stt_backends/endpoint.py` returns empty text without making an HTTP request on silent audio (`rms < 0.0005`, `peak < 0.002`).

### 3. Preserve Standalone Speaker Phase 1 Calibration Architecture (No Production Integration)

- Do **not** integrate speaker recognition into `modules/voice_pipeline.py`, `memory/memory_manager.py`, `ContextResolver`, or `orchestrator/policy.py` yet.
- If adding a standalone evaluation script under `scripts/speaker_phase1_eval.py` (copied/adapted from the verified scratch script) + unit tests in `tests/test_speaker_phase1_eval.py`, ensure:
  - **Three-way leak-free split**: `enroll/` (profiles, excluding `unknown`) -> `calib/` (threshold selection per `(model, strategy, duration_bucket)`) -> `eval/` (frozen-threshold evaluation).
  - **All-pairs session-disjoint checks**: `enroll` vs `calib`, `enroll` vs `eval`, and `calib` vs `eval` using `manifest.jsonl` as source of truth.
  - **Three-outcome decision**: `KNOWN` (score >= accept & top-1/top-2 margin >= min_margin), `UNKNOWN` (score < reject), `UNCERTAIN` (between reject & accept or insufficient margin), plus `TOO_SHORT` and `UNAVAILABLE`.
  - **Three matching strategies**: `centroid`, `max_sample`, `top2_mean`.
  - **Metrics**: `genuine_trials`, `false_rejections`, `impostor_trials`, `false_acceptances`, `FAR`, `FRR`, **Wilson 95% confidence intervals** (`wilson_ci_95`), `EER`, `eer_threshold`, `conservative_threshold`, `unknown_false_id_rate`, and `household_confusion_rate`.
  - **Attribution**: Preserve **CC BY 4.0** notice for VoxCeleb pretrained weights alongside WeSpeaker `Apache-2.0` code license.

### 4. End-to-End Verification

Run:
1. `uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .`
2. `uv run --no-sync python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py`
3. `uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"`
4. `$env:PYTHONUTF8='1'; $env:QT_QPA_PLATFORM='offscreen'; uv run --no-sync python -m pytest tests/ -q --tb=short`
5. `git status -s` (do not commit or push)

## Output Requirement

Write the complete summary of implementation, rationale, files/symbols changed, exact commands and pass/fail counts, and final `git status -s` to:

`z:\projects\raphael\copilot\results\results13.md`
