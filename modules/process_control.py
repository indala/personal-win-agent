"""Process control module.

Kills and waits for processes by PID via psutil.
Kills are guarded: Raphael's own process chain and terminal/editor
processes are protected and can never be killed by automation.
"""

import logging

import psutil

from modules.ui_control import _get_protected_pids, _get_protected_process_names

logger = logging.getLogger(__name__)


def _validate_pid(pid) -> int | None:
    """Coerce a PID to an int, returning None if invalid."""
    try:
        return int(pid)
    except (TypeError, ValueError):
        return None


def process_kill(pid) -> str:
    """Kill a process by PID, refusing protected processes."""
    parsed = _validate_pid(pid)
    if parsed is None:
        return "Please provide a valid process PID (integer)."

    protected_pids = _get_protected_pids()
    protected_names = _get_protected_process_names()

    try:
        p = psutil.Process(parsed)
        if parsed in protected_pids or p.name().lower() in protected_names:
            return f"Refusing to kill protected process {parsed} ({p.name()})."
        p.kill()
        p.wait(timeout=5)
        return f"Killed process {parsed}."
    except psutil.NoSuchProcess:
        return f"No process with PID {parsed} exists."
    except psutil.AccessDenied:
        return f"Failed to kill process {parsed}: access denied."
    except Exception as e:
        return f"Failed to kill process {parsed}: {e}"


def process_wait(pid, timeout_s: int = 30) -> str:
    """Wait up to timeout_s for a process to exit."""
    parsed = _validate_pid(pid)
    if parsed is None:
        return "Please provide a valid process PID (integer)."
    try:
        timeout_s = max(0, int(timeout_s))
    except (TypeError, ValueError):
        return "Please provide a valid timeout in seconds."

    try:
        p = psutil.Process(parsed)
        p.wait(timeout=timeout_s)
        return f"Process {parsed} has exited."
    except psutil.NoSuchProcess:
        return f"Process {parsed} has exited."
    except psutil.TimeoutExpired:
        return f"Process {parsed} is still running after {timeout_s}s."
    except Exception as e:
        return f"Error waiting on process {parsed}: {e}"
