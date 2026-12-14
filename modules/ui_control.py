"""
UI Control module.
Mouse/keyboard automation and window management via pure-Python Win32 native helpers.
"""

from __future__ import annotations

import contextlib
import logging
import os

from modules import win32_native as _win32

logger = logging.getLogger(__name__)


# ── Mouse & Keyboard Input ────────────────────────────────────────────────────

def click(x: int, y: int, button: str = "left") -> bool:
    """Click at screen coordinates via Win32 SendInput."""
    try:
        return _win32.click_at(x, y, button)
    except Exception as e:
        logger.error("ClickAt failed: %s", e)
        return False


def double_click(x: int, y: int, button: str = "left") -> bool:
    """Double-click at coordinates via Win32 SendInput."""
    try:
        return _win32.double_click_at(x, y, button)
    except Exception as e:
        logger.error("DoubleClickAt failed: %s", e)
        return False


def smooth_move_to(x: int, y: int, duration_ms: int = 200) -> bool:
    """Animate cursor smoothly to coordinates via Win32 SendInput."""
    try:
        return _win32.smooth_move_to(x, y, duration_ms)
    except Exception as e:
        logger.error("SmoothMoveTo failed: %s", e)
        return False


def drag(x1: int, y1: int, x2: int, y2: int, button: str = "left") -> bool:
    """Drag from (x1, y1) to (x2, y2) via Win32 SendInput."""
    try:
        return _win32.drag(x1, y1, x2, y2, button)
    except Exception as e:
        logger.error("Drag failed: %s", e)
        return False


def scroll(clicks: int) -> bool:
    """Scroll mouse wheel vertically via Win32 SendInput."""
    try:
        return _win32.scroll(clicks)
    except Exception as e:
        logger.error("Scroll failed: %s", e)
        return False


def scroll_at(x: int, y: int, clicks: int) -> bool:
    """Move to (x, y) and scroll mouse wheel via Win32 SendInput."""
    try:
        return _win32.scroll_at(x, y, clicks)
    except Exception as e:
        logger.error("ScrollAt failed: %s", e)
        return False


def move_relative(dx: int, dy: int) -> bool:
    """Move cursor relative to current position via Win32 SendInput."""
    try:
        return _win32.move_relative(dx, dy)
    except Exception as e:
        logger.error("MoveRelative failed: %s", e)
        return False


def mouse_down(button: str = "left") -> bool:
    """Press mouse button down via Win32 SendInput."""
    try:
        return _win32.mouse_down(button)
    except Exception as e:
        logger.error("MouseDown failed: %s", e)
        return False


def mouse_up(button: str = "left") -> bool:
    """Release mouse button via Win32 SendInput."""
    try:
        return _win32.mouse_up(button)
    except Exception as e:
        logger.error("MouseUp failed: %s", e)
        return False


def type_text(text: str) -> bool:
    """Type text string using Win32 SendInput."""
    try:
        return _win32.type_text(text)
    except Exception as e:
        logger.error("TypeText failed: %s", e)
        return False


def press_key(key: str) -> bool:
    """Tap a key via Win32 SendInput."""
    try:
        return _win32.tap_key(key)
    except Exception as e:
        logger.error("TapKey failed: %s", e)
        return False


def hotkey(*keys: str) -> bool:
    """Press key combination (e.g., 'ctrl', 'c') via Win32 SendInput."""
    try:
        return _win32.hotkey("+".join(keys).lower())
    except Exception as e:
        logger.error("Hotkey failed: %s", e)
        return False


def get_mouse_position() -> tuple[int, int] | None:
    """Get current mouse coordinates."""
    try:
        return _win32.get_cursor_pos()
    except Exception as e:
        logger.error("GetCursorPosition failed: %s", e)
        return None


def get_screen_size() -> tuple[int, int] | None:
    """Get screen dimensions (width, height)."""
    try:
        return _win32.get_screen_size()
    except Exception as e:
        logger.error("GetScreenSize failed: %s", e)
        return None


# ── Process Protection ────────────────────────────────────────────────────────

