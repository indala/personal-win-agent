import queue
import sys
import types

import numpy as np
import pytest

import config
from ui.hud_canvas import desired_animation_interval_ms
from ui.system_metrics import SystemMonitor, WindowsPdhGpuSampler


def test_pdh_gpu_sampler_normalizes_engine_instances_with_fake_win32pdh(monkeypatch):
    fake = types.ModuleType("win32pdh")
    fake.PDH_FMT_DOUBLE = 0x400
    fake.OpenQuery = lambda *_args: 1
    fake.AddCounter = lambda *_args: 2
    fake.CollectQueryData = lambda *_args: None
    fake.GetFormattedCounterArray = lambda *_args: [
        ("engine-a", 45.0),
        ("engine-b", 12.0),
        ("engine-c", 180.0),
    ]
    fake.CloseQuery = lambda *_args: None
    monkeypatch.setitem(sys.modules, "win32pdh", fake)

    sampler = WindowsPdhGpuSampler()

    assert sampler.available
    assert sampler.sample() == 45.0
    sampler.close()
    assert not sampler.available


def test_gpu_and_temperature_polling_report_unavailable_without_subprocess(monkeypatch):
    monitor = SystemMonitor()
    monkeypatch.setattr(monitor, "_gpu_sampler", types.SimpleNamespace(
        sample=lambda: None,
        close=lambda: None,
    ))
    monkeypatch.setattr(
        "psutil.sensors_temperatures",
        lambda: {},
        raising=False,
    )

    assert monitor._poll_gpu() is None
    assert monitor._poll_gpu_temp() is None
    assert monitor._poll_temp() is None


def test_main_window_metrics_signal_accepts_unavailable_sensors():
    from ui.main_window import MainWindow

    signatures = [
        bytes(MainWindow.staticMetaObject.method(index).methodSignature()).decode()
        for index in range(
            MainWindow.staticMetaObject.methodOffset(),
            MainWindow.staticMetaObject.methodCount(),
        )
    ]

    assert (
        "metrics_signal(double,double,double,PyQt_PyObject,PyQt_PyObject)"
        in signatures
    )


def test_monitor_stop_is_responsive_and_joinable():
    monitor = SystemMonitor(interval_ms=1500)
    monitor.start()
    monitor._running = True
    monitor.stop()

    assert monitor._stop_event.is_set()
    monitor.join(timeout=0.25)
    assert not monitor.is_alive()


def test_com_init_and_uninit_are_paired(monkeypatch):
    calls = []
    fake_comtypes = types.SimpleNamespace(
        CoInitialize=lambda: calls.append("init"),
        CoUninitialize=lambda: calls.append("uninit"),
    )
    monkeypatch.setitem(sys.modules, "comtypes", fake_comtypes)

    monitor = SystemMonitor()
    monitor._running = False
    monitor.run()

    assert calls == ["init", "uninit"]


def test_hud_animation_cadence_is_slow_when_idle_and_hidden():
    assert desired_animation_interval_ms("SPEAKING", True) == 16
    assert desired_animation_interval_ms("THINKING", True) == 16
    assert desired_animation_interval_ms("IDLE", True) == getattr(
        config,
        "HUD_IDLE_TIMER_MS",
        250,
    )
    assert desired_animation_interval_ms("SPEAKING", False) is None
