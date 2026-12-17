"""Pure-Python Windows native helpers replacing the C# hybrid bridge.

Uses ctypes (User32/Shell32/PowrProf/Shcore/Dxva2/Winmm), pywin32, comtypes,
psutil, and pycaw so Raphael has zero .NET / RaphaelBridge.exe dependencies.
"""

from __future__ import annotations

import contextlib
import ctypes
import ctypes.wintypes as wintypes
import logging
import os
import subprocess
import time
from typing import Any

import psutil

logger = logging.getLogger(__name__)

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# ── Win32 Constants & SendInput Structures ────────────────────────────────────

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

WHEEL_DELTA = 120

ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _InputUnion(ctypes.Union):
    _fields_ = [
        ("mi", _MOUSEINPUT),
        ("ki", _KEYBDINPUT),
        ("hi", _HARDWAREINPUT),
    ]


class _INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", _InputUnion),
    ]


_user32 = ctypes.windll.user32
_user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(_INPUT), ctypes.c_int)
_user32.SendInput.restype = wintypes.UINT

# Virtual-key table (lowercase aliases)
_VK_MAP: dict[str, int] = {
    "backspace": 0x08, "back": 0x08,
    "tab": 0x09,
    "enter": 0x0D, "return": 0x0D,
    "shift": 0x10, "lshift": 0xA0, "rshift": 0xA1,
    "ctrl": 0x11, "control": 0x11, "lctrl": 0xA2, "rctrl": 0xA3,
    "alt": 0x12, "menu": 0x12, "lalt": 0xA4, "ralt": 0xA5,
    "pause": 0x13, "capslock": 0x14, "caps_lock": 0x14,
    "esc": 0x1B, "escape": 0x1B,
    "space": 0x20, "spacebar": 0x20,
    "pageup": 0x21, "page_up": 0x21, "pgup": 0x21,
    "pagedown": 0x22, "page_down": 0x22, "pgdn": 0x22,
    "end": 0x23, "home": 0x24,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "printscreen": 0x2C, "prtsc": 0x2C, "snapshot": 0x2C,
    "insert": 0x2D, "ins": 0x2D,
    "delete": 0x2E, "del": 0x2E,
    "win": 0x5B, "lwin": 0x5B, "windows": 0x5B, "super": 0x5B, "rwin": 0x5C,
    "apps": 0x5D,
    "numlock": 0x90, "num_lock": 0x90, "scrolllock": 0x91,
    "volume_mute": 0xAD, "volumemute": 0xAD,
    "volume_down": 0xAE, "volumedown": 0xAE,
    "volume_up": 0xAF, "volumeup": 0xAF,
    "media_next": 0xB0, "media_prev": 0xB1, "media_stop": 0xB2, "media_play_pause": 0xB3,
    "plus": 0xBB, "equal": 0xBB, "comma": 0xBC, "minus": 0xBD, "period": 0xBE,
    "slash": 0xBF, "grave": 0xC0, "semicolon": 0xBA,
}
for _i in range(1, 25):
    _VK_MAP[f"f{_i}"] = 0x6F + _i
for _c in "abcdefghijklmnopqrstuvwxyz":
    _VK_MAP[_c] = ord(_c.upper())
for _d in "0123456789":
    _VK_MAP[_d] = ord(_d)

_EXTENDED_VKS = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x5B, 0x5C, 0x5D}


def _resolve_vk(key: str) -> int | None:
    k = key.strip().lower()
    if k in _VK_MAP:
        return _VK_MAP[k]
    if len(k) == 1:
        vk = _user32.VkKeyScanW(ord(key.strip())) & 0xFF
        return vk if vk != 0xFF else None
    return None


def _send_inputs(inputs: list[_INPUT]) -> bool:
    if not inputs:
        return True
    arr = (_INPUT * len(inputs))(*inputs)
    sent = _user32.SendInput(len(inputs), arr, ctypes.sizeof(_INPUT))
    return sent == len(inputs)


def _to_absolute_coords(x: int, y: int) -> tuple[int, int]:
    vx = _user32.GetSystemMetrics(76)  # SM_XVIRTUALSCREEN
    vy = _user32.GetSystemMetrics(77)  # SM_YVIRTUALSCREEN
    vw = _user32.GetSystemMetrics(78) or _user32.GetSystemMetrics(0)  # SM_CXVIRTUALSCREEN
    vh = _user32.GetSystemMetrics(79) or _user32.GetSystemMetrics(1)  # SM_CYVIRTUALSCREEN
    ax = int(((x - vx) * 65535) / max(1, vw - 1))
    ay = int(((y - vy) * 65535) / max(1, vh - 1))
    return ax, ay


