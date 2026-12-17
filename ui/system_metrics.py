"""
System metrics monitor for the Raphael HUD.

Sampling is asynchronous and never uses repeated command-line process polling.
GPU and temperature values are explicit ``None`` when unavailable.
"""

import logging
import threading
import time
from collections.abc import Callable

import psutil

logger = logging.getLogger(__name__)


class WindowsPdhGpuSampler:
    """Persistent Windows PDH query for GPU engine utilization."""

    COUNTER_PATH = r"\GPU Engine(*)\Utilization Percentage"

    def __init__(self):
        self._query = None
        self._counter = None
        self._win32pdh = None
        try:
            import win32pdh

            self._win32pdh = win32pdh
            self._query = win32pdh.OpenQuery(None, 0)
            self._counter = win32pdh.AddCounter(
                self._query,
                self.COUNTER_PATH,
                0,
            )
            win32pdh.CollectQueryData(self._query)
        except Exception as exc:
            logger.debug("PDH GPU counter unavailable: %s", exc)
            self.close()

    @property
    def available(self) -> bool:
        return self._query is not None and self._counter is not None

    def sample(self) -> float | None:
        if not self.available:
            return None
        try:
            self._win32pdh.CollectQueryData(self._query)
            values = self._win32pdh.GetFormattedCounterArray(
                self._counter,
                self._win32pdh.PDH_FMT_DOUBLE,
            )
            numeric = []
            for item in values:
                try:
                    value = float(item[1])
                except (TypeError, ValueError, IndexError):
                    continue
                if 0.0 <= value <= 100.0:
                    numeric.append(value)
            if not numeric:
                return None

            # Engine instances represent separate GPU engines and can sum beyond
            # 100%. Report the busiest engine instance as a bounded 0-100 aggregate.
            return round(max(numeric), 1)
        except Exception as exc:
            logger.debug("PDH GPU sample unavailable: %s", exc)
            return None

    def close(self) -> None:
        if self._query is not None and self._win32pdh is not None:
            try:
                self._win32pdh.CloseQuery(self._query)
            except Exception:
                pass
        self._query = None
        self._counter = None


