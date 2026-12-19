import sys
import threading
import types

import numpy as np


def test_sapi5_is_the_only_tts_backend_and_failure_has_no_fallback(monkeypatch):
    from modules import tts
    from modules.tts_registry import TTSBackend, TTSRegistry, TTSResult
    from orchestrator.runtime_state import state

    class FailingBackend(TTSBackend):
        @property
        def name(self):
            return "sapi5"

        def synthesize(self, _text, **_kwargs):
            return TTSResult(success=False, backend="sapi5", error="SAPI failed")

    monkeypatch.setattr(TTSRegistry, "_backends", {"sapi5": FailingBackend})
    monkeypatch.setattr(tts, "_backends_loaded", True)
    monkeypatch.setattr(state, "tts_enabled", True)
    monkeypatch.setattr(state, "audio_output_available", True)
    monkeypatch.setattr(tts, "_interrupted", threading.Event())
    monkeypatch.setattr(
        TTSRegistry,
        "discover_healthy",
        lambda: (_ for _ in ()).throw(AssertionError("fallback discovery ran")),
        raising=False,
    )

    assert TTSRegistry.list_backends() == ["sapi5"]
    assert not tts.speak("test", backend="sapi5")


def test_windows_sapi_stt_pairs_com_and_transcribes_mocked_audio(monkeypatch):
    from modules.stt_backends import STTRegistry
    from modules.stt_backends.windows_sapi import _transcribe_in_process

    calls = []

    class FakePhraseInfo:
        def GetText(self):
            return "mocked transcript"

    class FakeResult:
        PhraseInfo = FakePhraseInfo()

    class FakeGrammar:
        def DictationLoad(self):
            calls.append("dictation_load")

        def DictationSetState(self, state):
            calls.append(("dictation_state", state))

    class FakeContext:
        EventInterests = 0

        def CreateGrammar(self, _grammar_id):
            return FakeGrammar()

    class FakeRecognizer:
        def CreateRecoContext(self):
            self.context = FakeContext()
            return self.context

        @property
        def AudioInputStream(self):
            return None

        @AudioInputStream.setter
        def AudioInputStream(self, _stream):
            calls.append("audio_stream_attached")

    class FakeAudioFormat:
        Type = 0

    class FakeMemoryStream:
        Format = None

        def Write(self, pcm):
            calls.append(("pcm", pcm))

        def Seek(self, position, origin):
            calls.append(("seek", position, origin))

    class FakeClient:
        handler = None
        recognition_sent = False

        def Dispatch(self, name):
            if not isinstance(name, str):
                return name
            if name == "SAPI.SpInProcRecognizer":
                return FakeRecognizer()
            if name == "SAPI.SpAudioFormat":
                return FakeAudioFormat()
            if name == "SAPI.SpMemoryStream":
                return FakeMemoryStream()
            raise AssertionError(f"Unexpected SAPI dispatch: {name}")

        def DispatchWithEvents(self, context, event_class):
            self.handler = event_class()
            context.results = self.handler.results
            context.stream_ended = False
            return context

    client = FakeClient()

    def pump_messages():
        if (
            client.handler is not None
            and not client.recognition_sent
            and client.handler.results.empty()
        ):
            client.recognition_sent = True
            client.handler.OnRecognition(0, 0, 0, FakeResult())

    pythoncom = types.ModuleType("pythoncom")
    pythoncom.COINIT_APARTMENTTHREADED = 2
    pythoncom.CoInitializeEx = lambda _apartment: calls.append("initialize")
    pythoncom.CoUninitialize = lambda: calls.append("uninitialize")
    pythoncom.PumpWaitingMessages = pump_messages
    win32com_client = types.ModuleType("win32com.client")
    win32com_client.Dispatch = client.Dispatch
    win32com_client.DispatchWithEvents = client.DispatchWithEvents
    win32com = types.ModuleType("win32com")
    win32com.client = win32com_client
    monkeypatch.setitem(sys.modules, "pythoncom", pythoncom)
    monkeypatch.setitem(sys.modules, "win32com", win32com)
    monkeypatch.setitem(sys.modules, "win32com.client", win32com_client)

    assert STTRegistry.available_backends() == ["sapi5"]
    result = _transcribe_in_process(np.array([0.0, 0.5], dtype=np.float32))

    assert result.success
    assert result.text == "mocked transcript"
    assert calls.count("initialize") == calls.count("uninitialize") == 1
    assert "audio_stream_attached" in calls
    assert next(call[1] for call in calls if isinstance(call, tuple) and call[0] == "pcm")


