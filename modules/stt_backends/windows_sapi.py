"""Offline Windows SAPI5 dictation over utterance audio from the VAD gate."""

import logging
import atexit
import queue
import time

import numpy as np

from .base import STTBackend, STTResult
from .isolated import IsolatedSTTRunner
from .registry import STTRegistry

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
_SAPI_FORMAT_16KHZ_16BIT_MONO = 18
_SRE_STREAM_END = 1
_SRE_RECOGNITION = 16
_TRANSCRIPTION_TIMEOUT_SECONDS = 12.0


class _RecognitionEvents:
    def __init__(self):
        self.results: queue.Queue[str] = queue.Queue()
        self.stream_ended = False

    def OnRecognition(self, _stream_number, _stream_position, _kind, result):
        try:
            import win32com.client

            # Event args arrive as raw PyIDispatch; wrap so COM attributes resolve.
            result = win32com.client.Dispatch(result)
            text = result.PhraseInfo.GetText()
        except Exception:
            logger.exception("Could not read SAPI recognition result")
            return
        if text:
            self.results.put(str(text))

    def OnEndStream(self, *_args):
        self.stream_ended = True


def _initialize_com(pythoncom) -> bool:
    """Initialize an STA apartment, failing rather than using a mismatched one."""
    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    return True


def _probe_sapi() -> tuple[bool, str]:
    try:
        import pythoncom
        import win32com.client
    except ImportError as e:
        return False, f"pywin32 is required for Windows SAPI5 STT: {e}"

    initialized = False
    recognizer = context = grammar = None
    try:
        initialized = _initialize_com(pythoncom)
        recognizer = win32com.client.Dispatch("SAPI.SpInProcRecognizer")
        context = win32com.client.DispatchWithEvents(
            recognizer.CreateRecoContext(), _RecognitionEvents
        )
        grammar = context.CreateGrammar(1)
        grammar.DictationLoad()
        grammar.DictationSetState(1)
        return True, ""
    except Exception as e:
        return False, str(e)
    finally:
        grammar = None
        context = None
        recognizer = None
        if initialized:
            pythoncom.CoUninitialize()


def _transcribe_in_process(audio_f32: np.ndarray) -> STTResult:
    """Run one SAPI request inside the isolated worker process."""
    started = time.perf_counter()
    audio = np.asarray(audio_f32, dtype=np.float32).reshape(-1)
    if audio.size == 0:
        return STTResult(success=True, backend="sapi5")
    if not np.isfinite(audio).all():
        return STTResult(
            success=False,
            backend="sapi5",
            error="Audio contains non-finite samples",
        )

    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    # Trailing silence lets SAPI finalize the last words of the utterance
    pcm += b"\x00" * int(0.4 * SAMPLE_RATE * 2)
    try:
        import pythoncom
        import win32com.client
    except ImportError as e:
        return STTResult(
            success=False,
            backend="sapi5",
            error=f"pywin32 is required for Windows SAPI5 STT: {e}",
        )

    initialized = False
    recognizer = context = grammar = audio_format = audio_stream = None
    try:
        initialized = _initialize_com(pythoncom)
        recognizer = win32com.client.Dispatch("SAPI.SpInProcRecognizer")
        context = win32com.client.DispatchWithEvents(
            recognizer.CreateRecoContext(), _RecognitionEvents
        )
        context.EventInterests = _SRE_STREAM_END | _SRE_RECOGNITION
        grammar = context.CreateGrammar(1)
        grammar.DictationLoad()
        grammar.DictationSetState(1)

        audio_format = win32com.client.Dispatch("SAPI.SpAudioFormat")
        audio_format.Type = _SAPI_FORMAT_16KHZ_16BIT_MONO
        audio_stream = win32com.client.Dispatch("SAPI.SpMemoryStream")
        audio_stream.Format = audio_format
        audio_stream.Write(pcm)
        audio_stream.Seek(0, 0)
        recognizer.AudioInputStream = audio_stream

        # SAPI emits one recognition per phrase: collect all until stream end
        parts: list[str] = []

        def _drain():
            while True:
                try:
                    parts.append(context.results.get_nowait())
                except queue.Empty:
                    return

        deadline = time.monotonic() + _TRANSCRIPTION_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            pythoncom.PumpWaitingMessages()
            _drain()
            if context.stream_ended:
                # allow a final pump for events delivered right at stream end
                time.sleep(0.05)
                pythoncom.PumpWaitingMessages()
                _drain()
                break
            time.sleep(0.01)

        return STTResult(
            success=True,
            text=" ".join(p.strip() for p in parts if p.strip()),
            backend="sapi5",
            duration_ms=(time.perf_counter() - started) * 1000,
        )
    except Exception as e:
        logger.exception("SAPI5 transcription failed")
        return STTResult(
            success=False,
            backend="sapi5",
            duration_ms=(time.perf_counter() - started) * 1000,
            error=str(e),
        )
    finally:
        audio_stream = None
        audio_format = None
        grammar = None
        context = None
        recognizer = None
        if initialized:
            pythoncom.CoUninitialize()


@STTRegistry.register("sapi5")
class WindowsSAPISTTBackend(STTBackend):
    """Use a dedicated child process for all Windows SAPI recognition."""

    def __init__(self):
        self._runner = IsolatedSTTRunner()
        self._health: tuple[bool, str] | None = None
        atexit.register(self.close)

    @property
    def name(self) -> str:
        return "sapi5"

    def health(self) -> bool:
        if self._health is None:
            self._health = self._runner.health()
        available, error = self._health
        if not available:
            logger.warning("SAPI5 recognition unavailable: %s", error)
        return available

    def transcribe(self, audio_f32: np.ndarray) -> STTResult:
        audio = np.asarray(audio_f32, dtype=np.float32).reshape(-1)
        if not np.isfinite(audio).all():
            return STTResult(
                success=False,
                backend=self.name,
                error="Audio contains non-finite samples",
            )
        if not self.health():
            return STTResult(
                success=False,
                backend=self.name,
                error=self._health[1] if self._health else "SAPI5 is unavailable",
            )
        return self._runner.transcribe(audio)

    def close(self):
        self._runner.close()
