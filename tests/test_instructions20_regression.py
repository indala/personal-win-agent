import importlib
import os
import tomllib
from pathlib import Path

import pytest

import config
from _user_settings import paths


def test_pyproject_names_and_entrypoints():
    data = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["name"] == "personal-win-agent"
    scripts = data["project"]["scripts"]
    assert scripts["personal-win-agent"] == "personal_win_agent.cli:main"
    assert scripts["pai"] == "personal_win_agent.cli:main"
    assert scripts["personal-win-agent-mcp"] == "personal_win_agent.server:main"
    assert scripts["pai-mcp"] == "personal_win_agent.server:main"
    assert "personal_win_agent" in data["tool"]["maturin"]["python-packages"]


def test_personal_win_agent_modules_import_and_guide(capsys):
    cli = importlib.import_module("personal_win_agent.cli")
    server = importlib.import_module("personal_win_agent.server")

    assert callable(cli.main)
    assert callable(server.main)
    cli.main(["config"])
    output = capsys.readouterr().out
    assert "personal_win_agent.server" in output


def test_paths_defaults_pai_and_honors_environment(monkeypatch, tmp_path):
    for name in (
        "PAI_CONFIG_DIR",
        "RAPHAEL_CONFIG_DIR",
        "PAI_DATA_DIR",
        "RAPHAEL_DATA_DIR",
        "PAI_ROAMING_DIR",
        "RAPHAEL_ROAMING_DIR",
    ):
        monkeypatch.delenv(name, raising=False)

    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))

    assert paths.get_config_dir() == (tmp_path / "home" / ".pai").resolve()
    assert paths.get_data_dir() == (tmp_path / "local" / "PAI").resolve()
    assert paths.get_roaming_dir() == (tmp_path / "appdata" / "PAI").resolve()

    pai_config = tmp_path / "pai-config"
    agent_config = tmp_path / "agent-config"
    pai_data = tmp_path / "pai-data"
    agent_data = tmp_path / "agent-data"
    pai_roaming = tmp_path / "pai-roaming"
    agent_roaming = tmp_path / "agent-roaming"

    monkeypatch.setenv("PAI_CONFIG_DIR", str(pai_config))
    monkeypatch.setenv("RAPHAEL_CONFIG_DIR", str(agent_config))
    assert paths.get_config_dir() == pai_config.resolve()

    monkeypatch.setenv("PAI_DATA_DIR", str(pai_data))
    monkeypatch.setenv("RAPHAEL_DATA_DIR", str(agent_data))
    assert paths.get_data_dir() == pai_data.resolve()

    monkeypatch.setenv("PAI_ROAMING_DIR", str(pai_roaming))
    monkeypatch.setenv("RAPHAEL_ROAMING_DIR", str(agent_roaming))
    assert paths.get_roaming_dir() == pai_roaming.resolve()

    monkeypatch.delenv("PAI_CONFIG_DIR")
    assert paths.get_config_dir() == agent_config.resolve()

    monkeypatch.delenv("PAI_DATA_DIR")
    assert paths.get_data_dir() == agent_data.resolve()

    monkeypatch.delenv("PAI_ROAMING_DIR")
    assert paths.get_roaming_dir() == agent_roaming.resolve()


def test_legacy_settings_are_copied_without_overwrite(monkeypatch, tmp_path):
    for name in (
        "PAI_CONFIG_DIR",
        "RAPHAEL_CONFIG_DIR",
        "PAI_DATA_DIR",
        "RAPHAEL_DATA_DIR",
        "PAI_ROAMING_DIR",
        "RAPHAEL_ROAMING_DIR",
    ):
        monkeypatch.delenv(name, raising=False)

    home = tmp_path / "home"
    legacy_config = home / ".agent"
    legacy_config.mkdir(parents=True)
    (legacy_config / "settings.toml").write_text("legacy=true\n", encoding="utf-8")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))

    new_config = paths.get_config_dir()
    assert (new_config / "settings.toml").read_text(encoding="utf-8") == "legacy=true\n"

    (new_config / "settings.toml").write_text("existing=true\n", encoding="utf-8")
    (legacy_config / "settings.toml").write_text("legacy=changed\n", encoding="utf-8")
    paths.migrate_legacy_paths()
    assert (new_config / "settings.toml").read_text(encoding="utf-8") == "existing=true\n"
