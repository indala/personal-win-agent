import os
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _endpoint(name, *, tts_model="", stt_model=""):
    return SimpleNamespace(
        name=name,
        base_url=f"https://{name}.example/v1",
        tts_model=tts_model,
        stt_model=stt_model,
    )


def test_priority_tab_collects_tts_and_stt_orders(qapp, monkeypatch):
    import config
    import ui.settings_dialog as settings_dialog

    monkeypatch.setattr(config, "TTS_ORDER", ["endpoint:voice"])
    monkeypatch.setattr(config, "STT_PREFERRED_BACKENDS", ["endpoint:speech"])
    tab = settings_dialog.PriorityTab()
    tab.refresh(
        ["chat"],
        endpoints=[
            _endpoint("voice", tts_model="tts-v1"),
            _endpoint("speech", stt_model="whisper-v1"),
        ],
    )

    collected = tab.collect()

    assert collected["TEXT_PRIORITY"] == ["chat"]
    assert collected["VISION_PRIORITY"] == ["chat"]
    assert collected["TTS_ORDER"] == ["endpoint:voice", "sapi5"]
    assert collected["STT_PREFERRED_BACKENDS"] == ["endpoint:speech", "sapi5"]


def test_voice_tab_refresh_tracks_endpoint_and_priority_changes(qapp, monkeypatch):
    import config
    import orchestrator.endpoint_registry as endpoint_registry
    from ui.settings_dialog import VoiceTab

    monkeypatch.setattr(config, "TTS_BACKEND", "sapi5")
    monkeypatch.setattr(config, "STT_BACKEND", "sapi5")
    monkeypatch.setattr(endpoint_registry, "all", lambda: [])
    tab = VoiceTab()
    endpoints = [
        _endpoint("local", tts_model="tts-local", stt_model="asr-local"),
        _endpoint("cloud", tts_model="tts-cloud", stt_model="asr-cloud"),
    ]

    tab.refresh(
        endpoints=endpoints,
        tts_order=["endpoint:local", "sapi5", "endpoint:cloud"],
        stt_order=["endpoint:cloud", "endpoint:local", "sapi5"],
    )

    assert [tab._tts_backend.itemData(i) for i in range(tab._tts_backend.count())] == [
        "endpoint:local",
        "sapi5",
        "endpoint:cloud",
    ]
    assert tab._tts_backend.itemText(0).endswith("(Priority #1)")
    assert [tab._stt_backend.itemData(i) for i in range(tab._stt_backend.count())] == [
        "endpoint:cloud",
        "endpoint:local",
        "sapi5",
    ]
    assert tab._stt_backend.itemText(0).endswith("(Priority #1)")

    tab.refresh(
        endpoints=[endpoints[1]],
        tts_order=["sapi5", "endpoint:cloud"],
        stt_order=["sapi5", "endpoint:cloud"],
    )

    assert [tab._tts_backend.itemData(i) for i in range(tab._tts_backend.count())] == [
        "sapi5",
        "endpoint:cloud",
    ]
    assert [tab._stt_backend.itemData(i) for i in range(tab._stt_backend.count())] == [
        "sapi5",
        "endpoint:cloud",
    ]
    assert tab._tts_backend.itemText(0).endswith("(Priority #1)")
    assert tab._stt_backend.itemText(0).endswith("(Priority #1)")


def test_voice_tab_collect_does_not_override_priority_orders(qapp, monkeypatch):
    import orchestrator.endpoint_registry as endpoint_registry
    from ui.settings_dialog import VoiceTab

    monkeypatch.setattr(endpoint_registry, "all", lambda: [])
    collected = VoiceTab().collect()

    assert "TTS_ORDER" not in collected
    assert "STT_PREFERRED_BACKENDS" not in collected


def test_updater_targets_personal_win_agent():
    from orchestrator.updater import GITHUB_REPO

    assert GITHUB_REPO == "indala/personal-win-agent"


def test_endpoint_silence_guard_skips_http_request(monkeypatch):
    import modules.stt_backends.endpoint as endpoint_module

    backend = endpoint_module.EndpointSTTBackend(
        SimpleNamespace(
            name="quiet-asr",
            base_url="https://quiet.example/v1",
            stt_model="whisper-v1",
            api_key="",
        )
    )

    def unexpected_request(*_args, **_kwargs):
        raise AssertionError("silent audio must not make an HTTP request")

    monkeypatch.setattr(endpoint_module.requests, "post", unexpected_request)
    result = backend.transcribe(np.array([0.0003, -0.0003], dtype=np.float32))

    assert result.success
    assert result.text == ""
