"""Windows SAPI5 speech-to-text backend and registry."""

from . import windows_sapi
from .base import AudioError, STTBackend, STTError, STTResult, SetupError, TranscriptionError
from .registry import STTRegistry

__all__ = [
    "AudioError",
    "STTBackend",
    "STTError",
    "STTRegistry",
    "STTResult",
    "SetupError",
    "TranscriptionError",
    "windows_sapi",
]
