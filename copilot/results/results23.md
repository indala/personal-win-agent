# Instructions 23 Results — Speaker Evaluation & UI/Repo Sync

## Summary and rationale

- Added `scripts/speaker_phase1_eval.py`, a standalone evaluator for precomputed embeddings from a local `manifest.jsonl`. It keeps enrollment, calibration, and evaluation sessions disjoint; excludes `unknown` enrollment samples; calibrates by model, strategy, and duration bucket using only calibration data; and evaluates frozen thresholds.
- Implemented centroid, max-sample, and top-two-mean matching; `KNOWN`/`UNKNOWN`/`UNCERTAIN` decisions plus `TOO_SHORT`/`UNAVAILABLE`; FAR/FRR, EER and thresholds, Wilson 95% intervals, unknown false-identification rate, and household confusion rate.
- Documented the manifest format, CLI, threshold behavior, and VoxCeleb CC BY 4.0 / WeSpeaker Apache-2.0 attribution in `scripts/README_speaker_phase1.md`.
- Updated the SAPI COM test double to return non-string dispatch objects unchanged and emit only one mocked recognition event.
- Added offscreen regressions for Priority/Voice TTS/STT ordering, updater repository target, and the endpoint silence guard; added evaluator tests for split leakage, enrollment exclusion, matching strategies, decisions, calibration isolation, metrics, and CLI output.
- Updated existing voice-pipeline test stubs to accept the current `kind=` keyword. No production voice, memory, or policy files were changed.

The design note and scratch prototype named in Instructions 23 were absent at their specified paths. The evaluator was implemented from the task’s stated requirements and deliberately accepts precomputed embeddings; it does not bundle or invoke a model.

## Files changed

- `scripts/speaker_phase1_eval.py`
- `scripts/README_speaker_phase1.md`
- `tests/test_speaker_phase1_eval.py`
- `tests/test_instructions23_regression.py`
- `tests/test_instructions12_regression.py`
- `tests/test_voice_pipeline.py`

## Verification

Focused evaluation/UI/COM regressions:

```text
$env:QT_QPA_PLATFORM='offscreen'; uv run --no-sync python -m pytest tests/test_instructions12_regression.py::test_windows_sapi_stt_pairs_com_and_transcribes_mocked_audio tests/test_instructions23_regression.py tests/test_speaker_phase1_eval.py -q --tb=short
24 passed
```

Ruff:

```text
uv run --no-sync ruff check --select E9,F63,F7,F82,B023 .
All checks passed!
```

Compile:

```text
uv run --no-sync python -m compileall -q modules orchestrator agents controller ui skills memory tools_meta main.py raphael_mcp_server.py
```

Exit status: 0. It printed `Can't list 'skills'` because this checkout has no `skills/` directory. The same compile check without the absent directory also exited 0:

```text
uv run --no-sync python -m compileall -q modules orchestrator agents controller ui memory tools_meta main.py raphael_mcp_server.py
```

Tool audit:

```text
uv run --no-sync python -c "from orchestrator.tool_audit import audit_tool_registry; w = audit_tool_registry(); assert not w, w"
```

Exit status: 0.

Full test suite:

```text
$env:PYTHONUTF8='1'; $env:QT_QPA_PLATFORM='offscreen'; uv run --no-sync python -m pytest tests/ -q --tb=short
617 passed, 30 subtests passed in 38.18s
```

Whitespace check: `git diff --check` passed.

## Final `git status -s`

```text
 M _user_settings/settings_manager.py
 M agents/registry.py
 M config.py
 M main.py
 M tests/test_instructions12_regression.py
 M tests/test_voice_pipeline.py
 M tools_meta/registry.json
 M ui/settings_dialog.py
?? copilot/results/results22.md
?? copilot/results/results23.md
?? scripts/
?? tests/test_instructions22_regression.py
?? tests/test_instructions23_regression.py
?? tests/test_speaker_phase1_eval.py
```

The identity-related modifications and `tools_meta/registry.json` were already present before Instructions 23 and were preserved. No commit or push was made.
