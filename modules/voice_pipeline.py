"""
Voice Pipeline — Rhasspy-style wake → VAD → ASR gating.

The microphone is no longer streamed continuously to a speech engine.
Instead:

  1. A lightweight Voice Activity Detector (VAD) decides whether a human
     is actually speaking. silero-vad (via onnxruntime) is used when the
     model file is present; an energy/RMS-based VAD is the built-in
     fallback, so the pipeline always works even without extra deps.
  2. Only complete spoken utterances are sent to the Windows SAPI5
     recognizer, on demand.
  3. In wake-word mode, a short VAD probe utterance is transcribed and
     matched against STT_WAKE_WORDS to "arm" the assistant. The next
     utterance is the command. If the wake word arrives with a trailing
     command in the same utterance ("hey agent open notepad"), the
     remaining text is submitted directly.

TTS is unchanged — the existing controller wiring already plays responses
and gates STT during playback via ``state.tts_speaking``.
"""

import collections
import contextlib
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
import logging
import queue
import re
import threading
import time
from pathlib import Path
import uuid

import numpy as np

import config
from orchestrator.runtime_state import state

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
BLOCK = 512  # silero-vad consumes 512-sample frames; 32 ms at 16 kHz
SIL_BLOCK = np.zeros(BLOCK, dtype=np.float32)  # quiet block for flush/clear
_BLOCK_MS = BLOCK * 1000 // SAMPLE_RATE


@dataclass(frozen=True, slots=True)
class VoiceRequest:
    """Transcript plus speaker-resolution work for one immutable audio request."""

    request_id: str
    transcript: str
    speaker_future: Future


# ── VAD engines ────────────────────────────────────────────────────────


class SileroSession:
    """Minimal silero-vad (silero_vad.onnx) wrapper over onnxruntime.

    Supports both graph layouts in the wild:

    * classic 4-input (input, h, c, sr) / 3-output (output, hn, cn), and
    * silero v5 (input, state, sr) / (output, stateN), where ``state``
      carries h and c stacked along the last axis (2, 1, 128).

    State is carried between frames for temporal context.
    """

    _V5_CONTEXT = 64  # rolling context samples silero v5 prepends to each frame

    def __init__(self, session, sample_rate: int = SAMPLE_RATE):
        self._sess = session
        self._sr = np.array(sample_rate, dtype=np.int64)
        self._in_names = [i.name for i in session.get_inputs()]
        self._out_names = [o.name for o in session.get_outputs()]
        self._v5 = "state" in self._in_names
        self.reset()

    def reset(self):
        if self._v5:
            self._state = np.zeros((2, 1, 128), dtype=np.float32)
            self._context = np.zeros((1, self._V5_CONTEXT), dtype=np.float32)
        else:
            self._h = np.zeros((2, 1, 64), dtype=np.float32)
            self._c = np.zeros((2, 1, 64), dtype=np.float32)

    def prob_speech(self, frame_f32) -> float:
        a = np.asarray(frame_f32, dtype=np.float32)
        if a.size < BLOCK:
            a = np.pad(a, (0, BLOCK - a.size))
        frame = a[-BLOCK:]
        if self._v5:
            # silero v5 expects [context(64) | window(512)] — the 64 samples
            # preceding the window are carried between calls for continuity.
            inp = np.concatenate([self._context, frame.reshape(1, -1)], axis=1)
            out = self._sess.run(
                None, {"input": inp, "state": self._state, "sr": self._sr}
            )
            self._state = out[1]
            self._context = frame.reshape(1, -1)[:, -self._V5_CONTEXT:]
        else:
            out = self._sess.run(
                None, {"input": frame.reshape(1, -1), "h": self._h, "c": self._c, "sr": self._sr}
            )
            self._h = out[1]
            self._c = out[2]
        if not out:
            return 0.0
        return float(np.asarray(out[0]).reshape(-1)[0])


