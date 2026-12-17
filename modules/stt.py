"""Windows SAPI5 speech-to-text entry points."""

import logging
import queue
from pathlib import Path

import numpy as np

import config
from modules.stt_backends import STTRegistry

logger = logging.getLogger(__name__)

transcript_queue: queue.Queue[str] = queue.Queue(maxsize=32)


def create_detector():
    """Create the VAD-gated detector; no streaming or backend fallback exists."""
    from modules.voice_pipeline import GatedDetector

    return GatedDetector()


def transcribe_mic(timeout: float = 10.0) -> str:
    """Capture float32 audio from the microphone and transcribe it with SAPI5."""
    try:
        import sounddevice as sd

        logger.info("STT: recording from mic for %.1f seconds...", timeout)
        audio = sd.rec(
            int(timeout * 16000),
            samplerate=16000,
            channels=1,
            dtype="float32",
        )
        sd.wait()
    except Exception as e:
        logger.error("STT mic capture failed: %s", e)
        return ""

    result = STTRegistry.transcribe(np.asarray(audio[:, 0], dtype=np.float32))
    if result.success:
        return result.text.strip()
    logger.warning("STT transcribe_mic failed: %s", result.error)
    return ""


def transcribe_file(path: str) -> str:
    """Transcribe a PCM WAV file with SAPI5."""
    try:
        from modules.voice_pipeline import _load_wav

        audio, _duration = _load_wav(Path(path))
    except Exception as e:
        logger.error("STT transcribe_file: cannot read '%s': %s", path, e)
        return ""

    result = STTRegistry.transcribe(audio)
    if result.success:
        return result.text.strip()
    logger.warning("STT transcribe_file failed: %s", result.error)
    return ""
