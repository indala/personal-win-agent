import os
import sys
import threading
import types
from pathlib import Path


def test_tool_audit_passes_without_initialized_mcp(monkeypatch):
    from orchestrator.tool_audit import audit_tool_registry

    monkeypatch.setenv("RAPHAEL_EAGER_TOOLS", "0")
    warnings = audit_tool_registry()
    assert not [warning for warning in warnings if "mcp_mws_list_servers" in warning]


def test_reload_offloads_worker_from_calling_thread(monkeypatch):
    from controller.raphael_controller import RaphaelController

    controller = types.SimpleNamespace()
    controller._is_processing = lambda: False
    controller._reload_lock = threading.Lock()
    controller._reload_in_progress = False
    controller._reload_debouncer = types.SimpleNamespace(claim=lambda: True)

    captured = {}

    def fake_thread(*args, **kwargs):
        captured["target"] = kwargs.get("target")
        captured["name"] = kwargs.get("name")
        return types.SimpleNamespace(start=lambda: None)

    monkeypatch.setattr(threading, "Thread", fake_thread)
    RaphaelController._on_reload(controller)

    assert captured["name"] == "raphael-reload"
    assert captured["target"] is not None


def test_phase2_starts_audio_detection_off_ui_thread(monkeypatch):
    from controller.raphael_controller import RaphaelController

    controller = types.SimpleNamespace()
    controller._init_phase3 = lambda: None
    controller.ui = types.SimpleNamespace(update_splash=lambda *_args: None)
    controller.signals = types.SimpleNamespace(audio_state_ready=types.SimpleNamespace(emit=lambda *_args: None))
    captured = {}
    monkeypatch.setattr(
        threading.Thread,
        "start",
        lambda thread, *_args, **_kwargs: captured.setdefault("started", True),
    )

    RaphaelController._init_phase2(controller)
    assert captured["started"]


def test_settings_endpoint_test_uses_qthread(monkeypatch):
    from ui.settings_dialog import _EndpointTestWorker

    data = {"base_url": "http://localhost", "api_key": "", "text_model": "test"}
    calls = []
    monkeypatch.setattr(
        "orchestrator.health_check.ping_endpoint",
        lambda **kwargs: calls.append(kwargs) or types.SimpleNamespace(ok=True, latency_ms=1),
    )
    worker = _EndpointTestWorker(data)
    assert worker.isRunning() is False
    worker.run()
    assert len(calls) == 1


def test_mws_schema_cache_round_trip_and_invalidation(tmp_path):
    from orchestrator.mcp.mcp_tools import (
        invalidate_mws_tool_schema_cache,
        load_mws_tool_schema_cache,
        save_mws_tool_schema_cache,
    )

    cache_path = tmp_path / "mws.json"
    schemas = [{"type": "function", "function": {"name": "mcp_mws_test", "description": "test"}}]
    invalidate_mws_tool_schema_cache(cache_path)
    assert load_mws_tool_schema_cache(cache_path) == []
    save_mws_tool_schema_cache(schemas, cache_path)
    assert load_mws_tool_schema_cache(cache_path) == schemas
    invalidate_mws_tool_schema_cache(cache_path)
    assert not cache_path.exists()
    assert load_mws_tool_schema_cache(cache_path) == []


def test_win32_job_noop_off_windows(monkeypatch):
    from orchestrator import win32_job

    monkeypatch.setattr(win32_job.sys, "platform", "linux")
    job = win32_job.assign_process_to_job(1234)
    assert job.active is False


def test_win32_job_assignment_helper_handles_windows(monkeypatch):
    from orchestrator import win32_job

    monkeypatch.setattr(win32_job.sys, "platform", "win32")
    seen = []

    def mock_assign(self, pid):
        seen.append(pid)
        self.active = True
        return True

    monkeypatch.setattr(win32_job.Win32Job, "assign_pid", mock_assign)
    job = win32_job.assign_process_to_job(4321)
    assert job.active
    assert seen == [4321]
