"""Types shared by the Windows SAPI5 speech-to-text backend."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np


class STTError(Exception):
    """Base error for speech-to-text operations."""


class SetupError(STTError):
    """Windows SAPI5 or its speech recognition engine is unavailable."""


class AudioError(STTError):
    """Audio input is invalid or could not be captured."""


class TranscriptionError(STTError):
    """Audio was captured but could not be transcribed."""


@dataclass
class STTResult:
    """Result of a single transcription request."""

    success: bool
    text: str = ""
    backend: str = ""
    duration_ms: float = 0.0
    error: str = ""
    metadata: dict = field(default_factory=dict)


class STTBackend(ABC):
    """Abstract interface for the sole Windows SAPI5 backend."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Backend identifier."""

    @abstractmethod
    def transcribe(self, audio_f32: np.ndarray) -> STTResult:
        """Transcribe 16 kHz mono float32 audio."""

    def health(self) -> bool:
        """Return whether required Windows SAPI5 bindings are available."""
        return True

    def close(self):
        """Release backend resources, if any."""
