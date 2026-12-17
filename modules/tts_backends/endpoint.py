"""OpenAI-compatible TTS for an explicitly selected configured endpoint."""

import io
import logging
import threading
import time
import wave

import numpy as np
import requests

from ..tts_registry import TTSBackend, TTSResult

logger = logging.getLogger(__name__)
_PLAYBACK_LOCK = threading.Lock()


class EndpointTTSBackend(TTSBackend):
    """Synthesize through one configured endpoint; never switch providers."""

    def __init__(self, endpoint):
        self._endpoint = endpoint
        self.interrupt_event: threading.Event | None = None

    @property
    def name(self) -> str:
        return f"endpoint:{self._endpoint.name}"

    def health(self) -> bool:
        return bool(self._endpoint.base_url and self._endpoint.tts_model)

    def synthesize(self, text: str, **kwargs) -> TTSResult:
        started = time.perf_counter()
        voice = kwargs.get("voice", "alloy")
        interrupt = kwargs.get("interrupt_event", self.interrupt_event)
        headers = {}
        if self._endpoint.api_key:
            headers["Authorization"] = f"Bearer {self._endpoint.api_key}"
        try:
            response = requests.post(
                f"{self._endpoint.base_url.rstrip('/')}/audio/speech",
                headers=headers,
                json={
                    "model": self._endpoint.tts_model,
                    "input": text,
                    "voice": voice or "alloy",
                    "response_format": "wav",
                },
                timeout=60,
            )
            response.raise_for_status()
            with wave.open(io.BytesIO(response.content), "rb") as audio_file:
                if audio_file.getsampwidth() != 2:
                    raise ValueError("TTS endpoint must return 16-bit PCM WAV audio")
                channels = audio_file.getnchannels()
                sample_rate = audio_file.getframerate()
                samples = np.frombuffer(
                    audio_file.readframes(audio_file.getnframes()), dtype="<i2"
                ).astype(np.float32) / 32768.0
            if channels > 1:
                samples = samples.reshape(-1, channels)

            with _PLAYBACK_LOCK:
                import sounddevice as sd

                sd.play(samples, samplerate=sample_rate, blocking=False)
                while sd.get_stream().active:
                    if interrupt is not None and interrupt.is_set():
                        sd.stop()
                        return TTSResult(
                            success=False,
                            backend=self.name,
                            error="interrupted",
                        )
                    time.sleep(0.03)
            return TTSResult(
                success=True,
                backend=self.name,
                duration_ms=(time.perf_counter() - started) * 1000,
            )
        except (requests.RequestException, ValueError, wave.Error) as e:
            logger.warning("TTS endpoint '%s' failed: %s", self._endpoint.name, e)
            return TTSResult(
                success=False,
                backend=self.name,
                duration_ms=(time.perf_counter() - started) * 1000,
                error=str(e),
            )
