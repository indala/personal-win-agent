"""Request/response process boundary for native Windows SAPI recognition."""

import logging
import multiprocessing
import queue
import threading
import time
import uuid

from .base import STTResult
from orchestrator.win32_job import assign_process_to_job

logger = logging.getLogger(__name__)

_REQUEST_TIMEOUT_SECONDS = 15.0


def _sapi_worker(requests, responses):
    """Keep SAPI and its COM references in a child process."""
    from .windows_sapi import _probe_sapi, _transcribe_in_process

    while True:
        request = requests.get()
        if request is None:
            return
        request_id, operation, audio = request
        try:
            result = _probe_sapi() if operation == "health" else _transcribe_in_process(audio)
        except Exception as e:
            logger.exception("SAPI worker request failed")
            result = (
                (False, str(e))
                if operation == "health"
                else STTResult(success=False, backend="sapi5", error=str(e))
            )
        responses.put((request_id, result))


class IsolatedSTTRunner:
    """Serialize SAPI5 health/transcription requests to a restartable worker."""

    def __init__(self):
        self._process = None
        self._requests = None
        self._responses = None
        self._lock = threading.Lock()
        self._job = None

    def health(self) -> tuple[bool, str]:
        result = self._request("health", None)
        return bool(result.success), result.error

    def transcribe(self, audio_f32) -> STTResult:
        return self._request("transcribe", audio_f32)

    def _request(self, operation: str, audio) -> STTResult:
        with self._lock:
            try:
                self._ensure_worker()
                request_id = uuid.uuid4().hex
                self._requests.put((request_id, operation, audio))
                deadline = time.monotonic() + _REQUEST_TIMEOUT_SECONDS
                while time.monotonic() < deadline:
                    try:
                        response_id, result = self._responses.get(timeout=0.1)
                    except queue.Empty:
                        if not self._process.is_alive():
                            self._discard_worker()
                            return self._failed("SAPI worker exited unexpectedly")
                        continue
                    if response_id == request_id:
                        if operation == "health":
                            available, error = result
                            return STTResult(
                                success=available,
                                backend="sapi5",
                                error=error,
                            )
                        return result
                self._discard_worker()
                return self._failed("SAPI worker timed out and was stopped")
            except Exception as e:
                self._discard_worker()
                return self._failed(str(e))

    def _ensure_worker(self):
        if self._process is not None and self._process.is_alive():
            return
        self._discard_worker()
        context = multiprocessing.get_context("spawn")
        self._requests = context.Queue()
        self._responses = context.Queue()
        self._process = context.Process(
            target=_sapi_worker,
            args=(self._requests, self._responses),
            name="raphael-sapi5-stt",
            daemon=True,
        )
        self._process.start()
        self._job = assign_process_to_job(int(self._process.pid))

    def _discard_worker(self):
        process, self._process = self._process, None
        job, self._job = self._job, None
        if process is not None and process.is_alive():
            process.terminate()
            process.join(timeout=2)
        elif process is not None:
            process.join(timeout=0.1)
        for channel_name in ("_requests", "_responses"):
            channel = getattr(self, channel_name)
            setattr(self, channel_name, None)
            if channel is not None:
                channel.close()
        if job is not None:
            job.close()

    @staticmethod
    def _failed(error: str) -> STTResult:
        return STTResult(success=False, backend="sapi5", error=error)

    def close(self):
        with self._lock:
            if self._process is not None and self._process.is_alive():
                self._requests.put(None)
                self._process.join(timeout=2)
            self._discard_worker()