def _mouse_button_flags(button: str) -> tuple[int, int]:
    b = (button or "left").strip().lower()
    if b == "right":
        return MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP
    if b == "middle":
        return MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP
    return MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP


# ── Input Simulation ──────────────────────────────────────────────────────────

def get_screen_size() -> tuple[int, int]:
    return int(_user32.GetSystemMetrics(0)), int(_user32.GetSystemMetrics(1))


def get_cursor_pos() -> tuple[int, int]:
    pt = wintypes.POINT()
    if _user32.GetCursorPos(ctypes.byref(pt)):
        return int(pt.x), int(pt.y)
    return 0, 0


def move_to(x: int, y: int) -> bool:
    ax, ay = _to_absolute_coords(int(x), int(y))
    inp = _INPUT(type=INPUT_MOUSE)
    inp.union.mi = _MOUSEINPUT(
        dx=ax, dy=ay, mouseData=0,
        dwFlags=MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
        time=0, dwExtraInfo=0,
    )
    return _send_inputs([inp])


def smooth_move_to(x: int, y: int, duration_ms: int = 200) -> bool:
    sx, sy = get_cursor_pos()
    steps = max(1, min(60, duration_ms // 10))
    delay = (duration_ms / 1000.0) / steps
    for i in range(1, steps + 1):
        t = i / steps
        cx = int(sx + (x - sx) * t)
        cy = int(sy + (y - sy) * t)
        move_to(cx, cy)
        if delay > 0:
            time.sleep(delay)
    return True


def move_relative(dx: int, dy: int) -> bool:
    inp = _INPUT(type=INPUT_MOUSE)
    inp.union.mi = _MOUSEINPUT(dx=int(dx), dy=int(dy), mouseData=0, dwFlags=MOUSEEVENTF_MOVE, time=0, dwExtraInfo=0)
    return _send_inputs([inp])


def mouse_down(button: str = "left") -> bool:
    down_f, _ = _mouse_button_flags(button)
    inp = _INPUT(type=INPUT_MOUSE)
    inp.union.mi = _MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=down_f, time=0, dwExtraInfo=0)
    return _send_inputs([inp])


def mouse_up(button: str = "left") -> bool:
    _, up_f = _mouse_button_flags(button)
    inp = _INPUT(type=INPUT_MOUSE)
    inp.union.mi = _MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=up_f, time=0, dwExtraInfo=0)
    return _send_inputs([inp])


def click(button: str = "left") -> bool:
    down_f, up_f = _mouse_button_flags(button)
    i1, i2 = _INPUT(type=INPUT_MOUSE), _INPUT(type=INPUT_MOUSE)
    i1.union.mi = _MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=down_f, time=0, dwExtraInfo=0)
    i2.union.mi = _MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=up_f, time=0, dwExtraInfo=0)
    return _send_inputs([i1, i2])


def click_at(x: int, y: int, button: str = "left") -> bool:
    return move_to(x, y) and click(button)


def double_click(button: str = "left") -> bool:
    return click(button) and click(button)


def double_click_at(x: int, y: int, button: str = "left") -> bool:
    return move_to(x, y) and double_click(button)


def drag(x1: int, y1: int, x2: int, y2: int, button: str = "left") -> bool:
    if not (move_to(x1, y1) and mouse_down(button)):
        return False
    time.sleep(0.05)
    smooth_move_to(x2, y2, 150)
    time.sleep(0.03)
    return mouse_up(button)


def scroll(clicks: int) -> bool:
    inp = _INPUT(type=INPUT_MOUSE)
    delta = int(clicks) * WHEEL_DELTA
    inp.union.mi = _MOUSEINPUT(
        dx=0, dy=0, mouseData=ctypes.c_uint32(delta).value,
        dwFlags=MOUSEEVENTF_WHEEL, time=0, dwExtraInfo=0,
    )
    return _send_inputs([inp])


def scroll_at(x: int, y: int, clicks: int) -> bool:
    return move_to(x, y) and scroll(clicks)


