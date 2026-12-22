"""
Data directory resolution for cross-platform user config, memory, and outputs.
"""

import os
import shutil
from pathlib import Path


def _copy_missing_tree(source: Path, destination: Path) -> None:
    if not source.exists():
        return
    destination.mkdir(parents=True, exist_ok=True)
    if source.is_file():
        if not destination.exists():
            shutil.copy2(source, destination)
        return
    for source_child in source.iterdir():
        destination_child = destination / source_child.name
        if source_child.is_dir():
            _copy_missing_tree(source_child, destination_child)
        elif not destination_child.exists():
            destination_child.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_child, destination_child)


def migrate_legacy_paths() -> None:
    """Copy legacy Agent settings/data into PAI paths without overwriting."""
    if any(
        os.environ.get(name)
        for name in (
            "AGENT_CONFIG_DIR",
            "AGENT_DATA_DIR",
            "AGENT_ROAMING_DIR",
            "PAI_CONFIG_DIR",
            "RAPHAEL_CONFIG_DIR",
            "PAI_DATA_DIR",
            "RAPHAEL_DATA_DIR",
            "PAI_ROAMING_DIR",
            "RAPHAEL_ROAMING_DIR",
        )
    ):
        return

    new_config = Path.home() / ".pai"
    legacy_config = Path.home() / ".agent"
    new_settings = new_config / "settings.toml"
    legacy_settings = legacy_config / "settings.toml"
    if not new_settings.exists() and legacy_settings.exists():
        new_config.mkdir(parents=True, exist_ok=True)
        shutil.copy2(legacy_settings, new_settings)

    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        _copy_missing_tree(
            Path(local_appdata) / "Agent",
            Path(local_appdata) / "PAI",
        )

    appdata = os.environ.get("APPDATA")
    if appdata:
        legacy_roaming = Path(appdata) / "Agent"
        new_roaming = Path(appdata) / "PAI"
        for name in ("memory", "goals"):
            _copy_missing_tree(
                legacy_roaming / name,
                new_roaming / name,
            )


def get_config_dir() -> Path:
    """Return the config directory, honoring current and legacy environment overrides."""
    override = (
        os.environ.get("PAI_CONFIG_DIR")
        or os.environ.get("AGENT_CONFIG_DIR")
        or os.environ.get("RAPHAEL_CONFIG_DIR")
    )
    path = Path(override) if override else Path.home() / ".pai"
    if not override:
        migrate_legacy_paths()

    path.mkdir(parents=True, exist_ok=True)
    return path.resolve()


def get_data_dir() -> Path:
    """Return the local data directory, honoring current and legacy environment overrides."""
    override = (
        os.environ.get("PAI_DATA_DIR")
        or os.environ.get("AGENT_DATA_DIR")
        or os.environ.get("RAPHAEL_DATA_DIR")
    )
    if override:
        path = Path(override)
    else:
        local_appdata = os.environ.get("LOCALAPPDATA")
        if local_appdata:
            path = Path(local_appdata) / "PAI"
        else:
            path = Path.home() / ".local" / "share" / "pai"
        migrate_legacy_paths()

    path.mkdir(parents=True, exist_ok=True)
    (path / "outputs").mkdir(parents=True, exist_ok=True)
    return path.resolve()


def get_roaming_dir() -> Path:
    """Return the roaming directory, honoring current and legacy environment overrides."""
    override = (
        os.environ.get("PAI_ROAMING_DIR")
        or os.environ.get("AGENT_ROAMING_DIR")
        or os.environ.get("RAPHAEL_ROAMING_DIR")
    )
    if override:
        path = Path(override)
    else:
        appdata = os.environ.get("APPDATA")
        path = Path(appdata) / "PAI" if appdata else Path.home() / ".config" / "pai"
        migrate_legacy_paths()

    path.mkdir(parents=True, exist_ok=True)
    (path / "memory").mkdir(parents=True, exist_ok=True)
    (path / "goals").mkdir(parents=True, exist_ok=True)
    (path / "logs").mkdir(parents=True, exist_ok=True)
    return path.resolve()
