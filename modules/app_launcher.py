"""
Application launcher module.
Opens applications, URLs, and files on Windows.
"""

import os
import subprocess
import webbrowser
from pathlib import Path


def launch(app_name_or_path: str) -> str:
    """
    Launch an application or open a file/URL.

    Args:
        app_name_or_path: App name, exe path, URL, or file path

    Returns:
        Status message
    """
    try:
        if app_name_or_path.startswith(("http://", "https://")):
            webbrowser.open(app_name_or_path)
            return f"Opened URL: {app_name_or_path}"

        path = Path(app_name_or_path)
        if path.exists():
            os.startfile(str(path))
            return f"Opened: {app_name_or_path}"

        # Try as a command or Windows app alias
        subprocess.Popen([app_name_or_path])
        return f"Launched: {app_name_or_path}"

    except Exception as e:
        return f"Failed to launch {app_name_or_path}: {e}"
