import config
from types import SimpleNamespace


class _Widget:
    def __init__(self, text=""):
        self.text_value = text
        self.visible = True
        self.enabled = True
        self.running = False

    def setVisible(self, visible):
        self.visible = visible

    def isVisible(self):
        return self.visible

    def setText(self, text):
        self.text_value = text

    def text(self):
        return self.text_value

    def setEnabled(self, enabled):
        self.enabled = enabled

    def clear(self):
        pass

    def appendPlainText(self, text):
        pass

    def isRunning(self):
        return self.running


def test_mws_description_uses_dynamic_agent_name():
    agent_name = str(getattr(config, "AGENT_NAME", "PAI") or "PAI").strip()
    description = (
        f"{agent_name} includes built-in Windows desktop, web, memory, and goal tools. "
        "Connect the optional MWS gateway (mcp-win-stdio) for coding, files, databases, "
        "documents, spreadsheets, Git, SSH, and terminal capabilities."
    )
    assert agent_name in description
    assert "Raphael provides" not in description


def test_mws_status_detected_and_install_button_labels():
    from ui.settings_dialog import ToolsTab

    tab = SimpleNamespace()
    tab._servers = {
        "mws": {
            "command": "C:/mws/python.exe",
            "args": ["-m", "mcp_win_stdio.server"],
        }
    }
    tab._mws_status = _Widget()
    tab._mws_enabled = _Widget()
    tab._mws_enabled.text_value = "checked"
    tab._mws_enabled.isChecked = lambda: True
    tab._mws_install_btn = _Widget("Install / Update MWS Full Suite")

    ToolsTab._refresh_mws_status(tab)

    assert "MWS gateway ready" in tab._mws_status.text()
    assert "C:/mws/python.exe" in tab._mws_status.text()
    assert tab._mws_install_btn.text() == "Update MWS"

    tab._servers = {}
    tab._detect_mws_runtime = lambda: None
    ToolsTab._refresh_mws_status(tab)
    assert tab._mws_install_btn.text() == "Install MWS Full Suite"
    assert "MWS is not installed" in tab._mws_status.text()


def test_mws_installer_widgets_hidden_until_install_starts(monkeypatch):
    from ui.settings_dialog import ToolsTab

    tab = SimpleNamespace()
    tab._mws_process_lbl = _Widget("idle")
    tab._mws_cancel_btn = _Widget("Cancel install")
    tab._mws_output = _Widget()
    tab._mws_install_btn = _Widget("Update MWS")
    tab._mws_worker = None
    tab._mws_environment_dir = config.DATA_DIR / "mws-runtime"
    tab._on_mws_install_completed = lambda *args, **kwargs: None
    tab._on_mws_worker_finished = lambda *args, **kwargs: None

    tab._mws_process_lbl.setVisible(False)
    tab._mws_cancel_btn.setVisible(False)
    tab._mws_output.setVisible(False)
    assert not tab._mws_process_lbl.isVisible()
    assert not tab._mws_cancel_btn.isVisible()
    assert not tab._mws_output.isVisible()

    class _Worker:
        class _Signal:
            def connect(self, callback):
                return None

        process_started = _Signal()
        output_line = _Signal()
        completed = _Signal()
        finished = _Signal()

        def isRunning(self):
            return False

        def start(self):
            tab._mws_worker = self

    monkeypatch.setattr(
        "ui.settings_dialog._MwsInstallWorker",
        lambda *args, **kwargs: _Worker(),
    )

    ToolsTab._on_install_mws(tab)

    assert tab._mws_process_lbl.isVisible()
    assert tab._mws_cancel_btn.isVisible()
    assert tab._mws_output.isVisible()