class SystemMonitor(threading.Thread):
    """Background system metrics sampler with separate fast and slow cadences."""

    def __init__(self, interval_ms: float = 1500, slow_interval_ms: float = 10000):
        super().__init__(daemon=True)
        self.interval = max(0.05, interval_ms / 1000.0)
        self.slow_interval = max(self.interval, slow_interval_ms / 1000.0)
        self._lock = threading.Lock()
        self._running = True
        self._stop_event = threading.Event()
        self._refresh_event = threading.Event()

        self.cpu_percent = 0.0
        self.mem_percent = 0.0
        self.net_speed = 0.0
        self.gpu_percent: float | None = None
        self.cpu_temp: float | None = None
        self.gpu_temp: float | None = None

        self._last_net = 0
        self._last_net_time = time.time()
        self._gpu_sampler: WindowsPdhGpuSampler | None = None
        self._speaker = None
        self._speaker_volume = None

        self._on_update: Callable[
            [float, float, float, float | None, float | None],
            object,
        ] | None = None
        self._on_audio_update: Callable[[int, bool], object] | None = None

        self.spk_vol = 100
        self.spk_muted = False

    def set_callback(
        self,
        cb: Callable[[float, float, float, float | None, float | None], object],
    ) -> None:
        self._on_update = cb

    def set_audio_callback(self, cb: Callable[[int, bool], object]) -> None:
        self._on_audio_update = cb

    def refresh(self) -> None:
        self._refresh_event.set()

    def stop(self) -> None:
        self._running = False
        self._stop_event.set()

    def read(self) -> dict:
        with self._lock:
            return {
                "cpu": self.cpu_percent,
                "mem": self.mem_percent,
                "net": self.net_speed,
                "gpu": self.gpu_percent,
                "temp": self.cpu_temp,
                "gpu_temp": self.gpu_temp,
                "speaker_volume": self.spk_vol,
                "speaker_muted": self.spk_muted,
            }

    def _poll_gpu(self) -> float | None:
        if self._gpu_sampler is None:
            self._gpu_sampler = WindowsPdhGpuSampler()
        return self._gpu_sampler.sample()

    def _poll_gpu_temp(self) -> float | None:
        return None

    def _poll_temp(self) -> float | None:
        sensors_temps = getattr(psutil, "sensors_temperatures", None)
        if callable(sensors_temps):
            try:
                readings = sensors_temps()
                for entries in readings.values():
                    if entries:
                        value = float(entries[0].current)
                        if 0.0 <= value <= 150.0:
                            return value
            except Exception:
                pass
        return None

    def _poll_speaker(self) -> tuple[int, bool]:
        if self._speaker is None or self._speaker_volume is None:
            try:
                from pycaw.pycaw import AudioUtilities

                self._speaker = AudioUtilities.GetSpeakers()
                self._speaker_volume = self._speaker.EndpointVolume
            except Exception:
                self._speaker = None
                self._speaker_volume = None
                return self.spk_vol, self.spk_muted

        try:
            pct = round(self._speaker_volume.GetMasterVolumeLevelScalar() * 100)
            muted = bool(self._speaker_volume.GetMute())
            return max(0, min(100, pct)), muted
        except Exception:
            self._speaker = None
            self._speaker_volume = None
            return self.spk_vol, self.spk_muted

    def run(self):
        com_initialized = False
        try:
            try:
                import comtypes

                comtypes.CoInitialize()
                com_initialized = True
            except Exception:
                com_initialized = False

            psutil.cpu_percent(interval=None)
            try:
                self._last_net = psutil.net_io_counters().bytes_recv
            except Exception:
                self._last_net = 0
            self._last_net_time = time.time()

            last_slow_poll = 0.0
            last_audio_poll = 0.0
            while self._running:
                now = time.monotonic()
                cpu = psutil.cpu_percent(interval=None)
                mem = psutil.virtual_memory().percent

                net_now = time.time()
                try:
                    net_bytes = psutil.net_io_counters().bytes_recv
                except Exception:
                    net_bytes = self._last_net
                elapsed = net_now - self._last_net_time
                net_speed = (
                    (net_bytes - self._last_net) / elapsed / 1024
                    if elapsed > 0
                    else 0.0
                )
                self._last_net = net_bytes
                self._last_net_time = net_now

                if now - last_slow_poll >= self.slow_interval:
                    gpu = self._poll_gpu()
                    cpu_temp = self._poll_temp()
                    gpu_temp = self._poll_gpu_temp()
                    last_slow_poll = now
                else:
                    gpu = self.gpu_percent
                    cpu_temp = self.cpu_temp
                    gpu_temp = self.gpu_temp

                if now - last_audio_poll >= self.slow_interval:
                    spk_vol, spk_muted = self._poll_speaker()
                    last_audio_poll = now
                else:
                    spk_vol, spk_muted = self.spk_vol, self.spk_muted

                with self._lock:
                    self.cpu_percent = cpu
                    self.mem_percent = mem
                    self.net_speed = net_speed
                    self.gpu_percent = gpu
                    self.cpu_temp = cpu_temp
                    self.gpu_temp = gpu_temp
                    self.spk_vol = spk_vol
                    self.spk_muted = spk_muted

                if self._on_update:
                    self._on_update(cpu, mem, net_speed, gpu, cpu_temp)
                if self._on_audio_update:
                    self._on_audio_update(spk_vol, spk_muted)

                deadline = time.monotonic() + self.interval
                while time.monotonic() < deadline:
                    if self._stop_event.is_set():
                        break
                    if self._refresh_event.is_set():
                        self._refresh_event.clear()
                        break
                    self._stop_event.wait(0.05)
        finally:
            if self._gpu_sampler is not None:
                self._gpu_sampler.close()
            self._speaker = None
            self._speaker_volume = None
            if com_initialized:
                try:
                    import comtypes

                    comtypes.CoUninitialize()
                except Exception:
                    pass