def type_text(text: str) -> bool:
    inputs: list[_INPUT] = []
    for ch in text:
        code = ord(ch)
        if code > 0xFFFF:
            # UTF-16 surrogate pair
            u16 = ch.encode("utf-16-le")
            for idx in range(0, len(u16), 2):
                w = int.from_bytes(u16[idx:idx + 2], "little")
                for fl in (KEYEVENTF_UNICODE, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP):
                    inp = _INPUT(type=INPUT_KEYBOARD)
                    inp.union.ki = _KEYBDINPUT(wVk=0, wScan=w, dwFlags=fl, time=0, dwExtraInfo=0)
                    inputs.append(inp)
        else:
            for fl in (KEYEVENTF_UNICODE, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP):
                inp = _INPUT(type=INPUT_KEYBOARD)
                inp.union.ki = _KEYBDINPUT(wVk=0, wScan=code, dwFlags=fl, time=0, dwExtraInfo=0)
                inputs.append(inp)
    return _send_inputs(inputs)


def _key_input(vk: int, keyup: bool = False) -> _INPUT:
    flags = KEYEVENTF_KEYUP if keyup else 0
    if vk in _EXTENDED_VKS:
        flags |= KEYEVENTF_EXTENDEDKEY
    inp = _INPUT(type=INPUT_KEYBOARD)
    inp.union.ki = _KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0, dwExtraInfo=0)
    return inp


def press_key(key: str) -> bool:
    vk = _resolve_vk(key)
    return _send_inputs([_key_input(vk, False)]) if vk is not None else False


def release_key(key: str) -> bool:
    vk = _resolve_vk(key)
    return _send_inputs([_key_input(vk, True)]) if vk is not None else False


def tap_key(key: str) -> bool:
    vk = _resolve_vk(key)
    if vk is None:
        return False
    return _send_inputs([_key_input(vk, False), _key_input(vk, True)])


def hotkey(keys: str) -> bool:
    parts = [p.strip() for p in keys.replace("-", "+").split("+") if p.strip()]
    vks = [_resolve_vk(p) for p in parts]
    if not vks or any(v is None for v in vks):
        return False
    resolved = [v for v in vks if v is not None]
    downs = [_key_input(v, False) for v in resolved]
    ups = [_key_input(v, True) for v in reversed(resolved)]
    return _send_inputs(downs + ups)


def is_key_pressed(key: str) -> dict[str, Any]:
    vk = _resolve_vk(key)
    if vk is None:
        return {"pressed": False, "error": f"Unknown key: {key}"}
    state = _user32.GetAsyncKeyState(vk)
    return {"pressed": bool(state & 0x8000), "error": None}


def caps_lock() -> bool:
    return bool(_user32.GetKeyState(0x14) & 0x0001)


def num_lock() -> bool:
    return bool(_user32.GetKeyState(0x90) & 0x0001)


# ── Window Management ─────────────────────────────────────────────────────────

def _enum_visible_windows() -> list[tuple[int, str]]:
    import win32gui

    results: list[tuple[int, str]] = []

    def _cb(hwnd: int, _lparam: Any) -> bool:
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title and title.strip():
                results.append((hwnd, title))
        return True

    win32gui.EnumWindows(_cb, None)
    return results


def find_window(title: str) -> int | None:
    needle = title.lower()
    for hwnd, wtitle in _enum_visible_windows():
        if needle in wtitle.lower():
            return hwnd
    return None


def focus_window(title: str) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    try:
        win32gui.SetForegroundWindow(hwnd)
        return True
    except Exception:
        # Fallback: attach thread input or show
        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
        try:
            win32gui.SetForegroundWindow(hwnd)
            return True
        except Exception:
            return False


def get_active_window_title() -> str:
    import win32gui
    hwnd = win32gui.GetForegroundWindow()
    return win32gui.GetWindowText(hwnd) if hwnd else ""


def get_all_window_titles() -> list[str]:
    return [t for _, t in _enum_visible_windows()]