def test_configured_audio_endpoints_are_explicit_choices_without_fallback(monkeypatch):
    from types import SimpleNamespace

    from modules.stt_backends import STTRegistry
    from modules.tts_registry import TTSRegistry

    endpoint = SimpleNamespace(
        name="local-api",
        base_url="http://localhost:9000/v1",
        api_key="",
        stt_model="whisper-1",
        tts_model="tts-1",
    )
    monkeypatch.setattr(
        "orchestrator.endpoint_registry.get",
        lambda name: endpoint if name == "local-api" else None,
    )
    monkeypatch.setattr(STTRegistry, "_instances", {})
    monkeypatch.setattr(TTSRegistry, "_backends", {"sapi5": TTSRegistry.get("sapi5")})

    stt = STTRegistry.get("endpoint:local-api")
    tts = TTSRegistry.create("endpoint:local-api")

    assert stt is not None and stt.name == "endpoint:local-api"
    assert tts is not None and tts.name == "endpoint:local-api"


def test_stt_routes_only_to_the_selected_endpoint(monkeypatch):
    from types import SimpleNamespace

    import config
    import modules.stt_backends.endpoint as stt_endpoint
    from modules.stt_backends import STTRegistry

    endpoint = SimpleNamespace(
        name="selected-asr",
        base_url="http://localhost:9000/v1",
        api_key="test-key",
        stt_model="whisper-custom",
    )
    requests_seen = []

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"text": "selected endpoint transcript"}

    def fake_post(url, **kwargs):
        requests_seen.append((url, kwargs))
        return FakeResponse()

    monkeypatch.setattr(
        "orchestrator.endpoint_registry.get",
        lambda name: endpoint if name == endpoint.name else None,
    )
    monkeypatch.setattr(config, "STT_BACKEND", "endpoint:selected-asr")
    monkeypatch.setattr(stt_endpoint.requests, "post", fake_post)
    monkeypatch.setattr(STTRegistry, "_instances", {})

    result = STTRegistry.transcribe(np.array([0.0, 0.25], dtype=np.float32))

    assert result.success
    assert result.text == "selected endpoint transcript"
    assert len(requests_seen) == 1
    assert requests_seen[0][0] == "http://localhost:9000/v1/audio/transcriptions"
    assert requests_seen[0][1]["data"]["model"] == "whisper-custom"
    assert requests_seen[0][1]["headers"]["Authorization"] == "Bearer test-key"


def test_sapi_com_init_failure_is_not_uninitialized(monkeypatch):
    from modules.stt_backends.windows_sapi import _transcribe_in_process

    calls = []

    def fail_initialize(_apartment):
        calls.append("initialize")
        raise RuntimeError("RPC_E_CHANGED_MODE")

    pythoncom = types.ModuleType("pythoncom")
    pythoncom.COINIT_APARTMENTTHREADED = 2
    pythoncom.CoInitializeEx = fail_initialize
    pythoncom.CoUninitialize = lambda: calls.append("uninitialize")
    win32com_client = types.ModuleType("win32com.client")
    win32com_client.Dispatch = lambda _name: None
    win32com = types.ModuleType("win32com")
    win32com.client = win32com_client
    monkeypatch.setitem(sys.modules, "pythoncom", pythoncom)
    monkeypatch.setitem(sys.modules, "win32com", win32com)
    monkeypatch.setitem(sys.modules, "win32com.client", win32com_client)

    result = _transcribe_in_process(np.array([0.1], dtype=np.float32))

    assert not result.success
    assert calls == ["initialize"]


def test_obsolete_voice_dependencies_are_not_declared():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8").lower()
    requirements = (root / "requirements.txt").read_text(encoding="utf-8").lower()

    obsolete = (
        "edge-tts",
        "miniaudio",
        "pygetwindow",
        "schedule",
        "useful-moonshine-onnx",
    )
    for package in obsolete:
        assert package not in pyproject
        assert package not in requirements
