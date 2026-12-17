# Instructions 8 — Windows-Native Runtime Performance and Idle Resource Use

## Goal

Improve Raphael's measured Windows desktop responsiveness and idle resource use by fixing recurring work in the system metrics and HUD paths, then evaluate the voice path for a safe Windows-native improvement. Raphael is Windows-only, so use Windows APIs where they provide a direct, supported benefit. Do not replace Python, Qt, or existing libraries with Win32 calls just to make the implementation look more native.

The audit found the clearest recurring costs in `ui/system_metrics.py`: CPU polling blocks for 300 ms, GPU/temperature polling starts several external processes each cycle, and speaker volume is queried repeatedly. `ui/hud_canvas.py` also updates and repaints at roughly 60 FPS while idle. There are no representative Windows performance measurements in the repository, so add measurements and compare behavior rather than claiming speedups from code shape alone.

## Mandatory Inspection Before Editing

Inspect current working-tree changes first. The workspace already has unrelated modified and untracked files. Preserve all existing changes; do not reset, revert, or rewrite unrelated work.

Read at minimum:

- `ui/system_metrics.py`
- `ui/main_window.py` (monitor startup, refresh, close/hide lifecycle)
- `ui/hud_canvas.py`
- `modules/voice_pipeline.py`
- `config.py`
- `tests/test_win32_native.py`, `tests/test_voice_pipeline.py`, and any existing system monitor/UI tests
- `pyproject.toml` and `requirements.txt`

Confirm actual call paths and supported Windows APIs before choosing an implementation. Document unavailable hardware readings as unavailable; do not report a fabricated `0` as a valid sensor reading.

## Tasks

### 1. Replace repeated command-line polling in `ui/system_metrics.py`

- Remove `nvidia-smi` / `wmic` subprocess launches from the recurring metrics loop.
- Use a persistent Windows performance-counter query (PDH or a suitable existing Windows API wrapper) for CPU/GPU metrics where the OS exposes the counters. Initialize once, sample on a controlled interval, and close query handles on shutdown.
- Keep GPU utilization aggregation bounded and correct: multiple GPU engine instances can sum beyond 100%; document and normalize the chosen aggregate rather than silently clamping an arbitrary total if that misrepresents utilization.
- Do not use WMI command-line tools for repeated sampling. If GPU or temperature data is unavailable, retain an explicit unavailable state or the last known reading and avoid retrying expensive discovery on every tick.
- Treat CPU temperature as optional. Windows does not expose a dependable universal CPU temperature API; do not promise one. If no supported sensor source exists, report unavailable.
- Make sampling cadence configurable or use separate cadences for fast CPU/memory and slow/optional sensors. A refresh request should wake the sampler without creating overlapping work.
- Ensure the UI continues to update asynchronously and the metrics worker never blocks the Qt main thread.

### 2. Correct monitor lifecycle and audio state sampling

- Ensure the monitor has a reliable stop path on window close/application shutdown and is joined with a bounded timeout.
- Pair every COM initialization on the monitor thread with `CoUninitialize()` in `finally` (only if initialization succeeded).
- Avoid repeatedly constructing COM audio endpoint objects just to poll unchanged speaker state. Prefer Windows Core Audio endpoint notifications (`IAudioEndpointVolumeCallback` / device notifications) if lifecycle and COM apartment handling can be implemented safely; otherwise use a slower bounded polling interval and cache the endpoint object on its owning COM thread.
- Preserve the existing manual refresh behavior and handle audio device changes or endpoint failures without taking down the monitor thread.

### 3. Reduce idle HUD work

- In `ui/hud_canvas.py`, pause or substantially slow the animation timer while the canvas/window is hidden or in an idle state. Restore the active cadence when visible or when animation materially changes (for example, speaking/thinking).
- Avoid needless repaint requests when the rendered state has not changed. Keep state updates and painting on the Qt GUI thread.
- Do not change the visual behavior during active interaction without documenting the tradeoff.

### 4. Measure before expanding the native voice path

- Instrument callback duration, queue depth/drops, VAD inference duration, and speech-onset-to-transcript latency in `modules/voice_pipeline.py` using low-overhead counters/timers. Keep diagnostics opt-in or sampled so measurement does not become a new hot-path cost.
- Inspect how `sounddevice` selects its Windows host API in the shipped environment. Do not assume it is using WASAPI just because Raphael runs on Windows.
- If a direct event-driven WASAPI path can be added using a maintained Windows binding already present in the dependency set, prototype it behind a backend boundary and preserve the current path as a fallback. Do not add a large dependency or hand-roll fragile COM audio interfaces without demonstrating a meaningful latency/resource improvement.
- `VadEngine` currently pins ONNX Runtime to `CPUExecutionProvider`. Check whether a supported Windows execution provider is already installable and beneficial for this small VAD workload. Do not make DirectML a mandatory dependency or change default behavior without measurements and hardware fallback coverage.

### 5. Add regression coverage

- Add focused unit tests using mocks/fakes for persistent counter initialization/sample/cleanup, unavailable readings, monitor stop responsiveness, COM init/uninit pairing, cadence behavior, and no command-line subprocess polling.
- Add HUD timer behavior coverage where the Qt test setup allows it; otherwise document the manual Windows check and make the timer state logic independently testable.
- Add voice diagnostics tests proving the audio callback remains nonblocking, queue drops are counted, and instrumentation can be disabled. Do not require a microphone or GPU in automated tests.
- Add/adjust Windows-only integration tests for real API availability; skip cleanly when a particular counter or device is not exposed.
- Avoid timing assertions tied to a specific machine. Keep any performance comparison as a repeatable manual or opt-in benchmark with environment details and before/after measurements.

### 6. Keep Windows behavior and packaging coherent

- Raphael is Windows-only. Do not introduce cross-platform fallback branches unless an existing supported tool mode requires them.
- If a new dependency is genuinely necessary, update both `pyproject.toml` and `requirements.txt`, pin only as tightly as project policy requires, and explain its startup/runtime cost.
- Do not elevate process/thread priority, pin CPU affinity, disable power management, or request execution privileges as a generic optimization.
- Keep public tool behavior and existing UI settings stable unless a necessary behavior change is explained.

## Verification

Run focused tests for the changed system metrics, HUD, native Windows layer, and voice pipeline, followed by relevant existing tests. Record exact commands and pass/fail counts. If Windows APIs cannot be exercised in the current environment, state that clearly and provide the required Windows manual checks; do not claim those checks passed.

Run `git status -s` and confirm unrelated pre-existing workspace changes remain untouched. Do not commit or push.

## Output Requirement

Write the complete summary of implementation, rationale, files/symbols changed, exact test commands/results, any measured before/after data, Windows-only manual checks still required, and final `git status -s` to:

`E:\mohan\raphael\copilot\results\results8.md`
@