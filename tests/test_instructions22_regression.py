from types import SimpleNamespace

import config
from agents.registry import AgentRegistry, sync_desktop_identity_to_config


def test_sync_desktop_identity_loads_name_and_wake_word(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    config.AGENT_NAME = "Raphael"
    config.STT_WAKE_WORDS = ["hey raphael", "raphael"]

    registry = AgentRegistry(data_dir=tmp_path)
    registry.set_desktop_identity("Nova", wake_word="nova prime")

    identity = sync_desktop_identity_to_config()

    assert identity is not None
    assert identity["agent_name"] == "Nova"
    assert config.AGENT_NAME == "Nova"
    assert "nova prime" in config.STT_WAKE_WORDS
    assert "nova" in config.STT_WAKE_WORDS


class _Text:
    def __init__(self, value):
        self.value = value

    def text(self):
        return self.value


class _Spin:
    def __init__(self, value):
        self._value = value

    def value(self):
        return self._value


class _Check:
    def __init__(self, value):
        self.value = value

    def isChecked(self):
        return self.value


def test_settings_save_persists_identity_and_refreshes_live_ui(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "AGENT_NAME", "PAI")
    monkeypatch.setattr(config, "STT_WAKE_WORDS", ["hey pai"])

    import controller.raphael_controller as controller_module
    import orchestrator.endpoint_registry as endpoint_registry
    import orchestrator.tools as tools
    import ui.settings_dialog as settings_dialog

    saved_settings = {}
    title_updates = []
    tooltip_updates = []
    class _Tray:
        def setToolTip(self, text):
            tooltip_updates.append(text)

    tray = _Tray()
    parent = SimpleNamespace(setWindowTitle=title_updates.append)
    wake_word = _Text("nova prime")
    tabs = [
        {"AGENT_NAME": "Nova"},
        {},
        {},
        {"AGENT_NAME": "Nova"},
        {"MCP_SERVERS": "[]", "MWS_MCP_ENABLED": True},
    ]
    fake_dialog = SimpleNamespace(
        _tools_tab=SimpleNamespace(
            installation_running=lambda: False,
            collect=lambda: tabs[4],
        ),
        _endpoints_tab=SimpleNamespace(collect=lambda: tabs[0]),
        _priority_tab=SimpleNamespace(collect=lambda: tabs[1]),
        _voice_tab=SimpleNamespace(collect=lambda: tabs[2]),
        _general_tab=SimpleNamespace(
            collect=lambda: tabs[3],
            _agent_wake_word=wake_word,
        ),
        _parent=parent,
        accept=lambda: setattr(fake_dialog, "accepted", True),
        parent=lambda: parent,
    )
    fake_dialog.accepted = False

    class _MessageBox:
        @staticmethod
        def warning(*args):
            raise AssertionError(f"Unexpected warning: {args}")

        @staticmethod
        def information(*args):
            return None

    monkeypatch.setattr(settings_dialog, "QMessageBox", _MessageBox)
    monkeypatch.setattr(settings_dialog, "save", lambda values: saved_settings.update(values))
    monkeypatch.setattr(controller_module, "get_controller_instance", lambda: SimpleNamespace(tray_icon=tray))
    monkeypatch.setattr(tools, "reset_mcp_tools", lambda: None)
    monkeypatch.setattr(endpoint_registry, "_save_to_settings", lambda endpoints: None)
    monkeypatch.setattr(endpoint_registry, "all", lambda: [])

    settings_dialog.SettingsDialog._on_save(fake_dialog)

    identity = AgentRegistry(data_dir=tmp_path).get_desktop_identity()
    assert identity is not None
    assert identity["agent_name"] == "Nova"
    assert identity["wake_word"] == "nova prime"
    assert saved_settings["AGENT_NAME"] == "Nova"
    assert config.AGENT_NAME == "Nova"
    assert "nova prime" in config.STT_WAKE_WORDS
    assert "nova" in config.STT_WAKE_WORDS
    assert title_updates == ["Nova"]
    assert tooltip_updates == ["Nova — Voice-first AI Desktop Assistant"]
    assert fake_dialog.accepted
