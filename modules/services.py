"""Windows service module.

Lists, starts, and stops Windows services via psutil and win32serviceutil.
"""

import logging

import psutil

logger = logging.getLogger(__name__)


def service_list() -> str:
    """Return all services formatted as name | display name | state | start mode."""
    try:
        lines: list[str] = []
        for svc in psutil.win_service_iter():
            try:
                info = svc.as_dict()
                lines.append(
                    f"{info.get('name')} | {info.get('display_name')} | "
                    f"{info.get('status')} | {info.get('start_type')}"
                )
            except Exception:
                continue
        return "\n".join(lines) if lines else "No services found."
    except Exception as e:
        return f"Failed to list services: {e}"


def service_start(name: str) -> str:
    """Start a service by name."""
    try:
        import win32serviceutil
        win32serviceutil.StartService(name)
        return f"Service '{name}' started."
    except Exception as e:
        return f"Failed to start service '{name}': {e}"


def service_stop(name: str) -> str:
    """Stop a service by name."""
    try:
        import win32serviceutil
        win32serviceutil.StopService(name)
        return f"Service '{name}' stopped."
    except Exception as e:
        return f"Failed to stop service '{name}': {e}"