class VadEngine:
    """Speech gate: silero-vad when available, energy/RMS otherwise.

    Both paths use hysteresis (different trigger/release thresholds) so
    background noise does not chatter the gate on and off.
    """

    def __init__(self, model_path: str | None = None, engine: str = "auto"):
        self._model_path = Path(model_path or config.VAD_MODEL_PATH)
        self._threshold = float(getattr(config, "VAD_RMS_THRESHOLD", 0.005))
        self._exit_threshold = self._threshold * 0.5
        self._active = False
        self._silero = None
        self._engine_name = "energy"
        if engine in ("auto", "silero"):
            self._silero = self._try_load_silero()
            if self._silero is not None:
                self._engine_name = "silero"
        if self._silero is None and engine == "silero":
            logger.warning("silero-vad requested but unavailable — using energy VAD")

    def _try_load_silero(self):
        try:
            import onnxruntime as ort  # type: ignore[import-not-found]

            if not self._model_path.exists():
                logger.debug("silero model not found at %s — using energy VAD", self._model_path)
                return None
            session = ort.InferenceSession(
                str(self._model_path), providers=["CPUExecutionProvider"]
            )
            return SileroSession(session)
        except Exception as e:
            logger.debug("silero-vad unavailable (%s) — using energy VAD", e)
            return None

    @property
    def engine_name(self) -> str:
        return self._engine_name

    @property
    def silero_available(self) -> bool:
        return self._silero is not None

    def reset(self):
        if self._silero is not None:
            self._silero.reset()
        self._active = False

    def is_speech(self, frame_f32) -> bool:
        frame = np.asarray(frame_f32, dtype=np.float32)
        if self._silero is not None:
            try:
                prob = self._silero.prob_speech(frame)
                silero_thresh = float(getattr(config, "VAD_SILERO_THRESHOLD", 0.35))
                silero_exit = float(getattr(config, "VAD_SILERO_EXIT_THRESHOLD", 0.20))
                if prob >= silero_thresh:
                    self._active = True
                elif prob <= silero_exit:
                    self._active = False
                return self._active
            except Exception as e:
                logger.debug("silero inference failed (%s) — energy VAD", e)
        rms = float(np.sqrt(np.mean(frame ** 2))) if frame.size else 0.0
        if rms > self._threshold:
            self._active = True
        elif rms < self._exit_threshold:
            self._active = False
        return self._active


# ── Gated detector ─────────────────────────────────────────────────────