def _get_protected_pids() -> set[int]:
    """Get PIDs of Raphael's own process chain (self + parent + host)."""
    pids = set()
    with contextlib.suppress(AttributeError):
        pids.add(os.getpid())
    try:
        import psutil
        p = psutil.Process(os.getpid())
        while p is not None:
            pids.add(p.pid)
            try:
                p = p.parent()
            except (psutil.NoSuchProcess, PermissionError):
                break
    except ImportError:
        pass
    return pids


def _get_protected_process_names() -> set[str]:
    """Process names that should never be closed/killed by automation."""
    return {
        "python", "python3", "python3.14", "pythonw", "py",
        "antigravity", "code", "cursor", "windsurf",
        "cmd", "powershell", "pwsh", "windowsterminal", "wt",
    }


# ── Window Management ─────────────────────────────────────────────────────────

def get_window(title: str) -> int | None:
    """Find a window handle by title (partial match)."""
    try:
        return _win32.find_window(title)
    except Exception as e:
        logger.error("FindWindow failed: %s", e)
        return None


def focus_window(title: str) -> bool:
    """Bring a window to the foreground."""
    try:
        return _win32.focus_window(title)
    except Exception as e:
        logger.error("FocusWindow failed: %s", e)
        return False


def enum_windows() -> list[dict]:
    """Enumerate all visible windows with handle, title, pid, process_name, rect, and protected flag."""
    protected_pids = _get_protected_pids()
    protected_names = _get_protected_process_names()
    windows = _win32.get_all_windows()
    for w in windows:
        proc = (w.get("process_name") or "").lower()
        w["protected"] = w.get("pid") in protected_pids or proc in protected_names
    return windows


def close_window(title: str) -> bool:
    """Close a window by title using WM_CLOSE."""
    try:
        return _win32.close_window(title)
    except Exception as e:
        logger.error("CloseWindow failed: %s", e)
        return False


def minimize_window(title: str) -> bool:
    """Minimize a window by title."""
    try:
        return _win32.minimize_window(title)
    except Exception as e:
        logger.error("MinimizeWindow failed: %s", e)
        return False


def maximize_window(title: str) -> bool:
    """Maximize a window by title."""
    try:
        return _win32.maximize_window(title)
    except Exception as e:
        logger.error("MaximizeWindow failed: %s", e)
        return False


def get_window_rect(title: str) -> dict | None:
    """Get a window's on-screen position and size (left, top, right, bottom)."""
    try:
        r = _win32.get_window_rect(title)
        if r:
            return {"left": r[0], "top": r[1], "right": r[2], "bottom": r[3]}
        return None
    except Exception as e:
        logger.error("GetWindowRect failed: %s", e)
        return None


def is_protected_window(title: str) -> bool:
    """Check if a window title matches a protected process."""
    for w in enum_windows():
        wt = w.get("title", "")
        if not wt:
            continue
        if title.lower() in wt.lower() or wt.lower() in title.lower():
            return bool(w.get("protected", False))
    return False


def move_window(title: str, x: int, y: int) -> bool:
    """Move a window by title to (x, y), preserving its size."""
    try:
        return _win32.move_window(title, x, y)
    except Exception as e:
        logger.error("MoveWindow failed: %s", e)
        return False


def resize_window(title: str, width: int, height: int) -> bool:
    """Resize a window by title to (width, height), preserving its position."""
    try:
        return _win32.resize_window(title, width, height)
    except Exception as e:
        logger.error("ResizeWindow failed: %s", e)
        return False


def set_always_on_top(title: str, on_top: bool) -> bool:
    """Pin a window to the top of the z-order or unpin it."""
    try:
        return _win32.set_always_on_top(title, on_top)
    except Exception as e:
        logger.error("SetAlwaysOnTop failed: %s", e)
        return False


def set_window_opacity(title: str, opacity: float) -> bool:
    """Set a window's opacity (0.0 = transparent, 1.0 = opaque)."""
    try:
        return _win32.set_opacity(title, opacity)
    except Exception as e:
        logger.error("SetOpacity failed: %s", e)
        return False


