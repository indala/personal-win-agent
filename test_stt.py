"""
Interactive STT (Speech-To-Text) testing tool for Raphael.

Tests Raphael's active STT backends (Windows SAPI5 and any configured
`endpoint:<name>` with `stt_model` in settings.toml) using either live
microphone capture or an existing WAV file.

Usage:
    uv run --no-sync python test_stt.py
    uv run --no-sync python test_stt.py --seconds 5
    uv run --no-sync python test_stt.py --file path/to/audio.wav
    uv run --no-sync python test_stt.py --backend sapi5
"""

from __future__ import annotations

import argparse
import sys
import time
import wave
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np
import sounddevice as sd

import config
from _user_settings.settings_manager import apply_to_config
from modules.stt_backends import STTRegistry

apply_to_config(config)

SAMPLE_RATE = 16000
LAST_RECORDING_PATH = ROOT_DIR / "last_recording.wav"


def save_audio_wav(audio_f32: np.ndarray, filepath: Path, sample_rate: int = SAMPLE_RATE) -> None:
    """Save a 16 kHz mono float32 array to a PCM16 WAV file."""
    pcm16 = (np.clip(audio_f32, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(filepath), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())
    print(f"Saved recording to '{filepath.name}' ({len(audio_f32) / sample_rate:.2f}s)")


def load_audio_wav(filepath: Path) -> np.ndarray:
    """Load a WAV file as a 16 kHz mono float32 array."""
    if not filepath.exists():
        raise FileNotFoundError(f"WAV file not found: {filepath}")

    with wave.open(str(filepath), "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())

    if sampwidth != 2:
        raise ValueError(f"Unsupported WAV sample width: {sampwidth} bytes (expected 16-bit PCM)")

    pcm16 = np.frombuffer(frames, dtype="<i2")
    if n_channels > 1:
        pcm16 = pcm16[::n_channels]
    audio_f32 = pcm16.astype(np.float32) / 32768.0

    if framerate != SAMPLE_RATE and audio_f32.size > 0:
        new_len = int(len(audio_f32) * SAMPLE_RATE / framerate)
        audio_f32 = np.interp(
            np.linspace(0, len(audio_f32), new_len, endpoint=False),
            np.arange(len(audio_f32)),
            audio_f32,
        ).astype(np.float32)

    return audio_f32


def record_until_enter(device_id: int | None = None) -> np.ndarray:
    """Record 16 kHz mono float32 audio from the microphone until ENTER is pressed."""
    print("\n" + "=" * 60)
    input("Press ENTER to start recording...")
    print("RECORDING... Speak now, then press ENTER to stop.")

    chunks: list[np.ndarray] = []

    def _callback(indata, _frames, _time_info, status):
        if status:
            print(f"[audio status] {status}", file=sys.stderr)
        chunks.append(indata[:, 0].copy())

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=device_id,
        callback=_callback,
    ):
        input()

    if not chunks:
        return np.array([], dtype=np.float32)

    audio = np.concatenate(chunks).astype(np.float32)
    save_audio_wav(audio, LAST_RECORDING_PATH)
    return audio


def record_fixed(seconds: float, device_id: int | None = None) -> np.ndarray:
    """Record a fixed duration from the microphone."""
    print(f"Recording {seconds:.1f}s from microphone...")
    audio = sd.rec(
        int(seconds * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        device=device_id,
    )
    sd.wait()
    mono = np.asarray(audio[:, 0], dtype=np.float32)
    save_audio_wav(mono, LAST_RECORDING_PATH)
    return mono


def discover_backends(explicit_backend: str | None = None) -> list[str]:
    """Return the single STT backend to test (no automatic endpoint fallback)."""
    if explicit_backend:
        return [explicit_backend]
    return [getattr(config, "STT_BACKEND", "sapi5") or "sapi5"]


def print_audio_stats(audio: np.ndarray) -> None:
    """Print duration, peak, and RMS level of the captured audio."""
    if audio.size == 0:
        print("Audio: empty (0 samples)")
        return
    duration = audio.size / SAMPLE_RATE
    rms = float(np.sqrt(np.mean(audio * audio)))
    peak = float(np.max(np.abs(audio)))
    print(f"Audio: {duration:.2f}s | samples={audio.size} | rms={rms:.4f} | peak={peak:.4f}")


def run_benchmark(audio: np.ndarray, backends: list[str]) -> int:
    """Transcribe audio with each selected backend and print results."""
    print_audio_stats(audio)
    if audio.size == 0:
        print("Nothing to transcribe.")
        return 1

    any_ok = False
    print("-" * 60)
    for backend_name in backends:
        t0 = time.perf_counter()
        result = STTRegistry.transcribe(audio, backend=backend_name)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if result.success:
            any_ok = True
            print(f"[{backend_name}] OK ({elapsed_ms:.0f} ms): {result.text!r}")
        else:
            print(f"[{backend_name}] FAILED ({elapsed_ms:.0f} ms): {result.error}")
    print("-" * 60)
    return 0 if any_ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Test Raphael STT backends (SAPI5 & endpoints).")
    parser.add_argument("--file", type=Path, help="Transcribe an existing WAV file instead of mic.")
    parser.add_argument("--seconds", type=float, help="Record for N seconds instead of ENTER toggle.")
    parser.add_argument("--backend", type=str, help="Test only a specific backend (e.g. 'sapi5').")
    parser.add_argument("--device", type=int, default=None, help="Override sounddevice input ID.")
    args = parser.parse_args()

    backends = discover_backends(args.backend)
    print(f"Configured STT backend: {config.STT_BACKEND}")
    print(f"Backends to test: {backends}")

    if args.file:
        audio = load_audio_wav(args.file)
        return run_benchmark(audio, backends)

    if args.seconds:
        audio = record_fixed(args.seconds, device_id=args.device)
        return run_benchmark(audio, backends)

    while True:
        print("\nOptions: [1] Record mic (ENTER)  [2] Replay last_recording.wav  [q] Quit")
        choice = input("> ").strip().lower()
        if choice in ("q", "quit", "exit"):
            return 0
        if choice == "2":
            if not LAST_RECORDING_PATH.exists():
                print("No last_recording.wav yet — record first.")
                continue
            audio = load_audio_wav(LAST_RECORDING_PATH)
        else:
            audio = record_until_enter(device_id=args.device)
        run_benchmark(audio, backends)


if __name__ == "__main__":
    raise SystemExit(main())
