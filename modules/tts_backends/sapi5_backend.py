"""Windows SAPI5 TTS backend — fast, offline, COM-based."""

import logging
import threading
import time

logger = logging.getLogger(__name__)

_SAPI_LOCK = threading.Lock()

from ..tts_registry import TTSBackend, TTSResult, TTSRegistry


@TTSRegistry.register("sapi5")
class SAPI5Backend(TTSBackend):
    """Windows SAPI5 via win32com. Fastest local TTS option on Windows.

    COM apartment management: uses proper CoInitialize/CoUninitialize
    pattern to avoid RPC_E_CHANGED_MODE when called from threads that
    already have COM initialized.
    """

    interrupt_event: threading.Event | None = None

    @property
    def name(self) -> str:
        return "sapi5"

    def health(self) -> bool:
        return bool(self.voices())

    def voices(self) -> list[str]:
        try:
            import pythoncom
            import win32com.client
            pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
            speaker = voices = None
            try:
                speaker = win32com.client.Dispatch("SAPI.SpVoice")
                voices = speaker.GetVoices()
                return [
                    voices.Item(i).GetDescription()
                    for i in range(voices.Count)
                ]
            finally:
                voices = None
                speaker = None
                pythoncom.CoUninitialize()
        except Exception:
            return []

    def synthesize(self, text: str, **kwargs) -> TTSResult:
        import numpy as np
        import pythoncom
        import sounddevice as sd
        import win32com.client

        # Use external interrupt event if provided
        interrupt = kwargs.get("interrupt_event", self.interrupt_event)
        import config as cfg
        rate = kwargs.get("rate", getattr(cfg, "TTS_SAPI_RATE", 0))
        target_voice = kwargs.get("voice", getattr(cfg, "TTS_SAPI_VOICE", ""))

        pcm_bytes = b""
        sample_rate = 22050

        with _SAPI_LOCK:
            initialized = False
            speaker = voices = voice_token = audio_format = mem_stream = None
            try:
                pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
                initialized = True
            except Exception as e:
                return TTSResult(success=False, backend="sapi5", error=str(e))

            try:
                speaker = win32com.client.Dispatch("SAPI.SpVoice")
                speaker.Rate = int(rate)

                voices = speaker.GetVoices()
                if voices.Count == 0:
                    return TTSResult(
                        success=False,
                        backend="sapi5",
                        error="No Windows SAPI5 voices are installed",
                    )
                if target_voice:
                    matched = False
                    for i in range(voices.Count):
                        desc = voices.Item(i).GetDescription()
                        if target_voice.lower() in desc.lower():
                            voice_token = voices.Item(i)
                            speaker.Voice = voice_token
                            matched = True
                            break
                    if not matched:
                        return TTSResult(
                            success=False,
                            backend="sapi5",
                            error=f"Configured SAPI5 voice '{target_voice}' is not installed",
                        )

                # Render speech to an in-memory PCM stream so playback goes
                # through sounddevice rather than SAPI5's internal WaveOut sink.
                audio_format = win32com.client.Dispatch("SAPI.SpAudioFormat")
                audio_format.Type = 22  # SAFT22kHz16BitMono
                mem_stream = win32com.client.Dispatch("SAPI.SpMemoryStream")
                mem_stream.Format = audio_format
                speaker.AudioOutputStream = mem_stream
                speaker.Speak(text, 0)
                pcm_bytes = bytes(mem_stream.GetData())
            except Exception as e:
                logger.error("SAPI5 synthesis failed: %s", e)
                return TTSResult(success=False, backend="sapi5", error=str(e))
            finally:
                mem_stream = None
                audio_format = None
                voice_token = None
                voices = None
                speaker = None
                if initialized:
                    pythoncom.CoUninitialize()

        if not pcm_bytes:
            return TTSResult(success=False, backend="sapi5", error="SAPI5 produced empty audio")

        samples = np.frombuffer(pcm_bytes, dtype="<i2")
        if samples.size == 0:
            return TTSResult(success=False, backend="sapi5", error="SAPI5 produced empty audio")

        duration_ms = int((samples.size / sample_rate) * 1000)
        try:
            sd.play(samples, samplerate=sample_rate)
            stream = sd.get_stream()
            while stream is not None and stream.active:
                if interrupt is not None and interrupt.is_set():
                    sd.stop()
                    return TTSResult(success=False, backend="sapi5", error="interrupted")
                time.sleep(0.05)
            return TTSResult(success=True, backend="sapi5", duration_ms=duration_ms)
        except Exception as e:
            logger.error("SAPI5 audio playback failed: %s", e)
            return TTSResult(success=False, backend="sapi5", error=str(e))

    def stop(self):
        """Force-stop SAPI5 by acquiring lock and sending purge."""
        # SAPI5 handled via interrupt event polling in the loop above
        pass
