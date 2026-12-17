"""OpenAI-compatible STT for an explicitly selected configured endpoint."""

import io
import logging
import time
import wave

import numpy as np
import requests

from .base import STTBackend, STTResult

logger = logging.getLogger(__name__)


class EndpointSTTBackend(STTBackend):
    """Transcribe through one configured endpoint; no endpoint discovery/fallback."""

    def __init__(self, endpoint):
        self._endpoint = endpoint

    @property
    def name(self) -> str:
        return f"endpoint:{self._endpoint.name}"

    def health(self) -> bool:
        return bool(
            self._endpoint.base_url
            and self._endpoint.stt_model
        )

    def transcribe(self, audio_f32: np.ndarray) -> STTResult:
        started = time.perf_counter()
        audio = np.asarray(audio_f32, dtype=np.float32).reshape(-1)
        if not audio.size:
            return STTResult(success=True, backend=self.name)
        if not np.isfinite(audio).all():
            return STTResult(success=False, backend=self.name, error="Audio contains non-finite samples")

        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2").tobytes()
        wav = io.BytesIO()
        with wave.open(wav, "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(16000)
            stream.writeframes(pcm)

        headers = {}
        if self._endpoint.api_key:
            headers["Authorization"] = f"Bearer {self._endpoint.api_key}"
        try:
            response = requests.post(
                f"{self._endpoint.base_url.rstrip('/')}/audio/transcriptions",
                headers=headers,
                files={"file": ("audio.wav", wav.getvalue(), "audio/wav")},
                data={"model": self._endpoint.stt_model, "response_format": "json"},
                timeout=60,
            )
            response.raise_for_status()
            text = str(response.json().get("text", "")).strip()
            return STTResult(
                success=True,
                text=text,
                backend=self.name,
                duration_ms=(time.perf_counter() - started) * 1000,
            )
        except requests.RequestException as e:
            logger.warning("STT endpoint '%s' request failed: %s", self._endpoint.name, e)
            return STTResult(
                success=False,
                backend=self.name,
                duration_ms=(time.perf_counter() - started) * 1000,
                error=str(e),
            )
        except (ValueError, KeyError) as e:
            return STTResult(
                success=False,
                backend=self.name,
                duration_ms=(time.perf_counter() - started) * 1000,
                error=f"Invalid STT endpoint response: {e}",
            )