def get_all_windows() -> list[dict[str, Any]]:
    import win32gui
    import win32process

    fg = win32gui.GetForegroundWindow()
    out: list[dict[str, Any]] = []
    for hwnd, title in _enum_visible_windows():
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            rect = win32gui.GetWindowRect(hwnd)
            proc_name = ""
            with contextlib.suppress(Exception):
                proc_name = psutil.Process(pid).name()
            out.append({
                "handle": hwnd,
                "title": title,
                "pid": pid,
                "process_name": proc_name,
                "foreground": hwnd == fg,
                "is_foreground": hwnd == fg,
                "rect": {"left": rect[0], "top": rect[1], "right": rect[2], "bottom": rect[3]},
                "rect_left": rect[0],
                "rect_top": rect[1],
                "rect_right": rect[2],
                "rect_bottom": rect[3],
            })
        except Exception:
            continue
    return out


def close_window(title: str) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
    return True


def minimize_window(title: str) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
    return True


def maximize_window(title: str) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
    return True


def get_window_rect(title: str) -> tuple[int, int, int, int] | None:
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return None
    r = win32gui.GetWindowRect(hwnd)
    return (int(r[0]), int(r[1]), int(r[2]), int(r[3]))


def move_window(title: str, x: int, y: int) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    win32gui.SetWindowPos(hwnd, 0, int(x), int(y), 0, 0, win32con.SWP_NOSIZE | win32con.SWP_NOZORDER)
    return True


def resize_window(title: str, width: int, height: int) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    win32gui.SetWindowPos(hwnd, 0, 0, 0, int(width), int(height), win32con.SWP_NOMOVE | win32con.SWP_NOZORDER)
    return True


def set_always_on_top(title: str, on_top: bool) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    z = win32con.HWND_TOPMOST if on_top else win32con.HWND_NOTOPMOST
    win32gui.SetWindowPos(hwnd, z, 0, 0, 0, 0, win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)
    return True


def set_opacity(title: str, opacity: float) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    alpha = max(0, min(255, round(opacity * 255)))
    ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, ex_style | win32con.WS_EX_LAYERED)
    win32gui.SetLayeredWindowAttributes(hwnd, 0, alpha, win32con.LWA_ALPHA)
    return True


def hide_window(title: str) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
    return True


def show_window(title: str) -> bool:
    import win32con
    import win32gui

    hwnd = find_window(title)
    if not hwnd:
        return False
    win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
    return True


def get_active_window_elements(max_depth: int = 3) -> list[dict[str, Any]]:
    """Inspect UI Automation element tree of the foreground window via comtypes."""
    import comtypes
    import comtypes.client

    control_types = {
        50000: "Button", 50001: "Calendar", 50002: "CheckBox", 50003: "ComboBox",
        50004: "Edit", 50005: "Hyperlink", 50006: "Image", 50007: "ListItem",
        50008: "List", 50009: "Menu", 50010: "MenuBar", 50011: "MenuItem",
        50012: "ProgressBar", 50013: "RadioButton", 50014: "ScrollBar", 50015: "Slider",
        50016: "Spinner", 50017: "StatusBar", 50018: "Tab", 50019: "TabItem",
        50020: "Text", 50021: "ToolBar", 50022: "ToolTip", 50023: "Tree",
        50024: "TreeItem", 50025: "Custom", 50026: "Group", 50027: "Thumb",
        50028: "DataGrid", 50029: "DataItem", 50030: "Document", 50031: "SplitButton",
        50032: "Window", 50033: "Pane", 50034: "Header", 50035: "HeaderItem",
        50036: "Table", 50037: "TitleBar", 50038: "Separator",
    }

    comtypes.CoInitialize()
    try:
        uia_mod = comtypes.client.GetModule("UIAutomationCore.dll")
        uia = comtypes.CoCreateInstance(
            uia_mod.CUIAutomation._reg_clsid_,
            interface=uia_mod.IUIAutomation,
            clsctx=comtypes.CLSCTX_INPROC_SERVER,
        )
        hwnd = _user32.GetForegroundWindow()
        if not hwnd:
            return []
        root = uia.ElementFromHandle(hwnd)
        if not root:
            return []

        walker = uia.ControlViewWalker
        elements: list[dict[str, Any]] = []

        def _walk(el: Any, depth: int) -> None:
            if depth > max_depth or len(elements) >= 200:
                return
            try:
                name = el.CurrentName or ""
                ct_id = el.CurrentControlType
                rect = el.CurrentBoundingRectangle
                enabled = bool(el.CurrentIsEnabled)
                if name or ct_id in (50000, 50002, 50003, 50004, 50005, 50011, 50019):
                    elements.append({
                        "name": name,
                        "control_type": control_types.get(ct_id, str(ct_id)),
                        "rect": {
                            "left": int(rect.left),
                            "top": int(rect.top),
                            "right": int(rect.right),
                            "bottom": int(rect.bottom),
                        },
                        "enabled": enabled,
                    })
                child = walker.GetFirstChildElement(el)
                while child and len(elements) < 200:
                    _walk(child, depth + 1)
                    child = walker.GetNextSiblingElement(child)
            except Exception:
                pass

        _walk(root, 0)
        return elements
    except Exception as e:
        logger.debug("UIAutomation inspection failed: %s", e)
        return []
    finally:
        _walk = None
        root = walker = uia = uia_mod = None
        comtypes.CoUninitialize()


