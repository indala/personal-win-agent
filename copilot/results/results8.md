# Instructions 8 Results - Windows Runtime Performance

## Summary

Removed recurring command-line GPU/temperature polling, reduced blocked CPU sampling, cached
Core Audio endpoint state, added bounded monitor lifecycle cleanup, and slowed idle HUD animation.
Voice diagnostics were added opt-in; no default WASAPI or ONNX execution-provider behavior change
was made.

## Files and symbols changed

- `ui/system_metrics.py`
  - Added `WindowsPdhGpuSampler` with a persistent optional Win32 PDH query.
  - Removed `nvidia-smi` and `wmic` subprocess polling.
  - Replaced blocking `psutil.cpu_percent(interval=0.3)` with nonblocking repeated sampling.
  - Added separate fast/slow cadences and refresh-event wakeup.
  - GPU utilization uses the busiest bounded engine instance rather than summing engine instances.
  - GPU temperature and CPU temperature return `None` when unavailable.
  - Speaker endpoint and volume object are cached on the monitor thread.
  - Added COM initialization/`CoUninitialize()` pairing and PDH/audio cleanup in `finally`.

- `ui/main_window.py`
  - Configured monitor cadences from `config.py`.
  - Preserved the manual refresh button.
  - Added `N/A` handling for unavailable GPU/temperature readings.
  - Existing close/lifecycle stop and bounded 2-second join remain in place.

- `ui/hud_canvas.py`
  - Added `desired_animation_interval_ms()` for testable timer decisions.
  - Active animation states remain at 16 ms.
  - Idle uses the configurable 250 ms cadence; hidden windows stop the timer.
  - Added `showEvent`/`hideEvent` timer synchronization.

- `modules/voice_pipeline.py`
  - Added opt-in diagnostics for callback duration, queue depth/drops, VAD duration, and
    speech-onset-to-transcript latency.
  - Audio callback remains nonblocking and increments queue drops on full queues.
  - Diagnostics can be disabled and counters reset independently.
  - Logs the selected PortAudio/sounddevice host API name when available.
  - ONNX Runtime remains on `CPUExecutionProvider`; no mandatory DirectML dependency was added.

- `config.py`
  - Added `SYSTEM_METRICS_INTERVAL_MS`, `SYSTEM_METRICS_SLOW_INTERVAL_MS`,
    `HUD_IDLE_TIMER_MS`, and `VOICE_DIAGNOSTICS_ENABLED`.

- `tests/test_system_metrics_idle.py`
  - Added fake PDH normalization, unavailable readings, monitor stop, COM pairing, and HUD cadence
    coverage.

- `tests/test_voice_pipeline.py`
  - Added callback queue-drop and disabled-instrumentation coverage.

## Verification

### Focused system/HUD/native/voice command

```text
python -m pytest tests/test_system_metrics_idle.py tests/test_voice_pipeline.py tests/test_win32_native.py -v
```

Observed result:

```text
28 passed in 1.10s
```

Windows-only native tests are skipped cleanly on non-Windows environments.

### Existing orchestrator compatibility command

```text
python -m pytest tests/test_orchestrator.py -v
```

Observed result:

```text
25 passed in 3.71s
```

## Measurements and unavailable hardware readings

No live Windows performance-counter, GPU, temperature, COM, or sounddevice host-API measurements
were available in this environment. Therefore no before/after speedup is claimed.

The implementation reports:

- GPU utilization: unavailable when no PDH/GPUEngine counter is exposed.
- CPU/GPU temperature: unavailable; no WMI/nvidia-smi fallback is used.
- Speaker volume/mute: unavailable state is retained from the last successful cached reading.

## Windows manual checks still required

1. Confirm `\GPU Engine(*)\Utilization Percentage` is visible in Windows PDH and the aggregate is
   bounded and plausible across one/multiple GPU configurations.
2. Confirm CPU and memory refresh cadence under load, manual refresh responsiveness, and monitor
   shutdown/join behavior.
3. Confirm COM initialization/uninitialization and cached Core Audio volume/mute behavior across
   device changes.
4. Confirm hidden/minimized HUD timer activity is reduced while active SPEAKING/THINKING states retain
   the expected visual cadence.
5. Record `sounddevice.query_hostapis()` / default host API and compare callback latency against
   any proposed WASAPI backend before enabling it.
6. Compare ONNX CPU versus an installable Windows provider on representative VAD frames; keep CPU
   as the fallback and default.

## Dependency and packaging

No new dependency was added. The implementation uses existing `psutil`, `pycaw`, `comtypes`,
`pywin32`, `PySide6`, and `onnxruntime` dependencies.

## Git status

`git status -s` was captured. The workspace contains both pre-existing staged/untracked changes and
the files changed for this work. No unrelated workspace changes were reset or rewritten, and no
commit or push was performed.