def hide_window(title: str) -> bool:
    """Hide a window by title."""
    try:
        return _win32.hide_window(title)
    except Exception as e:
        logger.error("HideWindow failed: %s", e)
        return False


def show_window(title: str) -> bool:
    """Show a previously hidden window by title."""
    try:
        return _win32.show_window(title)
    except Exception as e:
        logger.error("ShowWindow failed: %s", e)
        return False


# ── System / Display / Power / Toast / Keyboard State ─────────────────────────

def get_monitors() -> list[dict]:
    """Get all monitor info."""
    try:
        return _win32.get_all_monitors()
    except Exception as e:
        logger.warning("GetAllMonitors failed: %s", e)
        return []


def get_user_state() -> dict:
    """Get combined user/system state: idle time, foreground app, fullscreen, power."""
    try:
        return _win32.get_system_state_snapshot()
    except Exception as e:
        logger.warning("GetSnapshot failed: %s", e)
        return {}


def get_explorer_selection() -> dict | None:
    """Get active Explorer window's folder path and selected items."""
    try:
        return _win32.get_active_explorer_selection()
    except Exception as e:
        logger.warning("GetActiveExplorerSelection failed: %s", e)
        return None


def power_sleep() -> bool:
    """Put the system to sleep."""
    try:
        return _win32.power_sleep()
    except Exception as e:
        logger.error("Power sleep failed: %s", e)
        return False


def power_hibernate() -> bool:
    """Hibernate the system."""
    try:
        return _win32.power_hibernate()
    except Exception as e:
        logger.error("Power hibernate failed: %s", e)
        return False


def power_lock() -> bool:
    """Lock the Windows workstation."""
    try:
        return _win32.power_lock()
    except Exception as e:
        logger.error("Power lock failed: %s", e)
        return False


def power_shutdown(confirm: bool = False) -> bool:
    """Shut down the computer. No-op unless confirm=True."""
    if not confirm:
        return False
    try:
        return _win32.power_shutdown(confirm=True)
    except Exception as e:
        logger.error("Power shutdown failed: %s", e)
        return False


def power_reboot(confirm: bool = False) -> bool:
    """Reboot the computer. No-op unless confirm=True."""
    if not confirm:
        return False
    try:
        return _win32.power_reboot(confirm=True)
    except Exception as e:
        logger.error("Power reboot failed: %s", e)
        return False


def toast_show(title: str, message: str) -> bool:
    """Show a Windows toast notification."""
    try:
        return _win32.toast_show(title, message)
    except Exception as e:
        logger.error("Toast show failed: %s", e)
        return False


def key_is_pressed(key: str) -> bool:
    """Return True if key is currently held down."""
    try:
        info = _win32.is_key_pressed(key)
        return bool(info.get("pressed"))
    except Exception as e:
        logger.error("IsPressed failed: %s", e)
        return False


def caps_lock_state() -> bool:
    """Return True if Caps Lock is toggled ON."""
    try:
        return _win32.caps_lock()
    except Exception as e:
        logger.error("CapsLock failed: %s", e)
        return False


def num_lock_state() -> bool:
    """Return True if Num Lock is toggled ON."""
    try:
        return _win32.num_lock()
    except Exception as e:
        logger.error("NumLock failed: %s", e)
        return False


def monitor_get_dpi() -> dict | None:
    """Return primary-monitor DPI {'dpi_x', 'dpi_y'} or {'error'}."""
    try:
        return _win32.get_dpi()
    except Exception as e:
        logger.error("GetDpi failed: %s", e)
        return {"error": str(e)}


def get_brightness() -> dict | None:
    """Return {'min', 'current', 'max'} or {'error'}."""
    try:
        return _win32.get_brightness()
    except Exception as e:
        logger.error("GetBrightness failed: %s", e)
        return {"error": str(e)}


def set_brightness(level: int) -> dict | None:
    """Set monitor brightness 0-100. Returns {'level'} or {'error'}."""
    try:
        return _win32.set_brightness(level)
    except Exception as e:
        logger.error("SetBrightness failed: %s", e)
        return {"error": str(e)}