# ── Monitors, DPI & Brightness ────────────────────────────────────────────────

def get_all_monitors() -> list[dict[str, Any]]:
    import win32api

    monitors: list[dict[str, Any]] = []
    for idx, (hmon, _hdc, _rect) in enumerate(win32api.EnumDisplayMonitors()):
        info = win32api.GetMonitorInfo(hmon)
        mon_r = info["Monitor"]
        work_r = info["Work"]
        monitors.append({
            "index": idx,
            "device": info.get("Device", ""),
            "primary": bool(info.get("Flags", 0) & 1),
            "bounds": {"left": mon_r[0], "top": mon_r[1], "right": mon_r[2], "bottom": mon_r[3],
                       "width": mon_r[2] - mon_r[0], "height": mon_r[3] - mon_r[1]},
            "work_area": {"left": work_r[0], "top": work_r[1], "right": work_r[2], "bottom": work_r[3]},
        })
    return monitors


def get_dpi() -> dict[str, Any]:
    try:
        dpi = _user32.GetDpiForSystem()
        return {"dpi_x": int(dpi), "dpi_y": int(dpi)}
    except Exception as e:
        return {"error": str(e)}


def get_brightness() -> dict[str, Any]:
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness"],
            capture_output=True, text=True, timeout=5, creationflags=_NO_WINDOW,
        )
        val = res.stdout.strip()
        if res.returncode == 0 and val.isdigit():
            return {"min": 0, "current": int(val), "max": 100}
        return {"error": res.stderr.strip() or "Brightness query not supported on this display"}
    except Exception as e:
        return {"error": str(e)}


def set_brightness(level: int) -> dict[str, Any]:
    lvl = max(0, min(100, int(level)))
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {lvl})"],
            capture_output=True, text=True, timeout=5, creationflags=_NO_WINDOW,
        )
        if res.returncode == 0:
            return {"level": lvl}
        return {"error": res.stderr.strip() or "Failed to set brightness"}
    except Exception as e:
        return {"error": str(e)}


# ── System State & Explorer ───────────────────────────────────────────────────

class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def get_system_state_snapshot() -> dict[str, Any]:
    import win32gui
    import win32process

    lii = _LASTINPUTINFO(cbSize=ctypes.sizeof(_LASTINPUTINFO), dwTime=0)
    idle_ms = 0
    if _user32.GetLastInputInfo(ctypes.byref(lii)):
        tick = ctypes.windll.kernel32.GetTickCount()
        idle_ms = max(0, int(tick - lii.dwTime))

    fg_hwnd = win32gui.GetForegroundWindow()
    fg_title = win32gui.GetWindowText(fg_hwnd) if fg_hwnd else ""
    fg_proc = ""
    fullscreen = False
    if fg_hwnd:
        try:
            _, pid = win32process.GetWindowThreadProcessId(fg_hwnd)
            fg_proc = psutil.Process(pid).name()
        except Exception:
            pass
        try:
            r = win32gui.GetWindowRect(fg_hwnd)
            sw, sh = get_screen_size()
            fullscreen = (r[2] - r[0]) >= sw and (r[3] - r[1]) >= sh
        except Exception:
            pass

    batt = psutil.sensors_battery()
    power = {
        "on_ac": bool(batt.power_plugged) if batt else True,
        "battery_percent": int(batt.percent) if batt else 100,
    }
    return {
        "idle_ms": idle_ms,
        "foreground_title": fg_title,
        "foreground_process": fg_proc,
        "fullscreen": fullscreen,
        "power": power,
    }


