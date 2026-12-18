"""A/B replay of saved voice_debug WAVs through SAPI with different preprocessing."""
import sys, wave, glob, os
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from modules.stt_backends import windows_sapi as ws

SR = 16000
FR = 512
REAL_SR = ws.SAMPLE_RATE


def load(p):
    with wave.open(p, "rb") as w:
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def trim_tail(a, thr=0.02):
    """Drop trailing frames below an RMS threshold (emulates the old speech-only buffer)."""
    n = len(a) // FR
    last = 0
    for i in range(n):
        if np.sqrt(np.mean(a[i * FR:(i + 1) * FR] ** 2)) > thr:
            last = i + 1
    return a[: max(last, 1) * FR]


def run(audio, pad):
    ws.SAMPLE_RATE = REAL_SR if pad else 0  # 0 => zero-length padding
    r = ws._transcribe_in_process(audio)
    return r.text if r.success else f"ERR {r.error}"


def stats(a):
    rms = float(np.sqrt(np.mean(a ** 2)))
    clip = float(np.mean(np.abs(a) > 0.98)) * 100
    n = len(a) // FR
    frame_rms = [np.sqrt(np.mean(a[i * FR:(i + 1) * FR] ** 2)) for i in range(n)]
    floor = float(np.percentile(frame_rms, 10)) if frame_rms else 0.0
    lead = next((i for i, v in enumerate(frame_rms) if v > 0.02), 0)
    return f"len={len(a)/SR:.2f}s rms={rms:.3f} peak={np.max(np.abs(a)):.2f} clip%={clip:.2f} floor10={floor:.4f} lead_frames={lead}"


d = sys.argv[1]
files = sorted(glob.glob(os.path.join(d, "*.wav")))
rng = np.random.default_rng(0)
for f in files:
    a = load(f)
    print("\n" + os.path.basename(f))
    print("  " + stats(a))
    t = trim_tail(a)
    noise = (rng.standard_normal(int(0.4 * SR)) * max(1e-4, float(np.percentile(np.abs(a), 20)))).astype(np.float32)
    variants = {
        "as-saved + 0.4s zero pad (current)": (a, True),
        "as-saved, no pad": (a, False),
        "trimmed tail, no pad (old-style)": (t, False),
        "as-saved + 0.4s noise pad": (np.concatenate([a, noise]), False),
        "as-saved x0.5, no pad": (a * 0.5, False),
    }
    for name, (aud, pad) in variants.items():
        try:
            print(f"  {name:38s} -> {run(aud, pad)!r}")
        except Exception as e:
            print(f"  {name:38s} -> EXC {e}")
