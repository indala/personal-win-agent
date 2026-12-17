"""Shortcut (.lnk) creation module via WScript.Shell COM (pywin32)."""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def create_shortcut(
    link_path: str,
    target: str,
    arguments: str = "",
    working_dir: str = "",
    description: str = "",
) -> str:
    """Create a .lnk shortcut pointing at target. Returns a human-readable result."""
    import comtypes
    import win32com.client

    comtypes.CoInitialize()
    try:
        Path(link_path).parent.mkdir(parents=True, exist_ok=True)
        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(link_path)
        shortcut.Targetpath = target
        if arguments:
            shortcut.Arguments = arguments
        if working_dir:
            shortcut.WorkingDirectory = working_dir
        if description:
            shortcut.Description = description
        shortcut.save()
        return f"Created shortcut {link_path} → {target}."
    except Exception as e:
        return f"Failed to create shortcut: {e}"
    finally:
        shortcut = shell = None
        comtypes.CoUninitialize()