def get_all_explorer_selections() -> list[dict[str, Any]]:
    import comtypes
    import win32com.client

    comtypes.CoInitialize()
    windows = None
    try:
        shell = win32com.client.Dispatch("Shell.Application")
        out: list[dict[str, Any]] = []
        windows = shell.Windows()
        for win in windows:
            try:
                doc = win.Document
                folder_path = doc.Folder.Self.Path
                selected = [item.Path for item in doc.SelectedItems()]
                out.append({
                    "hwnd": int(win.HWND),
                    "folder": folder_path,
                    "selected": selected,
                })
            except Exception:
                continue
        return out
    except Exception as e:
        logger.debug("Explorer selection query failed: %s", e)
        return []
    finally:
        doc = win = windows = shell = None
        comtypes.CoUninitialize()


def get_active_explorer_selection() -> dict[str, Any] | None:
    import win32gui

    fg = win32gui.GetForegroundWindow()
    all_sel = get_all_explorer_selections()
    for item in all_sel:
        if item.get("hwnd") == fg:
            return item
    return all_sel[0] if all_sel else None


# ── Power & Toast ─────────────────────────────────────────────────────────────

def power_sleep() -> bool:
    return bool(ctypes.windll.powrprof.SetSuspendState(False, False, False))


def power_hibernate() -> bool:
    return bool(ctypes.windll.powrprof.SetSuspendState(True, False, False))


def power_lock() -> bool:
    return bool(_user32.LockWorkStation())


def power_shutdown(confirm: bool = False) -> bool:
    if not confirm:
        return False
    res = subprocess.run(["shutdown", "/s", "/t", "0"], creationflags=_NO_WINDOW)
    return res.returncode == 0


def power_reboot(confirm: bool = False) -> bool:
    if not confirm:
        return False
    res = subprocess.run(["shutdown", "/r", "/t", "0"], creationflags=_NO_WINDOW)
    return res.returncode == 0


def toast_show(title: str, message: str) -> bool:
    try:
        from plyer import notification
        notification.notify(title=title, message=message, app_name="Raphael", timeout=5)
        return True
    except Exception as e:
        logger.warning("Toast notification failed: %s", e)
        return False


# ── Audio Device State (pycaw) ────────────────────────────────────────────────

def get_audio_state() -> dict[str, Any] | None:
    """Return dict with playback and recording state (muted + volume)."""
    try:
        from pycaw.pycaw import AudioUtilities

        info: dict[str, Any] = {"playback": None, "recording": None}
        try:
            spk = AudioUtilities.GetSpeakers()
            if spk and spk.EndpointVolume:
                vol = spk.EndpointVolume
                info["playback"] = {
                    "muted": bool(vol.GetMute()),
                    "volume_percent": int(vol.GetMasterVolumeLevelScalar() * 100),
                }
        except Exception as ex:
            logger.debug("Audio playback query failed: %s", ex)

        try:
            mic = AudioUtilities.GetMicrophone()
            if mic:
                from comtypes import CLSCTX_ALL, POINTER, cast
                from pycaw.pycaw import IAudioEndpointVolume

                mic_vol = mic.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                mic_vol = cast(mic_vol, POINTER(IAudioEndpointVolume))
                info["recording"] = {
                    "muted": bool(mic_vol.GetMute()),
                    "volume_percent": int(mic_vol.GetMasterVolumeLevelScalar() * 100),
                }
        except Exception as ex:
            logger.debug("Audio recording query failed: %s", ex)

        return info
    except ImportError:
        logger.warning("pycaw not installed — cannot query audio state")
        return None
    except Exception as ex:
        logger.error("Audio state query failed: %s", ex)
        return None


# ── Environment Variables ─────────────────────────────────────────────────────

def get_user_env(name: str) -> str | None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, name)
            return str(val)
    except FileNotFoundError:
        return os.environ.get(name)
    except Exception:
        return os.environ.get(name)


def set_user_env(name: str, value: str) -> str | None:
    """Set or delete a user environment variable in HKCU\\Environment. Returns None on success."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0, winreg.KEY_SET_VALUE) as key:
            if value == "":
                with contextlib.suppress(FileNotFoundError):
                    winreg.DeleteValue(key, name)
                os.environ.pop(name, None)
            else:
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
                os.environ[name] = value
        # Broadcast WM_SETTINGCHANGE
        _user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002, 1000, None)
        return None
    except Exception as e:
        return str(e)