class GatedDetector:
    """
    Wake → VAD → ASR gating detector.

    Opens a single 16 kHz mono float32 InputStream; audio frames are pushed
    to a queue and processed on a worker thread. Utterances are segmented
    by VAD (speech onset → trailing silence) and transcribed in batch mode
    on demand — the mic is never continuously streamed to an ASR backend.

    Duck-type compatible with ``BaseSpeechDetector`` (start/stop/
    set_state_callback/transcript_queue) so the controller can treat it as
    a drop-in replacement. ``wake_handled`` tells the controller that this
    detector already enforced the wake-word gate (commands arriving here
    must not be re-gated against the wake word text).
    """

    def __init__(self, batch_backends: list[str] | None = None):
        from modules.stt import transcript_queue  # local import avoids cycles

        self.transcript_queue = transcript_queue
        self._running = False
        self._state_callback = None

        if batch_backends is None:
            from modules.stt_backends import STTRegistry

            backend = str(getattr(config, "STT_BACKEND", "sapi5"))
            self._batch_backends = [backend] if STTRegistry.get(backend) else []
        else:
            self._batch_backends = list(batch_backends)

        self._stream = None
        self._frame_q: queue.Queue = queue.Queue(maxsize=256)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._engine: VadEngine | None = None
        self._speaker_executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="speaker-id",
        )
        self._wake_probe_audio: np.ndarray | None = None

        self._diagnostics_enabled = bool(
            getattr(config, "VOICE_DIAGNOSTICS_ENABLED", False)
        )
        self._callback_duration_ms_total = 0.0
        self._callback_count = 0
        self._callback_duration_ms_max = 0.0
        self._vad_duration_ms_total = 0.0
        self._vad_count = 0
        self._vad_duration_ms_max = 0.0
        self._queue_drops = 0
        self._queue_depth_max = 0
        self._speech_onset_mono: float | None = None
        self._speech_onset_to_transcript_ms: float | None = None

        # State machine (mutated only on the worker thread)
        self.wake_handled = False
        self._wake_required = False
        self._armed = False
        self._armed_until = 0.0
        self._buf: list[np.ndarray] = []
        self._in_speech = False
        self._silence = 0
        self._too_long = False

        self._active_window = float(getattr(config, "STT_ACTIVE_LISTENING_TIMEOUT", 300))
        self._probe_max_frames = max(1, int(getattr(config, "STT_WAKE_PROBE_MS", 1500) // _BLOCK_MS))
        self._min_frames = max(1, int(getattr(config, "STT_MIN_UTTERANCE_MS", 350) // _BLOCK_MS))
        self._tail_frames = max(1, int(getattr(config, "STT_VAD_TAIL_FRAMES", 10)))
        self._wake_words = [
            w.strip().lower() for w in getattr(config, "STT_WAKE_WORDS", []) if w.strip()
        ]
        # Frames just before speech onset, prepended so the first phoneme isn't clipped
        self._preroll: collections.deque = collections.deque(
            maxlen=max(0, int(getattr(config, "STT_PREROLL_FRAMES", 6)))
        )
        self._wake_backend = str(getattr(config, "STT_WAKE_BACKEND", "") or "").strip()

    def update_wake_words(self) -> None:
        """Atomically replace the wake-word snapshot after settings change."""
        self._wake_words = [
            word.strip().lower()
            for word in getattr(config, "STT_WAKE_WORDS", [])
            if isinstance(word, str) and word.strip()
        ]

    # ── Availability ──

    @property
    def is_running(self) -> bool:
        return self._running

    def available(self) -> bool:
        """True if the gate can run (a batch ASR backend is usable)."""
        return bool(self._batch_backends)

    # ── Lifecycle ──

    def set_state_callback(self, cb):
        self._state_callback = cb

    def get_diagnostics(self) -> dict:
        """Return opt-in low-overhead voice pipeline counters."""
        callback_avg = (
            self._callback_duration_ms_total / self._callback_count
            if self._callback_count
            else 0.0
        )
        vad_avg = (
            self._vad_duration_ms_total / self._vad_count
            if self._vad_count
            else 0.0
        )
        return {
            "enabled": self._diagnostics_enabled,
            "callback_count": self._callback_count,
            "callback_duration_ms_avg": callback_avg,
            "callback_duration_ms_max": self._callback_duration_ms_max,
            "vad_count": self._vad_count,
            "vad_duration_ms_avg": vad_avg,
            "vad_duration_ms_max": self._vad_duration_ms_max,
            "queue_depth_max": self._queue_depth_max,
            "queue_drops": self._queue_drops,
            "speech_onset_to_transcript_ms": self._speech_onset_to_transcript_ms,
        }

    def reset_diagnostics(self) -> None:
        self._callback_duration_ms_total = 0.0
        self._callback_count = 0
        self._callback_duration_ms_max = 0.0
        self._vad_duration_ms_total = 0.0
        self._vad_count = 0
        self._vad_duration_ms_max = 0.0
        self._queue_drops = 0
        self._queue_depth_max = 0
        self._speech_onset_mono = None
        self._speech_onset_to_transcript_ms = None

    def start(self) -> bool:
        if not self._batch_backends:
            logger.warning("VAD gate: no batch STT backend available — not starting")
            return False

        import sounddevice as sd  # local import keeps module import light

        try:
            try:
                default_hostapi = getattr(
                    getattr(sd, "default", None),
                    "hostapi",
                    None,
                )
                hostapi_info = (
                    sd.query_hostapis(default_hostapi)
                    if default_hostapi is not None
                    else None
                )
                if hostapi_info:
                    logger.info(
                        "VAD gate PortAudio host API: %s",
                        hostapi_info.get("name", "unknown"),
                    )
            except Exception as e:
                logger.debug("Could not inspect sounddevice host API: %s", e)
            devices = sd.query_devices()
            has_input = any(
                d.get("max_input_channels", 0) > 0 for d in devices if isinstance(d, dict)
            )
            if not has_input:
                logger.warning("No microphone input devices found — chat-only mode")
                return False
        except Exception as e:
            logger.warning("VAD gate: mic check failed (%s)", e)
            return False

        self._engine = VadEngine()
        self._stop.clear()
        self._frame_q = queue.Queue(maxsize=256)

        try:
            self._stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=BLOCK,
                callback=self._audio_callback,
            )
            self._stream.start()
        except Exception as e:
            logger.warning("VAD gate: could not open mic stream (%s)", e)
            self._stream = None
            return False

        self._wake_required = bool(state.wake_word_required)
        self._armed = not self._wake_required
        self.wake_handled = True  # Gated pipeline owns wake gate management
        self._buf = []
        self._in_speech = False
        self._silence = 0
        self._too_long = False

        state.on_change("wake_word_required", self._on_wake_required_change)

        self._thread = threading.Thread(target=self._worker, daemon=True, name="vad-gate")
        self._thread.start()
        self._running = True
        logger.info(
            "VAD gate active (engine=%s, wake_required=%s, batch=%s)",
            self._engine.engine_name, self._wake_required, self._batch_backends,
        )
        self._emit_state("SLEEPING" if self._wake_required else "LISTENING")
        return True

    def _on_wake_required_change(self, prop, new_value):
        req = bool(new_value)
        self._wake_required = req
        if not req:
            self._armed = True
        else:
            self._armed = False
            self._wake_probe_audio = None
        self.wake_handled = req
        self._emit_state("SLEEPING" if req else "LISTENING")

    def stop(self):
        self._running = False
        self._stop.set()
        self._speaker_executor.shutdown(wait=False, cancel_futures=True)
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception as e:
                logger.debug("VAD gate stream stop error: %s", e)
            self._stream = None
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        self._emit_state("SLEEPING")

    def _audio_callback(self, indata, frames, time_info, status):
        started = time.perf_counter() if self._diagnostics_enabled else 0.0
        if status:
            logger.debug("VAD gate audio status: %s", status)
        try:
            raw = np.array(indata[:, 0], dtype=np.float32)
            gain_db = float(getattr(config, "MIC_INPUT_GAIN_DB", 6.0))
            if gain_db != 0.0:
                gain_multiplier = 10.0 ** (gain_db / 20.0)
                raw = np.clip(raw * gain_multiplier, -1.0, 1.0)
            self._frame_q.put_nowait(raw)
            if self._diagnostics_enabled:
                depth = self._frame_q.qsize()
                self._queue_depth_max = max(self._queue_depth_max, depth)
        except queue.Full:
            if self._diagnostics_enabled:
                self._queue_drops += 1
        finally:
            if self._diagnostics_enabled:
                elapsed = (time.perf_counter() - started) * 1000.0
                self._callback_duration_ms_total += elapsed
                self._callback_count += 1
                self._callback_duration_ms_max = max(
                    self._callback_duration_ms_max,
                    elapsed,
                )

    def _worker(self):
        try:
            while not self._stop.is_set():
                try:
                    chunk = self._frame_q.get(timeout=0.1)
                except queue.Empty:
                    self._tick_timeouts()
                    continue
                try:
                    vad_started = (
                        time.perf_counter()
                        if self._diagnostics_enabled
                        else 0.0
                    )
                    speech = self._engine.is_speech(chunk)  # type: ignore[union-attr]
                    if self._diagnostics_enabled:
                        elapsed = (time.perf_counter() - vad_started) * 1000.0
                        self._vad_duration_ms_total += elapsed
                        self._vad_count += 1
                        self._vad_duration_ms_max = max(
                            self._vad_duration_ms_max,
                            elapsed,
                        )
                except Exception as e:
                    logger.debug("VAD gate engine error: %s", e)
                    speech = False
                self._advance(speech, chunk)
        except Exception:
            logger.exception("VAD gate worker crashed")

    def _tick_timeouts(self):
        """Armed-window expiry while idle (wake mode only)."""
        if (
            self._wake_required and self._armed
            and not self._in_speech and not self._buf
            and time.time() > self._armed_until
        ):
            self._armed = False
            self._wake_probe_audio = None
            self._emit_state("SLEEPING")

    def _advance(self, speech: bool, chunk):
        """Incremental state machine fed with one VAD verdict per frame."""
        current_wake_req = bool(state.wake_word_required)
        if current_wake_req != self._wake_required:
            self._on_wake_required_change("wake_word_required", current_wake_req)

        self._tick_timeouts()

        if speech:
            self._silence = 0
            if not self._in_speech:
                self._in_speech = True
                if self._diagnostics_enabled and self._speech_onset_mono is None:
                    self._speech_onset_mono = time.perf_counter()
                if not self._wake_required or self._armed:
                    self._emit_state("LISTENING")
                # Recover the quiet frames just before the VAD triggered
                if self._preroll:
                    self._buf = list(self._preroll)
                    self._preroll.clear()
            self._buf.append(chunk)
            if self._wake_required and not self._armed and len(self._buf) > self._probe_max_frames:
                self._too_long = True
        else:
            if self._in_speech:
                self._silence += 1
                # Keep pause audio so SAPI hears natural gaps and a trailing silence
                self._buf.append(chunk)
                if self._silence >= self._tail_frames:
                    was_command = self._finalize_utterance()
                    self._speech_onset_mono = None
                    self._buf = []
                    self._in_speech = False
                    self._silence = 0
                    self._too_long = False
                    # Keep conversational follow-up window active after a real command
                    if self._wake_required and self._armed and was_command:
                        followup = float(getattr(config, "STT_FOLLOWUP_WINDOW_SECONDS", 25))
                        self._armed = True
                        self._armed_until = time.time() + followup
                        self._emit_state("LISTENING")
            else:
                self._buf = []
                self._preroll.append(chunk)

    def _finalize_utterance(self) -> bool:
        """Handle one complete spoken utterance.

        Returns True when the utterance was a command (wake+command or an
        armed/always-listening command), so the caller can end an armed
        window in wake mode. Wake probes that merely arm the detector
        return False — the armed window stays open until it times out.
        """
        if not self._buf:
            return False
        audio = np.concatenate(self._buf)
        # 32 ms VAD blocks of actual speech (trailing silence padding excluded)
        blocks = max(0, len(self._buf) - self._silence)

        if state.muted or state.tts_speaking:
            return False  # never transcribe our own TTS playback or muted mic
        if blocks < self._min_frames:
            return False  # too short to be meaningful speech

        if self._wake_required and not self._armed:
            if self._too_long or blocks > self._probe_max_frames:
                return False  # too long to be a wake word
            # HUD lights up while the wake probe is being transcribed
            self._emit_state("LISTENING")
            text = self._transcribe(audio, kind="wake")
            self._record_transcript_latency()
            matched, word = self._match_wake(text)
            if not matched:
                self._emit_state("SLEEPING")  # not a wake word — back to sleep
                return False
            remaining = self._strip_wake(text, word)
            if remaining:
                # "hey agent open notepad" — deliver the command directly and arm for follow-up window
                logger.info("VAD gate: wake + command in one utterance")
                followup = float(getattr(config, "STT_FOLLOWUP_WINDOW_SECONDS", 25))
                self._armed = True
                self._armed_until = time.time() + followup
                self._emit_state("LISTENING")
                speaker_future = self._start_speaker_identification(audio)
                self._push(remaining, speaker_future)
                return True
            self._wake_probe_audio = audio.copy()
            self._armed = True
            self._armed_until = time.time() + self._active_window
            self._emit_state("LISTENING")
            return False

        # Armed or always-listening — this is a command utterance
        speaker_audio = audio
        if self._wake_probe_audio is not None:
            speaker_audio = np.concatenate((self._wake_probe_audio, audio))
        speaker_future = self._start_speaker_identification(speaker_audio)
        text = self._transcribe(audio)
        self._record_transcript_latency()
        if text and text.strip():
            logger.debug('VAD gate transcript: "%s"', text[:80])
            if self._is_dismissal(text):
                self._armed = False
                self._wake_probe_audio = None
                self._emit_state("SLEEPING")
            else:
                followup = float(getattr(config, "STT_FOLLOWUP_WINDOW_SECONDS", 25))
                self._armed = True
                self._armed_until = time.time() + followup
            self._push(text, speaker_future)
            return True
        return False

    def _record_transcript_latency(self) -> None:
        if not self._diagnostics_enabled:
            return
        if self._speech_onset_mono is not None:
            elapsed = (time.perf_counter() - self._speech_onset_mono) * 1000.0
            self._speech_onset_to_transcript_ms = elapsed

    def _start_speaker_identification(self, audio: np.ndarray) -> Future | None:
        try:
            from modules.speaker_id import get_store

            store = get_store()
            if not store.has_profiles():
                return None
            return self._speaker_executor.submit(store.identify, np.asarray(audio).copy())
        except Exception as exc:
            logger.exception("Could not start speaker identification")
            failed: Future = Future()
            failed.set_exception(exc)
            return failed

    def _push(self, text: str, speaker_future: Future | None = None):
        payload = (
            VoiceRequest(uuid.uuid4().hex, text, speaker_future)
            if speaker_future is not None
            else text
        )
        try:
            self.transcript_queue.put_nowait(payload)
        except queue.Full:
            if self._diagnostics_enabled:
                self._queue_drops += 1

    def _transcribe(self, audio_f32, kind: str = "command") -> str:
        if not self._batch_backends:
            return ""
        audio = np.asarray(audio_f32, dtype=np.float32)
        if bool(getattr(config, "STT_NORMALIZE_AUDIO", True)) and audio.size > 0:
            peak = float(np.max(np.abs(audio)))
            if peak > 0.003:
                max_gain = float(getattr(config, "STT_MAX_GAIN", 6.0))
                gain = min(0.85 / peak, max_gain)
                audio = audio * gain
        started = time.perf_counter()
        try:
            from modules.stt_backends import STTRegistry

            backend = self._batch_backends[0]
            result = STTRegistry.transcribe(audio, backend=backend)
            elapsed = time.perf_counter() - started
            text = str(result.text or "").strip() if result.success else ""
            wav_name = self._save_debug_wav(audio, kind, text)
            if result.success:
                logger.info(
                    'heard [%s]: "%s" (%s, %.2fs asr, %.2fs audio, peak %.2f)%s',
                    kind,
                    text,
                    backend,
                    elapsed,
                    audio.size / SAMPLE_RATE,
                    float(np.max(np.abs(audio))) if audio.size else 0.0,
                    f" -> {wav_name}" if wav_name else "",
                )
                return text
            logger.warning("SAPI5 STT failed: %s", result.error)
        except Exception as e:
            logger.warning("VAD gate SAPI5 transcription failed: %s", e)
        return ""

    def _save_debug_wav(self, audio, kind: str, text: str) -> str:
        """Save the exact audio sent to ASR (last N kept). Returns file name or ''."""
        if not bool(getattr(config, "VOICE_DEBUG_SAVE_WAV", True)):
            return ""
        try:
            import wave

            out_dir = Path(
                getattr(config, "VOICE_DEBUG_DIR", "")
                or Path(getattr(config, "SCREENSHOT_DIR", ".")) / "voice_debug"
            )
            out_dir.mkdir(parents=True, exist_ok=True)
            slug = re.sub(r"[^a-z0-9]+", "_", (text or "empty").lower()).strip("_")[:30] or "empty"
            name = f"{time.strftime('%H%M%S')}_{int(time.time() * 1000) % 1000:03d}_{kind}_{slug}.wav"
            pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2")
            with wave.open(str(out_dir / name), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(SAMPLE_RATE)
                w.writeframes(pcm.tobytes())
            keep = int(getattr(config, "VOICE_DEBUG_KEEP", 30))
            files = sorted(out_dir.glob("*.wav"), key=lambda p: p.stat().st_mtime)
            for old in files[:-keep] if keep > 0 else []:
                with contextlib.suppress(OSError):
                    old.unlink()
            return name
        except Exception as e:
            logger.debug("debug wav save failed: %s", e)
            return ""

    # ── Wake-word matching (mirrors controller _poll_vad logic) ──

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"[^\w\s]", "", text.lower()).strip()

    @staticmethod
    def _phonetic_normalize(text: str) -> str:
        s = re.sub(r"[^\w\s]", "", text.lower()).strip()
        # Collapse ph -> f, ff -> f, multiple vowels
        return s.replace("ph", "f").replace("ff", "f")

    def _match_wake(self, text: str):
        """Return (matched, wake_word) using phonetic and bidirectional substring match."""
        clean = self._normalize(text)
        phonetic_clean = self._phonetic_normalize(text)
        if not clean:
            return False, None
        for wake_word in self._wake_words:
            norm_wake = self._normalize(wake_word)
            phonetic_wake = self._phonetic_normalize(wake_word)
            if norm_wake in clean or clean in norm_wake:
                return True, wake_word
            if phonetic_wake in phonetic_clean or phonetic_clean in phonetic_wake:
                return True, wake_word
        return False, None

    DISMISSAL_PHRASES = {
        "bye", "goodbye", "good bye", "that is all", "thats all",
        "thank you", "thanks", "go to sleep", "sleep"
    }

    def _is_dismissal(self, text: str) -> bool:
        clean = self._normalize(text)
        return clean in self.DISMISSAL_PHRASES or any(
            clean.startswith(d) for d in ("bye", "goodbye", "thanks", "thank you")
        )

    def _strip_wake(self, text: str, matched: str | None) -> str:
        remaining = text
        if matched:
            escaped = re.escape(matched)
            pattern = rf"\b(?:hey\s+|hi\s+|hej\s+)?{escaped}[\s,.:;!?-]*"
            remaining = re.sub(pattern, "", remaining, flags=re.IGNORECASE).strip()
            remaining = re.sub(escaped, "", remaining, flags=re.IGNORECASE).strip()
            for variant in ("agent", "rafael", "raffael", "rafal", "era feo"):
                v_pat = rf"\b(?:hey\s+|hi\s+|hej\s+)?{variant}[\s,.:;!?-]*"
                remaining = re.sub(v_pat, "", remaining, flags=re.IGNORECASE).strip()
        remaining = re.sub(r"^[\s,.:;!?-]+", "", remaining)
        remaining = re.sub(r"^(?:hey|hi|hej)[\s,.:;!?-]+", "", remaining, flags=re.IGNORECASE)
        return remaining.strip()

    def _emit_state(self, new_state: str):
        if self._state_callback:
            try:
                self._state_callback(new_state)
            except Exception as e:
                logger.debug("VAD gate state callback error: %s", e)


# ====================================================================
# Mic-less replay harness — test the gate with WAV files
# ====================================================================
#
#   python -m modules.voice_pipeline path/to/audio.wav [--wake]
#
# Feeds a 16 kHz-ish WAV through the real VAD engine and the gate state
# machine without a microphone or an ASR backend. Transcription is
# stubbed so the wake/command *flow* can be exercised on any audio file
# (record a clip on a phone and drag it in). Use --wake to demo the
# wake-word flow: the first utterance is treated as the wake probe and
# arms the detector; later utterances are commands.
# ====================================================================


def _load_wav(path) -> tuple[np.ndarray, int]:
    """Load a WAV as mono float32 [-1, 1] resampled to SAMPLE_RATE."""
    import wave

    with wave.open(str(path), "rb") as w:
        sample_rate = w.getframerate()
        channels = w.getnchannels()
        raw = w.readframes(w.getnframes())
    data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    if sample_rate != SAMPLE_RATE:
        old = np.arange(len(data))
        new = np.linspace(0, len(data) - 1, int(len(data) * SAMPLE_RATE / sample_rate))
        data = np.interp(new, old, data).astype(np.float32)
    return data, len(data) / SAMPLE_RATE


def _replay_wav(path, wake_required: bool = False) -> list[str]:
    """Run the real VAD + gate over a WAV; return pushed transcripts.

    The transcribe step is stubbed (no ASR backend needed): the first
    utterance yields the wake word in wake mode, later ones a marker.
    """
    det = GatedDetector(batch_backends=[])
    det._wake_required = wake_required
    det._armed = not wake_required
    det.wake_handled = wake_required
    engine = VadEngine(engine="auto")

    seen = {"n": 0}

    def stub_transcribe(audio_f32) -> str:
        n = seen["n"]
        seen["n"] += 1
        if wake_required and n == 0:
            return "hey agent"  # probe utterance → arms the detector
        rms = float(np.sqrt(np.mean(np.asarray(audio_f32) ** 2)))
        return f"[utterance {n}: {len(audio_f32) / SAMPLE_RATE:.1f}s rms={rms:.3f}]"

    det._transcribe = stub_transcribe
    states: list[str] = []
    det.set_state_callback(states.append)

    data, duration = _load_wav(path)
    speech_blocks = 0
    total_blocks = len(range(0, len(data) - BLOCK + 1, BLOCK))
    for start in range(0, len(data) - BLOCK + 1, BLOCK):
        block = data[start : start + BLOCK]
        is_speech = engine.is_speech(block)
        speech_blocks += int(is_speech)
        det._advance(is_speech, block)
    # Flush the final utterance: the WAV rarely ends in tail silence, so
    # replay enough quiet blocks for the gate to finalize what's buffered.
    for _ in range(det._tail_frames + 1):
        det._advance(False, SIL_BLOCK)
        total_blocks += 1
    det._tick_timeouts()

    out = list(det.transcript_queue.queue)
    print(f"engine={engine.engine_name} duration={duration:.1f}s "
          f"speech={100 * speech_blocks / max(1, total_blocks):.0f}% "
          f"mode={'wake' if wake_required else 'listen'} states={states}")
    for i, text in enumerate(out):
        print(f"  [{i}] {text}")
    return out


if __name__ == "__main__":
    import argparse
    import sys

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(
        description="Replay a WAV through the VAD gate (no mic, no ASR)."
    )
    parser.add_argument("wav", help="16-bit PCM .wav file to replay")
    parser.add_argument(
        "--wake", action="store_true", help="demo wake-word flow (first utterance arms)"
    )
    args = parser.parse_args()
    if not Path(args.wav).exists():
        print(f"error: no such file: {args.wav}", file=sys.stderr)
        sys.exit(1)
    _replay_wav(args.wav, wake_required=args.wake)
